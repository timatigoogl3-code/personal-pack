# Scope

What this pack is for, and what it deliberately is not.

## In scope

- Checking a claim you or an agent already made (`checkfuck`).
- Checking a premise before spending work on it (`anti-sycophancy-verification`).
- The short ritual before reporting a result (`verify-before-claim`).
- Asking the user a structured question (`ask-tool`).
- Carrying state to the next session (`context-handoff`).

## Out of scope

- Domain skills: PDF, Office documents, research, design, testing frameworks.
  They already exist and are better maintained elsewhere.
- A full agent methodology: planning, TDD, code review, worktrees. Use
  `superpowers` or a similar framework.
- Hook or sandbox enforcement. These skills are instructions plus small
  scripts, not a security boundary.
- Measuring its own trigger rate. The query sets are in `evals/`, but they have
  not been run against a live model yet, and this repo does not claim a number.

## Why

Each skill should be one coherent unit that composes well. A pack that tries
to own the whole workflow stops being composable.
