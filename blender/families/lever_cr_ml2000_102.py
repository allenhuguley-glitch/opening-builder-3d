"""Corbin Russwin ML2000 Muséo lever 102 (Georgia collection) on the T rose, v01 (person approved the render 12/21/2026).

Sizes from documents: ML2000 Series catalog 45300 (ASSA ABLOY AADSS1006326), PDF p.42, Georgia 102: lever 5 long, projection 2-13/32,
rose 2 across; "Lever: Cast, Non-Handed lever". The catalog page has only a small angled picture of the 102 (no dimensioned outline).
Shape: read from the person's Corbin Russwin Design Lab pictures (front, above, below, a close-up of the shank and a straight-on front view,
12/21/2026), built step by step with the person's corrections. Photos and Design Lab pictures confirm the shape only; every shape value
below that is not the printed 5 / 2-13/32 / 2 is labeled "no document gives it".
Layout: door face = plane Y=0, trim projects toward -Y; rose and shank concentric at x=0, z=0; the lever points -X (non-handed: one model).
Parts: Rose (T), Lever (round stem from the rose, halfway out it drops to bar height with a slanted step; flat bar with a squared hub block).
Job: {"family": "lever_cr_ml2000_102", "part_number": "ML2000 Museo lever 102 on rose T", "finish": "US26D", "hand": "NA",
      "name": "CorbinRusswin_ML2000-102_Lever_NA_v01", "screws": false}
"""
import math
import bmesh
from obm_core import finish_mat, revolve, cylinder, boolean, bevel, tag, obj_from_bm
from families import lever_trim as LT

CAT = "Corbin Russwin ML2000 Series Mortise Locksets catalog 45300 (AADSS1006326)"
LENGTH = 5.0            # printed (p.42)
PROJ = 2.40625          # printed 2-13/32 (p.42): outer face of the lever from the door
ROSE_D = 2.0            # printed 2 (p.42), read as the rose diameter
ROSE_T = 0.40           # no document gives it
NECK_D = 0.95           # stem diameter; no document gives it
BAR_H = 0.44            # bar height; no document gives it
BLOCK_H = 0.46          # hub block height (slightly larger than the bar); no document gives it
BAR_D = 0.55            # bar depth (toward the door); no document gives it
BLOCK_D = 1.00          # hub block depth; no document gives it
RC = 0.12               # edge rounding; no document gives it
SLANT = math.radians(30)  # tilt of the step face where the round stem drops to bar height; no document gives it
X1 = NECK_D / 2         # hub end of the lever = stem edge (block centered on the stem axis)
X0 = X1 - LENGTH        # tip: the lever is the printed 5 long overall

SPEC = dict(
    source=CAT + " PDF p.42, Georgia 102: lever 5 long, projection 2-13/32, rose 2 (Cast, non-handed); "
           "shape from the person's Corbin Russwin Design Lab pictures (12/21/2026) of the 102",
    estimates=[
        "no document gives it: the 102's shape is read from the person's Design Lab pictures; the catalog page has only a small angled picture (no outline)",
        "no document gives it: round stem 0.95 across, runs from the rose to the middle of the shank, then drops to bar height with a step face tilted 30 degrees",
        "no document gives it: bar height 0.44 (block 0.46), bar depth 0.55 toward the door, hub block depth 1.0, hub block centered on the stem axis",
        "no document gives it: edge rounding 0.12 on the bar and hub block; 0.1 in blend where the block meets the arm's back face",
        "no document gives it: rose T thickness 0.40 and edge rounding 0.04; the person's pictures show a rose about 2.4 across, the catalog prints 2 (catalog used)",
        "no document gives it: the lever is one piece cast with its stem (parts manual item not read)",
    ],
)


def _smooth(t):
    t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)


def _ring(h, d, yc, r, n=7):
    r = max(0.02, min(r, h / 2 - 0.001, d / 2 - 0.001)); pts = []
    for k, (ys, zs) in enumerate([(1, 1), (-1, 1), (-1, -1), (1, -1)]):
        for j in range(n):
            a = math.radians(90 * k + 90 * j / (n - 1))
            pts.append((yc + ys * (d / 2 - r) + r * math.cos(a), zs * (h / 2 - r) + r * math.sin(a)))
    return pts


