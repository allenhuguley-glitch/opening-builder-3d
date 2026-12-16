# Armstrong outside lever: lever-creator skill drafts (12/16)

Not a model yet: two draft builds for the person to choose between. Both use catalog 45300 p.ML2000.30 sizes
(length 4-1/2, projection 2-5/8, A rose 2-1/4) and run in Blender 5.x with the person's Sargent Lever Builder scripts
(`~/Documents/Claude Master/Projects/Sargent Lever Builder/`, trim_parts.py + lever_loft.py).

- `armstrong_loft_spec.py` + `run_loft.py`: loft method (neck, bend, blade as one surface), Design Lab front outline
  (blade hangs below the hub). Reads as a pipe elbow from the front.
- `armstrong_extrude.py` + `run_ext.py`: extrude + shank union + remesh method, Design Lab outline measured 12/16:
  the blade's rounded hub end sits about 0.6 behind and 0.45 below the spindle. The shank stub above the blade is
  not in Design Lab yet.
- `Armstrong_skill_review.png`: both references and the extrude build.

Open question for the person: Design Lab and the catalog photo disagree on where the blade's rounded hub end sits.
Earlier v04 (Design Lab, hung under the shank) and v05 (catalog photo, centred) were both rejected.
