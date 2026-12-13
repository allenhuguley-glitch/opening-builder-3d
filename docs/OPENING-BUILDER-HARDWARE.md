# Using Opening Builder 3D models in the Opening Builder Hardware tab

Goal: the Hardware tab (and Real World view) of the Opening Builder draws the hardware models made by this program instead of its own built-in or boxy shapes.

Reference copy of the Opening Builder: `reference/opening-builder/Opening-Builder-v72-Schedule-merge-test.html`.
Split it into its pages with `node scripts/extract-opening-builder.cjs <file> <outDir>` (door, frame, hardware, outer).

## How the Hardware tab draws hardware today (v72)

- One HTML file. The outer page holds the schedule and project file; Door, Frame and Hardware builders are separate pages in iframes (`window.WT_HTML`), sharing three.js (2021 UMD build, no GLTF loader) via `window.WT_LIB`.
- Each schedule line is classified by description and catalog number (`HWP.classify`) into a family: `hinge`, `mortise`, `cylLock`, `exitRim`, `exitSVR`, `closer`, `plate`, `stop`, `pull`, `flushBolt`, `misc` (kinds `threshold`, `sweep`, `conthinge`, `mullion`, `ohstop`, `seal`, `silencer`, `other`).
- Meshes come from three places, in this order:
  1. **Asset pack** (`ob-hw-pack` v1, File > Open asset pack, made by `hardware-models/tools/pack_project.py`). Lines are matched by `MFR|CATALOG`. Today a pack mesh is only used for `sweep`, `threshold` and `conthinge`, and it is stretched to the box the procedural shape would have drawn.
  2. **Built-in meshes** embedded in the page: `hwmesh` (hinge, kick plate 34/46, exit device, rim strike, overhead stop, 422 closer, LNP trim, mullion, mortise lock case, strike, wall stop), `trim8200` (Sargent 8200 roses and levers), `closer351` + `arms351` (Sargent 351 body and every arm). Made by `tools/packhw.py` / `pack351.py`.
  3. Simple procedural boxes and cylinders.
- Mesh encoding: base64 Int16 positions (1/1000 in), Int8 normals, Uint16 indices, grouped by material class (`fin` = selected finish, `steel`, `dark`, `rubber`, ...). Units inches.
- Each built-in mesh has an anchor convention (`ref.anchor`), e.g. hinge pin at x=0 mid-height with the frame leaf at z<0; exit chassis centre at latch height, rail toward -x. Real World swings parts by `userData.hwSide` (`frame`, `door`, `barrel`).

## Our models and where they would go

| This program | Hardware tab family | Today in the tab | Placement it needs |
|---|---|---|---|
| McKinney TA2714 4.5x4.5 hinge | `hinge` | built-in `hwmesh.hinge` | pin x=0 mid-height, frame leaf z<0, door / frame / barrel parts |
| Rockwood K1050 kick plate | `plate` | built-in `hwmesh.plate` | bottom edge centred, back face z=0; sized from catalog number |
| Pemko 171A threshold | `misc/threshold` | pack mesh (stretched) | works with the pack today |
| Sargent 351 CPS closer | `closer` | built-in `closer351` + `arms351` | body + arm linkage per arm type |
| Corbin Russwin DC8210 closer | `closer` | procedural only | new: needs the same anchor as 351 |
| Sargent 8800 / PE8800 exit device | `exitRim` | built-in `hwmesh.exit` | chassis centre at latch height, rail -x, pad travel |
| Sargent LNL lever (+ LN rose) | `mortise` / `cylLock` trim | built-in `trim8200` | spindle on the door face |
| Sargent P700WEx-LNL exit trim | `exitRim` trim | none | spindle on the pull face |

## Proposed path (recommended)

1. **Exporter in this program**: "Export for Opening Builder" writes an `ob-hw-pack` file from the models a project uses, in the tab's own encoding and units, re-anchored to the tab's conventions above, with part tags for Real World (`hwSide`) and the manual item numbers.
2. **Pack v2 in the Opening Builder**: let a pack mesh replace the built-in mesh for every family (not just stretch-to-box), using the anchor instead of a bounding-box fit. Motions (lever turn, pad push, closer arm) come from the manifest.
3. Keep the order: pack model, then built-in, then procedural, and keep flagging generic placeholders.
4. Viewer-weight meshes in the pack (decimated); full detail stays in this program.

Open questions are tracked in the project thread.
