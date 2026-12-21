"""Sargent E lever on the LN rose (LNE), v02: built with the approved LNA v07 / LNB v03 / LNL v07 / LNP v02 method (analytic shape, swept rounded flat section, round shank).

  plan (depth, ends, stem): SARGENT 7800/8200 catalog 90115 (AADSS1004639 / MDI 1004639) p.11, E lever plan drawing: length 4-1/2, projection 2-1/2 (outer face),
      tip / arm inner face 2 from the door (the arm is a straight bar 1/2 deep along its whole length), stem about 0.94 wide (hub end 0.465 read off the drawing).
      The plan drawing's two rounded ends (hub-end outer corner, tip end) are read from the traced drawing (scripts/trace-p11-levers.py,
      data/sargent_std_levers_p11.json); only the printed 4-1/2, 2-1/2 and 2 are exact.
  elevation (height): the person's straight-on picture of the E lever (12/20/2026, cut-out, 754 x 371 px), scaled so the lever is the catalog's 4.5 in long
      (tip to hub end = 636 px, 141.3 px/in). The bar is a constant 131 px (0.93 in) tall; its hub end is a rounded rectangle corner (radius about 0.3).
Door face = plane Y=0, trim projects toward -Y; rose and shank concentric at x=0, z=0; u runs from the hub end (0) to the tip (4.5);
world x = R0 - u, so an RH lever points toward -X.
Job: {"family": "lever_sargent_lne_v02", "lever": "E", "rose": "LN", "hand": "RH", "part_number": "LNE 26D (trim)", "finish": "US26D",
      "name": "Sargent_LNE_Lever_RH_v02"}   (job option rose_dia=2.6 draws the rose at the person's picture size)
"""
import json, math, os
import numpy as np, bmesh
from obm_core import finish_mat, revolve, bevel, boolean, tag, obj_from_bm
from families import lever_trim as LT
from families import lever_sargent_lna as OLD

CAT = OLD.CAT
R0 = 0.47                    # stem about 0.94 wide (catalog p.11 E plan drawing: stem edges -0.01 and 0.94, axis 0.465) -> shank radius / axis distance from the hub end
LENGTH = 4.5; PROJ = 2.5; TIP = 2.0
V_IN = TIP                   # arm inner face 2.0 from the door (catalog p.11)
V_OUT = PROJ                 # arm outer face 2.5 from the door
HZ = 0.4636                  # half height of the bar: 131 px at 141.3 px/in = 0.927 in
ZC = 0.0                     # the picture puts the bar center 0.025 in below the rose center; within picture error, 0 used
EXP = float(os.environ.get("LNE_EXP", 4.0))   # cross-section roundness (superellipse exponent); no document gives it
RH = 0.30                    # front-view corner radius at the hub end (read from the picture)
RT = 0.12                    # front-view corner radius at the tip end (guess, picture shows small rounding)

_data = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "sargent_std_levers_p11.json")))["levers"]["E"]
_OUT = np.array(_data["outline"], float)
_DU = LENGTH - float(_OUT[:, 0].max())       # traced tip is 0.012 short of the printed 4.5: ends shifted to the printed length


def _cross(u):
    """sorted v where the traced plan outline crosses the vertical line at u"""
    o = _OUT; n = len(o); out = []
    for i in range(n):
        a = o[i]; b = o[(i + 1) % n]
        if (a[0] - u) * (b[0] - u) < 0:
            out.append(float(a[1] + (u - a[0]) / (b[0] - a[0]) * (b[1] - a[1])))
    return sorted(out)


def _vin_hub(u):
    """hub end: the arm's inner face drops toward the shank over the last 0.4 in so the end is a rounded block that wraps the round shank, not a thin fin (shape guess)"""
    return V_IN - 0.30 * max(0.0, 1 - u / 0.4) ** 2


def _vrange(u):
    """(v_inner, v_outer) of the arm at u from the traced plan drawing: outer corner at the hub end, rounded tip end; flat 2.0..2.5 between"""
    if 0.45 <= u <= 4.1: return V_IN, V_OUT
    if u < 0.03:                                      # the trace has no usable crossing right at the end: close the end with a thin edge
        vo = _vrange(0.03)[1]; return _vin_hub(u), V_IN + 0.05 + (vo - V_IN - 0.05) * (u / 0.03)
    uu = u if u < 2.0 else u - _DU
    uu = min(max(uu, 0.004), _OUT[:, 0].max() - 0.004)
    c = [v for v in _cross(uu) if v > 1.9]
    if not c: return V_IN, V_OUT
    if len(c) < 2 and u > 2.0: return V_IN, V_OUT
    if u < 0.45: return _vin_hub(u), max(c)          # hub end: inner side joins the round shank
    return min(c), max(c)


