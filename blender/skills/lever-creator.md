---
name: "lever-creator"
description: "Build a door lever trim (lever + rose) for Opening Builder from a dimensioned maker drawing, as a SPECS row in blender/families/lever_trim.py. Use for any lever model request; never trace from photos."
---

# Lever Creator

Follows docs/MODELING-METHOD.md (the approved method). If this skill and that doc disagree, the doc wins.

## Rule
A lever shape comes from a dimensioned maker drawing (template, parts manual, cut sheet) or it is not modeled.
Photos, videos and Design Lab renders only confirm a shape; they never set an outline or size. No dimensioned
drawing for the blade = skip the item and say so. (6 of 8 rejected models were photo/video traced.)

## Inputs
Maker, full catalog number as ordered, hand if handed. Decode it with the maker's How To Order page and
build only the parts the number names (no LN in the number = no LN rose). Finish comes from the number.

## Steps
1. Gather documents, MDI first. Record every value in the family SPECS row with document + page.
   A size no document gives is labeled `no document gives it:` (bevel sizes are usually this).
2. Existing family (`blender/families/lever_trim.py`; today a LEVERS dict, convert to CATEGORY/SPECS/PARTS/build on the first batch): add a SPECS row only. New family: one new script from
   the template in the method doc. Never a new script version or a `definitions/*.json`.
3. Read from the drawing: length, projection from door face, tip return, rose diameter and thickness,
   shank diameter, bar depth at shank and tip, elevation outline (dimensioned).
4. Build: `python blender/build_part.py job.json outdir` with shared obm_core tools (outline, turn, box, hole, bevel).
   Pick the section method by shape: flat blocky grip = extrude + shank union; round bar = sweep (no remesh,
   remesh bands); curved or tapered = loft with per-position sections (bend radius > section inner offset).
5. Tag parts: motion name on the lever (turns DOWN from the closed rest position); x-ray tag (shell/casing)
   on any part that hides others; every parts-manual item and fastener present or listed "not modeled" with a reason.
6. Pre-sheet gate (all five): sizes cited; all parts and fasteners; shapes from drawings only; visible surfaces
   clean (grip must stop at the shank, no coplanar black faces); motion starts closed and fasteners stay seated.
7. Render for the batch review sheet only (front-angle, x-ray, end-of-motion). Say plainly which values are guesses.
8. Stop. The person approves on the batch sheet; then one PR with approved models + keep-list rows.

## Conventions
- Inches (IN = 0.0254 m). Door face = plane Y=0, trim projects toward -Y; rose and shank concentric at x=0, z=0.
- Lever local axes: u along lever (0 = back edge of shank), v = projection, w = vertical.
- Name: `Maker_Series_Part_Hand_vNN`. Hand LH, RH or NA. Never overwrite an approved file; a change is a new _vNN
  and the keep-list swaps only after the person approves its render.
- Material: after any remesh, `materials.clear()`, append, and set every polygon material_index = 0 (else renders white).

## Lessons
- The grip is not uniform in elevation: widest just past the shank, bottom sweeping up toward the tip.
- Many levers hang mostly below the hub center; check where the blade sits on the hub from the drawing.
- Keep specs in data rows; do not rewrite the builder per lever.
- Short, non-technical replies; show a render whenever the shape changes.
