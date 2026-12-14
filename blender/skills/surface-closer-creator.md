---
name: surface-closer-creator
description: Build true-to-scale Blender models and isometric renders of surface-mounted door closers (cover, arms, brackets, mountings) from manufacturer catalogs, e.g. Corbin Russwin DC8000.
---

# Surface Closer Creator

Builds surface closers in Blender through the Blender MCP, with each arm separate from the
body so it can be swapped by model number. Proven on Corbin Russwin DC8000 (catalog 45528
06/26), Dec 2026. Companion to lever-creator.

## Before building
1. Read `PLAN.md` in the closer folder (done, decisions, order, open items). Keep it updated.
   Never overwrite an approved `.blend`; save to a new name.
2. Ask only what the sheets don't answer: which sample first, arm pose (closed / 90 / both),
   detail level (visible parts only is the default), finish, templates or catalog only.
3. **Show one sample and get approval before building a series.** Prompt for templates and
   data sheets; they save time and tokens.
4. Call Blender with a trivial script. No reply usually means Blender or the MCP add-on
   server is not running.

## Sources
- Manufacturer documents only. Find the catalog through the Master Document Index
  (`C:\Claude\Reference`).
- Mounting pages are vector line art: render them at 900-1200 dpi and measure.
  **Each view has its own scale** - calibrate every view against its own dimension.
- Check printed dimensions against the cover/plate page; drawings can disagree
  (DC8000 shows "12 (294)"; the cover page says 12" = 305 mm).
- Arm shapes come from the arm option photos. Reach comes from the overall arm dimension.
- Say in the reply which sizes are estimated.

## How the model is organised (scripts/closer_lib.py)
- Inches. Closer frame: X width, v out from the mounting face, z height, cover top z=0.
- One cover, loft of the side profile with rounded ends; grooves in the profile; pinion
  reliefs at both ends (non-handed).
- Arm = main arm (origin at pinion) + forearm (origin at shoe pivot) + shoe. Forearm length
  is computed from the pose, like the real adjustable arm.
- Mounting = one dict entry (pinion P, shoe pivot S, closed elbow E, hinge, which side rides
  the door, pinion up/down, shoe turn, camera elevation). Add data, not geometry.
- Pose solves the elbow in 3 degree steps, keeping the solution nearest the last one.
- Run: `ns={}; exec(open(path).read(), ns); ns["run_batch"](jobs, folder, bpy.app.driver_namespace)`

To add a new series: copy closer_lib.py, replace the cover profile, pinion position, arm
builders and MOUNTS from that catalog. The numbers in it are DC8000 only.

## Render
- Isometric ORTHO, azimuth 45. Elevation is per mounting (`elev` in MOUNTS): regular arm
  +35.26, parallel +18 (a view from below hides the arm behind the cover), top jamb -35.26.
- 689 aluminum, mid-gray world. Cycles on GPU.
- Drafts 1200x900 at 48 samples; final 1600x1200 or larger at 128 after approval.
- Rendering blocks Blender, so MCP calls time out. Run renders in `bpy.app.timers`, wait,
  then check the output folder. Tell the user before a long wait.
- Review a family on one contact sheet: `python scripts/contact_sheet.py <render folder> <out folder>`
  (rows/columns are listed at the top of the script; edit them per family).

## Checking whether Blender is finished and idle
A render blocks Blender, so it cannot answer until the job ends. Check in this order:
1. **Folder first (works while Blender is busy):** list the output folder (`device_list_dir`). Finished = every
   expected file is there, none is 0 bytes, and the newest write time has stopped moving.
2. **Then ask Blender once**, with `execute_blender_code`:
```python
import bpy
ns = bpy.app.driver_namespace
jobs = {k: str(v)[:600] for k, v in ns.items()
        if k in ("status", "step", "done", "error") or (isinstance(v, dict) and {"status", "step", "done"} & set(v))}
result = {"render_running": bpy.app.is_job_running("RENDER"), "jobs": jobs,
          "file": bpy.data.filepath, "unsaved_changes": bpy.data.is_dirty}
```
3. **Read the reply:** finished and idle = it answers, `render_running` is False and your job shows done
   (`'done': True`, or status `all done` from `run_batch`) with no error. A batch can answer between renders,
   so `done ..., N left` or `queued` means wait. Old jobs from earlier runs also show; read your own.
4. **No reply (about 140 s timeout)** means busy, not failed. Do not start the job again. Go back to step 1.

Wait less than a minute between checks so the user can interject, and tell them what is left.

## Checks before sending
- Bounding box against catalog: width, height, depth, arm reach.
- Look at every render at the open and closed pose: arm not passing through cover or
  bracket, elbow on the right side, parts connected.

## Lessons from the DC8000 build
- Overlapping solids with coplanar faces render as thin black lines. Boolean-union them.
- After booleans on the cover: mark sharp by angle, flat end caps, Weighted Normal.
- Shallow cover grooves disappear in a render; give them a slightly darker material.
- Loft long covers with several stations along the middle to avoid shading streaks.
- Lettering stamped on arms is omitted.
- Models are for visual use; do not take clearances or hole locations from them without the
  manufacturer's templates.
- Keep replies short. Show renders whenever the shape changes.