# Unreal project notes

Read the root [`AGENTS.md`](../AGENTS.md) first. This file only adds what is specific to the `Unreal/` folder.

## This folder
- `PestPesto.uproject` (UE 5.9). Plugins: Python Editor Script, Editor Scripting Utilities, Geometry Script, Model Context Protocol, All Toolsets.
- It is a snapshot of the live project on the owner's PC, which is not a git checkout. Copy changed files here after editor work and open a PR.
- `Content/Python/init_unreal.py` sets Medium quality on editor start. `pp_editor.py`, `pp_mesh.py`, `Scripts/*.py` and `SourceArt/*.bin` belong to the old LookDev camera studies and are not part of the game.
- `.codex/config.toml` points Codex at the local Unreal MCP server.
- `Source/PestPesto` is the one C++ module (UE 5.9, Visual Studio 2022 Build Tools 14.44.35230 on the owner's PC). Its [README](Source/PestPesto/README.md) says who owns which folder. Everyone who opens the project needs a compiled build.
- `Content/Data/` holds JSON and fonts that the C++ reads at runtime. They are not `.uasset` files.
- System docs: [`Docs/Systems/`](../Docs/Systems/README.md).

## Development performance
Budget for a Ryzen 7 4800H, 16 GB RAM, a GTX 1650 Ti with 4 GB VRAM and roughly 150 GB free storage. On 2026-12-15 Unreal and NVIDIA identified the audit machine's active GPU as a GTX 1660 Ti with 6144 MiB VRAM. Recheck free space before large imports or cache builds. The 4 GB target still needs a hardware test.

The project targets **DirectX 12 with Shader Model 6** (`Config/DefaultEngine.ini`, decision D-30). Nanite does not run without it: on Shader Model 5, Unreal silently draws reduced fallback meshes. If a dense mesh looks coarse, check the log line that names the RHI and feature level first.

Use Medium for everyday editing. `Config/DefaultEditor.ini` sets the desktop viewport to 70% with no 720p floor. The SystemSettingsEditor section in `Config/DefaultEngine.ini` selects temporal AA and disables Lumen passes. Keep conventional shadows, ray tracing off, and few shadow-casting lights (the trattoria uses 2 of 7). Profile extra shadow casters.

Targets at 1920 x 1080 output and 70% internal scale: 60 FPS (16.7 ms), p95 frame time below 33.3 ms, GPU time below 12 ms, at least 2 GB system RAM free, under 3.5 GB dedicated GPU memory on the 4 GB target. The editor once froze at about 20 GB RAM during a big scripted import: save after every step and avoid huge single calls.

For comparisons use the same camera, real-time game view and dimensions. Exclude background throttling and shader compilation. Record GPU, mean frame time and p95 over repeated runs.
