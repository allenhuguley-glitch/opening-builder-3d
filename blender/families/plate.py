"""Flat protection plates (kick, mop, armor) - e.g. Rockwood K1050. Beveled 3 sides (top + 2 vertical edges),
.050" stainless; countersunk screw holes with the furnished screws (Rockwood K1050 cut sheet: #6 x 5/8" oval head
sheet metal screws). Hole layout is an ESTIMATE until checked against a Rockwood drawing."""
import math
import bmesh
from obm_core import finish_mat, prism, tag, boolean, obj_from_bm
import fasteners as F

SCREW = ("OH", "#6", 0.625, "Rockwood K1050 cut sheet: #6 x 5/8\" oval head sheet metal screws")


def holes(W, H, edge_x=0.75, edge_z=0.5, max_sp=10.0):
    """ESTIMATE: a row 1/2" in from the top and bottom edges, 3/4" in from each side, spaced no more than 10"."""
    n = max(2, math.ceil((W - 2 * edge_x) / max_sp) + 1)
    xs = [-W / 2 + edge_x + i * (W - 2 * edge_x) / (n - 1) for i in range(n)]
    zs = [edge_z, H - edge_z] if H > 2 * edge_z + 0.5 else [H / 2]
    return [(x, z) for z in zs for x in xs]


def _csink(x, z, T, r0, r1, m):
    bm = bmesh.new(); n = 32
    prof = [(-T - 0.02, r0 + 0.02), (-T, r0), (-T + (r0 - r1) / math.tan(math.radians(41)), r1), (0.02, r1)]
    rings = [[bm.verts.new((x + r * math.cos(2 * math.pi * i / n), y, z + r * math.sin(2 * math.pi * i / n))) for i in range(n)] for y, r in prof]
    for j in range(len(prof) - 1):
        for i in range(n):
            bm.faces.new((rings[j][i], rings[j][(i + 1) % n], rings[j + 1][(i + 1) % n], rings[j + 1][i]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    return obj_from_bm("h", bm, m)


def build(job):
    H, W, T = float(job["height"]), float(job["width"]), float(job.get("thick", 0.05))
    pn = job.get("part_number", "")
    m = finish_mat(job.get("finish", "US32D"))
    # plate lies in the XZ plane (door face), thickness toward -Y (away from door)
    pts = [(-W / 2, 0), (W / 2, 0), (W / 2, -T), (-W / 2, -T)]
    o = prism(pts, 0, H, m, "Kick Plate")
    tag(o, "Protection plate", "1", (0, -1.0, 0), "", pn)
    hd, size, ln, src = SCREW
    hr = F.DIA[size] * F.HEADS[hd][0] / 2
    hl = holes(W, H) if job.get("screws", True) else []
    for k, (x, z) in enumerate(hl):
        boolean(o, _csink(x, z, T, hr, F.DIA[size] / 2 + 0.01, m), 'DIFFERENCE')
        s = F.screw(f"Plate Screw {k + 1}", hd, size, ln, (x, -T, z), (0, 1, 0), m, wood=True)
        tag(s, "Plate screw #6 x 5/8 oval head SMS", "2", (0, -1.5, 0), "", pn)
        s["obm_source"] = src
    return {"family": "plate", "part_number": pn, "source": "Rockwood protection plate catalog (ordered size); " + src,
            "estimates": ["edge bevel not modeled", f"screw hole layout ({len(hl)} holes, 1/2\" from top/bottom, 3/4\" from sides, <= 10\" apart)"],
            "published": [
                {"label": "Height", "value": H, "tol": 0.01, "measure": {"kind": "size", "node": "Kick Plate", "axis": "z"}},
                {"label": "Width", "value": W, "tol": 0.01, "measure": {"kind": "size", "node": "Kick Plate", "axis": "x"}},
                {"label": "Thickness", "value": T, "tol": 0.002, "measure": {"kind": "size", "node": "Kick Plate", "axis": "y"}}]}
