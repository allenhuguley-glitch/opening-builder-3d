"""v04 (2026-12-15): mortise cylinder to the Sargent cylinder catalog 90106 (AADSS1004604) p.7: #41 = 1-1/8 length under
the head, body 1-5/32 dia, head 1-11/32 dia x 1/8. Two #41 cylinders must fit a 1-3/4 door (8238; A7772-8, MDI 1055246 p.2),
so the cam sits just behind the body at the case middle (y 0.805-0.865; an inside cylinder's cam mirrors to 0.885-0.945),
and the cylinder latch lever gets a tab that reaches both cam layers. The head stands on the collar
(no document gives it: collar 0.325 thick, set so the cam lands at the case middle). Nothing else changed.

v03 (2026-12-15): the working parts drive each other (person's x-ray check 12/15, docs/MORTISE-LOCKS.md).
Changed from v02, inside the case only (outside sizes, template and strike values unchanged):
- latch tail runs back over the hubs to a lug; each hub has its own finger that pushes the lug (no shared motion);
- each hub has a lug the locking piece stops (case hub only: the piece is in the case hub's layer) and a lobe that winds
  the spring cartridge; the latch spring sits between a seat in the case and the latchbolt;
- control hub has a radial slot that drives the locking piece's pin (thumbturn 90 deg = piece down beside the case hub lug);
  toggle spring runs from a post to the piece head and passes its dead point at mid travel;
- guard lever pivots on a pin: the guard bolt's last travel tips it up behind the latch tail (deadlocked); a hub or the key
  lifts it clear first;
- cylinder latch lever pivots above the control hub: the key cam lifts its pad, its nose pushes the latch tail ear;
- no keyframes: MECH below says which part moves with which mechanism value; families/mortise_mech.py bakes and checks it.

v02 (2026-12-13): v01 with the strike lip fixed to 3-3/8 long, centered on the strike, per strike template
AADSS1055593 (v01 had it 2.1 long, centered 0.67 below the strike center). Nothing else changed.

Sargent 8205 mortise lock set, RH, 26D. Inches. Door face (outside) Y=0, door Y 0..1.75; lever spindle x=z=0.
Lock edge -X, hinges +X (RH seen from outside). Dims: templates A8399 (bolts), 7057 (door prep), 7059B (turn),
strike AADSS1055593; parts per 8200 Lockbody Parts Manual A4741 p.2. Internal part shapes are estimates."""
import bpy, bmesh, math, json
from mathutils import Vector, Matrix
IN = 0.0254; R = math.radians
KEYWAY_SRC = globals().get("KEYWAY_SRC", __import__("os").path.expanduser("~/Documents/Claude Master/Projects/Sargent Lever Builder/trim_parts.py"))
exec(open(KEYWAY_SRC).read().split("def finish")[0].split("IN = 0.0254")[1])   # FINISHES, KEYWAY

MATS = {"26D": ((0.78,0.79,0.80),1,0.32), "Case Zinc": ((0.46,0.48,0.50),1,0.45), "Internal": ((0.62,0.57,0.42),1,0.40),
        "Stainless": ((0.70,0.70,0.69),1,0.30), "Spring": ((0.16,0.16,0.17),1,0.35), "Keyway": ((0.005,0.005,0.005),0,1.0),
        "Label": ((0.75,0.73,0.66),0,0.8)}
def mat(n):
    m = bpy.data.materials.get(n)
    if m: return m
    c, met, r = MATS[n]; m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*c,1); b.inputs["Metallic"].default_value = met; b.inputs["Roughness"].default_value = r
    return m

def link(o): bpy.context.scene.collection.objects.link(o); return o
def mk(name, bm, m):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat(m)); return link(bpy.data.objects.new(name, me))
def V(x,y,z): return Vector((x*IN, y*IN, z*IN))

def prism(name, pts, a0, a1, m, axis="Y"):
    """pts in the plane normal to axis: Y->(x,z), X->(y,z), Z->(x,y); extruded a0..a1."""
    f3 = {"Y": lambda p,a: V(p[0],a,p[1]), "X": lambda p,a: V(a,p[0],p[1]), "Z": lambda p,a: V(p[0],p[1],a)}[axis]
    bm = bmesh.new(); lo = [bm.verts.new(f3(p,a0)) for p in pts]; hi = [bm.verts.new(f3(p,a1)) for p in pts]
    bm.faces.new(lo); bm.faces.new(hi); n = len(pts)
    for i in range(n): bm.faces.new((lo[i], lo[(i+1)%n], hi[(i+1)%n], hi[i]))
    return mk(name, bm, m)
def box(name, x0,x1,y0,y1,z0,z1, m): return prism(name, [(x0,z0),(x1,z0),(x1,z1),(x0,z1)], y0, y1, m)
def circ(cx, cz, r, n=64, a0=0): return [(cx+r*math.cos(a0+2*math.pi*i/n), cz+r*math.sin(a0+2*math.pi*i/n)) for i in range(n)]
def cyl(name, axis, c, r, a0, a1, m, n=64): return prism(name, circ(c[0],c[1],r,n), a0, a1, m, axis)

