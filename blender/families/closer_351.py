"""Sargent 351 CPS parallel-arm surface closer — data from the build-closer-model skill
(Sargent data sheet A7379, installation instructions, user's photos).

Blender coordinates (inches): origin at the HINGE CENTERLINE at the top of the door on the push face;
+X toward the latch, +Z up (top of door = 0), +Y = depth away from the door face toward the viewer.
Cover/body = door-mounted. Foot bracket = frame-mounted (under the head stop). Main arm pivots at the
spindle S; forearm pivots at the elbow E and the bracket pivot F. The program solves the linkage
(two-circle intersection, elbow branch SIGN=+1) for each door angle; manifest["linkage"] has the data.
"""
import math, bmesh
from obm_core import mat, finish_mat, prism, box, cylinder, boolean, bevel, tag, obj_from_bm

HOLD_OPEN = {85: (9.5, 10.1875), 90: (8.75, 9.4375), 95: (8.125, 8.8125), 100: (7.5625, 8.25), 105: (7.0625, 7.75), 110: (6.625, 7.3125)}
COVER = dict(L=13.0625, H=3.875, P=2.1875, top_below=2.1875)  # cover 13 x 3-7/8 x 2-3/16 projection
PATTERN = dict(cols=9.0, rows=2.5, top_row_below=2.625)
ARMS = dict(L1=10.1, L2=12.2, main_w=0.72, main_t=0.2, main_boss=0.52, elbow_cap=0.63, fore_w=1.1, fore_t=0.4, fore_boss=0.7)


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
    for i in range(n + 1):  # start boss (around origin), left half
        a = math.pi / 2 + math.pi * i / n; pts.append((r_start * math.cos(a), r_start * math.sin(a)))
    pts.append((r_start * 0.6, -w / 2)); pts.append((length - r_end * 0.6, -w / 2))
    for i in range(n + 1):
        a = -math.pi / 2 + math.pi * i / n; pts.append((length + r_end * math.cos(a), r_end * math.sin(a)))
    pts.append((length - r_end * 0.6, w / 2)); pts.append((r_start * 0.6, w / 2))
    return prism(pts, z0, z0 + t, m, name)


