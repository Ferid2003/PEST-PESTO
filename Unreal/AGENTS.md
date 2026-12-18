# Working on the two camera studies

## Development performance

Budget for a Ryzen 7 4800H, 16 GB RAM, a GTX 1650 Ti with 4 GB VRAM and roughly 150 GB free storage. On 2026-12-15 Unreal and NVIDIA identified the audit machine's active GPU as a GTX 1660 Ti with 6144 MiB VRAM. C had 156 GiB available. Recheck free space before large imports or cache builds. The 4 GB target still needs a hardware test.

Use Medium for everyday editing. Content/Python/init_unreal.py requests all 11 Medium quality groups on the first editor tick. Config/DefaultEditor.ini sets the desktop viewport to 70% with no 720p floor. The SystemSettingsEditor section in Config/DefaultEngine.ini selects temporal AA and disables Lumen passes. Keep conventional shadows, ray tracing off, and the existing two shadowed Bistro lights and three shadowed Foundry lights as the starting budget. Profile extra shadow casters. Preserve the warm Bistro and cool crew against orange furnaces. Review fine edges and highlights at full resolution before art sign-off.

Proposed development targets at 1920 × 1080 viewport output and 70% internal scale are 60 FPS (16.7 ms per frame), a 95th percentile frame time below 33.3 ms and GPU time below 12 ms. Aim for at least 2 GB system RAM available and keep total dedicated GPU memory use below 3.5 GB on the 4 GB target. These are budgets. The December audit measured a smaller 974 × 548 camera area with no gameplay.

For comparisons use the same active LookDev take, real-time game view and camera dimensions. Exclude background throttling and shader compilation. Record GPU, mean frame time and p95 over repeated runs, and restore throttling afterward. Verify the GPU profiler shows 70% input dimensions after reopening. See Saved/PerformanceAudit/20261215_164817/Report.md for results and rollback.

## Camera workflow

The owner wants real Unreal renders for art direction. Use the local Unreal MCP connection to inspect the open project and cameras. See README.md for names, paths and first-run steps. The camera studies are staged, with no gameplay simulation. The owner disliked the earlier generated concept art. Use only frames captured from the actual Unreal scene when showing the two looks.

Check the active project and level before editing. A successful tool listing alone does not identify the level. If the project has never been built, the editor-side Python entry point is pp_editor.build(). It creates a new map and materials. If LookDev already exists, work on the intended take and preserve earlier versions. The sets are separate from each other in one map. Keep combat out of the bistro and farm.

In an Unreal Python session, import pp_editor and call pp_editor.capture("Bistro") or pp_editor.capture("Foundry"). Allow time for shader compilation and each asynchronous capture. Inspect the returned file path and open the image before claiming success. The two script wrappers in Scripts also work as manual entry points when editor Python is unavailable through MCP. Treat lighting, color and framing as unverified until the first renders are inspected.
