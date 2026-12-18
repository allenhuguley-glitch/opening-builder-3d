"""Flat protection plates (kick, mop, armor) - e.g. Rockwood K1050, .050" stainless; countersunk screw holes with the
furnished screws (Rockwood catalog MDI 1014778 p.75 (C1): #6 x 5/8" OH SMS). "All edges come beveled" (same page):
all four edges are beveled on the room face; the door face stays flat. The catalog gives no bevel size (HVBEV heavy
bevel is an option, so the standard bevel is the light one) and no hole layout; the Kick/Armor Plate Fastener Prep
sheet (MDI 1183595) gives drill sizes only."""
import math
import bmesh
from obm_core import finish_mat, prism, tag, boolean, obj_from_bm
import fasteners as F

SCREW = ("OH", "#6", 0.625, "Rockwood catalog MDI 1014778 p.75 (C1): #6 x 5/8\" OH SMS (type AB, Fastener Prep MDI 1183595)")
BEVEL, LAND = 0.125, 0.015   # no document gives it: bevel 1/8" wide down to a .015" edge (catalog: "All edges come beveled")
# Pencil bevel (person 12/18/2026: "just a very small pencil bevel on the edges"): a 1/64" x 45 deg edge break on the
# room face. Jobs pass {"bevel": PENCIL, "edge": T - PENCIL}. No document gives the size (catalog MDI 1014778 p.75 and the
# K1050 cut sheet say only "All edges come beveled"; HVBEV heavy bevel is the option).
PENCIL = 1 / 64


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


def _beveled(W, H, T, b, land, m):
    """Plate with all four room-face edges beveled: door face W x H at y=0, full size up to y=-land, room face inset by b."""
    bm = bmesh.new()
    def ring(y, i):
        return [bm.verts.new((x, y, z)) for x, z in ((-W / 2 + i, i), (W / 2 - i, i), (W / 2 - i, H - i), (-W / 2 + i, H - i))]
    rs = [ring(0, 0), ring(-land, 0), ring(-T, b)] if b > 0 else [ring(0, 0), ring(-T, 0)]
    bm.faces.new(rs[0]); bm.faces.new(rs[-1][::-1])
    for a, c in zip(rs, rs[1:]):
        for i in range(4):
            bm.faces.new((a[i], a[(i + 1) % 4], c[(i + 1) % 4], c[i]))
    return obj_from_bm("Kick Plate", bm, m)


def build(job):
    H, W, T = float(job["height"]), float(job["width"]), float(job.get("thick", 0.05))
    pn = job.get("part_number", "")
    m = finish_mat(job.get("finish", "US32D"))
    # plate lies in the XZ plane (door face), thickness toward -Y (away from door)
    bev = float(job.get("bevel", BEVEL))   # 0 = square edges
    land = min(float(job.get("edge", LAND)), T)   # straight edge left on the door side under the bevel
    o = _beveled(W, H, T, bev, land, m)
    tag(o, "Protection plate", "1", (0, -1.0, 0), "", pn)
    hd, size, ln, src = SCREW
    hr = F.DIA[size] * F.HEADS[hd][0] / 2
    hl = holes(W, H) if job.get("screws", True) else []
    for k, (x, z) in enumerate(hl):
        boolean(o, _csink(x, z, T, hr, F.DIA[size] / 2 + 0.01, m), 'DIFFERENCE')
        s = F.screw(f"Plate Screw {k + 1}", hd, size, ln, (x, -T, z), (0, 1, 0), m, wood=True)
        tag(s, "Plate screw #6 x 5/8 oval head SMS", "2", (0, -1.5, 0), "", pn)
        s["obm_source"] = src
    return {"family": "plate", "part_number": pn, "source": "Rockwood catalog MDI 1014778 p.75 (C1): K1050 .050\" stainless, US32D, all edges beveled, ordered size; " + src,
            "estimates": [(f"no document gives it: bevel size ({BEVEL}\" wide to a {LAND}\" edge on all four edges; catalog MDI 1014778 p.75 says only \"All edges come beveled\")"
                           if "edge" not in job else
                           f"no document gives it: pencil bevel {bev:.4f}\" wide x {T - land:.4f}\" deep on all four room-face edges (person 12/18/2026: \"just a very small pencil bevel\"; catalog MDI 1014778 p.75 and K1050 cut sheet say only \"All edges come beveled\")"),
                          f"no document gives it: screw hole layout ({len(hl)} holes, 1/2\" from top/bottom, 3/4\" from sides, <= 10\" apart); catalog MDI 1014778 p.75 and Fastener Prep MDI 1183595 give no layout"],
            "published": [
                {"label": "Height", "value": H, "tol": 0.01, "measure": {"kind": "size", "node": "Kick Plate", "axis": "z"}},
                {"label": "Width", "value": W, "tol": 0.01, "measure": {"kind": "size", "node": "Kick Plate", "axis": "x"}},
                {"label": "Thickness", "value": T, "tol": 0.002, "measure": {"kind": "size", "node": "Kick Plate", "axis": "y"}}],
            "bevel": {"width": bev if bev > 0 else 0.0, "edge": land if bev > 0 else T}}
