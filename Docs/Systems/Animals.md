# Animals and pens

**Status:** Prototype · **Design target:** [GDD 02](../GDD/02_Farm_and_Animals.md), [LevelArchitecture: The animal yard](../Design/LevelArchitecture.md#the-animal-yard), [Tycoon_Economy](../Design/Tycoon_Economy.md)

Design rule: animals are never killed. They produce on timers.

## Where it lives
`Unreal/Content/Animals/` (meshes) and `BP_AnimalPen` in `Content/Farm/Blueprints`. Source models: `Art/Blender/Animals/` (tracking list in its README; 7 animals: sheep, cow, goat, chicken, turkey, duck, bee, each with growth stages and products), copies in `Unreal/SourceArt/Animals`.

## How it works
- `BP_AnimalPen`: `Kind` 0 hens, 1 cows, 2 sheep, 3 bees; `PenSize`, `AnimalCount`. Class-default arrays hold meshes, produce item ids, amounts, base times and upgrade tracks (`DA_Upgrade_HenHouse`, `CowBarn`, `SheepPen`, `Beehives`).
- Production speed = upgrade stat x `BoostMult("AnimalSpeed")`; amount x `BoostMult("AnimalYield")`. Timers replicate.
- Press E at a pen when its sign says ready; U upgrades it from the bank.

## Data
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
- Soft Ink versions of all seven animals and their stages are in the owner's Unreal project since 2026-12-23, but not in this repo's snapshot and not tested in the game ([details](../../Art/Blender/SoftInk/README.md)). The adult and young sheep still need one re-import, for a cleaner fleece. They keep the names and pivots of the old meshes.
- Rigging candidates: Mesh2Motion (bird and quadruped rigs), see [Docs/Tools.md](../Tools.md).

## Changes
- 2026-12-18: pens added with the full day loop.
