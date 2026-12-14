"""Shared parts for the Sargent parallel-arm closers (281, 351): closer body, arms, foot bracket, fasteners.

Sources: Sargent parts manual 90902 (281/351/1431; the arm pages p.9-12 are the SAME parts for every series),
the series templates (A7389 281 CPS/CPSH, 351 CPS/CPSH, P10, PS), the Corbin Russwin DC8210 parallel arm
(surface-closer-creator: closed position with the elbow toward the latch, both arms almost parallel to the
door) and the Sargent closer videos (rack-and-pinion body, valves on the end, spring adjust).
Frame: origin at the hinge centerline, top of door, push face; +X latch, +Y away from the door, +Z up. Inches.

Person's rules (12/14): arms and brackets take the closer's ordered finish; the real closer body is shown
under the cover; every fastener from the parts manual / installation instructions is modeled.
"""
import math
from obm_core import mat, finish_variant, prism, box, cylinder, boolean, bevel, tag, parent, revolve

ARMS = dict(L1=10.1, L2=12.2, main_w=0.72, main_t=0.2, main_boss=0.52, elbow_cap=0.63, fore_w=1.1, fore_t=0.4, fore_boss=0.7)
ELBOW_REACH = 14.75          # every Sargent heavy-duty parallel template: Dim A hole to the far side of the elbow


def rounded_rect(x0, x1, y0, y1, r, n=8):
    pts = []
    for cx, cy, a0 in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n); pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def strap(name, length, w, t, r_start, r_end, m, z0):
    """Arm built along +X from its pivot at the origin, in the horizontal plane (XY), thickness along Z."""
    pts = []
    n = 24
    for i in range(n + 1):
        a = math.pi / 2 + math.pi * i / n; pts.append((r_start * math.cos(a), r_start * math.sin(a)))
    pts.append((r_start * 0.6, -w / 2)); pts.append((length - r_end * 0.6, -w / 2))
    for i in range(n + 1):
        a = -math.pi / 2 + math.pi * i / n; pts.append((length + r_end * math.cos(a), r_end * math.sin(a)))
    pts.append((length - r_end * 0.6, w / 2)); pts.append((r_start * 0.6, w / 2))
    return prism(pts, z0, z0 + t, m, name)


def elbow(S, F, L1, L2, sign):
    dx, dy = F[0] - S[0], F[1] - S[1]; d = math.hypot(dx, dy)
    d = min(max(d, abs(L1 - L2) + 1e-4), L1 + L2 - 0.02)
    a = (L1 * L1 - L2 * L2 + d * d) / (2 * d); h = math.sqrt(max(0.0, L1 * L1 - a * a))
    ex, ey = dx / math.hypot(dx, dy), dy / math.hypot(dx, dy)
    mx, my = S[0] + ex * a, S[1] + ey * a
    return (mx - sign * ey * h, my + sign * ex * h)


def closed_start(A, F, s_y=1.2):
    """Door closed: the elbow sits toward the latch, ELBOW_REACH past the Dim A hole (template plan view), the
    forearm runs back to the foot bracket pivot F and the main arm to the spindle, both nearly parallel to the
    door, as on the Corbin Russwin DC8210 (pinion and shoe close together, elbow ~12" toward the latch).
    Returns spindle S, elbow E and the solver branch sign."""
    L1, L2 = ARMS["L1"], ARMS["L2"]
    Ex = A + ELBOW_REACH - ARMS["elbow_cap"]
    ey = F[1] - math.sqrt(max(0.0, L2 * L2 - (Ex - F[0]) ** 2))
    S = (Ex - math.sqrt(max(0.0, L1 * L1 - (ey - s_y) ** 2)), s_y)
    sign = max((+1, -1), key=lambda sg: elbow(S, F, L1, L2, sg)[0])
    return S, elbow(S, F, L1, L2, sign), sign


