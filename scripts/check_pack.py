#!/usr/bin/env python3
"""Check a skill pack: spec validity, token budget, and manifest consistency.

Measures real token counts (whitespace tokens, an approximation of the
tokenizer) for every SKILL.md description and body, and checks that every
skill listed in a marketplace manifest exists.

Usage:
    python scripts/check_pack.py            # the pack this script lives in
    python scripts/check_pack.py path/to/pack --json

Exit status: 1 on any ERROR, else 0.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
DESC_MAX_CHARS = 1024
BODY_TOKEN_WARN = 5000
BODY_LINE_WARN = 500


@dataclass
class Issue:
    level: str  # ERROR | WARNING
    code: str
    message: str


@dataclass
class SkillStat:
    name: str
    description_chars: int
    description_tokens: int
    body_lines: int
    body_tokens: int


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text
    fields: dict[str, str] = {}
    end = None
    for index, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            end = index
            break
        match = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if match:
            fields[match.group(1)] = match.group(2).strip().strip("'\"")
    return (fields, "\n".join(lines[end + 1:])) if end is not None else ({}, text)


def tokens(text: str) -> int:
    return len(text.split())


def check(pack: Path) -> tuple[list[Issue], list[SkillStat]]:
    issues: list[Issue] = []
    stats: list[SkillStat] = []

    skills_dir = pack / "skills"
    if not skills_dir.is_dir():
        return [Issue("ERROR", "layout", f"{skills_dir} is missing")], stats

    names: set[str] = set()
    for skill_md in sorted(skills_dir.glob("*/SKILL.md")):
        folder = skill_md.parent
        fields, body = parse_frontmatter(skill_md.read_text(encoding="utf-8"))
        name = fields.get("name", "")
        description = fields.get("description", "")

        if not name:
            issues.append(Issue("ERROR", "name", f"{folder.name}: name is missing"))
        else:
            names.add(name)
            if not NAME_RE.match(name):
                issues.append(Issue("ERROR", "name", f"{folder.name}: '{name}' is not lowercase a-z0-9 with single hyphens"))
            if name != folder.name:
                issues.append(Issue("ERROR", "name", f"{folder.name}: name '{name}' does not match the folder"))
        if not description:
            issues.append(Issue("ERROR", "description", f"{folder.name}: description is missing"))
        elif len(description) > DESC_MAX_CHARS:
            issues.append(Issue("ERROR", "description", f"{folder.name}: {len(description)} chars, max {DESC_MAX_CHARS}"))

        body_lines = len(body.splitlines())
        body_tokens = tokens(body)
        stat = SkillStat(name or folder.name, len(description), tokens(description), body_lines, body_tokens)
        stats.append(stat)
        if body_lines > BODY_LINE_WARN:
            issues.append(Issue("WARNING", "size", f"{folder.name}: {body_lines} lines, recommended < {BODY_LINE_WARN}"))
        if body_tokens > BODY_TOKEN_WARN:
            issues.append(Issue("WARNING", "size", f"{folder.name}: ~{body_tokens} tokens, recommended < {BODY_TOKEN_WARN}"))

        for script in (folder / "scripts").glob("*.py") if (folder / "scripts").is_dir() else []:
            try:
                compile(script.read_text(encoding="utf-8"), str(script), "exec")
            except SyntaxError as error:
                issues.append(Issue("ERROR", "scripts", f"{folder.name}: scripts/{script.name}: {error}"))

    for manifest in sorted(pack.glob(".*-plugin/marketplace.json")):
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            issues.append(Issue("ERROR", "manifest", f"{manifest}: invalid JSON: {error}"))
            continue
        for plugin in data.get("plugins", []):
            for entry in plugin.get("skills", []):
                target = (pack / entry).resolve()
                if not target.is_dir():
                    issues.append(Issue("ERROR", "manifest", f"{manifest}: skill path does not exist: {entry}"))
                elif target.name not in names:
                    issues.append(Issue("ERROR", "manifest", f"{manifest}: {entry} has no matching SKILL.md name"))
    return issues, stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a skill pack.")
    parser.add_argument("pack", nargs="?", default=str(Path(__file__).resolve().parent.parent))
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    issues, stats = check(Path(args.pack))
    if args.json:
        print(json.dumps({"skills": [asdict(s) for s in stats], "issues": [asdict(i) for i in issues]}, indent=2))
    else:
        print(f"{'skill':<34} {'desc chars':>10} {'desc tok':>8} {'body lines':>10} {'body tok':>8}")
        for stat in stats:
            print(f"{stat.name:<34} {stat.description_chars:>10} {stat.description_tokens:>8} {stat.body_lines:>10} {stat.body_tokens:>8}")
        total = sum(stat.body_tokens for stat in stats)
        print(f"\ntotal body tokens: {total}")
        for issue in issues:
            print(f"{issue.level:<7} {issue.code:<12} {issue.message}")
        if not issues:
            print("OK: no issues")
    return 1 if any(issue.level == "ERROR" for issue in issues) else 0


if __name__ == "__main__":
    sys.exit(main())
