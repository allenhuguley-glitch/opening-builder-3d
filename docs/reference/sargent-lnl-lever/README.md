# Sargent LNL lever, v05 (rebuilt from scratch 12/19/2026)

Model: `models/Sargent_LNL_Lever_RH_v05` (lever + LN rose + the shared Sargent LN trim kit); lockset `Sargent_8205-LNL_Lockset_RH_v04` uses it.
Script: `blender/families/lever_sargent_lnl.py` (new, standalone, no code from the earlier lever scripts). Person's request 12/19: start over, check the catalog dimensions, use the Design Lab website for a good front view.

## Sizes (SARGENT 7800/8200 catalog 90115, MDI 1004639, p.11)
| value | printed | model (measured from the glb) |
|---|---|---|
| L lever length, shank back edge to tip | 5 in | 5.000 |
| projection from door face | 2-3/8 in | 2.375 |
| tip from door face | 5/16 in | 0.3125 |
| LN rose | 2 dia x 5/16 | 2.000 x 0.3125 |

Picture: `lnl_v05_dimensions.png`.

## Plan outline (catalog p.11)
Traced from the L plan drawing (`catalog_p11_L_plan.png`, horizontal axis true at 68 px/in; the vertical axis is drawn about 19% stretched, so the
printed 2-3/8 and 5/16 set the vertical scale). Stem removed (it is the round shank, 1.12 wide = r 0.56). Flat faces snapped to 2.375 / 2.012, smoothed.

## Elevation (front view) from the ASSA ABLOY Design Lab (shape only; no document gives it)
- Viewer: `https://designlab.frontend-assaabloy.com/sargent/?door=2` (the Sargent Hardware Visualizer): Mortise Lock, Escutcheon/Rose LN, Lever L, "Front Closeup".
- The viewer is a video stream and its camera is clamped about 20 degrees off straight-on (rose ellipse ratio 0.936, camera on the right). The capture
  `designlab_front_L.jpg` was scaled so the lever is the catalog's 5 in long (101 px/in) and the 20.6 degree angle and the bar's depth shift were taken out.
- Read: top and bottom edges of the bar (it hangs mostly below the hub axis), round hub end (r 0.545), accurate to about 0.04 in.
- Picture: `lnl_v05_vs_designlab.png` (Design Lab / model rendered at the same angle and scale / outline on the Design Lab frame).

## Flags (guesses and conflicts)
- Elevation heights, hub-end radius, bar thickness off the stretched plan drawing, edge rounding 0.045, rose edge 0.06: no document gives them.
- Design Lab draws the LN rose about 2.7 in across against a 5 in lever. The catalog (p.11) says 2 in and the Studio Collection catalog p.22 prints 2-1/8 in. The catalog 2 in is used.
- Design Lab's neck (shank) measures r about 0.47; the catalog stem 1.12 wide gives r 0.56, which is used.
