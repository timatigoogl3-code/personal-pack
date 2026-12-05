# Changelog

## 1.1.0 - 2026-12-05

Deterministic checks, a claim scanner, and trigger-eval tooling.

### Added

- `scripts/check_pack.py`: checks every skill's spec (name, description,
  frontmatter), measures the context budget, and verifies that every skill in
  the Claude and Cursor manifests exists. `--json` for machine output; exits 1
  on any error.
- `skills/checkfuck/scripts/audit_claims.py`: a deterministic first pass over
  an answer - extracts claims and flags the ones with no command, path, or
  output nearby. Markdown or `--json`; exits 1 when a claim is `SUSPECT`. It is
  a scanner, not the audit.
- Unit tests for both tools, and a CI workflow (`.github/workflows/check.yml`)
  that runs them plus the pack check on every push and pull request.
- `EVALS.md`: how trigger rates are measured - query sets, 3 repeats, one
  skill per run, record format, 0.5 pass threshold.
- `scripts/run_trigger_evals.py` and `scripts/score_evals.py`: run the trigger
  evals against an OpenAI-compatible endpoint and score the JSONL log. Records
  carry provider, model, and UTC date; the API key is read from the environment
  and never written to disk. No trigger rates are claimed yet.
- `SCOPE.md` and `CONTRIBUTING.md`.

### Changed

- `ask-tool` description narrowed to a concrete decision with real options; it
  no longer fires for open-ended invitations or a decision the user delegated.
- `context-handoff` description now covers handing work to a subagent or
  another agent, and frames the brief as forward-looking rather than a recap.
- `checkfuck` documents the claim scanner and its exit code.
- `README` gains a "Does it hold up" section with the measured context budget
  (1,681 body tokens for all five skills, largest 407) and how to reproduce the
  checks.

### Fixed

- `.gitignore` excludes `__pycache__/` and `*.pyc`, so bytecode is no longer
  tracked.

## 1.0.0 - 2026-12-05

First release.

- `checkfuck`: audits a claim after the fact, with a status per claim and a corrected artifact.
- `anti-sycophancy-verification`: checks a premise before the work starts.
- `verify-before-claim`: the short ritual before reporting a result.
- `ask-tool`: structured questions with trade-offs.
- `context-handoff`: a compact brief for the next session.
- One shared protocol for statuses and evidence, in `checkfuck/references/self-check.md`.
- Plugin manifests for Claude and Grok marketplaces.
