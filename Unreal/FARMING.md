# Farming prototype (test build)

A rough, playable farming loop for experimenting. This isn't final quality.

## Play it
1. Open the map **Content/Farm/Maps/FarmTest**.
2. Press **Play**. You spawn as a first-person farmer.

| Key | Action |
| --- | --- |
| W A S D, mouse | Move and look |
| Space | Jump |
| E or left click | Plant the seeds in your selected hotbar slot, or harvest a ripe crop |
| 1 to 9, Q / R or mouse wheel | Select a hotbar slot |
| Tab or I | Open or close the inventory. Click a slot to pick up a stack, click another slot to drop, merge or swap it |
| V | Switch between first and third person |

You start with 8 seeds of each crop in the hotbar. Planting uses one seed. Harvesting puts the produce in your inventory plus 1 or 2 seeds back.

## What's in the level
- **18 soil plots** in 3 rows. The back row starts ripe (one of each crop), so you can test harvesting right away.
- **Showcase strip** (right side, 6 × 4 plots): every crop at growth stages 1 to 4, frozen, for visual comparison.

## How it works
- `BP_FarmPlot`: soil plot. `Stage` 0 means empty, 1 to 3 means growing, 4 means ripe. Each stage swaps in the repo's `SM_Farm_<Crop>_Stage0N` mesh with a small "pop" scale animation. Growth time per stage is **`SecondsPerStage` (default 5 s)** and can be edited per plot. Tomato shows its stake from stage 3 and regrows to stage 3 after picking (per ASSET_LIST.md). The other crops reset to empty.
- Crop data lives in the plot's arrays (`CropNames`, `StageMeshes` 4 per crop, `HarvestMeshes`, `UsesStake`, `RegrowStage`). To add a crop, import its 5 FBX files and append to those arrays (plus `CropNames` on `BP_Farmer`, and new item ids, names and icons in `BPC_Inventory`).
- `BP_Farmer`: first-person Character with Enhanced Input (`Content/Farm/Input/IMC_Farm`). It line-traces 3.5 m from the camera to find plots.
- `BP_HarvestPop`: the harvested item (`SM_Farm_<Crop>_Harvest`) pops out with physics and disappears after 3 s.
- `BPC_Inventory`: component on the farmer. 36 slots (0 to 8 are the hotbar), stacks up to 64. Item ids 0 to 5 are seeds and 6 to 11 are produce, in crop order. Functions: `AddItem`, `GetSelectedItem`, `IsSeed`, `ConsumeSelected`, `ClickSlot`, `CycleSelected`.
- Item icons in `Content/Farm/UI/Icons` were rendered in engine from the crop meshes (stage 2 mesh for seeds, harvest mesh for produce).
- `BP_FarmHUD` draws the text, hotbar and inventory grid on the canvas. `BP_FarmGameMode` is set on the FarmTest map only.

## Draft farmer model
`Content/Farm/Character/SM_Char_Farmer_Draft` is a static draft with no skeleton or animation. It is 1.92 m tall and uses palette colours from the art direction: ivory shirt, sage apron, chestnut trousers and boots, a straw hat with a deep red band, and brass buckle and buttons. It was built in engine with Geometry Script because Blender isn't installed, so treat it as a stand-in for a proper rigged model. It sits on the farmer as `BodyMesh` (hidden in first person) and is placed near the spawn as `Farmer_DraftPreview`.

## Assets
The source FBX files came from `Art/Blender/Crops` in the PEST-PESTO repo. Copies are in `SourceArt/Farm`. Crops: Tomato, Wheat, Carrot, Cabbage, Corn, Pumpkin, plus the shared `SM_Farm_SoilPlot` and `SM_Farm_CropStake`.

Known art note: the top faces of `SM_Farm_SoilPlot` import facing down (flipped normals), so the top of the soil was invisible. As a workaround, `M_Soil_Tilled` is set to two-sided. The proper fix is to recalculate normals in the Blender source.

## Farm valley map (buyable fields)
Open **Content/Farm/Maps/FarmValley** and press Play. It's a draft of the real farm: a Mediterranean valley with a farmhouse and pergola, a well, a barn, an olive grove, cypress windbreaks, dry-stone walls, hills, and the sea at the end of the lane.

- **Fields:** there are 6 fenced fields of 16 plots each, three on each side of the lane. Field 1 is yours from the start, and some of its crops are ripe. Fields 2 to 6 cost 100, 200, 350, 500 and 800 coins. Until bought, a field is overgrown with weeds, brambles, rocks, stumps and a broken fence, and its plots are hidden. Look at a field's sign and press E to buy it. Buying clears the overgrowth and shows a mended fence and tilled ground with plots.
- **Coins:** the team starts with 60 coins in a shared bank. Crops can no longer be sold: money only comes from serving dishes at the trattoria (see below).

