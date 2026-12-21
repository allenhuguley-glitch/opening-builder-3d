"""Sargent J lever on the LN rose (LNJ), v02: ONE continuous round bar, built with the LNA v07 method (person approved the preview 12/20/2026).

Shape = an analytic centerline swept with a round cross-section: round shank, quarter bend, straight arm, quarter bend, return leg toward the door.
  plan (length, projection, return): SARGENT 7800/8200 catalog 90115 (AADSS1004639 / MDI 1004639) p.11, J lever plan drawing: length 5-1/4 (back edge of the shank to the tip),
      projection 2-13/16 (outer face of the arm), return tip 5/16 from the door face. Only those printed numbers are exact.
  bar diameter: the person's straight-on picture of the J lever (12/20/2026, 1087 x 483 px, 176 px/in from the lever's own 5-1/4 in length): the bar is 144 px = 0.82 in, constant,
      centered on the rose center; the return leg seen end-on is a 0.82 circle and the shank is the same bar (no collar ring, no recess).
  The 6 angled pictures confirmed the 3D shape (camera angles fitted by silhouette overlap, 87-93 percent).
Door face = plane Y=0, trim projects toward -Y; rose and shank concentric at x=0, z=0; u runs from the shank back edge (0) to the tip (5.25); world x = R0 - u, so an RH lever points toward -X.
Job: {"family": "lever_sargent_lnj_v02", "lever": "J", "rose": "LN", "hand": "RH", "part_number": "LNJ 26D (trim)", "finish": "US26D", "name": "Sargent_LNJ_Lever_RH_v02"}
"""
import math
import numpy as np, bmesh
from obm_core import finish_mat, revolve, bevel, tag, obj_from_bm
from families import lever_trim as LT
from families import lever_sargent_lna as OLD

CAT = OLD.CAT
LENGTH = 5.25; PROJ = 2.8125; TIP = 0.3125      # catalog p.11 J
D = 0.82; RT = D / 2         # bar diameter from the straight-on picture
R0 = RT                      # shank radius = bar radius (axis RT from the back edge)
V_ARM = PROJ - RT            # arm centerline from the door
U_RET = LENGTH - RT          # return-leg centerline from the shank back edge
R1 = 0.85                    # centerline bend radius, hub end (guess)
R2 = 0.70                    # centerline bend radius, tip end (guess)
END_ROUND = 0.25             # tip end edge rounding (guess)
V_START = 0.12               # shank starts inside the rose (rose face is at 0.3125)

SPEC = dict(
    source=CAT + " p.11: J lever 5-1/4 long x 2-13/16 projection, return tip 5/16 from the door (plan drawing); LN rose 2 dia x 5/16 (p.11); "
           "bar diameter from the person's straight-on picture of the J lever (12/20/2026), scaled so the lever is the catalog's 5-1/4 in long",
    estimates=[
        "no document gives it: bar diameter 0.82 in, constant, read on the person's straight-on picture (144 px at 176 px/in; the lever's own 5-1/4 in length sets the scale; accurate to about 0.02 in). The bar is centered on the rose center",
        "no document gives it: the catalog plan trace reads the stem about 0.70 wide and the return leg about 1.0 wide; the picture's 0.82 round bar is used for the whole lever (numbers printed on p.11 are exact, the rest is the picture)",
        "no document gives it: centerline bend radius 0.85 in at the hub end and 0.70 in at the tip end, tuned by eye against the person's 6 angled pictures (the traced plan outline suggests about 0.6 to 0.9)",
        "no document gives it: the return-leg end is a flat face with 0.25 in edge rounding; the shank is the same round bar (no collar ring)",
        "no document gives it: LN rose edge rounding 0.06 in",
        "the person's pictures show a rose about 2.67 in across; the catalog prints LN rose 2 in (p.11). The catalog 2 in is used (person 12/19: the catalog is correct); job option rose_dia=2.67 draws the pictures' size",
    ],
)


