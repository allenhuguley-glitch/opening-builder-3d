"""Corbin Russwin ML2000 Armstrong (ASA) outside lever, LH (points -X). lever-creator skill, extrude + shank union +
remesh method (flat blocky grip, like the Sargent L and P).
Sizes: catalog 45300 p.ML2000.30: overall length 4-1/2, projection 2-5/8 from the door face, A rose 2-1/4.
Outline: ASSA ABLOY Design Lab front view (ML2053, A rose, Armstrong), measured 12/16 at the lever plane
(194 px/in): the blade's rounded hub end is centred about 0.6 behind the spindle and 0.45 below it, so the blade
reaches back past the shank, its top edge runs about level with the spindle centre, and the shank's top shows above it.
The catalog line drawing also puts the rounded end behind the projection line.
ESTIMATES (no document gives them): shank dia 0.84, blade depth 0.46 at the hub to 0.30 at the tip, edge round 0.14,
rose thickness 0.36, knuckle centre 0.60 behind / 0.45 below the spindle (Design Lab, perspective camera)."""
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, Matrix
BUILDER = "/Users/allenhuguley/Documents/Claude Master/Projects/Sargent Lever Builder/"
exec(open(BUILDER + "trim_parts.py").read())
L, PROJ, RN = 4.5, 2.625, 0.42
KX, KZ, KR = 0.60, -0.45, 0.45            # rounded hub end: centre (behind the spindle, below it) and radius
XT = -(L - KX - KR)                       # tip x (LH points -X): overall length = L
TOP = (0.0, -0.12)                        # top edge z at the knuckle centre and at the tip
BOT = (-0.90, -0.97)
T0, T1 = 0.46, 0.30; EDGE = 0.14
SHANK_END = PROJ - T0/2              # shank stops at mid-depth of the blade (Design Lab: not seen on the front face)

def outline(n=60):
    pts = []
    for i in range(n + 1):                # top edge, tip -> knuckle
        x = XT + (KX - XT) * i / n; f = (x - XT) / (KX - XT)
        pts.append((x, TOP[1] + (TOP[0] - TOP[1]) * f))
    zt, zb = pts[-1][1], BOT[0]
    zc = (zt + zb) / 2; r = (zt - zb) / 2
    for i in range(1, 48):                # rounded hub end
        a = math.pi / 2 - math.pi * i / 48
        pts.append((KX + r * math.cos(a), zc + r * math.sin(a)))
    for i in range(n + 1):                # bottom edge, knuckle -> tip
        x = KX + (XT - KX) * i / n; f = (x - XT) / (KX - XT)
        pts.append((x, BOT[1] + (BOT[0] - BOT[1]) * f))
    return pts

def blade(m):
    bm = bmesh.new(); pts = outline()
    t = lambda x: T1 + (T0 - T1) * max(0.0, min(1.0, (x - XT) / (0.0 - XT)))
    fr = [bm.verts.new((x * IN, -PROJ * IN, z * IN)) for x, z in pts]
    bk = [bm.verts.new((x * IN, -(PROJ - t(x)) * IN, z * IN)) for x, z in pts]
    bm.faces.new(fr); bm.faces.new(bk[::-1]); n = len(pts)
    for i in range(n):
        j = (i + 1) % n; bm.faces.new((fr[j], fr[i], bk[i], bk[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = _obj("blade", bm, [m])
    md = ob.modifiers.new("bv", "BEVEL"); md.width = EDGE * IN; md.segments = 8; md.limit_method = "ANGLE"; md.angle_limit = math.radians(60)
    _apply(ob, md); return ob

def shank(m):
    ob = _obj("shank", _cyl(RN, -0.28, -SHANK_END, 0, 128), [m])   # ends inside the blade: hidden from the front
    md = ob.modifiers.new("bv", "BEVEL"); md.width = EDGE * IN; md.segments = 8; md.limit_method = "ANGLE"; _apply(ob, md)
    return ob

def build(m):
    b = blade(m); s = shank(m)
    for o in (b, s):
        md = o.modifiers.new("tr", "TRIANGULATE"); md.quad_method = "BEAUTY"; _apply(o, md)
    md = b.modifiers.new("u", "BOOLEAN"); md.operation = "UNION"; md.solver = "EXACT"; md.object = s; _apply(b, md)
    bpy.data.objects.remove(s); b.name = "Armstrong Lever"
    md = b.modifiers.new("r", "REMESH"); md.mode = "VOXEL"; md.voxel_size = 0.005 * IN; _apply(b, md)
    md = b.modifiers.new("s", "SMOOTH"); md.factor = 0.5; md.iterations = 6; _apply(b, md)
    vg = b.vertex_groups.new(name="junction")             # only where the shank meets the blade
    for v in b.data.vertices:
        x, y, z = v.co.x / IN, -v.co.y / IN, v.co.z / IN
        d = abs(math.hypot(x, z) - RN)
        if d < 0.12 and y > PROJ - T0 - 0.12:
            vg.add([v.index], (1 - d / 0.12) ** 2, "REPLACE")
    md = b.modifiers.new("j", "SMOOTH"); md.factor = 1.0; md.iterations = 40; md.vertex_group = "junction"; _apply(b, md)
    b.data.materials.clear(); b.data.materials.append(m)
    for p in b.data.polygons: p.material_index = 0; p.use_smooth = True
    return b
