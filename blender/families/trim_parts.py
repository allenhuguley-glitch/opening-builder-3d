"""Trim parts library (pairs with lever_loft.py). Inches; door face Y=0, trim toward -Y; hub x=z=0.
exec both files, then e.g.:
  setup_scene(); m=finish("26D"); rose(m); build_lever(SPECS["W"]); render_checks(folder,"LNW")
Exit trim: m=finish("32D"); exit_plate(m); place(build_lever(...) obj, 0.885); exit_cylinder(m)
"""
import bpy, bmesh, math
from mathutils import Vector, Matrix
IN = 0.0254
FINISHES = {"26D": ("26D Satin Chrome", (0.78, 0.79, 0.80), 0.32), "32D": ("32D Satin Stainless", (0.74, 0.74, 0.73), 0.36)}
KEYWAY = [[0.0068,0.0904],[0.0006,0.0875],[-0.0032,0.0819],[-0.0043,0.0751],[-0.0043,0.0682],[-0.0047,0.0613],[-0.0061,0.0545],[-0.0089,0.0482],[-0.0127,0.0424],[-0.017,0.037],[-0.0213,0.0317],[-0.0255,0.0261],[-0.0294,0.0205],[-0.0332,0.0147],[-0.0368,0.0088],[-0.04,0.0027],[-0.0427,-0.0037],[-0.0446,-0.0103],[-0.0455,-0.0172],[-0.045,-0.024],[-0.0428,-0.0306],[-0.0395,-0.0367],[-0.0357,-0.0424],[-0.0315,-0.0479],[-0.0271,-0.0532],[-0.0224,-0.0583],[-0.0175,-0.0632],[-0.0124,-0.0679],[-0.0074,-0.0726],[-0.0026,-0.0776],[0.0016,-0.0831],[0.0049,-0.0892],[0.007,-0.0957],[0.0073,-0.1026],[0.005,-0.109],[0.0006,-0.1144],[-0.0048,-0.1186],[-0.0107,-0.1222],[-0.0167,-0.1257],[-0.0226,-0.1292],[-0.0283,-0.1332],[-0.0333,-0.1379],[-0.0374,-0.1435],[-0.0404,-0.1497],[-0.0426,-0.1562],[-0.0438,-0.163],[-0.0443,-0.1699],[-0.0444,-0.1768],[-0.0444,-0.1837],[-0.0444,-0.1907],[-0.0444,-0.1976],[-0.0444,-0.2045],[-0.0443,-0.2114],[-0.044,-0.2183],[-0.0436,-0.2252],[-0.0439,-0.2321],[-0.0458,-0.2443],[-0.0478,-0.2607],[-0.0431,-0.2715],[-0.0363,-0.275],[-0.0294,-0.2771],[-0.0226,-0.2789],[-0.0157,-0.2809],[-0.0088,-0.2825],[-0.0019,-0.2831],[0.005,-0.283],[0.0119,-0.2822],[0.0188,-0.2805],[0.0257,-0.2785],[0.0325,-0.2767],[0.0394,-0.2744],[0.0462,-0.2714],[0.0529,-0.2677],[0.0597,-0.2637],[0.0663,-0.2593],[0.0665,-0.2537],[0.0597,-0.2499],[0.0534,-0.2431],[0.0475,-0.2347],[0.0416,-0.231],[0.0357,-0.2275],[0.0294,-0.2246],[0.0229,-0.2224],[0.0162,-0.2204],[0.0098,-0.2179],[0.0039,-0.2144],[-0.0011,-0.2096],[-0.0045,-0.2036],[-0.0053,-0.1968],[-0.0033,-0.1903],[0.0002,-0.1843],[0.0046,-0.179],[0.0096,-0.1742],[0.015,-0.1699],[0.0205,-0.1658],[0.026,-0.1616],[0.0313,-0.157],[0.0361,-0.1521],[0.0404,-0.1467],[0.0438,-0.1407],[0.0458,-0.1341],[0.0462,-0.1272],[0.0461,-0.1203],[0.046,-0.1134],[0.046,-0.1065],[0.0463,-0.0996],[0.0469,-0.0927],[0.0476,-0.0858],[0.0473,-0.072],[0.0465,-0.0652],[0.046,-0.0583],[0.0453,-0.0514],[0.0436,-0.0447],[0.0403,-0.0387],[0.0354,-0.0338],[0.0296,-0.0302],[0.0232,-0.0274],[0.017,-0.0244],[0.0114,-0.0204],[0.0071,-0.015],[0.0053,-0.0084],[0.0066,-0.0017],[0.0097,0.0045],[0.0136,0.0102],[0.0179,0.0156],[0.0226,0.0207],[0.0274,0.0256],[0.0321,0.0307],[0.0363,0.0362],[0.0397,0.0422],[0.0419,0.0487],[0.0427,0.0556],[0.0416,0.0624],[0.0391,0.0688],[0.0357,0.0748],[0.0314,0.0802],[0.0262,0.0848],[0.0203,0.0883],[0.0137,0.0903]]

