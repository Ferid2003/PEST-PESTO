# Pest & Pesto — Game Design Document (v0.1)

First-person co-op (1–4 players) restaurant management, farming and arena FPS in Unreal Engine 5.
This file is the overview and the index. Each system has its own page in [`GDD/`](GDD/).
Numbers on these pages are early estimates. The balanced ones are in the data files, explained in [Balance](Design/Balance.md).

| Page | What it covers |
|---|---|
| [01 World and co-op](GDD/01_World_and_Coop.md) | Maps, day/night cycle, co-op rules, save data |
| [02 Farm and animals](GDD/02_Farm_and_Animals.md) | Plots, crops, animals, ingredient items |
| [03 Kitchen and restaurant](GDD/03_Kitchen_and_Restaurant.md) | The day in the trattoria: menu, cooking by hand, guests, stars and money |
| [04 Economy, upgrades and power-ups](GDD/04_Economy_Upgrades_Powerups.md) | Team bank, tycoon upgrade tracks, power-up shop |
| [05 Combat](GDD/05_Combat.md) | Gun feel, 4 starter guns, 4 enemies, wave structure |
| [06 Legendaries and achievements](GDD/06_Legendaries_and_Achievements.md) | Legendary crops, animals, dishes, skins; achievements |
| [07 Build plan](GDD/07_Build_Plan.md) | Data tables, Blueprint/C++ classes, work split between threads |

## Pitch
By day the team runs a family trattoria in a Mediterranean valley and grows everything it serves.
By night something rots under the valley: parasites ("the Blight") that crawl out of portals.
The team takes its guns through the portal to a dark arena and clears waves to keep the farm safe and
to bring back legendary rewards that make the day business better.

## The core loop
```
 Farm crops + care for animals ──► ingredients (inventory / pantry)
            ▲                                │
            │                                ▼
 upgrades, power-ups,           cook dishes at kitchen stations
 legendary seeds & animals                   │
            ▲                                ▼
            │                    serve customers ──► money into the shared TEAM BANK
            │                                                │
            └──────── spend the bank on upgrades ◄───────────┤
                                                             ▼
          night: Blight portal opens ──► arena waves ──► Essence + legendary drops
                                                             │
                     legendary drops feed back into farm, menu and cosmetics
```

### Fixed design rules (decided 2026-12-17)
1. **One streamed day world** (restaurant + farm + valley) using World Partition; each combat arena is a **separate map**.
2. **One shared team bank** for up to 4 players. Everyone can spend it; purchases are logged in a shared ledger.
3. **Money comes only from serving restaurant food.** Raw crops and animal products cannot be sold.
4. **Animals are never killed.** They give products on timers. Meat (if ever used) is bought from a supplier, never from our animals.
5. **Tycoon upgrades for every section**, plus an **extensible power-up shop**.
6. **Combat never pays money.** It pays **Blight Essence** (combat currency) and legendary drops, so the restaurant stays the only income.

## A day, start to finish (a full day with prep and the arena takes about 34 real minutes)
| Phase | Clock | What happens |
|---|---|---|
| Morning | 06:00–10:00 | Farm work: water, harvest, collect animal products, process (mill flour, press oil, make cheese). |
| Service | 10:00–20:00 | Restaurant open. Customers arrive, order, eat, pay. Farm timers keep running. |
| Evening | 20:00–22:00 | Restaurant closes. Daily report (income, tips, ratings). Shop and upgrades. |
| Night | 22:00–06:00 | Blight portal opens on the farm. Team can enter the arena (optional but with consequences, see [05](GDD/05_Combat.md#why-fight)). Sleeping skips to morning. |

## Roles (no classes)
Anyone can do anything. The game suggests, but never forces, four soft roles that the HUD can highlight:
**Farmer**, **Chef**, **Host/Waiter**, **Runner** (moves ingredients between pantry, farm and kitchen).
Solo play works because timers are generous at level 1 and auto-helpers (staff upgrades) can be bought.
