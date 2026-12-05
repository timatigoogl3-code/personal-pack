# Trigger evals

Each skill has a query set in `evals/trigger_queries.json`: realistic prompts,
half that should trigger the skill and half near-misses that should not.

## Measured 2026-12-05

Run with `scripts/run_trigger_evals.py` through `pi` against an OpenAI-compatible
endpoint (`subq-savant-1.4`), 3 runs per query, 156 runs total. Raw log:
`evals/run.jsonl`. Score it with `python scripts/score_evals.py evals/run.jsonl`.

| Skill | Should trigger | Should not trigger |
| --- | --- | --- |
| anti-sycophancy-verification | 5/6 | 5/5 |
| checkfuck | 4/6 | 5/5 |
| ask-tool | 0/5 | 5/5 |
| context-handoff | 0/5 | 5/5 |
| verify-before-claim | 0/5 | 5/5 |

9 of 27 should-trigger queries fired. All 25 should-not-trigger queries stayed
quiet.

What this says: the descriptions are precise but weak. Nothing over-triggers,
and most positive prompts do not pull a skill in, most likely because the agent
answers them competently without one. The next step is to strengthen the
descriptions, then rerun only the failing queries.

Caveats: one model, one harness, one run date. This is a signal, not a verdict.

## How to measure

1. Install the skills in the harness:

   ```bash
   cp -r skills/* ~/.agents/skills/     # Grok
   cp -r skills/* ~/.claude/skills/     # Claude Code
   ```

2. Run every query 3 times against a live model and record whether the
   skill was loaded. `scripts/run_trigger_evals.py` does this: it drives `pi`
   against an OpenAI-compatible endpoint, one skill per run, and appends one
   JSONL object per run:

   ```bash
   export PI_EVAL_API_KEY=...   # never written to disk
   python scripts/run_trigger_evals.py --pack . --out evals/run.jsonl \
       --provider <provider> --model <model> --repeats 3
   ```

   Each record carries `skill`, `query`, `should_trigger`, `triggered`,
   `provider`, `model` and the UTC `date` of the run.

3. Score the log:

   ```bash
   python scripts/score_evals.py evals/run.jsonl
   ```

   A should-trigger query passes above 0.5, a should-not-trigger query below.
