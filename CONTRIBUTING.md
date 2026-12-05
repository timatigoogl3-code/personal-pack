# Contributing

Small, focused changes. One skill, one reason.

## Before you open a PR

```bash
python -m unittest discover -s skills/checkfuck/scripts
python -m unittest discover -s scripts
python scripts/check_pack.py
```

All three must pass. CI runs the same commands.

## Rules

- English only in skill files.
- A skill is a coherent unit: if it needs a second reason to exist, make a
  second skill.
- Every script ships with a test.
- No invented numbers, benchmarks, or compatibility claims. If it was not
  measured, say so.
- Keep `SKILL.md` under 500 lines and 5,000 tokens. `scripts/check_pack.py`
  prints the real counts.
- Update `CHANGELOG.md` for user-visible changes.

## What gets rejected

- A skill that restates what the model already knows.
- A MUST with no reason behind it.
- A claim of support for a harness nobody tested.
