# Trigger evals

Each skill has a query set in `evals/trigger_queries.json`: realistic prompts,
half that should trigger the skill and half near-misses that should not.

## Status

Not measured against a live model yet. This file records what is needed and
what will be published, so a number is never claimed before it exists.

## How to measure

1. Install the skills in the harness:

   ```bash
   cp -r skills/* ~/.agents/skills/     # Grok
   cp -r skills/* ~/.claude/skills/     # Claude Code
   ```

2. For each query, run it 3 times and record whether the skill was loaded.
   The run log is JSONL, one object per run:

   ```json
   {"query": "...", "should_trigger": true, "triggered": true}
   ```

3. Score it with the `skill-forge` toolkit or the equivalent:

   ```bash
   python scripts/trigger_eval.py score skills/checkfuck evals/trigger_run.jsonl
   ```

   A should-trigger query passes above 0.5, a should-not-trigger query below.

## What will be published

Per skill: trigger rate for each query, the pass count, and the exact model
and date of the run. Until then, the README reports no number.
