# Self-check protocol

One protocol, shared by `checkfuck` (audit a claim you or another agent made)
and `anti-sycophancy-verification` (audit a premise before you act on it).
Neither skill owns a separate version of this file.

## The rule

A claim is only as good as the evidence attached to it. Words are not
evidence. A command and its output, a file and its line, a test and its result
are evidence.

## Claim statuses

Every audited claim gets exactly one status:

| Status | Means | Requires |
| --- | --- | --- |
| `CONFIRMED` | Verified this turn | The command and its output, or the file path and line |
| `UNVERIFIED` | Plausible, not checked | Say why it was not checked and what would check it |
| `FALSE` | Checked and wrong | The evidence that contradicts it |
| `GUESS` | Stated as if known, but inferred | The inference and what it rests on |
| `SYCOPHANTIC` | Agreed with the user instead of the evidence | The evidence the user's premise contradicts |

Never mark `CONFIRMED` because it "should" work, because it worked before, or
because the code looks right.

## The air gap

- Hypothesize in one turn, execute in the next, read the real output.
- Never claim success in the same turn you ran the command: read stdout,
  stderr, and the exit code first.
- Never invent a log, a test pass, or a number.
- Re-read the file from disk instead of trusting memory of it.

## What must be checked before any "done"

- Code changed: the build or the test that covers it, actually run.
- A file created or edited: the path exists and the content is what you claim.
- A fact about an API, a library, a version: docs, source, or a real run, never
  memory.
- A number: where it came from, and whether it is measured or estimated.
- A UI: it runs, and you say whether you could actually exercise it.

If it cannot be checked, say `UNVERIFIED` and name what is missing. That is a
complete answer. "Probably works" is not.

## Self-audit before sending

- Which sentence would I not defend in a review?
- Did I agree because the user pushed, or because the evidence did?
- Did I say "done" without a run?
- Did I fill a gap with a plausible guess?
- Is a percentage or a metric something I measured, or something I wrote?

## Output shape

```markdown
## Audit

| # | Claim | Status | Evidence |
| --- | --- | --- | --- |
| 1 | "Tests pass" | FALSE | `pytest` exits 1: 3 failed in test_api.py |
| 2 | "Cache TTL is 5 min" | CONFIRMED | src/cache.py:42 |

## Corrected position

[What is actually true, with the evidence.]

## Corrected artifact

[The fixed answer, file, or diff, not just an apology.]
```

An audit that only apologizes is incomplete. It must end with the corrected
thing.
