# Farming: soil, care and quality

> **Status:** Proposed 2026-12-22 from the owner's request to make farming realistic and engaging. This is the **target design** for growing crops. What runs today is in [`Docs/Systems/Farm.md`](../Systems/Farm.md).  
> The numbers come from the first [balancing pass](Balance.md) and have not been played yet. They live in `Unreal/Content/Data/farm_crops.json` and `Unreal/Source/PestPesto/Farm/FarmRules.h`.

## Goal
Growing food should be something players enjoy doing with their hands and get better at. Until now it was plant, wait, harvest.

1. **Care makes better food.** A neglected crop still grows. A cared-for crop grows faster and comes out Superb, which makes better dishes.
2. **Neglect never destroys a crop while it grows.** It gets slower and plainer. Only a ripe crop left for longer than a whole game day withers, and even that becomes compost.
3. **Every crop asks for something different.** Tomatoes get tied, cabbages get checked for pests, corn gets soil mounded up.
4. **The field is a small puzzle.** What grew here before, and what grows next to it, both matter.
5. **Chores shrink as the farm grows.** Wider tools, a bigger can and sprinklers take routine work away. They never make the farm worse than doing it by hand.

## One plot, start to finish
| Step | What the player does | What it changes |
| --- | --- | --- |
| Till | Hoe the crusted soil | Opens the plot for one plant |
| Compost (optional) | Spread a sack | +40 fertility |
| Plant | Hold a seed | The crop, its neighbours and the soil decide the start |
| Water | About every 4 to 7 minutes, depending on the crop | Moist soil grows at full speed, dry soil at half |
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
These pairs help each other when planted side by side: Tomato and Basil, Carrot and Onion, Carrot and Lettuce, Corn and Pumpkin, Cabbage and Garlic, Cabbage and Potato, Lettuce and Cucumber, Basil and Pepper. The bonus is +10 quality and half the pests. More of the same pair adds nothing, so mixed beds win over one trick.

## Quality
A care score from 0 to 100 decides the grade: time spent moist (40), time free of weeds and pests (20), soil (20), special job (20), a good neighbour (+10).

| Grade | Score | Effect on the farm |
| --- | --- | --- |
| Plain | under 50 | Normal harvest |
| Fine | 50 | Better dishes |
| Superb | 85 | Better dishes and +1 produce |

A ripe crop keeps its grade for 13 minutes, a whole service, then drops to Plain, and withers after 30 minutes. Trees never wither. The restaurant decides what a grade does to a dish. A processed item takes the lowest grade that went in.

## Crops
| Crop | Grows in | Special job | Water | Harvest |
| --- | ---: | --- | --- | --- |
| Tomato | 7 min, then every 4.5 min, 4 pickings | Tie to the stake | High | Pick |
| Basil | 5 min, then every 3.5 min, 4 pickings | Pinch the buds | High | Pick |
| Lettuce | 5 min | Check under the leaves | High | Cut |
| Corn | 10 min | Mound the soil | High | Pick |
| Carrot | 6.5 min | Thin the seedlings | Medium | Pull |
| Cabbage | 9 min | Check under the leaves | Medium | Cut |
| Pumpkin | 12 min | Pinch the extra flowers | Medium | Cut |
| Onion | 7 min | Thin the seedlings | Low | Pull |
| Garlic | 9 min | Pinch the flower stalks | Low | Pull |
| Wheat | 7 min | None: the easy crop | Low | Scythe |
| Potato | 7 min | Mound the soil | Medium | Pull |
| Cucumber | 6 min, then every 4 min, 4 pickings | Tie to the stake | High | Pick |
| Eggplant | 8 min, then every 5 min, 3 pickings | Check under the leaves | High | Pick |
| Pepper | 8 min, then every 5 min, 3 pickings | Pinch the buds | Medium | Pick |
| Watermelon | 12 min | Pinch the extra flowers | High | Cut |
| Rice | 9 min | Thin the seedlings | Very high | Scythe |
| Grape (vines) | every 6 min, never spent | Prune | Very low | Pick |
| Cocoa (greenhouse tree) | every 7 min, never spent | Prune | Low | Pick |
| Lemon, Olive (trees) | every 6 min, never spent | Prune | Very low | Pick |

Next: Beans (they will restore fertility). Already modelled.

## Forage
Mushrooms (every 4 min) and truffles (every 10 min, dug up) grow at fixed spots at the edge of the valley. They need no care. Picked within 90 seconds of ripening they are Superb, later Fine, and Plain after the usual 13 minutes. So a walk round the woods between two services pays off.

## Seeds
The seed drawers by the field give a few seeds of every crop a player has run out of, so nobody is ever stuck. Crops the kitchen can't use yet wait for Reputation: Lettuce, Corn, Pumpkin, Potato and Cucumber until 300, Eggplant, Pepper, Rice and Watermelon until 850, the same steps that open those dishes. When the Market sells seeds, it can take this over.

## Animals
The same idea as the fields: care makes them faster and their products better, neglect only slows them down.
- **Happiness** (0 to 100, starts at 60) falls by itself in about 15 minutes. At 0 a pen works at 40% of the listed speed, at 100 at 140%.
- **Feed** them any crop or greens: +25, or +45 for their favourite (hens corn, cows cabbage, sheep carrot). They refuse food above 80. Surplus crops now have a second use besides compost. Bees want water instead.
- **Pet** them: +10, once a minute per pen.
- **Grade:** the average happiness while the product was made. Fine from 45, Superb from 75.
- Up to 3 rounds of products wait in a pen. During the night fight happiness never falls below 40.

## Water
- **Watering can:** 8 waterings, refilled at the well pump or a parcel tap.
- **Sprinkler:** holds every plot in reach moist, with full quality. In the simulation it takes a solo player on 18 plots from 44% busy to 28%.
- **Hose:** the physical hose from [Restaurant_Farming](Restaurant_Farming.md) comes after the can works in the game.

## Time away
Crops keep growing during the night fight, but nothing withers or loses its grade while the team is in the arena. Plots are part of the save game.

## What the simulation shows
Bots that never hesitate played 40 minutes on the real crop table (`tools/farm_sim/run.sh`). Use it to compare setups, not to set prices.

| Setup | Busy | Food per minute | Mostly |
| --- | ---: | ---: | --- |
| 6 plots, solo, full care | 11% | 2.7 | Superb |
| 18 plots, solo, plants and harvests only | 7% | 2.3 | Plain |
| 18 plots, solo, also waters | 30% | 4.7 | Fine |
| 18 plots, solo, full care | 44% | 7.7 | Superb |
| 18 plots, solo, full care and sprinklers | 28% | 7.8 | Superb |
| 18 plots, two players, full care | 23% each | 7.9 | Superb |
| 41 plots, four players, full care | 39% each | 17.9 | Superb |

One player who does nothing else can just keep 41 plots in full care. With a restaurant to run as well, the late farm needs partners, sprinklers or both. How much a farm brings in next to a service, and how much of it the kitchen uses, is in [Balance](Balance.md).

## Look
Everything follows [Soft Ink](ArtDirection_SoftInk.md). State shows on the plot itself: soil colour for water and fertility, weeds and pests as models, browning for withered plants, size for growth, a giant model for giant crops. No floating icons over the field.

## Later, not in the first version
- Weather with a daily forecast: rain waters the fields, heat dries them faster.
- The pasture for the animals, and the goats, ducks and turkeys.
- Blight on plots after a skipped night, orchard planting, NPC farmhand.
