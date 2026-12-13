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
     web search + fetch, `submit_fix` tool, server-side fallbacks "default"), or Dropbox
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
