"""Sargent F lever on the LN rose (LNF), v05 (person's 7 new, higher-resolution pictures 12/20): rebuilt from scratch from the new pictures, not patched from v04.
v05 vs v04: the arm is a flat plate, not a rounded bar: flat top, bottom and door-side faces, a flat bright outer face with small rounded edges (0.07 in, guess), a flat tip end (no
rounding to a point), the stem is the same flat plate (0.94 x 0.467, edge radius 0.10) in a 1.04 in round recess, no global bevel on the lever (the pictures show crisp edges).
Same method as the other levers: analytic outline, swept section, sizes from catalog 90115 p.11, heights from the straight-on picture.
v04 (person 12/20, after comparing renders with the photos): the stem is NOT a round shank. In the angled pictures the F lever is one flat plate bent in an L: the stem is a flat slab, as thick as the arm (0.467) and 0.94 wide, with the same rounded edges, entering a round recess in the rose (the dark disc behind the bar in the straight-on picture).
The F lever is a tapering bar: from the front it narrows toward the tip (a cone-like look); it is 13/16 deep in plan and the section is a rounded rectangle, not round.

  plan (depth, ends, stem): SARGENT 7800/8200 catalog 90115 (AADSS1004639 / MDI 1004639) p.11, F lever plan drawing: length 4-1/2, projection 2-3/4 (outer face),
      tip / arm inner face 1-15/16 from the door (the arm is a straight bar 13/16 deep), stem about 0.94 wide (axis 0.47 from the hub end, read off the drawing).
      The plan drawing's rounded ends (hub-end outer corner, inside fillet where the stem meets the arm, tip end) are read from the traced drawing
      (scripts/trace-p11-levers.py, data/sargent_std_levers_p11.json); only the printed 4-1/2, 2-3/4 and 1-15/16 are exact.
  elevation (height): the person's straight-on picture of the F lever (12/20/2026, cut-out, 949 x 450 px), scaled so the lever is the catalog's 4.5 in long
      (tip 1 px, hub end 800 px = 177.6 px/in). Bar height is 0.467 in from the hub end to u 1.75, then tapers linearly to 0.327 in at u 4.28 (read on 22 picture columns); axis at picture row 224.5 = rose center.
Door face = plane Y=0, trim projects toward -Y; rose and shank concentric at x=0, z=0; u runs from the hub end (0) to the tip (4.5);
world x = R0 - u, so an RH lever points toward -X.
Job: {"family": "lever_sargent_lnf_v05", "lever": "F", "rose": "LN", "hand": "RH", "part_number": "LNF 26D (trim)", "finish": "US26D",
      "name": "Sargent_LNF_Lever_RH_v05"}   (job option rose_dia=2.47 draws the rose at the person's picture size)
"""
import json, math, os
import numpy as np, bmesh
from obm_core import finish_mat, revolve, bevel, boolean, tag, obj_from_bm
from families import lever_trim as LT
from families import lever_sargent_lna as OLD

CAT = OLD.CAT
R0 = 0.47                    # stem about 0.94 wide (catalog p.11 F plan drawing: stem edges 0.015 and 0.95, axis 0.485 on the trace's own origin) -> shank radius / axis distance from the hub end
LENGTH = 4.5; PROJ = 2.75; TIP = 1.9375
V_IN = TIP                   # arm inner face 1-15/16 from the door (catalog p.11)
V_OUT = PROJ                 # arm outer face 2-3/4 from the door
ZC = 0.0                     # the picture's bar center is at the rose center row (224.5 vs 225 px); 0 used
EXP = float(os.environ.get("LNF_EXP", 4.0))   # cross-section roundness (superellipse exponent); no document gives it
RH = 0.0                     # front-view corner radius at the hub end (guess; the plan's big outer corner shows as the dark rim in the picture)
RT = 0.0                     # v05: the pictures show a flat tip end face (no front-view rounding to a point); only the outer edge is rounded (the section) and the bevel eases the end edges
H_HUB = 0.467; H_TIP = 0.327; U_TAPER0 = 1.75; U_TAPER1 = 4.28   # bar height: picture, 177.6 px/in
H_TIP_BLOCK = 0.18         # radius where the cone ends, inside the bar (bar half height 0.233); the cone's slope is what the person asked for (taper instead of a sharp cut)
_unused = 0.40              # v3: half height of the hub block at the hub end (bar rises from 0.233 to this over the first 0.95 in so it meets the shank with a taper; guess)
STEM_CORNER = 0.07        # same edge radius as the arm so the stem continues the bar without a ledge (guess)
STEM_Y0 = 0.20             # the stem's half-round end, inside the recess (guess)
RECESS_FLOOR = 0.09        # recess floor 0.09 in from the door face (guess)
RECESS_R = 0.50             # round recess in the rose the stem enters (picture: dark disc about 0.8 in behind the bar; sized to clear the 0.94 x 0.467 slab, guess)
TAPER_L = 0.95             # length of the shank-to-bar taper (guess; person 12/20: taper instead of a sharp cut)
SH_D = 0.94                  # round shank diameter (catalog plan stem width)

