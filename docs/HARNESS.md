# Claude Code harness

What is turned on when Claude Code opens this repo. Everything lives in `.claude/` and `.githooks/`; `npm install`
turns the git hooks on, and the session-start hook turns them back on if they were switched off. The previous,
longer version (with the phase gate) is in `docs/archive/HARNESS-2026-12-16.md`.

## Guards (`.claude/settings.json` -> `.claude/hooks/harness.mjs`)

Blocked in every session, under every tool name that reaches the models (Bash, Edit/Write, the Mac folder tools
`mcp__remote-devices__*`, the Dropbox connector):

* pushing to `main` (any spelling: `main`, `HEAD:main`, a plain `git push` while on main), plain force-push, merging a PR;
* skipping the pre-commit release gate (`--no-verify`, `-n`, `REBUILD_NOT_NEEDED=1`): the person only;
* deleting or moving a model (`models/*`, Dropbox `Opening Builder Models/`): quarantine it instead. Through the
  Dropbox or folder tools a model copy may move into `_rejected` only right after a message from the person that
  approves it ("yes ... _rejected"); the OK lasts one message;
* editing the person's own scripts (`blender/families/dropbox/_scripts/`, Dropbox `_scripts/`).

Shell commands are parsed into words before they are checked, so text a command only carries (a commit message, an
`echo`, a `grep` pattern, a heredoc) never trips a guard. `bash -c "..."`, `env`/`sudo` prefixes and `git -C <dir>`
are looked through.

Two reminders, not guards:

* **MDI first (hook 6)**: a web search or fetch is blocked until `npm run mdi -- <maker> <terms>` has run once in the
  session. That command prints the matching docs/DOCUMENT-NOTES.md rows and Master Document Index records.
* **Rebuild after a script edit (hook 9)**: after editing a `blender/` script, one reminder to rebuild, re-render and
  inspect its models. The git pre-commit hook enforces it (`scripts/check-rebuilt.mjs`).

Removed 12/16 (person: no phase pauses): the phase gate (hook 8, `/phase-done`, "proceed"), and the session-start
Inspector run (it loaded all 68 models on every start; run `npm run inspect` when you need status).

## Commands and agent

* `/inspect [model]`: runs the Inspector and summarizes in a few lines.
* `/note <product> | <document (MDI id)> | <page> | <value>`: adds a row to docs/DOCUMENT-NOTES.md.
* `inspector-reviewer` agent (read-only): checks one model against its documents and the rules.

## Git pre-commit gate (`.githooks/pre-commit`)

When a commit touches `models/`, `blender/`, `src/inspect/` or `src/validate/`: the rebuild check, the Inspector
self-test and the Inspector on the shipped models. In a Claude session it also warns `hooks OFF` when the guards
above did not run in the last 30 minutes (`node .claude/hooks/harness.mjs status`).

## Where the guards load

* **Mac** (the person's setup from 12/16): Claude Code opened in the repo folder loads `.claude/settings.json` itself.
  Run `npm install` once so the git hooks are on.
* **Cloud sessions** start in the folder above the repo, so the repo settings don't load by themselves. `npm install`
  runs `.claude/hooks/install-user-hooks.mjs`, which copies the hooks and deny rules into `~/.claude/settings.json`
  with absolute paths; they load from the next session start, or from the first one if the environment's setup
  script runs `npm install`.

## Tests

`scripts/harness-test.mjs` (in `npm test` and CI) feeds the hook known-bad and known-good tool calls under every tool
name, including commit messages and heredocs that only mention a blocked command, and checks the matcher routes
every tool name to the hook.
