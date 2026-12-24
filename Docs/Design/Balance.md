# Balance: pace, prices and how they were chosen

> **Status:** First pass, 2026-12-24. Every number was tested by simulation. None has been played yet, so expect a second pass after real play.  
> The owner confirmed the pace for two players and the team share on 2026-12-24 as right for now, to be tweaked later. Change a target here and in `tools/balance/run.py`, then tune the data until the check passes.

## Targets
One game day is about 34 real minutes: a morning on the farm, one long service, the evening shop and a night in the arena.

| Target | Value |
| --- | --- |
| A team of two opens area level 2, 3, 4 and 5 | around day 4, 10, 20 and 32 |
| The same team owns every shared upgrade and field | between day 38 and 60, about 30 hours of play |
| Something new to buy | on day 1, then on at least 3 days out of 4 |
| Own upgrades for each player | about 1 or 2 a day from Tips and Essence together |
| Guests who walk out on an average team | under 12% |
| The farm | grows 1.3 to 5 times what guests and animals eat, so nobody is stuck and choices stay free. A level 5 farm may grow more |
| Other team sizes | no more than about twice as slow or fast as two players |

## Results
Average of three simulated campaigns of 60 days for each team size.

| | 1 player | 2 players | 3 players | 4 players |
| --- | ---: | ---: | ---: | ---: |
| Area level 2, 3, 4, 5 on day | 5, 12, 30, 49 | 4, 11, 24, 36 | 4, 8, 18, 26 | 4, 8, 16, 23 |
| All shared upgrades and land bought | 65 | 51 | 42 | 40 |
| Coins a day at level 1 to 5 | 546, 854, 1552, 2802, 3905 | 637, 1048, 1908, 3447, 4948 | 709, 1264, 2221, 3825, 5942 | 651, 1292, 2378, 3921, 5959 |
| Guests who walk out | 11% | 6% | 4% | 2% |
| Average stars | 4.2 | 4.4 | 4.6 | 4.8 |
| Tips a day for each player | 596 | 693 | 811 | 829 |
| Essence for each player in a won run | 530 | 608 | 686 | 764 |

All shared upgrades and land cost 153,610 coins together. With the numbers from before this pass they cost 448,198, a solo player needed 42 days for level 3 and never reached level 4, and the fields grew many times what the kitchen could use.

## What changed
- **Upgrades:** first prices by area level are 80, 210, 480, 1100 and 3500, and each further level costs 1.65 times the one before (was 2.2).
- **Reputation** for area levels 2 to 5: 300, 850, 2000, 3300.
- **Land:** fields 2 to 6 cost 150, 450, 1200, 2500 and 4500.
- **Restaurant:** main dishes cost 13 to 17 coins in tier 1, 17 to 27 in tier 2, 30 to 32 in tier 3 and 40 to 44 in tier 4. Recipes use more crops per batch. Guests wait a little longer. A solo player gets fewer guests (65%), four players more (130%).
- **Farm:** crops grow about twice as slowly and need water less often, so watering is a round of the field and not a job without end. Ripe crops keep their grade for a whole service.
- **Animals:** slower rounds, so good care shows in how much a pen gives.
- **Scarce goods:** truffles (about 10 a day) and grapes (about 43) limit how often the dearest plates can be sold.
- **Tips:** lower for each task, with daily caps of 40 on planting, watering and weeding. Job levels take longer: 180 XP for the first, 16% more for each next one.
- **Items** cost 15 to 150 coins. The Rush Hour Sign was changed because it could lose money.
- **Achievements** come in steps over weeks, not all in the first days.

## Team share
The owner agreed to it and to the pacing for now ([D-38](../DECISIONS.md)). Both may be tweaked later.

A solo player serves fewer guests, so without help they need about twice as long as two players: area level 4 on day 46, level 5 after day 60. So the bank gets a share of every bill, and every Reputation gain counts by the same share: 1.5 for one player, 1 for two, 0.85 for three and 0.7 for four.

- The total on the receipt and what the player types stay the same. A line under it shows what goes to the bank. Tips and Reputation losses are not touched.
- The number of players at the moment of payment counts, so it follows people who join or leave.
- It is one list, `teamShare` in `restaurant_data.json`. Change the four numbers there, or make the list empty to switch the rule off.
- Prices don't change with the team size. That was the earlier plan, and in the simulation it didn't help a solo player, because Reputation held them back and not coins.

## Skipping the night
The night fight is optional, so staying home must never stop a team. Simulated with `--skip` at half, 80% and all nights: area levels and the last purchase come within two days of a team that fights every night, because shared upgrades need only coins and Reputation. What a skipped night costs:

- **Essence**, so the jumps and the dash come later or never, and the items that only drop in the arena.
- **Food.** Nothing grows in a night that is slept through, and the blight stops 10% of the plots and one animal in each pen (designed, not built yet). At half the nights every farm target is still met. A team that never fights grows about 1.2 to 1.3 times what guests and animals eat in the first levels, for 1 or 4 players: tight, but enough.

The buy-pad tiers in [Tycoon_Economy](Tycoon_Economy.md) must not ask for an arena clear or a drop either. The upgrades that are built don't.

## How to run it
`python tools/balance/run.py` takes under a minute, needs no Unreal and fails when a target is missed. It compiles the game's own rules (restaurant, upgrades, farm, animals) and reads the game's own data files, so a changed number shows up at once. `--diary` prints every day, `--players 2` looks at one team size.

**What it assumes** (`ASSUME` in `run.py`): average cooks, 25% slower than the bots of the restaurant tests; the team buys the cheapest upgrade it can; three dear dishes and two changing ones on the menu; pens, trees and forage visited five times a day; every arena run is won, unless `--skip` is set; the ten upgrades marked as coming later are for sale, as in the finished game. `--today` plays without them: then big teams run out of things to buy on many days, and the targets are not meant for that.

## Where the numbers live
| Numbers | File |
| --- | --- |
| Upgrades, items, Tips, Reputation steps, job XP, drops, achievements | `Unreal/Content/Python/upgrade_catalog.py`, written to `upgrades.json` and the [catalogue](Upgrades_Catalogue.md) |
| Dishes, drinks, recipes, guests, patience | `Unreal/Content/Data/restaurant_data.json` |
| Crops, trees, forage and animals | `Unreal/Content/Data/farm_crops.json`, `farm_animals.json`; limits in `FarmRules.h` and `AnimalRules.h` |
| Starting coins, land, seed prices, Essence | `Unreal/Content/Data/economy.json`. These live in Blueprints and assets, so run `Content/Python/economy_setup.py` once in the editor |

## Open points
- **Late farm:** at level 5 the fields grow about five times what guests and animals eat. The kitchen moves on to dishes with fewer crops, and there is no other use for the rest than feed and compost.
- **Wool** has no use yet.
- **First Service** and duplicate rewards of the old progression still pay coins, which breaks D-06.
- **Combat:** enemy health, weapon damage and wave sizes were not balanced here. Only what a run pays was.