How it's built:
- `BP_FarmGameState` holds the replicated team bank (`Coins`), `OwnedFields` and the active boosts. `BP_FarmGameMode` uses it.
- `BP_FieldSection` is placed once per field.
  - Set its `FieldId` and `Price`.
  - Its `Plots`, `WildActors` (overgrowth) and `OwnedActors` (good fence) arrays point at actors in the level. When `Owned` changes, it shows or hides those actors.
  - To redecorate a field, move or add actors and add them to those arrays. In the editor both versions show on top of each other, and only Play applies the bought or unbought state.
- The environment meshes are in `Content/Farm/Env/Meshes`. They're draft art built in engine with Geometry Script, using the art-direction palette baked into vertex colours (materials `M_Env_VC` and `M_Env_VC_Foliage`). The terrain is one mesh (`SM_Env_Terrain`), not a Landscape. It's flat under the fields, with baked dirt paths and gravel yard.
- The level is a regular (non World Partition) map so it's easy to iterate on. Per the restaurant plan, it can later become a streamed region of the day world.

## Co-op tycoon foundation (trattoria, shop, upgrades)
Open **FarmValley** and press Play. Play mode is currently set to **2 players, listen server**, so two windows open and share one bank. Change it under Play > Number of Players (up to 4).

| Key | Action |
| --- | --- |
| E or left click | Plant, harvest, buy a field, take a customer's order, serve the dish they ordered (it can be anywhere in your inventory) |
| E at a cook station | Open its menu (E again or walking away closes it) |
| B | Recipe book: every dish, its station, cook time, price and ingredients (green = you have it, red = missing) |
| U | Upgrade what you're looking at (owned field soil, oven, stove, prep counter, dining board) |
| F | Use the selected power-up for the whole team |
| Tab or I | Inventory. Click the tabs at the top to filter by category |

### The loop
1. Grow crops in the fields (fields are packed next to each other along a narrow lane).
2. Walk into the **Pest & Pesto trattoria** (Trattoria L1). Customers walk in from the lane and sit at the four indoor seats.
3. Walk up to a seated customer. Within about 4 m a chat bubble pops up over their head (it stays hidden from further away):
   - **Orange** "Ready to order! [E] take order": press E to take the order.
   - **Blue** "Waiting for <dish>" with the dish spinning in the bubble: the order is taken, go cook it.
   - **Red** "Still waiting to order!" / "Hurry up!": they've used up most of their patience.
   - **Green** "Buonissimo!" while eating, **gold** "Grazie! +X coins" when they pay, **gray** "Too slow..." when they leave angry.
4. In the kitchen (Prep Counter, Stove, Wood Oven on the back galley counter) press E on a station to open its menu, Minecraft-furnace style:
   - 4 **ingredient slots**, a progress bar and a **Finished** slot, with your inventory underneath.
   - Click items to move them between your inventory and the slots, or click a dish in **Recipes here** to fill the slots from your inventory in one go.
   - The station starts cooking as soon as the slots hold a recipe's ingredients (the recipe you clicked goes first). Finished dishes stack in the Finished slot (up to 16). Click it to take them.
5. Press E on the customer to serve. They eat, pay into the **team bank** and leave. Impatient customers leave after about 150 s.
6. Spend the bank on fields, upgrades and power-ups. Power-ups are in the **Shop** tab of your inventory (Tab, then click Shop). The shop switches to two columns and shrinks to fit the screen, and the active power-up list is capped at about half the screen height.

### Data (all in `Content/Farm/Data`)
- `DA_GameData` is the single catalog: `Items` (index = item id), `Recipes`, `ShopItems` (item ids sold in the Shop tab), inventory `Categories` (tabs), `StartingCoins`.
- `PDA_Item`: name, description, `Category` (must match a tab name), icon, mesh, stack size, shop price, and for power-ups `EffectId`, `Magnitude`, `Duration`.
- `PDA_Recipe`: dish item id, ingredient item ids (repeat an id to need two), cook time, serve price. 7 recipes are defined.
- `PDA_UpgradeTrack`: `MaxLevel`, `Costs[]`, `StatPerLevel[]`. Tracks: Soil, Oven, Stove, PrepCounter, Field, Animals, Dining. **All costs are placeholders** for the pricing pass.

