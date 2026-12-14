"""Corbin Russwin ML2000 levers. Catalog 45300 03/24. Inches; door face Y=0, trim toward -Y; hub x=z=0.
Outlines traced from catalog photos (points = 4x photo pixels) and unprojected with camera yaw PSI, pitch TH.
Catalog dims: length, projection, A rose 2-1/4. ESTIMATES: blade depth t, shank/tube dia, rose profile, radii.
Run in Blender: exec(open(path).read()); build("Newport","RH")
"""
import bpy, bmesh, math, json, os
import numpy as np
from mathutils import Vector, Matrix
BASE = "/Users/allenhuguley/Documents/Claude Master/Projects"
PROJ = BASE + "/Corbin Russwin Mortise Levers"
exec(open(BASE + "/Sargent Lever Builder/trim_parts.py").read())
PSI, TH = math.radians(25), math.radians(16)
ROSE_D, ROSE_T = 2.25, 0.36

def P(s, dy=0):
    return [(float(a.split(",")[0])/4, (float(a.split(",")[1])-dy)/4) for a in s.split()]

# rose: photo box (x0,x1,y0,y1) in 4x px
S = {
 "Lustra":    dict(L=5.125, proj=2.5,    page=22, rose=(11,421,11,438), tube=0.75, ret="u"),
 "Regis":     dict(L=4.875, proj=2.5,    page=24, rose=(10,456,13,473), tube=0.75, ret=None),
 "Citation":  dict(L=4.375, proj=2.625,  page=26, rose=(10,412,12,430), rs=0.47, t=(0.55,0.28), ret=None,
    top=P("360,232 420,220 500,222 600,210 700,197 800,185 900,175 1000,165 1055,162"),
    bot=P("320,375 400,408 480,415 600,408 700,395 800,380 900,360 1000,335 1050,315")),
 "Newport":   dict(L=4.8125, proj=2.625, page=28, rose=(10,412,11,428), rs=0.46, t=(0.42,0.28), ret="tight", trim=0.019,
    top=P("450,765 600,755 700,747 800,735 900,723 960,716 1005,700", 520),
    bot=P("450,945 600,930 700,912 800,890 900,872 960,858 1010,840", 520)),
 "Armstrong": dict(L=4.5, proj=2.625,    page=30, rose=(11,458,12,475), rs=0.46, t=(0.46,0.3), ret=None,
    top=P("470,272 600,258 700,246 800,235 900,224 1000,212 1100,196 1180,185"),
    bot=P("480,466 600,452 700,433 800,412 900,390 1000,366 1100,343 1175,322")),
 "Dirke":     dict(L=4.5, proj=2.5625,   page=32, rose=(10,458,11,475), rs=0.40, z0=(0.46,-0.42), t=(0.55,0.16), ret=None, handed=True,
    top=P("450,748 550,718 650,705 750,692 850,690 950,705 1050,727 1140,765", 520),
    bot=P("420,930 460,910 500,885 550,868 600,862 700,830 800,808 900,795 1000,790 1100,785 1145,775", 520)),
 "Essex":     dict(L=4.625, proj=2.375,  page=34, rose=(11,458,12,475), rs=0.45, t=(0.5,0.24), ret="tight", trim=0.031,
    top=P("430,262 480,248 600,236 700,228 800,222 900,216 1000,212 1100,230"),
    crease=P("430,265 480,285 560,300 700,285 800,275 900,265 1000,255 1100,245"),
    bot=P("430,445 480,420 560,383 700,360 800,340 900,322 1000,300 1100,280 1140,270")),
 "Princeton": dict(L=5.25, proj=2.5,     page=36, rose=(10,468,11,492), rs=0.46, z0=(0.48,-0.56), t=(0.55,0.28), ret="arc", rk=0.55, trim=0.013,
    top=P("470,795 560,795 700,778 800,765 900,752 1000,740 1100,715 1170,695", 520),
    bot=P("420,1000 500,1008 600,1003 700,995 800,978 900,962 1000,940 1100,900 1170,860", 520)),
}

def rose_px(s):
    x0, x1, y0, y1 = [v/4 for v in s["rose"]]
    return (x0+x1)/2, (y0+y1)/2, (y1-y0)/ROSE_D

def unproj(s, pt, Yd):
    cx, cy, ppi = rose_px(s)
    sx = (pt[0]-cx)/ppi + ROSE_T/2*math.sin(PSI)
    su = (cy-pt[1])/ppi - ROSE_T/2*math.cos(PSI)*math.sin(TH)
    X = (sx - Yd*math.sin(PSI))/math.cos(PSI)
    Z = (su + Yd*math.cos(PSI)*math.sin(TH) - X*math.sin(PSI)*math.sin(TH))/math.cos(TH)
    return X, Z

