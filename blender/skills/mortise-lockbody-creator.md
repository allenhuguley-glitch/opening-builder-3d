---
name: "mortise-lockbody-creator"
description: "Build a true-to-scale Blender and three.js model of a mortise lock body (e.g. Sargent 8200) with strike, cylinder and thumbturn, and pair it with lever trim into a full lock set."
---

# Mortise Lock Body Creator

The lock body is the hub of a lock set. Lever trim from the lever-creator skill attaches to it. A set is lock body, inside and outside lever trim, cylinder (if keyed), thumbturn (if the function has one) and strike. Proven on Sargent 8205 Office/Entry, RH, 26D, Dec 2026. Keep replies short and not technical.

## Before building
1. Read `~/Documents/Claude Master/Projects/Sargent 8205 Lock Body/state.md`. Keep a state.md for each new lock body project.
2. Ask only what is not already given: function, detail (exterior or full internals), hand, finish, extras (strike, cylinder, thumbturn, armor front, screws), lever design.
3. Read what the function does before modeling it. 8205: key retracts the latch and locks or unlocks outside trim, thumbturn locks or unlocks outside trim, inside lever always retracts, auxiliary deadlatch, no deadbolt.

## Sources
Use the manufacturer's files through the user's Master Document Index (`Master Document Index.html` in Dropbox). Sargent documents open in the built-in browser at `https://www.sargentlock.com/en/view-pdf?id=AADSS<id>`.
- 8200 Lockbody Parts Manual: AADSS1014667 (A4741). 8205 is PDF page 4. It gives the parts list and exploded view.
- Templates: A8399 bolt positions, 7057 door prep, 7059B turn lever.
- ANSI curved lip strike: AADSS1055593.
Recheck the revision before relying on a number.

## Conventions
Inches (IN = 0.0254). Outside door face Y=0, door runs to Y=1.75, lever spindle at x=0, z=0.
**RH, seen from outside: hinges +X, lock edge -X, levers point +X.** LH is the mirror. This overrides the lever-creator line that says an RH lever points -X.

## Key dimensions (8200)
- Case 4-3/32 deep from the front face, 5-31/32 high, 27/32 thick. Backset 2-3/4. Case z -1.172 to 4.797.
- Armor front 1-1/4 x 8, centered z 1.797, 1/8 in 2 bevel. Armor screws 6-3/8 apart, front mounting screws 7-1/4.
- Latch centerline 11/32 below front center, 1 high, 3/4 throw. Deadlatch projects 1/2.
- Cylinder 3-7/8 above the lever, thumbturn 2-15/32 above. 1-1/8 mortise cylinder, standard traced keyway from trim_parts.py.
- Strike 4-7/8 x 1-1/4, screws 4-1/8 apart, center 3/8 above front center, 1/8 door gap. The deadlatch is held in by the strike when the door is closed.

## Build
Reuse the script, do not rewrite it: iCloud Drive `Claude/Opening Builder Models/_scripts/lockbody_sargent_8205_v01.py`.
In Blender, start from an empty scene in its own call (the build fails if the file is reset in the same call). Then in one call:
```python
import os
g = {}
exec(open(os.path.expanduser(SCRIPT_PATH)).read(), g)
g['build']()
g['export_js'](js_path, stem)   # lock body alone: save the .blend and export before pairing
g['pair'](lnl_blend_path)       # LNL lever and rose on both sides
```
- LNL source: `~/Documents/Claude Master/Projects/Sargent LNL Trim/Sargent_LNL_trim.blend`. It is left-handed, so pair() mirrors it for RH.
- The script is specific to 8205 RH with LNL (root name Sargent_8205_RH). For another function, hand or lever, copy it to a new versioned script and change the copy.
- Another lever: parent the outside lever to HubOutside and the inside lever to HubInside at the MOUNT_Lever* positions, roses under Trim. Check which way the source lever points first. The inside lever is the outside lever mirrored across y = 0.875, not rotated.
- Another function: take its parts from the parts manual page (deadbolt, toggle, extra cylinder and so on).
- The script sets no camera or lights. Use setup_scene() from `Projects/Sargent Lever Builder/trim_parts.py`.

## Check before saving
- Render outside, inside, and cover-off views and look at them.
- Lever tips point toward the hinges and move down when turned.
- Latch retracts with each lever that should retract it, and with the key.
- Measure case, front, latch and strike against the sheets.
- Say which dimensions are estimates. Internal part shapes have no published sizes.

## Finish (do before stopping)
1. Save .blend and three.js in iCloud Drive `Claude/3D Builds Models`, in the manufacturer's folder, as `MFR_Series_Part_Hand_v01` (e.g. `Sargent_8200_LockBody8205_RH_v01`; full set `Sargent_8205LNL_Lockset_RH_v01`). Never overwrite; raise the version.
2. In the [Door hardware parts catalog](https://claude.ai/artifact/7NfAZT9JqLB2n38uwd1mG3), Parts sheet, find rows by ID (ML-, MI-, CC-, SK- for Sargent 8200) or add the next free ID.
3. Update Status (Modeled when built; Verified only after checking the cut sheet and parts manual), Model file, Skill used, Script used, Notes.
4. Reply with the rows changed and the file names saved.