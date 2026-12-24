# 04 — Economy, upgrades and power-ups

## Currencies
| Currency | Source | Spent on |
|---|---|---|
| **Bank (coins)** | Only from serving food | Seeds, animals, land, tycoon upgrades, power-up shop, decor |
| **Blight Essence** | Only from arena combat | Guns, attachments, combat upgrades, cleansing, legendary rerolls |
| **Legendary items** | Arena drops and achievements | Legendary seeds/animals/recipes/skins (see 06) |

Bank is shared by the team (one wallet, replicated on GameState, server-authoritative). Every spend writes a ledger line
(`player, item, amount, time`) visible on the restaurant's office board.

## Tycoon upgrade tracks
Each track has 5 levels at start (design allows more). Cost: `base × 1.65^(level-1)`, see [Balance](../Design/Balance.md).
Bought at the **Office board** (restaurant) or the **Farm board** (homestead).

### Restaurant
| Track | Effect per level |
|---|---|
| Dining room | +2 tables; lv 3 opens the terrace, lv 5 the second room |
| Reputation (decor) | +10% guest spawn rate |
| Menu prestige | +8% base price on all dishes; unlocks dishes at lv 2 and 3 |
| Waiting staff (NPC) | lv 1 hires an NPC waiter who seats and buses; more levels = faster |
| Comfort | +10 s customer patience |

### Kitchen
| Track | Effect per level |
|---|---|
| Stoves | +1 stove slot |
| Oven | +1 oven slot, −10% oven time |
| Prep tools | −15% board/mortar hold time |
| Heat lamp at the pass | +20 s before a dish cools |
| Dishwasher | Auto-wash 1 plate every 10 s (−2 s per level) |
| Kitchen staff (NPC) | lv 1 NPC chef can cook dish #1–4 automatically, slowly |

### Farm
| Track | Effect per level |
|---|---|
| Land | Next parcel (+12 plots) |
| Soil quality | −8% crop grow time |
| Irrigation | lv 1 a sprinkler waters 3 × 3; lv 3 whole parcels; lv 5 no withering |
| Harvest yield | +10% chance of +1 yield |
| Seed shop | Unlocks the next crop tier |
| Farmhand (NPC) | Auto-harvests ripe plots and stores them in the pantry |

### Animals
| Track | Effect per level |
|---|---|
| Barn / Coop / Hives | +4 capacity for that species group |
| Feed quality | Happiness decays −15% slower |
| Product speed | −8% product timer |
| Grooming | +10% chance of a double product |

### Storage and processing
| Track | Effect per level |
|---|---|
| Pantry | +20 slots |
| Mill / Olive press / Dairy | −15% process time, +1 slot |

## Power-up shop (extensible)
The shop is a data table `DT_PowerUps` so new power-ups are rows, not code. Each row: `id, name, icon, scope
(Restaurant/Kitchen/Farm/Animals/Combat/Team), effect type, magnitude, duration (or Permanent), cost, currency, rarity, unlock`.
Effects use one shared modifier system: `UPestModifierSubsystem` holds active modifiers (`Stat`, `Op` add/mul, `Value`, `Expiry`)
and every system reads its stat through it (`GetStat(EPestStat::CropGrowSpeed)`).

Starter power-ups (bank-bought, last 1 in-game day unless "Permanent"):
| Power-up | Scope | Effect |
|---|---|---|
| Espresso Rush | Team | +15% move speed |
| Golden Ladle | Kitchen | −25% cook time |
| Grandma's Secret | Restaurant | +25% dish price |
| Rush Hour Sign | Restaurant | +50% guest spawn rate, −20% patience |
| Fertile Moon | Farm | −30% crop grow time |
| Happy Pasture | Animals | Happiness locked at 100% |
| Bumper Crop | Farm | +1 yield on every harvest |
| Lucky Coin | Restaurant | 10% chance a guest pays double |

Combat power-ups (arena pickups, last the run; see 05): Overcharge, Rapid Hands, Second Wind, Blight Ward.

Legendary power-ups are **Permanent** and come from legendaries (see 06).
