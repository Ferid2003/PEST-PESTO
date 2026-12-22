# Upgrades, consumables, levels and Tips

**Status:** Planned: the code is written and its rules are tested, but it has never been compiled or run in Unreal · **Design target:** [Upgrades_Catalogue](../Design/Upgrades_Catalogue.md) (full list), [Tycoon_Economy](../Design/Tycoon_Economy.md)

## Where it lives
| File | What |
| --- | --- |
| `Unreal/Content/Python/upgrade_catalog.py` | The source of every upgrade, level, perk and consumable. Edit this one |
| `Unreal/Content/Data/upgrades.json` | Made from it, read by the game |
| `Unreal/Source/PestPesto/Effects/PestEffects.h` | The functions other systems call, in C++ and as Blueprint nodes |
| `.../EffectsCore.h/.cpp` | The rules in plain C++17, without Unreal |
| `.../PestEffectsState.h/.cpp` | Loading, saving, replication and buying |
| `.../PestUpgradeBoard.h/.cpp` | The upgrade board (K), in Slate |

## How it works
- **Nothing to place in a map.** `UPestEffectsSubsystem` starts in every game world. The server spawns one replicated `APestEffectsOwner` for the team and one per player.
- **Reading:** a system asks `StatMult(Stat, Player)` (1 = neutral), `StatAdd` (0 = neutral) or `HasFlag`. The server and clients get the same answer.
- **Reacting:** on the server a system calls `Notify(Event, Player, Location, Subject, Kind)` when something happens. That pays Tips and job XP, counts "every 5 dishes" and starts timed effects.
- **Acting:** when an upgrade wants something done in the world, `OnAction` (Blueprint: `OnActionEvent`) fires on the server and the owning system does it. Never call `Notify` for those changes.

| Action | Owner |
| --- | --- |
| GrowPlots, GrowField, GrowAll, HarvestPlots, WaterAll | Farm |
| AddPatience, RaiseGrade, SpawnGoldenGuest, CleanTables | Restaurant |
| GiveItem | Player inventory |

- **Stacking:** multiplier = (1 + all upgrades, levels, perks and triggered effects), at least 0.2, times each consumable (that product is at most 3, except guest patience and burn time). Flat bonuses add up.
- **Consumables:** the same one again lasts longer, never stronger. A new meal replaces the oldest one unless Second Stomach makes room. An item that can't do anything here is not used up.
- **Team stats:** stats in `TEAM_ONLY` are read without a player, so personal upgrades can't use them. The checker enforces this.
- **Places:** give an actor the tag `PestFarmZone` or `PestKitchenZone`, and its bounds count as the farm or kitchen.
- **Money:** `GetCoins`, `AddCoins` and `SpendCoins` use the `Coins` variable of `BP_FarmGameState`. Reputation, Tips and Essence are stored here.
- **Saving:** slot `PestPestoEffects`, every 30 s when something changed, on every purchase and when a map closes. Players are found by online account, or by join order when nobody is signed in.
- **Arena:** growth earned there (Moon Garden) waits in the save until the farm is loaded.

## Data
Everything is in `upgrade_catalog.py`. **All prices, timers and counts are placeholders.**

**Adding an upgrade:** add an `up(...)` call that uses known stats, events and actions, then run `python tools/check_upgrades.py --write`. A new stat also needs a line in `STATS` and a system that reads it.

## How to test
Without Unreal: `python tools/check_upgrades.py` and `python tools/tests/run_effects_test.py`.

In Unreal, 2 players on a listen server:
1. Press K on both. Buy Living Soil as player 2. The coins drop and the level shows for both.
2. Water plots and check that Tips and the Farmer level rise only for the player who waters.
3. Use a Fertile Moon and check that crops grow faster for both. Use an Espresso Shot and check that only one player moves faster, without stutter.
4. Travel to the arena and back, then stop and play again. Levels, Tips and effects are kept.

## Known limits
- To do in the editor: compile the module, call `Notify("Day.Started")` from `BP_DayNight` only in maps without an `APestRestaurant` (the restaurant sends it once per new day), tag the farm zone (`setup_restaurant.py` places the kitchen one), add `EffectName`, `UseStyle` and `UseSeconds` to `PDA_Item`, make the consumable items, and move the old tracks and power-ups over (`replaces` in the catalogue names each old one).
- The bank is saved by the farm save and upgrades by this one. A crash between the two can lose or refund a purchase.
- The looks described for each upgrade have no art yet.
- Relics, zones, buy-pads and gun mastery from the Tycoon design are not part of this.
- Progress is kept in the host's save. It doesn't follow a player to another host yet.

## Changes
- 2026-12-22: written, waiting for the first compile.
