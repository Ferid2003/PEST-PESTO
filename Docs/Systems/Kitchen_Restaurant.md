# Kitchen, restaurant and guests

**Status:** Compiles in Unreal 5.9, rules tested outside the engine; not played yet · **Design:** [Kitchen_Service](../Design/Kitchen_Service.md), [GDD 03](../GDD/03_Kitchen_and_Restaurant.md), places in [LevelArchitecture](../Design/LevelArchitecture.md#the-kitchen)

## Where it lives
| Path | What |
| --- | --- |
| `Unreal/Source/PestPesto/Restaurant/Pr*.h/.cpp` | The rules, the screens and the controls. Plain C++20 without Unreal types |
| `Unreal/Source/PestPesto/Restaurant/Pest*.h/.cpp` | The Unreal side |
| `Unreal/Content/Data/restaurant_data.json` | Items, steps, dishes, drinks, guests, regulars, kinds of day and every number |
| `Unreal/Content/Python/setup_restaurant.py` | Puts it all into a map |
| `Unreal/Content/Restaurant/` | Building, food and kitchen models |
| `tools/restaurant_tests/` | Rule tests, a scripted player, a day simulator and screen previews |

## How it works
**Rules** (`pr::Sim`, server only): pantry with grades and age, prep tubs, warm shelf, stations and their slots, plates, groups of guests, bills, stars, streaks, mastery, regulars, the daily report. It asks the game for upgrades through `pr::Host` and reports what happened as events.

**What players see** (`pr::View`): a copy of what a client may know, packed into four parts (kitchen, stock, dining, day). `APestRestaurant` replicates each part only when it changed.

**One player** (`pr::Chef`): runs on that player's machine. It turns what they look at and press into a prompt, a panel, a hands-on action, and commands for the server. The server checks distance and the rules again.

| Class | Job |
| --- | --- |
| `APestRestaurant` | One per map. Runs the rules, pays the bank, tells the upgrades, drives `BP_DayNight` (frozen during prep), sends guests, shows plates, pans, dirt and fire, saves (a few seconds after every paid bill or delivery, at closing and when the map changes) |
| `APestSpot` | An unseen place: a station, table, pass, menu board, pantry, sign, the way in or the queue. Holds seats, plates and routes |
| `APestGuest` | A guest. Walks its route, sits, eats, shows a mood. Uses the player characters with other colours |
| `UPestChefComponent` | Added to every player controller at runtime. Finds what you look at, reads keys, sends commands |
| `SPestRestaurantHud` | Draws the layout from `PrHud.cpp` |

**Controls**
| Key | Action |
| --- | --- |
| E | Use what you look at: start, stir, take off, pick up, seat, order, serve, pay. Hold it to wash, clear, mop, put out a fire, call last orders at the sign or, in the evening, rest until morning there |
| R, F | Second and third action shown in the prompt (heat, log, bread, treat, offer something else, compost, special) |
| Mouse wheel, W A S D | Choose in a panel |
| Left mouse button or E | The hands-on action: cut, press, pour, place |
| Mouse | Circle at the mortar |
| Number keys, Enter, Backspace | Card terminal |
| Right mouse button, Esc | Close a panel, walk away from a station (nothing is lost) |

**With other systems**
- **Farm:** `APestRestaurant::Deposit(World, ItemId, Grade, Count)` puts products in the pantry. Players can also empty their bag at the pantry. Wheat only goes in by hand, because the mill needs it too.
- **Upgrades:** reads `Kitchen.*`, `Dining.*`, `Menu.*`, `Pantry.*` and `Player.PlateCarry` through `UPestEffects`, and sends `Kitchen.*`, `Dining.*` and `Day.Started` events. `Day.Started` is sent once per day, also after a map change. In maps without a restaurant, `BP_DayNight` sends it.
- **Consumables:** items of kind `snack` are consumables from `upgrades.json` (source Kitchen). They raise `Restaurant.Snack`, and `GiveSnack` puts them in the cook's bag, or at their feet when it is full. The tests fail when the two files disagree on a recipe. While the team effect `PostcardNonna` runs, `Sim::bHelper` is on and `HelpWith` puts finished orders on the pass; there is no Nonna to see yet. Bread Basket and Scrub Bomb find the nearest table to where they landed.
- **Player body:** carried plates, tools in the hand and work animations go through `UPestPlayerBodyComponent`.

## Put it in a map
Compile the module, open the map, stop Play, then in the editor's Python console:
```python
import setup_restaurant; setup_restaurant.build()
```
Use `L_Valley`, the day map. It knows `FarmValley` too, can be run again after changing a position, and ends with a check. In `FarmValley` it first copies the map to `Farm/Maps/Backup/FarmValley_OldKitchen`, then replaces `BP_Restaurant`, `BP_CookStation` and `BP_ServingPass` with plain meshes in the same place. In `L_Valley` it furnishes the kitchen in slots K01 to K08 and uses the dining tables that stand in the sala.

## Data
20 dishes, 12 drinks, 53 cooking steps (7 of them make snacks for the team), 10 kinds of guests, 10 regulars, 8 kinds of day. The numbers are balanced by simulation, not by play yet: [Balance](../Design/Balance.md).

**Team share:** `teamShare` in `restaurant_data.json` has one number per team size, for the bank's part of a bill (`Dining.Paid`, coins earned in the report) and for Reputation gains. The receipt and tips use the full bill; under the total the receipt shows what goes to the bank when that differs. An empty list switches it off. Rules: `Sim::TeamShare`.

**Adding a dish:** in `restaurant_data.json` add its item, the steps (`ops`) that make its parts, and an entry in `dishes`. Put its model in `MODELS` or `PLATED` in `setup_restaurant.py`, so the model is part of the packaged game. Then run the tests.

**Console:** `pest.Restaurant.Stock 20` fills the pantry, `pest.Restaurant.Open` writes a menu and opens, `pest.EasyHands 1` gives more time for hands-on actions.

**Saving:** its own slot `PestPesto_Restaurant` holds the pantry, prepared food, menu, mastery, regulars and the day. Before the first paid bill of a day it saves as a day that hasn't opened, afterwards as a day that is done, so nobody can earn the same lunch twice. Guests and pans in progress are not saved.

## How to test
1. `python tools/restaurant_tests/run.py`: rules, data and two whole days played by a script. `run.py sim` plays many days with 1 to 4 cooks.
2. `python tools/restaurant_tests/hud_preview.py OUT_DIR`: every screen as a picture.
3. In the editor, alone: stock the pantry, write a menu, open, serve one group from the queue to the clean table, let one pan burn, close and read the report.
4. Two players on a listen server: player 1 cooks, player 2 serves. Hand a plate over, pay, and check that the bank rises for both and tips only for the ones who served. Join in the middle of a service.

## Known limits
- Not played yet. Things to look at first: how tools sit in the hands, where the pans stand on the stove, whether the day strip covers `BP_FarmHUD`, and the reach of stations in the narrow kitchen of Trattoria L1.
- The stations that are new have Soft Ink models, but those are not imported yet. Until then the closest existing prop stands there, or nothing.
- Guests walk set routes. They use the navmesh only for the first stretch, when there is one.
- Olive oil needs the press. Potato, cucumber, eggplant, pepper, rice, mushroom, cocoa, watermelon, grape and truffle are written on the farm side, but 7 dishes and 4 drinks can't be made until those crops are set up in the editor. The menu board shows those dishes as not possible.
- Starting a new game in the other systems doesn't clear the restaurant's own save yet.
- In the balanced simulation 11% of guests walk out on a solo player, 6% on two players and 4% or less on bigger teams.
- No NPC staff, host stand, music or decoration.
- No sound files are assigned. The slots are in `Sounds` on `APestRestaurant`.

## Changes
- 2026-12-24: "Rest until morning" at the sign, because the night fight is optional. The server saves and calls `StartNewDay` on `BP_DayNight`; beds can use `APestRestaurant::RestUntilMorning` later. A key that is still down from turning the sign no longer calls last orders. Rules tested outside Unreal, not compiled yet.
- 2026-12-24: the team share, `teamShare`, on bills and Reputation gains (tested outside Unreal).
- 2026-12-24: `Player.Reach` upgrades count in the restaurant. The hands-on actions also hold back the drop, sprint and dash keys. The pantry accepts sheep milk from the farm. Not compiled yet.
- 2026-12-22: rewritten as C++ with hands-on cooking, drinks, tickets, bills, ratings, regulars and the daily report. The furnace-style station menu is gone.
- 2026-12-18: serving pass, 9-dish menu, Trattoria L1 replaced the Bistro set (backup map `Content/Farm/Maps/Backup/FarmValley_Bistro`).
