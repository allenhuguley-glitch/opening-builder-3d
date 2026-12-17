# Curved sweep lever (maker unknown): review v01, 12/17/2026

Built from one photo the person uploaded (`source_photo.png`). Not yet a program model: nothing is in `models/`
until the person approves the shape and says whether the maker is known.

- Builder: `blender/families/lever_photo.py` (lever-creator loft method: superellipse sections along neck, bend
  and blade). Spec `curved_sweep`; trace `blender/families/data/lever_photo_curved_sweep.json`.
- The photo is an angled product shot (~40 deg off straight-on: the flat base face shows as a 0.77 ellipse), so
  the section heights are fitted in that view. Outline gap at the photo's angle: 0.015" average, 0.12" max (base face).
- Estimates (no document): base 1.12" dia (sets the photo scale), hence 5.5" hub to tip; projection 2.5";
  blade thickness 0.72" -> 0.22"; tip return 0.30"; neck length and the plan (top) view. No rose, spindle or screws.
- Scripts used for the sheet (run with the `bpy` module): `trace.py`, `render_review.py`, `ov.py`, `sheet.py`.
