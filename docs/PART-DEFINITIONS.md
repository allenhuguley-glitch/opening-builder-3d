> **12/14 rollback (v0.26.0):** the skill scripts (blender/families/*.py) build every product again. The definition files remain only as the dimensions table shown with each model and as the base for a person's own dimension edits (ALT / new version); prove_definitions.py keeps them equal to the scripts. Drafting, metering and editing families were removed.

# Part definitions (part builder, step 1)

The part builder is a feature inside Opening Builder 3D. It builds new products of the named
manufacturers from real documents without a new Blender script per product. Design and decisions:
the "General part builder design" doc (approved 12/13).

## Files
- `blender/definitions/<family>.json` — one per product family. Data only:
  `params` (label, unit, required, words to find in documents, default), `specs` (per-product values
  read from documents), `derived` (formulas), `materials`, `templates`, `parts` (every parts-manual item:
  name, component, item, explode, moving, material, shape), `published` (validator checks), `motions`,
  `axes`, `estimates`, `source`, `reference_jobs`.
- `blender/obm_define.py` — the one builder. Shape operations: prism, box, revolve (closed or capped),
  cylinder, union, difference, intersect, each (repeat over a list), use (template), rotate, bevel.
  Values may be formulas (`"W/2 - S"`) over params, derived values and loop names, with a fixed set of
  math functions plus `stack_down`. No other code runs (formulas are checked before use).
- `blender/prove_definitions.py` — builds every reference job with the old family script and with the
  definition and fails unless parts, metadata, materials, manifest and published checks match and every
  surface is within 0.005" both ways. Runs in CI before the seed models are rebuilt.
- `blender/build_part.py` — uses the definition when its `status` is `active`, else the family script.
  The manifest records `built_from`.

## Converted (proven)
| Family | Reference jobs | Max deviation |
|---|---|---|
| hinge_5k (hinge-creator) | TA2714 4-1/2 US26D, US10B; T2714 5 x 4-1/2 plain | 0.000000" |
| plate | K1050 10x34, 8x46 | 0.000000" |
| threshold | 171A x 36, x 72 | 0.000004" |

Next families are converted only when they rebuild every existing model in the family the same way.

## Dimensions table and edits (step 2)
- The builder writes `values` into each manifest: every parameter with its value and where it came from
  (document, ordered, estimate, default, person, approved). Spec tables list `estimated_keys`.
- Generate 3D model passes `param_sources` so document values keep their page reference.
- Model panel > Dimensions: edit any value, then build. `src/models/edits.ts`:
  Verified model (Generate result Verified) → saved as `<name>-ALT<n>`, original untouched;
  otherwise → next version `_v<nn>`. The edit (old → new) is kept in the manifest (`edit`), added to the
  estimates, and listed in the Library. An edited model is never Verified. Tests: scripts/edits-test.ts.

## Proposals, approval, versions, rollback (step 3)
- `src/models/definitions.ts`: after a Generate build, values read from documents are compared with the
  definition. A different value (spec table, or the param default for families without specs) or an
  unknown product (`new_spec`) becomes a pending proposal with the document and page. Estimates are never proposed.
- Changes tab: approve or reject; approving makes version N+1 of the definition with every change listed.
  Restore makes a new version equal to an older one; nothing is deleted.
- Builds send the newest approved version inside the job (`definition`); build_part.py uses it.
  Prebuilt models are skipped for a family with approved versions. The desktop cache rebuilds whenever the job differs.
- Tests: scripts/definitions-test.ts (17 checks).

## Check this part (step 4)
- Model panel > Check this part: note (+ selected part). `src/check/check.ts`:
  1. Offline: validator FAIL/WARN, parts-manual gaps, values that are estimates/defaults (flagged when they
     match the note), estimates matching the note, selected part size and its published checks.
  2. Request (request.json, definition.json, screenshot) to Claude by the first available route:
     Claude Code on this computer (Rust `run_claude_code`, work folder AppData/checks/<id>, result.json),
     the Claude API with the user's key (`src/check/claude-api.ts`: claude-opus-5-5, adaptive thinking,
     web search + fetch, `submit_fix` tool, server-side fallbacks "default"), or the shared library folder
     `/Claude Master/Opening Builder Models/_library/checks/<id>/` for a Claude chat (Changes > Look for results).
  3. The result is validated (every change needs its document; complete definition or script), built as
     `<name>-CHECK`, shown beside the current model with all checks, and applied only on approval:
     Verified → alternate model; otherwise a new version of the definition or the family script
     (`job.family_script`, run by build_part.py). Rollback works the same way.
- Tests: scripts/check-test.ts (23 checks).

## Metered estimates (step 5)
- `src/research/meter.ts`. A missing value is scaled from the nearest part of the same family whose value
  came from a document: the definition's specs (minus `estimated_keys`) and Verified Generate results.
  Rules live in the definition: `params.<key>.meter` = `{by, method: ratio|offset|nearest, half?, index?}`.
  hinge_5k: T nearest by H; D ratio by H; S offset by W/2; holes ratio by H on the height only.
- Every metered value records the reference part, its value, the dimension and the ratio (`where`), shows
  orange, and keeps the model Modeled. No documented reference → the value stays empty (red) and Build is
  disabled until a value from a document is entered. Metered values are never proposed as definition changes.
- Tests in scripts/research-test.ts.

## Shared library sync (step 6; iCloud Drive since v0.52.0)
- `src/sync/library.ts` + Rust `sync_info`, `sync_read_machines`, `sync_write_machine`, `sync_write_once`, `sync_models`.
- Folder `iCloud Drive/Claude/Opening Builder Models/_library/` once `_library/machines` is there, else
  `<Dropbox>/Claude Master/Opening Builder Models/_library/` (`src-tauri/src/folders.rs`, tests in the same file):
  - `machines/<computer>.json`: each computer's whole library (definition versions, proposals, fixes, edits,
    Generate results). Only that computer writes its own file, so there are never two writers on one file.
  - `definitions/<family>/<version id>.json|.py`: readable copy of every approved version, written once
    (a different file under the same name is saved beside it as `-conflict-N`, never over it).
  - `models/<name>/<finish>/`: built models, copied to whichever side lacks them (a build cache; a newer build
    of a different job replaces the older one).
  - `checks/<id>/`: Check this part requests for a Claude chat (step 4).
- Every version has a lasting `id`, its `parent` and its `machine`. Merge keeps everything: versions by id
  ordered by date and renumbered from the bundled version (both computers show the same numbers); proposals
  and fixes by id (a decision beats pending; approved vs rejected = kept approved + conflict); edits by name
  (same name, different edit: the later one becomes `<name>-<computer>`); Generate results newest wins.
- Two versions made from the same parent on different computers are a conflict: the later one is active,
  the Changes tab lists it and Restore picks another. Conflicts marked Understood stay dismissed.
- Sync runs at start and a few seconds after any change; Changes > Shared library > Sync now (it shows the folder in use).
- Tests: scripts/sync-test.ts (two computers, 20 checks).

## Converted families (step 7; stopped by choice 12/13, revisited 12/13 one family at a time; complete in v0.20.0)
- Now definitions (proven against their old scripts in CI): closer_351, closer_281, closer_dc8000, lever_trim
  (plus hinge_5k, plate, threshold from step 1). Max deviation 0.00004" (DC8000), the rest 0.000000".
- lock_ml2000 (v0.17.0): 6 reference jobs (ML2051/52/53/20/10/60, RH and LH, three finishes), deviation 0.
  Retired in v0.47.0 (12/15): the ML2051 v02 mechanism (hollow case, parts that drive each other) made the table stale,
  as lock_8200 was retired in v0.42.0; the skill script families/lock_ml2000.py is the source of truth.
  Adds `tag_rules` (parts-manual item, description, manual part number, explode, moving, internal and
  source per part name; the parts_check list is built from them), `manual_items`, `mirror_x` (left hands
  are a mirror of the right) and `published_present_only`. Formula function `join(sep, items)`.
- lock_8200 (v0.18.0): the mortise-lockbody-creator skill script ported part by part; 7 reference jobs
  (8205 RH/LH, 8204, 8206 LH, 8213, 8231, 8238; three finishes), deviation 0.000001" max, and all 8 seed
  models' manifests unchanged. Template values (lock body, cylinder and thumbturn heights, screw spacings,
  strike) are parameters, so the dimensions table can change them. Adds operations `helix` (coil springs),
  `warp` (the raked lock front), `mirror` (the 8238 inside cylinder), prism `axis` Y / X / Zm (built in
  metres like the skills, so exact booleans see the same numbers), formula `track_euler` (wire springs),
  cleanup `smooth_sharp` and `repair`, material `recolor.rename`, and published `if`.
- lock_10x (v0.19.0): the cylindrical-lockbody-creator skill script ported part by part; 4 reference jobs (body
  and LL set, RH and LH, freewheel 2-1/4 door body), max deviation 0.00008" (the remeshed L lever), both seed
  manifests unchanged. Adds `tube` (wound return springs), loft `metres`, decimate ratio by `faces`, manual
  items as a formula and rule part numbers like "{body_pn}" (the lockbody number depends on the order).
- exit_80 (v0.20.0): the exit-device-creator skill (exit_lib.py) plus the 80 Series parts-manual parts
  (exit_80_manual.py) as one definition: 20 device models (rim, mortise, surface and concealed vertical rod;
  80 and PE80; wide and narrow stile) in E/F/J/G rails, and the P700 WEx trim with the program's own lever.
  11 reference jobs (both hands, three finishes, with and without bottom rods and trim cylinder), max deviation
  0.000008", all 3 seed manifests unchanged. The device table, rail table and parts-manual part numbers are
  data; the cover, rail, rod-case, guide, touch-pad and escutcheon profiles are generic loft-ring functions in
  `blender/obm_profiles.py` (xd_rings, cyl_rings, crowned_rings, narrow_rings, section, rod_case_rings,
  rod_guide_rings, rounded_pad_rings, escutcheon_rings). Also adds `family_part` (one part of another family,
  e.g. the lever), `move`, part `skill_finish` (live bevel + weighted normals as the skill leaves them),
  `sharp_rings`, formatted item / mfr_pn, material `swap` and `motions_present_only`.
- Every family is now a definition (step 7 complete). families/*.py stay only as the proof reference:
  prove_definitions.py rebuilds each old script and the definition and compares them in CI., exit_80 / exit_80_manual (exit device skill). New products in these families go
  through Check this part, which can return a fixed family script for approval.
- Builder vocabulary added for these: `data` tables, `reject` rules, `specs_by` (one spec table per ordered
  option, e.g. lever and rose), part `if`, `location`, `rotation`, `scale`, `internal`, `smooth_shade`;
  operations sweep, join, remesh, smooth (optionally weighted to a region), decimate, loft, finish, faces
  (per-face materials and shading), weighted_normal, mirror_z; formula functions rounded_rect,
  strap_outline, elbow, bezier, circle, hull, prism_secs, swing_linkage, swing_pose; fixed materials that
  take the ordered finish (`recolor`); `poses` (part placements at door angles from a solver); cleanup
  `fill_holes`. Formulas are evaluated with their values as globals so list comprehensions see them.

## Family editor (step 8)
- Script tab > Part families (`src/family/editor.ts` logic, `src/family/panel.ts` screen). Open any definition
  family, or New family (empty: one box, or a copy of an existing family). Sections: General (description,
  source, file-name parts, estimates), Values, Products (one row per product, values from its documents),
  Parts (name, component, item, material, moving, explode, and the shape as operations with Replace / Wrap
  pickers), Materials, Derived values, Tables, Templates, Checks, Motions, and the whole definition as JSON.
- Check: offline structure check (known operations and their fields, materials, template names, checks that
  measure real parts, unknown names in formulas, products missing required values). FAIL blocks save and build.
- Build (desktop): a product is built in Blender from the draft (the draft travels in the job; nothing saved).
  Save makes version 1 of a new family (`new_family`) or the next version with every change listed
  (`diffDefinitions`); restore and Dropbox sync work as for every family. "Build and add to Library" builds from
  the saved version and lists the product in the Library (`obm.family.builds`, synced).
- Names: MFR_Series-Product_Part_Hand_v01 from the family's naming fields. Skill-script family ids are reserved.
- Tests: scripts/family-editor-test.ts (every bundled definition passes the check; a test family is made,
  saved, versioned, restored, synced, named). CI then builds that family in Blender and measures its published
  sizes (blender/check_family_job.py).

## Draft families from Generate (v0.21.0)
When Generate 3D model runs for a product that no family builds (e.g. Best 45H), `src/research/draftfamily.ts`:
1. picks the family of the same kind to start from (mortise lock -> lock_ml2000, cylindrical -> lock_10x, exit -> exit_80, surface closer -> closer_dc8000, ...);
2. reads each of its inch dimensions from the product's documents by label (template first), keeping document, page and line;
3. keeps the starting family's documented value for anything not read, marked as an estimate with where it came from;
4. draws the product's function (or other ordered code) as the starting family's code with the same catalog words (Best "N Passage" -> ML2010 "Passage or Closet");
5. removes the starting maker's part numbers (the new maker's parts manual has to give them).
The draft is built as a preview; it becomes a family (version 1, new_family) only when the person presses Approve. Kinds with no family to start from say so plainly.

Documents come from the Master Document Index first: `parseMdi` reads its records (`{"i","k","t","b","url"?,"u"?,"dn"?}`), builds each link the way the page's linkFor does, maps brand codes with its BRANDNAME table, and resolves local copies next to the index.
