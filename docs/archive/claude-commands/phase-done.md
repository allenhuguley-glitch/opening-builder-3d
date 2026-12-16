---
description: End the current phase and pause until the person says "proceed" (hook 8)
argument-hint: "<what the next phase is>"
allowed-tools: Bash(node .claude/hooks/harness.mjs pause*), Bash(npx tsx scripts/inspect-models.ts*), Bash(git status*), Bash(git log*)
---
The person's rule: pause after each phase and wait for them to say "proceed".

1. Run `node .claude/hooks/harness.mjs pause "$ARGUMENTS"`. From now on edits, commits and builds are blocked
   until the person's message contains "proceed". If it prints `hooks OFF`, the gate is NOT enforced in this
   session: say so to the person in the report.
2. Tell the person, briefly: what this phase finished (with the "Inspector: ..." counts line from
   `npx tsx scripts/inspect-models.ts`), what was committed or pushed,
   anything left as `not read yet:` or `ASSUMPTION`, and what the next phase is: $ARGUMENTS
3. Stop. Do not start the next phase.
