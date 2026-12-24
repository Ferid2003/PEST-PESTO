# Pest & Pesto: instructions for AI agents

This file is the entry point for every AI tool (Claude Code, Codex, Cursor, Copilot, Gemini, ChatGPT and others). Tool-specific files (`CLAUDE.md`, `GEMINI.md`, `.claude/`, `.cursor/`) only point back here. Keep this file under about 120 lines.

## The project
- First-person co-op (1 to 4 players, listen server) restaurant management, farming and night arena FPS. PC. Unreal Engine **5.9**.
- Day side: a Mediterranean valley with a family trattoria and a farm. Night side: wave combat against parasites in separate arena maps.
- **The design is not final.** Features get added, changed and removed. Docs describe the current state; [`Docs/DECISIONS.md`](Docs/DECISIONS.md) records why.

## Repo layout
| Path | What |
| --- | --- |
| `Unreal/` | Snapshot of the UE project (`PestPesto.uproject`; `.uasset`/`.umap` in Git LFS). Gameplay is Blueprints + data assets. New systems are C++ in one shared module, [`Source/PestPesto`](Unreal/Source/PestPesto/README.md). |
| `Art/Blender/` | Procedural Blender Python asset sources with `.blend`/`.glb`/`.fbx`/previews |
| `Docs/` | All documentation. Start at [`Docs/README.md`](Docs/README.md) |
| `tools/` | Repo helper scripts (content index, agent context, agent sync) |

## Read in this order, and stop when you have enough
1. This file.
2. [`Docs/RESOURCE_INDEX.md`](Docs/RESOURCE_INDEX.md): find your task, then read only the 1 to 3 files it points to.
3. The role brief in [`Docs/Agents/`](Docs/Agents/README.md) that fits the task.
4. [`Docs/Workflow.md`](Docs/Workflow.md) for the step-by-step scripts.

Treat the index as the baseline, not a cage. Don't read whole long docs; open the section you need. If a local resource is weak or you know a better approach or a free tool, say so in one line before building.

## Roles
| Role | Brief |
| --- | --- |
| Feature developer | [Docs/Agents/feature-dev.md](Docs/Agents/feature-dev.md) |
| Debugger | [Docs/Agents/debugger.md](Docs/Agents/debugger.md) |
| Level and terrain | [Docs/Agents/level-terrain.md](Docs/Agents/level-terrain.md) |
| Animation and rigging | [Docs/Agents/animation-rigging.md](Docs/Agents/animation-rigging.md) |
| Asset artist (3D, textures, sound) | [Docs/Agents/asset-artist.md](Docs/Agents/asset-artist.md) |
| UI and UX | [Docs/Agents/ui-ux.md](Docs/Agents/ui-ux.md) |
| Game designer (design changes, docs) | [Docs/Agents/game-design.md](Docs/Agents/game-design.md) |

**Not sure which role?** Ask the router: `/route <request>` in Claude Code, `@route` in Cursor, or in any other tool "Route this using `Docs/Agents/ROUTING.md`: <request>".

## Rules that always apply
1. **Design rules** live in `Docs/DECISIONS.md` (`Active` rows). Never contradict one; if a task needs to, ask the owner and log the answer.
2. **Docs move with every change and decision.** Before opening a PR, find each kind of change you made in [`Docs/CHANGE_MAP.md`](Docs/CHANGE_MAP.md) and update every file in its row (a feature, rule or art-style change touches several docs). Removed features are deleted from docs, not left as stale text. Run `python tools/check_docs.py`; it must report 0 errors.
3. **Numbers are not design.** Prices, timers and counts come from a simulated balancing pass ([`Docs/Design/Balance.md`](Docs/Design/Balance.md)). After changing one, run `python tools/balance/run.py`.
4. **Server owns state.** Every gameplay change must work with 2 players on a listen server.
5. **Test in `L_Valley`**, the day map of the final game, not in the old `FarmValley` (D-47). **One editor session at a time** on the owner's PC (Unreal MCP at `http://127.0.0.1:8000/mcp`). Stop Play before recompiling Blueprints. Save after every scripted step.
6. **Repeatable work is a script**: editor Python under `Unreal/Content/Python/` or `Unreal/Scripts/`, Blender Python under `Art/Blender/Scripts/`.
7. **Assets:** check existing content and [`Docs/Tools.md`](Docs/Tools.md) before modeling from scratch. Log third-party files in `Docs/CREDITS.md`.
8. **Look:** farm, restaurant and kitchen follow [Soft Ink](Docs/Design/ArtDirection_SoftInk.md). Combat art is outside Soft Ink. Backgrounds have no ink line. **Never build anything the player sees from plain polygons, engine basic shapes or flat untextured low-poly forms**: meet the [visual quality bar](Docs/Design/VisualQuality.md).
9. **Research** about other games stays outside the repo; only our own design goes in `Docs/`.
10. **Git:** branch per feature, one PR per feature or bug batch, describe how it was tested. Regenerate the content index after content changes: `python tools/gen_content_index.py`. List the CHANGE_MAP rows you hit in the PR description.

## Using a chat-only LLM (no repo access)
Run `python tools/agent_context.py <role> [--system <Name>]` and upload the file it writes in `build/agent_context/`. It bundles this file, the role brief and only the docs that role needs.