def profiles(s):
    rs = s["rs"]; proj = s["proj"]; t0, t1 = s["t"]; Xt = s["L"] - rs
    raw = {}
    for k in ("top", "bot", "crease"):
        if k not in s: continue
        pts = []
        for i, p in enumerate(s[k]):
            Yd = proj - (t0 if k == "top" else 0.0)
            x_, z_ = unproj(s, p, Yd)
            pts.append((x_, z_ + s.get("adj", {}).get(k, [0]*99)[i]))
        raw[k] = pts
    k = Xt / max(x for x, _ in raw["top"] + raw["bot"])
    out = {}
    for n, pts in raw.items():
        x = [p[0]*k for p in pts]; z = [p[1] for p in pts]
        x = [0.0] + x
        z = [{"top": s.get("z0",(rs,-rs))[0], "bot": s.get("z0",(rs,-rs))[1], "crease": 0.7*rs}[n]] + z
        xd = np.arange(0, Xt+0.02, 0.02); zd = np.interp(xd, x, z)
        zs = np.convolve(np.pad(zd, 12, mode="edge"), np.ones(25)/25, "valid")
        out[n] = (xd, zs)
    return out

def bez(p, t):
    m = 1-t
    return tuple(m**3*p[0][i] + 3*m*m*t*p[1][i] + 3*m*t*t*p[2][i] + t**3*p[3][i] for i in (0, 1))

def resample(pts, step):
    d = [0.0]
    for a, b in zip(pts, pts[1:]): d.append(d[-1] + math.dist(a, b))
    n = max(int(d[-1]/step), 8)
    sn = [d[-1]*i/n for i in range(n+1)]
    xs = np.interp(sn, d, [p[0] for p in pts]); ys = np.interp(sn, d, [p[1] for p in pts])
    return list(zip(xs, ys)), sn

