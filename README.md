# personal-pack

<p align="center">
  <img src="assets/icon.svg" alt="personal-pack: five lines converging into one check mark" width="180">
</p>

Five small skills for honest work with an agent. They share one idea: a claim
is worth what its evidence is worth.

| Skill | Use it when |
| --- | --- |
| [`checkfuck`](skills/checkfuck/SKILL.md) | Audit a claim already made: "done", "fixed", a number, a status report |
| [`anti-sycophancy-verification`](skills/anti-sycophancy-verification/SKILL.md) | Before acting on a premise that may be wrong |
| [`ask-tool`](skills/ask-tool/SKILL.md) | Asking the user a structured question with real trade-offs |
| [`verify-before-claim`](skills/verify-before-claim/SKILL.md) | Before reporting any result as done |
| [`context-handoff`](skills/context-handoff/SKILL.md) | A long session, or continuing later in a new chat |

## How they fit

- `anti-sycophancy-verification` checks the request before the work.
- `verify-before-claim` checks the result before you report it.
- `checkfuck` audits a claim after the fact, including someone else's.
- `ask-tool` is how you unblock a decision you cannot make alone.
- `context-handoff` is how the next session starts without the history.

The statuses and the evidence rules live once, in
[`checkfuck/references/self-check.md`](skills/checkfuck/references/self-check.md).

## Install

```bash
# Claude Code
cp -r skills/* ~/.claude/skills/

# Grok Build (Agents Window and Terminal UI both read it)
cp -r skills/* ~/.agents/skills/
```

Or as a plugin, if your harness supports marketplaces:

```bash
# Claude Code
/plugin marketplace add cune/personal-pack
/plugin install personal-pack@personal-pack
```

## Design notes

- Each skill is a coherent unit and says what it does not cover, so they
  compose instead of swallowing each other.
- `checkfuck` must end with a corrected artifact, not an apology.
- `anti-sycophancy-verification` disagrees with the premise, never the person.
- The scanners and statuses are conservative: `UNVERIFIED` is an accepted,
  honest result.

## License

MIT.