def apply(o, md):
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier=md.name)
def boolean(a, b, op="DIFFERENCE", transfer=False):
    md = a.modifiers.new("b","BOOLEAN"); md.operation = op; md.solver = "EXACT"; md.object = b
    if transfer: md.material_mode = "TRANSFER"
    apply(a, md); bpy.data.objects.remove(b); return a
def bevel(o, w, seg=2):
    md = o.modifiers.new("v","BEVEL"); md.width = w*IN; md.segments = seg; md.limit_method = "ANGLE"; apply(o, md); return o
def cut(o, *tools):
    for t in tools: boolean(o, t)
    return o

def helix(name, p0, p1, r, wire, turns, m="Spring"):
    p0, p1 = V(*p0), V(*p1); d = p1-p0; L = d.length; z = d/L
    x = z.orthogonal().normalized(); y = z.cross(x)
    cu = bpy.data.curves.new(name,"CURVE"); cu.dimensions = "3D"; cu.bevel_depth = wire*IN; cu.bevel_resolution = 2; cu.use_fill_caps = True
    n = int(turns*14); s = cu.splines.new("POLY"); s.points.add(n)
    for i in range(n+1):
        t = i/n; a = 2*math.pi*turns*t; p = p0 + z*(L*t) + (x*math.cos(a)+y*math.sin(a))*r*IN
        s.points[i].co = (*p,1)
    o = link(bpy.data.objects.new(name+"_c", cu))
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o); me.materials.clear(); me.materials.append(mat(m)); return link(bpy.data.objects.new(name, me))

def screw(name, pos, axis, head_r, shank_r, length, sign, m="Stainless"):
    """Flat Phillips head; head face at pos; sign = direction the shank runs along axis."""
    u, v, a = (pos[0],pos[2],pos[1]) if axis=="Y" else (pos[1],pos[2],pos[0])
    h = cyl(name, axis, (u,v), head_r, a, a+sign*0.07, m, 32)
    for w,hh in ((head_r*1.1, head_r*0.22),(head_r*0.22, head_r*1.1)):
        cut(h, prism("t", [(u-w/2,v-hh/2),(u+w/2,v-hh/2),(u+w/2,v+hh/2),(u-w/2,v+hh/2)], a-sign*0.02, a+sign*0.04, m, axis))
    boolean(h, cyl("s", axis, (u,v), shank_r, a+sign*0.05, a+sign*length, m, 24), "UNION")
    return h

# ---------- groups ----------
def empty(name, loc=(0,0,0), parent=None):
    e = link(bpy.data.objects.new(name, None)); e.location = V(*loc); e.empty_display_size = 0.2*IN
    if parent: e.parent = parent
    return e
def into(g, *objs):
    bpy.context.view_layer.update()
    for o in objs:
        o.parent = g; o.matrix_parent_inverse = g.matrix_world.inverted()

