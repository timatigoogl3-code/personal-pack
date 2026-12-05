---
name: context-handoff
description: Use when a session is getting long, when you are about to lose context, when you are handing work to a subagent or another agent, or when the user asks to continue later or in a new chat - a forward-looking handoff, not a recap of what was already said. Writes a compact brief - goal, state, decisions, what was verified, open questions, next step - so the work can resume without re-reading everything.
license: MIT
metadata:
  author: personal-pack
  version: "1.0.0"
---

# Context handoff

A long session degrades: earlier details blur, and a new session starts from
zero. A handoff is a small, honest artifact that lets the next session pick up
where this one stopped.

## When

- The conversation is long, or the user says "continue later", "new chat",
  "summarize where we are".
- Before a big context switch, a compaction, or handing to a subagent.
- After finishing a meaningful chunk of work.

## What to write

Keep it under one page. Use `assets/handoff-template.md`.

- **Goal:** the task in one or two sentences.
- **State:** what is done, what is in progress, what is not started. Mark each
  with evidence: `done (tests pass)`, `in progress`, `untouched`.
- **Key decisions:** what was chosen and why, so it is not re-litigated.
- **Verified facts:** paths, commands, versions, numbers, each with where it
  came from. Mark unverified guesses as guesses.
- **Open questions:** what blocks progress, and who can answer.
- **Next step:** the single next action, concrete enough to start.
- **Do not redo:** approaches already tried and rejected, with the reason.

## Rules

- Facts with sources, not impressions. "API returns 429 after 60 rpm
  (measured)" beats "rate limits seem tight".
- Record failures too: a rejected approach saves the next session hours.
- No narrative. The reader wants state, not the story.
- Update the same file at the end of each chunk instead of writing a new one.
- When resuming, read the brief first and re-verify anything marked
  `unverified` before relying on it.

## Relation to other skills

Pairs with `verify-before-claim`: a brief that says "done" without evidence is
worse than no brief.
