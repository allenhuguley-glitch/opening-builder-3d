"""Pemko FM_HD1 full mortise continuous geared hinge, clear anodized. Run inside Blender.
Cross section traced from Pemko drawing AADSS1051129 (25/32 wide, 23/32 + 1-7/8 deep).
Hole rows: templates FM83_1100, FM85_STD_HD1, FM95_1100, FM120_STD_HD1. 107 and 119 are the
120 field cut from the bottom. Screw sizes and the trace are estimates. Bearings and FirePins
are not modeled. Built closed; X across the gap, frame -X, door +X, barrel +Y, length Z."""
import bpy, bmesh, os, json, math
from mathutils import Vector, Matrix
root = os.path.expanduser("~/Library/CloudStorage/Dropbox/Claude Master/Opening Builder Models")
ns = {}; exec(open(root + "/_scripts/hinge_lib.py").read(), ns)
IN = 0.0254
prism, obj, boo = ns["_prism"], ns["_obj"], ns["_bool"]
K = 281.6
def P(pts): return [((x-565.5)/K, (357-y)/K) for x, y in pts]
AX = 54.5/K                                   # each gear axis from the center plane

def arcp(cx, cy, r, a0, a1, n):               # image-pixel arc, angles with +y up
    return [(cx + r*math.cos(math.radians(a0+(a1-a0)*i/n)), cy - r*math.sin(math.radians(a0+(a1-a0)*i/n)))
            for i in range(n+1)]

FRAME = P([(491,300),(497,298),(503,300),(506,306),(511,307),(516,301),(522,300),(526,305),(528,311),
    (533,313),(539,309),(545,311),(546,318),(543,322),(548,326),(555,323),(560,327),(560,333),(556,337),
    (558,342),(564,345),(570,350),(569,355),(564,358),(562,363),(562,370),(550,956),(523,956),(523,870),
    (526,860),(531,820),(529,800),(523,765),(522,700),(526,695),(522,690),(523,640),(523,625),(529,590),
    (531,575),(529,545),(523,520),(523,435),(492,435),(492,424),(497,418),(524,418),(524,386),(520,385),
    (520,377)] + arcp(511,357,20,-90,150,14) + [(481,345)])
DOOR = P([(640,300),(634,298),(627,297),(621,300),(618,306),(611,308),(606,303),(600,303),(597,310),
    (596,316),(590,317),(584,314),(579,317),(579,324),(582,328),(575,330),(569,332),(567,339),(573,343),
    (575,350),(571,356),(567,358),(565,363),(567,372),(580,893),(584,912),(594,928),(610,944),(628,954),
    (640,953),(643,942),(638,937),(624,933),(613,925),(606,912),(604,895),(601,870),(598,830),(600,815),
    (605,780),(608,760),(608,665),(605,662),(608,659),(608,620),(600,580),(599,570),(602,545),(608,520),
    (608,386),(611,385),(611,376)] + arcp(620,357,20,-90,-330,14) + [(650,345)])
CAP = P([(455,357),(457,345),(470,255),(485,246),(540,240),(592,240),(646,247),(660,256),(674,345),
    (676,357),(671,367),(660,371),(650,363),(636,362)] + arcp(620,357,17,-18,-342,20) +
    [(648,351),(652,345),(640,292),(634,282),(622,278),(569,278),(565,275),(561,278),(508,278),(497,282),
     (490,292),(479,345),(483,351),(495,352)] + arcp(511,357,17,162,-162,20) + [(481,362),(474,368),(464,371),(458,366)])

def rows(a): return a
R120 = [1.5,4.5,7.5,13.5,25.5,37.5,57.5,62.5,82.5,94.5,106.5,112.5,115.5,118.5]
JOBS = {83: [1.5,4.5,7.5,13.5,25.5,37.5,45.5,57.5,69.5,75.5,78.5,81.5],
        85: [2.5,5.5,8.5,14.5,26.5,38.5,46.5,58.5,70.5,76.5,79.5,82.5],
        95: [1.5,4.5,7.5,13.5,25.5,37.5,57.5,69.5,81.5,87.5,90.5,93.5],
        107: [r for r in R120 if r < 107], 119: [r for r in R120 if r < 119]}