### Adding things later
- **New power-up:** it appears in the inventory Shop tab automatically. Create a `PDA_Item` with category `PowerUps`, append it to `Items` and its id to `ShopItems`. Reusing an existing effect needs no code. Existing effects: `HarvestMult`, `BonusCropChance`, `GrowthSpeed`, `TipMult`. A new effect is read with `BP_FarmGameState.BoostMult(EffectId)` or `BoostChance(EffectId)` where it should apply.
- **New upgradable thing:** add a `BPC_Upgradable` component, set its `Track`, and read `GetStat` where the bonus applies. U works on it automatically. Cook stations take their track from the instance's `UpgradeTrack`.
- **New dish:** add the item, then a recipe, then add the recipe index to a station's `RecipeIds`.
- **New inventory tab:** add the name to `Categories` and use it as items' `Category`.

### Blueprints
- `BP_Restaurant` spawns customers (`SpawnInterval`, `MaxCustomers` = 4) and owns the seat data (`SeatLocs`, `SeatYaws`, `TableLocs`, `SeatAisle`, `SeatApproach`, `EntryPath`). Moving tables means updating these arrays.
- `BP_Customer` walks the path, sits, orders, waits, eats and leaves. It uses the same body rig as the farmer with random clothes. `Ordered` and `Urgent` replicate. The bubble (`BubbleStyle` picks colour and text, `UpdateBubble` fades it in by distance to the local camera) runs on every machine, so each player sees bubbles only near themselves. `ShowRange` (420 cm) sets the pop-up distance. Mesh `Content/Farm/UI/SM_UI_ChatBubble`, material `M_UI_Bubble` (`Color` parameter).
- `BP_CookStation`: set `StationName`, `RecipeIds`, `Kind` (0 oven, 1 stove, 2 prep counter), `UpgradeTrack`, and `Countertop` (hides the base so it sits on a counter). Slots: `InItems`/`InCounts` (4 inputs), output in `ReadyDish`/`OutCount`. Menu logic: `ClickSlot` (cursor pickup, swap, take output), `AutoFill` (fill from a recipe), `TryStart` (starts the first matching recipe, preferring `PreferRecipe`). The oven door, pot lid and fire glow animate while cooking.
- `BP_FarmHUD` draws the station menu (`DrawStation`), the recipe book (`DrawRecipeBook`), the shop (`ShopLayout`, `DrawShop`) and the power-up list (`DrawBoosts`).
- `BPC_PuppetAnim` animates the segmented body (`Content/Farm/Character/Rig`): walk cycle, head look, work, sit and eat poses. It's procedural, so it's a stand-in until a rigged character with real animations exists.
- The power-up shop is the last inventory tab (`Shop` in `DA_GameData.Categories`); `Server_ShopBuy` buys. `BP_Shop` is no longer placed. `BP_SellStand` was removed.
- Multiplayer: the server owns all game state. Players act through RunOnServer events on `BP_Farmer` (`Server_Interact`, `Server_ClickSlot`, `Server_StationClick`, `Server_StationFill`, `Server_ShopBuy`, `Server_Upgrade`, `Server_UseItem`). Inventories, plots, fields, stations (including their slots) and customers replicate. The station menu and customer flow were tested as both the host and the second player.

### Restaurant art
The restaurant is **Trattoria L1** from `Restaurant-L1.zip` (Trattoria_L1.glb plus Trattoria.blend, copied to `SourceArt/TrattoriaL1`). It isn't in the PEST-PESTO repo, which only holds the food, ceramics and utensils. It was imported unchanged with Interchange into `Content/Restaurant/TrattoriaL1/Trattoria_L1` and placed as the `TrattoriaL1_Root` actor (folder Valley/TrattoriaL1).
- Nanite is off on these meshes (it dropped triangles from the sign lettering). Walls, floors, counters, tables, the door and the apron use complex-as-simple collision. The entry door is posed open.
- Seven warm point lights (`TratL1_Light0..6`). Only two of them cast shadows, to stay in the lighting budget.
- The old Bistro-based trattoria was removed from FarmValley. A copy of the map from before the swap is `Content/Farm/Maps/Backup/FarmValley_Bistro`.
- Later tiers (porch, east expansion, rear pantry) are separate meshes in the import, so they can be toggled for restaurant upgrades. Extra purchasable seats can be added by extending the `BP_Restaurant` seat arrays.

### Layout
Fields sit along both sides of a 4.6 m dirt road (y = 0), packed edge to edge, with their signs at the road edge. The trattoria is north-west of the fields, centred near (-1000, 900), with its door facing the road. Around the map there are tree belts along the boundary walls, flower meadows south of the fields, lane hedges and a lemon orchard north-east.

