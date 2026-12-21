# Opening Builder 3D

Builds true-to-scale 3D models of doors, frames and door hardware, assembles complete openings by the installation rules, checks them against published dimensions and building code, and lets anyone view and operate them with a mouse and keyboard. Runs on Mac and Windows, fully offline, with no AI model.

## Get it

| You want | Use |
|---|---|
| Mac app | `Opening Builder 3D_x.y.z_universal.dmg` from the latest build (Actions tab → latest run → `opening-builder-mac`) or a Release |
| Windows app | `Opening Builder 3D_x.y.z_x64_en-US.msi` (or the `-setup.exe`) from `opening-builder-windows` |
| No install | `opening-builder-web` → `index.html`. Double-click it; runs in any browser, offline |

The Mac app is not code-signed yet. The first time, right-click the app → **Open** → **Open**. (Signing needs an Apple Developer account; add it later in `tauri.conf.json`.)

## How models are made

1. **Catalog tab**: every orderable part number per series (how-to-order tables), plus part numbers imported from manufacturer catalogs (PDF) and price books (CSV). Nothing is modeled yet.
2. Pick a part number and press **Generate 3D model**. The desktop app runs **Blender** (free, [blender.org](https://www.blender.org)) in the background with the build scripts in `blender/`, saves `.blend`, `.glb` and a manifest to `<AppData>/models/<name>/`, and shows it. Next time it opens from the cache.
3. Builders follow the modeling skills: `hinge_5k` = hinge-creator (`hinge_lib.py`), `lever_trim` = lever-creator, `closer_351` = build-closer-model. Each part is a separate object with its parts-manual item number, an explode direction and its motion, so every model can be dissected and operated.
4. Prebuilt models (in `models/`) ship with the program so it works without Blender for those.

Part numbers whose builder does not exist yet say exactly what is missing (for example, which template or parts manual to load).

## What it does

- **Viewer**: orbit, pan, zoom, click a part for its data, double-click to operate it. Isometric camera, X-ray (see inside the door and lock case), measure tool, cut-sheet overlay at true scale, picture export.
- **Assembly**: pick an opening type (exterior, interior office, stairwell, restroom, passage). Door, frame, hinges, lock or exit device, strike, closer, kick plate and threshold are placed by DHI / SDI / manufacturer rules. The door swings, levers turn, latches retract, the closer linkage follows the door.
- **Building**: load a building model (`.glb`/`.gltf`), place the opening in it, export the opening as `.glb` (meters, Y up) for Blender, SketchUp, Twinmotion, Unreal, Unity or Revit via import plugins.
- **Validators** (independent of the part builders):
  - *Scale*: rebuilds each part and measures its actual triangles against the published dimension table.
  - *Mesh*: finite geometry, no zero-thickness pieces, every sub-part named, plausible size.
  - *Code*: ADA 2010 §404 / ICC A117.1 (clear width measured at 90°, projections, hardware height, closer 78" AFF, threshold, bottom 10"), IBC 2021 §1010 (height, leaf width, panic hardware), NFPA 80 (self-closing, positive latching).
  - *Install*: hinge count and locations, latch engagement, strike height, partition fit, and an oriented-box clash test through the swing.
  - *Self-test*: `npm run selftest` plants 8 deliberate mistakes and confirms each validator catches its own.
- **Manufacturers**: 34 makers with web and literature links. In the desktop app, *Fetch* saves a read-only copy of a catalog, template or instruction into your offline library (`<AppData>/OpeningBuilder/library/`).
- **Scripting**: write new parts in JavaScript in the Script tab; they join the library and the validators automatically.

## Status of the data

Every published dimension carries a status. **PASS** = matches a number someone verified against the manufacturer document. **WARN** = the model matches the spec table, but that number has not been verified yet. Version 0.1 numbers come from standards (ANSI/BHMA, SDI, DHI) and known catalog values; anything marked *ASSUMPTION* in the app is an estimate to check against the cut sheet. To verify: open the document, compare, then change `status: 'unverified'` to `'verified'` in the part file.

## Develop

```bash
npm install
npm run dev            # browser at http://localhost:1420
npm test               # all validators + validator self-tests
npm run build:web      # one offline HTML file in dist-web/
npm run desktop:dev    # desktop window (needs Rust: https://rustup.rs)
npm run desktop:build  # installer for the computer you run it on
npm run models         # rebuild the prebuilt Blender models (needs Python 3.13 + `pip install bpy scikit-image`)
```

Pushing to `main` runs the validators and builds the Mac and Windows installers. Pushing a tag like `v0.2.0` also makes a draft Release.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) to add parts, rules and validators.

## Generate 3D model (v0.3.0)
For a part number with no model, the program finds the documents and builds it:
1. Document index: built-in template links, the user's Master Document Index (any HTML file; links are read from the file text), the user's folder of saved PDFs (`scan_pdfs` / `read_doc` Rust commands, read only).
2. Web search on the manufacturer's own sites (native HTTP: Bing RSS, then DuckDuckGo HTML) when the template is missing. "Search in browser" opens the same search in the system browser; "Add a document" reads a PDF the user has.
3. PDF text with positions (pdf.js), grouped into lines; dimension numbers parsed (fractions, decimals, mm). No AI.
4. Recipes (`src/research/recipes.ts`) say which document gives which value and how to find it; every value keeps its source (document + page, part number, typed, or estimate).
5. Blender builds from the values (`job.params`), then the model validator runs. Verified = all required values from documents and every check passes; otherwise Modeled with the estimates listed.
Recipes so far: 5-knuckle butt hinges, protection plates, thresholds. Other parts: documents are found and saved; their Blender scripts come next.
