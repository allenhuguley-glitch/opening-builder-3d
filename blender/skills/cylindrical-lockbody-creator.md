---
name: "cylindrical-lockbody-creator"
description: "Build a true-to-scale Blender and three.js model of a cylindrical (bored) lock set, e.g. Sargent 10X, with latch, strike, cylinder, push button and lever trim."
---

# Cylindrical Lock Body Creator

The lock body is the hub of a lock set and lever trim attaches to it. A set is lock body, latch, strike, inside and outside lever and rose, cylinder (if keyed) and push/turn button (if the function has one). Proven on Sargent 10XG05 Entry/Office, RH, 26D, LL trim, Dec 2026. Keep replies short and not technical.

## Before building
1. Read `~/Documents/Claude Master/Projects/Sargent 10XG05 Lock Body/state.md`. Keep a state.md for each new lock body project.
2. Ask only what is not already given: function, lever and rose, detail (exterior or full internals), hand and finish. Include latch, strike, cylinder and push button where the function uses them.
3. Read what the function does before modeling it. 10XG05: outside lever is locked by the push/turn button in the inside lever; push mode releases by key outside or lever inside; turn mode is released by hand; key retracts the latch; inside lever always retracts; guarded latch.

## Sources
Use the manufacturer's files through the user's Master Document Index (`Master Document Index.html` in Dropbox). Sargent documents open in the built-in browser at `https://www.sargentlock.com/en/view-pdf?id=AADSS<id>`.
- 10X parts manual: AADSS1182311 (A8287). Exploded view p.3, lockbodies p.4, spring housings p.6, roses p.7, latches p.8, strikes p.9.
- Door template: AADSS1181919 (A8294).
- 10X catalog: AADSS1182289. Lever and rose sizes p.6.
- Installation: AADSS1182335.
Recheck the revision before relying on a number.

## Conventions
Inches (IN = 0.0254). Outside door face Y=0, door runs to Y=1.75, spindle along Y at x=0, z=0.
**RH, seen from outside: hinges +X, lock edge -X, levers point +X.** LH is the mirror.

## Key dimensions (10X)
- Bore 2-1/8. Through-bolts 1-3/8 above and below the spindle. Backset 2-3/4 standard.
- Latch front 2-1/4 x 1-1/8, square corner, 1/8 in 2 bevel, screws 1-5/8 apart, 1/2 throw. Bevel faces outside.
- Strike 4-7/8 x 1-1/4, screws 4-1/8 apart, curved lip 1-1/4, centered on the spindle, 1/8 door gap. The deadlock plunger is held in by the strike.
- L lever: 4-1/2 long, 2-15/16 from door face, tip returns to within 1/2 of the door. B is 4-9/16, P is 5-1/16.
- L and G roses: 3-1/2 dia. L rose 5/8 thick.

## Build
Reuse the script, do not rewrite it: iCloud Drive `Claude/Opening Builder Models/_scripts/lockbody_sargent_10x_v01.py`. It takes its helpers from `lockbody_sargent_8205_v01.py` in the same folder, so keep both.
Remove all objects (or open an empty file in its own call). Then:
```python
import os
g = {}
exec(open(os.path.expanduser(SCRIPT_PATH)).read(), g)
g['build']()
# lock body alone: remove 'Lever Outside L', 'Lever Inside L', 'Rose Outside', 'Rose Inside', 'Trim'
g['export_js'](js_path, stem)
```
Build a second time without removing anything for the full set.
- The script is specific to 10XG05 RH LL (root name Sargent_10XG05_RH). For another function, hand or lever, copy it to a new versioned script and change the copy.
- Another lever: parent the outside lever to HubOutside and the inside lever to HubInside, roses under Trim. The inside lever is the outside lever mirrored across y = 0.875, not rotated. Lever-creator trim made for mortise locks has different sizes; check against the 10X catalog before reusing it.
- Another function: take its parts from the parts manual. Passage and privacy use a plain latch; privacy has no keyed cylinder.
- The script sets no camera or lights. Use setup_scene() from `Projects/Sargent Lever Builder/trim_parts.py`.

## Check before saving
- Render outside, inside, and cover-off views and look at them.
- Lever tips point toward the hinges and move down when turned.
- Latch retracts with each lever that should retract it, and with the key.
- Push button pushes and turns; the outside lever stays still when locked.
- Measure latch, strike, rose and lever against the sheets.
- Say which dimensions are estimates. Internal shapes, body size and lever cross-section have no published sizes.

## Finish (do before stopping)
1. Save .blend and three.js in iCloud Drive `Claude/3D Builds Models`, in the manufacturer's folder, as `MFR_Series_Part_Hand_v01` (e.g. `Sargent_10X_LockBody10XG05_RH_v01`; full set `Sargent_10XG05LL_Lockset_RH_v01`). Never overwrite; raise the version.
2. In the [Door hardware parts catalog](https://claude.ai/artifact/7NfAZT9JqLB2n38uwd1mG3), Parts sheet, find rows by ID (CY-, CI-, XLT- for Sargent 10X; SK-01 for the strike) or add the next free ID.
3. Update Status (Modeled when built; Verified only after checking the cut sheet and parts manual), Model file, Skill used, Script used, Notes.
4. Reply with the rows changed and the file names saved.