def build():
    sc = bpy.context.scene; sc.unit_settings.system = "IMPERIAL"; sc.unit_settings.length_unit = "INCHES"
    root = empty("Sargent_8205_RH")
    G = {}
    def grp(n, loc=(0,0,0)): G[n] = empty(n, loc, root); return G[n]
    CASE_Y0, CASE_Y1 = 0.453, 1.297; XF, XB = -2.531, 1.344; ZB, ZT = -1.172, 4.797
    HX, BOLT = 0.422, 0.625
    # case tray (outside wall + rim) and cap (inside cover)
    def holes(y0, y1, cap=False):
        t = [cyl("h","Y",(0,0),0.40,y0,y1,"Case Zinc"), cyl("h","Y",(0,3.875),0.58,y0,y1,"Case Zinc"),
             cyl("h","Y",(0,2.469),0.31,y0,y1,"Case Zinc"), cyl("h","Y",(-HX,BOLT),0.19,y0,y1,"Case Zinc"),
             cyl("h","Y",(HX,-BOLT),0.19,y0,y1,"Case Zinc")]
        return t
    case = box("Case", XF,XB, CASE_Y0, CASE_Y1-0.08, ZB,ZT, "Case Zinc")
    cut(case, box("i", XF+0.001, XB-0.08, CASE_Y0+0.08, CASE_Y1, ZB+0.08, ZT-0.08, "Case Zinc"), *holes(0.3,0.7))
    SCREWS = [(-2.22,4.50),(1.02,4.50),(0.98,1.95),(-2.22,-0.88),(1.02,-0.88)]
    for x,z in SCREWS:
        b = cyl("boss","Y",(x,z),0.13,CASE_Y0+0.07,CASE_Y1-0.08,"Case Zinc",32)
        boolean(case, b, "UNION"); cut(case, cyl("h","Y",(x,z),0.07,0.7,1.3,"Case Zinc",24))
    ring = cyl("r","Y",(0,3.875),0.70,CASE_Y0+0.07,0.72,"Case Zinc"); cut(ring, cyl("h","Y",(0,3.875),0.57,0.4,0.8,"Case Zinc"))
    boolean(case, ring, "UNION")
    capg = grp("Cap")
    cap = box("Cap Plate", XF,XB, CASE_Y1-0.08, CASE_Y1, ZB,ZT, "Case Zinc")
    cut(cap, *holes(1.1,1.4))
    for x,z in SCREWS: cut(cap, cyl("h","Y",(x,z),0.085,1.1,1.4,"Case Zinc",24))
    into(capg, cap, *[screw("Cap Screw %d"%i, (x,CASE_Y1,z), "Y", 0.135, 0.07, 0.44, -1) for i,(x,z) in enumerate(SCREWS)])
    cs = grp("Case_Group"); into(cs, case)
    # lock front + armor front, 1/8 in 2 bevel
    FZ = 1.797
    def front(name, x0, x1, m, mount_r, armor_r):
        o = box(name, x0,x1, 0.25,1.50, FZ-4, FZ+4, m)
        cut(o, box("o",-3,-2, 0.55,1.20, 0.93,1.98, m), box("o",-3,-2, 0.55,1.20, 0.425,0.795, m),
            cyl("o","X",(0.875,3.875),0.11,-3,-2,m,24))
        for dz in (3.625,-3.625): cut(o, cyl("o","X",(0.875,FZ+dz),mount_r,-3,-2,m,32))
        for dz in (3.1875,-3.1875): cut(o, cyl("o","X",(0.875,FZ+dz),armor_r,-3,-2,m,32))
        return o
    fg = grp("Front"); lf = front("Lock Front", -2.69, XF, "Case Zinc", 0.19, 0.06)
    af = front("Armor Front", -2.75, -2.69, "26D", 0.19, 0.12)
    ms = [screw("Front Mount Screw %d"%i, (-2.69,0.875,FZ+dz), "X", 0.185, 0.108, 0.75, 1) for i,dz in enumerate((3.625,-3.625))]
    ars = [screw("Armor Screw %d"%i, (-2.75,0.875,FZ+dz), "X", 0.12, 0.055, 0.30, 1) for i,dz in enumerate((3.1875,-3.1875))]
    for o in [lf, af] + ms + ars:
        mw = o.matrix_world
        for v in o.data.vertices: v.co.x -= (v.co.y - 0.875*IN)*0.0625
    into(fg, lf, *ms); ag = grp("Armor"); into(ag, af, *ars)
    # ---- v03 (12/15): the working parts are laid out so each one drives the next (x-ray check 12/15) ----
    # Layers through the case (Y): locking piece 0.54-0.60 | case hub 0.545-0.80 (finger 0.62-0.79) | latch tail 0.62-1.175 |
    # cap hub 0.95-1.205 (finger 0.96-1.09) | cylinder latch lever + key cam 1.09-1.19. Every contact point below is an estimate
    # (the parts manual draws the parts but gives no sizes); sizes are chosen so the parts drive each other when animated.
    def spring(name, a, b, r, wire, turns, parent):
        """Coil from a (fixed seat) toward b, built along its own X axis so the program can stretch it (origin at a)."""
        d = Vector((b[0]-a[0], 0, b[2]-a[2])); L0 = d.length
        o = helix(name, (0,0,0), (L0,0,0), r, wire, turns)
        o.location = V(*a); o.rotation_euler.y = math.atan2(-d.z, d.x); into(parent, o)
        MECH_L0[name] = L0
        return o
    # latchbolt (bevel faces outside, -Y), 3/4 throw; tail = retractor the hubs and the cylinder latch lever push
    lg = grp("Latch")
    head = prism("Latchbolt", [(-2.05,0.575),(-2.75,0.575),(-3.50,0.99),(-3.50,1.175),(-2.05,1.175)], 0.955, 1.955, "Stainless", "Z")
    bevel(head, 0.04)
    tail = box("Latch Tail", -0.92,-0.84, 0.62,1.05, 1.33,1.76, "Stainless")                       # plate on the shaft end
    boolean(tail, box("ear", -0.92,-0.84, 1.04,1.175, 1.33,1.58, "Stainless"), "UNION")            # cylinder latch lever pushes here
    boolean(tail, box("tab", -0.92,-0.84, 0.54,0.63, 1.30,1.42, "Stainless"), "UNION")             # the guard lever blocks this
    boolean(tail, box("bar", -0.92,0.26, 0.62,1.05, 1.66,1.80, "Stainless"), "UNION")              # runs back over the hubs
    boolean(tail, box("lug", 0.14,0.26, 0.62,1.05, 1.15,1.80, "Stainless"), "UNION")               # hub fingers push this face
    into(lg, head, cyl("Latch Shaft","X",(0.875,1.453),0.07,-2.1,-0.86,"Stainless",24), tail)
    seat = box("Latch Seat", -1.02,-0.94, 0.65,1.08, 1.25,1.66, "Case Zinc"); cut(seat, cyl("h","X",(0.875,1.453),0.09,-1.1,-0.9,"Case Zinc",24))
    into(cs, seat)
    spring("Latch Spring", (-1.02,0.875,1.453), (-2.05,0.875,1.453), 0.17, 0.022, 6, cs)
    # auxiliary deadlatch (guard bolt), 1/2 throw; shown held in by the strike (door closed)
    dg = grp("Deadlatch")
    gb = prism("Guard Bolt", [(-2.3,0.60),(-2.85,0.60),(-3.04,0.66),(-3.18,0.80),(-3.25,1.00),(-3.25,1.15),(-2.3,1.15)], 0.44, 0.78, "Stainless", "Z")
    bevel(gb, 0.03)
    gt = box("Guard Bolt Tail", -2.32,-1.55, 0.80,0.95, 0.52,0.70, "Stainless")
    boolean(gt, box("pin", -1.53,-1.50, 0.54,0.80, 0.56,0.66, "Stainless"), "UNION")     # v03: holds the guard lever down when out
    into(dg, gb, gt)
    dg.location.x += 0.375*IN
    spring("Guardbolt Spring", (-0.75,0.875,0.61), (-1.125,0.875,0.61), 0.085, 0.02, 6, cs)
    into(cs, box("Guard Spring Stop", -0.75,-0.68, 0.533,1.0, 0.45,0.77, "Case Zinc"))
    # guard lever (Sargent patent US 5,678,870, guard lever 180 / spring 182): its spring tips it up behind the latch tail
    # tab whenever the guard bolt is held in (door closed), so the latchbolt cannot be pushed in; the extended guard bolt
    # holds it down (the pin on the guard bolt tail pushes its foot), and the retractor lifts it clear before the latch
    # moves (patent: plate 69 seats in indentation 200). Shapes and contact points: no document gives them.
    GP = (-1.45, 0.86)
    gl = prism("Guard Lever", [(-1.56,0.55),(-1.49,0.55),(-1.49,0.74),(-1.40,0.79),(-0.71,1.17),(-0.71,1.42),(-0.82,1.42),(-0.82,1.30),
                               (-1.25,0.91),(-1.55,0.92),(-1.56,0.80)], 0.54,0.60, "Internal")
    cut(gl, cyl("h","Y",GP,0.045,0.5,0.8,"Internal",24))
    into(cs, gl, cyl("Guard Pivot","Y",GP,0.04,0.533,0.62,"Case Zinc",24))
    spring("Guard Lever Spring", (-1.40,0.57,0.70), (-1.20,0.57,0.70), 0.03, 0.012, 4, cs)
    # hubs: case hub = outside lever, cap hub = inside lever; each has its own finger, lug and return lobe
    def hub(name, y0, y1, boss_y, arm_y):
        h = cyl(name,"Y",(0,0),0.42,y0,y1,"Internal")
        boolean(h, cyl("b","Y",(0,0),0.37, min(boss_y), max(boss_y), "Internal"), "UNION")
        boolean(h, box("finger", -0.06,0.06, arm_y[0],arm_y[1], 0.30,1.62, "Internal"), "UNION")     # pushes the latch tail lug
        boolean(h, box("lobe", 0.36,0.50, arm_y[0],arm_y[1], 0.45,0.62, "Internal"), "UNION")       # winds the spring cartridge
        boolean(h, box("lug", 0.07,0.27, y0,y1, 0.36,0.52, "Internal"), "UNION")                    # the locking piece stops this
        cut(h, box("sq", -0.165,0.165, 0.2,1.6, -0.165,0.165, "Internal"))
        return h
    ho = grp("HubOutside"); into(ho, hub("Case Hub", 0.545,0.800, (0.453,0.60), (0.62,0.79)))
    hi = grp("HubInside"); into(hi, hub("Cap Hub", 0.950,1.205, (1.15,1.297), (0.96,1.09)))
    sp = cyl("Hub Spacer","Y",(0,0),0.40,0.805,0.945,"Internal"); cut(sp, cyl("h","Y",(0,0),0.24,0.7,1.1,"Internal"))
    into(cs, sp)
    into(ho, box("Outside Spindle", -0.16,0.16, -0.05,0.79, -0.16,0.16, "Stainless"))
    into(hi, box("Inside Spindle", -0.16,0.16, 0.96,1.80, -0.16,0.16, "Stainless"))
    # spring cartridge (lever return): the hub lobes push the cartridge pin's head; the coil is seated at the back
    pin = cyl("Cartridge Pin","X",(0.875,0.45),0.07,0.51,0.95,"Internal",24)
    boolean(pin, cyl("d","X",(0.875,0.45),0.22,0.51,0.56,"Internal",32), "UNION")
    into(cs, pin, box("Cartridge Seat", 1.14,1.262, 0.65,1.10, 0.15,0.75, "Internal"))
    cut(bpy.data.objects["Cartridge Seat"], cyl("h","X",(0.875,0.45),0.08,1.1,1.3,"Internal",24))
    spring("Spring Cartridge Coil", (1.14,0.875,0.45), (0.56,0.875,0.45), 0.17, 0.03, 5, cs)
    # control hub + locking piece: the thumbturn (or key) turns the control hub; its slot drives the locking piece pin,
    # which slides the piece down beside the case hub lug (outside lever stopped) or up clear of it; toggle spring snaps it
    ch = grp("ControlHub", (0,0.875,2.469))
    c = cyl("Control Hub","Y",(0,2.469),0.30,0.60,1.08,"Internal")
    cut(c, box("slot", -0.05,0.05, 0.9,1.3, 2.469-0.17, 2.469+0.17, "Internal"))
    rs = prism("pinslot", [(0.12*math.cos(R(45))-0.055*math.sin(R(45)), 2.469+0.12*math.sin(R(45))+0.055*math.cos(R(45))),
                           (0.40*math.cos(R(45))-0.055*math.sin(R(45)), 2.469+0.40*math.sin(R(45))+0.055*math.cos(R(45))),
                           (0.40*math.cos(R(45))+0.055*math.sin(R(45)), 2.469+0.40*math.sin(R(45))-0.055*math.cos(R(45))),
                           (0.12*math.cos(R(45))+0.055*math.sin(R(45)), 2.469+0.12*math.sin(R(45))-0.055*math.cos(R(45)))], 0.55,0.70, "Internal")
    cut(c, rs); into(ch, c)
    lp = grp("LockingPiece")
    p = box("Locking Piece", 0.29,0.44, 0.54,0.60, 0.74,2.62, "Stainless")
    boolean(p, box("head", 0.12,0.44, 0.54,0.60, 2.58,2.76, "Stainless"), "UNION")
    boolean(p, cyl("pin","Y",(0.2,2.669),0.045,0.54,0.68,"Stainless",24), "UNION")
    cut(p, box("guide", 0.335,0.395, 0.5,0.7, 1.90,2.40, "Stainless"))
    into(lp, p); into(cs, cyl("Locking Guide Pin","Y",(0.365,1.95),0.025,0.533,0.62,"Case Zinc",16),
                     cyl("Toggle Post","Y",(0.85,2.469),0.05,0.533,0.62,"Case Zinc",24))
    spring("Toggle Spring", (0.85,0.57,2.469), (0.44,0.57,2.669), 0.03, 0.01, 6, cs)
    # cylinder retainer; cylinder latch lever: the key cam lifts its pad, its nose pushes the latch tail ear
    CP = (-0.45, 3.20)
    into(cs, cyl("Cylinder Retainer","X",(0.875,3.875),0.085,-2.531,-0.575,"Stainless",24),
         box("Retainer Block", -1.55,-1.30, 0.533,1.00, 3.70,4.05, "Internal"),
         cyl("Lever Spacer","Y",CP,0.10,0.533,1.10,"Internal",32))
    cl = grp("CylinderLever", (CP[0],1.15,CP[1]))
    # v04: arm kept below the cylinder bore over its whole swing (an inside cylinder passes through this layer on 8238); the pad
    # is a tab in the gap between the two cylinders (y 0.82-0.93), joined to the arm by a bridge at the far end
    l = prism("Cylinder Latch Lever", [(-1.20,1.36),(-0.94,1.36),(-0.94,1.46),(-1.02,1.46),(-0.40,2.90),(0.80,2.92),(0.88,2.92),(0.88,3.44),
                                       (0.80,3.44),(0.80,3.06),(0.45,2.99),(0.0,2.99),(-0.26,3.08),(-0.36,3.34),(-0.58,3.34),(-0.62,3.10)],
              1.10,1.19, "Internal")
    boolean(l, prism("tab", [(0.40,3.38),(0.88,3.38),(0.88,3.44),(0.46,3.44)], 0.82,0.93, "Internal"), "UNION")
    boolean(l, prism("bridge", [(0.80,3.38),(0.88,3.38),(0.88,3.44),(0.80,3.44)], 0.92,1.11, "Internal"), "UNION")
    cut(l, cyl("h","Y",CP,0.105,1.0,1.3,"Internal",32)); into(cl, l)
    into(cs, helix("Classroom Spring", (CP[0],0.95,CP[1]), (CP[0],1.09,CP[1]), 0.15, 0.022, 3))
    into(cs, cyl("Catch Screw","Z",(-0.9,0.875),0.09,ZB-0.03,ZB+0.20,"Stainless",24))
    lab = box("Body Label", XB-0.02, XB+0.006, 0.447, 1.303, 2.65,3.65, "Label"); into(capg, lab)
    # mortise cylinder (outside), traced keyway
    cg = grp("Cylinder"); yf = -0.45; yb = -0.325; ye = 0.80   # head front, head back (on the collar), body end (v04)
    body = cyl("Cylinder Body","Y",(0,3.875),0.578,yb,ye,"26D",128)   # 1-5/32 dia, 1-1/8 under the head (catalog 90106 p.7)
    # v04: thread grooves not drawn (the boolean left paper-thin slivers that broke the inside test; threads are not dimensioned)
    boolean(body, cyl("head","Y",(0,3.875),0.672,yf+0.0,yb+0.001,"26D",128), "UNION")   # head 1-11/32 dia x 1/8
    cut(body, cyl("bore","Y",(0,3.875),0.335,yf-0.1,ye+0.1,"26D",96)); bevel(body,0.02)
    collar = cyl("Cylinder Ring","Y",(0,3.875),0.72,yb,0.01,"26D",128); cut(collar, cyl("h","Y",(0,3.875),0.59,-0.6,0.2,"26D",96)); bevel(collar,0.06,4)
    into(cg, body, collar)
    plug = grp("CylinderPlug", (0,0.3,3.875))
    pl = cyl("Cylinder Plug","Y",(0,3.875),0.325,yf,ye,"26D",96)
    cut(pl, prism("kw", [(x, 3.875+z+0.09) for x,z in KEYWAY], yf-0.05, yf+0.30, "Keyway"))
    for f in pl.data.polygons:
        c_ = f.center; y = c_.y/IN; rr = math.hypot(c_.x/IN, c_.z/IN-3.875)
        if yf+0.003 < y < yf+0.31 and rr < 0.30:
            if len(pl.data.materials) < 2: pl.data.materials.append(mat("Keyway"))
            f.material_index = 1
    cam = prism("Cylinder Cam", [(-0.09,3.93),(0.09,3.93),(0.07,3.30),(-0.07,3.30)], ye+0.005, ye+0.015, "Stainless")   # v04: thin arm behind the body,
    boolean(cam, prism("tooth", [(-0.07,3.36),(0.07,3.36),(0.07,3.30),(-0.07,3.30)], ye+0.005, ye+0.065, "Stainless"), "UNION")  # tooth reaches the lever tab
    into(plug, pl, cam)
    # thumbturn (inside), 130 series turn on 1-1/2 rose
    TZ = 2.469; tr = grp("TurnRose")
    rs = cyl("Turn Rose","Y",(0,TZ),0.75,1.75,1.93,"26D",128); cut(rs, cyl("h","Y",(0,TZ),0.20,1.6,2.0,"26D")); bevel(rs,0.07,5)
    into(tr, rs, *[screw("Turn Screw %d"%i, (sx*0.5,1.935,TZ+0.125), "Y", 0.085, 0.045, 0.40, -1) for i,sx in enumerate((-1,1))])
    tg = grp("Thumbturn", (0,1.93,TZ))
    up = [(0.135*math.cos(a), TZ+0.53+0.135*math.sin(a)) for a in [math.pi*i/16 for i in range(17)]]
    lo = [(0.245*math.cos(a), TZ-0.18+0.245*math.sin(a)) for a in [math.pi+math.pi*i/20 for i in range(21)]]
    pad = prism("Turn Paddle", up+lo, 2.00,2.42, "26D"); bevel(pad,0.09,4)
    boolean(pad, cyl("st","Y",(0,TZ),0.19,1.80,2.05,"26D"), "UNION")
    into(tg, pad, box("Turn Spindle", -0.04,0.04, 0.95,1.85, TZ-0.15,TZ+0.15, "Stainless"))
    # ANSI curved-lip strike on the frame face (1/8 gap), 4-7/8 x 1-1/4
    sg = grp("Strike"); SZ = FZ+0.375; X0, X1 = -2.969, -2.875
    st = box("Strike Plate", X0,X1, 0.25,1.50, SZ-2.4375, SZ+2.4375, "26D")
    lip = prism("Lip", [(X1,1.45),(X1,1.80),(-2.90,1.93),(-2.97,2.04),(-3.06,2.12),(-3.14,2.13),(-3.12,2.08),(-3.04,2.01),(-2.985,1.90),(X0,1.76),(X0,1.45)],
                SZ-1.6875, SZ+1.6875, "26D", "Z")   # v02: lip 3-3/8 long, centered on the strike (strike template AADSS1055593)
    boolean(st, lip, "UNION")
    cut(st, box("o",-3.3,-2.6, 0.53,1.22, 0.74,2.06, "26D"), *[cyl("o","X",(0.875,SZ+dz),0.12,-3.3,-2.6,"26D",32) for dz in (2.0625,-2.0625)])
    into(sg, st, *[screw("Strike Screw %d"%i, (X1,0.875,SZ+dz), "X", 0.19, 0.108, 0.75, -1) for i,dz in enumerate((2.0625,-2.0625))])
    # mount points for trim
    for n,loc,rz in (("MOUNT_LeverOutside",(0,0,0),0),("MOUNT_LeverInside",(0,1.75,0),180),("MOUNT_Cylinder",(0,0,3.875),0),("MOUNT_Turn",(0,1.75,TZ),180)):
        e = empty(n, loc, root); e.rotation_euler.z = R(rz); G[n] = e
    for o in bpy.data.objects:
        if o.type == "MESH":
            for f in o.data.polygons: f.use_smooth = True
            o.data.set_sharp_from_angle(angle=R(35))
    return root, G

