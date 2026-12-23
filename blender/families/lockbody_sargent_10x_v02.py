"""v02 (2026-12-13): v01 plus the cylinder spacer (A8287 item 7, 10-1278), helpers path settable (HELPERS_SRC).

Sargent 10XG05 Entry/Office cylindrical lock set, L lever / L rose (LL), RH, 26D, 2-3/4 backset. Inches.
Outside door face Y=0, door Y 0..1.75, spindle x=z=0, lock edge -X, levers point +X.
Sources: template A8294 (bore, through bolts, backset, bevel), parts manual A8287 (parts, latch, strike), 10X catalog (lever, rose).
Internal part shapes and lever section are estimates."""
import bpy, bmesh, math, json, os
from mathutils import Vector, Matrix
# run on its own: the helpers are in the models folder's _scripts, in iCloud Drive (12/22/2026) or the old Dropbox place
_H = [os.path.expanduser(p) + "/Opening Builder Models/_scripts/lockbody_sargent_8205_v02.py"
      for p in ("~/Library/Mobile Documents/com~apple~CloudDocs/Claude", "~/Library/CloudStorage/Dropbox/Claude Master")]
_B = globals().get("HELPERS_SRC") or next((p for p in _H if os.path.exists(p)), _H[0])
exec(open(_B).read())      # helpers: mat, mk, prism, box, circ, cyl, apply, boolean, bevel, cut, helix, screw, empty, into, V, KEYWAY

ROOT = "Sargent_10XG05_RH"
LEVER_Z = lambda s: (0.62 - 0.12*s, -0.62 + 0.10*s)        # top, bottom of the blade along its length

