---
name: "lever-creator"
description: "Build a true-to-scale Blender model and isometric render of a door lever trim (lever + rose) from manufacturer cut sheets and photos, e.g. Sargent LNL."
---

# Lever Creator

Builds a true-to-scale 3D lever trim (lever + rose) in Blender through the Blender MCP, renders an isometric view, and saves everything to the user's project folder. Proven on Sargent LNL (L lever, LN rose), Dec 2026.

## Before building
1. Read the project's `state.md` if it exists; keep it updated (done, decisions, file locations, next step).
2. Ask (AskUserQuestion) only what the sheets don't answer:
   - Handing (RH / LH / both sides through a door)
   - Missing dims (grip height, bar thickness, shank dia): estimate from photos, or user supplies
   - Finish (26D, 32D, 10B, plain)
   - Extras (lever + rose only, dimension callouts, door plane)
3. Check that Blender is reachable (`execute_blender_code` with a trivial call). If the connection is refused, ask the user to open Blender and start the MCP add-on server.

## Blade outline source (learned Dec 14, Corbin Russwin ML2000)
- Trace the blade's front (elevation) outline from a straight-on view, never from catalog photos, which are shot at an angle and make the blade come out tapered and warped.
- For ASSA ABLOY brands (Sargent, Corbin Russwin), use ASSA ABLOY Design Lab (designlab.frontend-assaabloy.com), which shows each lever on its rose from the front. Design Lab is for visualization only and its camera has some perspective (about 0.04" error), so take the OUTLINE from it and the SIZES (length, rose diameter) from the catalog.
- Check where the blade sits on the hub. Many levers (Armstrong, Citation, Newport) hang mostly below the hub centre rather than centred on it.
- After building, lay the model's front outline over the reference picture to check it.
- Save re-traced outlines as a new version (e.g. a v03 adjustment file). Never overwrite earlier versions.

## Inputs to read from the cut sheets
- Lever plan view: overall length (e.g. 5"), projection from door face (e.g. 2-3/8"), and where the tip return ends (e.g. 5/16" off the door)
- Rose: diameter and thickness (e.g. 2" x 5/16")
- Measure the shank and bar thickness off the plan drawing in pixels, scaled by a known dimension. For the Sargent L: shank about 1" dia, bar depth about 0.47" at the shank, about 0.18" at the tip.

## Coordinate setup (inches, with IN = 0.0254 m)
- Scene units: Imperial / inches.
- Door face = plane Y=0, and the trim projects toward -Y.
- Rose and shank are concentric at x=0, z=0.
- Lever local coordinates: u = distance along the lever (0 = back edge of the shank, length = tip), v = projection from the door, w = vertical.
- World = ((shank_r - u)*IN, -v*IN, w*IN). For RH the lever points -X when facing the trim.

## Build steps
1. **Rose:** 96-vertex cylinder. Bevel modifier 0.06", 5 segments, angle limit.
2. **Grip plan profile:** a closed loop.
   - Outer edge: straight at v = projection, then a cubic Bezier curling down to (length, tip-return).
   - Inner edge: parallel, with the depth tapering toward the tip.
   - Start the profile at u = shank center (hard stop into the shank). Do not run it past the shank.
   - Densify the straight runs (0.05" steps) so the elevation curve reads smoothly.
3. **Elevation (front view) shape:** make the top and bottom z functions of s = (u - shank_center) / (shank_center to tip).
   - At s=0 both must equal ±shank radius (x0.994) so the grip blends seamlessly into the shank.
   - Final Sargent L fit, from the user's photo:
     - top = 0.5 + 0.3201s - 0.4237s² + 0.0308s³
     - bot = -0.5 - 0.4028s + 0.5523s² - 0.0384s³
   - This gives a maximum height of about 1.13" roughly 40% out, a tip of about 0.82", and a bottom edge that sweeps up toward the tip more than the top drops.
   - Build it with bmesh: bottom and top vertex rings plus side quads. Recalculate normals.
4. **Grip bevel:** 0.14", 8 segments, 60° angle limit.
5. **Shank:** 128-vertex cylinder, radius = shank_r, from the rose face to the lever's outer face (flush). Bevel 0.14" so the round end shows as the hard stop.
6. Apply all modifiers on both parts. Triangulate the grip (BEAUTY), then Boolean UNION (EXACT) the shank into the grip and delete the shank. Name the result "L Lever".
7. **Make the joint seamless:**
   - Voxel remesh at 0.005".
   - Smooth all: factor 0.5, 6 iterations.
   - Then a strong Smooth (factor 1, 40 iterations) limited to a "junction" vertex group: v > 1.85", x between -0.55" and 0.3", weight falling off from x = -0.12".
   - Set shade smooth.
8. **Material:** after the remesh, ALWAYS `materials.clear()`, append the material, and set every polygon's `material_index = 0`. Otherwise it renders pure white.
   - 26D: Principled BSDF, base color (0.78, 0.79, 0.80), metallic 1, roughness 0.32.

## Camera, lighting and render
- Isometric camera: ORTHO, rotation (54.7356°, 0, 45°), ortho_scale about 7.2", aimed at the lever's mid-point.
- Front check camera: ORTHO, rotation (90°, 0, 0), ortho_scale 6", located at (-2", -0.5 m, 0). Delete it after rendering.
- World: gray (0.30, 0.31, 0.33) at strength 0.8.
  - Sun lights: Key 3.0, Fill 0.8, Rim 2.5.
  - One rectangular area "Softbox" (60 W) for chrome reflections. A light background washes the chrome out.
- Cycles, 128 samples (32 for checks), 1600x1200, AgX.
- Render with `scene.render.filepath` plus `bpy.ops.render.render(write_still=True)`. The MCP `render_viewport_to_path` writes to a temp folder.

## Matching a reference photo (overlay method)
1. Mask the lever in the photo: low saturation, bright pixels. For the edges where the lever overlaps the rose, use the darkest pixels in each column (the outline).
2. Find the shank's round-end circle in the photo (center and radius) from chords at 3 columns.
3. The photo may not be to scale with the cut sheet (the Sargent photo's lever was too short relative to its rose).
   - Map horizontally: shank center to tip = spec length.
   - Map vertically: round-end diameter = shank diameter.
4. Sample the top and bottom edges at about 12 columns, leaving out the last few at the tip (bevel). Fit cubics with c0 fixed at ±shank radius, using numpy lstsq.
5. Rebuild with the fitted curves. Draw the photo points as red circles on the front render (pixel = 800 + (x + 2)*266.7, 600 - z*266.7) and confirm the fit visually.

## Output (save to ~/Documents/Claude Master/Projects/<Trim name>/)
- `<name>.blend`, `LNL_trim_iso.png` (isometric), `front_check.png` (elevation), `state.md`
- To view or send renders, request folder access to that project folder, stage the PNGs, Read them to check, then send them with SendUserFile.
- Note in state.md and in the reply which dimensions are estimated rather than taken from the sheets.

## Fast path: reusable builder scripts (use these first; do not rewrite build code)
Scripts live on the user's Mac in `~/Documents/Claude Master/Projects/Sargent Lever Builder/` (read its `state.md` first):
- `lever_loft.py`: `build_lever(spec)` lofts a neck + bend + curved blade (round, rounded-rectangle or wedge sections; flat or domed tip). `render_checks()` makes draft (24 samples, half size) or final renders (iso, DesignLab-like angle, plan, front).
- `trim_parts.py`: `finish()`, `rose()`, `exit_plate()`, `exit_cylinder()` (thin collar + the standard traced keyway), `place()`, `setup_scene()`.
- `lever_specs.py`: ready specs for W, E, F, A. A new lever = one new entry (length, projection, tip, section).

Workflow per lever:
1. Open or save_as the trim file in its own call (never in the same call as the build).
2. In ONE call: exec the three files, set the spec, `build_lever`, then `render_checks` in draft mode.
3. Get the DesignLab view with the built-in browser (select the lever, grab one close-up) and compare with the ref-angle render. Fix the numbers, not the code.
4. Final render only after the shape is approved. Update `state.md` in the project folder.
- Bend radius must exceed the section's inner offset or the inner corner creases.
- If the files are missing, fall back to the build steps above.

## Choosing the method
- Extrude + shank union + remesh (steps above): L, P (flat, blocky grips).
- Round-bar sweep, no remesh (remesh causes banding): J.
- Loft (superellipse or two-circle wedge sections along a path): B, E, F, W, A. Use this for anything curved or tapered; it gives one continuous surface.
- Always compare to the DesignLab view; DesignLab is the shape reference, the catalog gives the dimensions. Standard levers are A, B, E, F, J, L, P, W.

## Exit device trim (Sargent P700 NEX)
- Source: PE80 catalog p.74 (plate 1.95" x 8.10" x .885"; WEX 2.74" x 9.40") and p.78 (exit L lever 4-1/2" long, 2-3/8" projection). Ask NEX/WEX, cylinder or not, handing, finish.
- Plate thickness tapers 0.73" (top) to 0.885" (bottom); hub 5.36" below the top; cylinder centre 2-1/8" from the top. Use `exit_plate()` and `exit_cylinder()`.
- Cylinder: 1/2" collar with a very thin wall (OD 1.12", wall 0.03"); the 1-5/32" cylinder face sits in front and slightly overlaps the collar. Never seat it flush.
- Keyway: always the standard traced profile in `trim_parts.py` (from the user's keyway image) plus the plug ring groove. Never invent a generic keyway. For a new image: threshold, fit the circle, trace the dark blob, smooth, resample to ~140 points, scale so the circle's inner edge = 0.255".
- Set the recessed faces to the near-black "Keyway" material explicitly.

## Fast path (use first)
Reusable scripts live in ~/Documents/Claude Master/Projects/Sargent Lever Builder/:
- `lever_loft.py`: `build_lever(spec)` and `render_checks(folder, prefix, final=False)`. Draft renders are 24 samples at half size; final renders are 128 samples at full size.
- `trim_parts.py`: finish(), rose(), exit_plate(), exit_cylinder() (with traced keyway), place(), setup_scene().
- `lever_specs.py`: SPECS for W, E, F, A. Set spec["material"] before building.
A new lever is then a short spec (neck, bend_r, 4 Bezier blade points, section function sec(s), tip), not a new script. Build as a draft, check against DesignLab (built-in browser, 1200x900 viewport, front view), then render final.
Keep specs in data files. Don't rewrite the builder per lever.

## Choosing the method
- Loft (rings along neck, bend and Bezier blade, with per-position cross-sections): B, E, F, W, A. Bend radius must exceed the section's inner offset or the inner corner creases.
- Extrude + shank union + remesh: L, P.
- Round-bar sweep, no remesh: J.
- Catalog p.11 of the 8200 sheet gives length, projection and tip offset for each lever.

## Exit device trim (P700 NEX)
- Plate 1.95 x 8.10, cylinder with a 1/2" thin-wall collar (OD 1.12, ID 1.06) and the face slightly overlapping it.
- Keyway: use the traced profile in trim_parts.py (KEYWAY) for every cylinder. No generic zigzag. Cut with a TRANSFER boolean, set keyway faces to a near-black, roughness 1 material.
- Plug ring groove r 0.255 to 0.27.

## Lessons from the Sargent build
- The grip must stop at the shank. The shank's round end is visible on the lever face.
- The grip is not a uniform height in elevation. It is widest a little past the shank and the bottom sweeps up toward the tip. A taper-only shape looks wrong.
- Coplanar faces where the grip meets the shank cap render black. Union and remesh fixes this.
- Faint voxel banding near the tip is a known minor artifact. Rebuilding the lever as one continuous surface would remove it.
- Keep replies short and non-technical. Show front_check.png whenever the shape changes.

## Finish every part (do before stopping)
1. Save the `.blend` and three.js file in the Dropbox folder `Claude Master/Opening Builder Models`, named `MFR_Series_Part_Hand_v01` (example: `Sargent_LNL_Lever_RH_v01.blend`). Hand is LH, RH, or NA when there is none. Raise the version for revisions; never overwrite. If the build made only one of the two formats, export the other.
2. In the [Door hardware parts catalog](https://claude.ai/artifact/7NfAZT9JqLB2n38uwd1mG3) Sheet, find the part's row on the Parts sheet by ID, or add a row with the next free ID.
3. Update Status, Model file, Skill used, Script used and Notes. Status is Modeled when built, Verified only after checking the cut sheet and manufacturer parts manual.
4. Reply with the rows you changed and the file names you saved.