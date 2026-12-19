---
description: Run the Inspector (all models or one) and summarize status changes
argument-hint: "[model name part, optional]"
allowed-tools: Bash(npm run inspect*), Bash(npx tsx scripts/inspect-models.ts*)
---
Argument: "$ARGUMENTS". If it is empty run `npx tsx scripts/inspect-models.ts -v`; otherwise run
`npx tsx scripts/inspect-models.ts -v --only=<argument>`.

Reply briefly, for someone who scans: the Verified / Modeled / Rejected counts, any model whose status differs from the counts in
CLAUDE.md or the last PR, the top reasons models are not Verified, and any WARN from checks 3, 4 or 7 on the models
touched in this branch. Don't paste the full output.
