# Asset plan: crops, food and plants

Tick items off as they are approved and pushed. Each crop gets 4 growth stages plus the harvested item,
named `SM_Farm_<Crop>_Stage01`–`Stage04` and `SM_Farm_<Crop>_Harvest`. Every crop sits on the shared
1 × 1 m soil plot (`SM_Farm_SoilPlot`), and the plant's pivot goes at the top centre of the plot.

Stage design rules (from the Farmer's Delight analysis):
- Each stage is clearly bigger than the last, so you can read growth at a glance.
- Ripeness has a clear colour signal, such as red fruit, a pale cabbage head, a bulb or root showing, or golden grain.
- Climbing crops need a support the player places, such as `SM_Farm_CropStake` or a trellis.
- Re-harvestable crops go back one stage after picking.

## Done
- [x] Dishes: pesto spaghetti, pizza margherita, tomato soup, caprese salad
- [x] Decorative plants: potted basil, lemon tree, olive tree, tomato plant in a pot
- [x] Shared: `SM_Farm_SoilPlot`, `SM_Farm_CropStake`
- [x] **Tomato**: sprout, young plant, flowering on stake, ripe, harvested tomato (re-harvestable: goes back to Stage03)

## Crops, in build order
| Crop | Stage notes | Harvested item |
|---|---|---|
| [ ] Cabbage | low rosette, then loose leaves, then the head forms, then a big pale head | cabbage head |
| [ ] Beet | leaf tuft, red stems, then the red shoulder of the root shows above the soil | beet with leaves |
| [ ] Potato | sprout, leafy bush, flowering (white/purple), then yellowing leaves | potatoes (dug up) |
| [ ] Onion | thin green shoots, taller shoots, bulb swells, then the gold bulb shows with flopped tops | onion |
| [ ] Carrot | feathery sprout, fuller tops, then the orange shoulder shows | carrot with tops |
| [ ] Rice | grows in a **flooded plot** (needs `SM_Farm_PaddyPlot`); seedlings, then tillers, then green heads, then golden drooping heads | rice sheaf, then rice sack |
| [ ] Basil | sprout, young, then bushy and ready to harvest (re-harvestable) | basil bunch |
| [ ] Bell pepper | sprout, bush, white flowers, then red/yellow/green peppers (re-harvestable) | pepper (3 colours) |
| [ ] Wheat | sprout, green, heading, golden | wheat sheaf |
| [ ] Mushroom | grows on a log or bed: pins, buttons, then caps open | mushroom |
| [ ] Lemon / olive orchard trees | young, mature, then fruiting | lemon, olive |

Possible later addition (Farmer's Delight idea): wild versions of each crop with flowers, found around the map as a source of seeds.

## Vineyard and winery (inspired by the Vinery mod)
Vinery: grape bushes and vines in **red and white** variants for different regions. Grapes are pressed into
**juice**, and juice plus one extra ingredient is fermented in a **barrel** into a wine. Bottled wine **ages**
in wine racks and gets better with age. There are also crates, bags and bottle-storage furniture.
Our version uses real Mediterranean varieties instead of biome variants:

**Grape varieties** (cluster model and stage colours each):
- [ ] Red: Sangiovese (Tuscany), Nero d'Avola (Sicily), Primitivo (Puglia)
- [ ] White: Vermentino (coast), Trebbiano (classic), Moscato (sweet)

**Growth**: trained vines on a trellis row
- [ ] `SM_Farm_VineTrellis`: posts and wires, a module the player places (the vine's support, like the stake)
- [ ] `SM_Farm_Grapevine_Stage01`–`Stage04`: young cutting, then leafy cordon on the wires, then flowering and small green berries, then ripe clusters (re-harvestable, goes back to Stage03)
- [ ] Harvest items: grape cluster for each variety, grape crate or picking basket

**Wine making** (kitchen/cellar equipment):
- [ ] Grape crushing tub or wine press: grapes become juice (red/white juice bottles)
- [ ] Fermentation barrel (oak with brass hoops): juice plus an ingredient becomes wine
- [ ] Empty wine bottle, cork, label variants
- [ ] Wine rack, small/medium/large: ageing storage (value goes up with age)
- [ ] Wine crate for selling; serving carafe and wine glass for the restaurant

**Wines** (juice + extra ingredient, following Vinery's recipe pattern):
- [ ] Rosso (red + sugar), Bianco (white + sugar), Rosato (red + white)
- [ ] Moscato dolce (Moscato + honey from our bees), Vin Santo (dried white grapes, dessert wine)
- [ ] Limoncello (lemons + sugar, not grape-based, uses lemons from our orchard)

## Ingredients and cooking states
- [ ] Tomato, pepper, potato, mushroom, lemon, cabbage, beet, onion, carrot: raw, chopped, cooked, burned
- [ ] Basil: bunch, chopped
- [ ] Egg: whole, cracked, fried, burned
- [ ] Milk, honey, flour: bottle, jar, sack
- [ ] Cheese: wheel, wedge, grated
- [ ] Dough, pasta, bread, rice: raw, boiled, loaf, sliced
- [ ] Olive oil, garlic, pine nuts (pesto)

## More dishes
- [ ] Tiramisu, bruschetta, mushroom risotto, lemon tart, lemonade, bread basket, omelette
- [ ] Cooking and burned versions of every dish

## Restaurant decor plants
- [ ] Hanging plants, geranium pots, herb trio planter, pergola climbing vine (Level 2), rooftop shrubs (Level 5)
