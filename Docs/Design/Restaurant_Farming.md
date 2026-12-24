# Restaurant and farming design (adapted from the Farm & Feast study)

> **Status:** Current target. Only the Pest & Pesto design parts of the study are copied here; the Farm & Feast research itself stays in the Claude Doc · **Synced from:** [Claude Doc](https://claude.ai/artifact/Be4Txk9Xm7jcckVXKDVHGZ) on 2026-12-20  
> This is the **target design**. What is built today is in [`Docs/Systems/`](../Systems/). Where they differ, Systems describes the game as it runs now; this file describes where it is heading.
> This file is the repo copy. If you change the design, edit this file in a PR and log the change in [`Docs/DECISIONS.md`](../DECISIONS.md).

## Summary

Farm & Feast works because every farm action feeds a specific dish on tonight’s menu, and every service problem has a cheap recovery tool. Pest & Pesto should copy that structure: a closed morning for farming, a planned menu that sets how many portions you can sell, a tactile hands-on service, and a single unspent progression number (Hype) that gates unlocks while cash pays for them.

The five ideas worth taking, in priority order:

1. **Two currencies with different jobs.** Cash is spent; Hype is earned and never spent. Hype opens a tier, cash buys the item inside it. This stops players from buying everything at once and gives a clear sense of rank.
2. **Menu planning before opening.** The team picks 3 to 6 dishes, and the menu board shows how many portions the pantry can make. Farming becomes “grow for tonight’s menu”, not “grow everything”.
3. **Service as small physical jobs.** Seat, take order, match ticket number to table, carry drinks on a tray, run the payment terminal, clear plates, mop spills. In first person these become the restaurant’s moment-to-moment gameplay.
4. **Recovery tools instead of hard fails.** Coffee freezes a guest’s patience; dessert raises a rating after a mistake. Both cost money and earn nothing, so they are a trade-off, not a fix.
5. **Production chains on the farm.** Wheat to bale to windmill to flour to bread, pasta or pizza maker. Each chain is a reason to walk across the farm and a reason for a co-op player to own a job.

## Pest & Pesto restaurant design, adapted from Farm & Feast

> Cooking, service, patience and ratings are now designed in detail in [Kitchen_Service](Kitchen_Service.md). Where this section says something else, that page wins. NPC staff, supply contracts and decoration below are still the plan for later.

Pest & Pesto should keep its current rule that players can cook, and add Farm & Feast’s front-of-house chain on top. With 1 to 4 players, each task in the chain becomes a job someone can own, and NPC staff fill whatever jobs nobody takes.

### Stations and jobs in the trattoria

| Job (soft role) | Physical place | First-person interaction | From Farm & Feast |
| --- | --- | --- | --- |
| Host | Door podium + seating plan | Greet party (bubble over leader), walk them to a table; table glows if clean and free | Seat guest |
| Waiter: order | Table | Look at guest, open order card (diegetic notepad in hand); tick dish, extras, drink; tear off ticket | Take Order panel |
| Waiter: ticket | Ticket rail at the pass | Clip ticket on rail; it gets a number matching the table’s number plaque | Order Station + numbered tickets |
| Chef | Board, mortar, stove, oven, dairy, plating | Existing GDD 03 station minigames | NPC chefs (we keep players cooking) |
| Runner | Pass → table | Carry plates in hands (1 at start, upgrade to 2 then a tray of 4) | Multi-plate carry upgrade |
| Bartender | Drinks fridge / wine barrel / espresso machine | Grab bottle or glass and place it into a tray slot (FP version of the flick) | Fridge spinner + tray of 3 |
| Cashier | Handheld card terminal | Walk to table, look at receipt total, type it on a 3D keypad held in hand | Check Please |
| Busser | Tables, sink, mop closet | Pick up stacked plates; mop spills with a held mop (hold + sweep) | Clear plates, mop |

Solo players can do all of it because the clock is forgiving at level 1 and NPC staff are cheap early (see hiring below).

### Prep phase: pantry and menu board

- **Menu chalkboard** by the kitchen door. Any player can pin 3 to 6 unlocked dishes. Each slot shows an **Available Count** computed live from the shared pantry, plus which station it needs. This is the most important single feature to copy: it turns the pantry into a plan.
- **Recipe book** (already concept art) shows each dish’s ingredients, station steps, price and the Reputation needed if locked.
- **Self-supplied at the start, contracts later.** Unlike Farm & Feast, nothing can be bought early on: every ingredient comes from the team’s own farm, animals and processing machines. At a high Reputation tier, paid \*\*supply contracts\*\* with neighbouring farms or a village cooperative unlock. Each contract delivers a chosen ingredient daily for a recurring fee, priced above the cost of growing it, so it buys time rather than saving money. Pantry basics (salt, water, yeast, sugar) stay free, as in GDD 03. Surplus crops go to a compost bin later, which returns fertilizer.

### Service flow in first person

1. Party arrives → bubble over leader. Host seats them, or they auto-seat after 15 s if a clean table is free (keeps the GDD rule).
2. Guests read menu (5 s) → **orange** bubble. A player takes the order on the notepad.
3. Ticket clipped on the rail → guest shows **blue** bubble and a patience ring.
4. Kitchen cooks. Dish goes to the pass with a ticket flag showing table number.
5. Runner delivers. Wrong table → guest refuses, plate goes back to the pass (no auto-remake: in co-op, the human fix is more fun).
6. **Green** bubble while eating. Optional dessert or coffee moment.
7. Guest raises hand → cashier runs the terminal. Tip depends on remaining patience and table rating.
8. Table dirty → busser clears; occasional spill must be mopped before reseating.

### Patience, recovery and rating

| Tool | Effect | Cost | Unlock |
| --- | --- | --- | --- |
| Espresso | Freezes one guest’s patience for 60 s | Coffee beans from a farm crop (later unlock); no sale | Reputation tier 2 |
| Dessert cart | Served before the bill, raises that guest’s rating one step | Uses a dessert portion; no sale | Reputation tier 3 (pairs with Lemon tart) |
| Bread basket | Slows patience drain for the whole table by 30% | Bread from the farm chain | Reputation tier 1 (cheap early tool) |
| Free wine (vineyard later) | Instantly refills patience to 50% | Wine bottle; no sale | Vineyard unlock |

Rating per guest (1 to 5) comes from: speed (patience left), correct dish, dish freshness (existing cooled rule), table clean, bill handled. The restaurant’s star rating is a rolling average, as in GDD 03. Serving before the patience ring appears gives a small “Perfect” bonus to Reputation, like Farm & Feast’s rank points.

### NPC staff

Copy Farm & Feast’s model: staff are free to hire but gated by Reputation, paid a daily salary at the end-of-day report, and levelled with bank money. Each hire takes one job in the chain above (Waiter, Runner, Busser, Bartender, Cashier, Chef, Farmhand, Rancher). An NPC never locks a player out: any player can step in and use a station or plot the NPC is working. Players can assign the job from a staff board in the office, which answers Farm & Feast players’ most common request (customizable waiter tasks). With a full 4-player team, staff stay optional; their wages are the trade-off.

### Decoration and layout

A build mode in the dining room and terrace: place tables, chairs, tablecloths, plants, lights and wall art, with preview and 90% resale. Decor raises a **Comfort** score that adds patience (ties into the GDD’s Comfort upgrade track). Table count is limited by the Dining room upgrade level, so decor shapes the room and upgrades set its capacity.

## Pest & Pesto farming design, adapted from Farm & Feast

> Growing crops is now designed in [Farming](Farming.md), which wins where the two differ (tools, watering, quality, compost). This section still holds for the hose, carrying, production chains, animals and foraging.

The farm should be a set of tactile tool minigames and walkable production chains, each ending at the pantry. The GDD’s plots, timers and animal rules stay; what changes is how the work feels in the hands and how chains connect.

### Tools as first-person minigames

| Tool | Interaction | Upgrade path |
| --- | --- | --- |
| Hoe | Swing on a plot; 2 swings to till, overgrown plots need 4 | Wider swing tills 1x3 |
| Seed pouch | Look at a tilled plot and click; hold to plant a row | Seed drill plants a 3-plot row |
| **Garden hose** | Physical cable from a tap or tank. It drags behind you, catches on posts, trees and fences, and you walk back to free it. Spray arc shows where water lands. | Longer hose, wider nozzle, then sprinklers (automation) |
| Hand pump | Fills the water tank. Timing bar: hold while the needle is in the band. A co-op partner can pump while you water. | Electric pump removes the minigame |
| Sickle / hands | Harvest ripe plots; crops pop into a basket you carry | Bigger basket, then Carry Cart |
| Shovel | Clear withered or Blighted plots | — |
| Fishing rod | Charge, cast, watch bobber, reel while easing off tension (later, coastal dock) | Range, line strength, baits |

The hose is the feature to get right first. It is cheap to prototype with UE’s Cable Component plus collision, and it is the thing Farm & Feast players remember. In co-op it also creates funny moments (tangling a partner’s hose).

### Carrying and logistics

Farm & Feast makes moving goods part of the game: backpack, crates, bales, flour sacks, Market boxes, and later a Carry Cart. Pest & Pesto should do the same:

- Harvest goes into a **basket** held in both hands (cannot use tools while carrying). Drop it in the pantry or a farm crate.
- **Bales and sacks** are physical items carried one at a time; the Runner role exists for this.
- **Carry Cart** (upgrade) holds 6 baskets or sacks and can be pushed by one player or two at once.
- Farm crates near the fields are linked to the pantry once the “Pantry chute” upgrade is bought, removing the walk.

### Production chains

Keep the GDD buildings and add Farm & Feast’s carry steps between them:

| Chain | Steps | Output used in |
| --- | --- | --- |
| Flour | Wheat → cut into sheaf → carry to Mill → flour sack | Bread, pasta, pizza, tart |
| Pasta | Flour sack + egg → Pasta machine (placed in kitchen) → fresh pasta crate | Pesto spaghetti |
| Pizza dough | Flour sack + yeast → Dough mixer → dough balls | Pizza margherita |
| Olive oil | Olives → basket → Olive press → oil bottle | Bruschetta, Caprese, pesto |
| Dairy | Milk pail → Dairy station → butter, mozzarella, pecorino, ricotta | Many dishes |
| Honey | Hive frame → Extractor → honey jar + beeswax | Tart; candles (decor) |

Each machine has 2 upgrade steps of +20% speed (Farm & Feast v0.3.0), queues jobs, and outputs into its own crate.

### Animals

Keep the GDD rule: animals are never killed. Borrow Farm & Feast’s structure for the rest:

- Pens are built first (Coop, Goat pen, Barn, Sheep fold, Duck pond, Hive), each gated by Reputation, then animals are bought into them.
- **Feed sacks** (milled from our own wheat and corn) go into a trough. Hunger and happiness work as in GDD 02; a happy animal gives one bonus product.
- **Pasture time:** open the gate and animals walk out to graze for a while, raising happiness. In co-op, herding them back is a light chase job.
- **Rancher** NPC automates feeding and pasture once hired.

### Foraging and fishing

- **Foraging spots** around the valley edge respawn each morning: wild basil, mushrooms, rosemary, wild fennel. They give early ingredients before the farm is big. Mushrooms solve the risotto unlock before the mushroom crop exists.
- **Fishing** at a coastal dock area (a new valley parcel) unlocks seafood dishes later. It is a good solo or waiting-for-friends activity. Keep it out of v0.1.

## Pest & Pesto daily loop and progression

The recommended day replaces the GDD’s timed 06:00–10:00 morning with Farm & Feast’s paused prep phase, then keeps the timed service and the Blight night. Progression adds a never-spent **Reputation** total (our Hype) that gates unlocks, while the team bank pays for them.

### The day

| Phase | Clock | What happens | Change from GDD |
| --- | --- | --- | --- |
| Prep | Frozen at 09:00 | Farm, forage, run machines, feed animals, pin menu. Crop and animal timers run in real time even though the clock is frozen. | Was a timed 4-hour morning |
| Open vote | — | Any player flips the OPEN sign; others get 10 s to object, or all players hold interact on the sign (host setting) | New |
| Service | 10:00–20:00, live | Guests arrive by rating; jobs from the restaurant section | Same |
| Last orders | 19:30 | No new parties; seated guests finish | New, from F&F close rule |
| Report | 20:00 | Sales, tips, salaries, broken plates, net result, Reputation gained, guest reviews, Blight warning | Adds expenses and Reputation |
| Night | 22:00–06:00 | Blight portal, arena (GDD 05) or sleep | Same |

Why freeze the clock: in co-op, a frozen prep phase lets late joiners and slower players catch up, and removes the stress Farm & Feast’s demo players complained about. Real-time crop timers still reward planting early. One risk: a team could idle forever in prep. A soft cap (the sun visibly moves after 15 real minutes and guests start queuing outside) solves it without a hard timer.

### Reputation (our Hype)

- Earned from served guests (more for 4-5 star reviews), Perfect serves, clean restaurant at close, daily objectives, and new dishes served for the first time.
- Lost from walkouts and burnt dishes served.
- Never spent. Shown as a big number with a laurel icon on the office board and the HUD during service.
- Rank names give identity: Roadside Kitchen → Osteria → Trattoria → Ristorante → Valley Legend.

| Tier | Reputation | Unlock examples (prices still in bank coins) |
| --- | --- | --- |
| 1 Roadside Kitchen | 0 | Starter 4 dishes, 1 parcel, 3 chickens and 1 cow, first NPC waiter slot, bread basket |
| 2 Osteria | 500 | Pesto spaghetti, pizza, espresso machine, goat pen, second parcel, NPC chef |
| 3 Trattoria | 1,500 | Risotto, lemon tart, dessert cart, sheep fold, beehives, terrace, Carry Cart |
| 4 Ristorante | 4,000 | Vineyard, wine, olive grove expansion, Rancher, second dining room |
| 5 Valley Legend | 10,000 | Coastal dock and fishing, seafood, legendary dish slots |

The upgrade tracks themselves (levels, costs, rarities, power-ups) are being designed in the separate Anime Girl Tycoon study. Reputation is the gate those tracks should read from, so the two docs fit together.

### Objectives and onboarding

Copy Farm & Feast’s one-system-a-day onboarding through an **order board** in the office:

1. Day 1: plant 10 tomatoes, serve 5 Tomato soups.
2. Day 2: collect eggs and milk; make mozzarella; put Caprese on the menu.
3. Day 3: use the mill; bake bruschetta.
4. Day 4: hire your first NPC waiter or reach 4 stars.
5. Day 5: espresso machine and patience recovery.
6. Day 6: first night fight tutorial in the Cellar arena.

After onboarding, the board offers 3 daily objectives (serve 3 pizzas, no walkouts, harvest 30 basil) paying Reputation and small bank bonuses.

### Combat tie-in

Farm & Feast has no combat, so this is ours alone. Keep GDD rules: combat pays Blight Essence and legendaries, never coins. Two links make the halves feel like one game:

- **Blight on the menu:** skipping the night infects plots and makes some animals sick, so the next day’s Available Count on the menu board visibly drops. The menu board becomes the place the team sees the cost of skipping.
- **Legendary ingredients** from the arena show up as menu specials with a gold frame, worth more Reputation the first time served.

## Gap analysis and roadmap

The current FarmValley build already has the skeleton Farm & Feast is built on: shared bank, buyable fields, colored order bubbles, cook stations, recipe book, upgrade tracks and a power-up shop. What it lacks is the in-between physical work (tickets, trays, payment, cleaning, carrying) and the planning layer (menu board, Reputation gates, end-of-day report).

### Current build compared with this design

| System | In the build today (Unreal/FARMING.md) | Needed from this doc | Size |
| --- | --- | --- | --- |
| Day structure | BP\_DayNight, always-running clock | Frozen prep phase, Open sign vote, last orders, report screen | M |
| Menu | All recipes always orderable | Menu chalkboard, 3 to 6 pinned dishes, Available Count from pantry | M |
| Pantry | Per-player inventory only | Shared pantry container that stations and menu read | M |
| Ordering | Press E on guest | Notepad order card, numbered tickets, ticket rail, table number plaques | M |
| Serving | Serve dish from anywhere in inventory | Carry plates in hands, tray upgrade, wrong-table refusal | M |
| Payment | Auto-pay on finish | Card terminal minigame, tip from patience and rating | S |
| Cleaning | None | Dirty plates block tables, sink, mop spills | M |
| Patience recovery | None | Bread basket, espresso, dessert cart | S |
| Rating | Per-customer coins only | Per-guest 1–5 rating, restaurant star average, Perfect serves | S |
| Reputation | None | Never-spent total, 5 tiers, gates on recipes, staff, pens, areas | M |
| NPC staff | Upgrade track only | Hire by tier, daily salary, assign job on staff board | L |
| Watering | None | Physical hose (Cable Component), tank, pump minigame, sprinklers | M |
| Carrying | Inventory only | Baskets, sacks, bales, Carry Cart | M |
| Production chains | Not built | Mill, olive press, dairy, pasta machine as placeable machines with crates | L |
| Animals | BP\_AnimalPen | Pen build, feed sacks, pasture gate, happiness bonus, Rancher | M |
| Decoration | None | Build mode, preview, 90% resale, Comfort score | L |
| Objectives | None | Order board with onboarding days and 3 dailies | S |

### Suggested build order

1. **Menu board + shared pantry + Available Count.** Smallest change that makes farming feel planned.
2. **Prep phase, Open sign, last orders and the end-of-day report.** Gives the day its shape.
3. **Tickets, carried plates and payment terminal.** Makes service feel like Farm & Feast in first person.
4. **Reputation total and tier gates**, wired into the tycoon upgrade system from the other study.
5. **Hose, tank and pump**, then sprinklers as the upgrade.
6. **Cleaning, patience recovery tools, per-guest rating.**
7. **Production chains with carried goods** (mill first, because flour feeds 4 dishes).
8. **NPC staff with job assignment.**
9. **Animal pens rework, foraging, objectives board.**
10. **Decoration mode**, then fishing and the coastal dock.

### Decisions (18 Dec 2026)

- **The clock freezes during prep.** Service runs on the live clock once the Open sign is flipped.
- **Players always cook at the stations.** A paid NPC chef can be hired later to cook requested dishes, but any player can use any station at any time, NPC or not.
- **Farming is mandatory.** At the start there is no supplier or market: every ingredient comes from the team’s own farm, animals and processing. Later, paid supply contracts with outside farms or organizations can take over chosen ingredients, so a team can focus on the parts of the game it likes. A compost bin for unwanted crops comes later. A paid NPC farmhand can be hired later, but players can always farm themselves. Meat could come from such a contract later; the early menu stays meat-free.
- **The progression total is called Reputation.** It is clearer to every player than an Italian word (“Fama” means fame), and it fits restaurant stars and reviews. Italian flavor goes into the tier names instead.
- **No solo-only pauses for now.** The game is built for co-op. A pause during ordering and payment for solo play is a low-priority backlog item.

## Sources

Official: [Farm & Feast on Steam](https://store.steampowered.com/app/4521650) · [Steam Community hub and patch-note headlines (v0.2.2, v0.2.3, v0.3.0)](https://steamcommunity.com/app/4521650) · [v0.3.0 major update post](https://store.steampowered.com/news/app/4521650/view/693154271938480716) · [Steam reviews](https://steamcommunity.com/app/4521650/reviews/?browsefilter=toprated)

Community guides (numbers unverified): [9Puz beginner guide](https://9puz.com/7714-farm-feast-beginner-guide/) · [farmandfeast.wiki: fishing, foraging and animals](https://farmandfeast.wiki/guides/fishing-foraging-animals-guide/) · [farmandfeast.wiki: chefs and waiters](https://farmandfeast.wiki/guides/chefs-waiters/) · [farmandfeast.wiki: ingredients](https://farmandfeast.wiki/ingredients/) · [farmfeast.wiki: farming](https://farmfeast.wiki/guides/farming/) · [farmfeast.wiki: mini-games](https://farmfeast.wiki/guides/minigames/) · [farmfeastgame.wiki: recipes and menu](https://farmfeastgame.wiki/kitchen/recipes-and-menu/) · [farmfeastgame.wiki: Hype](https://farmfeastgame.wiki/progression/hype-and-unlocks/) · [farmfeast.org walkthrough](https://farmfeast.org/guide/)

Previews: [Critpick preview](https://critpick.me/blog/farm-and-feast/) · [Voidge demo article](https://voidge.com/blog/farm-and-feast-demo-cozy-farm-to-table-restaurant/)

Pest & Pesto: Docs/GDD.md and Docs/GDD/01–07, Unreal/FARMING.md in the repo (main, 18 Dec 2026).