_data = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "sargent_std_levers_p11.json")))["levers"]["F"]
_OUT = np.array(_data["outline"], float)
_U0 = float(_OUT[:, 0].min())               # the traced drawing starts at u 0.0149 (hub end) and ends at 4.5149: shifted so the hub end is u 0


def _cross(u):
    """sorted v where the traced plan outline crosses the vertical line at u"""
    o = _OUT; n = len(o); out = []
    for i in range(n):
        a = o[i]; b = o[(i + 1) % n]
        if (a[0] - u) * (b[0] - u) < 0:
            out.append(float(a[1] + (u - a[0]) / (b[0] - a[0]) * (b[1] - a[1])))
    return sorted(out)


R_OUT = 0.15     # plan radius of the hub-end outer corner (v04: read from the angled pictures, which show a tight corner; the traced catalog drawing shows a larger one)
R_FIL = 0.15     # plan radius of the inside corner where the stem meets the arm (pictures: tight; guess)
U_TIP = 99.0     # v05: the tip is a plain flat end (pictures), not the traced rounded plan end


def _table():
    """plan outline of the arm, one row per 0.01 in of u: (v_inner, v_outer). Hub end and stem corner are analytic (pictures); the tip end is the traced catalog drawing."""
    uu = np.arange(0.0, LENGTH + 0.0001, 0.01); vi = np.full(len(uu), V_IN); vo = np.full(len(uu), V_OUT)
    for k, u in enumerate(uu):
        if u < R_OUT: vo[k] = V_OUT - R_OUT + math.sqrt(max(R_OUT ** 2 - (R_OUT - u) ** 2, 0.0))
        if u < SH_D: vi[k] = V_IN - R_FIL - 0.3   # v05: buried inside the stem (0.3 deeper) so the hub block edges do not show as a groove beside the stem
        elif u < SH_D + R_FIL: vi[k] = V_IN - R_FIL + math.sqrt(max(R_FIL ** 2 - (SH_D + R_FIL - u) ** 2, 0.0))
        if u >= U_TIP:
            c = [v for v in _cross(min(u + _U0, _OUT[:, 0].max() - 0.004)) if v > 1.0]
            if len(c) >= 2: vi[k] = min(c); vo[k] = max(c)
    return uu, vi, vo
_UU, _VI, _VO = _table()


def _vrange(u):
    u = min(max(u, 0.0), LENGTH)
    vi = float(np.interp(u, _UU, _VI)); vo = float(np.interp(u, _UU, _VO))
    return vi, max(vo, vi + 0.02)