def _centerline():
    P = []; v1 = V_ARM - R1
    P += [(R0, v, 0.0, 1.0) for v in np.linspace(V_START, v1, 40, endpoint=False)]
    P += [(R0 + R1 * (1 - math.cos(q)), v1 + R1 * math.sin(q), math.sin(q), math.cos(q)) for q in np.linspace(0, math.pi / 2, 60, endpoint=False)]
    P += [(u, V_ARM, 1.0, 0.0) for u in np.linspace(R0 + R1, U_RET - R2, 200, endpoint=False)]
    P += [(U_RET - R2 + R2 * math.sin(q), V_ARM - R2 + R2 * math.cos(q), math.cos(q), -math.sin(q)) for q in np.linspace(0, math.pi / 2, 60, endpoint=False)]
    P += [(U_RET, v, 0.0, -1.0) for v in np.linspace(V_ARM - R2, TIP, 120)]
    return np.array(P)


def lever_object(m, M=48):
    C = _centerline(); n = len(C); Cs = C[:, :2]; Tn = C[:, 2:]; N = np.stack([-Tn[:, 1], Tn[:, 0]], 1)
    seg = np.hypot(*np.diff(Cs, axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)]); total = cum[-1]
    th = np.linspace(0, 2 * math.pi, M, endpoint=False); rings = []
    for i in range(n):
        s_end = total - cum[i]
        r = RT if s_end >= END_ROUND else (RT - END_ROUND) + END_ROUND * math.sqrt(max(1 - (1 - s_end / END_ROUND) ** 2, 0.0))
        rings.append([(R0 - (Cs[i, 0] + N[i, 0] * r * math.cos(q)), -(Cs[i, 1] + N[i, 1] * r * math.cos(q)), r * math.sin(q)) for q in th])
    bm = bmesh.new(); V = [[bm.verts.new(p) for p in rg] for rg in rings]
    for i in range(n - 1):
        for j in range(M):
            bm.faces.new((V[i][j], V[i][(j + 1) % M], V[i + 1][(j + 1) % M], V[i + 1][j]))
    bm.faces.new(V[0][::-1]); bm.faces.new(V[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bm("Lever", bm, m)


def build(job):
    R = dict(LT.ROSES["LN"]); R["dia"] = float(job.get("rose_dia", 2.0))
    pn = job.get("part_number", ""); hand = job.get("hand", "RH")
    m = finish_mat(job.get("finish", "US26D"))
    rose = revolve([(0.0005, 0), (R["dia"] / 2, 0), (R["dia"] / 2, -R["thick"]), (0.0005, -R["thick"])], "Rose", m, 128, 'Y')
    bevel(rose, 0.06, 6, 40)
    tag(rose, "Rose", "1", (0, -1.2, 0), "", pn)
    bar = lever_object(m)
    bar.data.materials.clear(); bar.data.materials.append(m)
    for p in bar.data.polygons:
        p.material_index = 0; p.use_smooth = True
    tag(bar, "Lever (J)", "2", (0, -2.5, 0), "lever", pn)
    LL = dict(length=LENGTH, proj=PROJ, tip=TIP, source=SPEC["source"], estimates=list(SPEC["estimates"]))
    man = LT._finish(job, LL, R, rose, bar, pn, hand, "J")
    man["family"] = "lever_sargent_lnj_v02"
    where = CAT + " p.11 (J lever plan: length, projection, tip from the door face)"
    man["values"] = [
        {"key": "length", "label": "Lever length", "unit": "in", "required": True, "value": LENGTH, "from": "document", "where": where},
        {"key": "proj", "label": "Projection from door", "unit": "in", "required": True, "value": PROJ, "from": "document", "where": where},
        {"key": "tip", "label": "Tip from door face", "unit": "in", "required": True, "value": TIP, "from": "document", "where": where},
        {"key": "rose_dia", "label": "LN rose diameter", "unit": "in", "required": True, "value": R["dia"], "from": "document", "where": CAT + " p.11 (LN rose 2 x 5/16)"},
        {"key": "rose_thick", "label": "LN rose thickness", "unit": "in", "required": True, "value": R["thick"], "from": "document", "where": CAT + " p.11 (LN rose 2 x 5/16)"},
    ]
    return man
