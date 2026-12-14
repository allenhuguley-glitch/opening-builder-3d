# v02: same shapes as v01, faired (smooth) outlines and clean surfaces. v01 is left untouched.
exec(open("/Users/allenhuguley/Documents/Claude Master/Projects/Corbin Russwin Mortise Levers/cr_levers.py").read())
from mathutils.bvhtree import BVHTree
LAM = 20000.0          # stiffness at the neck
LAM_TAIL = 3000000.0   # past the neck: one clean arc, no ripples
DEV = {}

def fair(x, y, w, Xt, lam0=LAM, dx=0.02):
    xd = np.arange(0, Xt+dx, dx); n = len(xd)
    A = np.zeros((len(x), n))
    for i, v in enumerate(x):
        u = min(max(v/dx, 0), n-1.000001); j = int(u); f = u-j
        A[i, j] += 1-f; A[i, j+1] += f
    D = np.diff(np.eye(n), 3, axis=0); Wt = np.diag(w)
    r = np.clip((xd[1:-2] + dx/2 - 0.8)/0.7, 0, 1); r = r*r*(3-2*r)
    L = np.exp(np.log(lam0)*(1-r) + np.log(LAM_TAIL)*r)
    z = np.linalg.solve(A.T@Wt@A + D.T@np.diag(L)@D + 1e-9*np.eye(n), A.T@Wt@np.array(y))
    return xd, z, np.abs(A@z - np.array(y))

def profiles(s):
    rs = s["rs"]; proj = s["proj"]; t0, t1 = s["t"]; Xt = s["L"] - rs
    z0 = s.get("z0", (rs, -rs)); raw = {}
    for k in ("top", "bot", "crease"):
        if k not in s: continue
        pts = []
        for i, p in enumerate(s[k]):
            x_, z_ = unproj(s, p, proj - (t0 if k == "top" else 0.0))
            pts.append((x_, z_ + s.get("adj", {}).get(k, [0]*99)[i]))
        raw[k] = pts
    kx = Xt / max(x for x, _ in raw["top"] + raw["bot"])
    out = {}
    for n, pts in raw.items():
        start = {"top": z0[0], "bot": z0[1], "crease": z0[0]}[n]   # crease leaves the round end with no step
        keep = [p for p in pts if p[0]*kx > 0.12]      # points at or behind the hub are set by the round end
        x = [0.0, 0.03, 0.06] + [p[0]*kx for p in keep]; z = [start]*3 + [p[1] for p in keep]
        w = [60.0]*3 + [1.0]*len(keep)
        xd, zs, dev = fair(x, z, w, Xt, s.get("lam_k", {}).get(n, LAM))
        out[n] = (xd, zs); DEV[n] = round(float(dev[3:].max()), 3)
    return out

def round_poly(c, r, seg=10, flat=10):
    arcs = []
    for i in range(4):
        a, p, b = Vector(c[i-1]), Vector(c[i]), Vector(c[(i+1) % 4])
        d = min(r, 0.45*(a-p).length, 0.45*(b-p).length)
        s = p + (a-p).normalized()*d; e = p + (b-p).normalized()*d
        arcs.append([s*(1-k/seg)**2 + p*2*(k/seg)*(1-k/seg) + e*(k/seg)**2 for k in range(seg+1)])
    out = []
    for i in range(4):
        out += [(q.x, q.y) for q in arcs[i]]
        a, b = arcs[i][-1], arcs[(i+1) % 4][0]
        out += [tuple(a.lerp(b, k/flat)) for k in range(1, flat)]
    return out

def stations(path, step, head=0.0, tail=0.1):
    """Even stations along the path, packed tighter into both rounded ends."""
    d = [0.0]
    for a, b in zip(path, path[1:]): d.append(d[-1] + math.dist(a, b))
    L = d[-1]; sn = []
    if head: sn += [head*(1-math.cos(k/30*math.pi/2)) for k in range(30)]
    n = int((L-head-tail)/step)+1
    sn += [head + (L-head-tail)*i/n for i in range(n)]
    sn += [L-tail + tail*math.sin(k/16*math.pi/2) for k in range(17)]
    return list(zip(np.interp(sn, d, [p[0] for p in path]), np.interp(sn, d, [p[1] for p in path]))), sn

