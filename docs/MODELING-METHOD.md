# Hardware modeling method (final, person 12/18/2026)

The one way every new hardware model is made. Where an older rule in CLAUDE.md or docs/ disagrees, this wins.
Full write-up: "Hardware modeling method" doc, https://claude.ai/artifact/GbCRr33gDaFiexddMnMK5b

## Rule
A shape comes from a dimensioned maker drawing (template, parts manual, cut sheet) or it is not modeled.
Photos and videos only confirm a shape; they never set an outline or a size. (6 of the 8 models rejected 12/16
were levers traced from photos and a video frame; all 52 approved models followed this rule.)

## Inputs (from the person, one line per item)
Maker, full catalog number as ordered, hand if handed. Everything else is Claude's job.

## Steps
1. Claude proposes a batch of 10-20 items (one or two families); the person OKs it.
2. Decode each number with the maker's How To Order page; build only what the number names.
3. Gather documents (MDI first); every value goes in the family's spec table with document + page.
   A size no document gives is labeled `no document gives it`.
4. Existing family: add a SPECS row only. New family: one new script from the template below.
5. Build each item with `python blender/build_part.py job.json outdir`.
6. Pre-sheet gate (below). A failing item is listed "not ready" with the reason, not put on the sheet.
7. One review sheet PDF for the whole batch in project files: 6 models a page, each with number, catalog
   number, front-angle view, x-ray view, end-of-motion view.
8. The person marks approve/reject. Then ONE PR with only the approved models and their keep-list rows.
   Rejects get one fix and go on the next batch's sheet. No other PRs during a batch. The person merges.

## Family template: `blender/families/<family>.py`
- `CATEGORY`: the app's sidebar group.
- `SPECS`: one row per catalog item, every size with document + page.
- `PARTS`: every parts-manual item and fastener: name, item no., motion name, x-ray (shell, casing or none).
- `build(job)`: makes each part from SPECS with the shared obm_core tools only (outline, turn, box, hole, bevel)
  and returns the motions.
Job = `{family, spec, part_number, finish, hand, name}`; name = `Maker_Series_Part_Hand_vNN`.
A new size or function is a new SPECS row, never a new script or version file.

## Motion and x-ray
- Moving parts carry their motion name (`obm_moving`); the manifest lists each motion once (rotate or
  translate, axis, origin, range). Built position = door-closed rest. Levers turn down.
- Parts that hide others are tagged `shell` (nearly clear) or `casing` (half clear). Today x-ray is set by
  name patterns in src/models/xray.ts; the first batch moves that tag into the family script.

## The one quality bar
A model is done when the person approves it on a review sheet (it then goes in the keep list with its file
fingerprint). Before it may go on a sheet, all five pass:
1. Every visible size cites a document and page.
2. Every parts-manual item and fastener is there, or listed "not modeled" with a reason.
3. Every shape comes from a dimensioned drawing, built with the shared tools. No traced photo/video outlines.
4. Visible surfaces are clean (no creases or folds). Internal parts (springs, screws) are exempt.
5. Motion starts closed, and fasteners stay seated through the whole motion.

## Retired for new work (scripts behind approved models stay frozen, unchanged)
- Photo and video tracing of outlines.
- Stacked script versions (8205 v02/v03/v04, lever v03 layers): one script per family, edited in place.
- Building through `job.family_script` or `blender/definitions/*.json`: family script only.
- Overlapping skills (hardware-model-standard + creator skills): one skill holding this method.
- Status ladder (Verified / Modeled / Rejected, overlay approval check, status baseline): sheet approval only.
- Phase pauses and "proceed" gates; one-off PRs per model or fix.

## Decisions (person 12/18)
No dimensioned drawing = skip the item. Batch size 10-20. Claude proposes batches. The 8 Sargent LN levers
(built, never reviewed 12/16) go on the first sheet. Status ladder retired.
