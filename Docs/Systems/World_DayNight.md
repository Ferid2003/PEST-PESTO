# World, maps, day and night

**Status:** Prototype · **Design target:** [GDD 01](../GDD/01_World_and_Coop.md), [LevelArchitecture](../Design/LevelArchitecture.md) (UE5 level setup, World Partition `L_Valley`)

## Where it lives
| Map | Path | Use |
| --- | --- | --- |
| FarmValley | `/Game/Farm/Maps/FarmValley` | Main day map today (farm, trattoria, pens, gate) |
| L_Valley | `/Game/Valley/Maps/L_Valley` | New valley with terrain and planting. On the owner's PC only, because it uses licensed assets. Holds the portal to the Bastion |
| FarmTest | `/Game/Farm/Maps/FarmTest` | Crop test bed |
| L_Arena_Cellar | `/Game/Combat/Maps/L_Arena_Cellar` | Night arena, see [Combat](Combat.md) |
| L_Arena_Bastion | `/Game/Combat/Maps/L_Arena_Bastion` | Second night arena, see [Combat](Combat.md) |
| LookDev (legacy) | `Content/Shots/...` | Old camera studies built by `Content/Python/pp_editor.py`; not part of the game |

Play setting: 2 players, listen server (Play > Number of Players, up to 4).

## How it works
| Time | Phase | What happens |
| --- | --- | --- |
| 06:00 to 08:00 | Morning prep | Trattoria closed. Harvest, collect, cook ahead. |
| 08:00 to 20:00 | Open | Customers arrive. "Last orders" at 19:00. |
| 20:00 to 21:00 | Closed | No new customers. |
| 21:00 | Night | Clock stops. The Arena Gate glows; E travels the team to the arena. With no arena map set, the team rests to the next morning. The fight is optional: holding E at the trattoria's sign after closing starts the next day without it. |

- `BP_DayNight`: replicated `Clock`, `Day`, `Phase`; moves the sun, announces phases. `StartNewDay()`, `SkipToClosing()`. One game hour = `HourSeconds` (30 s). In maps with an `APestRestaurant`, the restaurant holds the clock during prep and sets it during service ([Kitchen_Restaurant](Kitchen_Restaurant.md)).
- `BP_ArenaGate` (west of the pens): `ArenaMap` string, uses `ServerTravel`. E during the day closes early; during the closed hour it skips to night. Saves before travel.
- `BP_ValleyGate` (ruined chapel in `L_Valley`): child of `BP_ArenaGate` that leads to the Bastion. Without a `BP_DayNight` in the map it is always open. The team returns to the map it left. Details in [Combat](Combat.md).
- `BP_RewardChest` (Night Chest) sits next to the gate.

## How to test
Set `HourSeconds` low, Play, watch the phase change, use the gate at night and check the team returns to the next morning with progress kept.

## Known limits
- In the owner's `L_Valley` the walkable land is an older shape than the drawn one: more than 10 cm off at 153 of 400 points, up to 2.7 m by the mill (measured 2026-12-24). `Unreal/Content/Python/valley_ground.py` checks and fixes it, but has not run in the editor yet. The script also puts the three mushroom spots back on the land. Don't rebuild the farm for it: `farm_setup.build()` makes new plots, and planted crops in saved games are lost.
- The night fight is optional ([D-41](../DECISIONS.md)). With an arena map set, the clock stops at 21:00 until the team takes the Arena Gate or rests at the trattoria's sign. Resting is not tested in the game yet.
- Travel reloads the map; the farm state survives only through the save system.
- Design wants one streamed World Partition day world (`L_Valley`); today FarmValley is a regular map.
- The prep-phase clock freeze comes with the new restaurant, which has not been played in the engine yet.

## Changes
- 2026-12-22: portal in `L_Valley` to the Bastion.
- 2026-12-18: day loop and Arena Gate. Arena travel fixed in PR 14.