SPEC = dict(
    source=CAT + " p.11: F lever 4-1/2 long x 2-3/4 projection, arm inner face / tip 1-15/16 from the door (straight bar 13/16 deep), stem about 0.94 wide (plan drawing); LN rose 2 dia x 5/16 (p.11); "
           "front heights from the person's straight-on picture of the F lever (12/20/2026), scaled so the lever is the catalog's 4.5 in long",
    estimates=[
        "no document gives it: bar height 0.467 in from the hub end to 1.75 in, then a straight taper to 0.327 in at 4.28 in from the hub end (read on 22 columns of the picture at 177.6 px/in, the lever's own 4.5 in length sets the scale; accurate to about 0.02 in). The bar is centered on the rose center",
        "no document gives it: the bar's cross-section is a flat-sided rectangle 13/16 deep (catalog plan) by the picture's height, outer-face edges rounded 0.07 in and door-side edges 0.03 in (the pictures show flat top, bottom and door-side faces and a flat bright outer face; the radii are guesses)",
        "no document gives it: the tip end is a flat face (the angled pictures show a blunt end, not a point); the hub-end outer plan corner radius 0.15 and the inside fillet where the stem meets the arm 0.15 are read from the angled pictures (the catalog plan only prints 4-1/2, 2-3/4 and 1-15/16)",
        "no document gives it: the stem is a flat slab 0.94 in wide (catalog plan drawing) and 0.467 in thick (the bar's height at the hub end, from the picture) with 0.10 in edge radius; the angled pictures show the lever as one flat plate bent in an L, not a round shank. Its free end in the recess is a half circle in plan; it runs 0.45 in short of the outer face",
        "no document gives it: the rose has a round recess 1.04 in across and 0.22 in deep (floor 0.09 from the door) for the stem (the straight-on picture shows a dark disc about 0.8 in behind the bar; widened to clear the slab); the catalog's 5/8 center bore is not drawn",
        "no document gives it: the hub block (the first 0.95 in) is a solid block from the arm's outer face down to the fillet's start, like the plan drawing; its top and bottom are the same bar height",
        "no document gives it: LN rose edge rounding 0.06 in",
        "the person's picture shows a rose about 2.47 in across; the catalog prints LN rose 2 in (p.11). The catalog 2 in is used (person 12/19: the catalog is correct); job option rose_dia=2.47 draws the picture's size",
    ],
)



CORNER_IN = 0.07     # door-side edge radius: same 0.07 as the outer edges so the arm, hub block and stem edges run on without steps (guess; the pictures show small rounded edges all round)
CORNER_OUT = 0.07    # outer-face edge radius: the pictures show a flat bright outer face with small rounded corners, flat top and bottom faces (guess; no document gives it)
KC = 7               # points per corner arc


def rrect(d, hh, ro=None, ri=CORNER_IN, k=KC):
    """rounded-rectangle outline in (a, b): a = depth from -d (door side) to +d (outer), b = height -hh..+hh; outer corners radius ro, door-side corners ri. 4*(k+1) points, counter-clockwise."""
    ro = min(CORNER_OUT if ro is None else ro, 0.9 * hh, 0.9 * d); ri = min(ri, 0.9 * hh, 0.9 * d)
    pts = []
    for (ca, cb, r, a0) in ((d - ro, hh - ro, ro, 0.0), (-d + ri, hh - ri, ri, 90.0), (-d + ri, -hh + ri, ri, 180.0), (d - ro, -hh + ro, ro, 270.0)):
        for j in range(k + 1):
            t = math.radians(a0 + 90.0 * j / k); pts.append((ca + r * math.cos(t), cb + r * math.sin(t)))
    return pts


def _hz(u):
    """v3: no front-view corner rounding at the hub end (RH = 0): the bar keeps its height out to the edge (person 12/20)"""
    """half height of the bar: constant to U_TAPER0, then linear taper to the tip (picture)"""
    t = min(max((u - U_TAPER0) / (U_TAPER1 - U_TAPER0), 0.0), 1.0) if u < U_TAPER1 else 1.0 + (u - U_TAPER1) / (U_TAPER1 - U_TAPER0)
    HZ = (H_HUB + (H_TIP - H_HUB) * t) / 2
    h = HZ
    if u < RH: h = HZ - RH + math.sqrt(max(RH * RH - (RH - u) ** 2, 0.0))
    x = LENGTH - u
    if RT > 0 and x < RT: h = min(h, HZ - RT + math.sqrt(max(RT * RT - (RT - x) ** 2, 0.0)))
    return h


