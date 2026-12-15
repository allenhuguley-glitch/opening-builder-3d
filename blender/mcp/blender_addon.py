bl_info = {
    "name": "Opening Builder Blender MCP bridge",
    "author": "Opening Builder 3D",
    "version": (1, 0, 0),
    "blender": (3, 6, 0),
    "location": "View3D > Sidebar > MCP",
    "description": "Listens on 127.0.0.1 so the Opening Builder MCP server can drive this Blender session",
    "category": "Interface",
}

import bpy, json, socket, threading, queue, io, os, tempfile, traceback, contextlib

HOST = "127.0.0.1"          # loopback only: nothing off this computer can connect
DEFAULT_PORT = 9876

_jobs = queue.Queue()        # (request dict, reply queue); drained on Blender's main thread
_server = {"sock": None, "thread": None, "running": False}


# ---------- commands (always run on the main thread) ----------
def _vec(v):
    return [round(float(x), 6) for x in v]


def _obj_summary(o):
    return {"name": o.name, "type": o.type, "location": _vec(o.location), "parent": o.parent.name if o.parent else None,
            "collections": [c.name for c in o.users_collection], "visible": o.visible_get()}


def cmd_ping(_):
    return {"pong": True, "blender": bpy.app.version_string, "file": bpy.data.filepath or None}


def cmd_scene_info(p):
    limit = int(p.get("limit", 200))
    objs = list(bpy.context.scene.objects)
    return {"scene": bpy.context.scene.name, "unit_system": bpy.context.scene.unit_settings.system,
            "unit_scale": bpy.context.scene.unit_settings.scale_length, "object_count": len(objs),
            "objects": [_obj_summary(o) for o in objs[:limit]], "truncated": len(objs) > limit,
            "collections": [c.name for c in bpy.data.collections], "materials": [m.name for m in bpy.data.materials][:200]}


def cmd_object_info(p):
    o = bpy.data.objects.get(p["name"])
    if o is None:
        raise ValueError("no object named %r" % p["name"])
    d = _obj_summary(o)
    d.update({"rotation_euler": _vec(o.rotation_euler), "scale": _vec(o.scale), "dimensions": _vec(o.dimensions),
              "bound_box_world": [_vec(o.matrix_world @ __import__("mathutils").Vector(c)) for c in o.bound_box],
              "materials": [s.material.name for s in o.material_slots if s.material],
              "modifiers": [m.type for m in o.modifiers], "custom_props": {k: str(o[k]) for k in o.keys() if not k.startswith("_")}})
    if o.type == "MESH":
        d["mesh"] = {"vertices": len(o.data.vertices), "polygons": len(o.data.polygons)}
    return d


def cmd_exec(p):
    out, ns = io.StringIO(), {"bpy": bpy, "__name__": "__mcp__"}
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        exec(compile(p["code"], "<mcp>", "exec"), ns)
    res = ns.get("result")
    return {"stdout": out.getvalue(), "result": repr(res) if res is not None else None}


def cmd_screenshot(p):
    path = p.get("path") or os.path.join(tempfile.gettempdir(), "obm_mcp_view.png")
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            if area.type == "VIEW_3D":
                region = next(r for r in area.regions if r.type == "WINDOW")
                with bpy.context.temp_override(window=win, area=area, region=region):
                    bpy.ops.screen.screenshot_area(filepath=path)
                return {"path": path}
    raise RuntimeError("no 3D viewport open; use render_image instead")


def cmd_render(p):
    sc = bpy.context.scene
    path = p.get("path") or os.path.join(tempfile.gettempdir(), "obm_mcp_render.png")
    sc.render.filepath = path
    sc.render.resolution_x, sc.render.resolution_y = int(p.get("width", 960)), int(p.get("height", 540))
    sc.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)
    return {"path": path}


def cmd_import(p):
    path, ext = p["path"], os.path.splitext(p["path"])[1].lower()
    before = set(bpy.data.objects.keys())
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".blend":
        with bpy.data.libraries.load(path, link=False) as (src, dst):
            dst.objects = src.objects
        for o in dst.objects:
            if o is not None:
                bpy.context.scene.collection.objects.link(o)
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path)
    elif ext == ".obj":
        (bpy.ops.wm.obj_import if hasattr(bpy.ops.wm, "obj_import") else bpy.ops.import_scene.obj)(filepath=path)
    else:
        raise ValueError("unsupported file type " + ext)
    return {"imported": sorted(set(bpy.data.objects.keys()) - before)}


