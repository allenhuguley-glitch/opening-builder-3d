# Harness (lean, fresh start 12/18)

Five pieces. Visual guide: `docs/lean-harness.html`. Add a rule only after a real mistake, one line at a time.

| # | Piece | File | Kind |
|---|---|---|---|
| 1 | Rules in plain words | `CLAUDE.md` | advice |
| 2 | Guard hook (one PreToolUse hook, ~30 lines) | `.claude/settings.json`, `.claude/hooks/guard.mjs` | enforced in the session |
| 3 | Commands and agent | `.claude/commands/inspect.md`, `note.md`, `.claude/agents/inspector-reviewer.md` | on request |
| 4 | Pre-commit gate | `.githooks/pre-commit` (turned on by `npm install`) | enforced at commit |
| 5 | CI | `.github/workflows/build.yml` runs `npm test`, which includes the guard self-test | enforced on push |

## What the guard blocks (`.claude/hooks/guard.mjs`)

Exit 2 = blocked, and the reason goes back to Claude. Rules live in the `RULES` list at the top of the file.

* push to `main`/`master`, force-push
* skipping the pre-commit gate (`--no-verify`, `commit -n`, `REBUILD_NOT_NEEDED=`)
* merging a PR
* deleting or moving anything under `models/` (quarantine it instead)
* editing `blender/families/dropbox/_scripts/` (the person's scripts)

`.claude/settings.json` also keeps the `permissions` allow and deny lists (the deny list repeats the same bans).
Self-test: `node scripts/guard-test.mjs` (13 cases, part of `npm test`).

## What was dropped from the old harness (12/18)

These are now **advice in CLAUDE.md only**, no longer enforced: MDI first before a web search (`npm run mdi` still
works), pause after each phase (`/phase-done` and the edit lock are gone), the "rebuild after a family script edit"
reminder (the pre-commit `check-rebuilt.mjs` still enforces it), the Mac folder and Dropbox tool rules, the cloud
user-settings installer and the `hooks OFF` warning. The old files are in git history before this change.

## Limits

* Claude Code reads hooks when a session starts. A cloud thread that starts above the repo folder never loads
  `.claude/settings.json`, so the guard does not run there; the git pre-commit gate and CI still do.
* Add a rule: put one `[regex, reason]` line in `RULES`, add a good and a bad case to `scripts/guard-test.mjs`.
