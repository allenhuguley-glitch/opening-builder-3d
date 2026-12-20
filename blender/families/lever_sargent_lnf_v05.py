"""Sargent F lever on the LN rose (LNF), v05: ONE-PIECE body, rebuilt from scratch from the person's 7 new, higher-resolution pictures (12/20/2026).
The lever is one flat plate bent in an L: stem and arm are not two parts joined. It is modeled as a single signed-distance body (plan outline x height x edge radius),
meshed once with marching cubes (needs numpy and scikit-image besides bpy), so the top and bottom faces run around the corner as one surface.

  plan (depth, ends): SARGENT 7800/8200 catalog 90115 (AADSS1004639 / MDI 1004639) p.11, F lever plan drawing: length 4-1/2, projection 2-3/4 (outer face),
      tip / arm inner face 1-15/16 from the door (straight bar 13/16 deep). Only those printed numbers are exact.
  stem width 0.85 across: measured on the person's straight-on picture (the dark disc where the shank meets the arm fits a 0.85 circle at 176 px/in); the catalog plan trace reads about 0.94.
  elevation (height): the person's straight-on picture of the F lever (scaled so the lever is the catalog's 4.5 in long): 0.467 from the hub end to 1.75 in, then a straight taper to 0.327 at 4.28 in.
  rose: plain disc, LN 2 x 5/16 (catalog p.11), no recess (the person's pictures show the shank flush on the rose).
Door face = plane Y=0, trim projects toward -Y; rose and shank concentric at x=0, z=0; the arm points toward -X (RH).
Job: {"family": "lever_sargent_lnf_v05", "lever": "F", "rose": "LN", "hand": "RH", "part_number": "LNF 26D (trim)", "finish": "US26D", "name": "Sargent_LNF_Lever_RH_v05"}
"""
import math, os
import numpy as np, bmesh
from obm_core import finish_mat, revolve, tag, obj_from_bm
from families import lever_trim as LT
from families import lever_sargent_lna as OLD

CAT = OLD.CAT
LENGTH = 4.5; PROJ = 2.75; TIP = 1.9375
V_IN = TIP; V_OUT = PROJ     # arm inner and outer face, inches from the door
SH_W = 0.85                  # stem / shank width across (measured on the straight-on picture)
HW = SH_W / 2                # the shank axis is HW from the hub end
H_HUB = 0.467; H_TIP = 0.327; U_TAPER0 = 1.75; U_TAPER1 = 4.28     # bar height (picture, 177.6 px/in)
HB = 0.65                    # stem height at the rose face (preview the person approved 12/20; guess)
R_EDGE = 0.07                # edge radius all round (guess)
R_CORNER = 0.10              # plan radius of the hub-end outer corner and the tip corners (guess; pictures show tight corners)
R_FILLET = 0.15              # plan radius of the inside corner where the stem meets the arm (guess)
ROUND_POW = 0.6              # how long the base stays fully round: radius = R_EDGE + (h - R_EDGE) * (1 - t) ** ROUND_POW, t = 0 at the rose and 1 where the stem reaches the arm
GRID = float(os.environ.get("LNF_GRID", 0.014))   # marching-cubes cell, inches

SPEC = dict(
    source=CAT + " p.11: F lever 4-1/2 long x 2-3/4 projection, arm inner face / tip 1-15/16 from the door (straight bar 13/16 deep); LN rose 2 dia x 5/16 (p.11); "
           "stem width and front heights from the person's straight-on picture of the F lever (12/20/2026), scaled so the lever is the catalog's 4.5 in long",
    estimates=[
        "no document gives it: bar height 0.467 in from the hub end to 1.75 in, then a straight taper to 0.327 in at 4.28 in from the hub end (read on columns of the picture at 177.6 px/in, the lever's own 4.5 in length sets the scale; accurate to about 0.02 in). The bar is centered on the rose center",
        "no document gives it: the stem (shank) is 0.85 in wide, measured on the straight-on picture (the dark disc where it meets the arm fits a 0.85 in circle); the catalog plan drawing trace reads about 0.94",
        "no document gives it: the stem is one piece with the arm, its height tapering evenly from 0.65 in at the rose face to the arm's 0.467 in where it reaches the arm's inner face; the edges are fully round at the rose and 0.07 in radius at the arm (the person approved this shape on a preview 12/20; the 0.65 and the radii are guesses)",
        "no document gives it: edge radius 0.07 in all round, hub-end outer corner and tip corner radius 0.10 in, inside corner fillet radius 0.15 in (read from the angled pictures, which show tight corners and a flat blunt tip)",
        "no document gives it: the body is meshed from a signed-distance field at 0.014 in cells (marching cubes); the surface is within one cell of the exact shape",
        "no document gives it: LN rose is a plain disc with no recess and edge rounding 0.06 in (the person's pictures show the shank flush on the rose)",
        "the person's picture shows a rose about 2.5 in across; the catalog prints LN rose 2 in (p.11). The catalog 2 in is used (person 12/19: the catalog is correct); job option rose_dia=2.5 draws the picture's size",
    ],
)


