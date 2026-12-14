"""Batch: TA2314 4.5, TA2714 5x4.5, Hager BB1279 4.5, MacPro MPB79 4.5. Run inside Blender; uses hinge_lib.py."""
import bpy, os, json
root = os.path.expanduser("~/Library/CloudStorage/Dropbox/Claude Master/Opening Builder Models")
ns = {}; exec(open(root + "/_scripts/hinge_lib.py").read(), ns)
IN = 0.0254
def holes(H, a, b):  # template: .508 end, then a, b, a
    y = [0.508, 0.508 + a, 0.508 + a + b, 0.508 + 2*a + b]
    return list(zip(y, (1.0, 0.375, 0.375, 1.0)))
base = ns["TA2714_45x45"]
JOBS = [
  ("McKinney_TA2314_Hinge4.5x4.5_NA_v01", dict(base), "US32D"),
  ("McKinney_TA2714_Hinge5x4.5_NA_v01", dict(base, H=5.0, T=0.146, D=0.648, S=1.875, holes=holes(5.0, 1.25, 1.484)), "US26D"),
  ("Hager_BB1279_Hinge4.5x4.5_NA_v01", dict(base, D=39/64, S=1.875), "US26D"),
  ("McKinney_MPB79_Hinge4.5x4.5_NA_v01", dict(base, D=0.612), "US26D"),
]
JS = """// %(name)s. Units: inches. Pin axis = +Y through the origin. Built open 180 deg.
// Knuckle/bearing heights, pin, tips, countersinks and swage are estimates.
const PARTS = %(parts)s;
export function createHinge(THREE, opts = {}) {
  const steel = opts.material || new THREE.MeshStandardMaterial({ color: %(color)s, metalness: 1, roughness: %(rough)s });
  const root = new THREE.Group(); root.name = '%(name)s';
  const door = new THREE.Group(); door.name = 'door'; root.add(door);
  const parts = {};
  for (const d of PARTS) {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(d.p, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(d.n, 3));
    const m = new THREE.Mesh(g, steel); m.name = d.name; parts[d.name] = m;
    (d.name === 'Door Leaf' ? door : root).add(m);
  }
  // 0 = closed, 180 = flat open (as built)
  const setAngle = (deg) => { door.rotation.y = (180 - Math.min(180, Math.max(0, deg))) * Math.PI / 180; };
  return { root, door, parts, setAngle, dims: %(dims)s };
}
"""
def export_js(name, s, finish):
    parts = []
    for o in bpy.context.scene.collection.objects:
        if o.type != 'MESH': continue
        me = o.data; me.calc_loop_triangles(); P, N = [], []
        for t in me.loop_triangles:
            for vi, n in zip(t.vertices, t.split_normals):
                p = o.matrix_world @ me.vertices[vi].co
                P += [round(p.x/IN, 4), round(p.z/IN, 4), round(-p.y/IN, 4)]
                N += [round(n[0], 3), round(n[2], 3), round(-n[1], 3)]
        parts.append({"name": o.name, "p": P, "n": N})
    color, rough = ("0x9a9a96", 0.44) if finish == "US32D" else ("0x8c8f93", 0.36)
    open(f"{root}/{name}.js", "x").write(JS % dict(name=name, color=color, rough=rough,
        parts=json.dumps(parts, separators=(",", ":")),
        dims=json.dumps(dict(height=s["H"], width=s["W"], gauge=s["T"], barrel=round(s["D"], 3)))))
st = bpy.app.driver_namespace; st["status"] = "queued"; st["report"] = {}
todo = list(JOBS)
def step():
    try:
        if not todo:
            st["status"] = "all done"; return None
        name, s, finish = todo.pop(0); blend = f"{root}/{name}.blend"
        if os.path.exists(blend) or os.path.exists(f"{root}/{name}.js"):
            st["status"] = "exists " + name; return None
        st["report"][name] = ns["build"](s)
        cams = ns["scene_setup"](s["H"])
        if finish == "US32D":
            m = ns["_mat"]("US32D", (0.62, 0.61, 0.58), 0.44)
            for o in bpy.context.scene.collection.objects:
                if o.type == 'MESH' and not o.name.startswith("Ball"):
                    o.data.materials[0] = m
        bpy.data.orphans_purge(do_recursive=True)
        bpy.ops.wm.save_as_mainfile(filepath=blend)
        export_js(name, s, finish)
        sc = bpy.context.scene
        for cam, tag in zip(cams, ("iso", "front")):
            sc.camera = cam; sc.render.filepath = f"{root}/renders/{name}_{tag}.png"
            bpy.ops.render.render(write_still=True)
        sc.camera = cams[0]; bpy.ops.wm.save_mainfile()
        st["status"] = "done " + name
        return 0.5
    except Exception as e:
        st["status"] = "error " + repr(e); return None
bpy.app.timers.register(step, first_interval=1)
