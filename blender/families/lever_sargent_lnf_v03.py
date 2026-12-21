"""Sargent F lever on the LN rose (LNF), v03: built with the approved LNA v07 / LNB v03 / LNL v07 / LNP v02 method (analytic shape, swept rounded section, round shank).
v03 (person 12/20: where the lever meets the shank): bar height kept to the hub-end edge, shank tapered into the bar instead of a flat shoulder.
The F lever is a tapering bar: from the front it narrows toward the tip (a cone-like look); it is 13/16 deep in plan and the section is a rounded rectangle, not round.

  plan (depth, ends, stem): SARGENT 7800/8200 catalog 90115 (AADSS1004639 / MDI 1004639) p.11, F lever plan drawing: length 4-1/2, projection 2-3/4 (outer face),
      tip / arm inner face 1-15/16 from the door (the arm is a straight bar 13/16 deep), stem about 0.94 wide (axis 0.47 from the hub end, read off the drawing).
      The plan drawing's rounded ends (hub-end outer corner, inside fillet where the stem meets the arm, tip end) are read from the traced drawing
      (scripts/trace-p11-levers.py, data/sargent_std_levers_p11.json); only the printed 4-1/2, 2-3/4 and 1-15/16 are exact.
  elevation (height): the person's straight-on picture of the F lever (12/20/2026, cut-out, 949 x 450 px), scaled so the lever is the catalog's 4.5 in long
      (tip 1 px, hub end 800 px = 177.6 px/in). Bar height is 0.467 in from the hub end to u 1.75, then tapers linearly to 0.327 in at u 4.28 (read on 22 picture columns); axis at picture row 224.5 = rose center.
Door face = plane Y=0, trim projects toward -Y; rose and shank concentric at x=0, z=0; u runs from the hub end (0) to the tip (4.5);
world x = R0 - u, so an RH lever points toward -X.
Job: {"family": "lever_sargent_lnf_v03", "lever": "F", "rose": "LN", "hand": "RH", "part_number": "LNF 26D (trim)", "finish": "US26D",
      "name": "Sargent_LNF_Lever_RH_v02"}   (job option rose_dia=2.47 draws the rose at the person's picture size)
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
RT = 0.15                    # front-view corner radius at the tip end (read from the picture: height reaches full at 26 px = 0.15 in from the tip)
H_HUB = 0.467; H_TIP = 0.327; U_TAPER0 = 1.75; U_TAPER1 = 4.28   # bar height: picture, 177.6 px/in
H_TIP_BLOCK = 0.18         # radius where the cone ends, inside the bar (bar half height 0.233); the cone's slope is what the person asked for (taper instead of a sharp cut)
_unused = 0.40              # v3: half height of the hub block at the hub end (bar rises from 0.233 to this over the first 0.95 in so it meets the shank with a taper; guess)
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


def _table():
    """plan outline of the arm from the traced catalog drawing, one row per 0.01 in of u: (v_inner, v_outer).
    Hub block (u < 0.95, the stem's width): inner face = the first fillet value, so the block is solid like the drawing; inner fillet 0.95..1.4 read from the trace."""
    uu = np.arange(0.0, LENGTH + 0.0001, 0.01); vi = np.full(len(uu), V_IN); vo = np.full(len(uu), V_OUT)
    for k, u in enumerate(uu):
        c = [v for v in _cross(min(max(u + _U0, _OUT[:, 0].min() + 0.004), _OUT[:, 0].max() - 0.004)) if v > 1.0]
        if not c: continue
        vo[k] = max(c)
        if len(c) >= 2: vi[k] = min(c)
        elif u > 3.0: vi[k] = V_IN
        else: vi[k] = np.nan
    ok = ~np.isnan(vi)
    first = int(np.argmax(ok & (uu >= 0.9)))
    vi[:first] = vi[first]; vi = np.interp(uu, uu[~np.isnan(vi)], vi[~np.isnan(vi)])
    k = np.ones(7) / 7; pad = lambda a: np.concatenate([np.full(3, a[0]), a, np.full(3, a[-1])])
    vi_s = np.convolve(pad(vi), k, 'valid'); vo_s = np.convolve(pad(vo), k, 'valid')
    k2 = np.ones(21) / 21; vo_w = np.convolve(np.concatenate([np.full(10, vo[0]), vo, np.full(10, vo[-1])]), k2, 'valid')
    blend = np.clip((0.9 - uu) / 0.5, 0, 1); vo_s = vo_s * (1 - blend) + vo_w * blend   # v3: smoother hub-end plan corner (removes ridge marks)
    return uu, vi_s, vo_s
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
        "no document gives it: the bar's cross-section is a rounded rectangle (superellipse exponent 4), 13/16 deep (catalog plan) by the picture's height; the pictures show a flat bright front face with rounded edges and flat top/bottom faces",
        "no document gives it: the tip end front-view corner radius 0.15 in (read off the picture) and the hub-end corner radius 0.08 in (guess); the plan outline of both ends and the inside fillet where the stem meets the arm is the traced catalog drawing (the traced plan starts 0.0149 in from the hub end, shifted to 0)",
        "no document gives it: the stem is a round shank 0.94 in diameter (the catalog plan drawing shows the stem about 0.94 wide; the picture's round boss behind the bar reads about 0.8 in), back edge flush with the bar's hub end, ending 0.05 in inside the hub block's inner face (about 1.3 in from the door), so the round boss shows behind the bar in the front view like the picture, joined with 0.04 in edge rounding",
        "no document gives it: the hub block (the first 0.95 in) is a solid block from the arm's outer face down to the fillet's start, like the plan drawing; its top and bottom are the same bar height",
        "no document gives it: LN rose edge rounding 0.06 in and the 5/8 in center bore (hidden under the lever)",
        "the person's picture shows a rose about 2.47 in across; the catalog prints LN rose 2 in (p.11). The catalog 2 in is used (person 12/19: the catalog is correct); job option rose_dia=2.47 draws the picture's size",
    ],
)


