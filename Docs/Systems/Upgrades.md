# Upgrades, consumables, levels and Tips

**Status:** Partly built: the board, buying, saving, effects and the 33 items work in Unreal with 2 players. Most stats are only read by the new C++ systems, which are not connected in the Blueprints yet · **Design target:** [Upgrades_Catalogue](../Design/Upgrades_Catalogue.md) (full list), [Tycoon_Economy](../Design/Tycoon_Economy.md)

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
- **New day:** `BP_DayNight` sends `Day.Started` once per day number, when the team comes home from the arena or after a skipped night, and never when an `APestRestaurant` is in the map (it sends its own). The last day that started is kept in its own save slot, `PestPestoDay`; copy or reset it together with the other saves.
- **Items:** `Content/Python/setup_consumables.py` makes or updates one `DA_Item_FX_<id>` per consumable and appends them to `DA_GameData.Items`. Run it again after changing the catalogue.
- **Saving:** slot `PestPestoEffects`, every 30 s when something changed, on every purchase and when a map closes. Players are found by online account, or by join order when nobody is signed in.
- **Arena:** growth earned there (Moon Garden) waits in the save until the farm is loaded.

## Data
Everything is in `upgrade_catalog.py`. **All prices, timers and counts are placeholders.**

**Coming later:** upgrades named in `COMING_LATER` show on the board as "Coming later" and can't be bought, because nothing reads their effect yet (animal pens, espresso, Charms). When the system works, delete the name and run the checker with `--write`; no C++ build is needed.

**Adding an upgrade:** add an `up(...)` call that uses known stats, events and actions, then run `python tools/check_upgrades.py --write`. A new stat also needs a line in `STATS` and a system that reads it.

## How to test
Without Unreal: `python tools/check_upgrades.py` and `python tools/tests/run_effects_test.py`.

In Unreal, 2 players on a listen server:
1. Press K on both. Buy Living Soil as player 2. The coins drop and the level shows for both.
2. Water plots and check that Tips and the Farmer level rise only for the player who waters.
3. Use a Fertile Moon and check that crops grow faster for both. Use an Espresso Shot and check that only one player moves faster, without stutter.
4. Travel to the arena and back, then stop and play again. Levels, Tips and effects are kept.

## Known limits
- To do in the editor: tag the farm zone `PestFarmZone` (FarmValley has no single actor for it; `BP_FieldSection` is a candidate), connect the farm, player and restaurant systems that read the stats, and move the old tracks and power-ups over (`replaces` in the catalogue names each old one).
- No shop sells the new items yet. Once the farm, kitchen and dining systems read their stats, run `setup_consumables.stock_shop()`: it puts 9 of the 10 `Market` consumables on sale (Happy Pasture waits until the animal pens read `Animal.*`, see `NOT_ON_SALE`) and takes the old power-ups they replace out of the shop. The other 23 come from the kitchen, combat drops, upgrades and achievements, and none of those hand them out yet. Icons and meshes are borrowed.
- Tested on one PC only, with 2 players in one process. Not tested: two separate PCs, a packaged game.
- The board is one per process, and the clock runs while it is open.
- The board's font constructor is deprecated in 5.9 (warning only).
- The bank is saved by the farm save and upgrades by this one. A crash between the two can lose or refund a purchase.
- The looks described for each upgrade have no art yet.
- Relics, zones, buy-pads and gun mastery from the Tycoon design are not part of this.
- Progress is kept in the host's save. It doesn't follow a player to another host yet.

## Changes
- 2026-12-23: first compile (game and editor), items made, day start added, two-player test passed. Fixed: keys stayed dead after travelling with the board open.
- 2026-12-22: written, waiting for the first compile.
