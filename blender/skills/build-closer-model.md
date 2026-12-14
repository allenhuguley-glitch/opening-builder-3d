---
name: "build-closer-model"
description: "Build a procedural three.js 3D model of a surface door closer (Sargent 351 CPS parallel arm first) with working linkage, from manufacturer data sheets and photos."
---

# Build closer model

Goal: a standalone hardware library plus test page that shows a real closer in 3D, swinging 0 to hold-open, for later use in the user's Opening Builder / real-world view. Do not touch the Opening Builder, publish artifacts, or replace skills without approval. Keep replies short and non-technical.

## Workflow
1. **Gather sources first**: manufacturer data sheet / template (ask the user to attach it; the Sargent sheet for 351 CPS/CPSH is A7379), installation instructions, and the user's photos. Render PDFs at 300 dpi, crop the bracket detail and plan views, and read dimensions off them. Photos only scale from one known dimension; sheet dimensions win.
2. **Library**: /home/claude/hw351/src/<name>.js exports createX(THREE, opts) returning {root, closer (door-mounted), bracket (frame-mounted), setAngle(deg), solve, dims}. Inches; origin at hinge-side top corner of the door on the push face; +X toward latch, +Y up, +Z toward viewer; helper P3(x, d, z) maps (x, depth toward viewer, up) to three.js.
3. **Test page**: test-main.js with a placeholder door slab pivoting about the hinge, frame head/jambs, hinges, RoomEnvironment lighting, OrbitControls, slider, Play swing, view buttons, door/frame checkboxes. Keep the placeholder wall ABOVE the frame head only, or it blocks the camera from below.
4. **Build**: esbuild IIFE bundle inlined into dist/test.html (build.sh); also copy the library to dist/. Render with headless Chrome (Playwright, /usr/bin/google-chrome, swiftshader flags) at 0, 3, 10, 30, 60, 90, 105 degrees and look at the images before sending. Make a contact sheet for sequences.
5. **Deliver** test.html, the library .js, and screenshots with SendUserFile. Final message: what changed, what is still estimated, one next step.

## Linkage rules (parallel arm)
- Door rotates about hinge pin H. Frame pivot F is fixed in frame coordinates, so in door coordinates rotate (F - H) by -theta. Spindle S is fixed in door coordinates.
- Elbow E from two-circle intersection (radius L1 from S, L2 from F); use elbow branch SIGN = +1 for the layout below. Clamp distance to [|L1-L2|+1e-4, L1+L2-0.02].
- Do not fold the arms exactly flat when closed (|F-S| near |L2-L1|): the elbow snaps out in the first few degrees. Keep the closed arms about 8-10 degrees apart (V shape, as on the data sheet) so the main-arm rate stays near 2 deg per deg or less. Check by scanning the elbow angle every 0.25 degree near closed.
- Verify reach to the hold-open angle and that the elbow path is continuous 0 to hold-open.

## Sargent 351 CPS EN: known data
- Cover 13 x 3-7/8 x 2-3/16 projection; mounting pattern 9 in x 2-1/2 in; cover ends sit (13-1/16 - 9)/2 = about 2 in beyond the screw columns. Top mounting row is 2-5/8 below top of door (cover top about 2-3/16 below). Cover has a two-piece parting line and a stepped bottom ledge with two grooves; no logo needed.
- Install: closer on push (stop) side of door, spring adjustment nut AWAY from hinge, so the spindle end is toward the latch side of the pattern; arms fold toward the latch with the elbow beyond the cover's latch end. Door swings away from the closer side.
- Hold-open table (degree: dim A, dim B): 85: 9-1/2, 10-3/16; 90: 8-3/4, 9-7/16; 95: 8-1/8, 8-13/16; 100: 7-9/16, 8-1/4; 105: 7-1/16, 7-3/4; 110: 6-5/8, 7-5/16. A = hinge centerline to the foot bracket's hinge-side screw column; B = hinge centerline to the closer's hinge-side screw column. Dead stop about 3 degrees beyond hold-open.
- CPH/CPSH foot bracket: T plate, 5-1/2 long, bar about 4-9/16 wide x 1 high with diagonal taper to a 1-7/8 stem, round end r about 15/16, pivot hole 4.55 from bar edge; holes (from centerline, from bar edge): (+-1.12, .32), (+-1.94, .64), (+-1.32, 1.22), two 3/4 in holes at (+-.43, 1.77), stem holes at 2.52 and 3.33, pivot at 4.55. Pivot is 1-15/16 from the hinge-side outer screw column. Bumper attaches to the plate with three screws; holder block hangs under the plate beside the forearm near its pivot, black pad faces the forearm and compresses over the last few degrees.
- Arms: main arm 11-1/4 overall (pivot to pivot about 10.1), thin strap about 0.72 wide x 0.2 thick with spindle boss r about 0.52 and elbow cap disc r about 0.63; forearm pivot to pivot about 12.2 (data sheet: 14-3/4 from bracket screw column to far end of elbow), wider and thicker (about 1.1 x 0.4) with a large stepped pivot boss r about 0.7. Closed-state layout at 105 hold-open: S = (cover left end + 5.28, depth 1.2), F = (A + 1.9375, depth 4.59), elbow near (21, depth 2.5).
- Estimated (not published): spindle position along the cover, arm widths, bumper placement along the forearm. Say so in the final message.

## Pitfalls seen
- Place the viewer cameras to include the whole arm (it extends about 12 in past the spindle).
- Floating pieces: every part must visibly connect to the cover, the bracket plate, or an arm; hidden frame makes unattached parts obvious, so test with the frame unchecked.
- ExtrudeGeometry semicircle ends: use absarc(cx, cy, r, 0, PI, false) for a stem end that bulges toward +y.
- Keep screenshots honest: only claim what was rendered and looked at.