def blade(s, m):
    pr = profiles(s); rs = s["rs"]; proj = s["proj"]; t0, t1 = s["t"]
    Xt = s["L"] - rs; vc = proj - t0/2; endlen = 0.1
    if s["ret"] is None:
        path = [(Xt*i/400, vc) for i in range(401)]
    else:
        Xc = Xt - t1/2 - s.get("trim", 0.0)
        R = {"tight": 0.6, "arc": 1.5}[s["ret"]]; vend = 0.5
        drop = R if s["ret"] == "tight" else 1.2
        cp = [(Xc-R, vc), (Xc-R*0.4, vc), (Xc, vc-drop*0.45), (Xc, vc-drop)]
        path = [((Xc-R)*i/300, vc) for i in range(300)] + [bez(cp, i/300) for i in range(301)]
        path += [(Xc, vc-drop + (vend-(vc-drop))*i/100) for i in range(1, 101)]
    path = [(-rs*math.cos(a), vc) for a in np.linspace(0, math.pi/2, 60)][:-1] + path
    path, sn = stations(path, 0.02, head=rs, tail=endlen)
    S_end = sn[-1]; rings = []; N = len(path)
    T = []
    for i in range(N):
        j0, j1 = max(i-1, 0), min(i+1, N-1)
        tx, ty = path[j1][0]-path[j0][0], path[j1][1]-path[j0][1]
        L_ = math.hypot(tx, ty) or 1.0; T.append((tx/L_, ty/L_))
    for (X, Yd), l, (tx, ty) in zip(path, sn, T):
        nx, ny = -ty, tx
        t = t0 + (t1-t0)*max(0.0, X)/Xt if not s["ret"] else t0 + (t1-t0)*(l/S_end)
        top = float(np.interp(X, *pr["top"])); bot = float(np.interp(X, *pr["bot"]))
        lim = top - 0.11                                   # lower edge eases under the upper one at a thin tip
        bot = 0.5*(bot + lim - math.sqrt((bot-lim)**2 + 0.05**2))
        cr = float(np.interp(X, *pr["crease"])) if "crease" in pr else top
        if X < 0:
            e_ = math.sqrt(max(1 - (X/rs)**2, 0.02)); z0 = s.get("z0", (rs, -rs))
            top = z0[0]*e_; bot = z0[1]*e_; cr = top
        cr = max(min(cr, top), bot+0.1)
        o = (proj - t/2 - vc)*max(0.0, 1-abs(ty))
        c = [(-t/2+o, bot), (t/2+o, bot), (t/2+o, cr), (-t/2+o, top)]
        sec = round_poly(c, min(0.13, 0.45*t))
        rem = S_end - l
        if rem < endlen:
            drop = endlen*(1 - math.sqrt(max(0.0, 1-((endlen-rem)/endlen)**2)))   # same rounding on every side
            us = [p[0] for p in sec]; zs_ = [p[1] for p in sec]
            cu = (max(us)+min(us))/2; cz = (max(zs_)+min(zs_))/2
            ku = max(0.2, 1 - 2*drop/(max(us)-min(us))); kz = max(0.2, 1 - 2*drop/(max(zs_)-min(zs_)))
            sec = [(cu+(a-cu)*ku, cz+(z-cz)*kz) for a, z in sec]
        if s["ret"]:
            q = 1 - (1 - s.get("rk", 0.85))*min(1.0, abs(ty))
            cz = sum(p[1] for p in sec)/len(sec)
            sec = [(a, cz+(z-cz)*q) for a, z in sec]
        rings.append([(X + nx*a, Yd + ny*a, z) for a, z in sec])
    return loft("blade", rings, m)

def tube(s, m):
    r = s["tube"]/2; proj = s["proj"]; vc = proj - r; R = 0.6
    path = [(0.0, 0.25 + (vc-R-0.25)*i/100) for i in range(101)]
    path += [(R - R*math.cos(a), vc-R + R*math.sin(a)) for a in np.linspace(0, math.pi/2, 160)][1:]
    if s["ret"] == "u":
        Rr = 0.65; Xc = s["L"] - 2*r
        path += [(R + (Xc-Rr-R)*i/300, vc) for i in range(1, 301)]
        path += [(Xc-Rr + Rr*math.sin(a), vc-Rr + Rr*math.cos(a)) for a in np.linspace(0, math.pi/2, 160)][1:]
        path += [(Xc, vc-Rr + (0.5-(vc-Rr))*i/100) for i in range(1, 101)]
        e = 0.14
    else:
        path += [(R + (s["L"]-r-R)*i/300, vc) for i in range(1, 301)]; e = 0.07
    path, sn = stations(path, 0.025, tail=e)
    rings = []; S_end = sn[-1]; N = len(path)
    for i, ((X, Yd), l) in enumerate(zip(path, sn)):
        j0, j1 = max(i-1, 0), min(i+1, N-1)
        tx, ty = path[j1][0]-path[j0][0], path[j1][1]-path[j0][1]
        L_ = math.hypot(tx, ty) or 1.0; nx, ny = -ty/L_, tx/L_
        rr = r; rem = S_end - l
        if rem < e: rr = r - e + math.sqrt(max(0.0, e*e - (e-rem)**2))
        rings.append([(X + nx*rr*math.cos(a), Yd + ny*rr*math.cos(a), rr*math.sin(a))
                      for a in np.linspace(0, 2*math.pi, 128, endpoint=False)])
    return loft("tube", rings, m)

S["Dirke"]["lam_k"] = {"top": 60000.0, "bot": 400000.0}
S["Dirke"]["z0"] = (0.52, -0.40)     # one flowing curve out of the hub; bottom flush with the 0.40 shank