def build(job):
    ho = int(job.get("hold_open", 105))
    A, B = HOLD_OPEN[ho]
    pn = job.get("part_number", "")
    alu = finish_mat(job.get("finish", "EN"))
    blk = mat("Black", (0.03, 0.03, 0.03), 0.5, 0.2)
    iron = mat("Cast iron", (0.25, 0.25, 0.26), 0.7, 0.6)
    steel = mat("Steel", (0.6, 0.6, 0.62), 0.4, 1.0)
    c = COVER
    x0 = B - (c["L"] - PATTERN["cols"]) / 2; x1 = x0 + c["L"]
    zt = -c["top_below"]; zb = zt - c["H"]
    # cover: two-piece shell with parting line, stepped bottom ledge with two grooves
    upper = prism(rounded_rect(x0, x1, 0, c["P"], 0.35), zb + 0.55, zt, alu, "Cover")
    # rotate prism (extruded along Z) is already in XY with Z extent: XY is plan, so build plan outline as (x, y)
    bevel(upper, 0.12, 3, 40)
    groove = box("g", x0 - 0.1, x1 + 0.1, c["P"] - 0.02, c["P"] + 0.1, (zb + zt) / 2 + 0.25 - 0.02, (zb + zt) / 2 + 0.25 + 0.02, alu)
    boolean(upper, groove, 'DIFFERENCE')
    tag(upper, "Cover (two-piece, parting line)", "1", (0, 2.5, 0), "", pn)
    ledge = prism(rounded_rect(x0 + 0.1, x1 - 0.1, 0, c["P"] - 0.12, 0.3), zb, zb + 0.55, alu, "Cover Ledge")
    for zz in (zb + 0.18, zb + 0.36):
        g = box("g", x0, x1, c["P"] - 0.17, c["P"], zz - 0.025, zz + 0.025, alu); boolean(ledge, g, 'DIFFERENCE')
    tag(ledge, "Cover bottom ledge", "2", (0, 2.5, -0.6), "", pn)
    body = box("Closer Body", x0 + 0.6, x1 - 0.6, 0.15, c["P"] - 0.25, zb + 0.3, zt - 0.3, iron)
    body["obm_internal"] = True
    tag(body, "Closer body (cast iron, internal)", "3", (0, 1.2, 0), "", pn)
    # mounting plate screws (pattern 9 x 2-1/2, top row 2-5/8 below top of door)
    for i, (sx, sz) in enumerate([(B, -2.625), (B + 9, -2.625), (B, -5.125), (B + 9, -5.125)]):
        s = cylinder("Mounting Screw %d" % (i + 1), 0.16, 0.0, 0.35, steel, 24, 'Y', (sx, 0, sz))
        tag(s, "Mounting screw", "4", (0, 1.0, 0), "", pn)
    # linkage (closed state at the chosen hold-open; from the skill)
    S = (x0 + 5.28, 1.2); F = (A + 1.9375, 4.59)
    L1, L2 = ARMS["L1"], ARMS["L2"]
    E = elbow(S, F, L1, L2, +1)
    # vertical stack (estimate): bracket plate top at the stop soffit, 1/2" below top of door (5/8" stop, 1/8" head clearance)
    z_plate = -0.75; z_fore = z_plate - ARMS["fore_t"]; z_main = z_fore - ARMS["main_t"]
    sp = cylinder("Spindle", 0.3, zt, z_main + ARMS["main_t"] + 0.05, steel, 32, 'Z', (S[0], S[1], 0))
    tag(sp, "Spindle (pinion shaft)", "5", (0, 0, 0.8), "", pn)
    main = strap("Main Arm", L1, ARMS["main_w"], ARMS["main_t"], ARMS["main_boss"], ARMS["elbow_cap"], blk, z_main)
    main.location = (S[0] * 0.0254, S[1] * 0.0254, 0)
    main.rotation_euler.z = math.atan2(E[1] - S[1], E[0] - S[0])
    tag(main, "Main arm", "6", (0, 0, 1.4), "main_arm", pn)
    fore = strap("Forearm", L2, ARMS["fore_w"], ARMS["fore_t"], ARMS["elbow_cap"], ARMS["fore_boss"], blk, z_fore)
    fore.location = (E[0] * 0.0254, E[1] * 0.0254, 0)
    fore.rotation_euler.z = math.atan2(F[1] - E[1], F[0] - E[0])
    tag(fore, "Forearm", "7", (0, 0, 2.0), "forearm", pn)
    # CPS foot bracket: T plate 5-1/2 long, bar 4-9/16 x 1, taper to 1-7/8 stem, round end r 15/16, pivot 4.55 from bar edge
    px = F[0]; y_edge = F[1] - 4.55
    outline = [(px - 2.28125, y_edge), (px + 2.28125, y_edge), (px + 2.28125, y_edge + 1.0), (px + 0.9375, y_edge + 2.2)]
    for i in range(17):
        a = math.radians(0 + 180 * i / 16); outline.append((px + 0.9375 * math.cos(a), F[1] + 0.95 - 0.95 + 0.9375 * math.sin(a) * 1.0 + 0.0))
    outline += [(px - 0.9375, y_edge + 2.2), (px - 2.28125, y_edge + 1.0)]
    plate = prism(outline, z_plate, z_plate + 0.25, blk, "Foot Bracket")
    holes = [(1.12, .32), (-1.12, .32), (1.94, .64), (-1.94, .64), (1.32, 1.22), (-1.32, 1.22)]
    for hx, hy in holes:
        boolean(plate, cylinder("h", 0.1, z_plate - 0.1, z_plate + 0.4, blk, 16, 'Z', (px + hx, y_edge + hy, 0)), 'DIFFERENCE')
    tag(plate, "CPS foot bracket (frame mounted)", "8", (0, 0, 2.6), "frame", pn)
    fp = cylinder("Bracket Pivot", 0.25, z_fore - 0.05, z_plate, steel, 24, 'Z', (F[0], F[1], 0))
    tag(fp, "Bracket pivot stud", "9", (0, 0, 2.6), "frame", pn)
    stop = box("Cush Stop Holder", px - 0.5, px + 0.5, F[1] - 2.6, F[1] - 1.6, z_fore, z_plate, blk)
    tag(stop, "Cush stop holder + bumper (placement estimated)", "10", (0, 0, 2.6), "frame", pn)
    return {
        "family": "closer_351", "part_number": pn, "hold_open": ho,
        "source": "Sargent data sheet A7379 (351 CPS/CPSH), installation instructions; build-closer-model skill",
        "estimates": ["spindle position along the cover", "arm widths", "bumper placement", "cover ledge and groove detail"],
        "coords": "origin hinge centerline, top of door, push face; +X latch, +Y away from door, +Z up",
        "linkage": {"S": S, "F": F, "L1": L1, "L2": L2, "sign": 1, "hold_open_deg": ho, "A": A, "B": B,
                    "main": "Main Arm", "fore": "Forearm", "frame_parts": ["Foot Bracket", "Bracket Pivot", "Cush Stop Holder"]},
        "published": [
            {"label": "Cover length", "value": 13.0625, "tol": 0.03, "measure": {"kind": "size", "node": "Cover", "axis": "x"}},
            {"label": "Cover projection", "value": 2.1875, "tol": 0.03, "measure": {"kind": "size", "node": "Cover", "axis": "y"}},
            {"label": "Mounting pattern width", "value": 9.0, "tol": 0.01, "measure": {"kind": "dist", "a": "Mounting Screw 1", "b": "Mounting Screw 2", "axis": "x"}},
            {"label": "Mounting pattern height", "value": 2.5, "tol": 0.01, "measure": {"kind": "dist", "a": "Mounting Screw 1", "b": "Mounting Screw 3", "axis": "z"}},
        ],
    }


def elbow(S, F, L1, L2, sign):
    dx, dy = F[0] - S[0], F[1] - S[1]; d = math.hypot(dx, dy)
    d = min(max(d, abs(L1 - L2) + 1e-4), L1 + L2 - 0.02)
    a = (L1 * L1 - L2 * L2 + d * d) / (2 * d); h = math.sqrt(max(0.0, L1 * L1 - a * a))
    ex, ey = dx / math.hypot(dx, dy), dy / math.hypot(dx, dy)
    mx, my = S[0] + ex * a, S[1] + ey * a
    return (mx - sign * ey * h, my + sign * ex * h)