def stem_object(m, ve, M=56, N=60):
    """flat stem slab: SH_D (0.94, along the lever) x H_HUB (0.467, height) rounded rectangle; its free end in the rose recess is a half circle in plan (pictures); runs into the hub block"""
    hw = SH_D / 2; hh = H_HUB / 2   # flush with the arm (no seam where the stem meets the bar)
    y0 = STEM_Y0; ys = np.concatenate([np.linspace(y0, y0 + hw, 30, endpoint=False), np.linspace(y0 + hw, ve, N - 30)])
    bm = bmesh.new(); V = []
    for y in ys:
        w = hw * math.sqrt(max(1 - ((y0 + hw - y) / hw) ** 2, 0.0)) if y < y0 + hw else hw
        w = max(w, 0.01); row = [(a, -y, ZC + b) for a, b in rrect(w, hh, ro=STEM_CORNER, ri=STEM_CORNER)]
        row = [bm.verts.new(p) for p in row]
        V.append(row)
    for i in range(len(ys) - 1):
        for j in range(len(V[i])):
            bm.faces.new((V[i][j], V[i][(j + 1) % len(V[i])], V[i + 1][(j + 1) % len(V[i])], V[i + 1][j]))
    bm.faces.new(V[0][::-1]); bm.faces.new(V[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bm("stem", bm, m)


def lever_object(m, M=56):
    us = np.concatenate([np.linspace(0, 1.5, 110, endpoint=False), np.linspace(1.5, 4.0, 50, endpoint=False), np.linspace(4.0, LENGTH, 100)])
    def ring(u, vi, vo, hh):
        vc = (vi + vo) / 2; d = max((vo - vi) / 2, 0.004); hh = max(hh, 0.004)
        return [(R0 - u, -(vc + d * 0 + a), ZC + b) for a, b in rrect(d, hh)]
    bm = bmesh.new(); V = []
    for u in us:
        vi, vo = _vrange(float(u)); V.append([bm.verts.new(p) for p in ring(float(u), vi, vo, _hz(float(u)))])
    M = len(V[0])
    for i in range(len(V) - 1):
        for j in range(len(V[i])):
            bm.faces.new((V[i][j], V[i][(j + 1) % len(V[i])], V[i + 1][(j + 1) % len(V[i])], V[i + 1][j]))
    bm.faces.new(V[0][::-1]); bm.faces.new(V[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bm("Lever", bm, m)


def build(job):
    R = dict(LT.ROSES["LN"]); R["dia"] = float(job.get("rose_dia", 2.0))
    pn = job.get("part_number", ""); hand = job.get("hand", "RH")
    m = finish_mat(job.get("finish", "US26D"))
    rose = revolve([(0.0005, 0), (R["dia"] / 2, 0), (R["dia"] / 2, -R["thick"]), (RECESS_R, -R["thick"]), (RECESS_R, -RECESS_FLOOR), (0.0005, -RECESS_FLOOR)], "Rose", m, 128, 'Y')
    bevel(rose, 0.06, 6, 40)
    tag(rose, "Rose", "1", (0, -1.2, 0), "", pn)
    bar = lever_object(m)
    ve = V_OUT - 0.45
    shank = stem_object(m, ve)
    if not os.environ.get("LNF_NOSHANK"): boolean(bar, shank, "UNION")
    if not os.environ.get("LNF_NOBEVEL"): bevel(bar, float(os.environ.get("LNF_BW", 0.04)), 4, float(os.environ.get("LNF_BA", 30)))
    bar.data.materials.clear(); bar.data.materials.append(m)
    for p in bar.data.polygons:
        p.material_index = 0; p.use_smooth = True
    tag(bar, "Lever (F)", "2", (0, -2.5, 0), "lever", pn)
    LL = dict(length=LENGTH, proj=PROJ, tip=TIP, source=SPEC["source"], estimates=list(SPEC["estimates"]))
    man = LT._finish(job, LL, R, rose, bar, pn, hand, "F")
    man["family"] = "lever_sargent_lnf_v05"
    where = CAT + " p.11 (F lever plan: length, projection, tip from the door face)"
    man["values"] = [
        {"key": "length", "label": "Lever length", "unit": "in", "required": True, "value": LENGTH, "from": "document", "where": where},
        {"key": "proj", "label": "Projection from door", "unit": "in", "required": True, "value": PROJ, "from": "document", "where": where},
        {"key": "tip", "label": "Tip from door face", "unit": "in", "required": True, "value": TIP, "from": "document", "where": where},
        {"key": "rose_dia", "label": "LN rose diameter", "unit": "in", "required": True, "value": R["dia"], "from": "document", "where": CAT + " p.11 (LN rose 2 x 5/16)"},
        {"key": "rose_thick", "label": "LN rose thickness", "unit": "in", "required": True, "value": R["thick"], "from": "document", "where": CAT + " p.11 (LN rose 2 x 5/16)"},
    ]
    return man
