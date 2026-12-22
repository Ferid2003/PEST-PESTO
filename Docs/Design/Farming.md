# Farming: soil, care and quality

> **Status:** Proposed 2026-12-22 from the owner's request to make farming realistic and engaging. This is the **target design** for growing crops. What runs today is in [`Docs/Systems/Farm.md`](../Systems/Farm.md).  
> All numbers are placeholders until the balancing pass. They live in `Unreal/Content/Data/farm_crops.json` and `Unreal/Source/PestPesto/Farm/FarmRules.h`.

## Goal
Growing food should be something players enjoy doing with their hands and get better at. Until now it was plant, wait, harvest.

1. **Care makes better food.** A neglected crop still grows. A cared-for crop grows faster and comes out Superb, which makes better dishes.
2. **Neglect never destroys a crop while it grows.** It gets slower and plainer. Only a ripe crop left for a whole game day withers, and even that becomes compost.
3. **Every crop asks for something different.** Tomatoes get tied, cabbages get checked for pests, corn gets soil mounded up.
4. **The field is a small puzzle.** What grew here before, and what grows next to it, both matter.
5. **Chores shrink as the farm grows.** Wider tools, a bigger can and sprinklers take routine work away. They never make the farm worse than doing it by hand.

## One plot, start to finish
| Step | What the player does | What it changes |
| --- | --- | --- |
| Till | Hoe the crusted soil | Opens the plot for one plant |
| Compost (optional) | Spread a sack | +40 fertility |
| Plant | Hold a seed | The crop, its neighbours and the soil decide the start |
| Water | About every 1.5 to 4 minutes, depending on the crop | Moist soil grows at full speed, dry soil at half |
| Weed, pick off pests | When they show up | Each one slows growth by 15% until removed |
| Special job | Once per crop, at stage 2 or 3 | A fifth of the quality |
| Harvest | When ripe | Produce with a grade, seeds, and greens for compost |

**Tools come to the hand by themselves.** The player looks at a plot and holds the use key. The game does the one thing that plot needs, in this order: harvest, pests, weeds, special job, compost (if held), till, plant (if a seed is held), water. Keeping the key down while walking along a bed works the whole row. Releasing it finishes the action in hand.

**Side by side is faster.** Two players working within 4 m of each other both work 15% faster.

## Soil
- **Moisture** (0 to 100) falls at the crop's own pace. Below 30 the soil is dry. The soil visibly darkens when wet and pales as it dries, so nobody needs a meter.
- **Fertility** (0 to 100, starts at 50). A plant's last harvest uses 15, or 30 if the same crop family grew there before it. Earlier pickings use 5. An empty plot recovers slowly. Soil at 60 or more is rich and raises quality; below 25 it is poor and slows growth.
- **Rotation.** Families: Nightshade, Grain, Root, Leaf, Gourd, Herb, Allium.
- **Compost bin.** Greens (from weeds and spent plants) and surplus crops go in. Four greens, or two crops, make one compost. This is the only use for surplus, since crops can't be sold.

## Neighbours
These pairs help each other when planted side by side: Tomato and Basil, Carrot and Onion, Carrot and Lettuce, Corn and Pumpkin, Cabbage and Garlic. The bonus is +10 quality and half the pests. More of the same pair adds nothing, so mixed beds win over one trick.

## Quality
A care score from 0 to 100 decides the grade: time spent moist (40), time free of weeds and pests (20), soil (20), special job (20), a good neighbour (+10).

| Grade | Score | Effect on the farm |
| --- | --- | --- |
| Plain | under 50 | Normal harvest |
| Fine | 50 | Better dishes |
| Superb | 85 | Better dishes and +1 produce |

A ripe crop keeps its grade for 4 minutes, then drops to Plain, and withers after a full game day (12 minutes). Trees never wither. The restaurant decides what a grade does to a dish. A processed item takes the lowest grade that went in.

## Crops
| Crop | Grows in | Special job | Water | Harvest |
| --- | ---: | --- | --- | --- |
| Tomato | 4 min, then every 2 min, 4 pickings | Tie to the stake | High | Pick |
| Basil | 3 min, then every 1.5 min, 4 pickings | Pinch the buds | High | Pick |
| Lettuce | 3 min | Check under the leaves | High | Cut |
| Corn | 6 min | Mound the soil | High | Pick |
| Carrot | 4 min | Thin the seedlings | Medium | Pull |
| Cabbage | 5 min | Check under the leaves | Medium | Cut |
| Pumpkin | 7 min | Pinch the extra flowers | Medium | Cut |
| Onion | 4 min | Thin the seedlings | Low | Pull |
| Garlic | 5 min | Pinch the flower stalks | Low | Pull |
| Wheat | 4 min | None: the easy crop | Low | Scythe |
| Lemon, Olive (trees) | every 6 min, never spent | Prune | Very low | Pick |

Next: Potato, Eggplant, Pepper, Cucumber, Beans (beans will restore fertility). All of these are already modelled.

## Water
- **Watering can:** 8 waterings, refilled at the well pump or a parcel tap.
- **Sprinkler:** holds every plot in reach moist, with full quality. In the simulation it takes a solo player on 18 plots from 71% busy to 49%.
- **Hose:** the physical hose from [Restaurant_Farming](Restaurant_Farming.md) comes after the can works in the game.

## Time away
Crops keep growing during the night fight, but nothing withers or loses its grade while the team is in the arena. Plots are part of the save game.

## What the simulation shows
Bots that never hesitate played 40 minutes on the real crop table (`tools/farm_sim/run.sh`). Use it to compare setups, not to set prices.

| Setup | Busy | Food per minute | Mostly |
| --- | ---: | ---: | --- |
| 6 plots, solo, full care | 21% | 5.5 | Superb |
| 18 plots, solo, plants and harvests only | 12% | 4.7 | Plain |
| 18 plots, solo, also waters | 58% | 9.9 | Fine |
| 18 plots, solo, full care | 71% | 15.6 | Superb |
| 18 plots, solo, full care and sprinklers | 49% | 16.3 | Superb |
| 18 plots, two players, full care | 45% each | 16.4 | Superb |
| 41 plots, four players, full care | 68% each | 36.8 | Superb |

One player can't give 41 plots full care, so the late farm needs partners, sprinklers or both. For balancing: 18 plots may be too much for a solo player who also cooks, until sprinklers arrive.

## Look
Everything follows [Soft Ink](ArtDirection_SoftInk.md). State shows on the plot itself: soil colour for water and fertility, weeds and pests as models, browning for withered plants, size for growth, a giant model for giant crops. No floating icons over the field.

## Later, not in the first version
- Weather with a daily forecast: rain waters the fields, heat dries them faster.
- Animals reworked to the same idea: feeding, petting and pasture raise happiness, and happiness raises the grade.
- Blight on plots after a skipped night, foraging, greenhouse, orchard planting, NPC farmhand.
