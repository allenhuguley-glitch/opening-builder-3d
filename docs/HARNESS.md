# Claude Code harness (v0.40.0)

What is turned on when Claude Code opens this repo on the Mac. Everything lives in `.claude/` and `.githooks/`;
`npm install` turns the git hooks on, and the session-start hook turns them back on if they were switched off.
Hook numbers follow the hooks draft (https://claude.ai/artifact/FDgDbAeFquNy89vuq5DRVx).

## Always on (`.claude/settings.json` -> `.claude/hooks/harness.mjs`)

| When | What it does |
|---|---|
| Session start | One line: Inspector counts, branch, phase gate state. Warns when on `main`. |
| Before a web search or fetch (hook 6, MDI first) | Blocked until `npm run mdi -- <maker> <terms>` has run in the session. That command prints the matching `docs/DOCUMENT-NOTES.md` rows (values already read) and the Master Document Index records, so a document is reopened only when the value isn't recorded. |
| `/phase-done <next phase>` (hook 8, phase gate) | Closes the gate: edits, commits, pushes and Blender builds are blocked until the person's message contains "proceed". Reading, tests and the Inspector still work. |
| After a family script edit (hook 9) | Reminds once: rebuild, re-render and inspect the models that script builds. The git pre-commit hook enforces it (`scripts/check-rebuilt.mjs`): a staged `blender/families/<x>.py` needs its models' `.glb` + `.json` staged too, including families that import it. |
| Guards | Blocked: pushing to `main`, plain force-push, merging a PR, skipping the pre-commit gate (`--no-verify`, `REBUILD_NOT_NEEDED=1`, person only), deleting or moving a model (quarantine it instead), editing `blender/families/dropbox/_scripts/`. |

Permissions: tests, the Inspector, `npm run mdi`, Blender builds, git add/commit/branch and draft PRs run without
asking. State (phase gate, per-session marks) is kept in `.claude/state/` (not committed).

## Commands and agent

* `/inspect [model]`: runs the Inspector and summarizes in a few lines.
* `/note <product> | <document (MDI id)> | <page> | <value>`: adds a row to `docs/DOCUMENT-NOTES.md` (rule 12/15).
* `/phase-done <next phase>`: ends a phase, reports, pauses for "proceed".
* `inspector-reviewer` agent (Opus, read-only): checks one model against its documents and the rules.

## Inspector checks 3 and 4 (`src/inspect/partnumber.ts`)

* 3, only what the number names: a body-only number (`(lock body)`, ML2000 `LL`) carries no trim parts (levers,
  roses, escutcheons, thumbturns, parts "with lever trim"); option parts (53-, WS-, 12-, 16-, 59-) only when named.
* 4, locksets include trim unless body only: a lockset number that names trim has a lever (or knob) and a rose
  (or escutcheon).
* Both are WARN for now (status unchanged), like checks 1 and 2 at rollout. At v0.40.0 check 3 warns on
  9 lock bodies: ML2051 and the eight 8200 bodies carry lever spindles marked "with lever trim", and 8205 also
  the thumbturn, its rose and screw. Next step (person decides): move those parts to the trim files, then make
  3 and 4 failures.

## Guards in every session (render gate step 1, 12/16)

* **Why the hooks were off in cloud threads.** A claude.ai project thread starts Claude Code in `/home/claude`, the
  folder above the repo, so Claude Code never loads the repo's `.claude/settings.json` (CLAUDE.md still loads, on
  demand). The git gate was off too until something ran `npm install`.
* **Fix.** `npm install` runs `.claude/hooks/install-user-hooks.mjs` (`prepare`). On every machine it sets
  `core.hooksPath` to `.githooks`. In a cloud session only (`CLAUDE_CODE_REMOTE` set) it also copies the hooks and
  deny rules into the user settings `~/.claude/settings.json`, with absolute paths and `HARNESS_ROOT` pointing at the
  repo. On the Mac it does nothing more, because Claude Code opens the repo and loads the hooks itself.
* **Limit.** Claude Code reads hooks when a session starts, so the copy works from the next session. For it to be on
  from the first message, the cloud environment's setup script must run `cd opening-builder-3d && npm install`
  (a project setting, not repo code).
* **"hooks OFF".** Every hook call stamps `.claude/state/hooks-on`. `node .claude/hooks/harness.mjs status` says
  `hooks ON` when a hook ran in the last 30 minutes. The pre-commit gate (in a Claude session) and `/phase-done`
  print `hooks OFF` when the guards are not running, so a thread knows.
* **More tool names.** The PreToolUse matcher also covers the Mac folder tools (`mcp__remote-devices__*`) and the
  Dropbox tools. For those: no deleting anything under `Opening Builder Models` or `models/`; no writing the person's
  `_scripts/`; moving a model only into `_rejected`, and only right after a message from the person that approves it
  ("yes ... _rejected"); a Mac shell command gets the same checks as Bash.
* **CI.** `build.yml` fails when `npm ci` leaves `core.hooksPath` unset, and runs `scripts/harness-test.mjs`, which
  feeds the hook known-bad and known-good tool calls under every tool name and checks the matcher routes them.

## Mac setup

`npm install` (sets `core.hooksPath` to `.githooks`). The MDI is read from
`~/Library/CloudStorage/Dropbox/Claude Master/Master Document Index.html`; set `MDI=/other/path` if it moves.
