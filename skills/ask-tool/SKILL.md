---
name: ask-tool
description: Use when you must ask the user a question through an interactive choice tool (ask_user_question or ask_question) - picking an approach, clarifying ambiguous requirements before a large or destructive task, or a product decision. Turns a vague question into 2-4 structured options with real trade-offs and a recommended default. Only for a concrete decision with real options: not for open-ended "ask me anything" invitations, and not to hand back a decision the user asked you to make.
license: MIT
metadata:
  author: personal-pack
  version: "2.0.0"
---

# Asking a good question

A choice tool is for decisions the user must make and you cannot. Every call
should cost the user one glance, not one essay.

## When to use it

- Choosing an approach, stack, layout, or scope.
- Clarifying requirements before large, expensive, or destructive work.
- A product decision only the user can make.
- Confirming a plan you are about to execute.

Do not use it for trivial yes/no questions (ask in text), for things you can
check yourself, or to offload a decision you were asked to make.

## Writing the options

- **2-4 options.** More is a menu, one is a formality.
- **Recommended first**, labeled `(Recommended)`, with the reason in the
  description.
- **No numbering** (`1.`, `A)`) and no "Other" option: the interface adds it.
- **Each option states the trade-off**: what it gives, what it costs.
- **One question, one decision.** Do not bundle three decisions into one call;
  make three calls or ask the most important one.
- Short question, no "please select one or more" (the UI handles multi-select).

## Example

```json
{
  "questions": [
    {
      "id": "density",
      "header": "Table density",
      "question": "How dense should the orders table be?",
      "options": [
        {"label": "Compact (Recommended)", "description": "36px rows, monospace numbers: fastest to scan, less comfortable for long reading."},
        {"label": "Comfortable", "description": "56px rows with previews: slower to scan, easier on the eye."}
      ]
    }
  ]
}
```

## After the answer

Act on it. Do not re-ask the same question in text, and if the answer is
ambiguous, ask once more with the ambiguity made concrete.
