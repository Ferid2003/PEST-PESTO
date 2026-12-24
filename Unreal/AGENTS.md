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

Targets at 1920 x 1080 output (decision D-38): 120 FPS on the development PC, so the mean frame, the game thread, the render thread and the GPU each stay below 8.3 ms, also with 24 enemies in the arena or a full restaurant; 60 FPS (16.7 ms) on integrated graphics with the lighter preset of the settings menu. No single frame above 25 ms. The full look must stay as it is. Also at least 2 GB system RAM free, under 3.5 GB dedicated GPU memory on the 4 GB target. The editor once froze at about 20 GB RAM during a big scripted import: save after every step and avoid huge single calls.

For comparisons use the same camera, real-time game view and dimensions. Exclude background throttling and shader compilation. Record GPU, mean frame time and p95 over repeated runs.

**Measuring.** `Content/Python/perf_measure.py` does this for you: it visits fixed viewpoints in the open map, records frame times, takes a picture of each and switches things off one by one to see what they cost. In an arena it also records a fight, notes every long frame with the number of enemies, and then adds enemies up to 32 to show what each one costs. Start it outside the editor (the command is at the top of the file); results go to `Saved/Perf/`. Run it twice before a change, because the difference between two equal runs is the noise. After the change, `python tools/perf_compare.py <before> <after>` puts the frame rates and the pictures side by side. Keep a change only if it is faster by more than the noise and the pictures still match.

**Fixes that keep the look.** `Content/Python/perf_fixes.py` holds small ones that can each be undone: far plants stop swaying, fur skips the sway maths, and the ink line leaves early where it has faded out. They are not applied or measured yet.

The Medium settings and the Lumen switch above apply only in the editor. The game started outside it uses the engine's defaults, so it can look and run differently; `perf_measure.py` sets Medium itself unless told otherwise.
