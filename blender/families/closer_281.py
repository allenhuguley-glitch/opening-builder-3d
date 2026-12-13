"""Sargent 281 Powerglide parallel-arm surface closer (P10, PS, CPS, CPSH arms).

Sources (read 12/13):
  - Sargent 281 catalog 90119 05/23: projection 2-3/16", arm 11-1/4" (O, P10), P10 needs 5" min top rail and 3" soffit,
    housing 11-13/16" x 4-3/8" (P9 diagram).
  - Sargent Closer Arms catalog: arm part numbers (main arm 63-0641; arm and bracket assembly 63-3727 P10, 63-3830 CPS,
    63-3836 CPSH, 63-3837 PS; bumper holder 63-0516, bumper 63-3493; screw packs).
  - 281 CPS/CPSH installation instructions: hold-open template table (Dim A / Dim B, 4-1/2" hinge), body hole pattern
    10-3/8" x 1".
Same frame as closer_351: origin at the hinge centerline, top of door, push face; +X latch, +Y away from the door, +Z up.
The arm linkage reuses the 351 heavy-duty parallel arm geometry (ASSUMPTION, listed in estimates).
"""
import math
from obm_core import mat, finish_mat, prism, box, cylinder, boolean, bevel, tag
from families.closer_351 import rounded_rect, strap, elbow, ARMS

# Dim A / Dim B from the 281 CPS/CPSH instructions (4-1/2" hinge). A = hinge centerline to foot bracket (as on the 351
# template, same values within 1/16"); B is labelled "from stop" and is listed but not used for placement.
HOLD_OPEN = {85: (9.4375, 4.5625), 90: (8.75, 3.9375), 95: (8.125, 3.3125), 100: (7.5625, 2.6875), 105: (7.0625, 2.1875)}
HOUSING = dict(L=11.8125, H=4.375, P=2.1875, top_below=0.625)   # top_below: ASSUMPTION from the 5" minimum top rail
PATTERN = dict(cols=10.375, rows=1.0)
ARM_PN = {"P10": "63-3727", "PS": "63-3837", "CPS": "63-3830", "CPSH": "63-3836"}