def finish(code):
    n, c, r = FINISHES[code]
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Metallic"].default_value = 1; b.inputs["Roughness"].default_value = r
    return m

def _obj(name, bm, mats):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if name in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[name])
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    for m in mats: me.materials.append(m)
    return ob

def _apply(ob, mod):
    bpy.context.view_layer.objects.active = ob; bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True)
    bpy.ops.object.modifier_apply(modifier=mod.name)

def _cyl(r, y0, y1, zc=0.0, seg=96):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r*IN, radius2=r*IN, depth=abs(y1-y0)*IN)
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0,0,0), matrix=Matrix.Rotation(math.pi/2, 3, "X"))
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, (y0+y1)/2*IN, zc*IN))
    return bm

def _bevel(ob, w, seg=4, angle=True):
    m = ob.modifiers.new("bv", "BEVEL"); m.width = w*IN; m.segments = seg
    if angle: m.limit_method = "ANGLE"
    _apply(ob, m)

def _bool(a, b, op="DIFFERENCE", transfer=False):
    m = a.modifiers.new("bo", "BOOLEAN"); m.operation = op; m.solver = "EXACT"; m.object = b
    if transfer: m.material_mode = "TRANSFER"
    _apply(a, m); bpy.data.objects.remove(b)

def place(ob, y_off):
    """Offset a lever (or any part) away from the door by y_off inches."""
    ob.location.y = -y_off*IN

def rose(m, dia=2.0, th=0.3125, name="LN Rose"):
    ob = _obj(name, _cyl(dia/2, 0, -th, 0, 96), [m]); _bevel(ob, 0.06, 5)
    for p in ob.data.polygons: p.use_smooth = True
    return ob