def cmd_export(p):
    path = p["path"]
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB" if path.lower().endswith(".glb") else "GLTF_SEPARATE",
                              use_selection=bool(p.get("selection_only", False)))
    return {"path": path}


def cmd_save(p):
    if p.get("path"):
        bpy.ops.wm.save_as_mainfile(filepath=p["path"])
    elif bpy.data.filepath:
        bpy.ops.wm.save_mainfile()
    else:
        raise ValueError("this Blender session has no file yet; give a path")
    return {"path": bpy.data.filepath}


COMMANDS = {"ping": cmd_ping, "scene_info": cmd_scene_info, "object_info": cmd_object_info, "exec": cmd_exec,
            "screenshot": cmd_screenshot, "render": cmd_render, "import": cmd_import, "export": cmd_export, "save": cmd_save}


def _pump():
    while True:
        try:
            req, reply = _jobs.get_nowait()
        except queue.Empty:
            break
        try:
            fn = COMMANDS.get(req.get("cmd"))
            if fn is None:
                raise ValueError("unknown command %r" % req.get("cmd"))
            reply.put({"ok": True, "data": fn(req.get("params") or {})})
        except Exception as e:
            reply.put({"ok": False, "error": "%s: %s" % (type(e).__name__, e), "trace": traceback.format_exc(limit=4)})
    return 0.05 if _server["running"] else None


# ---------- socket server (own thread; never touches bpy) ----------
def _client(conn):
    buf = b""
    with conn:
        while _server["running"]:
            try:
                chunk = conn.recv(65536)
            except OSError:
                return
            if not chunk:
                return
            buf += chunk
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                if not line.strip():
                    continue
                try:
                    req = json.loads(line)
                    reply = queue.Queue()
                    _jobs.put((req, reply))
                    res = reply.get(timeout=float(req.get("timeout", 120)))
                except queue.Empty:
                    res = {"ok": False, "error": "timed out waiting for Blender's main thread"}
                except Exception as e:
                    res = {"ok": False, "error": "bad request: %s" % e}
                conn.sendall(json.dumps(res).encode() + b"\n")


def _serve(port):
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind((HOST, port))
    s.listen(4)
    s.settimeout(0.5)
    _server["sock"] = s
    while _server["running"]:
        try:
            conn, _ = s.accept()
        except socket.timeout:
            continue
        except OSError:
            break
        threading.Thread(target=_client, args=(conn,), daemon=True).start()
    s.close()


def start(port=DEFAULT_PORT):
    if _server["running"]:
        return
    _server["running"] = True
    t = threading.Thread(target=_serve, args=(port,), daemon=True)
    t.start()
    _server["thread"] = t
    bpy.app.timers.register(_pump, first_interval=0.05, persistent=True)


def stop():
    _server["running"] = False


# ---------- UI ----------
class OBM_OT_mcp_toggle(bpy.types.Operator):
    bl_idname, bl_label = "obm.mcp_toggle", "Start / stop MCP bridge"

    def execute(self, ctx):
        if _server["running"]:
            stop()
        else:
            start(ctx.scene.obm_mcp_port)
        return {"FINISHED"}


class OBM_PT_mcp(bpy.types.Panel):
    bl_label, bl_idname = "Opening Builder MCP", "OBM_PT_mcp"
    bl_space_type, bl_region_type, bl_category = "VIEW_3D", "UI", "MCP"

    def draw(self, ctx):
        self.layout.prop(ctx.scene, "obm_mcp_port")
        self.layout.operator("obm.mcp_toggle", text="Stop" if _server["running"] else "Start")
        self.layout.label(text=("Listening on %s:%d" % (HOST, ctx.scene.obm_mcp_port)) if _server["running"] else "Stopped")


_classes = (OBM_OT_mcp_toggle, OBM_PT_mcp)


def register():
    for c in _classes:
        bpy.utils.register_class(c)
    bpy.types.Scene.obm_mcp_port = bpy.props.IntProperty(name="Port", default=DEFAULT_PORT, min=1024, max=65535)


def unregister():
    stop()
    for c in reversed(_classes):
        bpy.utils.unregister_class(c)
    del bpy.types.Scene.obm_mcp_port


if __name__ == "__main__":
    register()
