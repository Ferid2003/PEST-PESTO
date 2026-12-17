# 02 — Farm and animals

## Land
- The farm is split into **parcels** (each a grid of 1 × 1 m soil plots). Start with **1 parcel of 3 × 4 plots**; more parcels are bought from the bank (see the overgrown/for-sale field concepts).
- Plot states: `Overgrown → Tilled → Planted (stage 1–4) → Ripe → (Harvested | Withered)`.
- Actions: **Till** (hoe), **Plant** (seed from hotbar), **Water** (can; watered plots grow 100%, dry plots 50%), **Harvest** (hand), **Clear** (withered).
- Re-harvestable crops drop back to Stage 03 after picking (tomato, basil, cucumber, pepper, eggplant, beans, vanilla, cocoa, grapes, orchard trees go back to stage 2).
- Crops that sit ripe for 1 full day **wither** (lose the harvest) unless a sprinkler/upgrade protects them.

## Starter crops (enough for the starter menu)
| Crop | Seed cost | Grow time (stage 1→ripe) | Yield | Re-harvest |
|---|---:|---:|---:|---|
| Tomato | 5 | 4 min | 3 | yes, 2 min |
| Basil | 4 | 3 min | 2 | yes, 1.5 min |
| Garlic | 4 | 5 min | 3 | no |
| Wheat | 3 | 4 min | 2 | no |
| Lettuce | 3 | 3 min | 1 | no |
| Onion | 3 | 4 min | 3 | no |
| Lemon tree | 40 | 12 min | 4 | yes, 6 min |
| Olive tree | 40 | 12 min | 4 | yes, 6 min |

All other modelled crops (rice, mushrooms, potato, carrot, pepper, eggplant, pumpkin, corn, grapes, truffle, vanilla, cocoa…)
are unlocked by **Farm level** and by new recipes. Seeds are bought from the bank at the seed stand.

## Animals (never killed)
Animals grow `Baby → Juvenile → Adult`. Only adults produce, on a timer. Feeding sets **happiness** (0–100%);
happiness scales the timer (100% = full speed, 0% = stops). Collect by interacting with the adult.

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
