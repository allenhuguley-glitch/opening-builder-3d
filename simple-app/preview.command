#!/bin/bash
# Double-click on the Mac: shows the viewer in the browser with the current models/ files, in seconds.
cd "$(dirname "$0")"
[ -d node_modules ] || npm install
npm run preview
