# Using Opening Builder 3D models in the Opening Builder Hardware tab

Goal: the Hardware tab (and Real World view) of the Opening Builder draws the hardware models made by this program instead of its own built-in or boxy shapes.

Reference copies of the Opening Builder: `reference/opening-builder/Opening-Builder-v72-Schedule-merge-test.html` (the person's original) and `Opening-Builder-v73-Asset-pack-slots.html` (v72 + pack slots). The newest version is the person's copy in Dropbox `/Claude Master`.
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

## What is built (12/13)

Decided: per-project asset packs only (nothing baked into the Opening Builder). The old hardware-models pipeline lives in this program now.

- **Exporter**: `src/export/obpack.ts`. In the app: Assembly tab > Opening Builder > *Export for Opening Builder* (pick the project or Comsense schedule .json, saves `<project>.hwpack`). Command line: `npx tsx scripts/export-ob-pack.ts --schedule <file.json> [--out x.hwpack]`.
- **Mapping** (`RULES`): a schedule line maps to a model only when it is that product. TA2714 4-1/2 x 4-1/2 (other sizes stay on the built-in hinge), K1050 (any size, flat plate), 171A (any length), 88xx / 12-88xx -> 8800-F (PE88xx was dropped in v0.35.0 when PE8800-F v01 was rejected; PE8800-F v02 has no rule yet). Closers and levers are not exported yet (the tab's 351 arm linkage and 8200 trim formats need their own export).
- **Pack products**: threshold = fit product (pack v1 as before). Hinge, plate and exit = *slot* products: `slot` + `set` in the same layout and anchor as the tab's built-in `hwmesh.<slot>`, so the tab's own placement, sizing, hand mirroring and Real World swing are reused unchanged. Internal parts are left out; materials map to fin / steel / dark.
- **Opening Builder v73** = v72 + `scripts/patch-opening-builder-pack-slots.cjs`: `HWP.withPack` swaps the built-in mesh for the pack mesh while a mapped item is drawn; a pack exit device skips the 80 Series library drawing; the iso view now rebuilds when a pack is opened or cleared (in v72 it kept the old drawing until something else changed). Packs without slots behave as before.
- **Checks**: `scripts/obpack-test.ts` (in `npm test`) checks the mapping and that each slot mesh sits on the tab's anchor. Checked in Chromium: v73 opens the pack, 4 of 5 lines show "model: asset pack", the iso draws the pack exit device, no console errors.

## Next

1. Closers (Sargent 351 CPS, Corbin Russwin DC8210): export body + arm pieces in the `closer351` / `arms351` layout.
2. Lever trim (LNL on 8200 / 10X, P700WEx exit trim) in the `trim8200` layout.
3. More hinge sizes and makers as their models are built.

## Coverage and open goal (moved from CLAUDE.md 12/16)

- The exporter maps a model only through its `RULES` entry; today that is the TA2714 4-1/2 x 4-1/2 hinge, K1050
  kick plate, 171A threshold and 8800-F rim exit. `npx tsx scripts/export-ob-pack.ts` and `scripts/obpack-test.ts`
  show the current list.
- Only Rejected models are skipped, so Modeled models are exported too (audit 12/16: should be Verified only by
  default; see docs/INSPECTOR.md "Known gaps").
- Not exported yet: other hinge sizes and makers, Pemko FM continuous hinges (the tab already takes `conthinge` as a
  fit product: only a rule is missing), closers, levers and lock bodies, PE8800-F and P704 trim.
- Open goal: the exporter should cover every modeled product generically, not one rule per model.
- The newest Opening Builder is the person's copy in Dropbox `/Claude Master`: edit it here, then the person saves it back.