def animate(G):
    sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, 140
    def key(name, path, vals):
        e = G[name]; base = e.location.copy()
        for f,v in vals:
            if path == "ry": e.rotation_euler.y = R(v); e.keyframe_insert("rotation_euler", index=1, frame=f)
            else:
                i = "xyz".index(path); e.location[i] = base[i]+v*IN; e.keyframe_insert("location", index=i, frame=f)
        sc.frame_set(1)
    seq = [(1,0),(10,0),(25,1),(40,0)]
    key("HubInside","ry",[(f,30*v) for f,v in seq])                                   # inside lever
    key("Latch","x",[(f,0.75*v) for f,v in seq]+[(90,0),(110,0.75),(125,0)])        # + key
    G["Deadlatch"].location.x += 0.375*IN                                        # held in by the strike, door closed
    key("ControlHub","ry",[(50,0),(60,45),(75,45),(85,0)])                          # thumbturn locks outside
    key("Thumbturn","ry",[(50,0),(60,90),(75,90),(85,0)])
    key("LockingPiece","z",[(50,0),(60,-0.11),(75,-0.11),(85,0)])
    key("CylinderPlug","ry",[(90,0),(110,100),(125,0)])
    key("CylinderLever","ry",[(90,0),(110,-17),(125,0)])
    sc.frame_set(1)

