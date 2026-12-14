"""McKinney half mortise, half surface, swing clear half types and 1502 spring hinge. Run inside Blender.
Templates 55361, 55362, 55365, 55369, 55370, 55373, 55374, 210-15 (T4A3789), 55379 (T4A3796), 540-98 (1502).
Pin = Z and origin. Half mortise / half surface are built flat, which is the door 90 deg open.
Swing clear and spring are built open 180. Necks, bevels, knuckles, bearings, pins and caps are estimates.
T4A3782 4-1/2 template lists B 1-5/8 (less than S): 2-1/8 used."""
import bpy, bmesh, os, json, math
from mathutils import Vector, Matrix
root = os.path.expanduser("~/Library/CloudStorage/Dropbox/Claude Master/Opening Builder Models")
ns = {}; exec(open(root + "/_scripts/hinge_lib.py").read(), ns)
IN = 0.0254
src = open(root + "/_scripts/hinge_batch_v01.py").read()
exec(src[src.index('JS = """'):src.index('st = bpy.app.driver_namespace')])
JS180 = JS
JS90 = (JS.replace("(180 - Math.min", "(90 - Math.min").replace("Built open 180 deg.", "Built open 90 deg (leaves flat).")
          .replace("// 0 = closed, 180 = flat open (as built)", "// 0 = closed, 90 = leaves flat (as built), 180 = max"))
assert "(90 - Math.min" in JS90
sw = open(root + "/_scripts/hinge_swingclear_v02.py").read()
exec(sw[sw.index('CL = -(1 + 37/64)'):sw.index('def build(S, J)')])          # CL, BR, NK, arc, bent
exec(sw[sw.index('def camera'):sw.index('def holes(a, b)')])                 # camera
exec(sw[sw.index('def fit(cam, sc)'):sw.index('def step()')])                # fit
mp5 = open(root + "/_scripts/hinge_mp5_v01.py").read()
exec(mp5[mp5.index('def stack4'):mp5.index('ns["_stack"] = stack4')])
std_stack = ns["_stack"]
prism, rev, boo, obj, mat = (ns[k] for k in ("_prism", "_revolve", "_bool", "_obj", "_mat"))

def solid(a, b, m):            # prism between two matching 3D loops
    bm = bmesh.new()
    va = [bm.verts.new(p) for p in a]; vb = [bm.verts.new(p) for p in b]
    bm.faces.new(va[::-1]); bm.faces.new(vb)
    for i in range(len(a)):
        j = (i+1) % len(a); bm.faces.new((va[i], va[j], vb[j], vb[i]))
    return obj("s", bm, m)

def spring_stack(s):           # F D F, from catalog photo (estimate)
    return [("F", 1.55, 2.25), ("D", -1.55, 1.55), ("F", -2.25, -1.55)]