# ------------------------------------------------------------------ fasteners
def fh_screw(name, at, axis, length, dia, m, head=True):
    """Flat-head machine screw: 82 deg countersunk head (head dia ~2x body), shank with thread rings and a
    Phillips recess. `at` = centre of the head's top face; the shank runs along `axis` ('+Y','-Y','+Z','-Z')."""
    r = dia / 2; hr = r * 2.0; hh = (hr - r) / math.tan(math.radians(41))
    prof = [(0.0005, 0), (hr, 0), (r, hh), (r, length), (r * 0.8, length + 0.02), (0.0005, length + 0.02)]
    o = revolve(prof, name, m, 32, 'Z')
    if head:
        for ang in (0, 90):
            c = box("x", -hr * 0.55, hr * 0.55, -r * 0.18, r * 0.18, -0.01, hh * 0.6, m)
            c.rotation_euler.z = math.radians(ang)
            boolean(o, c, 'DIFFERENCE')
    rot = {'+Z': (0, 0, 0), '-Z': (math.pi, 0, 0), '+Y': (-math.pi / 2, 0, 0), '-Y': (math.pi / 2, 0, 0)}[axis]
    o.rotation_euler = rot
    o.location = tuple(v * 0.0254 for v in at)
    return o


def pan_screw(name, at, axis, length, dia, m):
    """Pan/cap screw (arm screw, pivot screw): domed head, shank."""
    r = dia / 2; hr = r * 1.8; hh = r * 1.1
    o = revolve([(0.0005, hh), (hr * 0.7, hh), (hr, hh * 0.45), (hr, 0), (r, 0), (r, -length), (0.0005, -length)], name, m, 32, 'Z')
    rot = {'+Z': (math.pi, 0, 0), '-Z': (0, 0, 0)}[axis]
    o.rotation_euler = rot
    o.location = tuple(v * 0.0254 for v in at)
    return o


def solid_cyl(name, r, a0, a1, m, seg=48, axis='Z', center=(0, 0, 0)):
    """Closed cylinder with n-gon end caps (no pole fan), so exact booleans of castings stay manifold."""
    import bmesh
    from mathutils import Matrix
    from obm_core import obj_from_bm
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=r, depth=a1 - a0)
    mid = (a0 + a1) / 2
    if axis == 'X':
        bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(math.pi / 2, 3, 'Y'))
        off = (mid, center[1], center[2])
    elif axis == 'Y':
        bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(-math.pi / 2, 3, 'X'))
        off = (center[0], mid, center[2])
    else:
        off = (center[0], center[1], mid)
    bmesh.ops.translate(bm, verts=bm.verts, vec=off)
    return obj_from_bm(name, bm, m)


# ------------------------------------------------------------------ closer body (rack and pinion, under the cover)
def closer_body(x0, x1, zt, zb, P, sx, pn_body, pn, put, iron, steel, brass, flange_holes=()):
    """Cast iron body inside the cover: piston bore housing (cylinder along X) with end caps, pinion boss around
    the spindle at sx with the double-ended pinion, a mounting flange against the door (or the mounting
    bracket), the three valve screws on the end (back check, sweep, latch) and the spring adjust nut on the
    other end, as in the Sargent closer videos and the parts manual body drawings. Proportions inside the cover:
    ESTIMATE (Sargent publishes the cover, not the casting)."""
    zmid = (zt + zb) / 2
    bore_r = min(P - 0.45, zt - zb - 1.0) / 2
    yc = 0.2 + bore_r
    zc = zb + bore_r + 0.45
    L0, L1 = x0 + 0.45, x1 - 0.45
    housing = solid_cyl("Closer Body", bore_r, L0 + 0.35, L1 - 0.35, iron, 48, 'X', (0, yc, zc))
    for xa, xb in ((L0, L0 + 0.4), (L1 - 0.4, L1)):                           # end caps (spring end / valve end)
        boolean(housing, solid_cyl("cap", bore_r + 0.08, xa, xb, iron, 48, 'X', (0, yc, zc)), 'UNION')
    boss = box("boss", sx - 1.15, sx + 1.15, 0.2, P - 0.3, zc - bore_r * 0.6, zt - 0.3, iron)
    boolean(housing, boss, 'UNION')
    flange = box("flange", L0 + 0.2, L1 - 0.2, 0.0, 0.25, zb + 0.3, zt - 0.35, iron)
    for hx, hz in flange_holes:
        boolean(flange, solid_cyl("h", 0.11, -0.1, 0.4, iron, 20, 'Y', (hx, 0, hz)), 'DIFFERENCE')
    boolean(housing, flange, 'UNION')
    for k in range(5):                                                       # cast ribs on the boss
        xr = sx - 1.0 + k * 0.5
        boolean(housing, box("rib", xr - 0.04, xr + 0.04, P - 0.32, P - 0.26, zc, zt - 0.35, iron), 'UNION')
    # (no bevel: the union of the casting pieces stays manifold)
    put(housing, "body:1", f"Closer body {pn_body} (cast iron, rack-and-pinion)", "1", pn_body, (0, 1.4, 0))
    # pinion: double-ended, square ends top and bottom of the boss
    pin = cylinder("Pinion", 0.34, zc - bore_r * 0.6 - 0.25, zt - 0.3, steel, 40, 'Z', (sx, yc, 0))
    put(pin, "body:1", f"Pinion (in closer body {pn_body})", "1", pn_body, (0, 1.4, 0.6))
    # piston and spring inside the bore (internal)
    piston = cylinder("Piston", bore_r - 0.08, sx - 1.6, sx + 1.6, steel, 40, 'X', (0, yc, zc))
    piston["obm_internal"] = True
    put(piston, "body:1", f"Piston with rack (inside closer body {pn_body})", "1", pn_body, (0, 1.4, -1.2))
    spring = coil("Spring", L0 + 0.45, sx - 1.65, bore_r - 0.12, 0.09, (yc, zc), steel)
    spring["obm_internal"] = True
    put(spring, "body:1", f"Closing spring (inside closer body {pn_body})", "1", pn_body, (0, 1.4, -1.6))
    # valves on the valve end, spring adjust on the spring end
    for i, (lab, dz) in enumerate((("Back check valve", 0.45), ("Sweep valve", 0.0), ("Latch valve", -0.45))):
        v = cylinder(lab, 0.09, L1, L1 + 0.12, brass, 20, 'X', (0, yc + (0.25 if i == 0 else -0.25 if i == 2 else 0), zc + dz * 0.6))
        put(v, "body:1", f"{lab} screw (in closer body {pn_body})", "1", pn_body, (0.8, 1.4, 0))
    adj = cylinder("Spring Adjust Nut", 0.28, L0 - 0.18, L0, steel, 6, 'X', (0, yc, zc))
    put(adj, "body:1", f"Spring power adjust nut, size 1-6 (in closer body {pn_body})", "1", pn_body, (-0.8, 1.4, 0))
    return yc, zc, bore_r


