---
name: checkfuck
description: Use when you need to audit a claim you or another agent already made - a "done", a "fixed", a "tests pass", a number, a benchmark, a status report - and find what was asserted without evidence, agreed to out of politeness, or made up. Produces a per-claim verdict table with evidence and a corrected artifact, never just an apology.
license: MIT
metadata:
  author: personal-pack
  version: "2.0.0"
---

# /checkfuck: audit the last answer

Read `references/self-check.md` first: it defines the statuses and the air gap.
This skill is the audit mode of that protocol.

The target is the most recent answer whose claims still matter, yours or a
subagent's. Audit it against reality, not against how confident it sounded.

## Procedure

1. **List the claims.** Every assertion, number, name, file path, version,
   status word ("done", "fixed", "passes", "works"), and promise from the last
   answer. Quote each one.
2. **Check each claim against the world.**
   - Run the command, read the file, open the source, re-run the test.
   - Do not trust the previous turn's own output as evidence.
   - If a check is expensive, say what it is and why it was skipped.
3. **Assign a status** from `references/self-check.md`:
   `CONFIRMED`, `UNVERIFIED`, `FALSE`, `GUESS`, `SYCOPHANTIC`.
4. **Name the cause** for anything not `CONFIRMED`: guessed, assumed,
   agreed with the user, filled a gap, copied a stale number.
5. **State the real position**, with the evidence inline.
6. **Produce the corrected artifact**: the fixed answer, file, diff, or
   command, not an apology.

## Rules

- No hedging and no ritual apology. One line of acknowledgement at most, then
  the facts.
- Do not invent evidence to close a gap. `UNVERIFIED` is an honest result.
- Do not soften a `FALSE` into "a slight inaccuracy".
- Audit the claims that matter, not every sentence. A table of 30 trivial rows
  hides the one that was wrong.
- If the previous answer was correct, say so and show the checks. The point is
  truth, not self-flagellation.
- If the user's question rests on a wrong premise, that is
  `anti-sycophancy-verification` territory: say so and hand over.

## Output

Use the audit table from `references/self-check.md`, then the corrected
artifact. Keep it short: the table, the position, the fix.

## Script

`scripts/audit_claims.py` extracts the claims from a previous answer and flags
the ones with no evidence nearby. It is a deterministic first pass, not the
audit itself: run it, then check every `SUSPECT` for real.

```bash
python scripts/audit_claims.py answer.md            # markdown table
cat answer.txt | python scripts/audit_claims.py -   # stdin
python scripts/audit_claims.py answer.md --json     # machine output
```

Exit code is 1 when any claim is `SUSPECT`. Tests:
`python -m unittest discover -s scripts`.
