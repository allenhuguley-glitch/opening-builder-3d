---
name: "lever-creator"
description: "Build a door lever trim (lever + rose) for Opening Builder from a dimensioned maker drawing plus a straight-on front view, as a SPECS row in a lever family script. Use for any lever model request. Stop and ask if no straight-on source exists."
---

# Lever Creator

Follows docs/MODELING-METHOD.md. If this skill and that doc disagree, the doc wins. This skill was rewritten 12/19/2026
from how Sargent LNL lever v06 was approved after nine rejected attempts (write-up: project files `lever-lessons/`).
**12/20/2026: the LNA v07 method below is the person's approved standard** ("this is approved and should be the standard").
Reference implementation: `blender/families/lever_sargent_lna_v07.py` (Sargent_LNA_Lever_RH_v07). The older
`lever_sargent_lnl.py` (v06, plan prism x elevation prism) looked right from the front and wrong when rotated in 3D.

## Core rule: two outlines, each from a real source
A lever is the intersection of two outlines. Each must come from a source, never from a fit made afterward.
Standing rule: **shape from a straight-on picture, dimensions from the catalog.**
1. **Plan (top view: length, projection, tip return, stem width)**: the maker's dimensioned drawing (catalog, template,
   cut sheet, parts manual). The printed numbers set the scale. Drawings are often stretched in one direction: trust
   only printed dimensions, trace the rest between them.
2. **Elevation (front view: the outline seen facing the door)**: the real shape comes from a **straight-on front view**
   (person decision 12/19: a straight-on picture is an accepted source for the real shape, and the catalog supplies
   the dimensions applied to it). Scale it so the lever equals the catalog length. A dimensioned elevation drawing
   beats it if one exists. Heights read from the picture are labeled `no document gives it:` (shape; the catalog
   dimensions are cited normally).
3. **Never use for an outline**: an angled photo, a catalog beauty shot, a video frame, or a viewer that cannot reach
   straight-on (Sargent Design Lab clamps about 20 degrees off; the "correction" for that angle is a guess and caused the
   v05 rejection). Such pictures may only confirm a detail after the outline is built.
4. **No straight-on source = STOP.** Do not build a first draft. Tell the person plainly what is missing and ask for a
   straight-on front view (or a dimensioned elevation). If sources disagree, ask which wins before building.

## The v07 standard (12/20/2026): build the 3D shape, not two prisms
- **Plan from the catalog**: arm depth along the whole length, bend position, stem width, projection, tip distance
  from the door. Read the plan drawing for depth: the A lever is a flat blade about 1.0 deep along its full length,
  not a tube. Never guess depth from an angled viewer (v1 guessed 0.4-0.5 at the tip and was wrong).
- **Heights from the straight-on picture**, scaled from the lever's own catalog length (A: 5 in = 134 px/in).
  Cross-check: the hub dome measured in the picture must match the catalog stem width (0.88 vs 1.0 here).
- **Build** as a swept rounded-oval (superellipse, exponent about 2.8) along an **analytic centerline**: round shank,
  quarter-circle bend (radius is a labeled guess), straight arm. Do not sweep a traced plan outline: it twisted
  the shank and kinked the bend. Round the tip with a cap; smooth heights along the path lightly.
- **Multi-angle pictures** from the person (below, above, three-quarter) confirm the 3D shape: render the model from
  the same angles and compare side by side.
- **Approval sheet** (one sheet, shown once): front view with the outline overlaid on the person's picture; front and
  top views with catalog dimensions marked; angled views from below and above beside the person's pictures; an
  isometric. Include the list of guessed values.

## Inputs
Maker, full catalog number as ordered, hand. Decode with the maker's How To Order page; build only parts the number names
(no LN in the number = no LN rose). Finish from the number. Check docs/DOCUMENT-NOTES.md and the MDI first.

## Procedure
1. **Gather and record.** Catalog length, projection, tip return, rose diameter and thickness, stem width, each with
   document + page (+ MDI id). Where two documents give different values (e.g. rose 2 vs 2-1/8), the catalog number
   named in the order wins; list the conflict in the model's estimates and in the reply.