def build(S):
    global T
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    T, R, RP, H, kind = S["T"], S["D"]/2, S["pin_r"], S["H"], S["kind"]
    RI = RP + 0.003; G = 1/32; gap = 0.006
    steel = mat("US26D", (0.55, 0.56, 0.58), 0.36); brg = mat("Bearing", (0.80, 0.81, 0.82), 0.22)
    seg = spring_stack(S) if kind == "spring" else (stack4 if S["heavy"] else std_stack)(S)

    def tube(a, b, c=0.012):
        return rev([(RI, a), (R-c, a), (R, a+c), (R, b-c), (R-c, b), (RI, b)], "k", steel)

    def knuckles(plate, k, neck):
        for kk, z0, z1 in seg:      # relieve the plate around the other leaf's knuckles
            if kk != k:
                boo(plate, rev([(0.0005, z0), (R+0.004, z0), (R+0.004, z1), (0.0005, z1)], "r", steel), 'DIFFERENCE')
        for kk, z0, z1 in seg:
            if kk == k:
                boo(plate, prism(neck, z0+gap, z1-gap, steel), 'UNION')
                boo(plate, tube(z0+gap, z1-gap), 'UNION')

    def hole(plate, point, into):   # countersunk hole; point on screw face, into = into the leaf
        r0, r1 = 0.22, 0.1275
        t41 = math.tan(math.radians(41)); dep = (r0-r1)/t41
        cut = rev([(0.0005, -0.05), (r0+0.05*t41, -0.05), (r0, 0), (r1, dep), (r1, T+0.05), (0.0005, T+0.05)],
                  "h", steel, 64)
        cut.data.transform(Vector((0, 0, 1)).rotation_difference(Vector(into)).to_matrix().to_4x4())
        cut.data.transform(Matrix.Translation(Vector(point)*IN))
        boo(plate, cut, 'DIFFERENCE')

    def bevel(plate, x0, x1, yf, s, c=0.11, e=0.03):   # outer side x1, top and bottom of face y=yf (normal s)
        for zs in (1, -1):
            tri = [(yf - s*(c+e), zs*(H/2+e)), (yf + s*e, zs*(H/2-c-e)), (yf + s*e, zs*(H/2+e))]
            boo(plate, solid([(x0, y, z) for y, z in tri], [(x1 + math.copysign(e, x1), y, z) for y, z in tri], steel),
                'DIFFERENCE')
        sx = math.copysign(1, x1)
        tri = [(x1 - sx*(c+e), yf + s*e), (x1 + sx*e, yf - s*(c+e)), (x1 + sx*e, yf + s*e)]
        boo(plate, solid([(x, y, -H/2-e) for x, y in tri], [(x, y, H/2+e) for x, y in tri], steel), 'DIFFERENCE')

    def mortised(k, sx, name):      # flat leaf let into door edge or jamb, screw face y=+G
        NECK = S["B"] - S["S"]
        plate = prism([(sx*NECK, G), (sx*S["B"], G), (sx*S["B"], G+T), (sx*NECK, G+T)], -H/2, H/2, steel, name)
        xm = 0.713*R
        knuckles(plate, k, [(sx*(NECK+0.01), G), (sx*(NECK+0.01), G+T), (sx*NECK, G+T),
                            (sx*xm, math.sqrt(R*R-xm*xm)-0.004), (sx*0.53*R, 0.33*R), (sx*0.70*R, G)])
        for i, (top, off) in enumerate(S["mholes"]):
            hole(plate, (sx*(S["B"]-off), G, H/2-top), (0, 1, 0))
        return plate

    def surface(k, sx, name, x0, x1, hl):   # plate on frame face or door face, screw face +Y
        E = S["E"]; y0, y1 = -E, -E+T
        plate = prism([(sx*x0, y0), (sx*x1, y0), (sx*x1, y1), (sx*x0, y1)], -H/2, H/2, steel, name)
        bevel(plate, sx*(x0-0.02), sx*x1, y1, 1)
        knuckles(plate, k, [(sx*-0.02, -RI-0.015), (sx*0.20, -RI-0.03), (sx*(x0+0.01), y1), (sx*(x0+0.01), y0),
                            (sx*0.30, y0), (sx*0.02, -(R-0.012))])
        for top, x in hl:
            hole(plate, (sx*x, y1, H/2-top), (0, -1, 0))
        return plate

    door = None
    if kind == "hm":
        door = mortised("D", -1, "Door Leaf")
        zs = (0.5, 2.25, 4.0) if H == 4.5 else (0.5, 1.75, 3.25, 4.5)
        surface("F", 1, "Frame Leaf", 0.68, 1.5, [(z, 1.0) for z in zs])
    elif kind == "hs":
        mortised("F", 1, "Frame Leaf")
        hl = [(0.5, 1.5), (2.25, 2.062), (4.0, 1.5)] if H == 4.5 else [(0.5, 1.5), (1.75, 2.375), (3.25, 2.375), (4.5, 1.5)]
        door = surface("D", -1, "Door Leaf", 0.70, 2.562 if H == 4.5 else 2.875, hl)
    elif kind == "spring":
        mortised("F", 1, "Frame Leaf")
        door = mortised("D", -1, "Door Leaf")
    else:                           # swing clear half types, built closed then opened 180
        fa, da, fc, dc = CL, CL - S["gap"] - T, -0.437, -T
        fn = [(NK-0.02, fc), (-0.45, fc), (-0.105, -0.268), (-0.268, -0.10), (-0.45, fc+T), (NK-0.02, fc+T)]
        dn = [(NK-0.02, dc), (-0.36, dc), (-0.272, -0.104), (-0.23, 0.17), (-0.45, 0.0), (NK-0.02, 0.0)]
        mh = ((0.508, 1.0), (1.758, 0.375), (3.242, 0.375), (4.492, 1.0))
        if kind == "schm":          # T4A3789: T4A3795 door leaf + face-applied jamb leaf
            door = prism(bent(da, dc, 2.125), -H/2, H/2, steel, "Door Leaf")
            knuckles(door, "D", dn)
            for top, off in mh:
                hole(door, (da+T, -2.125+off, H/2-top), (-1, 0, 0))
            y0, y1 = -0.5, -0.5+T; x1 = CL + S["gap"]/2
            # one profile (pad + neck), then cut the neck away between the frame knuckles
            frame = prism([(-0.30, y0), (x1, y0), (x1, y1), (-0.50, y1), (-0.19, -0.22), (0.013, -RI-0.017),
                           (0.19, -0.271), (0.017, -(R-0.013))], -H/2, H/2, steel, "Frame Leaf")
            bevel(frame, -0.48, x1, y1, 1)
            own = sorted((z0+gap, z1-gap) for k, z0, z1 in seg if k == "F")
            for (_, lo), (hi, _) in zip(own, own[1:]):
                boo(frame, prism([(-0.50, -1), (1, -1), (1, 0.05), (-0.50, 0.05)], lo, hi, steel), 'DIFFERENCE')
            for a0, a1 in own:
                boo(frame, tube(a0, a1), 'UNION')
            for z in (0.5, 1.75, 3.25, 4.5):
                hole(frame, (-1.015, y1, H/2-z), (0, -1, 0))
        else:                       # T4A3796: T4A3795 jamb leaf + face-applied door leaf
            frame = prism(bent(fa, fc, 2.125), -H/2, H/2, steel, "Frame Leaf")
            knuckles(frame, "F", fn)
            for top, off in mh:
                hole(frame, (fa, -2.125+off, H/2-top), (1, 0, 0))
            y0, y1 = -0.625, -0.625+T
            door = prism([(NK, dc), (-1.69, dc), (-2.016, y0), (-5.547, y0), (-5.547, y1), (-2.016, y1),
                          (-1.69, 0.0), (NK, 0.0)], -H/2, H/2, steel, "Door Leaf")
            bevel(door, -2.05, -5.547, y1, 1)
            knuckles(door, "D", dn)
            for x, z in ((2.734, 0.625), (4.984, 0.625), (3.859, 2.5), (2.734, 4.375), (4.984, 4.375)):
                hole(door, (-x, y1, H/2-z), (0, -1, 0))
        door.data.transform(Matrix.Rotation(math.pi, 4, 'Z'))

    h = H/2; rh = R-0.008; rs = R-0.034
    if kind == "spring":
        rev([(0.0005, -h+0.02), (RP, -h+0.02), (RP, h-0.12), (0.0005, h-0.12)], "Spring Core", steel)
        cap = rev([(0.0005, h-0.11), (RI-0.003, h-0.11), (RI-0.003, h), (rh, h+0.005), (rh, h+0.09),
                   (rh-0.03, h+0.12), (0.0005, h+0.12)], "Adjustment Cap", steel)
        boo(cap, prism([(0.11*math.cos(i*math.pi/3), 0.11*math.sin(i*math.pi/3)) for i in range(6)],
                       h+0.0, h+0.2, steel), 'DIFFERENCE')
        rev([(0.0005, -h-0.07), (rh-0.02, -h-0.07), (rh, -h-0.05), (rh, -h-0.005), (RI-0.003, -h),
             (RI-0.003, -h+0.015), (0.0005, -h+0.015)], "Bottom Plug", steel)
    else:
        for n, (k, z0, z1) in enumerate([q for q in seg if q[0] == "B"]):
            a, b, ro = z0+gap, z1-gap, R-0.004
            rev([(RI, a), (ro-0.012, a), (ro, a+0.012), (ro, a+0.05), (ro-0.012, a+0.058), (ro, a+0.066),
                 (ro, b-0.066), (ro-0.012, b-0.058), (ro, b-0.05), (ro, b-0.012), (ro-0.012, b), (RI, b)],
                "Bearing %d" % (n+1), brg)
        pin = rev([(0.0005, -h+0.02), (RP, -h+0.02), (RP, h), (rs, h), (rs, h+0.022), (rh, h+0.028),
                   (rh, h+0.12), (R-0.04, h+0.14), (0.0005, h+0.14)], "Pin", steel)
        rev([(0.0005, -h-0.13), (R-0.04, -h-0.13), (rh, -h-0.11), (rh, -h-0.026), (rs, -h-0.022),
             (rs, -h), (RP+0.004, -h), (RP+0.004, -h+0.019), (0.0005, -h+0.019)], "Bottom Plug", steel)
        if kind in ("schm", "schs"):    # NRP set screw, as on the full mortise swing clear
            ang = math.radians(185); u = Vector((math.cos(ang), math.sin(ang), 0))
            q = Vector((0, 0, 1)).rotation_difference(u).to_matrix().to_4x4()
            cut = rev([(0.0005, RI-0.05), (0.072, RI-0.05), (0.072, R+0.05), (0.0005, R+0.05)], "c", steel, 48)
            cut.data.transform(q); boo(frame, cut, 'DIFFERENCE')
            boo(pin, rev([(RP-0.025, -0.08), (RP+0.05, -0.08), (RP+0.05, 0.08), (RP-0.025, 0.08)], "g", steel), 'DIFFERENCE')
            rin, rout = RP-0.022, R-0.008
            scr = rev([(0.0005, rin), (0.06, rin), (0.07, rin+0.012), (0.07, rout-0.01), (0.06, rout), (0.0005, rout)],
                      "NRP Set Screw", steel, 48)
            boo(scr, prism([(0.036*math.cos(i*math.pi/3), 0.036*math.sin(i*math.pi/3)) for i in range(6)],
                           rout-0.07, rout+0.05, steel), 'DIFFERENCE')
            scr.data.transform(q)

    rep = {}
    for o in bpy.context.scene.collection.objects:
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
        for e in bm.edges:
            e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0) < math.radians(30)
        for f in bm.faces:
            f.smooth = True; f.material_index = 0
        rep[o.name] = sum(1 for e in bm.edges if not e.is_manifold)
        bm.to_mesh(o.data); bm.free()
    return rep

