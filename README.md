# personal-pack

<p align="center">
  <img src="assets/icon.svg" alt="personal-pack" width="140">
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/github/license/timatigoogl3-code/personal-pack" alt="MIT license"></a>
  <a href="https://github.com/timatigoogl3-code/personal-pack/stargazers"><img src="https://img.shields.io/github/stars/timatigoogl3-code/personal-pack" alt="GitHub stars"></a>
</p>

Five small skills that make an agent show its work.

Most agent failures are not wrong answers. They are confident ones with nothing behind them: "done" before anything ran, "tests pass" when none did, a number nobody measured, agreement with a premise that was wrong from the start. These skills are the habits that prevent it.

## Before and after

A typical agent reply:

> Done! I fixed the retry logic and all tests pass.

The same work after `checkfuck`:

| # | Claim | Status | Evidence |
| --- | --- | --- | --- |
| 1 | "Fixed the retry logic" | CONFIRMED | `src/retry.py:31`, diff reuses the original idempotency key |
| 2 | "All tests pass" | FALSE | `pytest` exits 1: 3 failed in `test_retry.py` |
| 3 | "No double charge" | GUESS | not checked against the endpoint |

The audit ends with the corrected artifact, not an apology: the failing test is fixed, then rerun.

`checkfuck` ships `audit_claims.py`, the deterministic first pass: it pulls the claims out of an answer and flags the ones with no command, path, or output near them. It is a scanner, not the audit. You still check every flagged claim for real.

## Does it hold up

| Check | Result |
| --- | --- |
| Spec validity (name, description, frontmatter, manifests) | 5/5 skills pass |
| Claim auditor tests | 14 pass |
| Pack checker tests | 7 pass |
| Context budget, measured | 1,681 body tokens for all five skills, largest 407 |

Reproduce it yourself:

```bash
python -m unittest discover -s skills/checkfuck/scripts
python -m unittest discover -s scripts
python scripts/check_pack.py
```

What is measured: trigger rates, one model, 3 runs per query. 9 of 27 should-trigger queries fired and 0 of 25 should-not-trigger queries misfired. The full table and the raw log are in [EVALS.md](EVALS.md). The descriptions need work before those numbers look good, and the README says so instead of hiding it.

## The five skills

| Skill | Use it when |
| --- | --- |
| [`checkfuck`](skills/checkfuck/SKILL.md) | Audit a claim already made: "done", "fixed", a number, a status report |
| [`anti-sycophancy-verification`](skills/anti-sycophancy-verification/SKILL.md) | Before acting on a premise that may be wrong |
| [`verify-before-claim`](skills/verify-before-claim/SKILL.md) | Before reporting any result as done |
| [`ask-tool`](skills/ask-tool/SKILL.md) | Asking the user a structured question with real trade-offs |
| [`context-handoff`](skills/context-handoff/SKILL.md) | A long session, or continuing later in a new chat |

They are designed to compose, not to replace each other. `anti-sycophancy-verification` checks the request, `verify-before-claim` checks the result, `checkfuck` audits what was already said, `ask-tool` unblocks a decision, `context-handoff` carries the state to the next session. The statuses and the evidence rules live once, in [`checkfuck/references/self-check.md`](skills/checkfuck/references/self-check.md).

## Install

Claude Code:

```bash
cp -r skills/* ~/.claude/skills/
```

Grok Build (both the Agents Window and the Terminal UI read this):

```bash
cp -r skills/* ~/.agents/skills/
```

Or as a plugin, where the harness supports marketplaces:

```bash
/plugin marketplace add timatigoogl3-code/personal-pack
/plugin install personal-pack@personal-pack
```

Each skill is a folder with a `SKILL.md`. If your agent reads the [Agent Skills](https://agentskills.io) format, it can read these.

## Notes on the design

Every skill is a coherent unit and says what it does not cover, so they do not fight when several are loaded.

`checkfuck` must end with a corrected artifact. An audit that only apologizes is incomplete.

`anti-sycophancy-verification` disagrees with the premise, never the person. One clear NO with evidence beats five paragraphs of hedging.

`UNVERIFIED` is an accepted result. Pretending to have checked is the failure these skills exist to prevent.

Trigger evals live next to each skill in `evals/trigger_queries.json`. They have not been measured against a live model yet.

## License

MIT.
