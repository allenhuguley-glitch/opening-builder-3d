---
name: "exit-device-creator"
description: Build true-to-scale Blender models and isometric renders of exit (panic) devices and their interchangeable trim from manufacturer catalogs and templates, e.g. SARGENT PE80 and 80 Series with ET lever trim.
---

# Exit Device Creator

Builds exit devices in Blender through the Blender MCP, with every trim as a separate part that
snaps onto any device. Proven on SARGENT PE8813F + P700 WEx/LNL and on the rim, mortise, SVR and CVR families in rail sizes
E, F, J, G (all approved, Dec 2026).
Companion to lever-creator and surface-closer-creator.

## Before building
1. Read `PLAN.md` in `C:\Claude\Exit Device Models` (done, decisions, order, page map). Keep it updated.
2. Ask only what the sheets don't answer. Prompt for templates and data sheets; they save time and tokens.
3. Check that Blender answers a trivial `execute_blender_code` call.
4. Never overwrite an approved model; use a new folder (r2, r3...).

## Sources
- Manufacturer documents only, found through the Master Document Index (`C:\Claude\Reference`).
- Templates not on disk open at `https://www.sargentlock.com/en/view-pdf?id=AADSS<number>` in the built-in
  browser (WebFetch returns no drawing). Wait for it to load, zoom to 200%+ and read the dimensions.
- Catalog drawings are vector art: render at 1200 dpi and trace. Calibrate each view on its own
  dimension; some drawings are not to scale in depth.
- Templates give hole positions and trim location. Catalog cover pages give cover sizes. If they
  disagree, say so (PE8800: template 8.36 x 2.16, catalog 8-1/4 x 2-1/2; catalog used).

## Model layout (scripts/exit_lib.py, inches)
- Shared frame: x along door (+ toward lock edge), x=0 trim/chassis centerline, z=0 latch centerline.
  Device projects -Y from the inside face; trim projects +Y from the outside face (door 1-3/4).
- SARGENT mounting: cylinder 1.793 above latch CL, lever 1.58 below (MEDT44_4, agrees with MEDT19).
- Device = rail function x chassis. `DEVICES` holds one entry per distinct look:
  PE8800, PE8500, 8800, 8500. Add data first, geometry only for what is new.
- Rails: `rail_pe80` (raised end housing, stainless pad, 2.88 projection), `rail_80`
  (flat channel, black insert, hex dogging, 3 projection).
- Chassis: `crowned_body` (wide) and `chassis_narrow` (T shape).
- Mortise devices (PE8900, PE8300, 8900, 8300) = same rail and cover + `mortise_lock` (templates MEDT42 /
  1055934): backset 2-3/4, cylinder 2-1/8 above push bar CL (`MORT_CYL`), latch 1/4 below it. Rim and
  mortise trim positions differ.
- SVR (PE8700, NB-PE8700, 8700, NB-8700): `svr_hardware` (template MEDT12_5), built with `run_vertical`
  (portrait renders plus case and guide close-ups). NB = less bottom rod. Trim cylinder = `SVR_CYL`
  (2-1/8, same as mortise); rim trim uses `Z_CYL` (1.79).
- CVR (PE8600, PE8400, 8600, 8400 and NB- versions): `cvr_hardware`, push bar CL 39-5/8 (PE80) or 41
  (80), backset 2-3/4. NB = no bottom rod. Estimated: top chassis length and face screws, adjuster
  lengths, bottom plate width; 80 and narrow versions reuse the PE8600 rod hardware.
- Lever trim: `escutcheon_body` + cylinder + `lever()`, which imports the approved hero lever .glb
  from `C:\Claude\Lever Models` (A B E F J L P W), drops the rose and mirrors for hand.
- Run in Blender inside `bpy.app.timers` (renders outlast the MCP call):
  `ns={}; exec(open(path).read(), ns); ns["run_family"](root, status, "Family 1 Rim", ["PE8800", ...])`
  then poll `status`.
- Review sheet: `python -I scripts/contact_sheet.py <render folder> <out.png> MODEL MODEL ...`

## Rail sizes
| Size | Door width (uncut) | Pivot to pivot | Push pad change from F |
|---|---|---|---|
| E | 32 | 8-1/2 | -2.75 |
| F (default) | 36 | 11-1/4 | 0 |
| J | 42 | 14 | +2.75 |
| G | 48 | 20-1/2 | +9.25 |

- `RAILS` holds door width and pad change; `device(coll, model, size="G")` builds one. Confirm against
  the catalog's rail size page (80 / PE80 catalog page 73).
- E is drawn on the shortest door (80 Series 24, PE80 26) so the pad reaches nearly to the end cap and
  keeps its pivot-based length. J and G pads are approved as built; do not shorten them.
- Batch: `run_rails(root, status, folder, models, sizes="EFJG")` writes .blend, .glb and a common-scale
  front elevation per model and size. It will not overwrite an existing .blend. Compare sizes with one
  sheet per family, E F J G stacked.
- Not tested: rails cut to an in-between door width.

## 80 Series push pad (not PE80)
- Both ends are 45 degrees and PARALLEL: the back end leans the same direction as the front, it does
  not mirror it. Check this in a plan view before any batch.
- Black Lexan pad is raised 1/8 above the push pad with rounded edges (`rounded_pad`), never flush.
- E rail: black pad runs most of the length, with the dogging ring and hex inside it. Other sizes: the
  hex dogging sits on the metal behind the black pad.
- The 45 degree angle and 1/8 raise are estimated from the user's pictures.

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
   (`'done': True`, or status `all done`) with no error. An answer with the job still queued or part done
   means wait. Old jobs from earlier runs also show; read your own.
4. **No reply (about 140 s timeout)** means busy, not failed. Do not start the job again. Go back to step 1.

Wait less than a minute between checks so the user can interject, and tell them what is left.
The user wants Blender checked for idleness: do it before starting a job and before reporting one done.

**Stopping a running batch:** `run_rails` raises when it meets an existing .blend, so writing a small
placeholder file at an upcoming model's .blend path ends the job there. Tell the user about the file.
A sleeping computer pauses renders.

## Review
- Build one sample of a new kind and get approval, then batch by family, one sheet per family. A change to a
  shared part (rail, pad) needs a new sample, shown from a view that exposes the changed faces.
- Check bounding box against the catalog (length, projection, chassis height).
- Compare each render with the catalog picture: end profiles, face diameters, edge lines.

## Lessons
- Use `smooth` (monotone cubic), not `interp`, for traced depth profiles; linear steps render as banding.
- Where an end face meets the front there is often a sharp line. Trace the side view, mark that
  ring sharp, add a very small bevel. A smooth loft loses it.
- Check round face sizes: the SARGENT trim cylinder face is 1-11/32 diameter (user-confirmed).
- For portrait renders, fit the ortho scale to the height or the part is cropped.
- Not handled yet: LH hand for devices, cut-to-width rails, hex dogging on PE80, logos and lettering.
- Narrow stile backset (1.0) is an estimate until template 1238391 or 1238406 is on hand.
- Visual models only; do not take clearances or hole locations from them.