def shank(s, m):
    rs = s["rs"]; f = 0.1; end = s["proj"] - 0.55*s["t"][0]   # stops inside the blade: no ridge above or below it
    prof = [(ROSE_T-0.08, rs)] + [(end-f+f*math.sin(a), rs-f+f*math.cos(a)) for a in np.linspace(0, math.pi/2, 16)]
    rings = [[(r*math.cos(a), y, r*math.sin(a)) for a in np.linspace(0, 2*math.pi, 256, endpoint=False)] for y, r in prof]
    return loft("shank", rings, m)
_cyl_v01 = _cyl
def _cyl(r, y0, y1, zc=0.0, seg=96): return _cyl_v01(r, y0, y1, zc, max(seg, 256))

def fuse(objs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    o = objs[0]; o.name = name
    if "pj" not in o: return o          # tube lever: one clean loft, no remeshing
    md = o.modifiers.new("r", "REMESH"); md.mode = "VOXEL"; md.voxel_size = 0.006*IN; _apply(o, md)
    md = o.modifiers.new("s", "SMOOTH"); md.factor = 0.6; md.iterations = 30; _apply(o, md)
    vg = o.vertex_groups.new(name="junction")
    for v in o.data.vertices:
        x_, y_ = v.co.x/IN, -v.co.y/IN
        if -0.6 < x_ < 0.7 and y_ > o.get("pj", 2.5)-0.8:
            fy = max(0.0, min(1.0, (y_-(o.get("pj", 2.5)-0.8))/0.45))   # fade in, so no step on the shank
            vg.add([v.index], max(0.0, min(1.0, (0.7-x_)/0.3))*fy*fy*(3-2*fy), "REPLACE")
    md = o.modifiers.new("j", "SMOOTH"); md.factor = 0.7; md.iterations = 120; md.vertex_group = "junction"; _apply(o, md)
    md = o.modifiers.new("d", "DECIMATE"); md.ratio = min(1.0, 160000/max(len(o.data.polygons), 1)); _apply(o, md)
    return o

def export_js(path, stem, dims):
    """three.js module, indexed, normals sampled from the full-detail surface. Inches; +Y up, +Z out from door."""
    parts = []
    for o in [o for o in bpy.data.objects if o.type == "MESH"]:
        hv = [v.co.copy() for v in o.data.vertices]
        hf = [list(p.vertices) for p in o.data.polygons]
        hn = [n.vector.copy() for n in o.data.corner_normals]
        hl = [list(p.loop_indices) for p in o.data.polygons]
        tree = BVHTree.FromPolygons(hv, hf)
        c = o.copy(); c.data = o.data.copy(); bpy.context.collection.objects.link(c)
        if len(c.data.polygons) > 40000:
            md = c.modifiers.new("d", "DECIMATE"); md.ratio = 40000/len(c.data.polygons); _apply(c, md)
        md = c.modifiers.new("t", "TRIANGULATE"); _apply(c, md)
        me = c.data; P_, N_, I_, seen = [], [], [], {}
        for f in me.polygons:
            for li in f.loop_indices:
                vi = me.loops[li].vertex_index; v = me.vertices[vi].co
                probe = v.lerp(f.center, 0.3)          # stay on this side of any sharp edge
                _, _, fi, _ = tree.find_nearest(probe)
                k_ = min(hl[fi], key=lambda j: (hv[hf[fi][j-hl[fi][0]]]-v).length)
                n = hn[k_]
                if n.dot(f.normal) < 0.5: n = f.normal
                key = (vi, round(n.x, 1), round(n.y, 1), round(n.z, 1))
                if key not in seen:
                    seen[key] = len(seen)
                    P_ += [round(v.x/IN, 4), round(v.z/IN, 4), round(-v.y/IN, 4)]
                    N_ += [round(n.x, 3), round(n.z, 3), round(-n.y, 3)]
                I_.append(seen[key])
        parts.append(dict(name=o.name, p=P_, n=N_, i=I_)); bpy.data.objects.remove(c)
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
    g.setIndex(d.i);
    const m = new THREE.Mesh(g, steel); m.name = d.name; parts[d.name] = m; root.add(m);
  }}
  return {{ root, parts, dims: {json.dumps(dims)} }};
}}
"""
    open(path, "w").write(js)

def release(name, hand):
    stem = f"CorbinRusswin_ML2000_{name}Lever_{hand}_v02"
    blend = f"{OUT}/{stem}.blend"
    assert not os.path.exists(blend) and not os.path.exists(f"{OUT}/{stem}.js"), "exists: " + stem
    S[name]["adj"] = json.load(open(PROJ + "/adj.json")).get(name) or {}
    r = build(name, hand, check=False)
    bpy.context.scene.view_settings.view_transform = "AgX"
    bpy.context.scene.view_settings.exposure = -0.7
    bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True)
    export_js(f"{OUT}/{stem}.js", stem, dict(length=S[name]["L"], projection=S[name]["proj"], rose=ROSE_D))
    r["stem"] = stem; r["dev"] = dict(DEV)
    return r
