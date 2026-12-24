# 02 — Farm and animals

## Land
- The farm is split into **parcels** (each a grid of 1 × 1 m soil plots). Start with **1 parcel of 3 × 4 plots**; more parcels are bought from the bank (see the overgrown/for-sale field concepts).
- Growing crops (soil, watering, weeds, pests, special jobs, rotation, neighbours, compost and quality grades) is described in [Design/Farming](../Design/Farming.md), with the crop list.
- Seeds come back with every harvest. New seeds are bought from the bank at the seed stand. Prices are placeholders.
- Crops beyond the first twelve (rice, mushrooms, potato, pepper, eggplant, grapes, truffle, vanilla, cocoa and more) are unlocked by **Farm level** and by new recipes.

## Animals (never killed)
Animals grow `Baby → Juvenile → Adult`. Only adults produce, on a timer. Feeding sets **happiness** (0–100%);
happiness scales the timer (100% = 1.4 times the listed speed, 0% = 0.4 times; it never stops). Collect by interacting with the adult.

| Animal | Buy cost | Product (timer) | Processed in kitchen/barn |
|---|---:|---|---|
| Chicken | 30 | Egg (3 min) | — |
| Cow | 150 | Milk (5 min) | Butter, Mozzarella, Ricotta (Dairy station) |
| Sheep | 100 | Milk (5 min), Wool (12 min, shorn mesh between) | Pecorino |
| Goat | 90 | Milk (5 min) | Caprino |
| Duck | 50 | Duck egg (4 min), Feathers (10 min) | — |
| Turkey | 60 | Large egg (5 min) | — |
| Bee hive | 80 | Honey (8 min), Honeycomb, Beeswax | Candle (decor) |

Starter farm: 3 chickens and 1 cow. Pens hold 4 animals per level of the *Barn* upgrade track.
Wool, feathers and beeswax are not food: they are **upgrade materials** (e.g. cushions → comfort decor, candles → ambience rating).

### Meat
Not from our animals. A later "Village supplier" can sell meat for bank money; the starter menu has no meat.

## Processing (farm side)
| Building | Input → Output | Time |
|---|---|---:|
| Mill | 2 Wheat → 1 Flour | 20 s |
| Olive press | 3 Olive → 1 Olive oil | 30 s |
| Dairy station (kitchen) | Milk → Butter / Mozzarella / Pecorino (by milk type) | 40 s |

## Inventory model
- Items are rows in `DT_Items` (id, display name, icon, mesh, stack size, category: Seed/Crop/Animal/Processed/Dish/Material, `bLegendary`).
- **Pantry** (shared, in the restaurant): team storage, 40 slots at level 1. The kitchen pulls ingredients from the pantry.
- Each player has a 9-slot hotbar + 18-slot backpack (see Inventory concepts).

## Blight on the farm
If the team skips the night fight, the Blight spreads (see [05](05_Combat.md#why-fight)):
infected plots show purple spores and stop growing; infected animals are "sick" (timers paused, never die).
Clearing the arena wave cleanses them. A watering can upgraded with *Pesto Tonic* can cleanse one plot by hand.