2. **Get the straight-on view** (rule 2). Open it, confirm it is truly straight-on (rose looks circular, lever edges
   horizontal, no visible side faces). If it is not, stop and ask.
3. **Scale** the picture from the lever's own length (pixels per inch = pixels / catalog length), not from the rose.
   Note the rose size the picture implies; if it differs from the catalog, keep the catalog value and ask which the
   person wants (offer a job option to draw the other size).
4. **Read the elevation** as top and bottom edge heights about the hub axis at 8-12 stations, in inches. Join them with a
   monotone smooth interpolation (PCHIP), never polynomial fits (fits hide bumps that show up as uneven top/bottom
   curves). Where the rose hides an edge, interpolate and label it.
5. **Tie the hub end to the shank.** The blade's hub end is centered on the rose/shank axis and wraps it (half-ellipse
   or half-round, width = stem width). It must never hang below the axis or sit beside it: that reads as "sliding off".
   Check where the blade sits on the hub in the front view before building (some levers sit below center; use what
   the straight-on view shows).
6. **Build** with one family script and a SPECS row: plan prism intersect elevation prism, small edge rounding, round
   shank unioned. No voxel remesh and no heavy smoothing passes (150 passes made Armstrong v04 melt; remesh makes bands).
   Command: `python blender/build_part.py job.json outdir`. Loft or sweep only when the plan and elevation cannot
   describe the shape (curved, tapered levers).
7. **Checks on the built file** (measure the file, not the script): length (+/- 0.02), projection, tip return, rose
   diameter and thickness, hub end centered on the axis, lever stops at the shank (no grip inside the rose).
8. **Overlay before showing anything.** Render straight-on at the picture's scale and draw the model outline over the
   person's picture. Show four panels: their picture, my render, my outline on their picture, and the same with the
   rose at the picture's size. Fix every visible mismatch first. A smoothness check passing does not prove the shape.
9. **Tags**: lever motion turns DOWN from the closed position; x-ray tag on parts that hide others; every parts-manual
   item and fastener present or listed "not modeled" with a reason; moving parts and fasteners stay seated.
10. **Show once, plainly.** One new `_vNN` per round, with the overlay sheet and a list of guessed values. Lead with
    the outcome. Do not push several versions in a row for the person to sort through.
11. **Approval.** Keep the file out of keep-list.json until the person approves the render. Then add it to keep-list in
    the same PR. Never change an approved model in place.

## Label as guesses (every time)
`no document gives it:` for: elevation heights read from the person's picture, parts hidden by the rose, hub-end
ellipse height and hidden neck radius, bar thickness taken from a stretched plan drawing, edge rounding, rose edge
rounding, center bore, and any size the pictures imply that the catalog does not print. Say these in the reply.

## Conventions
- Inches (IN = 0.0254 m). Door face = plane Y=0, trim projects toward -Y. Rose and shank concentric at x=0, z=0.
- Lever axes: u along lever (0 = back edge of shank), v = projection, w = vertical. RH lever points toward -X; LH is mirrored.
- Name `Maker_Series_Part_Hand_vNN`. A change is a new `_vNN`; older rejected versions are removed from the PR only
  with the person's OK or when never approved.
- After any remesh: `materials.clear()`, append, set every polygon material_index = 0.
- Put the overlay and reference images in docs/reference/<lever>/ with a README stating scale and sources.

## Mistakes that got levers rejected (do not repeat)
- Outline from an angled picture, or "corrected" for the angle by eye.
- Outline from a polynomial fit; smoothing a bad outline instead of fixing the outline.
- Two sources disagree and the builder silently picks one (ask).
- Hub end not tied to the shank axis.
- Showing a render before overlaying it on the reference.
- Guessing arm depth or thickness from an angled viewer instead of the catalog plan.
- Sweeping a traced plan outline (twist and kink); use the analytic centerline.
- Approving from front views only: the v06 levers passed the front check and failed in 3D.
- Guessing a new shape after each rejection instead of asking what is wrong.