def loft(name, rings, mat):
    """rings: list of rings, each a list of (X, Yd, Z) in inches."""
    bm = bmesh.new()
    vr = [[bm.verts.new((x*IN, -y*IN, z*IN)) for x, y, z in r] for r in rings]
    n = len(vr[0])
    for a, b in zip(vr, vr[1:]):
        for j in range(n): bm.faces.new((a[j], a[(j+1) % n], b[(j+1) % n], b[j]))
    bm.faces.new(vr[0][::-1]); bm.faces.new(vr[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _obj(name, bm, [mat])

def round_poly(c, r, seg=8):
    out = []
    for i in range(4):
        a, p, b = Vector(c[i-1]), Vector(c[i]), Vector(c[(i+1) % 4])
        d = min(r, 0.45*(a-p).length, 0.45*(b-p).length)
        s = p + (a-p).normalized()*d; e = p + (b-p).normalized()*d
        for k in range(seg+1):
            u = k/seg; q = s*(1-u)**2 + p*2*u*(1-u) + e*u*u
            out.append((q.x, q.y))
    return out

def blade(s, m):
    pr = profiles(s); rs = s["rs"]; proj = s["proj"]; t0, t1 = s["t"]
    Xt = s["L"] - rs; vc = proj - t0/2
    if s["ret"] is None:
        path = [(Xt*i/100, vc) for i in range(101)]
    else:
        Xc = Xt - t1/2 - s.get("trim", 0.0)
        R = {"tight": 0.6, "arc": 1.5}[s["ret"]]
        vend = 0.5
        drop = R if s["ret"] == "tight" else 1.2
        cp = [(Xc-R, vc), (Xc-R*0.4, vc), (Xc, vc-drop*0.45), (Xc, vc-drop)]
        path = [((Xc-R)*i/60, vc) for i in range(60)] + [bez(cp, i/60) for i in range(61)]
        path += [(Xc, vc-drop + (vend-(vc-drop))*i/30) for i in range(1, 31)]
    path = [(-rs*math.cos(a), vc) for a in np.linspace(0.12, math.pi/2, 24)][:-1] + path
    path, sn = resample(path, 0.025)
    S_end = sn[-1]; rings = []; endlen = 0.1
    for i, ((X, Yd), l) in enumerate(zip(path, sn)):
        j0, j1 = max(i-1, 0), min(i+1, len(path)-1)
        tx, ty = path[j1][0]-path[j0][0], path[j1][1]-path[j0][1]
        L_ = math.hypot(tx, ty) or 1.0; tx, ty = tx/L_, ty/L_
        nx, ny = -ty, tx                       # points away from the door on the straight run
        t = t0 + (t1-t0)*max(0.0, X)/Xt if not s["ret"] else t0 + (t1-t0)*(l/S_end)
        top = float(np.interp(X, *pr["top"])); bot = float(np.interp(X, *pr["bot"]))
        if top - bot < 0.12: top, bot = (top+bot)/2+0.06, (top+bot)/2-0.06
        cr = float(np.interp(X, *pr["crease"])) if "crease" in pr else top
        if X < 0:                              # round end of the shank, same radius
            e_ = math.sqrt(max(1 - (X/rs)**2, 0.01)); z0 = s.get("z0", (rs, -rs))
            top = z0[0]*e_; bot = z0[1]*e_; cr = top
        cr = max(min(cr, top), bot+0.1)
        o = proj - t/2 - vc if X < Xt*0.5 else (proj - t/2 - vc)*max(0.0, 1-abs(ty))  # keep front face at proj
        c = [(-t/2+o, bot), (t/2+o, bot), (t/2+o, cr), (-t/2+o, top)]
        sec = round_poly(c, min(0.13, 0.45*t))
        rem = S_end - l
        if rem < endlen:
            f = max(math.sqrt(max(0.0, 1-((endlen-rem)/endlen)**2)), 0.0)
            cu = sum(p[0] for p in sec)/len(sec); cz = sum(p[1] for p in sec)/len(sec)
            k = 0.65 + 0.35*f
            sec = [(cu+(a-cu)*k, cz+(z-cz)*k) for a, z in sec]
        if s["ret"]:                              # return leg is shorter in height than the grip
            q = 1 - (1 - s.get("rk", 0.85))*min(1.0, abs(ty))
            cz = sum(p[1] for p in sec)/len(sec)
            sec = [(a, cz+(z-cz)*q) for a, z in sec]
        rings.append([(X + nx*a, Yd + ny*a, z) for a, z in sec])
    return loft("blade", rings, m)

def shank(s, m):
    rs = s["rs"]; proj = s["proj"]; f = 0.13
    prof = [(ROSE_T-0.08, rs)] + [(proj-f+f*math.sin(a), rs-f+f*math.cos(a)) for a in np.linspace(0, math.pi/2, 10)]
    rings = [[(r*math.cos(a), y, r*math.sin(a)) for a in np.linspace(0, 2*math.pi, 128, endpoint=False)] for y, r in prof]
    return loft("shank", rings, m)

def tube(s, m):
    r = s["tube"]/2; proj = s["proj"]; vc = proj - r; R = 0.6; Xt = s["L"] - r
    path = [(0.0, 0.25), (0.0, vc-R)]
    path += [(R - R*math.cos(a), vc-R + R*math.sin(a)) for a in np.linspace(0, math.pi/2, 40)]
    if s["ret"] == "u":
        Rr = 0.65; Xc = s["L"] - 2*r      # outer face of return = catalog length
        path += [(Xc-Rr + Rr*math.sin(a), vc-Rr + Rr*math.cos(a)) for a in np.linspace(0, math.pi/2, 40)]
        path += [(Xc, 0.5)]
    else:
        path += [(s["L"] - r, vc)]                      # square-cut end at catalog length
    path, sn = resample(path, 0.035)
    rings = []; S_end = sn[-1]; e = 0.07 if s["ret"] is None else 0.14
    for i, ((X, Yd), l) in enumerate(zip(path, sn)):
        j0, j1 = max(i-1, 0), min(i+1, len(path)-1)
        tx, ty = path[j1][0]-path[j0][0], path[j1][1]-path[j0][1]
        L_ = math.hypot(tx, ty) or 1.0; nx, ny = -ty/L_, tx/L_
        rr = r; rem = S_end - l
        if rem < e: rr = r - e + math.sqrt(max(0.0, e*e - (e-rem)**2))
        rings.append([(X + nx*rr*math.cos(a), Yd + ny*rr*math.cos(a), rr*math.sin(a))
                      for a in np.linspace(0, 2*math.pi, 96, endpoint=False)])
    return loft("tube", rings, m)

def rose_parts(s, m):
    a = _obj("Rose base", _cyl(ROSE_D/2, 0, -0.2, 0, 128), [m]); _bevel(a, 0.05, 4)
    b = _obj("Rose", _cyl(ROSE_D/2-0.07, -0.16, -ROSE_T, 0, 128), [m]); _bevel(b, 0.07, 5)
    cr = (s.get("tube", 0) / 2 or s["rs"]) + 0.09
    c = _obj("Collar", _cyl(cr, -0.32, -(ROSE_T+0.07), 0, 128), [m]); _bevel(c, 0.03, 3)
    bpy.context.view_layer.objects.active = a
    bpy.ops.object.select_all(action="DESELECT")
    for o in (a, b, c): o.select_set(True)
    bpy.ops.object.join(); a.name = "Rose"
    return a

def fuse(objs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    o = objs[0]; o.name = name
    md = o.modifiers.new("r", "REMESH"); md.mode = "VOXEL"; md.voxel_size = 0.012*IN; _apply(o, md)
    md = o.modifiers.new("s", "SMOOTH"); md.factor = 0.5; md.iterations = 8; _apply(o, md)
    vg = o.vertex_groups.new(name="junction")
    for v in o.data.vertices:
        x_, y_ = v.co.x/IN, -v.co.y/IN
        if -0.6 < x_ < 0.7 and y_ > o.get("pj", 2.5)-0.8:
            vg.add([v.index], max(0.0, min(1.0, (0.7-x_)/0.3)), "REPLACE")
    md = o.modifiers.new("j", "SMOOTH"); md.factor = 0.8; md.iterations = 30; md.vertex_group = "junction"; _apply(o, md)
    md = o.modifiers.new("d", "DECIMATE"); md.ratio = min(1.0, 40000/max(len(o.data.polygons), 1)); _apply(o, md)
    return o

def finish_mesh(o, m):
    o.data.materials.clear(); o.data.materials.append(m)
    for p in o.data.polygons: p.material_index = 0; p.use_smooth = True
    try:
        bpy.context.view_layer.objects.active = o; bpy.ops.object.select_all(action="DESELECT"); o.select_set(True)
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(50))
    except Exception: pass

def match_render(s, path):
    """Orthographic view matching the catalog photo, transparent background."""
    sc = bpy.context.scene; cx, cy, ppi = rose_px(s)
    im = bpy.data.images.load(PROJ + f"/ref/img{s['page']}-001.png"); w, h = im.size
    r = Vector((math.cos(PSI), -math.sin(PSI), 0))
    u = Vector((math.sin(PSI)*math.sin(TH), math.cos(PSI)*math.sin(TH), math.cos(TH)))
    b = r.cross(u)
    cd = bpy.data.cameras.new("mc"); cd.type = "ORTHO"; cd.ortho_scale = w/ppi*IN
    c = bpy.data.objects.new("Match Cam", cd); sc.collection.objects.link(c)
    loc = Vector((0, -ROSE_T/2, 0)) + r*((w/2-cx)/ppi) + u*((cy-h/2)/ppi) + b*30
    mx = Matrix((r, u, b)).transposed().to_4x4(); mx.translation = loc*IN; c.matrix_world = mx
    old = (sc.camera, sc.render.engine, sc.render.resolution_x, sc.render.resolution_y)
    sc.camera = c; sc.render.engine = "BLENDER_WORKBENCH"; sc.render.film_transparent = True
    sc.render.resolution_x, sc.render.resolution_y = w*4, h*4; sc.render.resolution_percentage = 100
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(c)
    sc.camera, sc.render.engine, sc.render.resolution_x, sc.render.resolution_y = old
    sc.render.film_transparent = False

def build(name, hand="RH", check=True):
    s = S[name]
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    bpy.ops.outliner.orphans_purge(do_recursive=True) if False else None
    setup_scene(center=(1.6 if hand == "RH" else -1.6, -1.3, 0), ortho=6.8)
    m = finish("26D")
    rose = rose_parts(s, m)
    if "tube" in s: lev = fuse([tube(s, m)], f"{name} Lever")
    else:
        sh = shank(s, m); sh["pj"] = s["proj"]; lev = fuse([sh, blade(s, m)], f"{name} Lever")
    for o in (rose, lev): finish_mesh(o, m)
    if check: match_render(s, PROJ + f"/ref/check_{name}.png")   # catalog photos show RH (lever points +X)
    if hand == "LH":
        for o in (rose, lev):
            o.data.transform(Matrix.Scale(-1, 4, (1, 0, 0))); o.data.flip_normals()
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ v.co for o in (rose, lev) for v in o.data.vertices]
    ext = lambda i: (min(p[i] for p in pts)/IN, max(p[i] for p in pts)/IN)
    x = ext(0); y = ext(1)
    rs = s.get("rs", s.get("tube", 0)/2)
    return dict(name=name, hand=hand, length=round(max(abs(x[0]), abs(x[1])) + rs, 3), projection=round(-y[0], 3),
                faces=len(lev.data.polygons))

def fit(name, passes=2):
    """Nudge traced outline points until the model silhouette matches the catalog photo."""
    s = S[name]
    if "tube" in s: return build(name, "RH")
    s["adj"] = {k: [0.0]*len(s[k]) for k in ("top", "bot")}
    cx, cy, ppi = rose_px(s)
    for it in range(passes):
        build(name, "RH")
        im = bpy.data.images.load(PROJ + f"/ref/check_{name}.png"); w, h = im.size
        a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1, :, 3] > 0.5
        bpy.data.images.remove(im)
        for k in ("top", "bot"):
            d = [None]*len(s[k])
            for i, (px, py) in enumerate(s[k]):
                col = int(px*4); y0 = int(py*4)
                if px*4 < (560 if name == "Dirke" else 500) or col >= w-4: continue
                if s["ret"] and i >= len(s[k])-1: continue
                lo, hi = max(y0-45, 0), min(y0+45, h)
                seg = a[lo:hi, col]; idx = np.nonzero(seg)[0]
                if not len(idx): continue
                edge = lo + (idx[0] if k == "top" else idx[-1])
                if edge in (lo, hi-1): continue
                d[i] = (edge - y0)/4/ppi/math.cos(TH)     # + = model lower than photo
                if k == "bot": d[i] = d[i]
            known = [i for i, v in enumerate(d) if v is not None]
            if not known: continue
            full = np.interp(range(len(d)), known, [d[i] for i in known])
            s["adj"][k] = [float(o + 0.85*max(-0.15, min(0.15, v))) for o, v in zip(s["adj"][k], full)]
            s["adj"][k][-1] = s["adj"][k][-2]      # tip point follows its neighbour
    return build(name, "RH")

