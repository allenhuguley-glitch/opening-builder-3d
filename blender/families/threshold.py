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
    tag(o, "Threshold", "1", (0, 0, -1.0), "", pn)
    return {"family": "threshold", "part_number": pn, "source": "Pemko catalog 171A",
            "estimates": ["flute pitch 1/8\""],
            "published": [
                {"label": "Height", "value": h, "tol": 0.01, "measure": {"kind": "size", "node": "Threshold", "axis": "z"}},
                {"label": "Width", "value": W, "tol": 0.01, "measure": {"kind": "size", "node": "Threshold", "axis": "y"}},
                {"label": "Length", "value": L, "tol": 0.01, "measure": {"kind": "size", "node": "Threshold", "axis": "x"}}],
            "bevel_slope": 0.5}
