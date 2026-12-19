# Sargent LNP lever (P lever on the LN rose), v02, built 12/19/2026

Model: `models/Sargent_LNP_Lever_RH_v02` (lever + LN rose + shared Sargent LN trim kit). Script: `blender/families/lever_sargent_lnp.py`.
Method: `blender/skills/lever-creator.md` (straight-on picture sets the shape, catalog sets the dimensions).
v01 (`models/Sargent_LNP_Lever_RH_v01`) is untouched: it was built from the angled ASSA ABLOY Design Lab view, which the 12/19 rule rejects as an outline source. It stays as approved.

## Sources
- Plan (top view): SARGENT 7800/8200 catalog 90115 (MDI 1004639) p.11, P lever plan drawing, traced in `blender/families/data/sargent_std_levers_p11.json`.
  Printed: length 5-1/2, projection 2-1/2, tip 5/16 from the door. Stem (below v 1.95 at the hub) removed: the round shank replaces it.
- Elevation (front view): `person_front_view.webp`, the person's straight-on picture of the P lever on the LN rose (sent 12/19).
  Checks: the rose reads as a circle (429 px tall by 408 px across the visible part, centre at x 787.5 y 295.5), lever edges level.
  Scale 140.45 px/in: the lever is the catalog's 5-1/2 in, tip (x 108) to shank back edge (x 880.5).
  Top and bottom edges read at 11 stations (u 0.56 to 5.0 in); the first 1.5 in are under the rose, interpolated (PCHIP).
- Overlay: `lnp_v02_vs_front_view.png` (picture / model render / outline on the picture with rose circles), `lnp_v02_render_front.png`, `lnp_v02_overlay.png`.
  Model edges match the picture to within 0.011 in at every station.

## Checks on the built file
Lever length 5.487 (tolerance 0.02), projection 2.5, tip 0.3125, rose 2.0 x 0.3125, no non-manifold edges.

## Conflicts (the reply and the model's estimates list them)
- Rose size: the picture's rose reads 3.05 in across (against the 5-1/2 in lever); the catalog prints LN rose 2 in (p.11). The catalog 2 in is used. Job option `rose_dia=3.05` draws the picture's size.
- Hub centre: the picture puts the shank axis 0.66 in from the lever's back edge; the catalog plan puts it at 0.54 in (`hub_u`). The model uses the catalog 0.54; the back edge matches the picture.

## Guesses (`no document gives it:`)
Bar heights from the picture (about 0.02 in), hub end as a half circle 0.54 in, bar plan thickness from the stretched plan drawing, edge rounding 0.045 in, rose edge rounding 0.06 in, rose screw spacing, center bore 5/8 in, neck radius 0.47 in.

## Smoothness status (not passed yet)
Inspector check 14 fails on this model with 26 folds on the lever and 9 on the adapter plate (the shared kit). The same check fails on the LNP v01, LNW v01 and LNL v06 models, so the cause is in the shared lever pipeline (the shank junction and face shading), not this lever's outline. The glTF normals look shared across edges that the geometry bends by more than 60 degrees. Fixing that needs its own change; the check itself is not to be loosened.
Check 13 (plan outline) is not wired for the `lever_sargent_lnp` family in `src/validate/shape.ts` (HANDLE_NODES), the same as the LNA v04 model.
Check 15 (overlay approval): not yet approved by the person.

## v03 (12/19): plan outline smoothed
- Spec `LNP3` in `lever_sargent_lnp.py`: the v02 plan resampled by arc length, Gaussian-smoothed (sigma 0.04 in, wrap-around), with the printed length span, projection and tip kept. Elevation and everything else as v02.
- Renders: `lnp_v03_preview_front.png`, `lnp_v03_preview_34.png`. The side banding in the three-quarter view is gone; faint vertical bands remain on the front view near the middle and the hub.
- Inspector: lever length 5.4781 at first (tip shortened by smoothing) fixed by restoring the span to 5.487. Folds rose from 26 (v02) to 101 on the lever: the check counts edges, not what the eye sees, and smoothing the plan did not reduce it. Not approved; check 14 still fails.
- v02 is untouched. Not approved: overlay (check 15) pending the person.
