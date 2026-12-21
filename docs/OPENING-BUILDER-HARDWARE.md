# Using Opening Builder 3D models in the Opening Builder Hardware tab

Goal: the Hardware tab (and Real World view) of the Opening Builder draws the hardware models made by this program instead of its own built-in or boxy shapes.

Reference copies of the Opening Builder: `reference/opening-builder/Opening-Builder-v72-Schedule-merge-test.html` (the person's original) and `Opening-Builder-v73-Asset-pack-slots.html` (v72 + pack slots) and `Opening-Builder-v74-Import-hardware-pack.html` (v73 + File > Import hardware pack). The newest version is the person's copy in Dropbox `/Claude Master`.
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
| Sargent 351 CPS closer | `closer` | built-in `closer351` + `arms351`; CPS: pack `closer` slot | body + arm linkage per arm type |
| Corbin Russwin DC8210 closer | `closer` | pack `closer` slot (688F95 arm) | same anchor as 351; spindle from template T31052 |
| Sargent 8800 / PE8800 exit device | `exitRim` | built-in `hwmesh.exit` | chassis centre at latch height, rail -x, pad travel |
| Sargent LNL lever (+ LN rose) | `mortise` / `cylLock` trim | built-in `trim8200` | spindle on the door face |
| Sargent P700WEx-LNL exit trim | `exitRim` trim | none | spindle on the pull face |

## What is built (12/13)

Decided: per-project asset packs only (nothing baked into the Opening Builder). The old hardware-models pipeline lives in this program now.

- **Exporter**: `src/export/obpack.ts`. In the app: Assembly tab > Opening Builder > *Export for Opening Builder* (pick the project or Comsense schedule .json, saves `<project>.hwpack`). Command line: `npx tsx scripts/export-ob-pack.ts --schedule <file.json> [--out x.hwpack]`.
- **Mapping** (`RULES`): a schedule line maps to a model only when it is that product. TA2714 4-1/2 x 4-1/2 (other sizes stay on the built-in hinge), K1050 (any size, flat plate), 171A (any length), 88xx / 12-88xx -> 8800-F (PE88xx was dropped in v0.35.0 when PE8800-F v01 was rejected; PE8800-F v02 has no rule yet). 351 CPS, 281 CPS and DC8210 closers with their modeled arm. Levers are not exported yet (the tab's 8200 trim format needs its own export).
- **Pack products**: threshold = fit product (pack v1 as before). Hinge, plate and exit = *slot* products: `slot` + `set` in the same layout and anchor as the tab's built-in `hwmesh.<slot>`, so the tab's own placement, sizing, hand mirroring and Real World swing are reused unchanged. Internal parts are left out; materials map to fin / steel / dark.
- **Opening Builder v73** = v72 + `scripts/patch-opening-builder-pack-slots.cjs`: `HWP.withPack` swaps the built-in mesh for the pack mesh while a mapped item is drawn; a pack exit device skips the 80 Series library drawing; the iso view now rebuilds when a pack is opened or cleared (in v72 it kept the old drawing until something else changed). Packs without slots behave as before.
- **Opening Builder v74** (12/21) = the same patch script, which now also adds **File > Import hardware pack…** to the top bar (opens the Hardware tab and loads the `.hwpack`; the Hardware tab's own File > Open asset pack still works). Checked in Chromium with a 4-line test pack: 4 products loaded, no page errors.
- **Opening Builder v75** (12/21, person: "I want the Opening Builder to automatically import the models") = the same patch script. `library.hwpack` (`npm run ob-library`: all exported models + the matching rules) is built into the page, and the newest copy on GitHub `main` replaces it when it downloads (4 s limit; offline uses the built-in copy). No export or import step. **File > Import hardware pack** still works and overrides the library. After a change to the library, main has it as soon as it is merged; the built-in copy updates when the patch script is run again.
- **Opening Builder v76** (12/21) = v75 + 13 full mortise butt hinge models and the 5 Pemko FM HD1 continuous hinges (21 products). Butt hinges use their own pin radius. Continuous hinges keep their true section with 23/32 in proud of the pull face (drawing AADSS1051129; ASSUMPTION which surface seats on the face). Fixed from v75: the threshold's fit box left out half its width, so it drew twice as wide. Half mortise, half surface and swing clear hinges are not in the library (the tab only places full mortise).
- **Opening Builder v77** (12/21) = v76 + the Sargent 351 CPS, 281 CPS and Corbin Russwin DC8210 closers (24 products). A *closer* slot holds body and arm (ride the door), shoe (on the frame) and forearm, with the model's spindle, elbow and shoe pivot; the tab's two-link solver swings it in Real World. The bracket goes up under the frame stop; the spindle is where the tab's 351 table puts it (DC8210: template T31052, 110 deg column, so its 2D elevation can differ from the iso view). Another arm, or the pull side, keeps the tab's own drawing. ASSUMPTION: a DC8210 line with no arm number has the 688F95 arm. Real World checked by the swing data, not by eye.
- **Checks**: `scripts/obpack-test.ts` (in `npm test`) checks the mapping and that each slot mesh sits on the tab's anchor. Checked in Chromium: v73 opens the pack, 4 of 5 lines show "model: asset pack", the iso draws the pack exit device, no console errors.

## Next

1. Lever trim (LNL on 8200 / 10X, P700WEx exit trim) in the `trim8200` layout.
2. More hinge sizes and makers as their models are built.
