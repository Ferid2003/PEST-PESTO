# Farm, crops, fields and valley map

**Status:** Prototype · **Design target:** [Farming](../Design/Farming.md), [GDD 02](../GDD/02_Farm_and_Animals.md), [Restaurant_Farming](../Design/Restaurant_Farming.md), [LevelArchitecture: The farm](../Design/LevelArchitecture.md#the-farm)

## Where it lives
`Unreal/Content/Farm/` (`Maps/FarmTest`, `Maps/FarmValley`, `Blueprints`, `Crops/<Crop>`, `Env/Meshes`). Crop source art: `Art/Blender/Crops/` (built by `Art/Blender/Scripts/crops.py`), copies in `Unreal/SourceArt/Farm`.

## How it works
- `BP_FarmPlot`: soil plot. It keeps its box and its place in a field; the C++ components `Plot` and `Look` do the rest. The use key does the one thing the plot needs. Rules: [Farming](../Design/Farming.md).
- `BP_FieldSection`: one per buyable field. Set `FieldId` and `Price`. Its `Plots`, `WildActors` (overgrowth) and `OwnedActors` (good fence) arrays point at level actors and are shown or hidden when `Owned` changes. In the editor both versions overlap; only Play applies the state.
- `BP_FarmGameState` holds the replicated bank (`Coins`), `OwnedFields` and active boosts.

### The C++ part
The code is in `Unreal/Source/PestPesto/Farm/`.

| File | Job |
| --- | --- |
| `FarmRules.h` | All rules, in plain C++. Tested without Unreal: `tools/farm_sim/run.sh` |
| `PestPlotComponent` | One plot: state on the server, a small replicated `View` for everyone, the prompt text |
| `PestFarmWorkComponent` | The player's side: hold the use key to work, watering can, wider tools, faster together |
| `PestFarmSubsystem` | Reads the crop table, ticks all plots once a second, saves the farm, carries out upgrade actions |
| `PestPlotLookComponent` | Draws a plot from its `View` |
| `PestFarmObjects` | Actors for `farm_setup.py`: water source, sprinkler, machine, raised-bed plot and fruit tree. They are [swappable](Swappable.md): machines and the sprinkler have one version, Standard |
| `PestFarmMachineComponent` | Mill (2 Wheat, 20 s, Flour), olive press (3 Olive, 30 s, OliveOil), compost bin (Greens 1, any crop 2, batch 4, 45 s, Compost) |
| `PestSprinklerComponent`, `PestWaterSourceComponent` | Sprinkler; well and taps |
| `PestSeedBoxComponent` | Seed drawers: 4 seeds of every crop the player has run out of. A crop's `Reputation` in `farm_crops.json` keeps its seed back until the team has that much |
| `AnimalRules.h`, `PestAnimalPenComponent` | The animal pens, see [Animals](Animals.md) |

**To set it up again in the editor** (done in the project; needed for a new map or after a reset): `Unreal/Content/Python/farm_setup.py` does most of it. Run `softink_import` (farm sets) and `import_player.farmer()` first.
0. Models made for this system: hand mill, olive press, flour sack and oil bottle in `Unreal/SourceArt/SoftInk/FBX/Farm`, from `Art/Blender/Scripts/softink/farm_goods.py` (needs the Soft Ink kit from its own branch). The same script renders the icons.
   Rice, watermelon, cocoa, grape, mushroom and truffle have no Soft Ink models yet: `stand_ins(folder)` imports the older ones from `Art/Blender/Crops`.
1. `icons()`, then `items()`: adds `Greens`, `Compost`, `Flour`, `OliveOil` and a crop and `<Crop>Seed` item for each new crop to `DA_GameData`.
2. By hand in `BP_FarmPlot`: empty the events and `Interact`, so the old growth logic stops. Then `plot()` adds `PestPlotComponent` and `PestPlotLookComponent`, which draws the soil, plant, weeds, pests and stake. Plots in a field that isn't bought are hidden, and a hidden plot counts as closed, so `BP_FieldSection` stays as it is.
3. `tools()`: fills in the hand tools on `BP_Farmer`'s `FarmWork`. `BP_Farmer` already calls `StartWork` when the use key goes down on a farm spot and `StopWork` when it is let go. Check that taps, machines and compost bin count as farm spots too (`FarmWork.IsLookingAtFarm`).
4. By hand in `BP_FarmHUD`: show `FarmWork.GetPrompt` when it isn't empty. It covers plots, water, mill, press and compost bin.
5. By hand in `SG_PestPesto`: add one `PestFarmSave` variable. Call `SaveFarm` before saving and `LoadFarm` after loading, with the seconds spent in the arena.
6. `build()` with FarmValley or L_Valley open: taps, compost bin, hand mill, olive press, seed drawers, a sprinkler on field 4, four fruit trees, vines, a cocoa tree, and mushroom and truffle spots. In L_Valley also the six beds of the Orto. It also puts boxes with the tag `PestFarmZone` around the fields, the pens and the machines, for upgrades that work on the farm. It backs the map up first; `L_Valley` keeps its actors in separate files, so its copy goes to `Saved/Farming/Backup`. `check()` lists what is missing. Don't run `build()` again in a map that has its farm: plots get new names, and crops planted there in saved games are lost. It refuses without `build(again=True)`.
7. `parcels()` with L_Valley open (written, not run in Unreal yet): the fields for sale and the animal pens. It adds only what is missing, so it is safe to run again. `parcels(undo=True)` takes it all away.

**To test it:** the console command `Pest.FarmSpeed 20` ripens a tomato in 12 seconds. With 2 players: plant tomato beside basil, let one plot dry out and weed the other, compare the grades, then go to the arena and back and check the crops are still there.

## Maps
- `FarmTest`: 18 plots in 3 rows (back row starts ripe) and a showcase strip of every crop at stages 1 to 4.
- `L_Valley`: the farm of the final game, the place to test. The Orto (6 raised beds, 24 plots) from the start. `farm_setup.parcels()` (not run yet) makes fields 2 to 6 of Parcels 2 and 3 and places the four pens: one field is a row of 4 raised beds with 16 plots, at the prices of `economy.json`. Their signs stand on both sides of the path between the parcels. The last row of Parcel 3 stays decoration (it becomes field 7 if `economy.json` gets one). Each parcel has a tap, two sprinklers cover field 4, and a second lemon and olive tree stand between the Orto and the greenhouse.
- `FarmValley`: the old draft farm, kept as a reference. 6 fenced fields of 16 plots along both sides of a 4.6 m dirt road (y = 0). Field 1 is owned at start; fields 2 to 6 cost 150, 450, 1200, 2500 and 4500 coins (`economy_setup.fields()`). Farmhouse and pergola, well, barn, olive grove, cypress windbreaks, dry-stone walls, sea at the end of the lane. Regular map (not World Partition).
- Environment meshes are draft Geometry Script art with the palette baked into vertex colours (`M_Env_VC`, `M_Env_VC_Foliage`). Terrain is one mesh, `SM_Env_Terrain`, not a Landscape.

## Data
Balanced numbers: crops in `farm_crops.json`, animals in `farm_animals.json`, field and seed prices in `economy.json` (put into the map and items by `Content/Python/economy_setup.py`), limits in `FarmRules.h` and `AnimalRules.h`. How they were chosen: [Balance](../Design/Balance.md).

`farm_crops.json` has 22 crops: 16 for the field, the trees and vines Lemon, Olive, Cocoa and Grape, and the forage spots Mushroom and Truffle. The repo has many more crop models in `Art/Blender/Crops/` that are not imported yet.

**Adding a crop:** add a row to `farm_crops.json`, import its models (`SM_Farm_<Crop>_Stage01` to `04` and `_Harvest`; other names go in `MODELS` of `farm_setup.py`), add its icons, then run `items()` and `plot()`. `check()` says what is missing.

## How to test
`L_Valley`, with `Pest.FarmSpeed 20`: till, plant, water, wait 20 s or so, harvest. When the parcels are there, buy the next one at its sign and check the overgrowth swaps for tilled plots on both players' screens.

## Known limits
- `SM_Farm_SoilPlot` imports with flipped top faces; `M_Soil_Tilled` is two-sided as a workaround. Real fix: recalculate normals in the Blender source.
- Crops cannot be sold (design rule). No hose yet.
- With 2 players, the host can come home from the arena with a copy of the other player's bag: `BPC_Progression` stores bags by player order. Crops, pens and coins come back right.
- Growth for the time spent in the arena ignores the field's own upgrade.
- Rice, watermelon, cocoa, grape, mushroom, truffle and the seed drawers still use older or borrowed models.
- Not tested: `L_Valley` with 2 players, 3 or 4 players, two separate PCs, a whole day at normal speed.
- In `L_Valley` the ground players walk on differs from the ground they see: more than 10 cm at 153 of 400 measured points, up to 2.7 m on the knoll by the mill.
- The farm Blueprints, items and `FarmValley` use Soft Ink models (`/Game/SoftInk`: Farm, Crops2, Materials, Textures) that are not on this branch, except the hand mill, olive press, flour and oil. Without the Soft Ink import those crops, tools and yard props are missing.
- The target valley layout (World Partition `L_Valley`) is in [LevelArchitecture](../Design/LevelArchitecture.md); a backdrop pass is in an open PR (branch `claude/project-thread-yuygkm`, `Unreal/VALLEY.md`).

## Pictures
From Play-in-Editor on 2026-12-24.

| | |
| --- | --- |
| ![Field 1](Images/Farm/field.jpg) Field 1 in `FarmValley` | ![Two players](Images/Farm/two_players.jpg) Two players on one field |
| ![Yard](Images/Farm/yard_seed_drawers.jpg) Seed drawers, olive press, hand mill and tap | ![Beds](Images/Farm/valley_beds.jpg) The empty Orto beds in `L_Valley` |

## Changes
- 2026-12-24: `parcels()` puts the fields for sale and the pens into `L_Valley` (tried only against a stand-in for the editor). `build()` no longer remakes an existing farm by accident.
- 2026-12-24: the farm assets are on this branch. A harvest or a pen rounds its bonus by chance, so Heirloom Tomato's 10% gives an extra piece now and then. `hide_bed_decor()` in `farm_setup.py` hides the show cabbages and tomatoes in the six `L_Valley` beds; `hide_bed_decor(undo=True)` brings them back.
- 2026-12-24: **connected and tested** in Play-in-Editor. FarmValley alone and with a host plus one joining player: all plot work, machines, well, sprinkler, seed drawers with an old save, forage, vines, companions, Superb harvests, two players on one plot, saving, an arena trip. `L_Valley` alone. Rewards and upgrades of 10% count on small harvests too: the part of a piece is a chance of a whole one.
- 2026-12-24: balanced crop times, yields, watering, seed gates and field prices.
- 2026-12-24: `Player.Reach` upgrades count for farm work, and `build()` places the farm zones.
- 2026-12-24: potato, cucumber, eggplant, pepper, watermelon, rice, grape, cocoa, mushroom and truffle added, so every dish has its ingredients. Seed drawers. Bottled Thunder no longer picks an orchard or a forage spot as its field. Seed Saver's Drawer works below 50% now: the chance was rounded away.
- 2026-12-22: new farming system written in C++ with its own rule tests; not connected in the editor yet.
- 2026-12-17: farming prototype. 2026-12-18: buyable fields, selling removed.