MECH_L0 = {}   # spring name -> built length (inches), filled by build()
TZ0, CZ0, GP0, CP0 = 2.469, 3.875, (-1.45, 0.86), (-0.45, 3.20)
def _pin_dz(L):
    """Locking piece travel: its pin rides the control hub's radial slot (slot at 45 deg, pin on the line x = 0.2)."""
    return 0.2 * (math.tan(math.radians(45 - 90 * L)) - 1)
def _cart_push(deg):
    """Cartridge pin travel: the hub lobe corner (0.50, 0.62) against the pin head face at x = 0.51."""
    a = math.radians(deg); return max(0.0, 0.50 * math.cos(a) + 0.62 * math.sin(a) - 0.51)
MECH = {
    # part (name prefix): (mechanism value, kind, ...). Kinds: rot (pivot x,z; deg per unit) | rotf (pivot; f(v) deg) |
    # slide (inches per unit) | slidef (f(v) -> dx,dy,dz) | spring (fixed end; f(v) -> moving end x,y,z)
    "Case Hub": ("hub_out", "rot", (0, 0), 1.0), "Outside Spindle": ("hub_out", "rot", (0, 0), 1.0),
    "Cap Hub": ("hub_in", "rot", (0, 0), 1.0), "Inside Spindle": ("hub_in", "rot", (0, 0), 1.0),
    "Latchbolt": ("retract", "slide", (0.75, 0, 0)), "Latch Shaft": ("retract", "slide", (0.75, 0, 0)),
    "Latch Tail": ("retract", "slide", (0.75, 0, 0)),
    "Latch Spring": ("retract", "spring", (-1.02, 0.875, 1.453), lambda v: (-2.05 + 0.75 * v, 0.875, 1.453)),
    "Cartridge Pin": ("hub_max", "slidef", lambda d: (_cart_push(d), 0, 0)),
    "Spring Cartridge Coil": ("hub_max", "spring", (1.14, 0.875, 0.45), lambda d: (0.56 + _cart_push(d), 0.875, 0.45)),
    "Control Hub": ("lock", "rot", (0, TZ0), 90.0), "Turn Spindle": ("lock", "rot", (0, TZ0), 90.0),
    "Turn Paddle": ("lock", "rot", (0, TZ0), 90.0),
    "Locking Piece": ("lock", "slidef", lambda L: (0, 0, _pin_dz(L))),
    "Toggle Spring": ("lock", "spring", (0.85, 0.57, TZ0), lambda L: (0.44, 0.57, 2.669 + _pin_dz(L))),
    "Cylinder Plug": ("key", "rot", (0, CZ0), -1.0), "Cylinder Cam": ("key", "rot", (0, CZ0), -1.0),
    "Inside Cylinder Plug": ("key_in", "rot", (0, CZ0), -1.0), "Inside Cylinder Cam": ("key_in", "rot", (0, CZ0), -1.0),
    "Cylinder Latch Lever": ("keylever", "rot", CP0, -1.0), "Classroom Spring": ("keylever", "rot", CP0, -0.5),
    "Guard Bolt": ("door", "slide", (-0.375, 0, 0)), "Guard Bolt Tail": ("door", "slide", (-0.375, 0, 0)),
    "Guardbolt Spring": ("door", "spring", (-0.75, 0.875, 0.61), lambda v: (-1.125 - 0.375 * v, 0.875, 0.61)),
    "Guard Lever": ("deadlock", "rotf", GP0, lambda v: 12.0 * (1 - v)),
    "Guard Lever Spring": ("deadlock", "spring", (-1.20, 0.57, 0.70), lambda v: (-1.40 - 0.03 * (1 - v), 0.57, 0.70 + 0.04 * (1 - v))),
}
# geometry the mechanism rule needs (families/mortise_mech.py solves the tables from these)
MECH_GEOM = {
    "lever_max": 30.0, "turn_deg": 90.0, "key_lock": 30.0, "key_max": 110.0, "throw": 0.75,
    "hub_finger": (0.06, 1.62), "hub_lug_face": 0.14,                       # finger corner (x, z) and latch tail lug face x
    "stop_face": 0.29, "hub_stop_corners": [(0.27, 0.36), (0.27, 0.52)],    # locking piece face x, case hub lug corners
    "cam_tip": 0.575, "cam_half_width": 0.07, "lever_pivot": CP0, "lever_pad": ((0.40, 3.38), (0.80, 3.38)),
    "lever_nose": (-0.94, 1.36), "tail_ear_face": -0.92, "trip": 0.04,
}