SPEC = dict(
    source=CAT + " p.11: E lever 4-1/2 long x 2-1/2 projection, arm inner face / tip 2 from the door (straight bar 1/2 deep), stem about 0.94 wide (plan drawing); LN rose 2 dia x 5/16 (p.11); "
           "front heights from the person's straight-on picture of the E lever (12/20/2026), scaled so the lever is the catalog's 4.5 in long",
    estimates=[
        "no document gives it: bar height 0.93 in (131 px at 141.3 px/in; the lever's own 4.5 in length sets the scale), constant along the whole bar; accurate to about 0.02 in. The picture's bar is 0.025 in below the rose center; drawn centered",
        "no document gives it: the hub-end corner radius 0.30 in (front view) and the hub-end outer corner in plan are read off the picture and the traced catalog plan drawing (tip end shape also traced; the traced plan is 0.012 in short of the printed 4.5, ends shifted to the printed length)",
        "no document gives it: the bar's cross-section is a rounded rectangle (superellipse exponent 4), 1/2 deep (catalog plan) by 0.93 tall; the pictures show flat faces with rounded edges",
        "no document gives it: the tip end is a flat end face with 0.12 in edge rounding (front view); its plan outline is the traced catalog drawing",
        "no document gives it: the stem is a round shank 0.94 in diameter (the catalog prints the stem about 0.94 wide; the bar is 0.93 tall, which agrees), back edge flush with the bar's hub end, joined with 0.04 in edge rounding; the plan drawing's concave fillet (about 0.3 in) where the stem meets the arm is not drawn",
        "no document gives it: LN rose edge rounding 0.06 in and the 5/8 in center bore (hidden under the lever)",
        "the person's picture shows a rose about 2.6 in across; the catalog prints LN rose 2 in (p.11). The catalog 2 in is used (person 12/19: the catalog is correct); job option rose_dia=2.6 draws the picture's size",
    ],
)


def _hz(u):
    h = HZ
    if u < RH: h = HZ - RH + math.sqrt(max(RH * RH - (RH - u) ** 2, 0.0))
    x = LENGTH - u
    if x < RT: h = min(h, HZ - RT + math.sqrt(max(RT * RT - (RT - x) ** 2, 0.0)))
    return h


def lever_object(m, M=56):
    us = np.concatenate([np.linspace(0, 0.45, 60, endpoint=False), np.linspace(0.45, 4.05, 80, endpoint=False), np.linspace(4.05, LENGTH, 90)])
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
    shank = revolve([(0.0005, -R["thick"]), (R0, -R["thick"]), (R0, -(V_IN + 0.10)), (0.0005, -(V_IN + 0.10))], "shank", m, 128, 'Y')
    if not os.environ.get("LNE_NOSHANK"): boolean(bar, shank, "UNION")
    if not os.environ.get("LNE_NOBEVEL"): bevel(bar, float(os.environ.get("LNE_BW", 0.04)), 4, float(os.environ.get("LNE_BA", 30)))
    bar.data.materials.clear(); bar.data.materials.append(m)
    for p in bar.data.polygons:
        p.material_index = 0; p.use_smooth = True
    tag(bar, "Lever (E)", "2", (0, -2.5, 0), "lever", pn)
    LL = dict(length=LENGTH, proj=PROJ, tip=TIP, source=SPEC["source"], estimates=list(SPEC["estimates"]))
    man = LT._finish(job, LL, R, rose, bar, pn, hand, "E")
    man["family"] = "lever_sargent_lne_v02"
    where = CAT + " p.11 (E lever plan: length, projection, tip from the door face)"
    man["values"] = [
        {"key": "length", "label": "Lever length", "unit": "in", "required": True, "value": LENGTH, "from": "document", "where": where},
        {"key": "proj", "label": "Projection from door", "unit": "in", "required": True, "value": PROJ, "from": "document", "where": where},
        {"key": "tip", "label": "Tip from door face", "unit": "in", "required": True, "value": TIP, "from": "document", "where": where},
        {"key": "rose_dia", "label": "LN rose diameter", "unit": "in", "required": True, "value": R["dia"], "from": "document", "where": CAT + " p.11 (LN rose 2 x 5/16)"},
        {"key": "rose_thick", "label": "LN rose thickness", "unit": "in", "required": True, "value": R["thick"], "from": "document", "where": CAT + " p.11 (LN rose 2 x 5/16)"},
    ]
    return man
