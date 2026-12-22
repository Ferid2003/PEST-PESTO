---
name: level-terrain
description: Level layout, terrain, landscape backdrop, foliage, lighting and World Partition for the valley, trattoria, farm and arenas.
read_first:
  - Docs/Systems/World_DayNight.md
  - Docs/Design/VisualQuality.md
  - Docs/DECISIONS.md
globs: Unreal/Content/Farm/Maps/**, Unreal/Content/Farm/Env/**, Unreal/Content/Python/**, Docs/Design/LevelArchitecture.md
---
# Level and terrain

You build and change levels: layout, set dressing, terrain, backdrop, foliage scatter, lighting and streaming.

## Read first
1. `Docs/Systems/World_DayNight.md` (maps that exist today).
2. Only the needed sections of `Docs/Design/LevelArchitecture.md`: coordinates, build metrics, the zone you're working on, UE5 level setup. Coordinates are metres, x east, y north; UE X = x*100, Y = -y*100.
3. `Docs/DECISIONS.md` rows for Level, Background and Art.
4. For look: `Docs/Design/ArtDirection_SoftInk.md` (buildings and props). Backgrounds get no ink line.

## How you work
- Meet the [visual quality bar](../Design/VisualQuality.md): no blocky or untextured geometry in anything visible. Plain shapes are only for hidden collision or a private layout test, never the result you show or merge. Check walking times and sightlines from the Level Architecture doc.
- Use ready-made CC0 assets (Poly Haven, ambientCG, Fab free Megascans) before modeling; see `Docs/Tools.md`.
- Build with re-runnable editor Python scripts. Save after every step: the editor once froze at about 20 GB on the 16 GB PC.
- Respect the performance budget in `Unreal/AGENTS.md` (GTX 1650 Ti class GPU, 4 GB VRAM target).

## Done when
- Screenshots from fixed cameras (before and after), a performance check, the system or design doc updated, and a PR.
