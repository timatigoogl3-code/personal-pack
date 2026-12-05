#!/usr/bin/env python3
"""Score a trigger-eval run log produced by run_trigger_evals.py.

Usage:
    python scripts/score_evals.py evals/run.jsonl [--threshold 0.5] [--json]

A should-trigger query passes above the threshold, a should-not-trigger query
below it. Exit status is 1 when any query fails.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path


def load(path: Path) -> dict[str, dict[str, list[bool]]]:
    skills: dict[str, dict[str, list[bool]]] = defaultdict(lambda: defaultdict(list))
    expected: dict[tuple[str, str], bool] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        record = json.loads(line)
        key = (record["skill"], record["query"])
        skills[record["skill"]][record["query"]].append(bool(record["triggered"]))
        expected[key] = bool(record["should_trigger"])
    return skills, expected  # type: ignore[return-value]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score a trigger-eval run log.")
    parser.add_argument("log")
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    skills, expected = load(Path(args.log))
    report = {}
    failures = 0
    for skill, queries in sorted(skills.items()):
        rows = []
        for query, runs in queries.items():
            rate = sum(runs) / len(runs)
            want = expected[(skill, query)]
            passed = rate > args.threshold if want else rate < args.threshold
            failures += 0 if passed else 1
            rows.append({"query": query, "should_trigger": want, "runs": len(runs),
                         "rate": round(rate, 2), "pass": passed})
        positives = [r for r in rows if r["should_trigger"]]
        negatives = [r for r in rows if not r["should_trigger"]]
        report[skill] = {
            "queries": rows,
            "positive_pass": sum(r["pass"] for r in positives), "positive_total": len(positives),
            "negative_pass": sum(r["pass"] for r in negatives), "negative_total": len(negatives),
        }

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"{'skill':<34} {'pos':>7} {'neg':>7}")
        for skill, data in report.items():
            print(f"{skill:<34} {data['positive_pass']}/{data['positive_total']:>5} {data['negative_pass']}/{data['negative_total']:>5}")
            for row in data["queries"]:
                if not row["pass"]:
                    kind = "should" if row["should_trigger"] else "should NOT"
                    print(f"    FAIL {row['rate']:.2f} ({kind}) {row['query'][:70]}")
        print(f"\n{failures} failing queries at threshold {args.threshold}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