def coil(name, xa, xb, R, wr, yz, m, turns=None):
    import bmesh
    from obm_core import obj_from_bm
    turns = turns or max(4, int((xb - xa) / 0.32))
    bm = bmesh.new()
    seg = 12; steps = turns * 24
    rings = []
    for i in range(steps + 1):
        t = i / steps; a = 2 * math.pi * turns * t
        cx = xa + (xb - xa) * t; cy = yz[0] + R * math.cos(a); cz = yz[1] + R * math.sin(a)
        ring = []
        for j in range(seg):
            b = 2 * math.pi * j / seg
            ring.append(bm.verts.new((cx + wr * math.sin(b) * 0.3, cy + wr * math.cos(b) * math.cos(a), cz + wr * math.cos(b) * math.sin(a))))
        rings.append(ring)
    for i in range(steps):
        for j in range(seg):
            bm.faces.new((rings[i][j], rings[i][(j + 1) % seg], rings[i + 1][(j + 1) % seg], rings[i + 1][j]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    return obj_from_bm(name, bm, m)


# ------------------------------------------------------------------ the whole parallel-arm closer
# Arm pages of parts manual 90902 (identical for 281, 351, 1431): (item, description, part number)
ARM_ITEMS = {
    "P10": ("p.9 25-P10", [("1", "Arm and bracket assembly", "63-3727"), ("2", "Main arm", "63-0641"), ("3", "Pivot", "in 63-2392"),
                           ("4", "Screw (pivot)", "in 63-2392"), ("5", "Spacer", "in 63-2392")]),
    "CPS": ("p.10 25-CPS", [("1", "Bracket assembly pk", "63-3830"), ("2", "Main arm", "63-0641"), ("3", "Pivot", "in 63-3482"),
                            ("4", "Screw (pivot)", "in 63-3482"), ("5", "Bumper holder", "in 63-3482"), ("6", "Bumper", "in 63-3482"),
                            ("7", "Spacer", "in 63-3482")]),
    "CPSH": ("p.11 25-CPSH", [("1", "Bracket assembly pk", "63-3836"), ("2", "Main arm", "63-0641"), ("3", "Pivot", "in 63-3487"),
                              ("4", "Screw (pivot)", "in 63-3487"), ("5", "Bumper holder", "in 63-3487"), ("6", "Bumper", "in 63-3487"),
                              ("7", "Insert", "in 63-3487"), ("8", "Spacer", "in 63-3487")]),
    "PS": ("p.12 25-PS", [("1", "Arm and bracket assembly", "63-3837"), ("2", "Main arm", "63-0641"), ("3", "Stop", "63-0211"),
                          ("4", "Hole plug", "01-0864"), ("5", "Pivot", "in 63-2392 / 63-2396"), ("6", "Screw (pivot)", "in 63-2392 / 63-2396"),
                          ("7", "Spacer", "in 63-2392 / 63-2396")]),
}
FOOT = {"CPS": 5.5, "CPSH": 5.5, "PS": 5.5, "P10": 4.5}       # foot bracket overall height (template details)


def build_parallel(job, SP):
    """SP = the series data (closer_281.SERIES / closer_351.SERIES). Builds body, cover, arms, foot bracket and every
    fastener, tags each part with its parts-manual item and part number, and returns the manifest."""
    from obm_core import finish_mat
    arm = job.get("arm", "CPS")
    if arm not in SP["tables"]:
        raise ValueError(f"{SP['series']} arm {arm} is not built yet (built: {', '.join(SP['tables'])})")
    table = SP["tables"][arm]
    ho = int(job.get("hold_open", SP["default_deg"][arm]))
    if ho not in table:
        ho = SP["default_deg"][arm]
    A, B = table[ho]
    P = job.get("params") or {}
    A = float(P.get("dim_A", A)); B = float(P.get("dim_B", B))
    metal = str(job.get("cover", "")).lower() == "metal"
    pn = job.get("part_number", "")
    code = job.get("finish", "EN")
    fin = finish_mat(code)
    arm_m = finish_variant(code, "arm", 1.15, 0.97)               # arms and brackets: the closer's finish (person 12/14)
    rub = mat("Rubber", (0.02, 0.02, 0.02), 0.9, 0.0)
    iron = mat("Cast iron", (0.25, 0.25, 0.26), 0.7, 0.6)
    steel = mat("Steel", (0.6, 0.6, 0.62), 0.4, 1.0)
    zinc = mat("Zinc plated steel", (0.74, 0.75, 0.77), 0.35, 1.0)
    brass = mat("Brass", (0.78, 0.62, 0.30), 0.35, 1.0)
    objs = {}

    def put(o, key, desc, item, pnum, explode, moving=""):
        tag(o, desc, item, explode, moving, pnum)
        objs.setdefault(key, []).append(o.name)
        return o

    c = {k: float(P.get("cover_" + k, v)) for k, v in SP["cover"].items()}
    cols = float(P.get("cols", SP["holes"]["cols"])); rows = float(P.get("rows", SP["holes"]["rows"]))
    top_row = float(P.get("top_row_below", SP["holes"]["top_row_below"]))
    z_top_row = -top_row; z_bot_row = z_top_row - rows
    zmid = (z_top_row + z_bot_row) / 2                       # ASSUMPTION: cover centred on the two hole rows
    hole_x = B
    xc = hole_x + cols / 2
    x0 = xc - c["L"] / 2; x1 = xc + c["L"] / 2
    zt = zmid + c["H"] / 2; zb = zmid - c["H"] / 2
    holes = [(hole_x, z_top_row), (hole_x + cols, z_top_row), (hole_x, z_bot_row), (hole_x + cols, z_bot_row)]

    # ---- linkage: foot bracket pivot at the bracket centre, Dim A to its outer hole 1-15/16" off centre
    foot_h = float(P.get("foot_h", FOOT[arm]))
    r_stem = 0.9375
    piv_below_outer = foot_h - r_stem - 0.61
    F = (A + 1.9375, 0.8125 + piv_below_outer)
    S, E, sign = closed_start(A, F)
    L1, L2 = ARMS["L1"], ARMS["L2"]

    # ---- door side
    bracket = SP.get("mount_bracket")                         # 281: separate mounting bracket 63-0555; 351: none
    body_y0 = 0.0
    if bracket:
        BL = float(P.get("bracket_L", bracket["L"]))
        bx0 = xc - BL / 2; bx1 = xc + BL / 2
        t = 0.105                                             # 12 ga steel: ESTIMATE
        mb = box("Mounting Bracket", bx0, bx1, 0.0, t, zb + 0.35, zt - 0.35, zinc)
        for zz in (zt - 0.35, zb + 0.35):                     # formed flanges top and bottom
            z0, z1 = (zz - t, zz) if zz > zmid else (zz, zz + t)
            boolean(mb, box("fl", bx0 + 0.6, bx1 - 0.6, 0.0, 0.55, z0, z1, zinc), 'UNION')
        for hx, hz in holes:
            boolean(mb, cylinder("h", 0.11, -0.1, 0.3, zinc, 20, 'Y', (hx, 0, hz)), 'DIFFERENCE')
        put(mb, "body:" + bracket["item"], f"Mounting bracket {bracket['pn']}", bracket["item"], bracket["pn"], (0, -0.8, 0))
        body_y0 = t
    yc, zc, bore_r = closer_body(x0, x1, zt, zb, c["P"], S[0], SP["body_pn"], pn, put, iron, steel, brass,
                                 flange_holes=[] if bracket else holes)
    SP["cover_fn"](x0, x1, zt, zb, c["P"], fin, put, metal)
    # fasteners: door mounting (template), body to bracket (281)
    ms = SP["mount_screw"]
    for i, (hx, hz) in enumerate(holes):
        s = fh_screw("Mounting Screw %d" % (i + 1), (hx, ms["y_head"], hz), '-Y', ms["len"], 0.216, zinc)
        put(s, "screw:mount", f"{ms['desc']} ({SP['screw_pack']})", "", SP["screw_pack"], (0, 1.0, 0))
    if bracket:
        for i, (hx, hz) in enumerate([(x0 + 1.2, zt - 0.6), (x1 - 1.2, zt - 0.6), (x0 + 1.2, zb + 0.6), (x1 - 1.2, zb + 0.6)]):
            s = pan_screw("Body Screw %d" % (i + 1), (hx, 0.36, hz), '-Z', 0.3, 0.19, zinc)
            s.rotation_euler = (math.pi / 2, 0, 0)            # head toward the viewer, into the bracket
            put(s, "screw:body", f"Body to bracket screw, #10-24 (screw pack {SP['screw_pack']}; count and place ESTIMATE)", "", SP["screw_pack"], (0, 1.6, 0))

    # ---- arms (finish), vertical stack: foot bracket under the stop soffit with the spacer between
    stop_below = float(P.get("stop_below_top", SP["stop_below_top"]))
    spacer_t = 0.25
    z_plate = -stop_below - spacer_t - 0.25; z_fore = z_plate - ARMS["fore_t"]; z_main = z_fore - ARMS["main_t"]
    sp = cylinder("Spindle", 0.3, zt - 0.3, z_main + ARMS["main_t"] + 0.05, steel, 32, 'Z', (S[0], S[1], 0))
    put(sp, "body:1", f"Spindle, square end (part of closer body {SP['body_pn']})", "1", SP["body_pn"], (0, 0, 0.8))
    main = strap("Main Arm", L1, ARMS["main_w"], ARMS["main_t"], ARMS["main_boss"], ARMS["elbow_cap"], arm_m, z_main)
    main.location = (S[0] * 0.0254, S[1] * 0.0254, 0)
    main.rotation_euler.z = math.atan2(E[1] - S[1], E[0] - S[0])
    put(main, "arm:2", "Main arm 63-0641", "2", "63-0641", (0, 0, 1.4), "main_arm")
    fore = strap("Forearm", L2, ARMS["fore_w"], ARMS["fore_t"], ARMS["elbow_cap"], ARMS["fore_boss"], arm_m, z_fore)
    fore.location = (E[0] * 0.0254, E[1] * 0.0254, 0)
    fore.rotation_euler.z = math.atan2(F[1] - E[1], F[0] - E[0])
    page, items = ARM_ITEMS[arm]
    a_pn = items[0][2]; a_desc = items[0][1]
    put(fore, "arm:1", f"Forearm ({a_desc.lower()} {a_pn})", "1", a_pn, (0, 0, 2.0), "forearm")
    import bpy
    bpy.context.view_layer.update()
    sp_pk = items[-1][2].replace("in ", "")
    names = {d: (i, p) for i, d, p in items}
    pv = cylinder("Elbow Pivot", 0.42, z_plate, z_plate + 0.14, steel, 32, 'Z', (E[0], E[1], 0))
    put(pv, "arm:Pivot", f"Pivot (screw pack {sp_pk})", names["Pivot"][0], sp_pk, (0, 0, 2.6))
    ps = pan_screw("Pivot Screw", (E[0], E[1], z_main), '+Z', 0.35, 0.25, steel)
    put(ps, "arm:Screw (pivot)", f"Screw, pivot (screw pack {sp_pk})", names["Screw (pivot)"][0], sp_pk, (0, 0, -1.0))
    bpy.context.view_layer.update()
    parent(pv, fore); parent(ps, fore)
    # arm screw holding the main arm on the spindle (comes with the main arm: not itemised in the manual)
    asw = pan_screw("Arm Screw", (S[0], S[1], z_main), '+Z', 0.5, 0.25, steel)
    put(asw, "arm:2", "Arm screw and washer on the spindle (with main arm 63-0641; ESTIMATE, not itemised)", "2", "63-0641", (0, 0, -0.8))
    bpy.context.view_layer.update()
    parent(asw, main)

    # foot bracket (part of item 1), template detail outline and holes, in the finish
    px = F[0]; y_edge = F[1] - (foot_h - r_stem)
    half = 1.9375 + 0.34
    outline = [(px - half, y_edge), (px + half, y_edge), (px + half, y_edge + 1.0), (px + r_stem, y_edge + 2.2)]
    for i in range(17):
        a = math.radians(180 * i / 16); outline.append((px + r_stem * math.cos(a), F[1] + r_stem * math.sin(a)))
    outline += [(px - r_stem, y_edge + 2.2), (px - half, y_edge + 1.0)]
    plate = prism(outline, z_plate, z_plate + 0.25, arm_m, "Foot Bracket")
    row_in, row_out = 0.30, 0.61
    frame_holes = [(1.125, row_in), (-1.125, row_in), (1.9375, row_out), (-1.9375, row_out)]
    stem_holes = [(0, row_out + 1.875), (0, row_out + 2.6875)]
    for hx, hy in frame_holes + stem_holes:
        boolean(plate, cylinder("h", 0.11, z_plate - 0.1, z_plate + 0.4, arm_m, 16, 'Z', (px + hx, y_edge + hy, 0)), 'DIFFERENCE')
    put(plate, "arm:1", f"Foot bracket (in {a_desc.lower()} {a_pn}, frame mounted)", "1", a_pn, (0, 0, 2.6), "frame")
    fp = cylinder("Bracket Pivot", 0.25, z_fore - 0.05, z_plate, steel, 24, 'Z', (F[0], F[1], 0))
    put(fp, "arm:1", f"Bracket pivot hub (in {a_pn})", "1", a_pn, (0, 0, 2.6), "frame")
    frame_parts = ["Foot Bracket", "Bracket Pivot"]
    spc = box("Spacer", px - 0.6, px + 0.6, y_edge + 0.05, y_edge + 0.85, z_plate + 0.25, z_plate + 0.25 + spacer_t, arm_m)
    put(spc, "arm:Spacer", f"Spacer, for narrow stops (screw pack {sp_pk}; placement ESTIMATE)", names["Spacer"][0], sp_pk, (0, 0, 3.2), "frame")
    frame_parts.append("Spacer")
    # foot bracket to the stop soffit: #12-24 x 5/8 FHMS (template), heads on the underside of the bracket
    for i, (hx, hy) in enumerate(frame_holes):
        s = fh_screw("Bracket Screw %d" % (i + 1), (px + hx, y_edge + hy, z_plate), '+Z', 0.625, 0.216, zinc)
        put(s, "screw:frame", f"#12-24 x 5/8 flat head machine screw, foot bracket to frame (template; screw pack {sp_pk})", "", sp_pk, (0, 0, 3.6), "frame")
        frame_parts.append(s.name)
    if arm in ("CPS", "CPSH"):
        hold = box("Bumper Holder", px - 0.5, px + 0.5, F[1] - 2.6, F[1] - 1.6, z_fore, z_plate, arm_m)
        put(hold, "arm:Bumper holder", f"Bumper holder (screw pack {sp_pk}; placement ESTIMATE)", names["Bumper holder"][0], sp_pk, (0, 0, 2.6), "frame")
        bump = box("Bumper", px - 0.35, px + 0.35, F[1] - 2.85, F[1] - 2.6, z_fore + 0.05, z_plate - 0.05, rub)
        put(bump, "arm:Bumper", f"Bumper (screw pack {sp_pk})", names["Bumper"][0], sp_pk, (0, -0.6, 2.6), "frame")
        frame_parts += ["Bumper Holder", "Bumper"]
        # template: attach bumper using two #12-24 x 1-3/4 and one #12-24 x 1 machine screws
        for i, ((hx, hy), ln) in enumerate(zip(stem_holes + [(0, row_out + 1.4)], (1.75, 1.75, 1.0))):
            s = fh_screw("Bumper Screw %d" % (i + 1), (px + hx, y_edge + hy, z_plate + 0.25 + spacer_t), '-Z', ln, 0.216, zinc)
            put(s, "screw:bumper", f"#12-24 x {'1-3/4' if ln > 1.5 else '1'} machine screw, bumper (template; holes ESTIMATE)", "", sp_pk, (0, 0, 3.9), "frame")
            frame_parts.append(s.name)
        if arm == "CPSH":
            ins = box("Hold Open Insert", px - 0.3, px + 0.3, F[1] - 2.3, F[1] - 1.9, z_fore - 0.08, z_fore, steel)
            put(ins, "arm:Insert", f"Insert, hold open (screw pack {sp_pk})", names["Insert"][0], sp_pk, (0, 0, 1.6), "frame")
            frame_parts.append("Hold Open Insert")
    if arm == "PS":
        st = cylinder("Stop", 0.3, z_fore - 0.05, z_plate, steel, 24, 'Z', (px + 1.125, y_edge + 1.3, 0))
        put(st, "arm:Stop", "Stop 63-0211 (placement ESTIMATE)", "3", "63-0211", (0, 0, 2.6), "frame")
        hp = cylinder("Hole Plug", 0.22, z_plate + 0.25, z_plate + 0.32, rub, 24, 'Z', (px - 1.125, y_edge + 1.3, 0))
        put(hp, "arm:Hole plug", "Hole plug 01-0864", "4", "01-0864", (0, 0, 3.0), "frame")
        frame_parts += ["Stop", "Hole Plug"]

    # ---- parts check against parts manual 90902
    def row(key, item, desc, mpn, page_, why=None):
        have = objs.get(key, [])
        return {"item": item, "description": desc, "part_number": mpn, "qty": max(1, len(have)) if key.startswith("screw") else 1, "page": page_,
                "status": "in model" if have else ("not modeled: " + why if why else "MISSING from model"), "objects": have}
    manual = []
    for item, desc, mpn, key in SP["body_items"]:
        if key == "body:cover_metal":
            manual.append(row(key if metal else "-", item, desc, mpn, SP["body_page"], None if metal else "alternate cover; job cover=metal builds it"))
        elif key == "body:cover" and metal:
            manual.append(row("-", item, desc, mpn, SP["body_page"], "metal cover chosen"))
        else:
            manual.append(row(key, item, desc, mpn, SP["body_page"]))
    for item, desc, mpn in items:
        key = "arm:" + (item if item in ("1", "2") else desc)
        manual.append(row(key, item, desc, mpn, page))
    fasteners = [row(k, "", d, SP["screw_pack"] if k in ("screw:mount", "screw:body") else sp_pk, src)
                 for k, d, src in (("screw:mount", SP["mount_screw"]["desc"], SP["template"]),
                                   ("screw:body", "Body to mounting bracket screws", SP["body_page"]) if bracket else (None, None, None),
                                   ("screw:frame", "#12-24 x 5/8 FHMS, foot bracket to frame", SP["template"]),
                                   ("screw:bumper", "#12-24 x 1-3/4 (2) and x 1 (1), bumper", SP["template"]) if arm in ("CPS", "CPSH") else (None, None, None))
                 if k]
    missing = [r for r in manual + fasteners if r["status"].startswith("MISSING")]
    tmpl = SP["template"]

    def val(key, label, unit, v, fr, where):
        if key in P:
            fr, where = "person", "your dimension edit"
        return {"key": key, "label": label, "unit": unit, "required": fr == "document", "value": v, "from": fr, "where": where}
    values = [
        {"key": "hold_open", "label": "Hold-open / max opening angle", "unit": "deg", "required": False, "value": ho, "from": "ordered", "where": pn or job.get("name", "")},
        val("dim_A", "Dim A, hinge CL to foot bracket hole", "in", A, "document", f"{tmpl} table, {ho} deg"),
        val("dim_B", "Dim B, hinge CL to first mounting hole", "in", B, "document", f"{tmpl} table, {ho} deg"),
        val("cover_L", "Cover length", "in", c["L"], "document", SP["cover_src"]),
        val("cover_H", "Cover height", "in", c["H"], "document", SP["cover_src"]),
        val("cover_P", "Projection", "in", c["P"], "document", SP["cover_src"]),
        val("cols", "Hole pattern width", "in", cols, "document", tmpl),
        val("rows", "Hole pattern height", "in", rows, "document", tmpl),
        val("top_row_below", "Top holes below top of door", "in", top_row, SP["top_row_from"][0], SP["top_row_from"][1]),
        val("stop_below_top", "Stop edge below top of door", "in", stop_below, "estimate", "not on the template (5/8 stop lap less 1/8 clearance)"),
        val("foot_h", "Foot bracket overall height", "in", foot_h, "document", f"{tmpl} foot bracket detail"),
        {"key": "elbow_reach", "label": "Dim A hole to far side of elbow", "unit": "in", "required": True, "value": ELBOW_REACH, "from": "document", "where": tmpl},
        {"key": "L1", "label": "Main arm 63-0641, pivot to pivot", "unit": "in", "required": True, "value": L1, "from": "document", "where": "build-closer-model linkage data (same arm on 281/351, manual 90902 p.9-12)"},
        {"key": "L2", "label": "Forearm, pivot to pivot", "unit": "in", "required": True, "value": L2, "from": "document", "where": "build-closer-model linkage data"},
        {"key": "spindle_x", "label": "Spindle from hinge CL", "unit": "in", "required": False, "value": round(S[0], 4), "from": "document", "where": "solved so the closed elbow lands at the template's 14-3/4"},
    ]
    if bracket:
        values.insert(7, val("bracket_L", "Mounting bracket length", "in", float(P.get("bracket_L", bracket["L"])), "document", tmpl))
    published = [
        {"label": f"Cover length ({SP['cover_src']})", "value": c["L"], "tol": 0.03, "measure": {"kind": "size", "node": "Cover", "axis": "x"}},
        {"label": f"Projection ({SP['cover_src']})", "value": c["P"], "tol": 0.03, "measure": {"kind": "size", "node": "Cover", "axis": "y"}},
        {"label": f"Hole pattern width ({tmpl})", "value": cols, "tol": 0.01, "measure": {"kind": "dist", "a": "Mounting Screw 1", "b": "Mounting Screw 2", "axis": "x"}},
        {"label": f"Hole pattern height ({tmpl})", "value": rows, "tol": 0.01, "measure": {"kind": "dist", "a": "Mounting Screw 1", "b": "Mounting Screw 3", "axis": "z"}},
        {"label": f"Foot bracket height ({tmpl})", "value": foot_h, "tol": 0.03, "measure": {"kind": "size", "node": "Foot Bracket", "axis": "y"}},
    ]
    if bracket:
        published.append({"label": f"Mounting bracket length ({tmpl})", "value": float(P.get("bracket_L", bracket["L"])), "tol": 0.01, "measure": {"kind": "size", "node": "Mounting Bracket", "axis": "x"}})
    if SP.get("check_height", True):
        published.insert(1, {"label": f"Cover height ({SP['cover_src']})", "value": c["H"], "tol": 0.03, "measure": {"kind": "size", "node": "Cover", "axis": "z"}})
    return {
        "values": values,
        "family": SP["family"], "part_number": pn, "hold_open": ho, "arm": arm,
        "source": SP["source"],
        "estimates": ["closer body casting inside the cover (Sargent publishes the cover only)",
                      "stop edge 1/2\" below the top of the door", "cover centred on the mounting holes", "spindle 1.2\" off the door face",
                      "bumper, spacer and stop placement (manual shows them, no dimensions)", "which bracket holes the bumper screws use"]
                     + (["mounting bracket thickness and body-to-bracket screws"] if bracket else []),
        "coords": "origin hinge centerline, top of door, push face; +X latch, +Y away from door, +Z up",
        "linkage": {"S": S, "F": F, "L1": L1, "L2": L2, "sign": sign, "hold_open_deg": min(ho, 180), "A": A, "B": B,
                    "main": "Main Arm", "fore": "Forearm", "frame_parts": frame_parts},
        "parts_check": {"manual": manual, "fasteners": fasteners, "not_in_manual": [], "untagged": [], "missing": len(missing)},
        "published": published,
    }
