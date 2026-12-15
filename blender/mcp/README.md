# Blender MCP (connect Claude to your local Blender)

Two pieces, both on your computer:

1. `blender_addon.py` runs **inside Blender** and listens on `127.0.0.1:9876` (loopback only).
2. `server.py` is the **MCP server** Claude starts; it forwards tool calls to the add-on.

## Install

```bash
pip install "mcp>=1.2"
```

**Blender:** Edit > Preferences > Add-ons > Install from Disk > pick `blender/mcp/blender_addon.py`, tick it on.
In the 3D viewport press `N`, open the **MCP** tab, click **Start**.

**Claude Code** (from this repo, `.mcp.json` is already set up), or anywhere:

```bash
claude mcp add blender -- python3 /full/path/to/opening-builder-3d/blender/mcp/server.py
```

**Claude Desktop** (`claude_desktop_config.json`):

```json
{ "mcpServers": { "blender": { "command": "python3", "args": ["/full/path/to/blender/mcp/server.py"] } } }
```

Windows: use `python` and a path like `C:\\...\\blender\\mcp\\server.py`. A different port: set `BLENDER_MCP_PORT` for the server and the Port box in Blender.

## Tools

`blender_ping`, `get_scene_info`, `get_object_info`, `execute_blender_code`, `get_viewport_screenshot`, `render_image`,
`import_model` (.glb/.gltf/.fbx/.obj/.blend), `export_glb`, `save_blend`.

## Safety

`execute_blender_code` runs any Python as you. The bridge only accepts connections from this computer, and only while you
have clicked Start. Stop it from the same panel when you are done. Save your .blend first.

This is a dev tool. It sets no model status; per CLAUDE.md only the Inspector does, and models shipped from here still go
through `npm run inspect`. Models built by pasting code into a live scene bypass `build_part.py`, so rebuild anything you
keep with the family skill script.