def holes(L, rr):
    """(row from top, inner only?) - first and last four rows of the stock pattern take two screws."""
    base = R120 if L in (107, 119) else rr
    two = set(base[:4] + base[-4:])
    return [(r, r not in two) for r in rr]

def cutters(L, hl, side):
    r0, r1 = 0.19, 0.11; t41 = math.tan(math.radians(41)); dep = (r0-r1)/t41
    prof = [(r0+0.06*t41, -0.06), (r0, 0), (r1, dep), (r1, 0.3)]
    bm = bmesh.new(); n = 32
    end = 956
    inner, outer = ((0.5+0.875), 0.5) if side < 0 else ((0.4375+0.875), 0.4375)
    for row, single in hl:
        for dist in ([inner] if single else [inner, outer]):
            y = (357-end)/K + dist; py = 357 - y*K
            face = ((562 - 12*(py-370)/586) - 565.5)/K if side < 0 else ((567 + 13*(py-372)/521) - 565.5)/K
            z = L/2 - row
            rings = [[bm.verts.new((face + side*d, y + r*math.cos(2*math.pi*i/n), z + r*math.sin(2*math.pi*i/n)))
                      for i in range(n)] for r, d in prof]
            for j in range(len(prof)-1):
                for i in range(n):
                    bm.faces.new((rings[j][i], rings[j][(i+1) % n], rings[j+1][(i+1) % n], rings[j+1][i]))
            bm.faces.new(rings[0]); bm.faces.new(rings[-1])
    return bm

def build(L):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    alum = ns["_mat"]("Clear Anodized", (0.62, 0.63, 0.64), 0.42)
    hl = holes(L, JOBS[L])
    out = {}
    for name, pts, side in (("Frame Leaf", FRAME, -1), ("Door Leaf", DOOR, 1), ("Cap", CAP, 0)):
        o = prism(pts, -L/2, L/2, alum, name)
        if side:
            boo(o, obj("h", cutters(L, hl, side), alum), 'DIFFERENCE')
        bm = bmesh.new(); bm.from_mesh(o.data)
        for e in bm.edges:
            e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0) < math.radians(35)
        for f in bm.faces:
            f.smooth = True; f.material_index = 0
        out[name] = sum(1 for e in bm.edges if not e.is_manifold)
        bm.to_mesh(o.data); bm.free()
    return out

def pose(deg):
    """0 = closed. Cap turns half the door angle about the frame axis; door rolls around it."""
    F = Vector((-AX*IN, 0, 0)); D = Vector((AX*IN, 0, 0))
    th = math.radians(deg); Rh = Matrix.Rotation(th/2, 3, 'Z'); R = Matrix.Rotation(th, 4, 'Z')
    D2 = F + Rh @ (D - F)
    bpy.data.objects["Cap"].matrix_world = Matrix.Translation(F) @ Matrix.Rotation(th/2, 4, 'Z') @ Matrix.Translation(-F)
    bpy.data.objects["Door Leaf"].matrix_world = Matrix.Translation(D2) @ R @ Matrix.Translation(-D)
    bpy.context.view_layer.update()

