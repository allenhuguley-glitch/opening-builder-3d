# Sargent LNL lever, v06 (rebuilt from scratch 12/19/2026; current version v06)

Model: `models/Sargent_LNL_Lever_RH_v06` (lever + LN rose + the shared Sargent LN trim kit); lockset `Sargent_8205-LNL_Lockset_RH_v06` uses it.
Script: `blender/families/lever_sargent_lnl.py` (new, standalone, no code from the earlier lever scripts). Person's request 12/19: start over, check the catalog dimensions, use the Design Lab website for a good front view.

## Sizes (SARGENT 7800/8200 catalog 90115, MDI 1004639, p.11)
| value | printed | model (measured from the glb) |
|---|---|---|
| L lever length, shank back edge to tip | 5 in | 5.000 |
| projection from door face | 2-3/8 in | 2.375 |
| tip from door face | 5/16 in | 0.3125 |
| LN rose | 2 dia x 5/16 (p.11) | 2.000 x 0.3125 |

Picture: `lnl_v06_dimensions.png`.

## Plan outline (catalog p.11)
Traced from the L plan drawing (`catalog_p11_L_plan.png`, horizontal axis true at 68 px/in; the vertical axis is drawn about 19% stretched, so the
printed 2-3/8 and 5/16 set the vertical scale). Stem removed (it is the round shank, 1.12 wide = r 0.56). Flat faces snapped to 2.375 / 2.012, smoothed.

## Elevation (front view): the person's straight-on view, 12/19 (v06)
- v06 used the Design Lab view, which is clamped about 20 degrees off straight-on; the person rejected it (the lever looked like it was sliding off the shank). v06 uses the person's own straight-on picture, `person_front_view.png`.
- Scale: the lever is the catalog's 5 in long, tip to shank back edge, which gives 156.2 px/in. Top and bottom edges read per column (about 0.03 in); the first 1.5 in are hidden by the rose, so they are interpolated.
- The hub end is a half ellipse (0.503 across x 0.532 high) centered on the rose/shank axis, so the lever wraps the axis; the neck behind it (r 0.47) is hidden.
- Pictures: `lnl_v06_vs_front_view.png` (the person's view / model at the same scale / outline on it), `lnl_v06_render.png`.

## Flags (guesses and conflicts)
- Heights, hub-end shape, bar thickness off the stretched plan drawing, edge rounding 0.045, rose edge 0.06: no document gives them.
- Rose size: the picture shows 2.77 in across (the catalog's 2-3/4 O rose size); the catalog prints LN rose 2 in (p.11), Studio catalog p.22 2-1/8. v06 uses the catalog 2 in (the model checks require it); job option `rose_dia=2.75` draws the picture size (shown in the last panel of lnl_v06_vs_front_view.png).
