# Handoff: personal-pack skill trigger evals

Updated: 2026-12-05 16:22. Handed to a new agent: read this first, then re-verify anything marked unverified before acting.

## Goal

Measure real trigger rates for the personal-pack skills against a live model, then publish honest numbers (or none) in README/EVALS.md.

## State

- [x] Done: runner `scripts/run_trigger_evals.py` and scorer `scripts/score_evals.py` exist and the scorer runs - evidence: `python3 scripts/score_evals.py evals/run.jsonl` prints per-query pass/fail, verified 2026-12-05.
- [x] Done: eval runs recorded in `evals/run.jsonl` - 99 runs: anti-sycophancy-verification 33, ask-tool 30, checkfuck 33, context-handoff 3; 3 repeats per query (verified by counting records this session).
- [ ] In progress: live eval run restarted at 16:22:24 (pid 3355) writing `evals/run.jsonl` - 5 records at 16:23. The original run (pid 5, started 16:13) is still alive but its fd points at a deleted inode, so its work no longer reaches the visible log; do not score from it. A monitor loop (pid 3034) polls the path every 10s.
- [ ] Not started: `verify-before-claim` has zero runs; `context-handoff` has only 1 of its 10 queries x 3 repeats.
- [ ] Not started: update stale docs - `README.md:51`, `README.md:98` and `EVALS.md:8` still say trigger evals are "not measured against a live model"; `EVALS.md:30` tells readers to run `scripts/trigger_eval.py`, which does not exist.
- [ ] Not started: commit the eval work - `scripts/run_trigger_evals.py`, `scripts/score_evals.py`, `evals/`, `HANDOFF.md` are untracked as of 813f09c. Also `.gitignore` does not exclude `__pycache__`, so 4 `.pyc` files are tracked and more are untracked.

## Key decisions

- The runner drives `pi` in non-interactive JSON mode against an OpenAI-compatible endpoint, one skill loaded per run; a run counts as triggered when a `read` tool result contains the skill's frontmatter name or its SKILL.md path (source: docstring in `scripts/run_trigger_evals.py`).
- The API key is read from env and never written to disk (same docstring).
- Score threshold is 0.5: should-trigger passes above it, should-not-trigger below.
- One skill installed per run - isolates each query from cross-skill confusion.

## Verified facts

- Scorer at threshold 0.5: anti-sycophancy-verification 4/6 pos, 5/5 neg; ask-tool 0/5 pos, 5/5 neg; checkfuck 3/6 pos, 5/5 neg; context-handoff 1/1 pos; 10 failing queries - source: `python3 scripts/score_evals.py evals/run.jsonl`, verified 2026-12-05.
- All negative (near-miss) queries pass, 15/15; every failure is a should-trigger miss - same source.
- `python3 scripts/check_pack.py .` prints `OK: no issues`, total body tokens 1681 - verified 2026-12-05.
- `evals/run.jsonl` records now include `provider`, `model` and `date` (UTC run start) besides `skill`, `query`, `should_trigger`, `triggered` - source: `work()` return value in `scripts/run_trigger_evals.py`, verified 2026-12-05 16:23.
- `evals/run-legacy-nolabel.jsonl` holds the 99 pre-restart records (anti-sycophancy-verification 33, ask-tool 30, checkfuck 33, context-handoff 3) and has no model/provider/date - source: `wc -l` plus counting `skill` fields, verified 16:23.
- The restarted runner (pid 3355) runs `--provider ccr --model provider-1/subq-savant-1.4 --api-key-env PI_EVAL_API_KEY` with script defaults repeats=3, workers=4 - source: `ps` command line and `scripts/run_trigger_evals.py:79-80`, verified 16:23.
- `evals/HANDOFF.md` is now a one-line pointer to `../HANDOFF.md` - verified 16:23.
- Last commit: 813f09c (2026-12-05 16:03) "Tighten two descriptions after an independent review, document trigger evals".
- The original runner command line was `python3 scripts/run_trigger_evals.py --pack . --out evals/run.jsonl --provider ccr --model provider-1/subq-savant-1.4 --repeats 3 --workers 6`, started at 16:13 after `rm -f evals/run.jsonl` - source: `pgrep -af run_trigger_evals`, verified 2026-12-05 16:22. Its fd 3 now points to `evals/run.jsonl (deleted)` - verified 16:23.
- A shell monitor loop (pid 3034) polls `evals/run.jsonl` every 10s up to 60 times, stopping at 156 lines or runner exit - source: its process command line, verified 2026-12-05.
- `git status --short`: untracked `HANDOFF.md`, `evals/`, `scripts/run_trigger_evals.py`, `scripts/score_evals.py`; 4 tracked `__pycache__/*.pyc` modified, more untracked `.pyc` - verified 2026-12-05.

## Guesses (not verified)

- Low trigger rates (e.g. `ask-tool` 0/5) may come from the model, the skill descriptions, or the runner's detection heuristic - not distinguished yet. Confirm by inspecting individual run records for a failing query.
- 3 repeats may be too few to call a query pass/fail at 0.5.

## Tried and rejected

- Scoring while the run is still appending: the log grows between score invocations, so any score is a moving target. Wait for 156 lines or runner exit.

## Open questions

- Is the 99-record legacy log usable for per-skill numbers even though it lacks model/provider/date, or should only the restarted labeled run be published?
- `ask-tool` triggers 0/5 on should-trigger queries - description problem (it has the longest description, 485 chars) or prompt-set problem? Needs a re-run after any description change.
- Publish per-skill now, or wait until all five skills are measured?

## Next step

Wait for the restarted run (pid 3355) to write all records and exit, then rescore:

```bash
python3 scripts/score_evals.py evals/run.jsonl
```

Then update EVALS.md and README.md with the measured numbers (model, provider, date included), and commit. Consider stopping the orphaned pid 5 first - it only burns compute on a deleted inode.
