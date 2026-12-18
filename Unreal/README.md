# Pest & Pesto • Two Unreal camera studies

This is a portable **UE 5.8 editor project**. It includes the original low-poly 3D geometry, two fixed camera layouts and a project-local Codex connection. The first build creates the Unreal map and materials. The project opens on an empty level until then.

The mesh data and script flow were checked offline. The editor build, lighting, MCP connection and screenshots still need a first run in UE. These are posed studies for deciding the game's look. The project contains no playable game, character rigs or rendered footage.

## On the PC with Unreal Editor

1. Extract the whole folder into a writable location. Keep the `.codex` folder. Open `PestPesto.uproject` with Unreal Engine 5.8. Give the editor time to finish loading. The project requests Epic's built-in Python Editor Script Plugin, Editor Scripting Utilities, Geometry Script, Unreal MCP and All Toolsets. Accept the experimental plugin prompt if you intend to use them. No marketplace downloads or project compilation are required by the source files.
2. In Unreal's **File → Execute Python Script**, select `Scripts/BuildShots.py`. If this command is missing, check the Python plugin in Edit → Plugins and restart. You can also use Python mode in the Output Log and run `import pp_editor; pp_editor.build()`. Use one method only. Leave Play mode off.
3. Wait for the Output Log to show **146,554 triangles** and allow shader compilation to finish. Both sets are in one map under **Content → Shots → Take_… → LookDev**. Open that map on later visits. Each build creates a fresh take with its own materials. Save your changes before rebuilding.
4. To capture without Codex, run `Scripts/CaptureBistro.py` from the same menu. Wait for the first PNG, then run `Scripts/CaptureFoundry.py`. Leave an active real-time perspective viewport open. Check **Saved/Shots** for the timestamped 1920 × 1080 PNGs. A log message means a capture was requested. Verify the file before continuing. If the editor redirects the output, check the screenshot log and Saved/Screenshots. You can also pilot either camera in the Outliner and use High Resolution Screenshot.

## Connect Codex on that same PC

1. In the Unreal Output Log choose **Cmd** and enter `ModelContextProtocol.StartServer`. Use the default local address `http://127.0.0.1:8000/mcp`. Keep it local. Epic's server provides editor access without an authentication prompt.
2. Open Codex locally in the extracted folder containing `PestPesto.uproject`. Review the project before trusting it. Codex loads the included `.codex/config.toml` for trusted projects. No user-wide configuration change is needed. If Codex was open before the server started, reconnect it or start a fresh session in this folder.
3. Check `/mcp` in Codex CLI. A configured server alone does not confirm a connection. Ask Codex to list Unreal toolsets and find both camera labels in the open level. If only three discovery tools appear, that is normal with tool search enabled.
4. Stop the server with `ModelContextProtocol.StopServer` when done. A chat running on a separate computer or in a cloud workspace cannot reach this loopback address.

### First request for the local Codex session

> Use Unreal MCP to verify the open PestPesto project and find CAM_01_Pass and CAM_02_CinderWorks. Capture the two camera views one at a time using pp_editor.capture("Bistro") and pp_editor.capture("Foundry") in the editor. Open both PNGs and show me the actual results before making art changes. If a capture fails, check the editor log and the installed UE Python API. Keep the original take intact.

## What to look for

| Camera | Staging | First visual check |
| --- | --- | --- |
| CAM_01_Pass • 76° | The server crosses the dining room beyond a basil flatbread. The camera sits at 1.58 m behind the pass. | Can you read the plate against the apron, and still see the table behind it? Keep the warm timber, glazed tile and bright windows. |
| CAM_02_CinderWorks • 81° | A teammate stands at the edge of a launch pad. The lower parasite and high bridge give two distinct sightlines in a separate foundry. | Can you spot the elevated threat without losing the floor route? Keep the cool light on the crew distinct from the orange furnace glow. |

The Outliner groups each set into Camera, Light and Set. There are 27 independently positioned mesh groups, 17 movable lights and two cameras. A group can include several objects, such as a complete table setting. The two sets are 180 metres apart. The source meshes are posed and flat-shaded. The initial Unreal materials and light levels are provisional.

## Files and references

- `Content/Python/pp_editor.py` builds the level and requests captures. `pp_mesh.py` reads the geometry. Run the latter directly in standard Python 3 to validate the source meshes without the editor.
- `SourceArt` contains the custom triangle data and camera manifests. Each mesh record is little-endian `<9fI`, with three XYZ positions in metres, RGB in the low 24 bits and emission in bit 24. The manifest lists eye, aim, horizontal FOV, then triangle count and group name. The importer converts to Unreal centimetres.
- [Epic's Unreal MCP setup](https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-mcp-in-unreal-editor?application_version=5.8) · [Epic's Python scripting guide](https://dev.epicgames.com/documentation/en-us/unreal-engine/scripting-the-unreal-editor-using-python) · [Codex MCP configuration](https://developers.openai.com/codex/mcp/)
