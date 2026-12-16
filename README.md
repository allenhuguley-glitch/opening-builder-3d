# Opening Builder 3D

Builds true-to-scale 3D models of real manufacturers' door hardware from their documents (parts manuals,
installation instructions, templates, catalogs), checks every model with an independent Inspector, assembles
openings by the installation rules, checks building code, and lets anyone view, explode, x-ray and operate them.
Mac desktop app; no AI model is needed to run it (internet is used to fetch documents).

Working rules for Claude Code sessions: [CLAUDE.md](CLAUDE.md). Modeling rules: [docs/MODELING-RULES.md](docs/MODELING-RULES.md).

## Get it

Testing phase (12/16): Mac only. The installer is built only when asked: GitHub Actions > **build** > **Run workflow**
(tick "Build the Mac installer"), or push a version tag like `v0.52.0` (also makes a draft Release). Download
`Opening Builder 3D_x.y.z_universal.dmg` from the run's `opening-builder-mac` artifact.

The Mac app is not code-signed yet. The first time, right-click the app → **Open** → **Open**.

## How models are made

1. **Catalog tab**: the part numbers each series can build, decoded with the maker's How To Order page.
2. **Generate 3D model** runs **Blender** ([blender.org](https://www.blender.org)) with the family's skill script in
   `blender/families/` and saves `.blend`, `.glb` and a manifest. Each part is a separate object with its
   parts-manual item number, an explode direction and its motion.
3. The **Inspector** (`src/inspect/`) is the only thing that sets a model's status: Verified, Modeled or Rejected,
   with every reason listed. Checks: [docs/INSPECTOR.md](docs/INSPECTOR.md).
4. Prebuilt models in `models/` ship with the program, so it works without Blender for those.

## What it does

- **Viewer**: orbit, pan, zoom, click a part for its data, double-click to operate it; isometric camera, X-ray,
  measure tool, cut-sheet overlay at true scale, picture export.
- **Assembly**: door, frame and hardware placed by DHI / SDI / manufacturer rules; the door swings, levers turn,
  latches retract, the closer linkage follows the door. Export as `.glb`.
- **Validators** (independent of the builders): scale, mesh, code (ADA 2010 §404 / ICC A117.1, IBC 2021 §1010,
  NFPA 80), install fit, and a self-test (`npm run selftest`) that plants mistakes and confirms each validator catches them.
- **Opening Builder link**: per-project asset packs for the Opening Builder's Hardware tab
  ([docs/OPENING-BUILDER-HARDWARE.md](docs/OPENING-BUILDER-HARDWARE.md)).

## Develop

```bash
npm install            # also turns on the git pre-commit gate
npm run dev            # browser at http://localhost:1420
npm test               # validators, self-tests, model checks, Inspector
npm run inspect        # every model's status and reasons
npm run desktop:dev    # desktop window (needs Rust: https://rustup.rs)
npm run models         # rebuild the prebuilt Blender models (Python 3.13 + `pip install bpy`)
```

CI runs the type check, tests, the Blender rebuild and the Inspector on every pull request and push to `main`.
Architecture: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).
