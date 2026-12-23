# Workflow: Claude Code on the Mac and the Claude project

GitHub is the shared hub, so both sides always work from the same code.

## Claude Code on the Mac: hands-on building

- Model and rebuild parts in Blender, one family or product at a time.
- Run the app and the Inspector locally (`npm run inspect`) to check models right away.
- Read the Master Document Index and documents; save finished models to iCloud Drive
  (`Claude/3D Builds Models/<manufacturer>/`; full path in CLAUDE.md, "Where things live").
- Push finished work to GitHub on its own branch and open a draft PR.

## The Claude project ("Opening Builder Models"): planning, research, oversight

- Finds documents (parts manuals, templates, videos) and records their ids.
- Keeps the goal and rules doc, the master parts catalog and the project notes current.
- Reviews pull requests and watches CI; tracks Verified / Modeled / Rejected.
- Runs long or parallel jobs that don't need the Mac (exports, batch checks).

## Keeping them in sync

1. **CLAUDE.md** holds the rules and key decisions, so Claude Code follows the same standard as the project.
   A new standing rule from the person goes into CLAUDE.md (or `docs/MODELING-RULES.md`) on the branch where it was given.
2. **Each Claude Code session ends by pushing a branch** (`claude/<topic>`) and opening a **draft PR** with:
   what changed, the documents and pages used (MDI ids), the Inspector counts before and after, and anything
   left as `not read yet:` or `ASSUMPTION`. The project reviews it and updates its notes. Only the person merges.
3. **Decide each task's home up front**, so the same part is never worked on in both places. Before starting,
   check the open PRs (`gh pr list` or the GitHub page) and branches; if a PR already covers the family, leave it.
4. Start each session from the latest `main` (`git pull`), and rebase or merge `main` into a long-lived branch before pushing.

## Session checklist (Claude Code)

1. Read CLAUDE.md. Confirm the task and that no open PR covers it.
2. `git checkout main && git pull && git checkout -b claude/<topic>`; `npm install`.
3. MDI first; decode the number; gather parts manual / instructions / template / catalog pages.
4. Build or fix the family script; rebuild its models; `npm run inspect`; `npm test`.
5. Update `docs/GOALS-CHECK.md` (and CLAUDE.md status if counts changed).
6. Commit, push, open a draft PR. Pause and tell the person what the next phase would be.
