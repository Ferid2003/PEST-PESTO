# Animals and pens

**Status:** Prototype · **Design target:** [Farming: animals](../Design/Farming.md#animals), [GDD 02](../GDD/02_Farm_and_Animals.md), [LevelArchitecture: The animal yard](../Design/LevelArchitecture.md#the-animal-yard), [Tycoon_Economy](../Design/Tycoon_Economy.md)

Design rule: animals are never killed. They produce on timers.

## Where it lives
`Unreal/Content/Animals/` (meshes) and `BP_AnimalPen` in `Content/Farm/Blueprints`. Source models: `Art/Blender/Animals/` (tracking list in its README; 7 animals: sheep, cow, goat, chicken, turkey, duck, bee, each with growth stages and products), copies in `Unreal/SourceArt/Animals`.

## How it works
- `BP_AnimalPen`: `Kind` 0 hens, 1 cows, 2 sheep, 3 bees; `PenSize`, `AnimalCount`. Class-default arrays hold meshes, produce item ids, amounts, base times and upgrade tracks (`DA_Upgrade_HenHouse`, `CowBarn`, `SheepPen`, `Beehives`).
- Production speed = upgrade stat x `BoostMult("AnimalSpeed")`; amount x `BoostMult("AnimalYield")`. Timers replicate.
- Press E at a pen when its sign says ready; U upgrades it from the bank.

## The new pens (written, not connected yet)
`Source/PestPesto/Farm/PestAnimalPenComponent` replaces the pen's timer. The rules are plain C++ in `AnimalRules.h`, tested by `tools/farm_sim/run.sh`. The rows are in `Content/Data/farm_animals.json`. It has not been compiled in Unreal or played.
- Holding the use key does the one thing the pen needs: collect, feed (any crop or greens in the hand; bees get water from the can), then pet. The player's `FarmWork` handles it, like a plot.
- **Upgrades and consumables:** `Animal.Speed` (timer), `Animal.HappinessDecay` (loss, can be 0), `Animal.Yield` (extra products per collection), `Animal.DoubleChance`, `Animal.PenSlots` (more animals: the component adds their models and products). `Animal.Yield` and `Animal.DoubleChance` are read for the collecting player, so job perks count too.
- **Events:** `Animal.Collected`, `Animal.Fed`, `Animal.Petted`, with the row name as Kind (`Chicken`, `Cow`, `Sheep`, `Bee`).
- Pens are in the farm's save (`FPestFarmSave.Pens`). Before, their timers started again after every trip.

**To connect it in the editor:**
1. In `BP_AnimalPen`, empty the production timer and `Interact`. Keep the fence, the animals, the sign and the `U` upgrade.
2. `farm_setup.pens()` adds the component `Animals`. `farm_setup.build()` tells every pen in the map which animal it has.
3. Sign: on `Animals.OnChanged`, show `Animals.GetSign`. Set `Animals.PenSpeed` from the pen's own upgrade track when it changes.
4. In `BP_FarmGameState`, set `AnimalSpeedBonus` and `AnimalYieldBonus` of the farm subsystem from `BoostMult("AnimalSpeed")` and `BoostMult("AnimalYield")`, next to `GrowthBonus`.

**To test it:** `Pest.FarmSpeed 20`. Collect from each pen, feed a favourite and another crop, pet twice (the second waits a minute), water the bees. Buy Room for One More: one more animal stands in each pen. With 2 players the sign and prompt agree. Go to the arena and back: happiness and products are kept.

## Data
In the build now. The new pens use the balanced rows of `farm_animals.json`: 3 Fresh Eggs every 80 s, 3 Cow Milk every 100 s, 1 Sheep Milk and 1 Wool every 100 s, 1 Honey every 120 s, all at 60% happiness.

| Pen | Gives | Every |
| --- | --- | --- |
| Hen House (4 hens) | 3 Fresh Eggs | 45 s |
| Cow Barn (2 cows) | 2 Cow Milk | 70 s |
| Sheep Pen (3 sheep) | 2 Sheep Milk + 1 Wool | 60 s |
| Beehives (3 hives) | 2 Wildflower Honey | 80 s |

## How to test
FarmValley, pens south of the fields. Wait for "ready", press E, check the items and the journal's Animal goods stat.

## Known limits
- Animals are unrigged static meshes; bees are not animated. Goat, turkey and duck are modelled but not in the build.
- Rigging candidates: Mesh2Motion (bird and quadruped rigs), see [Docs/Tools.md](../Tools.md).

## Changes
- 2026-12-24: balanced the rows of `farm_animals.json`.
- 2026-12-24: new pens with happiness, feeding and petting written in C++, connected to the upgrade effects; not in the editor yet.
- 2026-12-18: pens added with the full day loop.