JS = """// %(name)s. Units: inches. Length = +Y, centered on the origin. Built closed.
// Geared hinge: setAngle turns the cap half the door angle and rolls the door leaf around it.
const PARTS = %(parts)s;
export function createHinge(THREE, opts = {}) {
  const alum = opts.material || new THREE.MeshStandardMaterial({ color: 0xb4b6b8, metalness: 1, roughness: 0.42 });
  const root = new THREE.Group(); root.name = '%(name)s';
  const AX = %(ax)s;
  const door = new THREE.Group(); door.name = 'door'; door.position.x = AX; root.add(door);
  const cap = new THREE.Group(); cap.name = 'cap'; cap.position.x = -AX; root.add(cap);
  const parts = {};
  for (const d of PARTS) {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(d.p, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(d.n, 3));
    const m = new THREE.Mesh(g, alum); m.name = d.name; parts[d.name] = m;
    if (d.name === 'Door Leaf') { m.position.x = -AX; door.add(m); }
    else if (d.name === 'Cap') { m.position.x = AX; cap.add(m); }
    else root.add(m);
  }
  // 0 = closed (as built), 180 = max
  const setAngle = (deg) => {
    const t = Math.min(180, Math.max(0, deg)) * Math.PI / 180;
    cap.rotation.y = t / 2; door.rotation.y = t;
    door.position.set(-AX + 2 * AX * Math.cos(t / 2), 0, -2 * AX * Math.sin(t / 2));
  };
  return { root, door, parts, setAngle, dims: %(dims)s };
}
"""

def export_js(name, L):
    parts = []
    for o in bpy.context.scene.collection.objects:
        if o.type != 'MESH': continue
        me = o.data; me.calc_loop_triangles(); Pt, N = [], []
        for t in me.loop_triangles:
            for vi, n in zip(t.vertices, t.split_normals):
                p = me.vertices[vi].co
                Pt += [round(p.x/IN, 4), round(p.z/IN, 4), round(-p.y/IN, 4)]
                N += [round(n[0], 3), round(n[2], 3), round(-n[1], 3)]
        parts.append({"name": o.name, "p": Pt, "n": N})
    open(f"{root}/{name}.js", "x").write(JS % dict(name=name, ax=round(AX, 4),
        parts=json.dumps(parts, separators=(",", ":")),
        dims=json.dumps(dict(length=L, width=0.781, projection=0.719, leaf=1.875))))

def cam(name, rot, scale, target):
    c = bpy.data.cameras.new(name); c.type = 'ORTHO'; c.ortho_scale = scale*IN
    o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = [math.radians(a) for a in rot]
    o.location = Vector(target)*IN + o.rotation_euler.to_matrix() @ Vector((0, 0, 4.0))
    return o

todo = list(JOBS)
st = bpy.app.driver_namespace; st["status"] = "queued"; st["report"] = {}

def step():
    try:
        if not todo:
            st["status"] = "all done"; return None
        L = todo.pop(0); name = f"Pemko_FM_ContHinge{L}_NA_v01"
        if os.path.exists(f"{root}/{name}.blend") or os.path.exists(f"{root}/{name}.js"):
            st["status"] = "exists " + name; return 0.1
        st["report"][name] = build(L)
        ns["scene_setup"](L); sc = bpy.context.scene
        for o in [o for o in sc.objects if o.type == 'CAMERA']:
            bpy.data.objects.remove(o, do_unlink=True)
        end = cam("End", (0, 0, 0), 5.2, (0, -0.8, L/2))
        detail = cam("Top Detail", (60, 0, -40), 11, (0, -0.9, L/2-4))
        sc.camera = detail
        bpy.data.orphans_purge(do_recursive=True)
        bpy.ops.wm.save_as_mainfile(filepath=f"{root}/{name}.blend")
        export_js(name, L)
        for c, tag, a in ((end, "end_closed", 0), (end, "end_90", 90), (end, "end_180", 180), (detail, "top_90", 90)):
            pose(a); sc.camera = c
            sc.render.filepath = f"{root}/renders/{name}_{tag}.png"
            bpy.ops.render.render(write_still=True)
        pose(0); sc.camera = detail; bpy.ops.wm.save_mainfile()
        st["status"] = "done " + name
        return 0.5
    except Exception:
        import traceback; st["status"] = "error " + traceback.format_exc(); return None
bpy.app.timers.register(step, first_interval=1)
