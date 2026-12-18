# Opening Builder Viewer

A small Mac app: models by category on the left, a large 3D view, and a Parts tab listing every part of the
selected model with its dimensions. It shows only the 52 models approved in the 12/16/2026 review
(`keep-list.json`). Nothing else: no checks, no phases, no editing.

## Get the app (no tools needed)
1. On GitHub: the PR's **viewer-mac** check builds it automatically (about 10 minutes). After merge, Actions tab > **viewer-mac** > Run workflow.
2. Open the finished run (PR > Checks > viewer-mac > Artifacts), download **opening-builder-viewer-mac**, unzip, open the `.dmg`, drag the app to Applications.
3. First launch: right-click the app > Open (it is not signed by Apple).

## Or build it on the Mac (needs Node 22 and Rust)
```
cd simple-app
npm install
npm run mac        # the .dmg is in src-tauri/target/release/bundle/dmg
npm run dev        # or: try it in the browser at http://localhost:1430
```

`npm run models` (runs automatically) copies the approved models from `../models` and refuses any whose file
changed since it was approved.
