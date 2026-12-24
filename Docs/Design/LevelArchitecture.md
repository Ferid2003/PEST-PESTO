# Pest & Pesto: Level architecture for the valley, trattoria and farm

> **Status:** Current target, approved 2026-12-18 answers included · **Synced from:** [Claude Doc](https://claude.ai/artifact/AzWHzXN1tYdSTDk4vthpZ3) on 2026-12-20  
> This is the **target design**. What is built today is in [`Docs/Systems/`](../Systems/). Where they differ, Systems describes the game as it runs now; this file describes where it is heading.
> This file is the repo copy. If you change the design, edit this file in a PR and log the change in [`Docs/DECISIONS.md`](../DECISIONS.md).

## Summary

The day world is one compact Mediterranean valley about 300 m wide, built around a single lane that runs from the guest cart stop in the north to the sea in the south. The trattoria sits at the centre with its front door on the lane. The farm spreads west along a farm track, the animal yard spreads east along a stable track, and the night quarter is tucked into a ruin on the north-east hillside, away from every guest route.

Three ideas hold the plan together:

1. **Everything the team owns is built in place.** Every tycoon buy-pad from the tycoon doc has a fixed slot in this plan, from the 2 starter tables to the legendary hearth. Rooms and yards are drawn at their Tier V size from day one, and unbought parts show as empty floor, overgrowth or a ruin. Nothing is ever moved or rebuilt when the team expands.
2. **Work stays short.** No core trip takes more than 30 seconds at walking speed (4.5 m/s), so every farm plot, pen and machine sits within about 135 m of the kitchen. The pantry is the hub: it opens to the kitchen on one side and to the service courtyard (the cortile) on the other, so farm goods never cross the dining room.
3. **Guests and staff never share a path.** Guests use the lane, the piazzetta, the dining rooms, the terrace and the rooftop. Players use the back door, cortile, farm and animal tracks. They meet only at the tables and the pass.

The drawings in this doc are simple hand-drawn plans and sketches for reference, not final art. All sizes are real-world metres, so they can be used for layout directly. The PNG files are also in the project folder under `level-architecture/`.

What to build first: block out the valley roads, the trattoria shell and the kitchen slots, then the Orto and Parcel 2, and test the walking times before any art pass. The Migration section lists the full order.

## Decisions this layout follows

Every rule below was decided earlier in the project. The layout does not change any of them. Where two source docs disagree, the conflict is listed under Open questions instead of being decided here.

| Decision | What it means for the level | Source |
| --- | --- | --- |
| One streamed day world (restaurant and farm); combat arenas are separate maps | One World Partition map, `L_Valley`, with no loading screens between trattoria, farm and animals. The arena gate is only a doorway in the valley. | GDD 01, design rules (17 Dec) |
| Co-op for 1 to 4 players, no classes | Every route and room fits 4 players working at once. Doors, aisles and stations are sized for two players to pass. | GDD 01 |
| One shared team bank for base building and fields | Every buy-pad in this plan is paid from the bank. Pads sit in the world where the built thing will stand. | Tycoon doc |
| Personal wallets: Tips (day) and Essence (combat), kept separate | Two personal shops get a physical place, and both come pre-built at no bank cost, because players spend their own currency there: the Staff Locker in the trattoria office (Restaurant I, Tips) and the Training Post at the night quarter (Armory I, Essence). | Tycoon doc |
| Money comes only from serving food; crops cannot be sold | No sell stand anywhere. The Market stall only sells. | GDD rules, FarmValley build |
| Farming is mandatory; no ingredient shop at the start | The farm must be close and big enough to feed the menu. A delivery bay at the village gate is reserved for later paid supply contracts. | Farm & Feast doc decisions |
| Players can always cook at any station and farm any plot | NPC cooks and farmhands get spawn and work spots, but never block a station or a plot. | Farm & Feast doc decisions |
| Clock freezes during morning prep | The valley needs a clear signal for opening: the OPEN sign on the front door. Prep areas (farm, cortile) are where the team spends frozen time. | Farm & Feast doc decisions |
| Progression total is called Reputation, never spent | Reputation gates section tiers. A Reputation board sits in the office and over the bar. | Farm & Feast doc decisions |
| Market sells basic seeds and animals (chicken, goat, cow, bees, sheep, duck) | One Market stall at the homestead yard, facing the lane. New species show on its shelf once their pen is built. | Tycoon doc decisions |
| Rare items come from combat drops and achievements, not crates | No crate shop or gacha machine in the valley. Drops arrive as satchels at the arena gate reward chest. | Tycoon doc decisions |
| 7 rarity tiers; no seasons or resets | Built things never get torn down. Special beds and the prize stall show rarity colour on their frames. | Tycoon doc decisions |
| Animals are never killed; products on timers | No butcher or meat hooks anywhere, and no meat is smoked. The only smokehouse is at the fishing dock, and it smokes fish only. Pens have collection points and a pasture gate. | GDD 02, design rules |
| Soft Ink look for farm, restaurant and kitchen; combat excluded | Real-world proportions, rounded edges, warm ink line. The night quarter only gets a shell here; its look belongs to the combat art plan. | Visual identity doc, style guide |
| Start with 1 jump; extra jumps are upgrades | Nothing important sits on a roof or ledge, and boundaries are tall enough for the highest jump upgrade. | Playtest feedback (18 Dec) |
| Solo-only pauses are lowest priority | The layout assumes co-op first: jobs are spread out so a full team does not crowd one room. | Farm & Feast doc decisions |

## Valley master plan

The valley is about 300 m east to west and 270 m north to south. It is closed by hills and dry-stone walls on the west, north and east, and by the sea on the south. All positions below are plan coordinates in metres: x runs east, y runs north, and (0, 0) is on the lane level with the terrace’s south edge. The farm and stable tracks meet the lane 8 m further south, at the junction (0, −8). In Unreal, place them at X = x × 100 and Y = −y × 100 (cm), so north is −Y.

**Drawing 1, the valley site plan, is placed at the end of this section.**

### Roads and paths

| Route | From → to | Width | Surface | Who uses it |
| --- | --- | --- | --- | --- |
| Strada (main lane) | Village gate (0, 115) → sea dock (0, −140) | 5 m + 1 m verges | Packed earth, gravel centre | Guests, supplier van (later), players |
| Via dei Campi (farm track) | Junction (0, −8) → orchard (−125, −8) | 4 m | Rutted earth | Players, Carry Cart, farmhand NPC |
| Via della Stalla (stable track) | Junction (0, −8) → pasture gate (72, −8) | 4 m | Rutted earth, straw | Players, rancher NPC, herded animals |
| Service lane | Cortile south gate (−40, 2) → farm track (−40, −6) | 4 m | Cobbles | Players, carts. No guests. |
| Cantina path | Homestead yard (18, 26) → ruin (68, 64) | 2.5 m | Footpath with steps cut as ramps | Players only, mostly at night |
| Piazzetta | In front of the trattoria, x −10 to −2.5, y 6 to 24 | 7.5 m deep | Stone setts | Guests waiting and arriving |

Carts are 1.4 m wide, so a 4 m track lets two carts or a cart and two players pass. No route a player carries goods along has a step; slopes are 1 in 8 or gentler.

### Zones

| Zone | Plan area (x, y in m) | What is there | First tier |
| --- | --- | --- | --- |
| A. Fermata (guest arrival) | around (5, 42) | Cart stop where guest parties spawn, a bench, a shrine niche. Guests walk 30 m to the door. | Day 1 |
| B. Trattoria | x −32 to −10, y 8 to 29, plus terrace y 0 to 8 | Dining rooms, terrace, kitchen, pantry, office, rooftop garden | Day 1 |
| C. Cortile (service courtyard) | x −54 to −32, y 2 to 26 | Well and pump, olive press, dairy, cantina, cold room, compost, cart park | Day 1 (well only) |
| D. Orto di Casa (kitchen garden) | x −54 to −44, y −5 to 2 | The 6 starter plots, then the Rare and Legendary soil beds | Farm I |
| E. Fields | south of the farm track, x −58 to −30, y −22 to −11 | Parcel 2, Parcel 3, herb spiral, scarecrow, irrigation | Farm II |
| F. Mill knoll and greenhouse | mill at (−66, −28); greenhouse x −70 to −58, y −5 to 2 | Windmill (landmark), greenhouse | Storage II, Farm III |
| G. Orchard | x −125 to −80, y −30 to 10 | Old olive and lemon trees; the full Orchard pad | Farm V |
| H. Homestead | x 10 to 24, y 12 to 24, yard to the lane | Farmhouse, Farm board, Market stall, beds for skipping the night | Day 1 |
| I. Animal yard | x 10 to 70, y −30 to 30 | Coop, goat pen, cow barn, beehives, sheep fold, duck pond, show barn | Animals I |
| J. Pasture | x 72 to 120, y −40 to 20 | Gated meadow for grazing | Animals II |
| K. Night quarter | x 55 to 80, y 55 to 75 | Ruined chapel and cellar mouth with the arena gate, armory shed, Training Post | Armory I |
| L. Terme (bathhouse) | x −54 to −44, y 30 to 38 | Spring-fed stone bath, the Bathhouse zone | Restaurant IV |
| M. Reserved | vineyard terraces x −110 to −70, y 30 to 70; dock at (0, −140); legendary animal sanctuary x 72 to 116, y −90 to −50; fields x −90 to −62, y −22 to −10 | Vineyard (Drawing 8) and fishing dock (Drawing 9) as 3-tier mini-sections; legendary animal sanctuary and Tier VI fields later | Later |

### Landmarks and sightlines

- **The windmill** on its knoll is visible from everywhere in the valley, so it is the main compass point.
- **The terrace view** looks south over the Orto, the fields and the sea. This is the postcard shot, so nothing tall is placed in that view cone.
- **Two cypresses** frame the trattoria door at the piazzetta, so guests and new players find the entrance at once.
- **The ruin** sits on the north-east skyline. By day it is a quiet silhouette; at night its violet glow pulls the team toward the arena gate.
- **Forage spots** (wild basil, mushrooms, rosemary, wild fennel) ring the valley edge at 8 places, so walking the edge is always worth something.

### Walking-time check

These are straight path distances at walking speed, 4.5 m/s. Every core trip stays under the 30-second budget.

| Trip | Distance | Walk time |
| --- | --- | --- |
| Kitchen ↔ pantry | 4 m | 1 s |
| Pantry ↔ Orto | 25 m | 6 s |
| Pantry ↔ Parcel 3 | 45 m | 10 s |
| Pantry ↔ mill | 60 m | 13 s |
| Kitchen back door ↔ coop | 55 m | 12 s |
| Pantry ↔ cow barn | 85 m | 19 s |
| Pantry ↔ orchard | 80 m | 18 s |
| Fermata ↔ trattoria door (guest at 1.5 m/s) | 30 m | 20 s |
| Homestead ↔ arena gate | 60 m | 13 s |

![Hand-drawn site plan of the valley](img/la_01_valley_site_plan.jpg)

Drawing 1. Valley site plan, metres, north up. Badges mark the tier each piece unlocks.

## Build metrics

These numbers apply to every building and yard in the valley. They follow the style guide’s real-world sizes (door 2.1 m, table 75 cm, counter 90 cm, chair seat 46 cm, eye height about 165 cm) and add the sizes first-person co-op needs. Every blockout is checked against a 1.8 m mannequin and the player capsule.

### Grid and kit

- **Snap grid:** 50 cm for architecture, 25 cm for furniture and props.
- **Wall module:** 2 m wide. Ground storey 3.5 m floor to floor, with chestnut beams at 3.0 m and plaster ceiling at 3.4 m.
- **Wall thickness:** exterior stone walls 50 cm (deep window reveals are part of the Mediterranean look); interior walls 15 cm.
- **Bevels:** 3 to 5 cm on walls, stone and steps; 1 to 2 cm on furniture (style guide).
- **Roofs:** terracotta at a 22° pitch with a 60 cm eave overhang. Flat roofs (kitchen wing, cortile sheds) get a 1.1 m parapet.

### Openings and circulation

| Element | Size | Why |
| --- | --- | --- |
| Interior door | 1.2 m wide × 2.1 m | One player carrying a basket passes without clipping |
| Main and kitchen doors | 1.6 m double × 2.4 m | Two players pass; the kitchen door swings both ways |
| Arches between rooms | 2.4 m wide × 2.6 m | Reads as open space; no door to bump |
| Windows | 1.0 × 1.4 m, sill at 0.9 m | Bottle-green shutters; the sill hides counters behind |
| Main corridors and kitchen aisle | 1.6 m clear | Two players pass back to back |
| Aisle between table chairs | 1.2 m clear | A player and a guest pass |
| Bed paths on the farm | 0.9 m | One player; tight on purpose so the hose has to be steered |
| Farm tracks | 4 m | Two carts pass |
| Ramps on carry routes | 1 in 8 or gentler | No steps where goods are carried |

### Heights

| Element | Height |
| --- | --- |
| Dining table | 75 cm |
| Chair seat | 46 cm |
| Kitchen counter and stove top | 90 cm |
| Pass shelf | 105 cm |
| Menu chalkboard centre | 160 cm |
| Buy-pad price tag | 165 cm (eye height) |
| Order bubble over a seated guest | about 190 cm |
| Fences around pens and parcels | 1.0 to 1.1 m (players can see over, cannot step over) |
| Valley boundary (walls, cliffs, blocking volumes) | at least 2 m above the highest jump reach at the top jump upgrade |

### Interaction spacing

- The interaction trace is 3.5 m. Interactable things sit at least 1.4 m apart centre to centre, so the crosshair never picks the wrong station.
- Order bubbles pop up within 4.2 m of the player. Every seat is reachable to within 2 m from an aisle.
- Buy-pads are 1.5 m brass-rimmed floor plates and never overlap a walking line, so nobody buys by accident.
- Each kitchen station has a 1.2 m standing zone in front of it, kept clear of other stations’ zones.

### Height and jumping

Players start with one jump and can buy up to three, plus a wall jump at the top level. So no gameplay object sits on a roof, ledge or wall top, and roofs are safe but empty. The rooftop garden is reached by stairs, never by jumping. Boundary heights are measured at the highest jump level, so a jump upgrade can never get a player out of the valley.

## The trattoria

The trattoria is a 22 × 12 m main block facing east onto the lane, with a single-storey kitchen wing on its west side. Everything bought later attaches to that block in a fixed place: the terrace to the south, Sala Due to the north, the cold room behind the pantry and the rooftop garden on the kitchen wing. **Drawing 2 (floor plan) and Drawing 7 (front elevation) are at the end of this section.**

### Massing

- **Sala block** (x −22 to −10): two storeys, eave at 7.0 m, hipped terracotta roof with the ridge at 9.4 m. The upper floor is the family flat. It is a facade only, with windows that light up at night, and it is never entered.
- **Kitchen wing** (x −32 to −22): one storey, flat roof at 4.0 m with a 1.1 m parapet. This roof becomes the rooftop garden at Restaurant V. The wood-oven chimney rises from it.
- **Sala Due** (north, y 20 to 29): one storey, eave 4.0 m, its own pitched roof and fireplace chimney. Before Restaurant IV it is an overgrown walled garden with a bricked-up arch.
- **Terrace** (south, y 0 to 8): stone tiles under a chestnut pergola with vines. It is set 4 m back from the sala front, so the front door stays the clear focal point. Before Restaurant III it is a rough gravel patch with a broken pergola.

### Rooms

| Room | Size (m) | What is in it | Tier |
| --- | --- | --- | --- |
| Sala (main dining room) | 12 × 12, minus the office | Tables 1 and 2 at start, tables 3 to 6, host stand, menu chalkboard, music box, pass window | I (tables 3 to 6, host, music box at II) |
| Kitchen | 10 × 8 | 17 station slots, see the next section | I |
| Pantry (Dispensa) | 10 × 4 | Shelving along the north wall (20 slots, growing with the Storage track), farm crate drop by the cortile door | I |
| Office and Staff Locker | 3 × 4 | Office boards (Planner, Tracks, Market, Ricettario, Achievements, Ledger, team records), staff board, order board, Reputation board, the Staff Locker (Tips shop, pre-built at Restaurant I), mop closet | I |
| Terrace | 18 × 8 | Tables 7 to 12, gate from the piazzetta, stair to the roof, accordion stage at V | III |
| Sala Due | 12 × 9 | Tables 13 to 16, fireplace, the chef’s table at V | IV |
| Cold room | 6 × 3.5 | Cold storage, entered from the pantry | V (Storage) |
| Rooftop garden | 10 × 12 | Tables 17 to 20, herb planters, umbrellas, the dumbwaiter hatch | V |

That gives 20 tables and the chef’s table at full build-out. Each table seats up to 4, so the largest service is about 84 guests, spread across four rooms.

### Doors and openings

| Opening | Where | Size | Notes |
| --- | --- | --- | --- |
| Front door | East wall of the sala, facing the lane | 1.6 m double, arched, 2.4 m | Holds the OPEN sign that ends the frozen prep phase |
| Pass window | Between kitchen and sala | 3.0 m wide, shelf at 1.05 m | Ticket rail on the sala side, heat lamp at Kitchen III |
| Kitchen swing door | Between kitchen and sala, north of the pass | 1.6 m double | The only kitchen door guests can see |
| Back door | West wall of the kitchen to the cortile | 1.6 m double | Players only |
| Pantry door | West wall of the pantry to the cortile | 1.6 m double, no step | Carts roll straight in |
| Kitchen to pantry | Arch at the north-west corner of the kitchen | 1.6 m, no door | Always open |
| Terrace door | South wall of the sala | 1.6 m double | Opens at Restaurant III |
| Arch to Sala Due | North wall of the sala | 2.4 m | Bricked up until Restaurant IV |
| Roof stair | Terrace west end, outside | 1.5 m wide, rises 4 m to the north | Opens at Restaurant V; guests and players both use it |

### Guest route

Guest parties spawn at the Fermata, walk 30 m down the lane, queue in the piazzetta if every table is taken, then enter by the front door. The host stand (Restaurant II) sits just inside the door. Before the host stand exists, guests seat themselves at a free clean table after 15 seconds, as in GDD 03. Terrace guests walk through the sala and the terrace door, or through the terrace gate from the piazzetta when the sala is full. Rooftop guests use the outside stair from the terrace.

Guests never enter the kitchen, pantry, office or cortile. Nav modifiers mark those areas as staff-only for the guest nav agent.

### Staff routes

- **Goods:** cortile → pantry door → pantry → kitchen arch → prep island → stoves and ovens → plating counter at the pass.
- **Waiter:** pass → sala tables, or through the terrace door. The rooftop is served by the dumbwaiter from the kitchen (Kitchen slot K17), so nobody carries plates up the stair.
- **Busser:** tables → swing door → sink and dishwasher on the kitchen’s south wall.
- **Office:** players reach the office from the sala and from the pantry. Boards are on its walls at 1.6 m, readable from the doorway.

### Piazzetta and front

The piazzetta is the stone-paved forecourt between the front and the lane, 7.5 m deep. Two cypresses frame the door. It holds the queue area, Nonna’s Bench (Restaurant II zone) under a vine pergola, the Golden Guest bell beside the door (Restaurant IV) and string lights over the whole front (Restaurant IV). The menu A-frame stands at the lane edge. The PEST & PESTO sign is brass lettering on the plaster above the door, lit by two wall lanterns.

![Hand-drawn floor plan of the trattoria](img/la_02_trattoria_plan.jpg)

Drawing 2. Trattoria ground floor plan with dining room, terrace, pass and tier badges per table group.

![Hand-drawn front elevation of the trattoria](img/la_07_trattoria_front_elevation.jpg)

Drawing 7. Trattoria front elevation in Soft Ink colours, with key heights.

## The kitchen

The kitchen is a 10 × 8 m room laid out as a one-way line: pantry in the north-west corner, a prep island in the middle, the cooking line along the north and west walls, and plating at the pass on the east wall. Every station the tycoon doc lists has a numbered slot (K01 to K17) from day one. Unbought slots are bare tiled floor with a pad, so buying a station never moves another one. **Drawing 3 is at the end of this section.**

### Station slots

| Slot | Station | Wall or spot | Tier | GDD 03 interaction |
| --- | --- | --- | --- | --- |
| K01 | Stove 1 | North wall, east end, next to the pass | I | Place, stir once; burns after 10 s idle |
| K02 | Cutting board | Prep island, east end | I | Hold Use 2 s per ingredient |
| K03 | Sink | South wall | I | Wash plates, 1.5 s each |
| K04 | Plating counter and pass | East wall, 3 m pass window | I | Put parts on the right plate; dish cools after 60 s |
| K05 | Stove 2 | North wall, west of K01 | II | As K01 |
| K06 | Wood oven | West wall, domed | II | Place, wait; burns after +10 s |
| K07 | Mortar | Prep island, west end | II | Hold and circle the mouse 3 s |
| K08 | Pasta station | South wall, west end | III | Set by the pasta chain |
| K09 | Heat lamp | Over the pass | III | Slows cooling at the pass |
| K10 | Dishwasher | South wall, east of the sink | III | Bulk wash |
| K11 | Oven 2 | West wall, north of K06 | IV | As K06 |
| K12 | Spice rack | Wall above the stoves | IV | Wall item, no floor space |
| K13 | NPC chef work spot | South of the island | IV | NPC stands here; any player can still use any station |
| K14 | Copper pass | Replaces K04 in place | V | Upgrade of the pass |
| K15 | NPC sous-chef spot | East of the island | V | As K13 |
| K16 | Legendary hearth | North wall, west end | V | Hearth for legendary dishes |
| K17 | Dumbwaiter | South-west corner | V | Sends plates up to the rooftop garden |

### Layout rules

- Stations stand at least 1.4 m apart centre to centre, and each has a 1.2 m standing zone in front of it (yellow on Drawing 3). Zones never overlap, so four players can cook at once without blocking each other.
- The aisle between the island and the cooking line is 2.1 m, and between the island and the south wall it is 2.1 m. Two players can pass behind someone working.
- Ovens sit on the west wall, away from the pass, because they run longest and need the least walking. Stoves sit closest to the pass, because pan dishes are the fastest.
- Dirty plates come in through the swing door and go to the sink on the south wall. That loop never crosses the pantry-to-stove line.
- NPC spots (K13, K15) are floor markers, not stations. An NPC steps aside when a player uses the station it was working.
- The dairy station from GDD 03 is not in the kitchen. Dairy is a Storage IV building in the cortile, so milk processing does not take kitchen space.

![Hand-drawn kitchen layout with stations K01 to K17](img/la_03_kitchen_layout.jpg)

Drawing 3. Kitchen layout. Tags K01 to K17 match the station table above.

## The cortile and storage

The cortile is a 22 × 24 m cobbled service courtyard behind the kitchen. It is the working heart of the day side: everything from the farm comes in through its south gate, and everything processed leaves through the pantry door. It is enclosed by a 2.2 m plaster wall, so guests on the terrace see roofs and a lemon tree, not the work. **Drawing 4 is at the end of this section.**

| Building or object | Plan position | Size (m) | Tier | What happens there |
| --- | --- | --- | --- | --- |
| Well, hand pump and water tank | Centre, (−43, 13) | well 2.4 across, tank 2 × 2 | I | Fills watering cans; later the pump minigame and the hose tank |
| Compost bin | South-west corner | 3 × 3 | II (Farm) | Takes surplus crops, returns fertilizer |
| Frantoio (olive press) | North-west, x −54 to −46, y 18 to 26 | 8 × 8 | III (Storage) | 3 olives → 1 olive oil, 30 s (GDD 02) |
| Cantina (cellar shelves) | North side, x −44 to −36, y 20 to 26 | 8 × 6, half sunk, barrel vault | III (Storage) | Extra storage and wine barrels; no steps, floor at yard level |
| Caseificio (dairy) | West side, x −54 to −46, y 8 to 16 | 8 × 8 | IV (Storage) | Milk → butter, mozzarella, pecorino, ricotta, caprino, 40 s |
| Cold room | Behind the pantry, outside the cortile wall | 6 × 3.5 | V (Storage) | Cold storage, entered from the pantry |
| Auto-sorter | South gate | 2 × 2 | V (Storage) | Sorts dropped crates into the pantry |
| Carry Cart park | Beside the south gate | 3 × 3 | (cart upgrade) | Where carts are left and picked up |
| Terme (bathhouse zone) | North, outside the cortile, x −54 to −44, y 30 to 38 | 10 × 8 | IV (Restaurant) | Soak 10 s for 1.5× Tips for 2 in-game hours (tycoon doc) |

### Water

A spring rises north-west of the cortile. A stone channel carries it past the Terme, along the cortile’s west wall and down to the farm track, where it becomes the irrigation channels at Farm IV. The well and tank are the first water source; every parcel also gets its own tap (see The farm). This one water line explains every water source in the valley, so nothing appears from nowhere.

### Mill

The mill is not in the cortile. It is a stone windmill on the knoll south-west of the fields at (−66, −29), the tallest landmark in the valley. Wheat is cut into sheaves on the field, carried 15 m up the mill path, and flour sacks come back the same way. It opens at Storage II. Flour then moves by hand or cart along the farm track and service lane to the pantry, about 13 seconds at walking pace.

### Pantry rules

- The pantry is the only shared store that stations, the menu board and its Available Count read from.
- Players drop baskets and sacks at the farm crate inside the pantry’s cortile door. Later the Pantry chute and the auto-sorter remove that walk.
- The pantry floor is level with the cortile and the kitchen, so carts roll from the field to the shelf without a step.
- Starter corner (Tier I): a hand olive press and a butter churn stand in one pantry corner, each with a 1.5 m clear work spot in front. Players work them by hand and slowly; the Frantoio and the dairy replace them for speed and volume later. The two old starter trees (one olive, one lemon) stand in the cortile near the well.

![Hand-drawn plan of the cortile courtyard and storage](img/la_04_cortile_storage.jpg)

Drawing 4. Cortile, storage rooms and the Orto kitchen garden.

## The farm

The farm runs west from the trattoria along the farm track. It starts with the 6-plot Orto di Casa right outside the cortile, then grows into standard 12-plot parcels south of the track. Every growing space is built from one repeatable parcel module, so the art team makes it once and the level team copies it. **Drawing 5 (farm district and parcel module) is at the end of this section.**

### The parcel module

- **Footprint:** 12 × 11 m including a 1 m verge; the fenced area inside is 10 × 9 m.
- **Beds:** 3 raised beds of 1 × 4 m, each split into 4 soil plots of 1 × 1 m, so 12 plots per parcel (GDD 02 plot size). Beds are 25 cm high with a chestnut edge.
- **Paths:** 0.9 m between beds; 2.6 m cart sides on both edges, so a Carry Cart reaches every bed.
- **Fence and gate:** 1.0 m chestnut post-and-rail fence. A 2 m gate faces the track, with the parcel sign (the buy point) beside it.
- **Tap and crate:** a standpipe tap in the corner nearest the gate and a farm crate in the opposite corner. The farthest plot is 9.2 m from the tap, so a 12 m base hose (or a short walk with the watering can) covers the whole parcel.
- **Sprinkler slot:** one centred slot on the far headland (Farm II).
- **Before it is bought:** the fence is broken, the beds are buried in weeds, brambles, stones and a stump, and the plots are hidden. This is the same overgrown-or-owned pattern `BP_FieldSection` already uses in FarmValley.

### Farm areas

| Area | Position | Plots | Tier | Notes |
| --- | --- | --- | --- | --- |
| Orto di Casa | x −54 to −44, y −5 to 2, beside the cortile | 6 (2 beds of 3) | Farm I | The starter garden; 25 m from the pantry |
| Rare soil bed | Inside the Orto, raised stone bed | 3 | Farm IV | Rarity frame on its edge |
| Legendary soil bed | Inside the Orto, raised stone bed with brass rim | 3 | Farm V | Visible from the terrace on purpose |
| Parcel 2 | x −42 to −30, south of the track | 12 | Farm II | Sprinkler slot, scarecrow at III |
| Parcel 3 | x −58 to −46, south of the track | 12 | Farm IV |  |
| Herb spiral (zone) | Between Parcels 2 and 3 | — | Farm III | Plots within 6 m grow 15% faster while tended, so both parcels are in range |
| Greenhouse | x −70 to −58, north of the track | 8 (2 beds of 4) | Farm III | Glass house; its gameplay effect is set in balancing |
| Irrigation channels | Along the south verge of the track, branching into each parcel | — | Farm IV | Fed by the spring line |
| Orchard | x −125 to −80, both sides of the track | about 36 tree spots | Farm V | Lemon and olive; see open questions for the early trees |
| Later fields | x −74 to −62 and beyond | 12 each | Tier VI+ | Reserved, kept as meadow |

Starting plot count is 6, Farm II brings it to 18, Farm III adds 8 under glass (26), Farm IV adds Parcel 3 and the rare bed (41), and Farm V adds the legendary bed and the orchard trees.

### Working the farm in first person

- **Hose and watering can (the game has both):** the hose connects to the parcel tap and drags behind the player. Bed paths are 0.9 m on purpose, so the hose has to be steered around bed corners and fence posts, which is the tactile chore the Farm & Feast study recommends. Posts at parcel corners are the snag points.
- **Carrying:** harvest goes into a basket held in both hands. From any parcel gate it is a straight walk along the track and service lane into the cortile, with no steps and no doors.
- **Readability:** beds are low and fences are 1 m, so from the track a player can see every crop’s ripeness across a parcel (the style guide asks for ripeness readable from 3 m).
- **Scarecrow and sprinklers** stand on the headlands, never in a bed path, so they never block the hose.

![Hand-drawn plan of the farm district with parcel module inset](img/la_05_farm_district.jpg)

Drawing 5. Farm district, with the 12 × 11 m parcel module (3 beds × 4 plots) inset.

## The animal yard

The animal yard is east of the lane along the stable track, opposite the farm. Each pen has one gate onto the track and one collection point, so collecting from every animal is a single walk down the track and back. Animals are never killed, so there is no slaughter, smoking or butchery building anywhere. **Drawing 6 is at the end of this section.**

| Pen | Position | Size (m) | Building inside | Built for | Tier |
| --- | --- | --- | --- | --- | --- |
| Coop | x 10 to 18, north of the track, next to the lane | 8 × 8 | Hen house 3 × 2.7 with nest boxes (collection point) | 4 hens, room for 12 | Animals I |
| Goat pen | x 22 to 34, north | 12 × 10 | Shelter 3.5 × 3.5, feed trough on the fence | 8 goats | Animals II |
| Cow barn and paddock | x 40 to 68, north | barn 14 × 12, paddock 14 × 12 | 4 stalls, milking spot, feed rail | 6 cows | Animals III |
| Beehives | wildflower meadow, x 26 to 52, y 18 to 32 | 26 × 14 meadow | 6 hive slots 3.4 m apart | 6 hives | Animals III |
| Sheep fold | x 12 to 26, south of the track | 14 × 13 | Fold shelter, shearing stand | 8 sheep | Animals IV |
| Duck pond | x 30 to 46, south | 16 × 17, pond 10 across | Duck house; stream drains to the sea | 8 ducks | Animals IV |
| Turkey run | x 50 to 66, y −40 to −29.5, south of the show barn | 16 × 10.5 | Roost shelter, gate on the north fence | 6 turkeys (placeholder) | Animals IV (placeholder) |
| Show barn (prize stall, grooming station) | x 52 to 66, south | 14 × 12 | Prize stall for Legendary animals, grooming station | Legendary animals | Animals V |
| Pasture | x 72 to 116, y −40 to 20, at the end of the track | 44 × 60 | Gate, a few shade trees | Goats and sheep at Animals II, cows from Animals III; +1 grazing capacity per Pasture level | Animals II |

### Rules for pens

- Pens are sized for their largest animal count, so a pen never has to grow. GDD 02’s “4 animals per Barn track level” fills the same pen over time.
- Fences are 1.0 to 1.1 m: players see over them and walk in through the gate. The gate is 2 m wide, so a cart fits.
- The collection point is a yellow-marked spot (nest box, milking spot, fleece table, hive frame) next to the pen’s building, within 6 m of the gate.
- Pasture: a pad at Animals II. Its buy-pad stands on the track beside the goat pen gate, the first pen that uses it, and buying it opens the pasture gate at the end of the track. It has its own 5-level track: each level adds 1 grazing capacity, and animals grazing there lose happiness 10% slower. Opening the gate sends animals along the stable track to graze, the Farm & Feast pasture mechanic. The track is the herding route, so animals never cross the lane where guests walk.
- **Bees:** hives sit 6 m back from any path and face the meadow, so a passing player is never in the swarm’s flight line. The meadow is also on the guest-facing side of the homestead, which adds colour to the valley.
- **Market stall:** new species appear on the Market shelf once their pen is built, so the pen is always in place before the animal can be bought.
- Turkey and legendary animals: the turkey run with its roost sits south of the show barn, with its gate on the north fence (placeholder tier Animals IV). The show barn keeps its prize stall and grooming station, but legendary and other made-up animals will need their own separate home later. Land south of the pasture is reserved for it (x 72 to 116, y −90 to −50); it is not designed yet.

![Hand-drawn plan of the animal yard with pens, barn, coop, hives and pasture](img/la_06_animal_yard.jpg)

Drawing 6. Animal yard: pens, barn, coop, apiary, turkey run and pasture, by tier.

## Homestead, Market and the night quarter

### Homestead

The homestead is the existing two-storey farmhouse, moved to x 10 to 24, y 12 to 24, just across the lane from the trattoria. It sits between the farm (west) and the animal yard (east), so it is the natural farm office.

- **Farm board** inside the door: the farm-side copy of the office board tabs (Planner, Tracks, Market, Ricettario, Achievements, Ledger, team records), as the tycoon doc asks.
- **Beds** upstairs: sleeping here skips the night (GDD 01).
- **Farmhand and rancher NPCs** spawn here when hired (Farm III, Rancher later) and walk out by the yard gate.
- **Yard** (x 10 to 24, y 7 to 11.5): cobbled, with a well, the cart spot and the beehive path.

### Market stall

The Market stall (Farm I) stands at the homestead yard’s corner on the lane, at (6, 9). It faces the lane so both players and passing guests see it. It sells only what the tycoon doc allows: basic seeds for unlocked crops, the six basic animals once their pen exists, feed and tools. There is no sell counter. Seeds go to the buyer’s inventory. Bought animals appear in their pen. Day tonics are also sold here.

### Supply bay (reserved)

A cart bay just inside the village gate at (−10, 104) is kept empty for the later paid supply contracts. When that feature comes, a supplier’s van drops crates here once a day and a player or NPC carries them to the pantry. It is far from the pantry (about 90 m) on purpose: contracts buy time, and the walk keeps them from replacing the farm.

### Night quarter (shell only)

The arena gate lives in the ruin of an old chapel and wine-cellar mouth on the north-east hillside, x 55 to 80, y 55 to 75. It is reached only by the cantina path from the homestead yard, so guests never see it close up. This doc places the shell and the slots; its look, lighting and the arenas behind it belong to the combat art plan.

| Slot | Position | Tier | Notes |
| --- | --- | --- | --- |
| Arena gate (portal ring) | Ruin courtyard, (67, 62) | Armory I | All players stand in the ring and hold Interact (GDD 01) |
| Armory shed | East side of the ruin, 7 × 5 m | Armory I | Warden rack and workbench at I; Hornet, Maw and Heron racks, relic altar, Lantern and Vesper display at II to V. The mastery bench and Mythic forge stand at the Training Post. |
| Training Post | West of the gate, beside the path, with a 3 m slot on each side for the mastery bench and the Mythic forge | Armory I | Pre-built, no bank cost. Essence shop: jumps, dash, slide, Vitality, Shield. Armory III adds the mastery bench and the Triple Shot jump; Armory V adds the Mythic forge |
| Reward chest | Beside the gate | Armory I | Drop satchels land here on return |
| Blight Shrine (zone) | Inside the ruined chapel | Armory IV | Stand 10 s before a run for +10% Essence |

By day the ruin is a quiet silhouette with a locked iron gate. At night the gate opens and the portal glows violet, which pulls the team up the path. Moving the gate here changes the current build, where the gate stands west of the pens by the farmhouse; see Migration.

## The vineyard

The vineyard (Vigna) is a 3-tier mini-section on the north-west terraces, x −110 to −70, y 30 to 70. It opens at Reputation 1,000 once Farm IV is bought. The tycoon doc writes this gate in lifetime Stars; here it is the same single Reputation number. It uses the same buy-pads, upgrade tracks, drop tables and achievement rows as every other section, so it needs no new code. **Drawing 8 is at the end of this section.** Its badges show the vineyard’s own tiers I to III, not the section tiers of the rest of the valley.

### Layout

- The hill rises to the north, so the vines sit on two terraces. A 1.2 m dry-stone retaining wall separates them, with a ramp at the west end.
- Rows run east to west along the contours. They are 16 m long and 2.5 m apart, so a player walks a row in about 4 seconds.
- A 2 m work path runs north to south along the east end of every row. All machines stand east of it, so grapes are never carried through the rows.
- Staff reach it from the cortile’s north gate by Via delle Vigne: about 55 m, or 12 seconds at walking speed.
- Guests reach the tasting terrace by their own path from the lane at y 69.5. They never enter the rows, the press hall or the cellar.

### Pieces by tier

| Piece | Position | Size (m) | Vineyard tier | Notes |
| --- | --- | --- | --- | --- |
| Vine rows 1 to 6 | Lower terrace, x −106 to −90, y 34 to 46.5 | 16 × 12.5 | I | Grapes. Rare vines from combat drops and the Legendary “Vintage of the Old Oak” vine (an achievement reward) plant into any row slot |
| Press tub | Open pergola, x −85 to −78, y 31 to 38 | 7 × 7 | I | Slow hand pressing: grapes to wine |
| Grape cuttings | The Market stall at the homestead | none | I | A new shelf entry, no new building |
| Vine rows 7 to 12 | Upper terrace, x −106 to −90, y 50.5 to 63 | 16 × 12.5 | II | Same row module as Tier I |
| Wine press | Press hall, x −85 to −71, y 40 to 47 | 14 × 7 | II | Faster than the tub; also makes wine vinegar |
| Barrel cellar | Dug into the slope behind the press hall, x −85 to −71, y 47 to 53 | 14 × 6 | II | Aging racks. Wine ages from Common up to Legendary vintages. The room is built at its full rack count; unbought cellar slots show empty cradles |
| Tasting terrace | Pergola, x −85 to −71, y 56 to 67 | 14 × 11 | III | 4 tables. Adds a guest spawn, the Vineyard stop at (−62, 69.5). It is a dining area of the restaurant, served from the kitchen by Via delle Vigne (about 70 m, 16 seconds) |
| Cooperage | Workshop, x −77 to −71, y 31 to 38 | 6 × 7 | III | Barrel making, beside the tub |

### Tracks, products and tasks

- Upgrade tracks: Vine yield (the rows), Aging speed and Cellar slots (the barrel cellar). Each track’s board sits on the press hall wall.
- Products: grapes, wine (Common to Legendary vintages) and wine vinegar. Grapes and vinegar go to the pantry. Finished bottles go to the trattoria’s Cantina shelf, where wine pairings add to a dish’s price.
- Personal Tips tasks and where they happen: prune (1) and harvest (1) at the rows, press (2) at the tub or press, bottle (2) at the bench by the cellar door.
- New content: the Ricettario page “Cellar” on the office and farm boards, and the achievements “Sommelier” and “First Vintage”.
- UE5: data layers DL\_Vineyard\_T1\_Rows, DL\_Vineyard\_T2\_Cellar and DL\_Vineyard\_T3\_Terrace, with \_Wild pairs showing overgrown terraces before the section opens.

![Hand-drawn plan of the vineyard terraces, press hall, cellar and tasting terrace](img/la_08_vineyard.jpg)

Drawing 8. Vineyard: two terraces of vine rows, press tub, press hall and barrel cellar, cooperage and tasting terrace, by vineyard tier.

## The fishing dock

The fishing dock (Molo) is a 3-tier mini-section at the south end of the lane, x −20 to 24, y −150 to −92. It opens at Reputation 2,500 once Kitchen III is bought, the same single Reputation number as above. It uses the shared buy-pad, track, drop table and achievement rows. **Drawing 9 is at the end of this section.** Its badges show the dock’s own tiers I to III.

### Layout

- The lane runs 96 m south from the junction to a cobbled turning square on the shore, y −108 to −100. From the pantry that is about 120 m, or 27 seconds at walking speed. That is the edge of the 30-second budget, so every trip back carries a full ice crate.
- The jetty runs straight out to sea from the turning square. Its fishing spots are at the side rails, so players fish facing the open sea and never block the walkway.
- Buildings stand on land each side of the lane, above the beach, so the lane stays clear for carts.
- No guests come here. The lane south of the junction is staff-only.

### Pieces by tier

| Piece | Position | Size (m) | Dock tier | Notes |
| --- | --- | --- | --- | --- |
| Wooden jetty | x −1.5 to 1.5, y −108 to −134 | 3 × 26 | I | 4 fishing spots, 2 per side, 8 m apart |
| Rod racks (2) and bait bin | Turning square | 2.5 × 2 each | I | Bait is sold at the Market stall |
| Boat mooring | T-head at the jetty end, x −8 to 8, y −138 to −134 | 16 × 4 | II | One rowing boat |
| Net trap | Floating ring at (14, −124), reached by a finger pier from the jetty | ring 5 across, pier 8.5 × 1.6 | II | Empty a trap; the trap capacity track sets its size |
| Smokehouse | Land east of the lane, x 8 to 16, y −102 to −94 | 8 × 8 | II | Fish only: smoked fish to the pantry |
| Fish market counter | Land west of the lane, x −18 to −7, y −102 to −95 | 11 × 7 | III | The counter where catches are sorted by rarity and iced for the kitchen. It sells nothing to outside buyers, because money still comes only from served food |
| Deep-water spot | End of the deep-water arm, x 8 to 22, y −138 to −135; spot at (23.5, −145) | arm 14 × 3 | III | Past the deep-water line; rarer catches |

### Tracks, products and tasks

- Upgrade tracks: Bite rate (fishing spots), Trap capacity (net trap) and Smokehouse speed. The track boards hang on the turning square wall.
- Products: fish and shellfish by rarity, and smoked fish. All go to the pantry and its cold room.
- Rare and up: rare bait and rods from combat drops, and a Mythic catch from an achievement.
- Personal Tips tasks: catch (2) on the jetty, empty a trap (2) at the net trap, smoke (2) at the smokehouse.
- New content: the Ricettario page “Sea”, seafood dishes, and the achievements “Old Man and the Sea” and “Full Net”.
- UE5: data layers DL\_Dock\_T1\_Jetty, DL\_Dock\_T2\_Boat and DL\_Dock\_T3\_Market, with a \_Wild pair showing a broken old pier before the section opens.

![Hand-drawn plan of the fishing dock with jetty, net trap, smokehouse and fish counter](img/la_09_fishing_dock.jpg)

Drawing 9. Fishing dock: jetty with fishing spots, mooring, net trap, smokehouse, fish market counter and deep-water spot, by dock tier.

## Goods flow

Every ingredient follows one path: grown or raised, processed if needed, stored in the pantry, then cooked and served. The level is laid out so each arrow below is one short walk.

*Diagram: Every ingredient passes through the pantry before it reaches a station (goods flow · field to plate)*

Raw crops, lemons, eggs, honey and foraged herbs go straight to the pantry. Wheat, olives and milk stop at the mill, press or dairy first. Only food served at a table earns bank money, so no arrow leaves the valley to a buyer.

## Tier-by-tier build-out

This table places every buy-pad from the tycoon doc’s section tiers. A section’s next tier opens when all pads in its current tier are bought and the team reaches the Reputation gate (one Reputation number, with the five rank names as the gates). Before a pad is available, its spot shows the unbought state listed in the last column, so players can see what is coming.

| Section | Tier | Pad | Where it stands | Unbought look |
| --- | --- | --- | --- | --- |
| Restaurant | I | 2 tables, counter (pass), menu board | Sala tables 1 and 2, pass window, sala north wall | — (start) |
| Restaurant | II | 4 more tables, music box, host stand | Sala tables 3 to 6, south-east corner, inside the front door | Bare floor with chalk marks |
| Restaurant | II | Nonna’s Bench (zone) | Piazzetta, under the vine pergola | Broken bench |
| Restaurant | III | Terrace (6 tables), waiter NPC, wine shelf | South of the sala; NPC spawns at the pass; shelf on the sala wall by the pass | Gravel patch, broken pergola, boarded terrace door |
| Restaurant | IV | Second dining room, string lights, Golden Guest bell | Sala Due north of the sala; over the piazzetta; beside the front door | Walled garden, bricked arch |
| Restaurant | IV | Bathhouse (zone) | Terme, north of the cortile | Dry stone basin |
| Restaurant | V | Rooftop garden, live accordion player, chef’s table | Kitchen wing roof and outside stair; terrace corner; Sala Due west bay | Bare roof, no stair |
| Kitchen | I | Stove, cutting board, sink | K01, K02, K03 (plus K04 pass) | — (start) |
| Kitchen | II | 2nd stove, wood oven, mortar | K05, K06, K07 | Tiled floor with a pad |
| Kitchen | III | Pasta station, heat lamp, dishwasher | K08, K09, K10 | As above |
| Kitchen | IV | 2nd oven, NPC chef, spice rack | K11, K13, K12 | As above |
| Kitchen | V | Copper pass, NPC sous-chef, legendary hearth | K14, K15, K16 (+ K17 dumbwaiter with the rooftop) | As above |
| Farm | I | 6 plots, watering can, Market stall | Orto di Casa; can hangs by the well; stall at the homestead corner | — (start) |
| Farm | II | Parcel 2 (+12), sprinkler, compost bin | South of the track; Parcel 2 headland; cortile south-west corner | Overgrown field, broken fence |
| Farm | III | Greenhouse, scarecrow, Farmhand NPC | North of the track; Parcel 2; spawns at the homestead | Glass frame with broken panes |
| Farm | III | Herb spiral (zone) | Between Parcels 2 and 3 | Pile of stones |
| Farm | IV | Parcel 3, irrigation channels, Rare soil bed | South of the track; track verge; inside the Orto | Overgrown field; dry ditch; empty stone frame |
| Farm | V | Orchard (lemon and olive), Legendary soil bed | West end of the track; inside the Orto | Wild old trees and scrub; empty brass frame |
| Animals | I | Chicken coop (4) | Coop by the lane | — (start) |
| Animals | II | Goat pen, feed trough | North of the stable track | Fallen fence, long grass |
| Animals | III | Cow barn, beehives | North of the track with paddock; wildflower meadow | Roofless barn ruin; empty hive stands |
| Animals | IV | Sheep pen, ducks and pond | South of the stable track | Fallen fence; dry hollow |
| Animals | V | Prize stall, grooming station | Show barn, south of the track | Roofless barn ruin |
| Storage | I | Pantry (20 slots) | Trattoria pantry | — (start) |
| Storage | II | Mill | Windmill on the knoll | Sail-less stone stump |
| Storage | III | Olive press, cellar shelves | Frantoio and Cantina in the cortile | Locked sheds |
| Storage | IV | Dairy (cheese) | Caseificio in the cortile | Locked shed |
| Storage | V | Cold room, auto-sorter | Behind the pantry; cortile south gate | Bare wall; empty frame |
| Armory | I to V | Racks, workbench, mastery bench, relic altar, Mythic forge, Blight Shrine | Armory shed and ruin (night quarter) | Shell only here; look per the combat plan |

The pasture is a pad at Animals II with its own 5-level track. The Training Post (Armory I) and the Staff Locker (Restaurant I) come pre-built at no bank cost, because players spend their own Essence and Tips there; Armory III and V add upgrades to the Training Post. The turkey run stays a placeholder at Animals IV. Two 3-tier mini-sections join the list: the Vineyard (Reputation 1,000 and Farm IV) and the Fishing dock (Reputation 2,500 and Kitchen III); see their sections. The Tier I starter set is listed under Resolved questions.

### Dish-to-building check

Each starter dish from GDD 03 needs specific buildings. Under the tycoon doc’s tier lists as written, most of the starter menu cannot be cooked at Tier I. The table shows the tiers as the tycoon doc writes them. The Tier I starter set (see Resolved questions) moves the Herb omelette to Tier I.

| Dish | GDD 03 unlock | Needs (beyond Tier I) | Earliest tier as written |
| --- | --- | --- | --- |
| Tomato soup | Start | nothing extra | I |
| Herb omelette | Start | Butter: cow barn (Animals III) and dairy (Storage IV) | IV |
| Bruschetta | Start | Flour: mill (Storage II); olive oil: olives (Orchard, Farm V) and press (Storage III); wood oven (Kitchen II) | V |
| Caprese salad | Start | Mozzarella: cow barn (III) and dairy (IV); olive oil (Farm V) | V |
| Pesto spaghetti | Restaurant 2 | Pecorino: sheep (Animals IV) and dairy (IV); olive oil (Farm V); mortar (Kitchen II) | V |
| Pizza margherita | Restaurant 2 | Flour (II), mozzarella (IV), wood oven (Kitchen II) | IV |
| Mushroom risotto | Restaurant 3 | Mushrooms (forage, any time), rice (Farm level), butter and pecorino (IV) | IV |
| Lemon tart | Restaurant 3 | Lemons (Orchard, Farm V), butter (IV), honey (Animals III), oven (II) | V |

The layout already reserves a spot for every building on this list. The starter set’s hand press and butter churn go in the pantry corner, and its two old trees stand in the cortile.

## Soft Ink rules for buildings

All buildings follow the Soft Ink style guide: real-world proportions with rounded edges, rich painted materials, and a thin warm-brown ink line (#3A2418). This section turns that guide into rules per building, so every blockout can be dressed without a new art decision.

### One village, one kit

Every building is made from one modular kit, so the valley reads as one place:

- **Walls:** rough plaster (#F3D6A6) over stone, with exposed stone quoins at corners and a 45 cm stone plinth. Plaster has soft colour drift, no sharp cracks.
- **Roofs:** terracotta tiles (#C0633D) at 22° with a 60 cm eave. Ridge and eave tiles are a touch darker.
- **Timber:** chestnut (#75412B) for beams, pergolas, fences and posts. Honey oak (#B57140) for tables, counters and doors that are not painted.
- **Paint:** bottle green (#1F5E58) for shutters, doors and the stove; sage (#518476) for secondary sheds and cabinets.
- **Metal:** antique brass (#E0A556) for signs, lamps, hinges and buy-pad rims; copper (#C8703A) only in the kitchen.
- **Accents:** deep red (#AA3931) for checked cloths and awnings; lemon (#FBB320) for flowers and the few UI-like highlights.

### Building identity

| Building | Main look | Accent | Wear |
| --- | --- | --- | --- |
| Trattoria sala block | Plaster, terracotta hip roof, green shutters, arched door | Brass lettering, red geraniums on the balcony | Worn door step, sun-faded shutters |
| Kitchen wing | Plaster, flat roof with parapet, big chimney | Copper pans visible through the window | Soot above the oven vent |
| Terrace | Stone tiles, chestnut pergola with vines | Lemon pots on the wall | Fallen leaves, chair scuffs |
| Sala Due | Plaster, lower pitched roof, arched windows | Fireplace glow | Lightly smoked fireplace hood |
| Cortile buildings | Stone with less plaster, sage doors | Barrels, sacks, crates | Flour dust, damp near the well |
| Windmill | Whitewashed stone tower, chestnut cap, canvas sails | Brass weather vane | Wind-worn whitewash |
| Homestead | Plaster, terracotta, green shutters, pergola | Market awning in red and ivory | Muddy boots by the door |
| Barns and pens | Stone base, timber upper, terracotta roof | Painted animal signs | Straw, dirt at fence bases |
| Greenhouse | Green-painted iron frame, glass | Seed trays | Fogged panes in the morning |

### Where the ink line goes

- On every building silhouette, roofline, door and window frame, and on creases over about 55°.
- Not on plaster drift, roof tile rows or stone joints inside a surface. Those stay painted, so walls do not look like comic panels.
- Interactable fixtures (stations, pens’ collection points, buy-pads, the Market counter) get the thicker highlight line on focus, as the style guide sets. This is why every interactable in this plan stands free of walls by at least a few centimetres: the line must read against the background.

### Light by area and time

| Area | Morning prep (frozen clock) | Day service | Evening service |
| --- | --- | --- | --- |
| Lane and trattoria front (faces east) | Low pale-gold sun straight onto the front, long blue shadows: the hero shot | High warm white, short shadows | Facade in shade; lanterns, string lights and windows glow |
| Terrace (faces south) | Side light through the pergola | Dappled vine shadows on the tables | Low orange sun from the west, sky plum over the sea |
| Kitchen | Window light from the cortile plus warm pendants; fixed exposure, food is the brightest thing | Same | Same, pendants dominate |
| Cortile and farm | Dew, long shadows across the beds | Bright, readable crops | Warm rim light, cart lanterns |
| Night quarter | Quiet silhouette | Quiet silhouette | Violet portal glow (combat look) |

The trattoria front faces east so the morning prep scene, which players see every day while the clock is frozen, is always front-lit. The look-development renders showed that a sun more than about 40° off the facade’s facing direction leaves it backlit, so hero views are the east front in the morning and the terrace by day.

## UE5 level setup

The valley is one World Partition map with no loading inside it. Everything that is bought later is already placed in the map and switched on by the tycoon save, so the map never changes shape at runtime.

### Map and streaming

- **Map:** `L_Valley`, World Partition, about 300 × 270 m of playable land plus hills and sea as scenery.
- **Grid:** cell size 64 m, loading range about 200 m. On PC the whole core (trattoria to pasture) stays loaded; streaming mainly unloads the far hills, sea and orchard detail.
- **HLOD:** one HLOD layer for hills, cliffs and tree belts; one for the sea and coast. Buildings use their own LODs.
- **Arenas:** separate maps (`L_Arena_Cellar` and later ones), reached by server travel from the arena gate, as in GDD 01.
- **Coordinates:** the plan origin (0, 0) is world (0, 0, 0). Plan x → UE X, plan north → UE −Y, 1 m = 100 uu.

### Tiers and runtime data layers

- **Big pieces** (terrace, Sala Due, rooftop garden, cold room, each parcel, each pen, each cortile building, the mill, the orchard) live in their own runtime data layer, for example `DL_Rest_T3_Terrace` or `DL_Farm_T2_Parcel2`. Each also has a paired unbought layer with the ruin or overgrowth (`DL_Farm_T2_Parcel2_Wild`).
- **Small pieces** (tables, stations, bench, bell, sprinkler) are actors placed at their slot and hidden until bought; the buy-pad shows the ghost mesh.
- The server sets every data layer from the tycoon save (`PestPesto_Tycoon`) at load, and flips it at the end of the buy animation. Data layer state replicates to clients, so late joiners see the same valley.
- This generalises the pattern `BP_FieldSection` already uses (`WildActors` and `OwnedActors`).

### Slots and data

- Add one data table, `DT_LevelSlots`: slot id (for example `REST_T2_TABLE3`, `KIT_K06`, `FARM_PARCEL3`), section, tier, world transform, and the `DT_TycoonPads` row that uses it. Pads read their position from this table, so design can move a pad without touching code.
- Kitchen slots K01 to K17 and tables 1 to 20 keep their numbers in the slot ids, matching this doc and the table number plaques in the game.
- Tables, stations and the pass are `APestSpot` actors placed by `setup_restaurant.py`. It reads the tables from the dining tables in the sala, and tables that aren’t owned yet stay hidden.

### Navigation

- Navmesh with dynamic generation limited to modifiers. Each data layer carries its own nav modifier volumes, so buying the terrace adds walkable area for guests.
- Two nav areas: `NavArea_Guest` (lane, piazzetta, dining rooms, terrace, rooftop) and `NavArea_Staff` (kitchen, pantry, office, cortile, farm, yards). Guests path only on guest areas; NPC staff path on both; animals path only on the yard, track and pasture.
- Guest spawn is at the Fermata, never inside a building, so a full restaurant just makes a visible queue in the piazzetta.

### Folders and naming

| Thing | Rule | Example |
| --- | --- | --- |
| Folders | `Content/Valley/<Zone>/` | `Content/Valley/Trattoria/`, `Content/Valley/Cortile/` |
| Building shells | Packed level instances | `LI_Trattoria_Shell`, `LI_Frantoio`, `LI_CowBarn` |
| Kit meshes | `SM_Arch_<Part>_<Size>` | `SM_Arch_WallPlaster_200`, `SM_Arch_RoofTerracotta_Eave` |
| Data layers | `DL_<Section>_T<n>_<Piece>` | `DL_Animals_T4_DuckPond` |
| Slot actors | Slot id from `DT_LevelSlots` | `KIT_K16`, `REST_T5_ROOF_TABLE18` |
| Exposure volumes | `PPV_Exposure_<Area>` | `PPV_Exposure_Kitchen` |

### Lighting setup

Follow the style guide: Lumen, virtual shadow maps, Sky Atmosphere driven by the game clock, and fixed exposure per area instead of eye adaptation. In this layout that means three exposure areas: outdoors, the kitchen and storage interiors (kitchen, pantry, cortile sheds), and the dining rooms. Interiors keep real windows on the cortile and terrace sides so Lumen has daylight to bounce.

## Migration and build order

The current FarmValley map already has the right pieces: a lane, fields along a track, Trattoria L1, a farmhouse, pens, a well, an olive grove, cypresses, dry-stone walls and the sea. Most of the work is moving them into this plan, not making new things.

### What changes from FarmValley

| Today (Unreal/FARMING.md) | In this plan |
| --- | --- |
| Regular map, not World Partition | `L_Valley` as a World Partition map (FARMING.md already notes this step) |
| 6 fields of 16 plots on both sides of a narrow lane, prices 100 to 800 | Orto (6 plots) plus 12-plot parcels on the south side of a 4 m farm track; the field-buy logic in `BP_FieldSection` stays |
| Trattoria L1 north-west of the fields, door facing the road | Trattoria at the centre facing east onto the lane; Trattoria L1’s porch, east expansion and rear pantry pieces map to the terrace, Sala Due and pantry |
| 4 pens south of the fields, all available from the start | Pens east of the lane along the stable track, opened by Animals tiers |
| Arena Gate west of the pens by the farmhouse yard | Arena gate in the north-east ruin, reached by the cantina path |
| Serving pass in the middle of the dining room | Pass window in the kitchen wall (K04) |
| Terrain is one mesh, not a Landscape | Keep the single mesh for now; switch to a Landscape only if the hills need sculpting at this size |

### Build order

1. **Layout test:** roads, piazzetta, trattoria shell, kitchen slots K01 to K17, cortile wall, Orto and one parcel, at the sizes in this doc. Plain shapes are for this private test only and never the visible result ([visual quality bar](VisualQuality.md)). Walk every route with 1 and 4 players and time it against the walking-time table.
2. **Slots and data:** `DT_LevelSlots`, data layers for Parcel 2 and the terrace, and buy-pads reading their position from the slot table.
3. **Guest flow:** Fermata spawn, piazzetta queue, guest and staff nav areas, table plaques 1 to 6.
4. **Farm and water:** parcel module with tap, crate and gate; the well; the hose test on one parcel.
5. **Animal yard:** coop and goat pen first, then the pasture gate and herding route.
6. **Remaining tiers:** Sala Due, rooftop and stair, cortile buildings, mill, greenhouse, orchard, show barn.
7. **Soft Ink pass:** after the style guide’s vertical slice is signed off, dress the blockout with the kit, starting with the trattoria front and the terrace (the hero views).
8. **Night quarter shell:** ruin, gate slot and armory shed, handed to the combat art plan for its look.
9. Vineyard and fishing dock: block out each as its own level instance once the core loop is proven. Both are self-contained and can be built by a separate team.

## Resolved questions

These came from places where the source docs disagreed. The answers were decided on 18 Dec 2026, and the sections above already follow them. Two items still wait on the tycoon doc.

1. **Starter menu: decided.** Keep the tycoon tiers and add a Tier I starter set. One old olive tree and one old lemon tree stand in the cortile, and the cow barn opens at Animals I with 1 cow. A hand olive press and a butter churn stand in the pantry corner, and players work them by hand (slow). The Frantoio (Storage III) and the dairy (Storage IV) stay as later speed and volume upgrades. With the set, Tomato soup and Herb omelette can be cooked at Tier I. Bruschetta still needs the mill (Storage II) and the wood oven (Kitchen II), and Caprese still needs mozzarella from the dairy (Storage IV), so the tycoon doc’s tiers decide when those two open.
2. **Tier gates: decided.** One number, Reputation, gates every section tier, using the five rank names (Roadside Kitchen to Valley Legend). Stars are not a gate. Exact values go to the balancing pass.
3. **Starting tables: decided.** The tycoon doc is the primary source for every count: tables, plots, animals and other pads. So the trattoria starts with 2 tables and gets 4 more at Restaurant II. Where GDD 03 or another doc gives a different count, the tycoon doc wins.
4. **Turkey: decided, it is in the game.** It gets a turkey run with a roost south of the show barn (x 50 to 66, y −40 to −29.5; Drawings 1 and 6). Its tier is a placeholder (Animals IV) until the tycoon doc lists it. Legendary animals will need a separate home later. Land south of the pasture is reserved for it (x 72 to 116, y −90 to −50), but it is not designed yet.
5. **Hose or watering can: decided, both.** The watering can hangs by the well and serves the Orto and quick top-ups. Every parcel has a tap with a hose reel for the beds (see The farm).
6. **Vineyard and fishing dock: decided.** Both are 3-tier mini-sections from the tycoon doc, designed in their own sections above (Drawings 8 and 9).
7. **Pasture and Training Post: decided.** The pasture is a pad at Animals II, bought beside the goat pen, with a 5-level track (+1 grazing capacity per level, 10% slower happiness loss while grazing); cows use it from Animals III. The Training Post comes pre-built at Armory I with no bank cost, and so does the Staff Locker at Restaurant I. Armory III adds the mastery bench and the Triple Shot jump to the Training Post, and Armory V adds the Mythic forge.

Every question is now answered. Only the turkey run’s tier is still a placeholder until the tycoon doc lists it.

## Sources

- [Farm & Feast study: restaurant and farming design](https://claude.ai/artifact/Be4Txk9Xm7jcckVXKDVHGZ), with decisions of 18 Dec 2026
- [Tycoon upgrades, unlocks and power-ups](https://claude.ai/artifact/2GrzQEAHAou7dSZTRCfvaL), with decisions of 18 Dec 2026
- [Visual identity options](https://claude.ai/artifact/3DwNfkcrriC53eL3EGzJa2) (direction C, Soft Ink, chosen)
- [Soft Ink style guide](https://claude.ai/artifact/DsDqgZee455R8zs2SUhM6t)
- [GDD overview](https://github.com/Ferid2003/PEST-PESTO/blob/main/Docs/GDD.md) and pages [01 World and co-op](https://github.com/Ferid2003/PEST-PESTO/blob/main/Docs/GDD/01_World_and_Coop.md), [02 Farm and animals](https://github.com/Ferid2003/PEST-PESTO/blob/main/Docs/GDD/02_Farm_and_Animals.md), [03 Kitchen and restaurant](https://github.com/Ferid2003/PEST-PESTO/blob/main/Docs/GDD/03_Kitchen_and_Restaurant.md)
- [Unreal/FARMING.md](https://github.com/Ferid2003/PEST-PESTO/blob/main/Unreal/FARMING.md), the current FarmValley build
- Drawings: PNG files and the Python sources that drew them are in the project folder `level-architecture/`