def export_js(path, stem):
    bpy.context.scene.frame_set(1); bpy.context.view_layer.update()
    root = bpy.data.objects["Sargent_8205_RH"]
    groups = []
    for g in root.children:
        o0 = g.matrix_world.translation
        parts = []
        for o in g.children:
            me = o.data; me.calc_loop_triangles(); M = o.matrix_world; N = M.to_3x3(); cn = me.corner_normals
            byMat = {}
            for t in me.loop_triangles:
                d = byMat.setdefault(me.materials[t.material_index].name, ([],[],[],{}))
                for li, vi in zip(t.loops, t.vertices):
                    p = M @ me.vertices[vi].co - o0; n = (N @ cn[li].vector).normalized()
                    k = (vi, round(n.x,2), round(n.y,2), round(n.z,2))
                    if k not in d[3]:
                        d[3][k] = len(d[3]); d[0].extend([round(p.x/IN,4), round(p.z/IN,4), round(-p.y/IN,4)]); d[1].extend([round(n.x,3), round(n.z,3), round(-n.y,3)])
                    d[2].append(d[3][k])
            for m,d in byMat.items(): parts.append(dict(name=o.name, m=m, p=d[0], n=d[1], i=d[2]))
        groups.append(dict(name=g.name, at=[round(o0.x/IN,4), round(o0.z/IN,4), round(-o0.y/IN,4)], parts=parts))
    mats = {k: dict(color=[round(c,3) for c in v[0]], metalness=v[1], roughness=v[2]) for k,v in MATS.items()}
    js = f"""// {stem}. Units: inches. +Y up. Outside door face = z 0, door runs to z -1.75. Lever spindle at x=0,y=0.
// RH seen from outside: lock edge -X, hinges +X. Internal part shapes are estimates from the parts-manual exploded view.
const GROUPS = {json.dumps(groups, separators=(",",":"))};
const MATS = {json.dumps(mats, separators=(",",":"))};
export function createLockSet(THREE) {{
  const mats = {{}};
  for (const [k,v] of Object.entries(MATS)) mats[k] = new THREE.MeshStandardMaterial({{ color: new THREE.Color().setRGB(...v.color), metalness: v.metalness, roughness: v.roughness }});
  const root = new THREE.Group(); root.name = '{stem}';
  const groups = {{}};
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
  const D = Math.PI / 180, slide = (n, axis, v) => {{ groups[n].position[axis] = groups[n].userData.home[axis] + v; }};
  const turn = (n, deg) => {{ groups[n].rotation.z = -deg * D; }};
  return {{ root, groups,
    setInsideLever(t) {{ turn('HubInside', 30 * t); slide('Latch', 'x', 0.75 * t); }},
    setOutsideLever(t) {{ turn('HubOutside', 30 * t); slide('Latch', 'x', 0.75 * t); }},
    setThumbturn(t) {{ turn('Thumbturn', 90 * t); turn('ControlHub', 45 * t); slide('LockingPiece', 'y', -0.11 * t); }},
    setKey(t) {{ turn('CylinderPlug', 100 * t); turn('CylinderLever', -17 * t); slide('Latch', 'x', 0.75 * t); }},
    setCap(visible) {{ groups.Cap.visible = visible; }},
    mounts: {{ leverOutside: [0,0,0], leverInside: [0,0,-1.75], cylinder: [0,3.875,0], turn: [0,2.469,-1.75] }},
  }};
}}
"""
    open(path,"w").write(js)

