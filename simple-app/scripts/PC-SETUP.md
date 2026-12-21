# Opening Builder Viewer on a PC

This folder holds the approved models and the viewer. Pick one way to use it.

## A. Windows app (installer)
Built by GitHub, not by this folder. In the repo: Actions tab > **viewer-windows** > Run workflow. When it finishes, open the run,
download the **opening-builder-viewer-windows** artifact, unzip, and run the `-setup.exe`.
It is not code-signed, so Windows SmartScreen says "Windows protected your PC": choose **More info > Run anyway**.
The installer needs WebView2, which Windows 10/11 already has.

## B. Browser (no install; works offline)
1. Install Python 3 from python.org (tick "Add python.exe to PATH").
2. Double-click `serve.bat` (Mac/Linux: `./serve.sh`).
3. Open http://localhost:8080 in Chrome, Edge or Firefox.
Opening `app/index.html` by double-click does NOT work; browsers block loading models from a file. Any static web server works instead of Python.

## C. Just the data
- `models/` : each approved model as `.glb` (opens in Blender, Windows 3D Viewer, etc.) plus its `.json` with part names and dimensions.
- `parts.csv` : every part with X/Y/Z size in inches, opens in Excel.
- `catalog.json`, `keep-list.json` : the list the app uses (keep-list holds each model's approval hash).

## Notes
- Units: the .glb files are in meters; parts.csv and the Parts tab are inches.
- Only models in keep-list.json are included. Nothing unapproved is exported.
