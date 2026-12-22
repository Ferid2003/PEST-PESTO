# Farm, crops, fields and valley map

**Status:** Prototype · **Design target:** [Farming](../Design/Farming.md), [GDD 02](../GDD/02_Farm_and_Animals.md), [Restaurant_Farming](../Design/Restaurant_Farming.md), [LevelArchitecture: The farm](../Design/LevelArchitecture.md#the-farm)

## Where it lives
`Unreal/Content/Farm/` (`Maps/FarmTest`, `Maps/FarmValley`, `Blueprints`, `Crops/<Crop>`, `Env/Meshes`). Crop source art: `Art/Blender/Crops/` (built by `Art/Blender/Scripts/crops.py`), copies in `Unreal/SourceArt/Farm`.

## How it works
- `BP_FarmPlot`: soil plot. `Stage` 0 = empty, 1 to 3 = growing, 4 = ripe. Each stage swaps in `SM_Farm_<Crop>_Stage0N` with a small pop animation. Growth per stage = `SecondsPerStage` (default 5 s), editable per plot. Tomato shows its stake from stage 3 and regrows to stage 3 after picking; other crops reset to empty.
- Crop data lives in the plot's arrays: `CropNames`, `StageMeshes` (4 per crop), `HarvestMeshes`, `UsesStake`, `RegrowStage`.
- `BP_HarvestPop`: the harvested item pops out with physics and disappears after 3 s. Harvest gives the produce plus 1 or 2 seeds.
- `BP_FieldSection`: one per buyable field. Set `FieldId` and `Price`. Its `Plots`, `WildActors` (overgrowth) and `OwnedActors` (good fence) arrays point at level actors and are shown or hidden when `Owned` changes. In the editor both versions overlap; only Play applies the state.
- `BP_FarmGameState` holds the replicated bank (`Coins`), `OwnedFields` and active boosts.

## The new farming system (written, not connected yet)
The C++ code in `Unreal/Source/PestPesto/Farm/` replaces the logic of `BP_FarmPlot`. It hasn't been compiled in Unreal or played yet.

| File | Job |
| --- | --- |
| `FarmRules.h` | All rules, in plain C++. Tested without Unreal: `tools/farm_sim/run.sh` |
| `PestPlotComponent` | One plot: state on the server, a small replicated `View` for everyone, the prompt text |
| `PestFarmWorkComponent` | The player's side: hold the use key to work, watering can, wider tools, faster together |
| `PestFarmSubsystem` | Reads the crop table, ticks all plots once a second, saves the farm, carries out upgrade actions |
| `PestFarmMachineComponent` | Mill, olive press and compost bin |
| `PestSprinklerComponent`, `PestWaterSourceComponent` | Sprinkler; well and taps |

**To connect it in the editor:**
1. Items in `DA_GameData`: `Greens`, `Compost`, `Flour`, `OliveOil`, and a crop and a `<Crop>Seed` item for each new crop. Import the new crop models.
2. `BP_FarmPlot`: add `PestPlotComponent`, delete the old growth logic, and on `OnChanged` swap the stage mesh, set the soil material's Wetness and Richness, and show weeds, pests and withering. `GetPrompt` calls the component's prompt.
3. `BPC_FarmWork` (child of `PestFarmWorkComponent`): connect `GetHeldItem`, `GetHeldGrade`, `ConsumeHeldItem` and `GiveItem` to `BPC_Inventory`. Add it to `BP_Farmer`; the use key calls `StartWork` and `StopWork`.
4. `BP_FieldSection`: set `bUnlocked` and `FieldId` on its plots.
5. `SG_PestPesto`: add one `PestFarmSave` variable. Call `SaveFarm` before saving and `LoadFarm` after loading, with the seconds spent in the arena.
6. New Blueprints for the mill (2 Wheat, 20 s, Flour), press (3 Olive, 30 s, OliveOil), compost bin (Greens 1, any crop 2, batch 4, 45 s, Compost), sprinkler, well and taps.

**To test it:** the console command `Pest.FarmSpeed 20` ripens a tomato in 12 seconds. With 2 players: plant tomato beside basil, let one plot dry out and weed the other, compare the grades, then go to the arena and back and check the crops are still there.

## Maps
- `FarmTest`: 18 plots in 3 rows (back row starts ripe) and a showcase strip of every crop at stages 1 to 4.
- `FarmValley`: the draft real farm. 6 fenced fields of 16 plots along both sides of a 4.6 m dirt road (y = 0). Field 1 is owned at start; fields 2 to 6 cost 100, 200, 350, 500, 800 coins (placeholders). Farmhouse and pergola, well, barn, olive grove, cypress windbreaks, dry-stone walls, sea at the end of the lane. Regular map (not World Partition).
- Environment meshes are draft Geometry Script art with the palette baked into vertex colours (`M_Env_VC`, `M_Env_VC_Foliage`). Terrain is one mesh, `SM_Env_Terrain`, not a Landscape.

## Data
Crops in the build: Tomato, Wheat, Carrot, Cabbage, Corn, Pumpkin. The repo has many more crop models in `Art/Blender/Crops/` that are not imported yet.

**Adding a crop:** import its 5 FBX files, append to the plot arrays above, to `CropNames` on `BP_Farmer`, and add seed and produce items in `DA_GameData`.

## How to test
FarmTest: plant with E, wait 4 x 5 s, harvest. FarmValley: buy field 2 at its sign and check the overgrowth swaps for tilled plots on both players' screens.

## Known limits
- `SM_Farm_SoilPlot` imports with flipped top faces; `M_Soil_Tilled` is two-sided as a workaround. Real fix: recalculate normals in the Blender source.
- Crops cannot be sold (design rule). Watering, care, quality and production chains are written but not connected (see above). No hose yet.
- Plots are not saved, so crops are lost on every trip to the arena. The new system fixes this.
- The target valley layout (World Partition `L_Valley`) is in [LevelArchitecture](../Design/LevelArchitecture.md); a backdrop pass is in an open PR (branch `claude/project-thread-yuygkm`, `Unreal/VALLEY.md`).

## Changes
- 2026-12-22: new farming system written in C++ with its own rule tests; not connected in the editor yet.
- 2026-12-17: farming prototype. 2026-12-18: buyable fields, selling removed.