def pair(lnl_blend):
    """Call after build(): put the LNL lever and rose on both sides (the source model is left-handed, so it is mirrored)."""
    sc = bpy.context.scene
    with bpy.data.libraries.load(lnl_blend, link=False) as (a,b): b.objects = ["L Lever","LN Rose"]
    lever, rose = b.objects
    for o in (lever, rose): link(o)
    bpy.context.view_layer.update()
    def baked(o, name, M):
        me = o.data.copy(); me.transform(o.matrix_world); me.transform(M)
        if M.determinant() < 0: me.flip_normals()
        me.materials.clear(); me.materials.append(mat("26D"))
        for f in me.polygons: f.material_index = 0; f.use_smooth = True
        n = link(bpy.data.objects.new(name, me))
        if len(me.polygons) > 40000:
            md = n.modifiers.new("d","DECIMATE"); md.ratio = 30000/len(me.polygons); apply(n, md)
        return n
    mir = Matrix.Scale(-1,4,(1,0,0)); ins = Matrix.Translation((0,1.75*IN,0)) @ Matrix.Scale(-1,4,(0,1,0))
    lo = baked(lever,"Lever Outside LNL",mir); li = baked(lever,"Lever Inside LNL",ins@mir)
    ro = baked(rose,"Rose Outside",mir); ri = baked(rose,"Rose Inside",ins@mir)
    for o in (lever, rose): bpy.data.objects.remove(o)
    trim = empty("Trim", (0,0,0), bpy.data.objects["Sargent_8205_RH"])
    into(trim, ro, ri); into(bpy.data.objects["HubOutside"], lo); into(bpy.data.objects["HubInside"], li)
    h = bpy.data.objects["HubOutside"]; la = bpy.data.objects["Latch"]; sc.frame_set(1); x0 = la.location.x
    for f,v in ((1,0),(130,0),(135,1),(140,0)):
        h.rotation_euler.y = R(30*v); h.keyframe_insert("rotation_euler", index=1, frame=f)
    for f,v in ((130,0),(135,0.75),(140,0)):
        la.location.x = x0+v*IN; la.keyframe_insert("location", index=0, frame=f)
    sc.frame_set(1)