OUT = "/Users/allenhuguley/Library/CloudStorage/Dropbox/Claude Master/Opening Builder Models"

def export_js(path, stem, dims):
    """three.js module. Units inches; +Y up, +Z out from the door face (z=0)."""
    parts = []
    dg = bpy.context.evaluated_depsgraph_get
    for o in [o for o in bpy.data.objects if o.type == "MESH"]:
        c = o.copy(); c.data = o.data.copy(); bpy.context.collection.objects.link(c)
        md = c.modifiers.new("d", "DECIMATE"); md.ratio = min(1.0, 7000/len(c.data.polygons)); _apply(c, md)
        md = c.modifiers.new("t", "TRIANGULATE"); _apply(c, md)
        me = c.data; nrm = [v.vector for v in me.corner_normals]; P_, N_ = [], []
        for f in me.polygons:
            for li in f.loop_indices:
                v = me.vertices[me.loops[li].vertex_index].co; n = nrm[li]
                P_ += [round(v.x/IN, 4), round(v.z/IN, 4), round(-v.y/IN, 4)]
                N_ += [round(n.x, 3), round(n.z, 3), round(-n.y, 3)]
        parts.append(dict(name=o.name, p=P_, n=N_)); bpy.data.objects.remove(c)
    js = f"""// {stem}. Units: inches. Door face = z 0, trim toward +Z, hub at x=0, y=0.
// Catalog 45300: length, projection, 2-1/4 rose. Blade depth, shank dia, radii, rose profile are estimates.
const PARTS = {json.dumps(parts, separators=(",", ":"))};
export function createLever(THREE, opts = {{}}) {{
  const steel = opts.material || new THREE.MeshStandardMaterial({{ color: 0xc7c9cc, metalness: 1, roughness: 0.32 }});
  const root = new THREE.Group(); root.name = '{stem}';
  const parts = {{}};
  for (const d of PARTS) {{
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(d.p, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(d.n, 3));
    const m = new THREE.Mesh(g, steel); m.name = d.name; parts[d.name] = m; root.add(m);
  }}
  return {{ root, parts, dims: {json.dumps(dims)} }};
}}
"""
    open(path, "w").write(js)

def release(name, hand):
    stem = f"CorbinRusswin_ML2000_{name}Lever_{hand}_v01"
    blend = f"{OUT}/{stem}.blend"
    assert not os.path.exists(blend), "exists: " + blend
    S[name]["adj"] = json.load(open(PROJ + "/adj.json")).get(name) or {}
    r = build(name, hand, check=False)
    bpy.context.scene.view_settings.exposure = -0.7
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    export_js(f"{OUT}/{stem}.js", stem, dict(length=S[name]["L"], projection=S[name]["proj"], rose=ROSE_D))
    r["stem"] = stem
    return r
