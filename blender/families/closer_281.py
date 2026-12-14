"""Sargent 281 Powerglide parallel-arm surface closer (P10, PS, CPS, CPSH arms).

Sources (verified 12/14 against the MDI documents):
  - Parts manual 90902 10/25 "281, 351 and 1431 Series" (AADSS1061306): p.3 body (281-CB closer body, 63-0555 mounting
    bracket pk, 281-C plastic cover, 281-CMC metal cover, 63-3481 screw pack); p.9 P10, p.10 CPS, p.11 CPSH, p.12 PS arms.
  - Templates (data sheets): A7389 281 CPS/CPSH (AADSS1055787), 281 P10/PH10 (AADSS1055788), 281 PS/PSH (AADSS1055791):
    Dim A (hinge CL to the foot bracket's outer hole) / Dim B (hinge CL to the first mounting-bracket hole) per hold-open
    angle, 281 mounting bracket 11-3/4" with holes 10-3/8" x 1", top holes 3" below the stop line, elbow 14-3/4" beyond
    the Dim A hole, foot bracket detail (outer holes 3-7/8" apart, inner 13/16" in, 5/16" between rows, stem holes 1-7/8"
    and 2-11/16" below the outer holes, overall 5-1/2" CPS/PS, 4-1/2" P10), side view projection 2-3/16".
  - Sargent 281 catalog 90119 05/23: housing 11-13/16" x 4-3/8" x 2-3/16".
Same frame as closer_351: origin at the hinge centerline, top of door, push face; +X latch, +Y away from the door, +Z up.
Main arm 63-0641 and the arm/bracket assemblies are the SAME part numbers on the 281 and 351 (parts manual p.9-12), so the
arm lengths come from the 351 linkage data (build-closer-model skill).
"""
import math
from obm_core import mat, finish_mat, prism, box, cylinder, boolean, bevel, tag, parent
from families.closer_351 import rounded_rect, strap, elbow, ARMS

# Dim A / Dim B per arm (templates). P10 has no hold open: its table is the maximum opening.
TABLES = {
    "CPS": {85: (9.4375, 4.5625), 90: (8.75, 3.9375), 95: (8.125, 3.3125), 100: (7.5625, 2.6875), 105: (7.0625, 2.1875)},
    "P10": {120: (8.5625, 3.875), 180: (6.6875, 2.0)},
    "PS": {85: (10.5, 5.6875), 90: (9.8125, 5.0), 95: (9.1875, 4.375), 100: (8.5625, 3.75), 105: (8.0625, 3.25), 110: (7.5625, 2.75)},
}
TABLES["CPSH"] = TABLES["CPS"]
DEFAULT_DEG = {"CPS": 105, "CPSH": 105, "P10": 120, "PS": 105}
HOUSING = dict(L=11.8125, H=4.375, P=2.1875)
BRACKET = dict(L=11.75, cols=10.375, rows=1.0, below_stop=3.0)
STOP_BELOW_TOP = 0.5          # ASSUMPTION: frame stop edge 1/2" below the top of the door (5/8" stop lap less 1/8" clearance)
ELBOW_REACH = 14.75           # template: Dim A hole to the far side of the elbow, door closed
FOOT = {"CPS": 5.5, "CPSH": 5.5, "PS": 5.5, "P10": 4.5}   # foot bracket overall height (template details)

# Parts manual 90902: (item, description, part number). The arm pages number their own items.
BODY_ITEMS = [("1", "Closer body", "281-CB"), ("2", "Mounting bracket pk", "63-0555"), ("3", "Plastic cover (non-handed)", "281-C"),
              ("4", "Metal cover (LH or RH)", "281-CMC"), ("", "Screw pack", "63-3481")]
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
ARM_PN = {k: v[1][0][2] for k, v in ARM_ITEMS.items()}


