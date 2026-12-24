# Asset plan: crops, food and plants

Tick items off as they are approved and pushed. Each crop gets 4 growth stages plus the harvested item,
named `SM_Farm_<Crop>_Stage01`–`Stage04` and `SM_Farm_<Crop>_Harvest`. Every crop sits on the shared
1 × 1 m soil plot (`SM_Farm_SoilPlot`), and the plant's pivot goes at the top centre of the plot.

Stage design rules (from the Farmer's Delight analysis):
- Each stage is clearly bigger than the last, so you can read growth at a glance.
- Ripeness has a clear colour signal, such as red fruit, a pale cabbage head, a bulb or root showing, or golden grain.
- Climbing crops need a support the player places, such as `SM_Farm_CropStake` or a trellis.
- Re-harvestable crops go back one stage after picking.

## Soft Ink set (current style)
The game uses these versions. Names, pivots and sizes match the older models below. Details: [SoftInk/README](SoftInk/README.md).
- [x] Crops, all stages and harvest: tomato, cabbage, carrot, corn, pumpkin, wheat, basil, onion, garlic, lettuce, potato, eggplant, pepper (3 kinds), cucumber, beans, lemon, olive
- [x] Farm: soil plots, weeds, compost, tools, fences, trees, bushes, flowers, rocks, scarecrow
- [x] Animals: cow, sheep, goat, chicken, duck, turkey, bee and hive, every stage
- [x] Restaurant and kitchen: stations, wood oven, shelves, furniture, drinks, dishes, cookware, tableware, dairy, honey, eggs, wool
- [x] Valley buildings: trattoria, Sala Due, terrace, cortile, winery, farmhouse, barns and pens, mill, market, dock, vineyard
- [ ] Not redone, not in the Unreal project: beet, radish, red cabbage, sweet potato, melon, watermelon, rice, spring onion, vanilla, cocoa, mushrooms, truffle, grape varieties
- [ ] Not redone on purpose: meat props (no meat in the game for now, D-02)

## Done
- [x] Player characters: Marco and Lucia, rigged with 45 animations each ([README](Characters/Player/README.md))
- [x] Dishes: pesto spaghetti, pizza margherita, tomato soup, caprese salad
- [x] Decorative plants: potted basil, lemon tree, olive tree, tomato plant in a pot
- [x] Shared: `SM_Farm_SoilPlot`, `SM_Farm_CropStake`, `SM_Farm_PaddyPlot`, `SM_Farm_VineTrellis`
- [x] **Tomato**: sprout, young plant, flowering on stake, ripe, harvested tomato (re-harvestable: goes back to Stage03)
- [x] **Cabbage**: seedling, leafy rosette, head forming, mature pale head, harvested head
- [x] **Beet**: sprout, young tuft, root swelling, mature red root above soil, harvested beet
- [x] **Potato**: sprout, young bush, flowering, dying back with tubers showing, harvested potato
- [x] **Onion**: green shoots, leafy fan, bulb swelling, golden bulbs with tops fallen, harvested onion (4 plants per plot)
- [x] **Carrot**: seedlings, feathery tops, root filling out, orange tops showing, harvested carrot (4 plants per plot)
- [x] **Rice**: seedlings in water, green clumps, heading, golden drooping heads, harvested sheaf (3 x 3 clumps in the new flooded paddy plot)
- [x] **Grapevine** (shared stages): rooted cutting, trunk on the wire, leafy and flowering, on the new vine trellis
- [x] **Grape varieties**: ripe vine and harvested bunch for Sangiovese, Nero d'Avola, Primitivo, Vermentino, Trebbiano, Moscato (heavy: vines 6–13k tris, bunches 2.5–7k; LODs to do)
- [x] **Basil**: sprout, young plant, bushy, full bush with pale young tips, harvested bunch tied with twine (4 plants per plot, re-harvestable: goes back to Stage03)
- [x] **Cucumber**: sprout, young plant with first tendrils, climbing the stake with flowers and baby cucumbers, ripe vine, harvested cucumber (re-harvestable: goes back to Stage03)
- [x] **Garlic**: sprout, flat leaf fan, curly scapes, dry leaves with white bulbs showing, harvested head with cloves (3 x 3 plants per plot)
- [x] **Pepper** (3 varieties): shared sprout, young bush and flowering stages; ripe Stage04 for Bell pepper, Peperoncino and Friggitello; harvested bell pepper (red/yellow/green), peperoncino, friggitello (4 plants per plot, re-harvestable: goes back to Stage03)
- [x] **Eggplant**: sprout, young bush, purple flowers with a first small fruit, ripe glossy eggplants with spiky caps, harvested eggplant (4 plants per plot, re-harvestable: goes back to Stage03)
- [x] **Watermelon**: sprout, creeping runners, flowers with small striped fruit, two big ripe watermelons, harvested watermelon with yellow ground spot, plus `SM_Food_Watermelon_Slice` (one spreading plant per plot)
- [x] **Melon**: sprout, creeping runners with round leaves, flowers with small green melons, three ripe tan melons with green ribs, harvested melon, plus `SM_Food_Melon_Slice` (one spreading plant per plot)
- [x] **Red cabbage**: same stages as cabbage in blue-purple leaves and a deep purple head, harvested head, plus `SM_Food_RedCabbage_Half` showing the white leaf layers
- [x] **Lettuce** (romaine): sprout, small frilly rosette, loose head with the heart standing up, tall full head, harvested romaine (4 plants per plot)
- [x] **Spring onion**: hooked shoots, thin tubes, clumps with short white shanks, tall clumps ready to pull, harvested bunch tied with twine (3 x 3 clumps per plot)
- [x] **Radish**: heart-shaped seed leaves, small rosette, red shoulder showing, scarlet radishes half out of the soil, harvested bunch of five tied with twine (3 x 3 per plot)
- [x] **Sweet potato**: rooted slip, trailing runners with heart-shaped leaves, vines spreading, yellowing vines with rose-skinned tubers showing, harvested sweet potato (one trailing plant per plot)
- [x] **Pumpkin**: sprout with seed leaves, spreading vine with big lobed leaves, orange-yellow flowers and young striped green fruit, two ribbed orange pumpkins among the leaves, harvested pumpkin with woody stalk (one spreading plant per plot)
- [x] **Beans**: sprout with seed halves, young vine twining up the stake, leafy vine with lilac and white flowers, full vine hung with green pods (re-harvestable: revert to stage 3), harvested bean pods (one pole bean per stake)
- [x] **Corn**: sprouts with rolled spike, knee-high leafy clumps, tall stalks with tassels and silked ears, ripe ears in husks with dried tassels and yellowing lower leaves, harvested ear with husk peeled back (4 plants per plot)
- [x] **Mushroom (3 varieties)**: champignon, porcini and chanterelle growing on and around a mossy oak log (new shared SM_Farm_MushroomLog): pins, buttons, open caps, plus a harvest item for each
- [x] **Truffle**: not planted; dig spot under an oak (cracked bump, oak leaves and acorns on a flat forest-soil patch), dug pit with the truffle showing, harvested black truffle
- [x] **Vanilla**: rooted cutting tied to the stake, climbing vine with fleshy leaves and aerial roots, vine looped over the stake top in flower, hanging bunches of green pods (re-harvestable: revert to stage 3), harvested green pods
- [x] **Cocoa**: sapling with red leaf flush, young tree with a fan of branches, flowering tree with flower cushions on the trunk, pods ripening green/yellow/orange on the trunk (re-harvestable: revert to stage 3), harvested pod, opened pod with beans
- [x] **Wheat**: sprouts, green tillers, heading with green bearded ears, golden ripe stalks with nodding ears, tied wheat sheaf (9 clumps per plot)
- [x] **Lemon / olive orchard trees**: young tree, mature tree in blossom, fruiting tree ready to pick (re-harvestable: revert to stage 2), harvested lemon and olive sprig

## Crops, in build order
| Crop | Stage notes | Harvested item |
|---|---|---|

Possible later addition (Farmer's Delight idea): wild versions of each crop with flowers, found around the map as a source of seeds.

## Vineyard and winery (inspired by the Vinery mod)
Vinery: grape bushes and vines in **red and white** variants for different regions. Grapes are pressed into
**juice**, and juice plus one extra ingredient is fermented in a **barrel** into a wine. Bottled wine **ages**
in wine racks and gets better with age. There are also crates, bags and bottle-storage furniture.
Our version uses real Mediterranean varieties instead of biome variants:

**Grape varieties** (cluster model and stage colours each):
- [x] Red: Sangiovese (Tuscany), Nero d'Avola (Sicily), Primitivo (Puglia)
- [x] White: Vermentino (coast), Trebbiano (classic), Moscato (sweet)

**Growth**: trained vines on a trellis row
- [x] `SM_Farm_Grapevine_Stage01`–`Stage03` (shared by all varieties): rooted cutting, trunk on the wire, leafy and flowering with green bunches
- [x] `SM_Farm_Grapevine_Stage04_<Variety>`: ripe vine for each variety (re-harvestable, goes back to Stage03)
- [x] Harvest items: `SM_Farm_Grape_<Variety>_Harvest` grape bunch for each variety
- [ ] Grape crate or picking basket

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
- [ ] Tomato, pepper (3), potato, sweet potato, mushroom (3), lemon, cabbage, red cabbage, beet, onion, spring onion, carrot, eggplant, pumpkin, corn, garlic: raw, chopped, cooked, burned
- [ ] Lettuce, radish: whole, chopped
- [ ] Watermelon, melon: whole, slice, cubes
- [ ] Beans: pods, shelled, cooked
- [ ] Truffle: whole, shaved
- [ ] Vanilla: green pod, cured dark pod, split pod with seeds, vanilla extract bottle
- [ ] Cocoa: pod, opened pod, raw beans, roasted beans, cocoa powder (jar/sack), chocolate bar, melted chocolate
- [ ] Basil: bunch, chopped
- [ ] Cucumber: whole, sliced
- [ ] Egg: whole, cracked, fried, burned
- [ ] Milk, honey, flour: bottle, jar, sack
- [ ] Cheese: wheel, wedge, grated
- [ ] Dough, pasta, bread, rice: raw, boiled, loaf, sliced
- [ ] Olive oil, pine nuts (pesto)

## More dishes
The [Trattoria collection](Restaurant/README.md) has review models for tiramisu, bruschetta, mushroom risotto, lemon tart and herb omelette. See the [render sheet](Restaurant/Previews/Collection.png) for the matching ceramics and utensils.

- [ ] Tiramisu, bruschetta, mushroom risotto, lemon tart, lemonade, bread basket, omelette
- [ ] Cooking and burned versions of every dish

## Restaurant decor plants
- [ ] Hanging plants, geranium pots, herb trio planter, pergola climbing vine (Level 2), rooftop shrubs (Level 5)
