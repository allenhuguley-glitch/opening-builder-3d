"""McKinney TA2714 4-1/2 x 4-1/2 ElectroLynx QC4 / QC8 / QC12. Run inside Blender.
Adds eyelets, leads and connectors to the TA2714 v01 model (which is not changed).
From McKinney: 8 position connector for QC4 and QC8, 8 + 4 position for QC12, 28 AWG,
wire colors by pin. Estimates: eyelet position and size, lead routing and length,
connector sizes. Leads exit the back of each leaf."""
import bpy, bmesh, os, json, math
from mathutils import Vector
root = os.path.expanduser("~/Library/CloudStorage/Dropbox/Claude Master/Opening Builder Models")
ns = {}; exec(open(root + "/_scripts/hinge_lib.py").read(), ns)
src = open(root + "/_scripts/hinge_batch_v01.py").read()
exec(src[src.index('JS = """'):src.index('st = bpy.app.driver_namespace')])
sw = open(root + "/_scripts/hinge_swingclear_v02.py").read()
exec(sw[sw.index('def camera'):sw.index('def holes(a, b)')])
IN = 0.0254; G = 1/32; T = 0.134
prism, obj, boo = ns["_prism"], ns["_obj"], ns["_bool"]
rev = ns["_revolve"]
COL = {"Black": "111111", "Red": "c01818", "White": "eeeeee", "Green": "1a8a35", "Orange": "e8720c",
       "Blue": "1450c8", "Brown": "6b3a18", "Yellow": "e8c80a", "Violet": "7a2fa8", "Gray": "808080",
       "Pink": "ee7fae", "Tan": "c8a878"}
ORDER = list(COL)

def mat(name, hexc, metal, rough):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    lin = [(int(hexc[i:i+2], 16)/255)**2.2 for i in (0, 2, 4)]
    b.inputs["Base Color"].default_value = (*lin, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    m["hex"] = hexc; m["metal"] = metal; m["rough"] = rough
    return m

def tube(name, pts, radius, m):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = radius*IN; cu.bevel_resolution = 3; cu.use_fill_caps = True; cu.resolution_u = 16
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts)-1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = Vector(p)*IN; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    o = bpy.data.objects.new(name+"_c", cu); bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o, do_unlink=True); bpy.data.curves.remove(cu)
    me.materials.clear(); me.materials.append(m)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o

def box(x0, x1, y0, y1, z0, z1, m, name):
    return prism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1, m, name)

def connector(name, cx, cy, z0, cols, m):
    w = 0.118*cols + 0.06
    c = box(cx-w/2, cx+w/2, cy-0.15, cy+0.15, z0, z0+0.55, m, name)
    for i in range(cols):
        for j in (-1, 1):
            x = cx + (i-(cols-1)/2)*0.118; y = cy + j*0.062
            boo(c, box(x-0.038, x+0.038, y-0.038, y+0.038, z0-0.05, z0+0.22, m, "h"), 'DIFFERENCE')
    boo(c, box(cx-0.09, cx+0.09, cy+0.14, cy+0.19, z0+0.08, z0+0.48, m, "t"), 'UNION')
    return c

def add_side(side, sx, wires):
    brass = mat("Brass", "c9a54e", 1, 0.3); black = mat("Connector Black", "151515", 0, 0.45)
    jacket = mat("Jacket Black", "0c0c0c", 0, 0.6)
    ex, ez, yb = sx*1.25, 2.25-1.15, G+T          # eyelet center on the leaf back
    ey = rev([(0.085, yb), (0.175, yb), (0.175, yb+0.035), (0.125, yb+0.05), (0.12, yb+0.2),
              (0.10, yb+0.22), (0.085, yb+0.2)], side+" Eyelet", brass, 64)
    ey.data.transform(__import__("mathutils").Matrix.Rotation(-math.pi/2, 4, 'X'))   # axis Z -> +Y
    ey.location = (ex*IN, 0, ez*IN)
    bpy.context.view_layer.update()
    ey.data.transform(ey.matrix_world); ey.matrix_world.identity()
    end = Vector((sx*3.0, 0.45, 0.0))
    tube(side+" Cable Jacket", [(ex, yb+0.08, ez), (ex+sx*0.03, yb+0.36, ez), (sx*1.85, 0.62, ez),
                                (sx*2.62, 0.55, ez-0.28), (sx*2.95, 0.46, ez-0.7), (sx*3.0, 0.45, 0.0)], 0.075, jacket)
    groups = [(wires[:8], sx*3.0, 4, "8P")]
    if len(wires) > 8:
        groups.append((wires[8:], sx*3.62, 2, "4P"))
    ztop = -0.9
    for names, cx, cols, tag in groups:
        connector(f"{side} Connector {tag}", cx, 0.45, ztop-0.55, cols, black)
        for n, col in enumerate(names):
            i, j = n % cols, n // cols
            px = cx + sx*(i-(cols-1)/2)*0.118; py = 0.45 + (0.062 if j else -0.062)
            k = ORDER.index(col); a = 2*math.pi*k/12
            s = Vector((end.x + 0.042*math.cos(a), end.y + 0.042*math.sin(a), end.z+0.02))
            mid = ((s.x+px)/2, (s.y+py)/2, -0.45)
            tube(f"{side} Wire {col}", [tuple(s), (s.x, s.y, -0.12), mid, (px, py, ztop+0.14), (px, py, ztop-0.03)],
                 0.017, mat("Wire "+col, COL[col], 0, 0.4))

