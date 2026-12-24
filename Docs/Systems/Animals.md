# Animals and pens

**Status:** Prototype · **Design target:** [Farming: animals](../Design/Farming.md#animals), [GDD 02](../GDD/02_Farm_and_Animals.md), [LevelArchitecture: The animal yard](../Design/LevelArchitecture.md#the-animal-yard), [Tycoon_Economy](../Design/Tycoon_Economy.md)

Design rule: animals are never killed. They produce on timers.

## Where it lives
`Unreal/Content/Animals/` (meshes) and `BP_AnimalPen` in `Content/Farm/Blueprints`. Source models: `Art/Blender/Animals/` (tracking list in its README; 7 animals: sheep, cow, goat, chicken, turkey, duck, bee, each with growth stages and products), copies in `Unreal/SourceArt/Animals`.

## How it works
- `BP_AnimalPen`: `Kind` 0 hens, 1 cows, 2 sheep, 3 bees; `PenSize`, `AnimalCount`. It has the fence, the animals, the sign and its own upgrade track (`DA_Upgrade_HenHouse`, `CowBarn`, `SheepPen`, `Beehives`; U buys it from the bank). The C++ component `Animals` does the rest.

### The C++ part
`Source/PestPesto/Farm/PestAnimalPenComponent` holds happiness and products. The rules are plain C++ in `AnimalRules.h`, tested by `tools/farm_sim/run.sh`. The rows are in `Content/Data/farm_animals.json`.
- Holding the use key does the one thing the pen needs: collect, feed (any crop or greens in the hand; bees get water from the can), then pet. The player's `FarmWork` handles it, like a plot.
- **Upgrades and consumables:** `Animal.Speed` (timer), `Animal.HappinessDecay` (loss, can be 0), `Animal.Yield` (extra products per collection), `Animal.DoubleChance`, `Animal.PenSlots` (more animals: the component adds their models and products). `Animal.Yield` and `Animal.DoubleChance` are read for the collecting player, so job perks count too.
- **Events:** `Animal.Collected`, `Animal.Fed`, `Animal.Petted`, with the row name as Kind (`Chicken`, `Cow`, `Sheep`, `Bee`).
- Pens are in the farm's save (`FPestFarmSave.Pens`).

**To set it up again in the editor** (done in the project):
1. In `BP_AnimalPen`, empty the production timer and `Interact`. Keep the fence, the animals, the sign and the `U` upgrade.
2. `farm_setup.pens()` adds the component `Animals`. `farm_setup.build()` tells every pen in the map which animal it has.
3. Sign: on `Animals.OnChanged`, show `Animals.GetSign`. Set `Animals.PenSpeed` from the pen's own upgrade track when it changes.
4. In `BP_FarmGameState`, set `AnimalSpeedBonus` and `AnimalYieldBonus` of the farm subsystem from `BoostMult("AnimalSpeed")` and `BoostMult("AnimalYield")`, next to `GrowthBonus`.

**To test it:** `Pest.FarmSpeed 20`. Collect from each pen, feed a favourite and another crop, pet twice (the second waits a minute), water the bees. Buy Room for One More: one more animal stands in each pen. With 2 players the sign and prompt agree. Go to the arena and back: happiness and products are kept.

## Data
At 60% happiness (`farm_animals.json`):

| Pen | Gives | Every |
| --- | --- | --- |
| Hen House (4 hens) | 3 Fresh Eggs | 80 s |
| Cow Barn (2 cows) | 3 Cow Milk | 100 s |
| Sheep Pen (3 sheep) | 1 Sheep Milk + 1 Wool | 100 s |
| Beehives (3 hives) | 1 Wildflower Honey | 120 s |

## How to test
`L_Valley` once its pens are placed ([what it still needs](World_DayNight.md#what-l_valley-still-needs)). Wait for "ready", hold E, check the items.

![Hen pen with its sign](Images/Farm/animal_pen.jpg)

In `L_Valley`, `farm_setup.parcels()` places the pens (written, not run in Unreal yet): hens in the coop yard, cows in the paddock beside the barn, sheep in the fold, beehives in the meadow behind the market stalls. The first three yards have their own fences, so the pen's fence is hidden there.

## Known limits
- The upgrade board still marks the eight pen upgrades and Happy Pasture as coming later (`COMING_LATER` in `upgrade_catalog.py`, `NOT_ON_SALE` in `setup_consumables.py`). They can go on sale now.
- The journal's number of collected goods is approximate, and the sign no longer shows the pen's level.
- Animals are unrigged static meshes; bees are not animated. Goat, turkey and duck are modelled but not in the build.
- Rigging candidates: Mesh2Motion (bird and quadruped rigs), see [Docs/Tools.md](../Tools.md).

## Changes
- 2026-12-24: places for the four pens in `L_Valley`.
- 2026-12-24: **connected and tested** in FarmValley, alone and with 2 players: collecting, feeding, petting, watering bees, one more animal per pen, saving and an arena trip.
- 2026-12-24: balanced the rows of `farm_animals.json`.
- 2026-12-24: new pens with happiness, feeding and petting written in C++, connected to the upgrade effects; not in the editor yet.
- 2026-12-18: pens added with the full day loop.
