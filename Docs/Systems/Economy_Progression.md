# Economy, upgrades, power-ups, progression and saving

**Status:** Prototype · **Design target:** [Tycoon_Economy](../Design/Tycoon_Economy.md) (replaces GDD 04 and the rarity part of GDD 06)

The build still follows the earlier GDD model (5 rarities, one coin bank). The target design has 7 rarities, personal Tips and Essence currencies, buy-pads and no crates. Treat the gap as planned work, not a bug.

## Where it lives
`Unreal/Content/Farm/Data` (catalog, items, recipes, upgrades) and `Unreal/Content/Progression` (rewards, achievements, save).

## How it works
- **Team bank:** `Coins` on `BP_FarmGameState`, replicated, shared by all players. Money only comes from serving dishes. Start: 60 coins.
- **Upgrades:** `BPC_Upgradable` on fields, pens and stations; set its `Track`, read `GetStat` where the bonus applies. U works on it automatically.
- **Power-ups:** last inventory tab (`Shop`); `Server_ShopBuy` buys, F uses. Effects: `HarvestMult`, `BonusCropChance`, `GrowthSpeed`, `TipMult`, plus Golden Feed, Bountiful Barn, Chef's Espresso, Live Music. A new effect is read with `BP_FarmGameState.BoostMult(EffectId)` or `BoostChance(EffectId)`.
- **Progression** (server only): `BPC_Progression` on the game state, static hooks in `BFL_Progression`:
  - `GrantReward(Id)`, `GrantRandomReward(MinRarity)` (0 Common to 4 Mythic), `AddStat(Id, Amount)`, `GetModifier(EffectId)`.
  - In a map without the component (the arena) they write straight to the save, and the farm announces them on return.
- **Rewards:** 15 `PDA_Reward` assets (legendary crops, animals, dishes, skins, gear), each a permanent multiplier. Duplicates sell for 10 x (rarity+1)^2 coins.
- **Achievements:** 9 `PDA_Achievement` assets (First Service, Busy Evening, Restaurateur, Green Thumb, Animal Whisperer, Tycoon, Pest Control, Night Survivor, Collector).
- **Stats:** Served, Earned, Harvested, Collected, Unlocks, Kills, WavesCleared.
- **Effects read by systems:** GrowthSpeed, HarvestMult, AnimalSpeed, AnimalYield, CookSpeed, TipMult, Patience; WeaponDamage, MaxHealth, MoveSpeed in the arena.
- **Saving:** `SG_PestPesto`, slot `PestPesto`. Saves coins, earnings, fields, menu, day, upgrade levels, each player's inventory (by join order), rewards, achievements, stats. Loads on first tick, autosaves every 30 s, at each new day and before the Arena Gate travels.

## Data
- `DA_GameData`: the catalog. `Items` (index = item id), `Recipes`, `ShopItems`, `Categories`, `StartingCoins`.
- `PDA_Item`: name, description, `Category`, icon, mesh, stack size, shop price; power-ups add `EffectId`, `Magnitude`, `Duration`.
- `PDA_Recipe`: dish item id, ingredient ids (repeat for 2), cook time, serve price. Only the old kitchen Blueprints read it; the new restaurant uses `Content/Data/restaurant_data.json`.
- `PDA_UpgradeTrack`: `MaxLevel`, `Costs[]`, `StatPerLevel[]`. Tracks: Soil, Oven, Stove, PrepCounter, Field, Animals, Dining, plus pen tracks.
- `DA_Progression`: rarity names, colours, weights 50/28/14/6/2.
- Balanced prices and rates: [Balance](../Design/Balance.md). `Content/Data/economy.json` holds the ones that live in Blueprints and assets; `Content/Python/economy_setup.py` puts them there. The old upgrade tracks, power-ups and recipes on this page are not balanced, because the new systems replace them.

**Adding content:** a power-up = a `PDA_Item` with category `PowerUps`, appended to `Items` and `ShopItems`. A new inventory tab = a name in `Categories`. A new upgradable = add `BPC_Upgradable`.

## How to test
1. Play with 2 players, press J: everything locked.
2. Serve one customer: "First Service" pays 20 coins and unlocks the Sage Apron.
3. Buy and use Chef's Espresso (Tab, Shop, then F): cooking is faster.
4. Wait 30 s, stop, Play again: coins, upgrades, inventories and journal return. Delete `Saved/SaveGames/PestPesto.sav` to reset.

## Known limits
- Buy-pads, 7-tier rarity and the Market are design-only so far.
- The new upgrades, consumables, Tips and job levels are written in C++ but not in the game yet: [Upgrades](Upgrades.md). When they are hooked up, they replace the upgrade tracks and power-ups on this page.

## Changes
- 2026-12-24: first balancing pass over all shared and personal prices (not run in Unreal yet).
- 2026-12-18: progression, rewards, achievements and saving added.
