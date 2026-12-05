#!/usr/bin/env python3
"""Extract claims from an agent answer and flag the ones with no evidence.

Deterministic, conservative, and read-only: it reports candidates, a human
decides. A claim line with no evidence marker nearby becomes SUSPECT.

Usage:
    python scripts/audit_claims.py answer.md
    cat answer.txt | python scripts/audit_claims.py -
    python scripts/audit_claims.py answer.md --json

Exit status: 1 when at least one claim is SUSPECT, else 0.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

CLAIM_RE = re.compile(
    r"\b(done|fixed|works?|working|passes?|passing|complete|completed|ready|deployed|"
    r"resolved|shipped|green|verified|tested|clean)\b|\ball tests\b|\b100\s?%|\b\d+(\.\d+)?\s?%",
    re.IGNORECASE,
)
HEDGE_RE = re.compile(r"\b(should work|probably|likely|i think|seems to|must be)\b", re.IGNORECASE)
EVIDENCE_RES = [
    re.compile(r"`[^`]+`"),
    re.compile(r"```"),
    re.compile(r"\bexit(ed)?\s*(code\s*)?[:=]?\s*\d+", re.IGNORECASE),
    re.compile(r"\b\d+\s+(passed|failed|errors?)\b", re.IGNORECASE),
    re.compile(r"[\w./-]+\.\w+:\d+"),
    re.compile(r"https?://\S+"),
    re.compile(r"\[S\d+\]"),
    re.compile(r"\b(output|stdout|stderr|log|traceback)[: ]", re.IGNORECASE),
]
QUESTION_RE = re.compile(r"\?\s*$")


@dataclass
class Claim:
    line: int
    text: str
    status: str  # EVIDENCE | SUSPECT
    evidence: str


def _evidence_in(line: str) -> str:
    for pattern in EVIDENCE_RES:
        match = pattern.search(line)
        if match:
            return match.group(0)
    return ""


def _evidence_after(lines: list[str], index: int, context: int) -> str:
    """Evidence on the claim line, or on the unbroken lines that follow it."""
    found = _evidence_in(lines[index])
    if found:
        return found
    for offset in range(1, context + 1):
        if index + offset >= len(lines):
            break
        following = lines[index + offset]
        if not following.strip():
            break
        found = _evidence_in(following)
        if found:
            return found
    return ""


def audit(text: str, context: int = 2) -> list[Claim]:
    """Audit text. Evidence counts on the claim line or on the lines right after it."""
    lines = text.splitlines()
    claims: list[Claim] = []
    in_fence = False
    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence or not stripped or stripped.startswith("#"):
            continue
        if QUESTION_RE.search(stripped):
            continue
        is_hedge = bool(HEDGE_RE.search(stripped))
        if not CLAIM_RE.search(stripped) and not is_hedge:
            continue
        evidence = _evidence_after(lines, index, context)
        status = "EVIDENCE" if evidence else "SUSPECT"
        claims.append(Claim(index + 1, stripped[:160], status, evidence or "none found"))
    return claims


def render_markdown(claims: list[Claim]) -> str:
    rows = ["| # | Line | Claim | Status | Evidence |", "| --- | --- | --- | --- | --- |"]
    for number, claim in enumerate(claims, start=1):
        text = claim.text.replace("|", "\\|")
        rows.append(f"| {number} | {claim.line} | {text} | {claim.status} | {claim.evidence} |")
    return "\n".join(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Flag claims without evidence.")
    parser.add_argument("path", help="file to audit, or - for stdin")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--context", type=int, default=2, help="lines after a claim to search for evidence")
    args = parser.parse_args(argv)

    text = sys.stdin.read() if args.path == "-" else Path(args.path).read_text(encoding="utf-8", errors="replace")
    claims = audit(text, args.context)
    suspects = [claim for claim in claims if claim.status == "SUSPECT"]

    if args.json:
        print(json.dumps({"claims": [asdict(claim) for claim in claims],
                          "summary": {"total": len(claims), "suspect": len(suspects)}}, indent=2))
    else:
        print(render_markdown(claims) if claims else "No claims found.")
        print(f"\n{len(claims)} claims, {len(suspects)} SUSPECT: attach a command, a path, or an output to each.")
    return 1 if suspects else 0


if __name__ == "__main__":
    sys.exit(main())
