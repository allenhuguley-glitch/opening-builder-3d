# CLAUDE.md: Opening Builder 3D

Read this first in every Claude Code session on this repo. It holds the person's standing rules. Long detail lives in
the linked `docs/` files. When this file and an older note disagree, this file wins; when the person says something
new in the session, the person wins (then update this file in the same branch).

## What this program is

A Mac + Windows program (testing phase 12/16: CI builds the Mac app only) (Tauri 2 + TypeScript + three.js, Blender as the 3D engine) that builds **real, named
manufacturers'** door, frame and hardware products in 3D, true to scale and true to their documents, assembles
openings per installation instructions, checks code compliance, and lets anyone view, explode, x-ray and animate
them. It is not a generic part designer. Internet is allowed (to fetch documents); no AI is needed to run it.

### The charter (person, 12/14). These add to the original 12/12 goal; they never replace it
1. **Accuracy**: every model is built to the utmost accuracy the manufacturer documents allow, and checked against them.
2. **Rejection**: a model that fails point 1 is rejected and removed (removal only with the person's approval).
3. **Design that prevents errors**: code and structure catch a missing or mis-modeled part automatically.
4. **Buildable**: each model carries the weight of a finished product: every part, hidden part and fastener.
5. **Trust**: true to real products, so beginners and experts can trust it like disassembling the product in the field.

Full goal (13 original items + dated decisions): [docs/MODELING-RULES.md](docs/MODELING-RULES.md#goal) and the
person's doc "Opening Builder 3D: goal and rules" (https://claude.ai/artifact/S2UuMkaedkffEyz2F82CJK).

## Modeling rules (always)

**New models follow [docs/MODELING-METHOD.md](docs/MODELING-METHOD.md) (person, 12/18/2026).** Where a rule in this file
disagrees with it (phase pauses, Verified/Modeled status, per-model PRs), the method wins.

Full list with dates and examples: [docs/MODELING-RULES.md](docs/MODELING-RULES.md).

- **MDI first.** Look in the Master Document Index before any other source; search the web only when it has nothing, and record which.
- **Decode, then gather.** Decode the catalog number with the maker's **How To Order** page. Build only components whose code is in the number (no LN in the number = no LN rose). Option parts (53-, WS-) only when named.
- **Locksets include trim unless the number is body only.** Body and trim are separate files, combined when the number calls for both.
- **Document order**: parts manual, then installation instructions, then template, then catalog/cut sheet. Installation instructions beat the catalog when they differ (e.g. Pemko FM screws). Photos and videos confirm shape only; they never set a dimension.
- **Parts manual check on every model**: every item on the manual page is a tagged part, or listed "not modeled" with an allowed reason. The Sargent 80 Series chassis page (assembly 68-4261 / 68-6075, items 1-20 + 68-2143 screw pack + 649 strike) is the bar for "complete".
- **No parts manual?** (flat goods like kick plates, extrusions like thresholds/weatherstripping, butt and continuous hinges): the cut sheet, template, catalog and installation instructions are the standard.
- **Every fastener on every model**, right count, size and head, from the parts manual and installation instructions (catalog as backup).
- **Real internals**, not boxes (closer body under the cover, mounting brackets). Arms/brackets take the ordered finish. Moving parts start in the door-closed position; levers animate **down**.
- **Record what you read; reread only when it isn't recorded** (person 12/15). When a value is read from a document, record the MDI id, page and value in the model's source list and in [docs/DOCUMENT-NOTES.md](docs/DOCUMENT-NOTES.md). Before opening a document, check those notes first; reopen it only if the value isn't there.
- **Every value cites document + page (+ MDI id).** Anything else is an estimate, labeled with one of two prefixes:
  `no document gives it:` (allowed on Verified; e.g. undimensioned internals drawn from the manual's shape, scaled so parts work together when animated) or
  `not read yet:` (a to-do; blocks Verified). Unlabeled counts as "not read yet".
- **Blender models only** in the program. A stand-in is a translucent labeled placeholder, never shown as finished.
- **Shape, not just sizes** (person 12/15, lever lesson): a model's shape must match its document drawing (scaled to the printed sizes; where they disagree the numbers win and the gap is shown on the overlay) and its visible surfaces must be smooth. Inspector checks 13 (outline vs drawing), 14 (creases/folds), 15 (**no Verified without the person's approval of the overlay render**). Since v0.50.0 checks 13-15 cover **every kind**, and check 16: every fastener stays on its part in every animation pose. Every new check is re-run on all Verified models; failures drop to Modeled. See [docs/MODELING-RULES.md](docs/MODELING-RULES.md) E.
- **Never loosen a check, tolerance, reference, node list or label to make a model pass**, and never record an approval the person did not give. Report the failure instead (inspectors, reviewers and builders alike).
- **Only the Inspector sets status.** Never write `status`/`verified` into a manifest or anywhere in `src/` outside `src/inspect/`.
- **Verified models are locked.** Edits save as `-ALTn`; other edits save as a new `_vNN`.
- **Never delete or remove a model without the person's approval.** Failing models go to `models/QUARANTINE.json` (hidden); iCloud (and old Dropbox) copies move to `_rejected`, never deleted.
- **Skill scripts are the source of truth** (`blender/families/*.py`, skills in `blender/skills/*.md`). Do not edit `blender/families/dropbox/_scripts/` (unchanged copies of the person's scripts).

## How to work

- **Pause after each phase** and wait for the person to say "proceed". Say what the next phase is and stop Use `/phase-done <next phase>`: it locks edits until the person says "proceed".
- **Cloud threads** (the person works only in Claude cloud + git, 12/16): the project's cloud environment runs `npm install`, which turns on the git gate and the Claude guards. If a commit or `/phase-done` prints `hooks OFF`, run `npm install` and say so in the report.
- **No-regression gate**: CI fails when any model loses status or a check it passed (`models/STATUS-BASELINE.json`). Only rewrite it (`npm run baseline`) when the drop is meant, and name every lowered model in the report; the PR lists them for the person.
- **Harness** ([docs/HARNESS.md](docs/HARNESS.md)): `npm run mdi -- <maker> <terms>` before any web search (notes + MDI in one step), `/note` to record a value, `/inspect`, the `inspector-reviewer` agent. Hooks block pushes to main, merges, model deletes and skipping the pre-commit gate.
- **Make assumptions, label them `ASSUMPTION`, ask only when blocked.** The person prefers few questions.
- **One family or product per branch.** Before starting, check that the task isn't already open elsewhere (open PRs, the project notes). See [docs/WORKFLOW.md](docs/WORKFLOW.md).
- **End every session by pushing a branch** (`claude/<topic>`) and opening a **draft PR**. Never push to `main`, never merge.
- Update [docs/GOALS-CHECK.md](docs/GOALS-CHECK.md) at the end of each step, in the same commit. Bump `package.json` version for a release-worthy change (`vX.Y.0: what changed; N Verified / N Modeled / N Rejected`).

## Program structure: eight boxes

Builders never judge their own work. Each box has one job:

| Box | Job | Code |
|---|---|---|
| 1 Documents | MDI, manuals, templates, catalogs; cited values | `src/research/`, `src/io/docs.ts`, `src/data/` |
| 2 Part numbers | How To Order decoding into the component list | `src/catalog/` |
| 3 Builders | One Blender skill script per family | `blender/` (families, fasteners.py, obm_core.py), `src/check/newfamily.ts`, Rust `generate_model` |
| 4 Inspector | **Only** box that sets Verified / Modeled / Rejected | `src/inspect/inspector.ts`, `src/research/doclists.ts`, `estimatekinds.ts`, `evidence.ts` |
| 5 Assembly + code | Openings per install instructions; ADA/IBC/NFPA checks | `src/assembly/opening.ts`, `src/validate/code.ts` |
| 6 Viewer | Display, animate, x-ray; read only | `src/ui/viewer.ts`, `src/models/` |
| 7 Export | Opening Builder Hardware tab asset pack; never Rejected | `src/export/obpack.ts` |
| 8 Release gate | Nothing ships unless the Inspector passes it | `.github/workflows/build.yml`, `.githooks/pre-commit` |

Inspector checks and the gate: [docs/INSPECTOR.md](docs/INSPECTOR.md). Architecture: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## How this program feeds the Opening Builder

Full notes: [docs/OPENING-BUILDER-HARDWARE.md](docs/OPENING-BUILDER-HARDWARE.md).

- **The Opening Builder** is a separate single-file HTML app: an outer page (schedule, project file) with Door, Frame
  and Hardware builders and a Real World view in iframes. Repo copy: `reference/opening-builder/` (v72 = the person's
  original, v73 = v72 + pack slots). The newest version is the person's copy in Dropbox `/Claude Master`: edit it
  here, then the person saves it back there (the container can't upload to Dropbox).
- **Link = an asset pack file**, format `ob-hw-pack` version 1, opened in the Hardware tab with *File > Open asset
  pack*. Packs are **per project** (decided 12/13); nothing from this program is baked into the Opening Builder HTML.
- **Export**: `src/export/obpack.ts` (box 7). In the app: Assembly tab > Opening Builder > *Export for Opening
  Builder*. Command line: `npx tsx scripts/export-ob-pack.ts --schedule <project or schedule .json> [--out x.hwpack]`.
  Schedule lines are matched by manufacturer + catalog number through `RULES`; only lines the model really is
  get mapped (others keep the tab's own shape). A Rejected model is never exported. Test: `scripts/obpack-test.ts`.
- **Two product kinds in a pack**: *fit* (threshold, sweep, continuous hinge: stretched to the tab's box) and *slot*
  (`slot` + `set` in the same layout and anchor as the tab's built-in `hwmesh.<slot>`: hinge, plate, exit), so the
  tab's own placement, sizing, handing and Real World swing are reused. Slots need v73, made by
  `node scripts/patch-opening-builder-pack-slots.cjs <v72.html> <out.html>`; older versions ignore slots.
- **Exported today (main, v0.50.0): 4 of 68 models.** McKinney TA2714 4-1/2 x 4-1/2 hinge v01 (slot `hinge`; other sizes
  stay built-in), Rockwood K1050 kick plate v02 (`plate`), Pemko 171A threshold v01 (fit), Sargent 8800-F rim exit v02
  (`exit`; PE/HC/WS/NB/LP/LS/LR 88xx excluded). Status doesn't matter (all 68 are Modeled today); only Rejected is skipped.
- **Not exported yet**: every other hinge (TA2714 5x4.5, TA2314/2772/2774/2895, QC, T4A, MPB, 1502, Hager BB1279),
  Pemko FM continuous hinges (the tab already takes `conthinge` as a fit product: only a rule is missing), closers
  (351, 281, DC8210: need the `closer351` / `arms351` layout), levers and lock bodies (Sargent LNL + A-W, 8200, 10X,
  CR ML2000 + ML2051: need the `trim8200` layout and a lock case slot), PE8800-F v02 and P704 trim (no rule).
  Open goal: the exporter should cover every modeled product generically, not one rule per model.

## Build and test

```bash
npm install                     # also turns on .githooks (pre-commit release gate)
npm run dev                     # browser at http://localhost:1420
npx tsc -p .                    # type check
npm test                        # validators, self-tests, model checks, Inspector
npm run inspect                 # every model's status and reasons (the truth for status counts)
npx tsx scripts/inspect-models.ts --only=<name>   # one model
npm run desktop:dev             # desktop window (needs Rust)
```

Blender (Python 3.13 + `pip install bpy scikit-image`, or Blender's own binary):

```bash
python blender/build_part.py job.json outdir        # one model; job = {"family","spec"/"design",...,"part_number","finish","name"}
python blender/build_seed_models.py models          # rebuild every shipped model (job list is in that file)
python blender/prove_definitions.py                 # dimension tables still equal the skill scripts
python blender/check_key_order.py
```

After editing a family script: rebuild every model of that family, re-run `npm run inspect`, and re-render any
render you ship. CI (push to any branch) runs all of the above, rebuilds every model and runs the Inspector on the rebuild.

## Files and naming

- Model files: `MFR_Series-Part_Kind_Hand_vNN` (e.g. `Sargent_8200_LockBody8205_RH_v03`, `McKinney_TA2714-4.5x4.5_Hinge_NA_v01`). `.glb` + `.json` manifest (+ `.blend`) in `models/`. Hand `NA` when not handed; LH/RH and inside/outside trim are separate files. Finishes are materials, not separate models.
- Rejected models: `models/QUARANTINE.json` (hidden) or `models/_rejected/` (removed with approval, to remodel).

## Where things live (on the Mac)

- **Master Document Index (MDI)**: `~/Library/CloudStorage/Dropbox/Claude Master/Master Document Index.html` (records in page scripts; `src/research/docindex.ts` `parseMdi` reads them). Local PDF copies the MDI links as `_MDI Local Copies/` exist on the person's PC only.
- **Finished models go here (person 12/23/2026)**: iCloud Drive `Claude/3D Builds Models/<manufacturer>/` (`~/Library/Mobile Documents/com~apple~CloudDocs/Claude/3D Builds Models/`), in the folder for that manufacturer. Never save them to Dropbox anymore.
- **Older models, scripts and the app's library (iCloud Drive, person 12/22/2026)**: `~/Library/Mobile Documents/com~apple~CloudDocs/Claude/Opening Builder Models/` (in Finder: iCloud Drive > Claude > Opening Builder Models; `_scripts/` = the person's build scripts, `_rejected/`, `state.md`).
  - The person is copying the folder over from Dropbox. If a file isn't in iCloud, look in the old place, `~/Library/CloudStorage/Dropbox/Claude Master/Opening Builder Models/`, and say so. The copy may also sit one level deeper (`Opening Builder Models/Opening Builder Models/`).
  - Only the models moved. The MDI, `_MDI Local Copies/` and the Opening Builder HTML stay in Dropbox `Claude Master`.
  - The desktop app (v0.52.0) syncs `_library/` (and "Check this part" requests) in iCloud once `_library/machines` is there, else in Dropbox (`src-tauri/src/folders.rs`). Older builds only know Dropbox.
  - Cloud sessions reach iCloud only through the attached Mac; the Dropbox connector can't see it.
- **Skill state notes**: `~/Documents/Claude Master/Projects/<product>/` (e.g. Sargent 8205 Lock Body, Corbin Russwin Mortise Levers with `cr_levers.py`).
- **Opening Builder** (separate HTML app, Hardware tab uses our asset pack): `reference/opening-builder/`; saved copy in Dropbox `/Claude Master`.
- Reading maker PDFs and videos (Sargent / Corbin Russwin view-pdf, YouTube transcripts): [docs/MODELING-RULES.md](docs/MODELING-RULES.md#reading-documents).

## Status (12/15) and open work

`main` = v0.43.0: **51 Verified / 8 Modeled / 0 Rejected** (`npm run inspect` is always the current truth). PRs 9 and 10
merged 12/15 (LNL + CR ML2000 levers; 8200 lock bodies with a working mechanism, Inspector check 12, notes for every
mortise lock in [docs/MORTISE-LOCKS.md](docs/MORTISE-LOCKS.md)); PR 8 closed (its LNL work came in through PR 9).
Merged 12/15: PR #4 (DC8210 rebuild), #5 (this file), #6 (hooks 6, 8, 9 and Inspector checks 3, 4).
PR #7 (Blender MCP bridge, branch `claude/epic-goldberg-mgfei0`) is open from another session; **do not touch it**.
Job list with ready prompts: the person's "Claude Code console" page (https://claude.ai/artifact/RukU6GoSPBaqcAmQYhY5H9).

Open, in the person's recommended order, one per session after checking it isn't taken:
1. (done in v0.41.0) Sargent LNL lever.
2. (done in v0.41.0) Corbin Russwin ML2000 levers; still open: re-trace Dirke/Essex/Princeton (CR parts manual is MDI 1048101; its lever x rose page is p.55).
3. (done in v0.43.0) Sargent 8200 lock bodies 8206/8213/8231/8236 Verified (trim one side kit read, A7772-8 MDI 1055246 p.2); v0.44.0: all 8 rebuilt as v03 with the #41 cylinder to catalog 90106 p.7, so the 8238's two cylinders fit.
4. (done in v0.45.0) McKinney QC4/8/12 eyelets: template 55438 (MDI 1253376), not 55450 (that is QC x MM).
5. Sargent 8800-F: 2 values not read yet; chassis table 68-4261/68-6075 + 649 strike + 68-2143 screw pack.
6. Rockwood K1050 beveled edges (catalog MDI 1014778 p.75). 7. Hager BB1279: 1 value. 8. ML2051 lock body: 14 sizes not from a document.
PE8800-F and P700 trim: done in v0.48.0 (PE8804 F device + P704 WE L trim, both Verified to PE80 manual AADSS1234154; other PE functions, rails and levers not modeled yet).
New work: asset pack export for every modeled product;
Sargent A/B/E/F/J/P/W levers; door and frame (no skill yet: a new kind needs the person's approval).

When talking to the person: short messages in plain words, pause after each phase, few questions.