def _rbox(x, v, x0, x1, v0, v1, r):
    cx, cv = (x0 + x1) / 2, (v0 + v1) / 2; hx, hv = (x1 - x0) / 2 - r, (v1 - v0) / 2 - r
    qx = np.abs(x - cx) - hx; qv = np.abs(v - cv) - hv
    return np.hypot(np.maximum(qx, 0), np.maximum(qv, 0)) + np.minimum(np.maximum(qx, qv), 0) - r


def _field(X, V, Z):
    """signed distance (inches, negative inside) of the one-piece lever: plan L x height x edge radius"""
    rose_v = LT.ROSES["LN"]["thick"]
    d_stem = _rbox(X, V, -HW, HW, rose_v - 0.2, V_OUT - 0.4, 0.001)       # runs into the rose and ends inside the arm
    d_arm = _rbox(X, V, -(LENGTH - HW), HW, V_IN, V_OUT, R_CORNER)
    d2 = np.minimum(d_stem, d_arm)
    # inside-corner fillet where the stem meets the arm's door side (a plain union with the stem and arm, so no hairline)
    cx, cv = -HW - R_FILLET, V_IN - R_FILLET
    fq = np.maximum(np.abs(X - (-HW - R_FILLET / 2)) - R_FILLET / 2, np.abs(V - (V_IN - R_FILLET / 2)) - R_FILLET / 2)
    d2 = np.minimum(d2, np.maximum(fq, -(np.hypot(X - cx, V - cv) - R_FILLET)))
    u = HW - X                                                              # distance from the hub end
    ha = np.where(u < U_TAPER0, H_HUB / 2, np.where(u < U_TAPER1, (H_HUB + (H_TIP - H_HUB) * (u - U_TAPER0) / (U_TAPER1 - U_TAPER0)) / 2,
                                                      (H_TIP + (H_TIP - H_HUB) * (u - U_TAPER1) / (U_TAPER1 - U_TAPER0)) / 2))
    t = np.clip((V - rose_v) / (V_IN - rose_v), 0, 1)
    hs = H_HUB / 2 + (HB / 2 - H_HUB / 2) * (1 - t)                         # stem half height: even taper from the rose to the arm
    wgt = np.where(V < V_IN, np.clip(1 - (np.abs(X) - HW) / R_FILLET, 0, 1), 0.0)   # the stem's own height and rounding: full between its side walls, fading to the arm's across the inside-corner fillet
    h = ha + np.maximum(hs - ha, 0) * wgt
    r = np.maximum(np.minimum(R_EDGE + (hs - R_EDGE) * ((1 - t) * wgt) ** ROUND_POW, h), R_EDGE)
    qx = d2 + r; qz = np.abs(Z) - h + r                                     # rounded extrusion
    return np.minimum(np.maximum(qx, qz), 0) + np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) - r


def lever_object(m):
    from skimage import measure
    g = GRID; rose_v = LT.ROSES["LN"]["thick"]
    xs = np.arange(-LENGTH + HW - 0.2, HW + 0.2, g); vs = np.arange(rose_v - 0.3, V_OUT + 0.2, g); zs = np.arange(-0.5, 0.5 + g, g)
    X, V, Z = np.meshgrid(xs, vs, zs, indexing="ij")
    d = _field(X, V, Z)
    verts, faces, _, _ = measure.marching_cubes(d, 0.0, spacing=(g, g, g))
    verts = verts + np.array([xs[0], vs[0], zs[0]])
    bm = bmesh.new()
    bv = [bm.verts.new((float(p[0]), -float(p[1]), float(p[2]))) for p in verts]     # door-face plane is Y=0, trim toward -Y
    for f in faces:
        bm.faces.new((bv[f[2]], bv[f[1]], bv[f[0]]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bm("Lever", bm, m)


def build(job):
    R = dict(LT.ROSES["LN"]); R["dia"] = float(job.get("rose_dia", 2.0))
    pn = job.get("part_number", ""); hand = job.get("hand", "RH")
    m = finish_mat(job.get("finish", "US26D"))
    rose = revolve([(0.0005, 0), (R["dia"] / 2, 0), (R["dia"] / 2, -R["thick"]), (0.0005, -R["thick"])], "Rose", m, 128, 'Y')
    from obm_core import bevel
    bevel(rose, 0.06, 6, 40)
    tag(rose, "Rose", "1", (0, -1.2, 0), "", pn)
    bar = lever_object(m)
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
