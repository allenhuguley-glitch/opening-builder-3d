---
name: hinge-creator
description: Build true-to-scale Blender models and isometric renders of 5-knuckle full mortise butt hinges (door leaf, frame leaf, pin, bearings as separate parts) from manufacturer catalogs and templates, e.g. McKinney TA2714, with Hager and Stanley cross-reference.
---

# Hinge Creator

Builds butt hinges in Blender through the Blender MCP. Proven on McKinney TA2714 4-1/2" x 4-1/2"
US26D (approved 2026-12-11). Companion to lever-creator and surface-closer-creator.

## Before building
1. Read `state.md` in the iCloud Drive folder `Claude/Opening Builder Models` (on the Mac:
   `~/Library/Mobile Documents/com~apple~CloudDocs/Claude/Opening Builder Models`). Keep it updated.
   Never overwrite an approved `.blend`.
2. Ask only what the documents don't answer: size, bearings, tips, corners (square or radius),
   finish, open angle.
3. Show one sample per new family and get approval before a batch.
4. Check Blender with a trivial call; if the open file has unsaved work, stop and ask
   (the script empties the scene).

## Sources
- Manufacturer documents only, found through the Master Document Index (Dropbox `Claude Master/Master Document Index.html`).
- McKinney Full Line Catalog 1010289: sizes, gauge, hole count, options, ANSI numbers
  (5-knuckle full mortise is on pages 36-43 of the PDF, MacPro 45, specialty 81-83).
- **Templates give the geometry** (hole pattern, barrel diameter D, swage distance S, gap).
  The catalog does not. `McKinney - Templates.md` lists them by title and number;
  TA2714 4-1/2" is 1254032 (sheet 55319). Save PDFs in Dropbox `Claude Master/_MDI Local Copies/McKinney`.
- Ask before downloading. Link: `https://storage.googleapis.com/aa-americas/dam/AADSS<number>`.
  The shell is refused (403) and WebFetch gives text without the drawing. Open it in the
  built-in browser; its PDF viewer can't be clicked, so download with page javascript
  (fetch location.href, click an `a[download]`) and ask the user to answer the save box.
- Prompt the user for templates they already have; it saves time and tokens.

## Reading a template
- Catalog size is **height x width**. Width is across both leaves, open.
- Holes: spacing along the height from the end, and distance in from the outer edge.
  On TA2714 4-1/2" the end holes are 1.000" in (near the barrel) and the middle holes
  .375" in (near the edge). Do not assume another size matches.
- S is listed by hinge width. Flat leaf starts at width/2 - S from the pin axis.

## Model (scripts/hinge_lib.py)
- Inches. Pin axis = Z axis and the origin of every part, so a leaf can be swung about it.
  Modeled open 180 deg; screw face toward -Y at y = +1/32 (half the closed gap), back at 1/32 + gauge.
- **Frame leaf = 3 knuckles (+X). Door leaf = 2 knuckles (-X).** Pin, bottom plug and each
  ball bearing are separate objects.
- One spec dict per size: H, W, T (gauge), D, S, gap, pin_r, bearings, holes, csink, drill.
  Add data, not geometry.
- Run: `ns={}; exec(open(path).read(), ns); ns["run_batch"](specs, folder, bpy.app.driver_namespace)`
- Output per size: `<folder>/<name>/<name>.blend`, `<name>_iso.png`, `<name>_front.png`.

## Not yet in the script
Add and show a sample before relying on any of these: plain bearing (equal knuckles are coded
but never rendered), concealed bearing, heavy weight (check bearing count and 5-6" hole
patterns of 10 holes), wide throw (S and width differ), swing clear, raised barrel, slip-in,
interim, round corners, hospital/ball/steeple tips, NRP set screw, electric hinges.

## Estimates (not from McKinney dimensions)
Knuckle and bearing heights (scaled from the catalog photo, scaled again for other heights),
pin diameter .33", tip shape and height, countersink .44" and drill .255", swage curve.
Say so when delivering. Not for drilling or fabrication.

## Render and check
- Isometric ORTHO (54.7356, 0, 45), scale 1.82 x height; front check scale 1.52 x height.
  US26D, dark gray world (0.18), Cycles GPU, 1200x900 at 48 samples; finals 1600x1200 at 128.
- Rendering blocks Blender: `run_batch` uses timers. Check the output folder first, then poll
  `bpy.app.driver_namespace["status"]` once for "all done".
- Verify: 0 non-manifold edges (build() reports them), leaf height = H, outer edges at
  +/- W/2, knuckles flush, no leaf crossing the other leaf's knuckles.
- Compare the front render with the catalog photo before sending.
- Review a family on one contact sheet.

## Cross reference (match by ANSI A156.1 number)
| ANSI | Type | McKinney | Hager |
|---|---|---|---|
| A8112 | steel, bearing, standard | TA2714, TCA2714 | BB1279 |
| A8133 | steel, plain, standard | T2714 | 1279 |
| A8111 | steel, bearing, heavy | T4A3786, TCA3786 | BB1168 |
| A5112 | stainless, bearing, standard | TA2314, TCA2314 | BB1191 |
| A5133 | stainless, plain, standard | T2314 | 1191 |
| A5111 | stainless, bearing, heavy | T4A3386, TCA3386 | BB1199 |
| A2112 | brass, bearing, standard | TA2314 | BB1191 |
| A2111 | brass, bearing, heavy | T4A3386 | BB1199 |

Hager source: Hager Catalog 2024 - Commercial Hinges (local). A cross-reference reuses the
model for visuals; gauges differ slightly (e.g. .119/.145 Hager vs .123/.146 McKinney),
concealed-bearing rows share only the ANSI class with exposed-bearing models, and knuckle
and tip details differ.

**Stanley (dormakaba): model numbers not yet verified.** The MDI has only template file names
for "5 Knuckle FBB / CB / Plain Bearing Full Mortise". Get a Stanley catalog (ask before web
research) before adding a Stanley column.

## Finish every part (do before stopping)
1. Save the `.blend` and three.js file in the iCloud Drive folder `Claude/3D Builds Models`, in the manufacturer's folder,
   named `MFR_Series_Part_Hand_v01` (example: `Sargent_LNL_Lever_RH_v01.blend`). Hand is LH, RH,
   or NA when there is none. Raise the version for revisions; never overwrite. If the build made
   only one of the two formats, export the other.
2. In the [Door hardware parts catalog](https://claude.ai/artifact/7NfAZT9JqLB2n38uwd1mG3) Sheet,
   find the part's row on the Parts sheet by ID, or add a row with the next free ID.
3. Update Status, Model file, Skill used, Script used and Notes. Status is Modeled when built,
   Verified only after checking the cut sheet and manufacturer parts manual.
4. Reply with the rows you changed and the file names you saved.