## Full day loop: animals, kitchen, serving pass, day and night (added 2026-12-18)
Open **FarmValley** and press Play (2 players, listen server; up to 4 works the same).

### A day
| Time | Phase | What happens |
| --- | --- | --- |
| 06:00 to 08:00 | Morning prep | Trattoria closed. Harvest crops, collect from the animals, cook ahead. |
| 08:00 to 20:00 | Open | Customers arrive, order from the menu, sit and wait. "Last orders" is announced at 19:00. |
| 20:00 to 21:00 | Closed | No new customers. Serve whoever is still seated. |
| 21:00 | Night | The clock stops. The **Arena Gate** (west of the animal pens, by the farmhouse yard) glows. Press E on it to travel to the arena with the whole team. If no arena map is set, it rests the team until the next morning instead. |

The clock and phase are shown top left. One game hour is 30 real seconds (`HourSeconds` on the `DayNight` actor), so the restaurant is open for 6 minutes. Pressing E on the gate during the day closes the trattoria early, and during the closed hour it skips to nightfall.

### Animals (never killed, they only produce)
Four pens sit south of the fields, next to the farmhouse yard. Walk to a pen (the gate gap faces the fields) and press E when its sign says ready.
| Pen | Gives | Every |
| --- | --- | --- |
| Hen House (4 hens) | 3 Fresh Eggs | 45 s |
| Cow Barn (2 cows) | 2 Cow Milk | 70 s |
| Sheep Pen (3 sheep) | 2 Sheep Milk + 1 Wool | 60 s |
| Beehives (3 hives) | 2 Wildflower Honey | 80 s |
Press U on a pen to upgrade it (faster production, from the shared bank). Timers replicate, so every player sees the same countdown.

### Menu (9 dishes) and intermediates
Prep counter: Bruschetta, Caprese (Tomato + Mozzarella), Tiramisu (Egg, Cow Milk, Wheat, Honey), plus **Mozzarella** (2 Cow Milk) and **Pecorino** (2 Sheep Milk) as ingredients.
Stove: Tomato Soup, Pesto Spaghetti (Wheat, Cabbage, Pecorino), Herb Omelette (2 Eggs, Carrot), Risotto (Corn, Pumpkin, Sheep Milk).
Wood oven: Pizza Margherita (Wheat, Tomato, Mozzarella), Honey Lemon Tart (Egg, Wheat, Honey).
Customers only order dishes on the team menu (`Menu` on `BP_FarmGameState`, recipe indices 0 to 8). Mozzarella and Pecorino are never ordered.

### Co-op roles
- **Farmer**: crops and animals.
- **Cook**: stations in the kitchen. Put finished dishes on the **Serving pass** (the counter in the middle of the dining room): press E with dishes in your inventory to drop all of them off.
- **Waiter**: press E on the pass with no dishes to pick everything up, then take orders (E on an orange bubble) and serve (E on a blue bubble). Payment goes to the team bank.

### Blueprints added
- `BP_Interactable`: parent class with `Interact(User, Inv, Slot)` and `GetPrompt(Inv)`. Anything derived from it works with E and the HUD prompt automatically (no more cast chains in `BP_Farmer`).
- `BP_AnimalPen` (Kind 0 hens, 1 cows, 2 sheep, 3 bees; `PenSize`, `AnimalCount`). Data arrays on the class defaults: meshes, produce item ids, amounts, base times, upgrade tracks (`DA_Upgrade_HenHouse`, `CowBarn`, `SheepPen`, `Beehives`). Production speed = upgrade stat x `BoostMult("AnimalSpeed")`; amount x `BoostMult("AnimalYield")`.
- `BP_ServingPass`: replicated `PassItems`/`PassCounts`, shows up to 6 dishes on the counter.
- `BP_DayNight`: replicated `Clock`, `Day`, `Phase`; opens and closes `BP_Restaurant`, moves the sun (moonlight at night), announces phase changes. `StartNewDay()` and `SkipToClosing()`.
- `BP_ArenaGate`: `ArenaMap` string (the combat thread sets it to `/Game/Combat/Maps/Arena_01`). Uses `ServerTravel`.
- `BP_RewardChest` from the combat thread is placed next to the gate.
- Animal models came from the repo's `Art/Blender/Animals` (Chicken, Cow, Bee; sheep was already in). Sources are in `SourceArt/Animals`, new icons in `SourceArt/Icons`.

