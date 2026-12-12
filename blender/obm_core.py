"""Opening Builder 3D — Blender model generation core.

Runs inside Blender (blender -b --factory-startup -P build_part.py -- <job.json>) or with the `bpy` module.
Inches in, meters out. Every component is its own named object carrying custom properties that the
program reads from the exported glTF:  obm_component, obm_item (parts-manual item no.), obm_explode (x,y,z
direction in inches for the exploded view), obm_moving (name of the motion it belongs to).
"""
import bpy, bmesh, math, json, os
from mathutils import Vector

IN = 0.0254

FINISHES = {  # BHMA finish -> (base color, roughness, metallic)
    "US26D": ((0.78, 0.79, 0.80), 0.34, 1.0), "626": ((0.78, 0.79, 0.80), 0.34, 1.0),
    "US26": ((0.86, 0.87, 0.88), 0.12, 1.0), "625": ((0.86, 0.87, 0.88), 0.12, 1.0),
    "US32D": ((0.80, 0.80, 0.80), 0.30, 1.0), "630": ((0.80, 0.80, 0.80), 0.30, 1.0),
    "US32": ((0.88, 0.88, 0.88), 0.10, 1.0), "629": ((0.88, 0.88, 0.88), 0.10, 1.0),
    "US10B": ((0.16, 0.11, 0.08), 0.45, 0.8), "613": ((0.16, 0.11, 0.08), 0.45, 0.8),
    "US3": ((0.84, 0.69, 0.35), 0.18, 1.0), "605": ((0.84, 0.69, 0.35), 0.18, 1.0),
    "US4": ((0.80, 0.66, 0.36), 0.35, 1.0), "606": ((0.80, 0.66, 0.36), 0.35, 1.0),
    "BLK": ((0.03, 0.03, 0.03), 0.55, 0.3), "622": ((0.03, 0.03, 0.03), 0.55, 0.3),
    "EN": ((0.66, 0.68, 0.70), 0.40, 0.8), "689": ((0.66, 0.68, 0.70), 0.40, 0.8),
    "USP": ((0.45, 0.46, 0.45), 0.70, 0.2), "600": ((0.45, 0.46, 0.45), 0.70, 0.2),
}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = 'IMPERIAL'
    sc.unit_settings.length_unit = 'INCHES'


def mat(name, color=None, rough=0.4, metal=1.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    if color is None:
        color, rough, metal = FINISHES.get(name, ((0.7, 0.7, 0.7), 0.4, 1.0))
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    return m


def finish_mat(code):
    return mat(code if code in FINISHES else "US26D")


def obj_from_bm(name, bm, m):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.scale(bm, vec=(IN, IN, IN), verts=bm.verts)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def prism(pts, z0, z1, m, name="p"):
    """Extrude a closed XY outline (inches) between z0 and z1."""
    bm = bmesh.new()
    a = [bm.verts.new((x, y, z0)) for x, y in pts]
    b = [bm.verts.new((x, y, z1)) for x, y in pts]
    bm.faces.new(a[::-1]); bm.faces.new(b)
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new((a[i], a[j], b[j], b[i]))
    return obj_from_bm(name, bm, m)


def box(name, x0, x1, y0, y1, z0, z1, m):
    return prism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1, m, name)


def revolve(profile, name, m, seg=96, axis='Z', center=(0, 0, 0)):
    """Revolve a closed (r, h) profile about an axis through center (inches)."""
    bm = bmesh.new()
    cx, cy, cz = center
    def pt(r, h, a):
        c, s = r * math.cos(a), r * math.sin(a)
        if axis == 'Z':
            return (cx + c, cy + s, cz + h)
        if axis == 'Y':
            return (cx + c, cy + h, cz + s)
        return (cx + h, cy + c, cz + s)
    rings = [[bm.verts.new(pt(r, z, 2 * math.pi * i / seg)) for i in range(seg)] for r, z in profile]
    for k in range(len(profile)):
        a, b = rings[k], rings[(k + 1) % len(profile)]
        for i in range(seg):
            bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    return obj_from_bm(name, bm, m)


def cylinder(name, r, z0, z1, m, seg=64, axis='Z', center=(0, 0, 0)):
    return revolve([(0.0005, z0), (r, z0), (r, z1), (0.0005, z1)], name, m, seg, axis, center)


def boolean(base, other, op):
    md = base.modifiers.new("b", 'BOOLEAN')
    md.operation, md.solver, md.object = op, 'EXACT', other
    bpy.context.view_layer.objects.active = base
    with bpy.context.temp_override(object=base, active_object=base):
        bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.data.objects.remove(other, do_unlink=True)


def bevel(o, width, segments=3, angle=40):
    md = o.modifiers.new("bevel", 'BEVEL')
    md.width = width * IN
    md.segments = segments
    md.limit_method = 'ANGLE'
    md.angle_limit = math.radians(angle)
    with bpy.context.temp_override(object=o, active_object=o):
        bpy.ops.object.modifier_apply(modifier=md.name)


def tag(o, component, item="", explode=(0, 0, 0), moving="", part_number=""):
    """Attach program metadata (exported as glTF extras)."""
    o["obm_component"] = component
    o["obm_item"] = item
    o["obm_explode"] = list(explode)
    o["obm_moving"] = moving
    if part_number:
        o["obm_part_number"] = part_number
    return o


def parent(child, par):
    mw = child.matrix_world.copy()
    child.parent = par
    child.matrix_world = mw


def empty(name, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    e.location = Vector(loc) * IN
    bpy.context.scene.collection.objects.link(e)
    return e


def report():
    """Non-manifold edges and dimensions (inches) per mesh object, for the validators."""
    out = {}
    for o in bpy.context.scene.objects:
        if o.type != 'MESH':
            continue
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
        keep = bool(o.get("obm_keep_shading"))   # scripts that set their own sharp edges (exit-device-creator)
        if not keep:
            for e in bm.edges:
                e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0) < math.radians(30)
            for f in bm.faces:
                f.smooth = True
        nm = sum(1 for e in bm.edges if not e.is_manifold)
        if keep:
            bm.free()
        else:
            bm.to_mesh(o.data); bm.free()
        out[o.name] = {"non_manifold": nm, "dims_in": [round(d / IN, 4) for d in o.dimensions],
                       "component": o.get("obm_component", ""), "item": o.get("obm_item", "")}
    return out


def export(outdir, name, manifest):
    """Write <name>.blend, <name>.glb and <name>.json (manifest + geometry report).
    Blender is Z-up; glTF export converts to Y-up, which the program expects."""
    os.makedirs(outdir, exist_ok=True)
    bpy.context.view_layer.update()
    manifest["geometry"] = report()
    glb = os.path.join(outdir, name + ".glb")
    bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', export_extras=True, export_yup=True,
                              export_apply=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(outdir, name + ".blend"), copy=True)
    with open(os.path.join(outdir, name + ".json"), "w") as f:
        json.dump(manifest, f, indent=2)
    return glb