def exit_plate(m, w=1.95, h=8.10, zt=5.36, tt=0.73, tb=0.885, rt=0.27, rb=0.6, name="Exit Plate"):
    """Side profile (tapered thickness, elliptical ends) extruded across width, bevelled."""
    zb = zt - h
    def t(z): return tt + (tb-tt)*max(0.0, min(1.0, (zt-rt-z)/(h-rt-rb)))
    pts = []
    for i in range(0, 13):          # top end, back -> front
        a = math.pi/2*i/12; pts.append((-t(zt-rt)*(1-math.cos(a))*0 - t(zt-rt)*math.sin(a), zt-rt+rt*math.cos(a)))
    for i in range(1, 40):
        z = zt-rt-(h-rt-rb)*i/40; pts.append((-t(z), z))
    for i in range(0, 13):          # bottom end, front -> back
        a = math.pi/2*i/12; pts.append((-t(zb+rb)*math.cos(a), zb+rb-rb*math.sin(a)))
    bm = bmesh.new(); vs = [bm.verts.new((-w/2*IN, y*IN, z*IN)) for y, z in pts]
    f = bm.faces.new(vs); r = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, verts=[e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)], vec=(w*IN, 0, 0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = _obj(name, bm, [m]); _bevel(ob, 0.10, 4)
    for p in ob.data.polygons: p.use_smooth = True
    ob["t_at"] = [tt, tb, zt, h]
    return ob

def exit_cylinder(m, zc=3.235, tf=0.77, key_m=None):
    """Thin-wall 1/2in collar (OD 1.12) + 1-5/32in mortise cylinder face with traced keyway and plug ring."""
    km = key_m or bpy.data.materials.get("Keyway") or bpy.data.materials.new("Keyway")
    km.use_nodes = True; b = km.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.005,0.005,0.005,1); b.inputs["Roughness"].default_value = 1
    try: b.inputs["Specular IOR Level"].default_value = 0
    except Exception: pass
    out = _obj("Cylinder Collar", _cyl(0.56, -tf, -(tf+0.55), zc), [m])
    _bool(out, _obj("tmp", _cyl(0.53, -tf+0.1, -(tf+0.6), zc), [m]))
    body = _obj("Cylinder Body", _cyl(0.52, -tf, -(tf+0.55), zc), [m])
    yc = -(tf+0.5+0.03); yf, yb = yc-0.06, yc+0.06
    face = _obj("Mortise Cylinder", _cyl(1.15625/2, yf, yb, zc, 128), [m, km]); _bevel(face, 0.03, 4)
    bm = bmesh.new()
    vs = [bm.verts.new((x*IN, (yf-0.05)*IN, (zc+z)*IN)) for x, z in KEYWAY]; f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, verts=[e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)], vec=(0, 0.15*IN, 0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    _bool(face, _obj("kw", bm, [km]), transfer=True)
    ring = _obj("ro", _cyl(0.27, yf-0.07, yf+0.02, zc, 128), [km])
    _bool(ring, _obj("ri", _cyl(0.255, yf-0.06, yf+0.06, zc, 128), [km]))
    _bool(face, ring, transfer=True)
    for p in face.data.polygons:   # recessed faces -> Keyway material
        c = face.matrix_world @ p.center; y = c.y/IN; rr = math.hypot(c.x/IN, c.z/IN-zc)
        p.material_index = 1 if (yf+0.003 < y < yb-0.005 and rr < 0.3 and not (0.25 < rr < 0.275 and y < yf+0.025)) else 0
        p.use_smooth = False
    return out, body, face

def setup_scene(center=(-1.8, -1.3, 0), ortho=6.8):
    """Gray world, key/fill/rim suns, softbox, iso ortho camera 'Iso Cam'. Skips what already exists."""
    sc = bpy.context.scene; sc.unit_settings.system = "IMPERIAL"; sc.unit_settings.length_unit = "INCHES"
    sc.render.engine = "CYCLES"; sc.render.resolution_x, sc.render.resolution_y = 1600, 1200
    w = sc.world or bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.30, 0.31, 0.33, 1); bg.inputs[1].default_value = 0.8
    def sun(n, e, rot):
        if n in bpy.data.objects: return
        d = bpy.data.lights.new(n, "SUN"); d.energy = e; o = bpy.data.objects.new(n, d)
        sc.collection.objects.link(o); o.rotation_euler = [math.radians(a) for a in rot]
    sun("Key", 3.0, (50, 0, 35)); sun("Fill", 0.8, (60, 0, -60)); sun("Rim", 2.5, (120, 0, 160))
    if "Softbox" not in bpy.data.objects:
        d = bpy.data.lights.new("Softbox", "AREA"); d.energy = 60; d.shape = "RECTANGLE"; d.size = 0.4; d.size_y = 0.25
        o = bpy.data.objects.new("Softbox", d); sc.collection.objects.link(o); o.location = (0.1, -0.35, 0.18); o.rotation_euler = (math.radians(70), 0, math.radians(20))
    if "Iso Cam" not in bpy.data.objects:
        c = bpy.data.cameras.new("Iso Cam"); c.type = "ORTHO"; o = bpy.data.objects.new("Iso Cam", c); sc.collection.objects.link(o)
        o.rotation_euler = (math.radians(54.7356), 0, math.radians(45))
    o = bpy.data.objects["Iso Cam"]; o.data.ortho_scale = ortho*IN
    cv = Vector(center)*IN; o.location = cv + Vector((0.2887, -0.2887, 0.2887)); sc.camera = o
