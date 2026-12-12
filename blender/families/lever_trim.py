"""Lever trim (lever + rose) — from the lever-creator skill (proven on Sargent LNL, Dec 2026).

Door face = plane Y=0, trim projects toward -Y. Rose and shank concentric at x=0, z=0 (hub axis).
Lever local: u along the lever (0 = back edge of shank), v = projection from door, w = vertical.
World = ((shank_r - u), -v, w) inches. RH lever points -X when facing the trim; LH is mirrored.
Method for L and P: extruded grip with elevation polynomials, shank union (remesh step from the skill
is replaced by a bevel, noted in the manifest). Loft levers (B, E, F, W, A) need their spec entry first.
"""
import math, bmesh
from obm_core import finish_mat, mat, obj_from_bm, revolve, cylinder, boolean, bevel, tag, box

LEVERS = {
    # Sargent L lever (LNL): catalog + user's photo fit, lever-creator skill
    "L": dict(length=5.0, proj=2.375, tip_ret=0.3125, shank_r=0.5, depth0=0.47, depth1=0.18,
              top=(0.5, 0.3201, -0.4237, 0.0308), bot=(-0.5, -0.4028, 0.5523, -0.0384),
              source="Sargent 8200 cut sheet p.11 (length, projection, tip) + photo fit (elevation), lever-creator skill",
              estimates=["shank and bar thickness measured off the plan drawing", "remesh smoothing replaced by bevel"]),
}
ROSES = {
    "LN": dict(dia=2.0, thick=0.3125, source="Sargent LN rose cut sheet (2\" x 5/16\")"),
}


def bezier(p0, p1, p2, p3, n):
    out = []
    for i in range(n + 1):
        t = i / n; a = (1 - t) ** 3; b = 3 * t * (1 - t) ** 2; c = 3 * t * t * (1 - t); d = t ** 3
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


def grip(L, m, name):
    sc = L["shank_r"]; length = L["length"]; P = L["proj"]
    ub = length - 1.0
    outer = [(sc + i * 0.05, P) for i in range(int((ub - sc) / 0.05) + 1)]
    outer += bezier((ub, P), (length - 0.3, P), (length, P - 0.55), (length, L["tip_ret"]), 40)[1:]
    # inner edge: offset toward the inside of the curve by a depth tapering from depth0 to depth1
    inner = []
    for i, (u, v) in enumerate(outer):
        a = outer[max(i - 1, 0)]; b = outer[min(i + 1, len(outer) - 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]; n = math.hypot(tx, ty) or 1
        nx, ny = ty / n, -tx / n  # right-hand normal points toward the door / inside of curl
        s = max(0.0, min(1.0, (u - sc) / (length - sc)))
        d = L["depth0"] + (L["depth1"] - L["depth0"]) * s
        inner.append((u + nx * d, v + ny * d))
    loop = outer + inner[::-1]

    def zt(u):
        s = max(0.0, min(1.0, (u - sc) / (length - sc))); c = L["top"]
        return (c[0] + c[1] * s + c[2] * s * s + c[3] * s ** 3) * 0.994
    def zb(u):
        s = max(0.0, min(1.0, (u - sc) / (length - sc))); c = L["bot"]
        return (c[0] + c[1] * s + c[2] * s * s + c[3] * s ** 3) * 0.994

    bm = bmesh.new()
    lo = [bm.verts.new((sc - u, -v, zb(u))) for u, v in loop]
    hi = [bm.verts.new((sc - u, -v, zt(u))) for u, v in loop]
    bm.faces.new(lo[::-1]); bm.faces.new(hi)
    for i in range(len(loop)):
        j = (i + 1) % len(loop)
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4], quad_method='BEAUTY', ngon_method='BEAUTY')
    return obj_from_bm(name, bm, m)


def build(job):
    L = LEVERS[job.get("lever", "L")]; R = ROSES[job.get("rose", "LN")]
    pn = job.get("part_number", ""); hand = job.get("hand", "RH")
    m = finish_mat(job.get("finish", "US26D"))
    rose = revolve([(0.0005, 0), (R["dia"] / 2, 0), (R["dia"] / 2, -R["thick"]), (0.0005, -R["thick"])], "Rose", m, 96, 'Y')
    bevel(rose, 0.06, 5, 40)
    tag(rose, "Rose", "1", (0, -1.2, 0), "", pn)
    g = grip(L, m, "Lever")
    bevel(g, 0.05, 3, 60)
    sh = cylinder("shank", L["shank_r"], R["thick"], L["proj"], m, 128, 'Y')  # along -Y after revolve sign
    sh.scale.y = -1
    import bpy
    with bpy.context.temp_override(object=sh, active_object=sh, selected_editable_objects=[sh]):
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    boolean(g, sh, 'UNION')
    tag(g, "Lever (" + job.get("lever", "L") + ")", "2", (0, -2.5, 0), "lever", pn)
    sp = box("Spindle", -0.19, 0.19, 0.0, 1.2, -0.19, 0.19, mat("Steel", (0.6, 0.6, 0.62), 0.4, 1.0))
    tag(sp, "Spindle (estimate)", "3", (0, 1.5, 0), "lever", pn)
    if hand == "LH":
        for o in (rose, g, sp):
            o.scale.x = -1
    return {
        "family": "lever_trim", "part_number": pn, "hand": hand, "source": L["source"] + "; " + R["source"],
        "estimates": L["estimates"] + ["spindle size"],
        "motions": {"lever": {"type": "rotate", "axis": [0, 1, 0], "origin": [0, 0, 0], "range_deg": [0, 45]}},
        "published": [
            {"label": "Lever length", "value": L["length"], "tol": 0.02, "measure": {"kind": "size", "node": "Lever", "axis": "x"}},
            {"label": "Projection from door", "value": L["proj"], "tol": 0.02, "measure": {"kind": "reach_origin", "node": "Lever", "axis": "y"}},
            {"label": "Rose diameter", "value": R["dia"], "tol": 0.01, "measure": {"kind": "size", "node": "Rose", "axis": "x"}},
            {"label": "Rose thickness", "value": R["thick"], "tol": 0.01, "measure": {"kind": "size", "node": "Rose", "axis": "y"}},
        ],
    }