def export_qc(name, spec):
    parts, mats = [], {}
    for o in bpy.context.scene.collection.objects:
        if o.type != 'MESH': continue
        me = o.data; me.calc_loop_triangles(); P, N = [], []
        for t in me.loop_triangles:
            for vi, n in zip(t.vertices, t.split_normals):
                p = o.matrix_world @ me.vertices[vi].co
                P += [round(p.x/IN, 4), round(p.z/IN, 4), round(-p.y/IN, 4)]
                N += [round(n[0], 3), round(n[2], 3), round(-n[1], 3)]
        m = me.materials[0]
        hexc = m.get("hex") or ("c4c6c8" if m.name.startswith("Bearing") else "8c8f93")
        parts.append({"name": o.name, "c": hexc, "m": m.get("metal", 1), "r": m.get("rough", 0.36), "p": P, "n": N})
    js = JS % dict(name=name, color="0x8c8f93", rough=0.36, parts=json.dumps(parts, separators=(",", ":")),
                   dims=json.dumps(spec))
    a = "const m = new THREE.Mesh(g, steel);"
    b = ("const mk = d.c + d.r; mats[mk] = mats[mk] || (opts.material && d.c === '8c8f93' ? steel : "
         "new THREE.MeshStandardMaterial({ color: parseInt(d.c, 16), metalness: d.m, roughness: d.r }));\n"
         "    const m = new THREE.Mesh(g, mats[mk]);")
    c = "(d.name === 'Door Leaf' ? door : root)"
    assert a in js and c in js
    js = js.replace("const parts = {};", "const parts = {}; const mats = {};").replace(a, b)
    js = js.replace(c, "(d.name.startsWith('Door') ? door : root)")
    open(f"{root}/{name}.js", "x").write(js)

WIRES = {4: ORDER[:4], 8: ORDER[:8], 12: ORDER}
base = f"{root}/McKinney_TA2714_Hinge4.5x4.5_NA_v01.blend"
# Use: open `base` with bpy.ops.wm.open_mainfile, then in a second call exec this file and run build_one(wires).
def build_one(q):
    name = f"McKinney_TA2714QC{q}_Hinge4.5x4.5_NA_v01"
    assert bpy.data.filepath.endswith("McKinney_TA2714_Hinge4.5x4.5_NA_v01.blend")
    assert not os.path.exists(f"{root}/{name}.blend") and not os.path.exists(f"{root}/{name}.js")
    for n in [o.name for o in bpy.context.scene.collection.objects if o.name.startswith(("Frame ", "Door ", "h", "t"))
              and o.name not in ("Frame Leaf", "Door Leaf")]:
        bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)
    add_side("Frame", 1, WIRES[q]); add_side("Door", -1, WIRES[q])
    bpy.context.view_layer.update()
    rep = {}
    for o in bpy.context.scene.collection.objects:
        if o.type == 'MESH' and ("Eyelet" in o.name or "Connector" in o.name):
            bm = bmesh.new(); bm.from_mesh(o.data)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
            rep[o.name] = sum(1 for e in bm.edges if not e.is_manifold); bm.free()
        bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=f"{root}/{name}.blend")
    export_qc(name, dict(height=4.5, width=4.5, gauge=T, barrel=0.603, wires=q))
    sc = bpy.context.scene
    back = camera("Back Iso", (62, 0, 150), 9); front = camera("QC Front", (90, 0, 0), 9)
    top = camera("QC Plan", (0, 0, 0), 9)
    door = [o for o in sc.objects if o.name.startswith("Door") and o.type == 'MESH']
    def pose(a):          # rotate every door-side part about the pin
        for o in door: o.rotation_euler.z = a
    for cam, tag, a in ((back, "back_iso", 0), (front, "front", 0), (top, "plan_open", 0), (top, "plan_closed", math.pi)):
        pose(a); sc.camera = cam
        bpy.context.view_layer.update()
        R = cam.rotation_euler.to_matrix(); inv = R.inverted()
        pts = [inv @ (o.matrix_world @ Vector(c)) for o in sc.objects if o.type == 'MESH' for c in o.bound_box]
        xs = [p.x for p in pts]; ys = [p.y for p in pts]
        cam.location = R @ Vector(((min(xs)+max(xs))/2, (min(ys)+max(ys))/2, 1.0))
        cam.data.ortho_scale = max(max(xs)-min(xs), (max(ys)-min(ys))*4/3)*1.12
        sc.render.filepath = f"{root}/renders/{name}_{tag}.png"
        bpy.ops.render.render(write_still=True)
    pose(0); sc.camera = back; bpy.ops.wm.save_mainfile()
    return name, rep