def build(job):
    arm = job.get("arm", "CPS")
    if arm not in ARM_ITEMS:
        raise ValueError(f"281 arm {arm} is not built yet (built: {', '.join(ARM_ITEMS)})")
    table = TABLES[arm]
    ho = int(job.get("hold_open", DEFAULT_DEG[arm]))
    if ho not in table:
        ho = DEFAULT_DEG[arm]
    A, B = table[ho]
    P = job.get("params") or {}                  # the person's dimension edits (Dimensions panel), by key
    A = float(P.get("dim_A", A)); B = float(P.get("dim_B", B))
    metal = str(job.get("cover", "")).lower() == "metal"
    pn = job.get("part_number", "")
    fin = finish_mat(job.get("finish", "EN"))
    blk = mat("Black", (0.03, 0.03, 0.03), 0.5, 0.2)
    rub = mat("Rubber", (0.02, 0.02, 0.02), 0.9, 0.0)
    iron = mat("Cast iron", (0.25, 0.25, 0.26), 0.7, 0.6)
    steel = mat("Steel", (0.6, 0.6, 0.62), 0.4, 1.0)
    objs = {}                                   # manual key -> object names

    def put(o, key, desc, item, pnum, explode, moving=""):
        tag(o, desc, item, explode, moving, pnum)
        objs.setdefault(key, []).append(o.name)
        return o

    # ---- door side: mounting bracket, body, cover (template: holes at Dim B, 3" and 4" below the stop line)
    c = {"L": float(P.get("cover_L", HOUSING["L"])), "H": float(P.get("cover_H", HOUSING["H"])), "P": float(P.get("cover_P", HOUSING["P"]))}
    BR = {"L": float(P.get("bracket_L", BRACKET["L"])), "cols": float(P.get("cols", BRACKET["cols"])),
          "rows": float(P.get("rows", BRACKET["rows"])), "below_stop": float(P.get("below_stop", BRACKET["below_stop"]))}
    stop_below = float(P.get("stop_below_top", STOP_BELOW_TOP))
    z_top_row = -(stop_below + BR["below_stop"]); z_bot_row = z_top_row - BR["rows"]
    zmid = (z_top_row + z_bot_row) / 2                       # ASSUMPTION: cover centred on the two hole rows
    hole_x = B
    bx0 = hole_x - (BR["L"] - BR["cols"]) / 2; bx1 = bx0 + BR["L"]
    xc = (bx0 + bx1) / 2
    x0 = xc - c["L"] / 2; x1 = xc + c["L"] / 2
    zt = zmid + c["H"] / 2; zb = zmid - c["H"] / 2

    mb = box("Mounting Bracket", bx0, bx1, 0.0, 0.09, zb + 0.2, zt - 0.2, steel)     # thickness/height: ASSUMPTION
    put(mb, "body:2", "Mounting bracket 63-0555 (281 mounting bracket)", "2", "63-0555", (0, -0.6, 0))
    cover = prism(rounded_rect(x0, x1, 0, c["P"], 0.3), zb, zt, fin, "Cover")
    bevel(cover, 0.18, 3, 40)
    if metal:
        put(cover, "body:4", "Metal cover 281-CMC", "4", "281-CMC", (0, 2.5, 0))
    else:
        put(cover, "body:3", "Plastic cover 281-C (non-handed)", "3", "281-C", (0, 2.5, 0))
    body = box("Closer Body", x0 + 0.35, x1 - 0.35, 0.12, c["P"] - 0.2, zb + 0.25, zt - 0.25, iron)
    body["obm_internal"] = True
    put(body, "body:1", "Closer body 281-CB", "1", "281-CB", (0, 1.2, 0))
    piston = cylinder("Piston", 0.75, x0 + 1.0, x1 - 1.0, steel, 32, 'X', (0, 1.05, zmid))
    piston["obm_internal"] = True
    put(piston, "body:1", "Piston (inside closer body 281-CB)", "1", "281-CB", (0, 1.2, -1.0))
    holes = [(hole_x, z_top_row), (hole_x + BR["cols"], z_top_row), (hole_x, z_bot_row), (hole_x + BR["cols"], z_bot_row)]
    for i, (sx, sz) in enumerate(holes):
        s = cylinder("Mounting Screw %d" % (i + 1), 0.16, 0.0, 0.35, steel, 24, 'Y', (sx, 0, sz))
        put(s, "body:", "#12-24 x 5/8 FHMS (screw pack 63-3481)", "", "63-3481", (0, 1.0, 0))

    # ---- linkage. Foot bracket pivot: centre of the bracket, Dim A is to its outer hole 1-15/16" off centre.
    foot_h = float(P.get("foot_h", FOOT[arm]))
    r_stem = 0.9375                                          # stem radius scaled from the detail (stem ~1-7/8" wide)
    piv_below_outer = foot_h - r_stem - 0.61                 # outer hole row 0.61" below the top edge (5/16 under the inner row, scaled)
    F = (A + 1.9375, 0.8125 + piv_below_outer)               # 13/16" door face to outer hole (template plan view)
    L1, L2 = ARMS["L1"], ARMS["L2"]
    # Spindle along the door: placed so the closed elbow lands at the template's 14-3/4" (far side of the elbow cap).
    Ex = A + ELBOW_REACH - ARMS["elbow_cap"]
    s_y = 1.2                                                # ASSUMPTION: spindle 1.2" off the door face (inside the 2-3/16" body)
    dy = F[1] - s_y
    # forearm F->E (L2) and main arm S->E (L1): E on the forearm circle at Ex, then S at L1 from E on y = s_y
    ey = F[1] - math.sqrt(max(0.0, L2 * L2 - (Ex - F[0]) ** 2))
    S = (Ex - math.sqrt(max(0.0, L1 * L1 - (ey - s_y) ** 2)), s_y)
    # branch of the two-circle solution that puts the closed elbow toward the latch (template plan view)
    sign = max((+1, -1), key=lambda sg: elbow(S, F, L1, L2, sg)[0])
    E = elbow(S, F, L1, L2, sign)
    # foot bracket hangs under the stop soffit (stop line), with the spacer between them (template side view)
    spacer_t = 0.25
    z_plate = -stop_below - spacer_t - 0.25; z_fore = z_plate - ARMS["fore_t"]; z_main = z_fore - ARMS["main_t"]
    sp = cylinder("Spindle", 0.3, zt, z_main + ARMS["main_t"] + 0.05, steel, 32, 'Z', (S[0], S[1], 0))
    put(sp, "body:1", "Spindle, 7/16\" square end (part of closer body 281-CB)", "1", "281-CB", (0, 0, 0.8))
    main = strap("Main Arm", L1, ARMS["main_w"], ARMS["main_t"], ARMS["main_boss"], ARMS["elbow_cap"], blk, z_main)
    main.location = (S[0] * 0.0254, S[1] * 0.0254, 0)
    main.rotation_euler.z = math.atan2(E[1] - S[1], E[0] - S[0])
    put(main, "arm:2", "Main arm 63-0641", "2", "63-0641", (0, 0, 1.4), "main_arm")
    fore = strap("Forearm", L2, ARMS["fore_w"], ARMS["fore_t"], ARMS["elbow_cap"], ARMS["fore_boss"], blk, z_fore)
    fore.location = (E[0] * 0.0254, E[1] * 0.0254, 0)
    fore.rotation_euler.z = math.atan2(F[1] - E[1], F[0] - E[0])
    a_desc = ARM_ITEMS[arm][1][0][1]
    put(fore, "arm:1", f"Forearm ({a_desc.lower()} {ARM_PN[arm]})", "1", ARM_PN[arm], (0, 0, 2.0), "forearm")
    # elbow pivot (top) and pivot screw (bottom) ride with the forearm
    import bpy
    bpy.context.view_layer.update()
    sp_pk = ARM_ITEMS[arm][1][-1][2].replace("in ", "")
    names = {d: (i, p) for i, d, p in ARM_ITEMS[arm][1]}
    pv = cylinder("Elbow Pivot", 0.42, z_plate, z_plate + 0.14, steel, 32, 'Z', (E[0], E[1], 0))
    put(pv, "arm:Pivot", f"Pivot (screw pack {sp_pk})", names["Pivot"][0], sp_pk, (0, 0, 2.6))
    ps = cylinder("Pivot Screw", 0.3, z_main - 0.12, z_main, steel, 24, 'Z', (E[0], E[1], 0))
    put(ps, "arm:Screw (pivot)", f"Screw, pivot (screw pack {sp_pk})", names["Screw (pivot)"][0], sp_pk, (0, 0, -1.0))
    bpy.context.view_layer.update()
    parent(pv, fore); parent(ps, fore)

    # foot bracket (part of item 1): template detail outline and holes
    px = F[0]; y_edge = F[1] - (foot_h - r_stem)
    half = 1.9375 + 0.34                                     # plate ends 0.34" past the outer holes (scaled)
    outline = [(px - half, y_edge), (px + half, y_edge), (px + half, y_edge + 1.0), (px + r_stem, y_edge + 2.2)]
    for i in range(17):
        a = math.radians(180 * i / 16); outline.append((px + r_stem * math.cos(a), F[1] + r_stem * math.sin(a)))
    outline += [(px - r_stem, y_edge + 2.2), (px - half, y_edge + 1.0)]
    plate = prism(outline, z_plate, z_plate + 0.25, blk, "Foot Bracket")
    row_in, row_out = 0.30, 0.61
    for hx, hy in [(1.125, row_in), (-1.125, row_in), (1.9375, row_out), (-1.9375, row_out), (0, row_out + 1.875), (0, row_out + 2.6875)]:
        boolean(plate, cylinder("h", 0.1, z_plate - 0.1, z_plate + 0.4, blk, 16, 'Z', (px + hx, y_edge + hy, 0)), 'DIFFERENCE')
    put(plate, "arm:1", f"Foot bracket (in {a_desc.lower()} {ARM_PN[arm]}, frame mounted)", "1", ARM_PN[arm], (0, 0, 2.6), "frame")
    fp = cylinder("Bracket Pivot", 0.25, z_fore - 0.05, z_plate, steel, 24, 'Z', (F[0], F[1], 0))
    put(fp, "arm:1", f"Bracket pivot hub (in {ARM_PN[arm]})", "1", ARM_PN[arm], (0, 0, 2.6), "frame")
    frame_parts = ["Foot Bracket", "Bracket Pivot"]
    spc = box("Spacer", px - 0.6, px + 0.6, y_edge + 0.05, y_edge + 0.85, z_plate + 0.25, z_plate + 0.25 + spacer_t, blk)
    put(spc, "arm:Spacer", f"Spacer, for narrow stops (screw pack {sp_pk}; placement estimated)", names["Spacer"][0], sp_pk, (0, 0, 3.2), "frame")
    frame_parts.append("Spacer")
    if arm in ("CPS", "CPSH"):
        hold = box("Bumper Holder", px - 0.5, px + 0.5, F[1] - 2.6, F[1] - 1.6, z_fore, z_plate, blk)
        put(hold, "arm:Bumper holder", f"Bumper holder (screw pack {sp_pk}; placement estimated)", names["Bumper holder"][0], sp_pk, (0, 0, 2.6), "frame")
        bump = box("Bumper", px - 0.35, px + 0.35, F[1] - 2.85, F[1] - 2.6, z_fore + 0.05, z_plate - 0.05, rub)
        put(bump, "arm:Bumper", f"Bumper (screw pack {sp_pk})", names["Bumper"][0], sp_pk, (0, -0.6, 2.6), "frame")
        frame_parts += ["Bumper Holder", "Bumper"]
        if arm == "CPSH":
            ins = box("Hold Open Insert", px - 0.3, px + 0.3, F[1] - 2.3, F[1] - 1.9, z_fore - 0.08, z_fore, steel)
            put(ins, "arm:Insert", f"Insert, hold open (screw pack {sp_pk})", names["Insert"][0], sp_pk, (0, 0, 1.6), "frame")
            frame_parts.append("Hold Open Insert")
    if arm == "PS":
        st = cylinder("Stop", 0.3, z_fore - 0.05, z_plate, steel, 24, 'Z', (px + 1.125, y_edge + 1.3, 0))
        put(st, "arm:Stop", "Stop 63-0211 (placement estimated)", "3", "63-0211", (0, 0, 2.6), "frame")
        hp = cylinder("Hole Plug", 0.22, z_plate + 0.25, z_plate + 0.32, rub, 24, 'Z', (px - 1.125, y_edge + 1.3, 0))
        put(hp, "arm:Hole plug", "Hole plug 01-0864", "4", "01-0864", (0, 0, 3.0), "frame")
        frame_parts += ["Stop", "Hole Plug"]

    # parts check against parts manual 90902
    def row(key, item, desc, mpn, why=None):
        have = objs.get(key, [])
        return {"item": item, "description": desc, "part_number": mpn, "qty": 1,
                "status": "in model" if have else ("not modeled: " + why if why else "MISSING from model"), "objects": have}
    manual = []
    for item, desc, mpn in BODY_ITEMS:
        if mpn == "281-CMC" and not metal:
            manual.append(row("body:4", item, desc, mpn, "alternate cover; job cover=metal builds it"))
        elif mpn == "281-C" and metal:
            manual.append(row("body:3", item, desc, mpn, "metal cover 281-CMC chosen"))
        elif mpn == "63-3481":
            manual.append(row("body:", item, desc, mpn))
        else:
            manual.append(row("body:" + item, item, desc, mpn))
    page, items = ARM_ITEMS[arm]
    for item, desc, mpn in items:
        key = "arm:" + (item if item in ("1", "2") else desc)
        if arm == "PS" and desc in ("Stop", "Hole plug"):
            key = "arm:" + desc
        manual.append(row(key, item, desc, mpn))
    for r in manual:
        r["page"] = "p.3 281 body" if r in manual[:len(BODY_ITEMS)] else page
    missing = [r for r in manual if r["status"].startswith("MISSING")]

    tmpl = {"CPS": "A7389", "CPSH": "A7389", "P10": "281 P10/PH10 template", "PS": "281 PS/PSH template"}[arm]
    def val(key, label, unit, v, fr, where):
        if key in P:
            fr, where = "person", "your dimension edit"
        return {"key": key, "label": label, "unit": unit, "required": fr == "document", "value": v, "from": fr, "where": where}
    values = [
        {"key": "hold_open", "label": "Hold-open / max opening angle", "unit": "deg", "required": False, "value": ho, "from": "ordered", "where": pn or job.get("name", "")},
        val("dim_A", "Dim A, hinge CL to foot bracket hole", "in", A, "document", f"{tmpl} table, {ho} deg"),
        val("dim_B", "Dim B, hinge CL to first mounting hole", "in", B, "document", f"{tmpl} table, {ho} deg"),
        val("cover_L", "Housing length", "in", c["L"], "document", "catalog 90119"),
        val("cover_H", "Housing height", "in", c["H"], "document", "catalog 90119"),
        val("cover_P", "Projection", "in", c["P"], "document", f"catalog 90119, {tmpl}"),
        val("bracket_L", "Mounting bracket length", "in", BR["L"], "document", tmpl),
        val("cols", "Hole pattern width", "in", BR["cols"], "document", tmpl),
        val("rows", "Hole pattern height", "in", BR["rows"], "document", tmpl),
        val("below_stop", "Top holes below the stop line", "in", BR["below_stop"], "document", tmpl),
        val("stop_below_top", "Stop line below top of door", "in", stop_below, "estimate", "not on the template (5/8 stop lap less 1/8 clearance)"),
        val("foot_h", "Foot bracket overall height", "in", foot_h, "document", f"{tmpl} foot bracket detail"),
        {"key": "elbow_reach", "label": "Dim A hole to far side of elbow", "unit": "in", "required": True, "value": ELBOW_REACH, "from": "document", "where": tmpl},
        {"key": "L1", "label": "Main arm 63-0641, pivot to pivot", "unit": "in", "required": True, "value": L1, "from": "document", "where": "same part as the 351 (parts manual 90902 p.9-12); 351 linkage data"},
        {"key": "L2", "label": "Forearm, pivot to pivot", "unit": "in", "required": True, "value": L2, "from": "document", "where": "same part as the 351 (parts manual 90902 p.9-12); 351 linkage data"},
        {"key": "spindle_x", "label": "Spindle from hinge CL", "unit": "in", "required": False, "value": round(S[0], 4), "from": "document", "where": "solved so the closed elbow lands at the template's 14-3/4"},
    ]
    return {
        "values": values,
        "family": "closer_281", "part_number": pn, "hold_open": ho, "arm": arm,
        "source": "Sargent parts manual 90902 (281/351/1431, AADSS1061306); 281 templates A7389 CPS/CPSH, P10/PH10, PS/PSH; Sargent 281 catalog 90119",
        "estimates": ["stop edge 1/2\" below the top of the door (template measures the holes from the stop)",
                      "cover centred on the mounting holes", "spindle 1.2\" off the door face",
                      "mounting bracket thickness and height", "cover corner radius",
                      "bumper, spacer and stop placement (manual shows them, no dimensions)"],
        "coords": "origin hinge centerline, top of door, push face; +X latch, +Y away from door, +Z up",
        "linkage": {"S": S, "F": F, "L1": L1, "L2": L2, "sign": sign, "hold_open_deg": min(ho, 180), "A": A, "B": B,
                    "main": "Main Arm", "fore": "Forearm", "frame_parts": frame_parts},
        "parts_check": {"manual": manual, "not_in_manual": [], "untagged": [], "missing": len(missing)},
        "published": [
            {"label": "Housing length (catalog 11-13/16)", "value": 11.8125, "tol": 0.03, "measure": {"kind": "size", "node": "Cover", "axis": "x"}},
            {"label": "Housing height (catalog 4-3/8)", "value": 4.375, "tol": 0.03, "measure": {"kind": "size", "node": "Cover", "axis": "z"}},
            {"label": "Projection (template 2-3/16)", "value": 2.1875, "tol": 0.03, "measure": {"kind": "size", "node": "Cover", "axis": "y"}},
            {"label": "Mounting bracket length (template 11-3/4)", "value": 11.75, "tol": 0.01, "measure": {"kind": "size", "node": "Mounting Bracket", "axis": "x"}},
            {"label": "Hole pattern width (template 10-3/8)", "value": 10.375, "tol": 0.01, "measure": {"kind": "dist", "a": "Mounting Screw 1", "b": "Mounting Screw 2", "axis": "x"}},
            {"label": "Hole pattern height (template 1)", "value": 1.0, "tol": 0.01, "measure": {"kind": "dist", "a": "Mounting Screw 1", "b": "Mounting Screw 3", "axis": "z"}},
            {"label": f"Foot bracket height (template {foot_h:g})", "value": foot_h, "tol": 0.03, "measure": {"kind": "size", "node": "Foot Bracket", "axis": "y"}},
        ],
    }
