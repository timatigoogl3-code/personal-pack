#!/usr/bin/env python3
"""Measure trigger rates for a skill pack by running queries through a live agent.

The agent must support a non-interactive JSON mode. This runner drives `pi`
(https://pi.dev) through any OpenAI-compatible endpoint, loads exactly one
skill per run, and records whether the agent read that skill's SKILL.md.

Usage:
    python scripts/run_trigger_evals.py --pack . --out evals/run.jsonl \
        --provider ccr --model provider-1/subq-savant-1.4 \
        --base-url http://127.0.0.1:3456/v1

The API key is read from --api-key-env (default PI_EVAL_API_KEY) or --api-key,
never written to disk.

Detection: a run counts as triggered when a `read` tool result contains the
skill's frontmatter (`name: <skill>`) or its SKILL.md path.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def _triggered(stdout: str, skill: str) -> bool:
    marker = f"name: {skill}"
    for line in stdout.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if event.get("type") != "tool_execution_end":
            continue
        result = event.get("result") or {}
        text = " ".join(
            part.get("text", "") for part in result.get("content", []) if isinstance(part, dict)
        )
        if marker in text[:400] or f"/{skill}/SKILL.md" in text[:600]:
            return True
    return False


def run_once(args: argparse.Namespace, skill_dir: Path, query: str, session_dir: Path) -> bool:
    command = [
        args.agent, "--no-skills", "--skill", str(skill_dir),
        "--provider", args.provider, "--model", args.model,
        "--api-key", args.api_key,
        "--session-dir", str(session_dir), "--no-session",
        "--mode", "json", "-p", query,
    ]
    env = dict(os.environ)
    env.setdefault("PI_OFFLINE", "1")
    env.setdefault("PI_SKIP_VERSION_CHECK", "1")
    try:
        completed = subprocess.run(
            command, capture_output=True, text=True, timeout=args.timeout, env=env
        )
    except subprocess.TimeoutExpired:
        return False
    return _triggered(completed.stdout, skill_dir.name)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Measure trigger rates through a live agent.")
    parser.add_argument("--pack", default=".")
    parser.add_argument("--out", required=True)
    parser.add_argument("--agent", default="pi")
    parser.add_argument("--provider", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--api-key", default="")
    parser.add_argument("--api-key-env", default="PI_EVAL_API_KEY")
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--only", default="", help="comma-separated skill names")
    args = parser.parse_args(argv)

    if not args.api_key:
        args.api_key = os.environ.get(args.api_key_env, "")
    if not args.api_key:
        print(f"run_trigger_evals: no API key (set {args.api_key_env})", file=sys.stderr)
        return 1

    pack = Path(args.pack).resolve()
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    session_dir = out_path.parent / "sessions"
    session_dir.mkdir(parents=True, exist_ok=True)

    only = {name.strip() for name in args.only.split(",") if name.strip()}
    jobs: list[tuple[str, str, bool]] = []
    for skill_dir in sorted((pack / "skills").iterdir()):
        if not skill_dir.is_dir() or (only and skill_dir.name not in only):
            continue
        queries_file = skill_dir / "evals" / "trigger_queries.json"
        if not queries_file.is_file():
            continue
        for item in json.loads(queries_file.read_text(encoding="utf-8")):
            jobs.append((skill_dir.name, item["query"], bool(item["should_trigger"])))

    tasks = [(skill, query, expected) for skill, query, expected in jobs for _ in range(args.repeats)]
    print(f"{len(tasks)} runs ({len(jobs)} queries x {args.repeats}) ...", file=sys.stderr)

    started = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def work(task: tuple[str, str, bool]) -> dict:
        skill, query, expected = task
        triggered = run_once(args, pack / "skills" / skill, query, session_dir)
        return {
            "skill": skill, "query": query, "should_trigger": expected,
            "triggered": triggered, "provider": args.provider, "model": args.model,
            "date": started,
        }

    with ThreadPoolExecutor(max_workers=args.workers) as pool, out_path.open("a", encoding="utf-8") as handle:
        for done, record in enumerate(pool.map(work, tasks), start=1):
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
            handle.flush()
            if done % 10 == 0:
                print(f"  {done}/{len(tasks)}", file=sys.stderr)
    print(f"wrote {out_path}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