def job(model, size, kind, T, D, heavy=False, B=0, S=0, E=0, gap=1/16, pin_r=0.165):
    H = 4.5 if size == "4.5" else 5.0
    a, b = (1.125, 1.234) if H == 4.5 else (1.25, 1.484)
    mh = list(zip((0.508, 0.508+a, 0.508+a+b, 0.508+2*a+b), (1.0, 0.375, 0.375, 1.0)))
    return dict(name=f"McKinney_{model}_Hinge{size}x4.5_NA_v0{2 if model == 'T4A3789' else 1}", H=H, W=4.5, T=T, D=D, kind=kind, heavy=heavy,
                B=B, S=S, E=E, gap=gap, pin_r=pin_r, mholes=mh, bearings=True)

S45, S5 = 1+23/32, 1+11/16
JOBS = [
    job("TA2774", "4.5", "hm", .134, .603, B=2+1/16, S=S45, E=7/16),
    job("TA2774", "5", "hm", .146, .648, B=2+1/16, S=S5, E=7/16, pin_r=.18),
    job("T4A3784", "4.5", "hm", .180, .752, True, B=2+1/8, S=S45, E=1/2),
    job("TA2772", "4.5", "hs", .134, .603, B=2+1/16, S=S45, E=9/16),
    job("TA2772", "5", "hs", .146, .648, B=2+1/16, S=S5, E=9/16, pin_r=.18),
    job("T4A3782", "4.5", "hs", .180, .752, True, B=2+1/8, S=S45, E=5/8),
    job("T4A3782", "5", "hs", .190, .752, True, B=2+1/8, S=1+45/64, E=5/8),
    job("T4A3789", "5", "schm", .190, .752, True, gap=3/32),
    job("T4A3796", "5", "schs", .190, .752, True, gap=3/32),
    job("1502", "4.5", "spring", .134, .710, B=2.25, S=1+27/32, pin_r=.22),
]
st = bpy.app.driver_namespace; st["status"] = "queued"; st["report"] = {}
todo = list(JOBS)