def _bar_bmesh():
    def dh(x): return BAR_H + (BLOCK_H - BAR_H) * _smooth((x + 0.5) / 0.5)
    def dd(x): return BAR_D + (BLOCK_D - BAR_D) * _smooth((x - X1 + NECK_D + 0.05) / 0.10)
    N = 6
    st = []
    for i in range(N + 1):
        t = math.radians(90 * i / N); st.append((X0 + RC * (1 - math.cos(t)), RC * (1 - math.sin(t))))
    n_mid = 60
    for i in range(1, n_mid):
        x = X0 + RC + (X1 - X0 - 2 * RC) * i / n_mid; st.append((x, 0.0))
    for i in range(N + 1):
        t = math.radians(90 * i / N); st.append((X1 - RC * (1 - math.sin(t)), RC * (1 - math.cos(t))))
    bm = bmesh.new(); rings = []
    for x, ins in st:
        h = dh(x) - 2 * ins; d = dd(x) - 2 * ins; yo = PROJ - ins
        pts = _ring(h, d, yo - d / 2, max(0.02, RC - ins))
        rings.append([bm.verts.new((x, -py, pz)) for py, pz in pts])
    n = len(rings[0])
    for a, b in zip(rings[:-1], rings[1:]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    return bm


def _step_cutter(sign, m):
    """Everything beyond the tilted step plane (above the bar for sign=+1, below for sign=-1), as a big prism along x."""
    y0 = (ROSE_T + PROJ) / 2; z0 = sign * BLOCK_H / 2
    nv, nz = math.cos(SLANT), sign * math.sin(SLANT)        # plane normal in (outward v, z)
    dv, dz = -nz, nv                                        # along the plane
    P = lambda t, s: (y0 + t * dv + s * nv, z0 + t * dz + s * nz)
    quad = [P(-6, 0), P(6, 0), P(6, 6), P(-6, 6)]
    bm = bmesh.new()
    a = [bm.verts.new((-3, -v, z)) for v, z in quad]; b = [bm.verts.new((3, -v, z)) for v, z in quad]
    bm.faces.new(a[::-1]); bm.faces.new(b)
    for i in range(4):
        j = (i + 1) % 4; bm.faces.new((a[i], a[j], b[j], b[i]))
    return obj_from_bm("cutter", bm, m)


def build(job):
    m = finish_mat(job.get("finish", "US26D"))
    pn = job.get("part_number", "ML2000 Museo lever 102 on rose T")
    R = dict(dia=ROSE_D, thick=ROSE_T, source=CAT + " PDF p.42 (rose 2 across)")
    rose = revolve([(0.0005, 0), (ROSE_D / 2, 0), (ROSE_D / 2, -ROSE_T), (0.0005, -ROSE_T)], "Rose", m, 128, 'Y')
    bevel(rose, 0.04, 4, 40)
    tag(rose, "Rose T", "1", (0, -1.2, 0), "", pn)
    stem = cylinder("Lever", NECK_D / 2, -ROSE_T, -PROJ, m, 96, 'Y')
    for sg in (1, -1):
        boolean(stem, _step_cutter(sg, m), 'DIFFERENCE')
    bar = obj_from_bm("Bar", _bar_bmesh(), m)
    boolean(stem, bar, 'UNION')
    lever = stem
    lever.name = "Lever"; lever.data.name = "Lever"
    for p in lever.data.polygons:
        p.use_smooth = True
    tag(lever, "Lever 102 (Georgia, cast)", "2", (0, -2.5, 0), "lever", pn)
    L = dict(length=LENGTH, proj=PROJ, source=SPEC["source"], estimates=list(SPEC["estimates"]))
    job = dict(job); job["screws"] = False
    man = LT._finish(job, L, R, rose, lever, pn, "NA", "102")
    man["family"] = "lever_cr_ml2000_102"
    where = CAT + " PDF p.42 (Georgia 102)"
    man["values"] = [
        {"key": "length", "label": "Lever length", "unit": "in", "required": True, "value": LENGTH, "from": "document", "where": where},
        {"key": "proj", "label": "Projection from door", "unit": "in", "required": True, "value": PROJ, "from": "document", "where": where},
        {"key": "rose_dia", "label": "Rose diameter", "unit": "in", "required": True, "value": ROSE_D, "from": "document", "where": where},
    ]
    return man
