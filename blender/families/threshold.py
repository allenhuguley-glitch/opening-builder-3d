"""Saddle thresholds — e.g. Pemko 171A (5" x 1/2", 1:2 beveled edges, fluted top). Length along X, width along Y."""
from obm_core import finish_mat, prism, box, boolean, tag


def build(job):
    L, W, h = float(job["length"]), float(job.get("width", 5.0)), float(job.get("height", 0.5))
    pn = job.get("part_number", "")
    m = finish_mat(job.get("finish", "689"))
    bev = h * 2.0
    o = prism([(-W / 2, 0), (W / 2, 0), (W / 2 - bev, h), (-W / 2 + bev, h)], -L / 2, L / 2, m, "Threshold")
    o.rotation_euler = (0, 1.5707963, 0)  # extrusion along X
    import bpy
    with bpy.context.temp_override(object=o, active_object=o, selected_editable_objects=[o]):
        bpy.ops.object.transform_apply(rotation=True)
    # profile was drawn in XY (y = height): rotate so height is +Z
    o.rotation_euler = (1.5707963, 0, 0)
    with bpy.context.temp_override(object=o, active_object=o, selected_editable_objects=[o]):
        bpy.ops.object.transform_apply(rotation=True)
    n = int((W - 2 * bev) / 0.125)
    for i in range(1, n):  # flutes
        y = -W / 2 + bev + i * 0.125
        boolean(o, box("f", -L / 2 - 0.1, L / 2 + 0.1, y - 0.02, y + 0.02, h - 0.02, h + 0.1, m), 'DIFFERENCE')
    # fasteners (Pemko/Markar full line catalog, General Information: thresholds punched on 12" centers, single row
    # under 8" wide, supplied with #10 flat head screws)
    import math, bmesh, fasteners as F
    from obm_core import obj_from_bm
    src = "Pemko full line catalog, General Information (12\" centers, #10 flat head screws)"
    xs = [k * 12.0 for k in range(-int((L / 2 - 1.0) // 12), int((L / 2 - 1.0) // 12) + 1)] if job.get("screws", True) else []
    r0, r1 = F.DIA["#10"] * F.HEADS["FH"][0] / 2, F.DIA["#10"] / 2 + 0.012
    for k, x in enumerate(xs):
        bm = bmesh.new(); n = 32; dep = (r0 - r1) / math.tan(math.radians(41))
        prof = [(h + 0.12, r0 + 0.1), (h, r0), (h - dep, r1), (-0.05, r1)]
        rings = [[bm.verts.new((x + r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), zz)) for i in range(n)] for zz, r in prof]
        for j in range(len(prof) - 1):
            for i in range(n):
                bm.faces.new((rings[j][i], rings[j][(i + 1) % n], rings[j + 1][(i + 1) % n], rings[j + 1][i]))
        bm.faces.new(rings[0]); bm.faces.new(rings[-1][::-1])
        boolean(o, obj_from_bm("h", bm, m), 'DIFFERENCE')
    for k, x in enumerate(xs):
        s = F.screw(f"Threshold Screw {k + 1}", "FH", "#10", 1.5, (x, 0, h), (0, 0, -1), m, wood=True)
        tag(s, "Threshold screw #10 flat head", "2", (0, 0, 1.5), "", pn)
        s["obm_source"] = src
    tag(o, "Threshold", "1", (0, 0, -1.0), "", pn)
    return {"family": "threshold", "part_number": pn, "source": "Pemko catalog 171A",
            "estimates": ["flute pitch 1/8\"", "screw length 1-1/2 and anchors (floor type) not stated; holes centred on the length"],
            "published": [
                {"label": "Height", "value": h, "tol": 0.01, "measure": {"kind": "size", "node": "Threshold", "axis": "z"}},
                {"label": "Width", "value": W, "tol": 0.01, "measure": {"kind": "size", "node": "Threshold", "axis": "y"}},
                {"label": "Length", "value": L, "tol": 0.01, "measure": {"kind": "size", "node": "Threshold", "axis": "x"}}],
            "bevel_slope": 0.5}
