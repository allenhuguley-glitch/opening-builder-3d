"""Corbin Russwin DC8000 surface closer, from the surface-closer-creator skill (catalog 45528 06/26).

closer_lib.py is the skill's approved script, copied unchanged. This wrapper builds one mounting + arm,
removes the render rig, and records the skill's own pose() at door angles so the program can
operate the arm exactly as the skill solves it (elbow re-solved every 3 degrees, nearest branch).
"""
import math
import bpy
from mathutils import Vector
from obm_core import tag, IN, recolor
from families import closer_lib as C

ITEMS = {
    "Cover": ("Cover (887F30)", "1", (0, 0, 2.5), ""),
    "Pinion Neck": ("Pinion", "2", (0, 0, 1.5), ""),
    "Main Arm": ("Main arm", "3", (0, -2.0, -1.0), "door"),
    "Forearm": ("Forearm", "4", (0, -3.0, -1.5), "door"),
    "Arm Shoe": ("Arm shoe", "5", (0, -4.0, -2.0), "door"),
    "PA Bracket": ("Parallel arm bracket", "6", (0, -4.5, -2.5), "door"),
}


def build(job):
    mount, arm = job.get("mount", "regular"), job.get("arm", "688F95")
    pn = job.get("part_number", "")
    # DC8210 parallel arm: add what the installation instructions (MDI 1053878) and template T31052 (MDI 1058811)
    # call for. Like the shared fasteners, these are left out when prove_definitions builds with screws=False,
    # so the definition still proves the skill's own geometry.
    full = mount == "parallel" and job.get("screws", True)
    saved = (dict(C.MOUNTS["parallel"]), C.build_pa_bracket, C.build_main_arm)
    added = []
    try:
        if full:
            from families import closer_dc8210_parts as D
            D.patch(C)
        m = C.build(mount, arm, job.get("_outdir", "."))
        if full:
            added = D.add(C, job)
    finally:
        C.MOUNTS["parallel"].clear(); C.MOUNTS["parallel"].update(saved[0])
        C.build_pa_bracket, C.build_main_arm = saved[1], saved[2]
    added_names = {o.name for o in added}
    fin = job.get("finish", "689")
    if fin != "689":   # the skill paints everything 689 aluminum; recolour cover, groove and arm for the ordered finish
        recolor("689 Aluminum", fin, part="Cover"); recolor("689 Groove", fin, shade=0.45, part="Groove"); recolor("689 Aluminum Arm", fin, shade=0.93, part="Arm")
    cfg = C.MOUNTS[mount]
    for o in list(bpy.data.collections["Render Rig"].objects):
        bpy.data.objects.remove(o, do_unlink=True)
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    main = next(o for o in meshes if o.name.endswith("Main Arm"))
    fore = next(o for o in meshes if o.name.endswith("Forearm"))

    # poses: the skill's solver at each angle; stop where the arm can no longer reach
    degs, table, max_deg = [], {o.name: [] for o in meshes}, 0
    for deg in range(0, 181, 5):
        elbow = m["pose"](deg)
        s = Vector((fore.location.x / IN, -fore.location.y / IN))
        if abs((elbow - s).length - m["LF"]) > 0.02:
            break
        max_deg = deg; degs.append(deg)
        for o in meshes:
            mw = o.matrix_world
            loc = mw.translation / IN
            table[o.name].append([round(loc.x, 4), round(loc.y, 4), round(loc.z, 4), round(mw.to_euler().z, 5)])
    m["pose"](0)
    # flatten: no parents in the exported file, every part keeps its closed-pose placement
    for o in meshes:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    for o in [o for o in bpy.context.scene.objects if o.type == 'EMPTY']:
        bpy.data.objects.remove(o, do_unlink=True)
    # close tiny openings left by booleans (the skill's PA bracket had 10 open edges); shape unchanged
    import bmesh
    for o in meshes:
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        edges = [e for e in bm.edges if not e.is_manifold]
        if edges:
            bmesh.ops.holes_fill(bm, edges=edges, sides=0)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(o.data); bm.free()
    for o in meshes:
        if o.name in added_names:          # tagged where they were built
            continue
        key = next((k for k in ITEMS if o.name.endswith(k)), None)
        comp, item, ex, mv = ITEMS.get(key, (o.name, "", (0, -1, 0), ""))
        # which side rides the door: the cover (regular / parallel) or the shoe (top jamb)
        if cfg["door"] == "closer":
            mv = "door"
        tag(o, comp + (f" {arm}" if key in ("Main Arm", "Forearm", "Arm Shoe") else ""), item, ex, mv, pn)
    out = {
        "family": "closer_dc8000", "part_number": pn, "mount": mount, "model": cfg["model"], "arm": arm,
        "source": "surface-closer-creator skill (approved Dec 2026): Corbin Russwin DC8000 catalog 45528 06/26",
        "estimates": ["sizes the catalog does not give are estimated (no templates used)", "lettering on arms omitted",
                      "visual model: do not take clearances or hole locations from it"],
        "motions": {"door": {"type": "pose", "axis": [0, 0, 1], "range_deg": [0, max_deg]}},
        "poses": {"deg": degs, "parts": table},
        "published": [
            {"label": "Cover length (catalog: 12\" = 305 mm)", "value": 12.0, "tol": 0.03, "measure": {"kind": "size", "node": "Cover", "axis": "x"}},
            {"label": "Cover height", "value": C.H, "tol": 0.03, "measure": {"kind": "size", "node": "Cover", "axis": "z"}},
        ],
    }
    if full:
        vals, pub, est, src = D.manifest_extras(C, job)
        out["values"], out["source"], out["estimates"] = vals, src, est
        out["published"] = out["published"] + pub
    return out