def bez(p0,p1,p2,p3,n=20):
    return [tuple((1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*c+t**3*d for a,b,c,d in zip(p0,p1,p2,p3)) for t in (i/n for i in range(n+1))]

def lever_L(name):
    """L lever pointing +X with its shank along -Y. 4-1/2 long, 2-15/16 from door face, tip returns to 1/2 off the door."""
    OUT = 2.9375
    plan = [(0,OUT)] + bez((3.55,2.91),(4.10,2.88),(4.22,2.45),(4.50,0.58)) + [(4.42,0.50),(4.27,0.52)]
    plan += bez((4.25,0.62),(4.02,1.95),(3.90,2.46),(3.35,2.46)) + [(0,2.46)]
    bm = bmesh.new()
    def ring(top):
        return [bm.verts.new(V(u,-v, LEVER_Z(u/4.5)[0 if top else 1])) for u,v in plan]
    lo, hi = ring(False), ring(True); bm.faces.new(lo); bm.faces.new(hi); n = len(plan)
    for i in range(n): bm.faces.new((lo[i],lo[(i+1)%n],hi[(i+1)%n],hi[i]))
    o = mk(name, bm, "26D")
    shank = cyl("shank","Y",(0,0),0.72,-OUT,-0.66,"26D",128); bevel(shank,0.10,5)
    boolean(o, shank, "UNION")
    md = o.modifiers.new("r","REMESH"); md.mode = "VOXEL"; md.voxel_size = 0.014*IN; apply(o, md)
    md = o.modifiers.new("s","SMOOTH"); md.factor = 0.6; md.iterations = 6; apply(o, md)
    cut(o, cyl("bore","Y",(0,0),0.50,-3.2,-0.3,"26D",96))
    md = o.modifiers.new("d","DECIMATE"); md.ratio = min(1.0, 22000/len(o.data.polygons)); apply(o, md)
    o.data.materials.clear(); o.data.materials.append(mat("26D"))
    for f in o.data.polygons: f.material_index = 0
    return o

def rose_L(name, y0, sign):
    """3-1/2 dia x 5/8 wrought rose, hollow; y0 = door face, sign = direction away from the door."""
    prof = [(1.75,0.0),(1.75,0.53),(1.73,0.585),(1.69,0.615),(1.62,0.625),(0.84,0.625),(0.80,0.66),(0.735,0.66),
            (0.735,0.56),(1.64,0.56),(1.68,0.52),(1.69,0.0)]
    bm = bmesh.new(); N = 128
    rings = [[bm.verts.new(V(r*math.cos(2*math.pi*i/N), y0+sign*d, r*math.sin(2*math.pi*i/N))) for i in range(N)] for r,d in prof]
    for k in range(len(prof)):
        a, b = rings[k], rings[(k+1)%len(prof)]
        for i in range(N): bm.faces.new((a[i],a[(i+1)%N],b[(i+1)%N],b[i]))
    return mk(name, bm, "26D")

def sleeve(name, y0, y1, slot_y):
    t = cyl(name,"Y",(0,0),0.49,y0,y1,"Internal",64); cut(t, cyl("h","Y",(0,0),0.40,y0-0.1,y1+0.1,"Internal",64))
    cut(t, box("slot",-0.08,0.08, slot_y[0],slot_y[1], 0.2,0.6,"Internal"))
    return t

def cam(name, y0, y1):
    """Hub cam: collar with two noses that push the retractor tabs."""
    c = cyl(name,"Y",(0,0),0.34,y0,y1,"Internal",48)
    for s in (1,-1):
        boolean(c, prism("n",[(-0.20,s*0.15),(0.12,s*0.15),(0.14,s*0.47),(-0.04,s*0.49)], y0,y1,"Internal"), "UNION")
    cut(c, box("sq",-0.11,0.11, y0-0.1,y1+0.1, -0.11,0.11,"Internal"))
    return c

def origin_to(o, x, y, z):
    p = V(x,y,z); o.data.transform(Matrix.Translation(-p)); o.location = p

def build():
    sc = bpy.context.scene; sc.unit_settings.system = "IMPERIAL"; sc.unit_settings.length_unit = "INCHES"
    root = empty(ROOT); G = {}
    def grp(n, loc=(0,0,0)): G[n] = empty(n, loc, root); return G[n]
    Z = "Case Zinc"
    # ---- lock body drum (bore 2-1/8) with removable inside end cover
    case = cyl("Lock Body","Y",(0,0),1.02,0.10,1.57,Z,128); cut(case, cyl("i","Y",(0,0),0.95,0.18,1.70,Z,128))
    cut(case, box("latchport",-1.2,-0.55, 0.40,1.35, -0.50,0.50, Z), cyl("h","Y",(0,0),0.50,0.0,0.3,Z))
    crush = cyl("Crush Ring","Y",(0,0),1.05,0.14,0.22,Z,128); cut(crush, cyl("h","Y",(0,0),1.0,0,1,Z,128), box("p",-1.2,-0.7,0,1,-0.55,0.55,Z))
    cs = grp("Case_Group"); into(cs, case, crush)
    cov = grp("Cap"); cv = cyl("Body Cover","Y",(0,0),0.95,1.49,1.57,Z,128); cut(cv, cyl("h","Y",(0,0),0.50,1.3,1.8,Z))
    into(cov, cv, *[screw("Cover Screw %d"%i,(x,1.57,z),"Y",0.08,0.045,0.25,-1) for i,(x,z) in enumerate(((0.55,0.55),(0.55,-0.55),(-0.45,0.68)))])
    # mounting plate with through-bolt ears (outside face)
    mp = prism("Mounting Plate", [(1.25*math.cos(a), 1.70*math.sin(a)) for a in (2*math.pi*i/96 for i in range(96))], -0.10, 0.0, Z)
    cut(mp, cyl("h","Y",(0,0),0.52,-0.3,0.2,Z), *[cyl("h","Y",(0,s*1.375),0.11,-0.3,0.2,Z,32) for s in (1,-1)])
    into(cs, mp)
    # spring housings, return springs, through-bolts
    for tag, ya, yb, s in (("Out",-0.26,-0.10,-1), ("In",1.75,1.91,1)):
        g = grp("SpringHousing"+tag)
        pl = cyl("Spring Housing "+tag,"Y",(0,0),1.55,ya,yb,Z,128)
        groove = (ya,ya+0.10) if s < 0 else (yb-0.10,yb)
        ringcut = cyl("g","Y",(0,0),1.02,groove[0],groove[1],Z,96)
        inner = cyl("gi","Y",(0,0),0.66,groove[0]-0.2,groove[1]+0.2,Z,96); boolean(ringcut, inner)
        cut(pl, ringcut, cyl("h","Y",(0,0),0.50,ya-0.2,yb+0.2,Z), *[cyl("h","Y",(0,q*1.375),0.12,ya-0.2,yb+0.2,Z,32) for q in (1,-1)])
        into(g, pl)
        ym = sum(groove)/2
        for q, (a0,a1) in enumerate(((20,160),(200,340))):
            cu = bpy.data.curves.new("sp","CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.016*IN; cu.use_fill_caps = True
            sp = cu.splines.new("POLY"); n = 420; sp.points.add(n)
            for i in range(n+1):
                t = i/n; th = math.radians(a0+(a1-a0)*t); ph = 2*math.pi*26*t
                r = 0.84+0.065*math.cos(ph); p = V(r*math.cos(th), ym+0.045*math.sin(ph), r*math.sin(th)); sp.points[i].co = (*p,1)
            tmp = link(bpy.data.objects.new("c",cu))
            me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(tmp)
            me.materials.clear(); me.materials.append(mat("Spring")); into(g, link(bpy.data.objects.new("Return Spring %s %d"%(tag,q), me)))
    tb = grp("ThroughBolts")
    for q in (1,-1):
        post = cyl("Post %d"%q,"Y",(0,q*1.375),0.16,-0.10,1.75,"Stainless",32); cut(post, cyl("h","Y",(0,q*1.375),0.085,0.2,2.0,"Stainless",24))
        into(tb, post, screw("Thru Bolt %d"%q,(0,1.91,q*1.375),"Y",0.17,0.075,1.3,-1))
    # ---- hubs: sleeve, cam, lever (RH: levers point +X)
    ho = grp("HubOutside"); hi = grp("HubInside")
    into(ho, sleeve("Outside Sleeve",-1.55,0.40,(-1.4,-0.6)), cam("Outside Cam",0.30,0.44))
    into(hi, sleeve("Inside Sleeve",1.35,3.30,(2.3,3.1)), cam("Inside Cam",1.20,1.34))
    lo = lever_L("Lever Outside L"); li = lever_L("Lever Inside L")
    li.data.transform(Matrix.Translation((0,1.75*IN,0)) @ Matrix.Scale(-1,4,(0,1,0))); li.data.flip_normals()
    into(ho, lo); into(hi, li)
    tr = grp("Trim"); into(tr, rose_L("Rose Outside",0.0,-1), rose_L("Rose Inside",1.75,1))
    # ---- retractor, its springs
    rt = grp("Retractor"); St = "Stainless"
    rbar = box("Retractor Bar",-0.92,-0.80, 0.62,1.13, -0.62,0.62, St); cut(rbar, box("s",-1.0,-0.7, 0.80,0.95, -0.09,0.09, St))
    for s in (1,-1):
        boolean(rbar, box("rail",-0.86,0.18, 0.66,1.10, s*0.50 if s>0 else -0.62, 0.62 if s>0 else -0.50, St), "UNION")
        for yy in (0.30,1.20):
            boolean(rbar, box("tab",0.10,0.20, yy,yy+0.14 if yy<1 else yy+0.14, s*0.42 if s>0 else -0.62, 0.62 if s>0 else -0.42, St), "UNION")
        boolean(rbar, box("web",0.10,0.20, 0.30,1.34, s*0.52 if s>0 else -0.62, 0.62 if s>0 else -0.52, St), "UNION")
    into(rt, rbar)
    springs = []
    for k, s in enumerate((1,-1)):
        h = helix("Retractor Spring %d"%k, (0.22,0.875,s*0.56), (0.74,0.875,s*0.56), 0.085, 0.016, 8); origin_to(h, 0.74,0.875,s*0.56)
        into(cs, h); springs.append(h)
        into(cs, box("Spring Seat %d"%k, 0.73,0.78, 0.74,1.01, s*0.56-0.11, s*0.56+0.11, Z))
    # locking slide (push/turn button holds the outside sleeve)
    lk = grp("LockingBar"); into(lk, box("Locking Bar",-0.06,0.06, 0.20,1.55, 0.50,0.57, "Internal"))
    # ---- guarded latch, 2-3/4 backset, 1/2 throw
    lg = grp("Latch")
    hd = prism("Latchbolt", [(-2.45,0.56),(-2.76,0.56),(-3.25,0.93),(-3.25,1.19),(-2.45,1.19)], -0.14,0.40, St, "Z"); bevel(hd,0.035)
    stem = box("Latch Tail Bar",-2.50,-0.76, 0.83,0.92, -0.06,0.06, St); tee = box("Latch Tail Head",-0.80,-0.73, 0.72,1.03, -0.075,0.075, St)
    into(lg, hd, stem, tee, helix("Latch Spring",(-2.45,0.875,0.0),(-1.55,0.875,0.0),0.17,0.024,8))
    dg = grp("Deadlatch")
    pg = prism("Deadlock Plunger", [(-2.55,0.56),(-2.80,0.56),(-3.14,0.84),(-3.20,1.00),(-3.20,1.19),(-2.55,1.19)], -0.36,-0.18, St, "Z"); bevel(pg,0.025)
    into(dg, pg, box("Plunger Tail",-2.58,-1.75, 0.98,1.06, -0.31,-0.23, St))
    lc = grp("LatchCase")
    tube = cyl("Latch Tube","X",(0.875,0),0.50,-2.62,-1.02,Z,96); cut(tube, cyl("i","X",(0.875,0),0.455,-2.70,-1.10,Z,96), box("s",-1.2,-0.9, 0.78,0.97, -0.09,0.09, Z))
    front = box("Latch Front",-2.75,-2.594, 0.3125,1.4375, -1.125,1.125, "26D")
    cut(front, box("o",-3,-2.4, 0.54,1.21, -0.38,0.42, "26D"), *[cyl("o","X",(0.875,s*0.8125),0.10,-3,-2,"26D",32) for s in (1,-1)])
    fs = [screw("Latch Screw %d"%i,(-2.75,0.875,s*0.8125),"X",0.16,0.085,0.75,1) for i,s in enumerate((1,-1))]
    for o in [front]+fs:
        for v in o.data.vertices: v.co.x -= (v.co.y - 0.875*IN)*0.0625
    into(lc, tube, front, *fs)
    # ---- key-in-lever cylinder (outside)
    YF = -2.9375
    cy = cyl("Cylinder Body","Y",(0,0),0.497,YF+0.01,-1.55,"26D",96); cut(cy, cyl("bore","Y",(0,0),0.33,YF-0.1,-1.6,"26D",96))
    cut(cy, *[cyl("g","Y",(0,0),0.36,y,y+0.03,"26D",64) for y in (-2.2,-1.9)]); bevel(cy,0.015)
    into(ho, cy)
    pg_ = grp("CylinderPlug")
    pl = cyl("Cylinder Plug","Y",(0,0),0.325,YF,-1.62,"26D",96)
    cut(pl, prism("kw",[(x, z+0.09) for x,z in KEYWAY], YF-0.05, YF+0.35, "Keyway"))
    for f in pl.data.polygons:
        c = f.center
        if YF+0.003 < c.y/IN < YF+0.36 and math.hypot(c.x,c.z)/IN < 0.30:
            if len(pl.data.materials) < 2: pl.data.materials.append(mat("Keyway"))
            f.material_index = 1
    into(pg_, pl, box("Tailpiece",-0.09,0.09, -1.66,0.55, -0.03,0.03, St))
    # v02: cylinder spacer, parts manual A8287 item 7 (p.3), 10-1278 fixed core (p.13). The manual gives no size: estimate,
    # a ring behind the cylinder inside the outside sleeve.
    spc = cyl("Cylinder Spacer","Y",(0,0),0.395,-1.55,-1.47,"Internal",64); cut(spc, cyl("h","Y",(0,0),0.12,-1.7,-1.3,"Internal",32))
    into(ho, spc)
    # ---- push/turn button (inside)
    pb = grp("PushButton"); YB = 1.75+2.9375
    btn = cyl("Push Turn Button","Y",(0,0),0.40,YB-0.12,YB+0.20,"26D",96); bevel(btn,0.05,4)
    bar = box("Turn Grip",-0.30,0.30, YB+0.18,YB+0.30, -0.07,0.07, "26D"); bevel(bar,0.035,3)
    into(pb, btn, bar, cyl("Button Barrel","Y",(0,0),0.30,YB-0.9,YB-0.10,"Internal",48), box("Button Rod",-0.03,0.03, 0.95,YB-0.85, -0.09,0.09, St))
    # ---- strike (frame side, 1/8 gap), 4-7/8 x 1-1/4 curved lip
    sg = grp("Strike"); X0, X1 = -2.969, -2.875
    st = box("Strike Plate", X0,X1, 0.25,1.50, -2.4375,2.4375, "26D")
    lip = prism("Lip", [(X1,1.45),(X1,1.80),(-2.90,1.93),(-2.97,2.04),(-3.06,2.12),(-3.14,2.13),(-3.12,2.08),(-3.04,2.01),(-2.985,1.90),(X0,1.76),(X0,1.45)],
                -1.6875,1.6875, "26D","Z")
    boolean(st, lip, "UNION")
    cut(st, box("o",-3.3,-2.6, 0.53,1.22, -0.17,0.52, "26D"), *[cyl("o","X",(0.875,s*2.0625),0.12,-3.3,-2.6,"26D",32) for s in (1,-1)])
    into(sg, st, *[screw("Strike Screw %d"%i,(X1,0.875,s*2.0625),"X",0.19,0.108,0.75,-1) for i,s in enumerate((1,-1))])
    for n,loc,rz in (("MOUNT_LeverOutside",(0,0,0),0),("MOUNT_LeverInside",(0,1.75,0),180),("MOUNT_Cylinder",(0,YF,0),0)):
        e = empty(n, loc, root); e.rotation_euler.z = R(rz); G[n] = e
    for o in bpy.data.objects:
        if o.type == "MESH":
            for f in o.data.polygons: f.use_smooth = True
            o.data.set_sharp_from_angle(angle=R(35))
    animate(G, springs)
    return root, G

def animate(G, springs):
    sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, 200
    G["Deadlatch"].location.x += 0.325*IN; bpy.context.view_layer.update()     # held in by the strike, door closed
    def turn(n, vals):
        e = G[n]
        for f,v in vals: e.rotation_euler.y = R(v); e.keyframe_insert("rotation_euler", index=1, frame=f)
    def slide(o, i, vals):
        base = o.location[i]
        for f,v in vals: o.location[i] = base+v*IN; o.keyframe_insert("location", index=i, frame=f)
        o.location[i] = base
    inside = [(1,0),(10,0),(25,40),(40,0),(75,0),(85,40),(95,0)]
    turn("HubInside", inside)
    outside = [(1,0),(160,0),(175,40),(190,0)]
    turn("HubOutside", outside)
    # plug: key turn (110..140) plus riding along with the outside lever
    turn("CylinderPlug", [(1,0),(110,0),(125,90),(140,0),(160,0),(175,40),(190,0)])
    pull = [(1,0),(10,0),(25,1),(40,0),(75,0),(85,1),(95,0),(110,0),(125,1),(140,0),(160,0),(175,1),(190,0)]
    for n in ("Retractor","Latch"): slide(G[n], 0, [(f,0.5*v) for f,v in pull])
    for h in springs:
        for f,v in pull: h.scale.x = 1-0.9*v*0.9; h.keyframe_insert("scale", index=0, frame=f)
    # push button: push to lock (50), released by the inside lever (75..85); then push and turn to hold (145..158)
    slide(G["PushButton"], 1, [(45,0),(52,-0.2),(75,-0.2),(85,0),(145,0),(150,-0.2),(196,-0.2),(200,0)])
    turn("PushButton", [(1,0),(10,0),(25,40),(40,0),(75,0),(85,40),(95,0),(150,0),(158,90),(196,90),(200,0)])
    slide(G["LockingBar"], 1, [(45,0),(52,-0.16),(75,-0.16),(85,0),(145,0),(150,-0.16),(196,-0.16),(200,0)])
    sc.frame_set(1)

def export_js(path, stem):
    bpy.context.scene.frame_set(1); bpy.context.view_layer.update()
    groups = []
    for g in bpy.data.objects[ROOT].children:
        o0 = g.matrix_world.translation; parts = []
        for o in g.children:
            me = o.data; me.calc_loop_triangles(); M = o.matrix_world; N = M.to_3x3(); cn = me.corner_normals; byMat = {}
            for t in me.loop_triangles:
                d = byMat.setdefault(me.materials[t.material_index].name, ([],[],[],{}))
                for li, vi in zip(t.loops, t.vertices):
                    p = M @ me.vertices[vi].co - o0; n = (N @ cn[li].vector).normalized(); k = (vi,round(n.x,2),round(n.y,2),round(n.z,2))
                    if k not in d[3]:
                        d[3][k] = len(d[3]); d[0].extend([round(p.x/IN,4), round(p.z/IN,4), round(-p.y/IN,4)]); d[1].extend([round(n.x,3), round(n.z,3), round(-n.y,3)])
                    d[2].append(d[3][k])
            parts += [dict(name=o.name, m=m, p=d[0], n=d[1], i=d[2]) for m,d in byMat.items()]
        groups.append(dict(name=g.name, at=[round(o0.x/IN,4), round(o0.z/IN,4), round(-o0.y/IN,4)], parts=parts))
    mats = {k: dict(color=[round(c,3) for c in v[0]], metalness=v[1], roughness=v[2]) for k,v in MATS.items()}
    js = f"""// {stem}. Units: inches. +Y up. Outside door face = z 0, door runs to z -1.75. Spindle at x=0,y=0.
// RH seen from outside: lock edge -X, levers point +X. Internal shapes are estimates.
const GROUPS = {json.dumps(groups, separators=(",",":"))};
const MATS = {json.dumps(mats, separators=(",",":"))};
export function createLockSet(THREE) {{
  const mats = {{}};
  for (const [k,v] of Object.entries(MATS)) mats[k] = new THREE.MeshStandardMaterial({{ color: new THREE.Color().setRGB(...v.color), metalness: v.metalness, roughness: v.roughness }});
  const root = new THREE.Group(); root.name = '{stem}'; const groups = {{}};
  for (const G of GROUPS) {{
    const g = new THREE.Group(); g.name = G.name; g.position.set(...G.at); g.userData.home = g.position.clone(); groups[G.name] = g; root.add(g);
    for (const d of G.parts) {{
      const b = new THREE.BufferGeometry();
      b.setAttribute('position', new THREE.Float32BufferAttribute(d.p, 3));
      b.setAttribute('normal', new THREE.Float32BufferAttribute(d.n, 3));
      b.setIndex(d.i);
      const m = new THREE.Mesh(b, mats[d.m]); m.name = d.name; g.add(m);
    }}
  }}
  const D = Math.PI / 180;
  const slide = (n, axis, v) => {{ groups[n].position[axis] = groups[n].userData.home[axis] + v; }};
  const turn = (n, deg) => {{ groups[n].rotation.z = -deg * D; }};
  const retract = t => {{ slide('Latch', 'x', 0.5 * t); slide('Retractor', 'x', 0.5 * t); }};
  return {{ root, groups,
    setInsideLever(t) {{ turn('HubInside', 40 * t); turn('PushButton', 40 * t); retract(t); }},
    setOutsideLever(t) {{ turn('HubOutside', 40 * t); turn('CylinderPlug', 40 * t); retract(t); }},
    setKey(t) {{ turn('CylinderPlug', 90 * t); retract(t); }},
    setPushButton(push, twist = 0) {{ slide('PushButton', 'z', 0.2 * push); turn('PushButton', 90 * twist); slide('LockingBar', 'z', 0.16 * push); }},
    setCover(visible) {{ groups.Cap.visible = visible; }},
    mounts: {{ leverOutside: [0,0,0], leverInside: [0,0,-1.75] }},
  }};
}}
"""
    open(path,"w").write(js)
