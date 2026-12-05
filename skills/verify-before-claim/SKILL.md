---
name: verify-before-claim
description: Use before you report any result as done - a task finished, a file written, a test passing, a bug fixed, a deployment healthy - especially when the work was long or the user is waiting. Forces the evidence first (the command and its output, the path and its content) instead of a confident sentence.
license: MIT
metadata:
  author: personal-pack
  version: "1.0.0"
---

# Verify before you claim

The most common failure is not a wrong answer. It is a right-sounding answer
with nothing behind it: "done", "fixed", "tests pass", sent before anything
ran. This skill is the short ritual that prevents it.

## Before saying any of these

"Done", "fixed", "works", "passes", "deployed", "all tests green", "I checked":

1. **Name the claim** in one sentence.
2. **Name the check** that proves it, and run that check now.
3. **Read the actual result**: stdout, stderr, exit code, the file itself.
4. **Report the evidence with the claim**, or report `not verified` and why.

## What counts as evidence

| Claim | Evidence |
| --- | --- |
| Code changed | The build/test that covers it, run, with its output |
| File written | The path exists; open it and see the content |
| Bug fixed | A failing test that now passes, or the reproduction that no longer reproduces |
| UI works | It ran, and what you actually exercised (screenshots if possible) |
| Number is X | The command or source that produced X |
| API supports Y | Docs, source, or a real call, not memory |

A previous turn's output is not evidence: re-run if the state may have changed.

## When you cannot verify

Say it in one line: what is unverified and what would verify it.

> The parser change is not verified: the test suite needs the staging DB, which
> is not reachable. Run `make test-integration` once it is.

## Rules

- Never say "should work" and mean "I did not check".
- Never write a percentage or a metric you did not measure.
- Never hide a failure to make the report clean.
- If part of the work is done and part is not, say exactly which is which.
- Keep it short: one claim, one check, one line of evidence.

## Relation to other skills

- `checkfuck` audits a claim after the fact. This skill prevents the bad claim.
- `anti-sycophancy-verification` checks the premise before the work.
