#!/usr/bin/env python3
"""Opening Builder Blender MCP server (stdio).  Talks to blender_addon.py running inside your Blender.

Setup and Claude config: blender/mcp/README.md.   Needs:  pip install "mcp>=1.2"
Env: BLENDER_MCP_HOST (default 127.0.0.1), BLENDER_MCP_PORT (default 9876).
"""
import json, os, socket, sys

try:                                    # mcp 1.x
    from mcp.server.fastmcp import FastMCP as _Server, Image
except ImportError:                     # mcp 2.x renamed it
    from mcp.server.mcpserver import MCPServer as _Server
    from mcp.server.mcpserver import Image

HOST = os.environ.get("BLENDER_MCP_HOST", "127.0.0.1")
PORT = int(os.environ.get("BLENDER_MCP_PORT", "9876"))

mcp = _Server("blender")


def call(cmd, params=None, timeout=120):
    try:
        with socket.create_connection((HOST, PORT), timeout=5) as s:
            s.settimeout(timeout + 5)
            s.sendall(json.dumps({"cmd": cmd, "params": params or {}, "timeout": timeout}).encode() + b"\n")
            buf = b""
            while not buf.endswith(b"\n"):
                chunk = s.recv(1 << 20)
                if not chunk:
                    raise ConnectionError("Blender closed the connection")
                buf += chunk
    except OSError as e:
        raise RuntimeError(f"Cannot reach Blender at {HOST}:{PORT} ({e}). In Blender: press N in the 3D viewport, "
                           "open the MCP tab and click Start (after installing blender_addon.py).")
    res = json.loads(buf)
    if not res.get("ok"):
        raise RuntimeError(res.get("error", "unknown error"))
    return res["data"]


def _j(d):
    return json.dumps(d, indent=2)


@mcp.tool()
def blender_ping() -> str:
    """Check the connection; returns Blender's version and the open .blend file."""
    return _j(call("ping"))


@mcp.tool()
def get_scene_info(limit: int = 200) -> str:
    """List the current scene: units, collections, materials and up to `limit` objects (name, type, location, parent)."""
    return _j(call("scene_info", {"limit": limit}))


@mcp.tool()
def get_object_info(name: str) -> str:
    """Details for one object: transform, dimensions (scene units), world bounding box, materials, modifiers, custom properties, mesh counts."""
    return _j(call("object_info", {"name": name}))


@mcp.tool()
def execute_blender_code(code: str) -> str:
    """Run Python inside Blender (bpy is available). print() output is returned; set a variable named `result` to return a value.
    This is full code execution on the user's computer: keep it to modeling work."""
    return _j(call("exec", {"code": code}, timeout=300))


@mcp.tool()
def get_viewport_screenshot() -> Image:
    """Screenshot of Blender's 3D viewport (needs a viewport open in the GUI)."""
    path = call("screenshot")["path"]
    with open(path, "rb") as f:
        return Image(data=f.read(), format="png")


@mcp.tool()
def render_image(width: int = 960, height: int = 540) -> Image:
    """Render the scene from its active camera and return the PNG (works without a viewport; can be slow)."""
    path = call("render", {"width": width, "height": height}, timeout=600)["path"]
    with open(path, "rb") as f:
        return Image(data=f.read(), format="png")


@mcp.tool()
def import_model(path: str) -> str:
    """Import a .glb/.gltf/.fbx/.obj/.blend file (absolute path on the Blender computer) into the scene."""
    return _j(call("import", {"path": path}, timeout=300))


@mcp.tool()
def export_glb(path: str, selection_only: bool = False) -> str:
    """Export the scene (or only the selection) to a .glb / .gltf at `path`."""
    return _j(call("export", {"path": path, "selection_only": selection_only}, timeout=300))


@mcp.tool()
def save_blend(path: str = "") -> str:
    """Save the open .blend file; give `path` to Save As."""
    return _j(call("save", {"path": path}))


if __name__ == "__main__":
    mcp.run()