def _hz(u):
    """v3: no front-view corner rounding at the hub end (RH = 0): the bar keeps its height out to the edge (person 12/20)"""
    """half height of the bar: constant to U_TAPER0, then linear taper to the tip (picture)"""
    t = min(max((u - U_TAPER0) / (U_TAPER1 - U_TAPER0), 0.0), 1.0) if u < U_TAPER1 else 1.0 + (u - U_TAPER1) / (U_TAPER1 - U_TAPER0)
    HZ = (H_HUB + (H_TIP - H_HUB) * t) / 2
    h = HZ
    if u < RH: h = HZ - RH + math.sqrt(max(RH * RH - (RH - u) ** 2, 0.0))
    x = LENGTH - u
    if x < RT: h = min(h, HZ - RT + math.sqrt(max(RT * RT - (RT - x) ** 2, 0.0)))
    return h


def lever_object(m, M=56):
    us = np.concatenate([np.linspace(0, 1.5, 110, endpoint=False), np.linspace(1.5, 4.0, 50, endpoint=False), np.linspace(4.0, LENGTH, 100)])
    th = np.linspace(0, 2 * math.pi, M, endpoint=False)
    def ring(u, vi, vo, hh):
        vc = (vi + vo) / 2; d = max((vo - vi) / 2, 0.004); out = []
        for q in th:
            cq, sq = math.cos(q), math.sin(q)
            ca = abs(cq) ** (2 / EXP) * (1 if cq >= 0 else -1); sb = abs(sq) ** (2 / EXP) * (1 if sq >= 0 else -1)
            out.append((R0 - u, -(vc + d * ca), ZC + max(hh, 0.004) * sb))
        return out
    bm = bmesh.new(); V = []
    for u in us:
        vi, vo = _vrange(float(u)); V.append([bm.verts.new(p) for p in ring(float(u), vi, vo, _hz(float(u)))])
    for i in range(len(V) - 1):
        for j in range(M):
            bm.faces.new((V[i][j], V[i][(j + 1) % M], V[i + 1][(j + 1) % M], V[i + 1][j]))
    bm.faces.new(V[0][::-1]); bm.faces.new(V[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bm("Lever", bm, m)


def build(job):
    R = dict(LT.ROSES["LN"]); R["dia"] = float(job.get("rose_dia", 2.0))
    pn = job.get("part_number", ""); hand = job.get("hand", "RH")
    m = finish_mat(job.get("finish", "US26D"))
    rose = revolve([(0.3125, 0), (R["dia"] / 2, 0), (R["dia"] / 2, -R["thick"]), (0.3125, -R["thick"])], "Rose", m, 128, 'Y')
    bevel(rose, 0.06, 6, 40)
    tag(rose, "Rose", "1", (0, -1.2, 0), "", pn)
    bar = lever_object(m)
    ve = _VI[0] + 0.05; vs = ve - TAPER_L   # v3: the round shank tapers (cone) down to the bar's half height before it meets the bar, no flat shoulder
    shank = revolve([(0.0005, -R["thick"]), (SH_D / 2, -R["thick"]), (SH_D / 2, -vs), (H_TIP_BLOCK, -ve), (0.0005, -ve)], "shank", m, 128, 'Y')
    if not os.environ.get("LNF_NOSHANK"): boolean(bar, shank, "UNION")
    if not os.environ.get("LNF_NOBEVEL"): bevel(bar, float(os.environ.get("LNF_BW", 0.04)), 4, float(os.environ.get("LNF_BA", 30)))
    bar.data.materials.clear(); bar.data.materials.append(m)
    for p in bar.data.polygons:
        p.material_index = 0; p.use_smooth = True
    tag(bar, "Lever (F)", "2", (0, -2.5, 0), "lever", pn)
    LL = dict(length=LENGTH, proj=PROJ, tip=TIP, source=SPEC["source"], estimates=list(SPEC["estimates"]))
    man = LT._finish(job, LL, R, rose, bar, pn, hand, "F")
    man["family"] = "lever_sargent_lnf_v03"
    where = CAT + " p.11 (F lever plan: length, projection, tip from the door face)"
    man["values"] = [
        {"key": "length", "label": "Lever length", "unit": "in", "required": True, "value": LENGTH, "from": "document", "where": where},
        {"key": "proj", "label": "Projection from door", "unit": "in", "required": True, "value": PROJ, "from": "document", "where": where},
        {"key": "tip", "label": "Tip from door face", "unit": "in", "required": True, "value": TIP, "from": "document", "where": where},
        {"key": "rose_dia", "label": "LN rose diameter", "unit": "in", "required": True, "value": R["dia"], "from": "document", "where": CAT + " p.11 (LN rose 2 x 5/16)"},
        {"key": "rose_thick", "label": "LN rose thickness", "unit": "in", "required": True, "value": R["thick"], "from": "document", "where": CAT + " p.11 (LN rose 2 x 5/16)"},
    ]
    return man
