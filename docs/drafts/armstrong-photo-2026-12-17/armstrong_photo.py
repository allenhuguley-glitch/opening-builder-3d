"""Corbin Russwin ML2000 Armstrong outside lever from the person's reference photo (12/17).
lever-creator skill, extrude + union + remesh method (flat, blocky grip like the Sargent L and P).
Shape (photo): one flat-topped bar, deeper (front to back) than tall, rounded front and back edges, tapering to the
tip; the bar turns a crisp corner with a rounded outer edge into the neck, and the neck flares into the rose.
Sizes: catalog 45300 p.ML2000.30: overall length 4-1/2 (back of the neck to the tip), projection 2-5/8 from the door
face, A rose 2-1/4.
ESTIMATES (the photo gives shape only): bar height 0.48 -> 0.38 and depth 0.74 -> 0.50 (elbow -> tip), outer corner
radius 0.30, edge round 0.17, neck flare radius 0.55 at the rose, bar centred on the hub, rose thickness 0.36.
LH: points -X. Door face Y=0, trim toward -Y, hub x=z=0."""
import bpy, bmesh, math
BUILDER = "/Users/allenhuguley/Documents/Claude Master/Projects/Sargent Lever Builder/"
exec(open(BUILDER + "trim_parts.py").read())
L, PROJ = 4.5, 2.625
H0, H1 = 0.48, 0.38
D0, D1 = 0.74, 0.50
NW = D0                      # neck width along the lever = bar depth at the elbow
RC = 0.30; RI = 0.10         # outer corner radius, inner corner fillet
EDGE = 0.17; FLARE = H0 / 2; FLARE_X = NW / 2; V0 = 0.25
XB = NW / 2                  # back of the neck (+X); tip at XB - L
XT = XB - L

def depth(x):                # bar depth at x (blade), elbow -> tip
    f = max(0.0, min(1.0, (-NW / 2 - x) / (-NW / 2 - XT)))
    return D0 + (D1 - D0) * f

def height(x):
    f = max(0.0, min(1.0, (-NW / 2 - x) / (-NW / 2 - XT)))
    return H0 + (H1 - H0) * f

def plan():
    TR = 0.15                                                # tip corner radius in plan
    p = [(XB, V0), (XB, PROJ - RC)]
    for i in range(1, 16):                                   # outer corner
        a = math.pi / 2 * i / 16
        p.append((XB - RC + RC * math.cos(a), PROJ - RC + RC * math.sin(a)))
    n = 80
    for i in range(n + 1):                                   # front face to the tip corner
        p.append((XB - RC + (XT + TR - (XB - RC)) * i / n, PROJ))
    for i in range(1, 10):                                   # front tip corner
        a = math.pi / 2 + math.pi / 2 * i / 10
        p.append((XT + TR + TR * math.cos(a), PROJ - TR + TR * math.sin(a)))
    vb = PROJ - depth(XT)
    for i in range(0, 10):                                   # back tip corner
        a = math.pi + math.pi / 2 * i / 10
        p.append((XT + TR + TR * math.cos(a), vb + TR + TR * math.sin(a)))
    for i in range(n + 1):                                   # back face, tip -> inner fillet
        x = XT + TR + (-NW / 2 - RI - (XT + TR)) * i / n
        p.append((x, PROJ - depth(x)))
    cx, cy = -NW / 2 - RI, PROJ - D0 - RI                    # inner fillet (concave)
    for i in range(1, 12):
        a = math.pi / 2 - math.pi / 2 * i / 12
        p.append((cx + RI * math.cos(a), cy + RI * math.sin(a)))
    p.append((-NW / 2, V0))
    return p

def bar(m):
    pts = plan(); bm = bmesh.new()
    lo = [bm.verts.new((x * IN, -v * IN, -height(x) / 2 * IN)) for x, v in pts]
    hi = [bm.verts.new((x * IN, -v * IN, height(x) / 2 * IN)) for x, v in pts]
    bm.faces.new(hi); bm.faces.new(lo[::-1]); n = len(pts)
    for i in range(n):
        j = (i + 1) % n; bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = _obj("bar", bm, [m])
    md = ob.modifiers.new("bv", "BEVEL"); md.width = EDGE * IN; md.segments = 10
    md.limit_method = "ANGLE"; md.angle_limit = math.radians(50); md.use_clamp_overlap = False; _apply(ob, md)
    return ob

def flare(m):
    """Revolved neck foot: FLARE radius at the rose, easing into the bar."""
    bm = bmesh.new(); seg = 128; prof = []
    for i in range(21):
        t = i / 20; v = V0 + 0.70 * t
        e = 1 - math.sin(t * math.pi / 2)                    # concave fillet profile
        rx = (NW / 2 - 0.02) + (FLARE_X - NW / 2 + 0.02) * e # oval foot, wide like the bar depth
        rz = (H0 / 2 - 0.02) + (FLARE - H0 / 2 + 0.02) * e
        prof.append((v, rx, rz))
    rings = [[bm.verts.new((rx * math.cos(a) * IN, -v * IN, rz * math.sin(a) * IN)) for a in [2 * math.pi * k / seg for k in range(seg)]] for v, rx, rz in prof]
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(seg): bm.faces.new((r0[k], r0[(k + 1) % seg], r1[(k + 1) % seg], r1[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _obj("flare", bm, [m])

def build(m):
    b = bar(m); f = flare(m)
    for o in (b, f):
        md = o.modifiers.new("tr", "TRIANGULATE"); md.quad_method = "BEAUTY"; _apply(o, md)
    md = b.modifiers.new("u", "BOOLEAN"); md.operation = "UNION"; md.solver = "EXACT"; md.object = f; _apply(b, md)
    bpy.data.objects.remove(f); b.name = "Armstrong Lever"
    md = b.modifiers.new("r", "REMESH"); md.mode = "VOXEL"; md.voxel_size = 0.005 * IN; _apply(b, md)
    md = b.modifiers.new("s", "SMOOTH"); md.factor = 0.5; md.iterations = 6; _apply(b, md)
    vg = b.vertex_groups.new(name="junction")               # where the flare meets the bar
    for v in b.data.vertices:
        y = -v.co.y / IN
        if V0 + 0.05 < y < V0 + 0.90:
            vg.add([v.index], max(0.0, 1 - abs(y - (V0 + 0.45)) / 0.3), "REPLACE")
    md = b.modifiers.new("j", "SMOOTH"); md.factor = 1.0; md.iterations = 30; md.vertex_group = "junction"; _apply(b, md)
    b.data.materials.clear(); b.data.materials.append(m)
    for p in b.data.polygons: p.material_index = 0; p.use_smooth = True
    return b
