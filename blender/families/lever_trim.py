"""Lever trim (lever + rose) — from the lever-creator skill (proven on Sargent LNL, Dec 2026).

Door face = plane Y=0, trim projects toward -Y. Rose and shank concentric at x=0, z=0 (hub axis).
Lever local: u along the lever (0 = back edge of shank), v = projection from door, w = vertical.
World = ((shank_r - u), -v, w) inches. RH lever points -X when facing the trim; LH is mirrored.
Method (lever-creator revision approved 2026-12-10): rounded-rectangle loft along the plan path, revolved
shank with a 0.14" filleted rim, joined, voxel remeshed and smoothed. The program decimates the result for
the viewer (performance choice). Loft levers (B, E, F, W, A) need their spec entry first.
"""
import math, bmesh
from obm_core import finish_mat, mat, obj_from_bm, revolve, cylinder, boolean, bevel, tag, box, IN

LEVERS = {
    # Sargent L lever (LNL): catalog + user's photo fit, lever-creator skill
    "L": dict(length=5.0, proj=2.375, tip_ret=0.3125, shank_r=0.5, depth0=0.47, depth1=0.18,
              path=[(3.9, 2.375), (4.75, 2.375), (5.0, 1.7), (5.0, 0.3125)], edge_r=0.14, tip_round=0.08,
              top=(0.5, 0.3201, -0.4237, 0.0308), bot=(-0.5, -0.4028, 0.5523, -0.0384),
              source="Sargent 8200 cut sheet p.11 (length, projection, tip) + photo fit (elevation), lever-creator skill",
              estimates=["shank and bar thickness measured off the plan drawing", "0.14\" edge radius and return-bend control points (lever-creator)"]),
}
ROSES = {
    "LN": dict(dia=2.0, thick=0.3125, source="Sargent LN rose cut sheet (2\" x 5/16\")",
               # 7800/8200 installation instructions: the rose screws onto the adapter and plate assembly (F), which is
               # held by two #8-32 screws (G); parts list 01-1495 machine screw #8-32 x 5/8
               screws=dict(n=2, size="#8", length=0.625, head="FH", pn="01-1495", spacing=1.25,
                           source="SARGENT 7800/8200 installation instructions (trim step: two #8-32 screws (G); parts list 01-1495 #8-32 x 5/8)")),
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


def _bez(P, t):
    a = (1 - t) ** 3; b = 3 * t * (1 - t) ** 2; c = 3 * t * t * (1 - t); d = t ** 3
    return (a * P[0][0] + b * P[1][0] + c * P[2][0] + d * P[3][0], a * P[0][1] + b * P[1][1] + c * P[2][1] + d * P[3][1])


def grip_loft(L):
    """lever-creator revision approved 2026-12-10: one loft of rounded-rectangle sections along the outer
    plan path (straight at the projection, then the Bezier return), depth tapering with arc length,
    tip rounded over the last 0.08" on a quarter circle, both ends capped flat. Returns a bmesh in inches."""
    sc, length, P = L["shank_r"], L["length"], L["proj"]
    dense = [(sc + (L["path"][0][0] - sc) * i / 400, P) for i in range(400)] + [_bez(L["path"], i / 800) for i in range(801)]
    arc = [0.0]
    for (a, b), (c, d) in zip(dense, dense[1:]):
        arc.append(arc[-1] + math.hypot(c - a, d - b))
    total = arc[-1]; tr = L["tip_round"]
    st = [i * 0.03 for i in range(int((total - tr) / 0.03) + 1)] + [total - tr + tr * (1 - math.cos(math.pi / 2 * k / 12)) for k in range(1, 13)]
    st = sorted(set(round(x, 6) for x in st if x <= total))

    def at(sv):
        j = max(1, next((k for k, x in enumerate(arc) if x >= sv), len(arc) - 1))
        f = (sv - arc[j - 1]) / ((arc[j] - arc[j - 1]) or 1)
        u = dense[j - 1][0] + f * (dense[j][0] - dense[j - 1][0]); v = dense[j - 1][1] + f * (dense[j][1] - dense[j - 1][1])
        tx, ty = dense[j][0] - dense[j - 1][0], dense[j][1] - dense[j - 1][1]; n = math.hypot(tx, ty) or 1
        return u, v, ty / n, -tx / n          # inward normal (toward the door / inside of the curl)

    def poly(c, s):
        return c[0] + c[1] * s + c[2] * s * s + c[3] * s ** 3

    bm = bmesh.new(); rings = []
    for sv in st:
        u, v, nx, ny = at(sv)
        d = L["depth0"] + (L["depth1"] - L["depth0"]) * sv / total
        s = max(0.0, min(1.0, (u - sc) / (length - sc)))
        zt, zb = poly(L["top"], s), poly(L["bot"], s)
        k = 1.0
        if sv > total - tr:                    # quarter-circle tip rounding
            x = (sv - (total - tr)) / tr; k = max(0.08, math.sqrt(max(0.0, 1 - x * x)))
        h = (zt - zb) * k; zc = (zt + zb) / 2; dd = d * k
        r = min(L["edge_r"], 0.48 * dd, 0.48 * h)
        # section in (depth a from the outer edge inward, height z), rounded rectangle, 9 points per corner
        a0 = d / 2 - dd / 2; a1 = d / 2 + dd / 2; z0, z1 = zc - h / 2, zc + h / 2
        pts = []
        for (ca, cz, ang0) in ((a1 - r, z1 - r, 0), (a0 + r, z1 - r, 90), (a0 + r, z0 + r, 180), (a1 - r, z0 + r, 270)):
            for q in range(9):
                t = math.radians(ang0 + 90 * q / 8); pts.append((ca + r * math.cos(t), cz + r * math.sin(t)))
        rings.append([bm.verts.new((sc - (u + nx * aa), -(v + ny * aa), zz)) for aa, zz in pts])
    n = len(rings[0])
    for A, B in zip(rings, rings[1:]):
        for i in range(n):
            bm.faces.new((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    return bm


# ---- LN trim mounting parts (outside trim pack), person's rule: every part and fastener on the parts list ----
DOOR = 1.75     # 1055246 parts list footnote: parts specified for 1-3/4" thick doors
SPINDLE = dict(sq=0.3125, y0=-1.482, y1=DOOR / 2)    # into the lever's square hole (1.482 deep, A5759B) to the lock hub
TRIM_SRC = ("; 7800/8200 installation instructions A7772-8 (MDI 1055246) p.1 parts list items 5-10 and steps 7-9; "
            "trim mounting kit A5759B (MDI 1055239) outside trim pack items 8-12 and outside lever specification")


def trim_pack(F, R, rose, steel, pn):
    """Adapter and plate assembly, cap nut, 2 washers, 2 mounting posts (fixed) and 2 spindle springs (ride the lever).
    Door face y=0, trim toward -y, door toward +y. Shapes not dimensioned in either document: labeled estimates."""
    from obm_core import parent
    sc = R["screws"]; posts_z = [(k - (sc["n"] - 1) / 2) * sc["spacing"] for k in range(sc["n"])]
    t = 0.06
    plate = cylinder("Adapter and Plate", 0.85, -t, 0.0, steel, 64, 'Y')
    boolean(plate, cylinder("hub", 0.62, -0.22, -t + 0.001, steel, 64, 'Y'), 'UNION')       # threaded collar the rose screws onto
    boolean(plate, cylinder("bore", 0.30, -0.4, 0.1, steel, 48, 'Y'), 'DIFFERENCE')        # clears the 5/8-18 lever hub
    tag(plate, "Adapter and plate assembly", "8", (0, -0.6, 0), "", pn)
    out = [plate]
    for k, (y0, y1) in enumerate(((-0.25, -0.22), (-0.3125, -0.2825)), 1):
        w = cylinder(f"Washer {k}", 0.42, y0, y1, steel, 48, 'Y')
        boolean(w, cylinder("h", 0.32, y0 - 0.1, y1 + 0.1, steel, 48, 'Y'), 'DIFFERENCE')
        tag(w, "Washer 01-0079", "7", (0, -0.9 - 0.15 * k, 0), "", pn); out.append(w)
    nut = revolve([(0.3125, -0.2825), (0.40, -0.2825), (0.40, -0.25), (0.3125, -0.25)], "Cap Nut", steel, 48, 'Y')   # ring on the 5/8-18 hub
    tag(nut, "Cap nut 82-0184", "6", (0, -1.05, 0), "", pn); out.append(nut)
    for k, z in enumerate(posts_z, 1):
        p = cylinder(f"Mounting Post {k}", 0.125, 0.0, DOOR - 0.03, steel, 24, 'Y', (0, 0, z))
        boolean(p, cylinder("head", 0.19, -t, 0.001, steel, 24, 'Y', (0, 0, z)), 'UNION')
        tag(p, "Mounting post 81-0723", "9", (0, 0.8, 0), "", pn); out.append(p)
    springs = []
    for k, y in enumerate((SPINDLE["y0"], SPINDLE["y0"] - 0.30), 1):   # large end first, into the lever's spindle hole
        s = F.spring(f"Spindle Spring {k}", 0.30, 0.03, 0.28, (0, y - 0.01, 0), (0, -1, 0), steel, 5)
        tag(s, "Spindle spring (outside trim pack)", "12", (0, -3.2 - 0.3 * k, 0), "lever", pn)
        s["obm_internal"] = True; springs.append(s)
    for o in out:
        parent(o, rose)
    return {"lever": springs, "estimates": [
        "no document gives it: adapter and plate outline, collar and thickness (A5759B: 'shape will vary with the trim design'); sized to sit under the 2\" LN rose",
        "no document gives it: cap nut and washer sizes (fit to the 5/8-18 lever hub, A5759B)",
        "no document gives it: mounting post diameter and head; length to suit a 1-3/4\" door (1055246 footnote)",
        "no document gives it: spindle 82-0368 length (from the lever's 1.482 square hole to the lock hub at mid-door)",
        "no document gives it: spindle spring coil size (fits the lever's .3445 spring bore, A5759B)"]}


def shank_profile(L, rose_t):
    """the lever's round end: radius shank_r from the rose face to the lever's outer face, outer rim filleted edge_r"""
    r, P, f = L["shank_r"], L["proj"], L["edge_r"]
    prof = [(0.0005, rose_t), (r, rose_t)]
    prof += [(r - f + f * math.cos(math.radians(90 * q / 8)), P - f + f * math.sin(math.radians(90 * q / 8))) for q in range(9)]
    prof += [(0.0005, P)]
    return [(rr, -h) for rr, h in prof]        # trim projects toward -Y


def build(job):
    L = LEVERS[job.get("lever", "L")]; R = ROSES[job.get("rose", "LN")]
    pn = job.get("part_number", ""); hand = job.get("hand", "RH")
    m = finish_mat(job.get("finish", "US26D"))
    rose = revolve([(0.0005, 0), (R["dia"] / 2, 0), (R["dia"] / 2, -R["thick"]), (0.0005, -R["thick"])], "Rose", m, 96, 'Y')
    bevel(rose, 0.06, 5, 40)
    tag(rose, "Rose", "1", (0, -1.2, 0), "", pn)
    import bpy
    bm = grip_loft(L)
    g = obj_from_bm("Lever", bm, m)
    shank = revolve(shank_profile(L, R["thick"]), "shank", m, 128, 'Y')
    # one mesh, overlapping closed solids, then fuse: voxel remesh and smoothing (lever-creator step 7)
    with bpy.context.temp_override(active_object=g, selected_editable_objects=[g, shank], object=g):
        bpy.ops.object.join()
    vox = float(job.get("voxel_in", 0.005))   # lever-creator: 0.005"
    rm = g.modifiers.new("Remesh", 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = vox * IN; rm.use_smooth_shade = True
    with bpy.context.temp_override(object=g, active_object=g):
        bpy.ops.object.modifier_apply(modifier=rm.name)
    sm = g.modifiers.new("Smooth", 'SMOOTH'); sm.factor = 0.5; sm.iterations = 6
    with bpy.context.temp_override(object=g, active_object=g):
        bpy.ops.object.modifier_apply(modifier=sm.name)
    vg = g.vertex_groups.new(name="junction")
    for v in g.data.vertices:
        x, y = v.co.x / IN, -v.co.y / IN
        if y > 1.85 and -0.55 < x < 0.3:
            vg.add([v.index], max(0.0, 1.0 - abs(x + 0.12) / 0.43), 'REPLACE')
    sj = g.modifiers.new("SmoothJ", 'SMOOTH'); sj.factor = 1.0; sj.iterations = 40; sj.vertex_group = "junction"
    with bpy.context.temp_override(object=g, active_object=g):
        bpy.ops.object.modifier_apply(modifier=sj.name)
    if job.get("decimate", 0.05) < 1:   # program performance: fewer triangles for the viewer, shape unchanged within ~0.002"
        dm = g.modifiers.new("Dec", 'DECIMATE'); dm.ratio = float(job.get("decimate", 0.05))
        with bpy.context.temp_override(object=g, active_object=g):
            bpy.ops.object.modifier_apply(modifier=dm.name)
    g.data.materials.clear(); g.data.materials.append(m)
    for p in g.data.polygons:
        p.material_index = 0; p.use_smooth = True
    tag(g, "Lever (" + job.get("lever", "L") + ")", "2", (0, -2.5, 0), "lever", pn)
    full = job.get("screws", True)       # trim-pack parts and fasteners (left out when prove_definitions compares)
    steel = mat("Steel", (0.6, 0.6, 0.62), 0.4, 1.0)
    if full:   # 82-0368, 5/16 square: the lever's spindle hole is .3135-.3155 square (A5759B outside lever spec)
        h = SPINDLE["sq"] / 2
        sp = box("Spindle", -h, h, SPINDLE["y0"], SPINDLE["y1"], -h, h, steel)
        tag(sp, "Spindle 82-0368, 5/16 square", "5", (0, 1.5, 0), "lever", pn)
    else:
        sp = box("Spindle", -0.19, 0.19, 0.0, 1.2, -0.19, 0.19, steel)
        tag(sp, "Spindle (estimate)", "3", (0, 1.5, 0), "lever", pn)
    extra_est, moving_extra = [], []
    sc = R.get("screws")
    if sc and full:
        import fasteners as F
        from obm_core import parent
        extra_est.append("rose screw spacing 1-1/4 (hidden under the rose; spacing not in the instructions)")
        kit = trim_pack(F, R, rose, steel, pn)
        moving_extra = kit["lever"]
        for k in range(sc["n"]):
            z = (k - (sc["n"] - 1) / 2) * sc["spacing"]
            # A5759B: the #8-32 x 5/8 screws come in the inside trim pack and thread into these mounting posts
            o = F.screw(f"Rose Screw {k + 1}", sc["head"], sc["size"], sc["length"], (0, DOOR + 0.06, z), (0, -1, 0), steel)
            tag(o, "Adapter plate screw #8-32 x 5/8 (inside trim pack, into the mounting posts)", "G", (0, 1.2, 0), "", sc["pn"])
            o["obm_source"] = sc["source"] + "; A5759B (MDI 1055239) inside trim pack item 3"
        extra_est += kit["estimates"]
    if hand == "LH":
        for o in (rose, g, sp):
            o.scale.x = -1
    return {
        "family": "lever_trim", "part_number": pn, "hand": hand, "source": L["source"] + "; " + R["source"],
        "estimates": L["estimates"] + ([] if full else ["spindle size"]) + extra_est,
        "motions": {"lever": {"type": "rotate", "axis": [0, 1, 0], "origin": [0, 0, 0], "range_deg": [0, 45]}},
        "published": [
            {"label": "Lever length", "value": L["length"], "tol": 0.02, "measure": {"kind": "size", "node": "Lever", "axis": "x"}},
            {"label": "Projection from door", "value": L["proj"], "tol": 0.02, "measure": {"kind": "reach_origin", "node": "Lever", "axis": "y"}},
            {"label": "Rose diameter", "value": R["dia"], "tol": 0.01, "measure": {"kind": "size", "node": "Rose", "axis": "x"}},
            {"label": "Rose thickness", "value": R["thick"], "tol": 0.01, "measure": {"kind": "size", "node": "Rose", "axis": "y"}},
        ],
    }
