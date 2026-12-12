# Architecture

```
src/
  core/        types (PartDef, PublishedDim, Measure), units (inches in, meters out), geometry helpers, part registry
  parts/       one file per product: parametric builder + published dimension table + doc links + assumptions
  assembly/    opening builder: installation RULES (each with its source), presets per opening type, closer linkage solver
  validate/    scale.ts (measures real geometry), mesh.ts, code.ts (ADA / IBC / NFPA + install + clash)
  data/        manufacturer database
  io/          glTF export/import, document fetcher (desktop: native HTTP + app data folder)
  scripting/   in-app JavaScript part scripts
  ui/          viewer (three.js), main.ts (panels)
src-tauri/     desktop shell (Rust, Tauri 2): http, fs, opener plugins only
scripts/       headless validator runs used by CI
```

**Conventions.** Authoring units are inches; the scene is meters. Y is up, floor is y = 0. In an opening, x = 0 is the hinge-jamb rabbet, z = 0 is the stop face, and the door swings toward +z (pull side). Part files are named `MFR_Series_Part` (handing is a parameter, not a separate file). Finishes are materials, not separate models. Every sub-part is a named mesh so it can be selected, measured and exported separately.

## Blender builders (the real models)

`blender/build_part.py` is the entry point: `blender -b --factory-startup -P blender/build_part.py -- job.json outdir`.
`blender/obm_core.py` has the geometry helpers, finishes, tagging and export. One file per family in `blender/families/`
returns a manifest (source, estimates, published dimensions, motions, linkage). Tag every object with
`tag(obj, component, item, explode, moving)`. The program's model validator (`src/validate/model.ts`) measures the exported
glTF, not Blender's numbers. To add a size or a lever, add a data entry (SPECS / LEVERS), not new geometry code.

## Part-number catalog

`src/catalog/series.ts`: one entry per series with its how-to-order options and a `model()` that returns a Blender job or the
reason no model exists yet. `src/catalog/importer.ts`: per-manufacturer patterns that pull part numbers out of PDF catalogs
and CSV price books.

## Placeholder parts (three.js)
The files in `src/parts/` are simple stand-ins used where no Blender model exists yet (door, frame, lock case, exit device).

## Add a part

1. Copy a file in `src/parts/` (the hinge is the cleanest example).
2. Fill in `params` (options shown in the UI), `build()` (returns a three.js group, named meshes, optional `actuate()` for working parts), and `published()` — one row per dimension on the cut sheet, with a `measure` that says which named mesh and axis to measure.
3. Register it in `src/parts/index.ts`.
4. `npm test`. The scale validator will tell you which dimension is off and by how much.

No code change elsewhere is needed: the library, info panel, validators and exporter pick it up.

## Add or change an installation rule

Edit `RULES` in `src/assembly/opening.ts`. Each rule has a value and a `src` string shown in the app. Placement code reads the value; the install validator measures the built result.

## Add a code check

Add a block to `codeCheck()` in `src/validate/code.ts`. Measure from the built geometry (world bounding boxes of named meshes), never from the input numbers, so the check stays independent of the builder. Add a deliberate-failure case in `scripts/validator-selftest.ts`.

## Roadmap (next)

- Load more parts per the master catalog: Corbin Russwin ML2000, ED5000, Sargent 10X functions, LCN 4040XP, continuous hinges, wood doors, storefront (aluminum).
- Hand a part's published table to the Scale validator from a fetched cut-sheet PDF (text extraction) so verification is one click.
- Pairs of doors, borrowed lites, vision kits, electrified hardware.