def build(job):
    arm = job.get("arm", "CPS")
    if arm not in ARM_PN:
        raise ValueError(f"281 arm {arm} is not built yet (built: {', '.join(ARM_PN)})")
    ho = int(job.get("hold_open", 90 if arm in ("P10",) else 105))
    A, _B = HOLD_OPEN.get(ho, HOLD_OPEN[105])
    pn = job.get("part_number", "")
    fin = finish_mat(job.get("finish", "EN"))
    blk = mat("Black", (0.03, 0.03, 0.03), 0.5, 0.2)
    iron = mat("Cast iron", (0.25, 0.25, 0.26), 0.7, 0.6)
    steel = mat("Steel", (0.6, 0.6, 0.62), 0.4, 1.0)
    c = HOUSING
    hole_x = A + 0.6875                     # ASSUMPTION: same body-to-bracket offset as the 351 template (B - A = 11/16)
    x0 = hole_x - (c["L"] - PATTERN["cols"]) / 2; x1 = x0 + c["L"]
    zt = -c["top_below"]; zb = zt - c["H"]
    zmid = (zt + zb) / 2

    cover = prism(rounded_rect(x0, x1, 0, c["P"], 0.3), zb, zt, fin, "Cover")
    bevel(cover, 0.18, 3, 40)
    tag(cover, "Cover (281 plastic cover)", "1", (0, 2.5, 0), "", pn)
    body = box("Closer Body", x0 + 0.35, x1 - 0.35, 0.12, c["P"] - 0.2, zb + 0.25, zt - 0.25, iron)
    body["obm_internal"] = True
    tag(body, "Closer body CB-281 (cast iron, internal)", "2", (0, 1.2, 0), "", pn)
    piston = cylinder("Piston", 0.75, x0 + 1.0, x1 - 1.0, steel, 32, 'X', (0, 1.05, zmid))
    piston["obm_internal"] = True
    tag(piston, "Piston 1-1/2\" dia (internal)", "3", (0, 1.2, -1.0), "", pn)
    for i, (sx, sz) in enumerate([(hole_x, zmid + 0.5), (hole_x + 10.375, zmid + 0.5), (hole_x, zmid - 0.5), (hole_x + 10.375, zmid - 0.5)]):
        s = cylinder("Mounting Screw %d" % (i + 1), 0.16, 0.0, 0.35, steel, 24, 'Y', (sx, 0, sz))
        tag(s, "Mounting screw (screw pack 63-3481)", "4", (0, 1.0, 0), "", pn)

    S = (hole_x + 3.25, 1.2)                # ASSUMPTION: spindle 3-1/4" from the first hole, as on the 351
    F = (A + 1.9375, 4.59)
    L1, L2 = ARMS["L1"], ARMS["L2"]
    E = elbow(S, F, L1, L2, +1)
    z_plate = -0.5; z_fore = z_plate - ARMS["fore_t"]; z_main = z_fore - ARMS["main_t"]
    sp = cylinder("Spindle", 0.3, zt, z_main + ARMS["main_t"] + 0.05, steel, 32, 'Z', (S[0], S[1], 0))
    tag(sp, "Spindle, 7/16\" square end", "5", (0, 0, 0.8), "", pn)
    main = strap("Main Arm", L1, ARMS["main_w"], ARMS["main_t"], ARMS["main_boss"], ARMS["elbow_cap"], blk, z_main)
    main.location = (S[0] * 0.0254, S[1] * 0.0254, 0)
    main.rotation_euler.z = math.atan2(E[1] - S[1], E[0] - S[0])
    tag(main, "Main arm 63-0641", "6", (0, 0, 1.4), "main_arm", pn)
    fore = strap("Forearm", L2, ARMS["fore_w"], ARMS["fore_t"], ARMS["elbow_cap"], ARMS["fore_boss"], blk, z_fore)
    fore.location = (E[0] * 0.0254, E[1] * 0.0254, 0)
    fore.rotation_euler.z = math.atan2(F[1] - E[1], F[0] - E[0])
    tag(fore, f"Forearm (arm and bracket assembly {ARM_PN[arm]})", "7", (0, 0, 2.0), "forearm", pn)
    px = F[0]; y_edge = F[1] - 4.55
    outline = [(px - 2.28125, y_edge), (px + 2.28125, y_edge), (px + 2.28125, y_edge + 1.0), (px + 0.9375, y_edge + 2.2)]
    for i in range(17):
        a = math.radians(180 * i / 16); outline.append((px + 0.9375 * math.cos(a), F[1] + 0.9375 * math.sin(a)))
    outline += [(px - 0.9375, y_edge + 2.2), (px - 2.28125, y_edge + 1.0)]
    plate = prism(outline, z_plate, z_plate + 0.25, blk, "Foot Bracket")
    for hx, hy in [(1.12, .32), (-1.12, .32), (1.94, .64), (-1.94, .64), (1.32, 1.22), (-1.32, 1.22)]:
        boolean(plate, cylinder("h", 0.1, z_plate - 0.1, z_plate + 0.4, blk, 16, 'Z', (px + hx, y_edge + hy, 0)), 'DIFFERENCE')
    tag(plate, f"Foot bracket (in {ARM_PN[arm]}, frame mounted)", "8", (0, 0, 2.6), "frame", pn)
    fp = cylinder("Bracket Pivot", 0.25, z_fore - 0.05, z_plate, steel, 24, 'Z', (F[0], F[1], 0))
    tag(fp, "Bracket pivot stud", "9", (0, 0, 2.6), "frame", pn)
    frame_parts = ["Foot Bracket", "Bracket Pivot"]
    if arm in ("CPS", "CPSH"):
        stop = box("Bumper Holder", px - 0.5, px + 0.5, F[1] - 2.6, F[1] - 1.6, z_fore, z_plate, blk)
        tag(stop, "Bumper holder 63-0516 + bumper 63-3493 (placement estimated)", "10", (0, 0, 2.6), "frame", pn)
        frame_parts.append("Bumper Holder")
    return {
        "family": "closer_281", "part_number": pn, "hold_open": ho, "arm": arm,
        "source": "Sargent 281 catalog 90119 05/23; Sargent Closer Arms catalog (arm part numbers); 281 CPS/CPSH installation instructions (hold-open template)",
        "estimates": ["arm linkage lengths and bracket shape from the 351 heavy-duty parallel arm (same arm family)",
                      "cover top 5/8\" below top of door (from the 5\" minimum top rail)", "spindle 3-1/4\" from the first hole",
                      "body-to-bracket offset 11/16\" as on the 351 template", "cover corner radius", "bumper placement"],
        "coords": "origin hinge centerline, top of door, push face; +X latch, +Y away from door, +Z up",
        "linkage": {"S": S, "F": F, "L1": L1, "L2": L2, "sign": 1, "hold_open_deg": ho, "A": A, "B": hole_x,
                    "main": "Main Arm", "fore": "Forearm", "frame_parts": frame_parts},
        "published": [
            {"label": "Housing length (catalog 11-13/16)", "value": 11.8125, "tol": 0.03, "measure": {"kind": "size", "node": "Cover", "axis": "x"}},
            {"label": "Housing height (catalog 4-3/8)", "value": 4.375, "tol": 0.03, "measure": {"kind": "size", "node": "Cover", "axis": "z"}},
            {"label": "Projection (catalog 2-3/16)", "value": 2.1875, "tol": 0.03, "measure": {"kind": "size", "node": "Cover", "axis": "y"}},
            {"label": "Hole pattern width (10-3/8)", "value": 10.375, "tol": 0.01, "measure": {"kind": "dist", "a": "Mounting Screw 1", "b": "Mounting Screw 2", "axis": "x"}},
            {"label": "Hole pattern height (1)", "value": 1.0, "tol": 0.01, "measure": {"kind": "dist", "a": "Mounting Screw 1", "b": "Mounting Screw 3", "axis": "z"}},
        ],
    }
