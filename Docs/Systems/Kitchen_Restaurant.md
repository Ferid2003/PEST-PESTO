# Kitchen, restaurant and customers

**Status:** Prototype · **Design target:** [GDD 03](../GDD/03_Kitchen_and_Restaurant.md), [Restaurant_Farming](../Design/Restaurant_Farming.md), [LevelArchitecture: The trattoria / The kitchen](../Design/LevelArchitecture.md#the-trattoria)

## Where it lives
`Unreal/Content/Farm/Blueprints` (gameplay), `Unreal/Content/Restaurant/TrattoriaL1/` (building art), `Unreal/Content/Restaurant/Kitchen/` (props). Prop sources: `Art/Blender/Restaurant/`.

## How it works
1. Customers walk in from the lane and sit at the four indoor seats (open hours only, see [World_DayNight](World_DayNight.md)).
2. Within about 4 m a bubble shows above a customer: **orange** ready to order (E takes it), **blue** waiting for a dish (spinning dish icon), **red** low patience, **green** eating, **gold** paid, **gray** left angry. Impatient customers leave after about 150 s.
3. Cook stations (Prep Counter, Stove, Wood Oven) open a Minecraft-furnace-style menu: 4 ingredient slots, progress bar, Finished slot (stacks to 16), with the inventory below. Clicking a recipe auto-fills from the inventory. Cooking starts once the slots hold a recipe.
4. Serving pass: E with dishes drops them all off; E with none picks everything up. Then serve with E on a blue bubble. Payment goes to the team bank.

Blueprints:
- `BP_Restaurant`: spawns customers (`SpawnInterval`, `MaxCustomers` = 4); owns seat data (`SeatLocs`, `SeatYaws`, `TableLocs`, `SeatAisle`, `SeatApproach`, `EntryPath`). Moving tables means updating these arrays.
- `BP_Customer`: walk, sit, order, wait, eat, leave. `Ordered` and `Urgent` replicate. Bubble: `BubbleStyle`, `UpdateBubble` (fades by distance to the local camera, `ShowRange` 420 cm), mesh `Content/Farm/UI/SM_UI_ChatBubble`, material `M_UI_Bubble` (`Color`).
- `BP_CookStation`: `StationName`, `RecipeIds`, `Kind` (0 oven, 1 stove, 2 prep), `UpgradeTrack`, `Countertop`. Slots `InItems`/`InCounts`, output `ReadyDish`/`OutCount`. Logic: `ClickSlot`, `AutoFill`, `TryStart` (prefers `PreferRecipe`). Oven door, pot lid and fire glow animate.
- `BP_ServingPass`: replicated `PassItems`/`PassCounts`, shows up to 6 dishes.

## Data
Menu (9 dishes; customers only order what is on `BP_FarmGameState.Menu`, recipe indices 0 to 8):
- Prep counter: Bruschetta, Caprese, Tiramisu, plus intermediates Mozzarella (2 Cow Milk) and Pecorino (2 Sheep Milk), never ordered.
- Stove: Tomato Soup, Pesto Spaghetti, Herb Omelette, Risotto.
- Wood oven: Pizza Margherita, Honey Lemon Tart.

**Adding a dish:** add the item, then a `PDA_Recipe`, then the recipe index to a station's `RecipeIds` (and to `Menu` if customers should order it).

## Restaurant art
Trattoria L1 (`Trattoria_L1.glb`, sources in `Unreal/SourceArt/TrattoriaL1`; not in `Art/`) placed as `TrattoriaL1_Root`. Nanite off on these meshes (it dropped sign lettering). Seven warm point lights `TratL1_Light0..6`, two cast shadows. Later tiers (porch, east expansion, rear pantry) are separate meshes for toggling. Trattoria sits north-west of the fields near (-1000, 900).

## How to test
FarmValley, 2 players. Take an order, cook it, drop it on the pass as player 1, pick up and serve as player 2. Check the bank rises for both.

## Known limits
- Customers walk fixed paths (no navmesh AI). No rating, daily report, tickets or NPC staff yet (see design target).
- Soft Ink models for the trattoria, both dining rooms, kitchen, tableware and dishes are in the owner's Unreal project since 2026-12-23, but not in this repo's snapshot and not tested in the game ([details](../../Art/Blender/SoftInk/README.md)). The kitchen in `L_Valley` is empty until the restaurant setup script places the stations.

## Changes
- 2026-12-18: serving pass, 9-dish menu, Trattoria L1 replaced the Bistro set (backup map `Content/Farm/Maps/Backup/FarmValley_Bistro`).
