# CLAUDE.md: Opening Builder 3D

The operating contract for every Claude Code session on this repo. Each rule lives in one place: this file for how
to work, [docs/MODELING-RULES.md](docs/MODELING-RULES.md) for how to model, [docs/INSPECTOR.md](docs/INSPECTOR.md)
for the checks, [docs/HARNESS.md](docs/HARNESS.md) for the guards. What the person says in the session wins; a new
standing rule goes into the one file that owns it, on the branch where it was given. Old versions: `docs/archive/`.

## What this program is

A Mac desktop program (Tauri 2 + TypeScript + three.js, Blender as the 3D engine) that builds real, named
manufacturers' door hardware in 3D, true to scale and true to their documents, checks it, and exports it to the
person's Opening Builder ([docs/OPENING-BUILDER-HARDWARE.md](docs/OPENING-BUILDER-HARDWARE.md)). No AI is needed to run it.

## Operating rules

1. **The repo is the only source of truth.** Status comes from `npm run inspect`, never from memory, notes or old
   counts. This file holds no status counts on purpose.
2. **Never invent a dimension, part or citation.** If no document gives a value, label it (`no document gives it:` or
   `not read yet:`, see MODELING-RULES A4).
3. **Never delete or overwrite a model, never write an approval the person did not give, never push to main, never merge.**
   Failing models go to `models/QUARANTINE.json`; Dropbox copies move to `_rejected` only with the person's OK.
4. **Only the person approves renders**, in their own words; ask by product family.
5. **Never weaken a check, tolerance, reference, node list, label or the baseline to get a pass.** Say what fails.
   `npm run baseline` only for a drop that is meant, with every lowered model named in the PR.
6. **Work straight through.** No phase pauses and no "proceed" prompts. Ask only when a real decision or a missing
   document blocks the work; otherwise make the assumption, label it `ASSUMPTION`, and carry on.
7. **One task per branch and PR.** Branch `claude/<topic>`, open a draft PR; check open PRs first so a task is never
   worked twice. Run the tests that cover what changed; CI runs the rest.
8. **Report** what changed, what was tested, what failed and what remains, in short plain words.

## Where the work happens

The person works on their **local Mac** until further notice: Claude Code opens this repo there, GitHub is the shared
hub. Build the Mac installer only when the person asks (Actions > build > Run workflow, or a version tag).

- Master Document Index (MDI): `~/Library/CloudStorage/Dropbox/Claude Master/Master Document Index.html`
  (`npm run mdi -- <maker> <terms>` searches it together with docs/DOCUMENT-NOTES.md).
- Models and renders (Dropbox): `~/Library/CloudStorage/Dropbox/Claude Master/Opening Builder Models/`
  (`_scripts/` = the person's own scripts, never edited; `_rejected/`).
- Skills (how each family is built): `blender/skills/*.md` are the master copies; scripts in `blender/families/*.py`.
  Never edit `blender/families/dropbox/_scripts/`. Per-product skill notes: `~/Documents/Claude Master/Projects/<product>/`.

## Program structure: builders never judge their own work

| Box | Job | Code |
|---|---|---|
| 1 Documents | MDI, manuals, templates, catalogs; cited values | `src/research/`, `src/io/docs.ts`, `src/data/` |
| 2 Part numbers | How To Order decoding into the component list | `src/catalog/` |
| 3 Builders | One Blender skill script per family | `blender/`, Rust `generate_model` |
| 4 Inspector | The **only** code that sets Verified / Modeled / Rejected | `src/inspect/` |
| 5 Assembly + code | Openings per install instructions; ADA/IBC/NFPA | `src/assembly/`, `src/validate/code.ts` |
| 6 Viewer | Display, animate, x-ray; read only | `src/ui/viewer.ts`, `src/models/` |
| 7 Export | Opening Builder asset pack | `src/export/obpack.ts` |
| 8 Release gate | Nothing ships unless the Inspector passes it | `.github/workflows/build.yml`, `.githooks/pre-commit` |

Never write `status`/`verified` into a manifest or anywhere in `src/` outside `src/inspect/`. More: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Build and test

```bash
npm install                     # also turns on .githooks (pre-commit release gate)
npm run dev                     # browser at http://localhost:1420
npx tsc -p .                    # type check
npm test                        # validators, self-tests, model checks, Inspector
npm run inspect                 # every model's status and reasons (the truth for status)
npx tsx scripts/inspect-models.ts --only=<name>   # one model
python blender/build_part.py job.json outdir      # build one model
python blender/build_seed_models.py models        # rebuild every shipped model
```

After editing a family script: rebuild every model of that family, re-run `npm run inspect`, re-render what you
ship, and commit the rebuilt `models/*.glb` + `*.json` with the script (the pre-commit hook checks this).

Model files: `MFR_Series-Part_Kind_Hand_vNN` (`.glb` + `.json` manifest + `.blend`) in `models/`; hand `NA` when not
handed; finishes are materials, not separate models. Verified models are locked: edits save as `-ALTn`, others as a new `_vNN`.