def step():
    global JS
    try:
        if not todo:
            st["status"] = "all done"; return None
        S = todo.pop(0); name = S["name"]; blend = f"{root}/{name}.blend"
        if os.path.exists(blend) or os.path.exists(f"{root}/{name}.js"):
            st["status"] = "exists " + name; return 0.1
        st["report"][name] = build(S)
        half = S["kind"] in ("hm", "hs")
        ns["scene_setup"](S["H"]); sc = bpy.context.scene
        iso = camera("Iso S", (60, 0, -50) if S["kind"] != "spring" else (68, 0, -30), 8.2)
        top = camera("Plan", (0, 0, 0), 9.0 if S["kind"] == "schs" else 5.5)
        if S["kind"] == "schs":
            top.location.x = 2.2*IN
        bpy.data.orphans_purge(do_recursive=True)
        bpy.ops.wm.save_as_mainfile(filepath=blend)
        JS = JS90 if half else JS180
        export_js(name, S, "US26D")
        door = bpy.data.objects["Door Leaf"]
        closed = math.pi/2 if half else math.pi
        views = ((iso, "iso", 0), (top, "plan_open", 0), (top, "plan_closed", closed), (iso, "iso_closed", closed))
        for cam, tag, turn in views:
            door.rotation_euler.z = turn; sc.camera = cam
            if cam == iso:
                fit(cam, sc)
            sc.render.filepath = f"{root}/renders/{name}_{tag}.png"
            bpy.ops.render.render(write_still=True)
        door.rotation_euler.z = 0; sc.camera = iso; fit(iso, sc); bpy.ops.wm.save_mainfile()
        st["status"] = "done " + name
        return 0.5
    except Exception:
        import traceback; st["status"] = "error " + traceback.format_exc(); return None
bpy.app.timers.register(step, first_interval=1)