Known limits: travelling to the arena reloads the map, so the farm resets unless the save system restores it (progression work). Bees are not animated. Recompiling a Blueprint while Play is running crashed the editor once: stop Play before editing.

## Progression: rewards, achievements, upgrades and saving (added 2026-12-18)

Everything lives in `Content/Progression`. It is shared by the whole crew and runs on the server (listen host).

### What is in
- **Rarity tiers**: Common, Rare, Epic, Legendary, Mythic. Names, colours and drop weights (50/28/14/6/2) are in `DA_Progression`.
- **15 rewards** (`Content/Progression/Rewards`, one `PDA_Reward` each): legendary crops, animals, dishes, skins and gear. Each has an `EffectId` and `Magnitude` that multiplies a stat forever once unlocked. Examples: Golden Pesto (Legendary, tips +30%), Golden Goose (Legendary, animal yield +50%), Moonlit Basil (Mythic, crop growth +50%), Pest-Slayer Regalia (Mythic, weapon damage +30%). Duplicates are sold for coins (10 x (rarity+1)^2).
- **9 achievements** (`Content/Progression/Achievements`): First Service, Busy Evening, Restaurateur, Green Thumb, Animal Whisperer, Tycoon, Pest Control, Night Survivor, Collector. Each pays coins and most unlock a reward.
- **Stats** tracked: Served, Earned, Harvested, Collected (animal goods), Unlocks, plus Kills and WavesCleared from the arena.
- **Effects** that read the permanent bonuses: GrowthSpeed, HarvestMult (crops), AnimalSpeed, AnimalYield (pens), CookSpeed (stations), TipMult (customer pay), Patience (customers). WeaponDamage, MaxHealth and MoveSpeed are for the arena to read.
- **Tycoon upgrades**: every field, pen and cook station has a `BPC_Upgradable` track bought from the team bank with U. Pens have their own tracks (Hen House, Cow Barn, Sheep Pen, Beehives).
- **Shop boosts**: four new timed power-ups next to the old five. Golden Feed (animals 1.75x faster), Bountiful Barn (double animal produce), Chef's Espresso (cooking 1.6x faster), Live Music (guests wait 1.5x longer).
- **Journal**: press **J** to see the collection (locked rewards show as ???), achievement progress bars, stats and the active permanent bonuses.
- **Save and load** (slot `PestPesto`): coins, earnings, owned fields, menu, the day number, every upgrade level, each player's inventory (by join order), unlocked rewards, achievements and stats. It loads on the first tick, autosaves every 30 s, saves at the start of each day and right before the Arena Gate travels (the day advances first, so you come back to the next morning).

### Hooks for other systems
Call these from any Blueprint on the server. They live in `BFL_Progression` and work on the farm and in the arena map:
- `GrantReward(Id)` gives a specific reward, such as `GoldenGoose`.
- `GrantRandomReward(MinRarity)` rolls a weighted reward (0 Common to 4 Mythic) and returns its Id. Rewards you already own are less likely.
- `AddStat(Id, Amount)`, for example `AddStat("Kills", 1)` or `AddStat("WavesCleared", 1)`.
- `GetModifier(EffectId)` returns the permanent multiplier, for example `GetModifier("WeaponDamage")`.

On the farm they go through the `Progression` component on `BP_FarmGameState` and announce at once. In a map without it they write straight to the save file, and the farm announces them ("Spoils of the night") when the crew returns.

### How to test
1. Press Play with 2 players. Press J to open the journal: everything starts locked.
2. Serve one customer: "First Service" pops, pays 20 coins and unlocks the Sage Apron.
3. Collect from a pen and harvest a crop, then watch Animal goods and Harvested rise in the journal.
4. Buy Chef's Espresso in the shop (Tab, Shop tab) and use it with F: dishes cook faster.
5. Wait 30 s (or start a new day), stop Play, press Play again: coins, upgrades, inventories and the journal come back.
6. To start over, delete `Saved/SaveGames/PestPesto.sav`.

### Blueprints added
`BPC_Progression` (component on the game state), `BFL_Progression` (static hooks), `SG_PestPesto` (save game), `PDA_Reward`, `PDA_Achievement`, `PDA_ProgressionData`. Touched: `BP_FarmGameState` (BoostMult includes permanent bonuses, sale stats), `BP_CookStation` (CookSpeed), `BP_Customer` (Patience), `BP_Farmer` (Harvested stat, J key), `BP_AnimalPen` (Collected stat), `BP_DayNight` (save each morning), `BP_ArenaGate` (save before travel), `BP_FarmHUD` (journal).
