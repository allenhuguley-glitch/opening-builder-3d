# Sargent LNA lever (A lever on the LN rose), v04, built 12/19/2026

Model: `models/Sargent_LNA_Lever_RH_v04` (the older `_v01` is untouched; v02 and v03 were unapproved drafts, replaced by v04). Script: `blender/families/lever_sargent_lna.py`
(reuses the helpers of `lever_sargent_lnl.py`). Method: `blender/skills/lever-creator.md` (straight-on picture sets the shape, catalog sets the dimensions).

## Sources
- Plan (top view): SARGENT 7800/8200 catalog 90115 (MDI 1004639) p.11, A lever plan drawing, traced in `blender/families/data/sargent_std_levers_p11.json`.
  Printed: length 5, projection 2-15/16, tip 1-15/16 from the door. The drawing's vertical axis is stretched, so v is rescaled linearly so the bar's inner face is the printed 1-15/16 and the outer face 2-15/16.
- Elevation (front view): `person_front_view.png`, the person's straight-on Design Lab picture of the A lever on the L rose (12/19). Scale 167.8 px/in from the lever being 5 in long (tip to shank back edge). Bar edges read at 14 stations, joined with a monotone smooth curve.
- Design Lab camera: the viewer would not orbit from my side (drag did nothing), so the person supplied the straight-on view.

## Checks on the built file
Length 5.000, projection 2.934 (printed 2.9375, tolerance 0.02), rose 2.0 x 0.3125, no open edges. Inspector: Modeled (same open items as LNL v06: overlay approval, plan-outline check not wired for this family).

## Guesses and conflicts (all labeled `no document gives it:` in the model)
- Bar heights read off the picture (about 0.03 in); the bar rises above the hub axis and returns down at the tip, as pictured.
- Hub end: half ellipse 0.50 across (catalog stem half width) x 0.43 high. The picture shows 0.45 across, so it overshoots the picture's hub end by about 0.05 in so the lever is the catalog's 5 in.
- Bar plan thickness (about 1.0 in) and tip shape come from the traced, stretched drawing; only the printed heights are exact.
- Edge rounding 0.04 (bar), 0.06 (rose): guesses.
- Rose: the picture shows about 2.55 in across (Design Lab standard L rose); the catalog prints LN rose 2 in and standard L rose 3-1/2 in (p.11). Catalog LN 2 in used (person: the catalog is correct); job option `rose_dia=2.55` draws the picture's size.

`lna_v04_vs_front_view.png`: the person's picture / my render / my outline on the picture / with rose circles. `lna_v04_render.png`: my render.

## Smoothness (v04)
The traced plan outline had pixel steps and the edge table had one bad reading next to the rose edge. v04 smooths the plan outline (Gaussian over arc length, extents restored to the printed sizes) and builds the bar's top and bottom edges as C2 cubic splines through 20 stations. Renders: `lna_v04_render.png` (front, Cycles) and `lna_v04_render_3q.png`.

## v04 (person 12/19: tip rounded, lever slightly thinner)
Tip end is a half ellipse (0.1 in long) in the front view; the bar height is 88% of the picture's (thin=0.88 about the bar's center line, fading to full size at the hub). The "thinner" reading is a guess (front-view height, not top-view depth, because the printed projection and tip heights fix the depth). Tell me if depth was meant.

## v05 (12/19): smooth round bar
Person: "Revise. Notice the smoothness of the edges" (angled Design Lab photo: round tube, round neck, rounded tip).
- Lever is now a swept oval section along the catalog p.11 centerline; plan width from the catalog top view, front-view height from the straight-on picture, 12% thinner, blunt rounded tip. No sharp edges anywhere.
- Guesses (`no document gives it:`): oval section (character from the angled photo, not measured), 12% thinning, tip shape, hub end 0.50 in across, 0.03 in lift of the centerline to reach catalog projection 2-15/16, rose 2 in (catalog) vs ~2.55 in in the picture.
- Not shown: green overlay (the silhouette rasterizer gave a jagged outline); compare side by side in lna_v05_vs_front_view.png.
- v04 removed (not approved). keep-list.json untouched.

## v06 (12/19): thicker again
Person: "Smoothing it made it too thin". v06 = v05 with the thinning removed and the bar height raised 22% over the table read from the picture, so the rendered bar matches the picture's measured bar height (about 57 to 62 px against 61 to 67 px at 167.8 px/in). Round edges kept. The 22% is a guess (`no document gives it:`). v05 removed (not approved).
