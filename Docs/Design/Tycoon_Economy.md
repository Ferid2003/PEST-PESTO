# Pest & Pesto: Tycoon upgrades, unlocks and power-ups

> **Status:** Current target; replaces GDD page 04 and the rarity part of page 06 · **Synced from:** [Claude Doc](https://claude.ai/artifact/2GrzQEAHAou7dSZTRCfvaL) on 2026-12-20  
> This is the **target design**. What is built today is in [`Docs/Systems/`](../Systems/). Where they differ, Systems describes the game as it runs now; this file describes where it is heading. All numbers are placeholders.
> This file is the repo copy. If you change the design, edit this file in a PR and log the change in [`Docs/DECISIONS.md`](../DECISIONS.md).

## Summary

Pest & Pesto gets a Roblox-style tycoon layer on top of the current GDD. Every section of the valley is built piece by piece from buy-pads paid for by the shared team bank. Each player also earns personal currencies by doing work: Tips for day jobs and Blight Essence for combat. They spend those on their own upgrades, starting with extra jumps (everyone starts with one). A fixed Market sells the basic seeds and animals. Rare and better items drop only in combat or come from achievements, on one seven-tier rarity ladder. There are no crates and no seasons or resets. The game grows by adding new tiers, upgrades and items to unlock. It replaces and expands [GDD page 04](https://github.com/Ferid2003/PEST-PESTO/blob/main/Docs/GDD/04_Economy_Upgrades_Powerups.md) and the rarity part of [page 06](https://github.com/Ferid2003/PEST-PESTO/blob/main/Docs/GDD/06_Legendaries_and_Achievements.md). All numbers are placeholders for the balancing pass.

### Design pillars

1. **Always something to buy next.** At any moment the team can see at least one affordable purchase and one aspirational one in each section. This is the tycoon hook.
2. **You can see progress in the world.** A purchase builds a visible object with a short build animation, so the valley grows over time.
3. **Rarity is legible at a glance.** Every item, guest, enemy and power-up uses the same colour ladder and glow.
4. **Shared base, personal build.** The restaurant, farm and kitchen belong to the team and are paid from the bank. Each player’s mobility, handling and gun mastery are their own, paid from what they personally earned.
5. **Rare things are earned, not bought.** Anything above Uncommon comes from the night arena or from achievements, which ties the day and night halves together.
6. **Data-driven.** Every buy-pad, shop item, upgrade, power-up, drop table and achievement is a data-table row. New content means a new row, not new code.

## Reference study

The study of Anime Girl Base Tycoon (20XX Studio) that this design is based on stays in the [Claude Doc](https://claude.ai/artifact/2GrzQEAHAou7dSZTRCfvaL).

## Economy and currencies

There is one shared currency and a personal wallet for each player. The shared bank builds the base. Personal currencies pay for each player’s own upgrades and are earned by that player’s own work, day or night. The wallet starts with two personal currencies and can take a third or fourth later without new code.

| Currency | Kind | Earned from | Spent on |
| --- | --- | --- | --- |
| **Coins** (team bank) | Shared | Serving food only: dish price and Golden Guest multipliers | Buy-pads, station upgrade tracks, the Market (default seeds and animals), day tonics, decor |
| **Tips** | Personal | Day tasks done by that player (table below), plus the tip a guest leaves for whoever served them | Day upgrades (Quick Hands, Carry, Sprint), cosmetics, personal relic slots |
| **Blight Essence** | Personal | Combat: kills, assists, revives, waves survived and time survived | Jumps, dash, slide, Vitality, Shield, gun mastery |
| *Reserved slot* | Personal | For example Medals from achievements, if the upgrade list needs it | Decided later |

**Reputation** is not a currency. It rises with good ratings, is never spent, and opens area levels (D-12).

This keeps the GDD rule that bank money comes only from serving food. Tips never go into the bank and can’t buy base items.

### Earning Tips (day tasks)

| Task | Tips per action | Notes |
| --- | --- | --- |
| Take an order | 2 | Credited to the player who took it |
| Cook a dish | 3 to 8 by recipe tier | Credited to whoever finished it at the station |
| Serve a dish | 3, plus the guest’s tip | Guest tip = 0 to 15% of the bill by rating |
| Clear and wash a table | 1 |  |
| Plant or water a plot | 1 | Capped at 60 a day from watering, to stop farming the can |
| Harvest | 1 per item |  |
| Collect an animal product, feed or groom | 2 |  |
| Process (mill, press, dairy) | 2 |  |

### Earning Essence (combat)

| Action | Essence | Notes |
| --- | --- | --- |
| Kill | Gnawer 1, Spitter 3, Husk 10, Broodmother 100 | The killer gets it all |
| Assist (damage in the last 5 s) | 50% of the kill value |  |
| Revive a teammate | 15 |  |
| Wave cleared | 20 per wave number | Every player alive or downed gets it |
| Survival time | 1 per 10 s alive | Rewards staying in the fight in endless or holdout modes |

### Income formula (bank)

Every bank payout runs through one multiplier stack, so upgrades, power-ups and rarities all plug into the same place.

```latex
\text{Payout} = \text{BasePrice}_{dish} \times Q_{rarity} \times (1 + \sum \text{Additive}) \times \prod \text{Multiplicative} \times M_{guest}
```

- **Q rarity**: the highest ingredient rarity in the dish (see the rarity ladder).
- **Additive**: track bonuses such as Menu prestige +8% per level. These add together, so they do not explode.
- **Multiplicative**: power-ups and relics. Each is its own factor, and power-ups are capped at x3 in total.
- **M guest**: 1 for a normal guest, and x2 to x10 for a Golden Guest by rarity.

### Price curve

```latex
\text{Cost}(n) = \text{Base} \times g^{\,n-1}, \quad g = 2.2 \text{ for tracks}, \; g = 3.5 \text{ between section tiers}
```

The target pacing is one new buy-pad every 3 to 5 real minutes in the first hour. In a mid-game day the team should afford one track level per section, and a new section tier every 2 to 3 days. A player should afford one personal upgrade about every 2 in-game days from Tips and one every 1 to 2 nights from Essence.

## Rarity ladder

One ladder of seven tiers covers everything that can roll or be awarded: crops, animals, recipes, guests, enemies, combat drops, power-ups, gun mods and cosmetics. It extends the four tiers in GDD page 06 with Uncommon, Mythic and Secret. More tiers can be added later as rows in `DT_Rarity`.

| Tier | Colour | Drop weight | Stat budget | VFX in first person | Where it comes from |
| --- | --- | --- | --- | --- | --- |
| Common | Ivory `#FFF1D0` | 60% | x1.0 | None | Market |
| Uncommon | Sage `#518476` | 25% | x1.25 | Thin outline | Market (later tiers), combat drops |
| Rare | Sea blue `#3B7FB8` | 10% | x1.6 | Outline and soft pulse | Combat drops, achievements |
| Epic | Violet `#7E4FA8` | 4% | x2.2 | Pulse and sparkles | Combat drops, achievements |
| Legendary | Lemon gold `#FBB320` | 0.9% | x3.0 | Gold glow and a light shaft on drop | Combat drops, boss kills, achievements |
| Mythic | Deep red `#AA3931` and brass `#E0A556` | 0.1% | x4.5 | Animated ember trail and a team-wide announcement | Hard difficulty clears, Mythic Gilded Blight, big achievements |
| Secret | Blight black-violet, shown as “???” in the book | fixed sources only | x6.0 | Inverted shimmer and a unique sound sting | Hidden achievements and special kills only |

Examples by tier: Tomato seed (Common), Cherry tomato (Uncommon), San Marzano (Rare), Black Krim (Epic), Sunfire Tomato (Legendary), Nonna’s Pesto Supremo recipe (Mythic), the Old Oak Truffle Pig (Secret).

### Rules for every roll

- **Luck** shifts weight upward. Each +1.0x Luck multiplies the weights of Rare and above, then the table is normalised. Common never drops below 20%.
- **Pity (bad-luck protection)**: each player counts arena rolls since their last Legendary or better. After 60 misses the next roll is at least Legendary. Mythic has its own counter at 400. Counters are saved per player.
- **Duplicates** turn into **Shards** of that rarity. Shards upgrade a copy you already own by one star (up to 5 stars, +10% effect per star). No drop is ever wasted.
- **Announcements**: Legendary shows a banner to the team, Mythic shows a full-screen card with a 1.5 s slow-motion reveal, and Secret plays a unique sting.
- **Names** live in `DT_Rarity`, so any tier can be renamed without code changes.

## Tycoon build-out and unlocks

The valley starts almost empty and is built from **buy-pads** paid from the team bank. This is the classic tycoon button, adapted to first person. Each section (Restaurant, Kitchen, Farm, Animals, Storage, Armory) has five **tiers**, and each tier holds 4 to 8 buy-pads. Buying every pad in a tier, plus a Reputation threshold, opens the next tier.

### How a buy-pad works in first person

1. A pad is a brass-rimmed floor plate with a translucent “blueprint ghost” of the object above it. A price tag floats at eye height, coloured by the object’s rarity.
2. Looking at it shows a tooltip with the name, the effect, the cost and what it unlocks next.
3. Holding **E** for 0.6 s buys it, if the bank can cover it. Any player can buy. The ledger records who bought it.
4. The object builds itself in 1.2 to 2 s: planks fly in, plaster fills, brass snaps on. A coin burst and a short chime play.
5. New pads appear only once their prerequisites are bought. Pads the team can’t afford yet are shown dimmed with the price in red, so the next goal is always visible.
6. A **Tycoon Planner** tab on the office board lists every pad in the section with its status (owned, available, locked and why).

### Section tiers

| Section | Tier I (start) | Tier II | Tier III | Tier IV | Tier V |
| --- | --- | --- | --- | --- | --- |
| Restaurant | 2 tables, counter, menu board | 4 more tables, music box, Host stand | Terrace (6 tables), waiter NPC, wine shelf | Second dining room, string lights, Golden Guest bell | Rooftop garden, live accordion player, chef’s table |
| Kitchen | 1 stove, 1 cutting board, sink | 2nd stove, wood oven, mortar | Pasta station, heat lamp, dishwasher | 2nd oven, NPC chef, spice rack | Copper pass, NPC sous-chef, legendary hearth |
| Farm | 6 plots, watering can, Market stall | Parcel 2 (+12), sprinkler, compost bin | Greenhouse, scarecrow, Farmhand NPC | Parcel 3, irrigation channels, Rare soil bed | Orchard (lemon and olive), Legendary soil bed |
| Animals | Chicken coop (4) | Goat pen, feed trough | Cow barn, beehives | Sheep pen, ducks and pond | Prize stall (for Legendary animals), grooming station |
| Storage | Pantry (20 slots) | Mill | Olive press, cellar shelves | Dairy (cheese) | Cold room, auto-sorter |
| Armory (night) | Warden, workbench | Hornet rack, ammo crate | Maw rack, mastery bench | Heron rack, relic altar | Lantern and Vesper display, Mythic forge |

| Gate to open the tier | Tier II | Tier III | Tier IV | Tier V |
| --- | --- | --- | --- | --- |
| Pads in the previous tier | All | All | All | All |
| Reputation | 500 | 1,500 | 4,000 | 10,000 |
| Other | none | First arena clear | Ricettario page 3 | One Legendary in that section |

New content later means a Tier VI and beyond, new pads in existing tiers, or new sections. Each is a set of rows that unlocks for every save that meets the gate.

### Upgrades of each area

The Farm and animals, Kitchen and Dining room areas each have more than 20 upgrades of 1 to 5 levels, paid from the bank. The full list with descriptions is in [Upgrades_Catalogue](Upgrades_Catalogue.md).

- An area has five levels. It goes up by itself once the team has the Reputation and owns four of its upgrades per level reached so far. A new level opens more upgrades and gives a gift.
- Some upgrades end in a choice between two or three paths. The team can switch paths once a day for free, so trying things is safe.
- Many upgrades react to what players do ("every 5 dishes you cook...") instead of only adding a percentage.
- Each one changes how the place looks, so progress is visible.
- They are bought on the upgrade board (K). Buy-pads remain the way to build new stations and rooms.

### Where seeds, animals and rare items come from

There are no crates or bought random rolls. Items come from three fixed sources.

| Source | What it gives | Rarity | Paid with |
| --- | --- | --- | --- |
| **Market** (village stall, homestead) | Default seeds for every crop in the unlocked tiers, basic animals (chicken, goat, cow, bees, sheep, duck), feed, tools | Common, and Uncommon from Farm III | Coins (bank) |
| **Combat drops** | Rare and better seeds and animals, recipe pages, relics, gun mods, skins | Uncommon to Mythic | Earned by playing the arena |
| **Achievements** | Fixed rewards, including every Secret item | Rare to Secret | Earned by completing the achievement |

The Market stock grows with Farm and Animals tiers. New basic species appear on its shelf as soon as their pen or barn is built.

### Combat drops

| Trigger | Rolls | Odds and guarantees |
| --- | --- | --- |
| Full arena clear | 1 roll per player on the drop table | Uses the ladder weights. Pity applies |
| Boss kill | +1 roll, at least Rare |  |
| Survival milestones (holdout or endless nights) | 1 roll at 5, 10 and 15 minutes alive | 15-minute roll is at least Epic |
| Gilded Blight kill | +1 roll, at least Epic | A Mythic Gilded Blight gives at least Legendary |
| Higher difficulty (Boil, Scorched) | Same rolls | +0.5x and +1.0x Luck |
| Failed run | No roll | Keeps 50% of the Essence earned |

For now the table holds only consumables: a Common or Uncommon roll pays Essence, a Rare or Epic roll gives an item. Seeds, animals, relics, gun mods and skins join it when they exist. The list is in the [catalogue](Upgrades_Catalogue.md#arena-drops).

Drops are personal: each player rolls separately, with no loot stealing. Seeds and animals go to the team pantry or Vault (the farm is shared). Relics, gun mods and skins go to the player who rolled them.

### Achievements

The achievement board in the office lists team and personal achievements with their reward in a rarity frame. Achievements are the reliable path to specific items, while drops are the exciting one.

| Achievement | Condition | Reward |
| --- | --- | --- |
| Green Thumb | Harvest 500 crops | Rare seed set (San Marzano, Genovese basil) |
| Old MacNonna | Own one of every basic animal | Epic animal: Silkie hen |
| Five Stars | Get five stars from 10, 50 and 200 tables | A Lucky Coin each time |
| Harvest Home | Harvest 200, 1,000 and 4,000 crops | A Harvest Festival each time |
| The Saints' Calendar | Start 7, 30 and 100 days | A Saint's Day Feast each time |
| Nonna's Pride | Serve 100, 500 and 2,000 dishes | A Postcard to Nonna each time |
| Night Shift | Clear the Cellar arena | Lantern 09 unlock |
| Mother’s Day Off | Defeat the Broodmother | Legendary roll guaranteed |
| Full Book | Complete any Ricettario page | That page’s Secret item |
| La Dolce Vita | Serve a legendary dish | Chef of the Damned outfit |

### The Ricettario (collection book)

The Ricettario is a leather recipe book in the office, our version of “grow your collection”. Each page is a set: Tomatoes, Herbs, Grains, Dairy, Birds, Hooved, Pasta dishes, Desserts, Guns, Relics.

- Each new item fills its slot with an illustrated sticker in its rarity frame. Unknown slots show a silhouette and a hint of where it drops.
- Completing a page gives a permanent set bonus (for example, the Tomatoes page gives +5% price on tomato dishes).
- Page counts gate section tiers and some achievements.
- Finishing whole rows of rarities (all Epics on a page) gives a cosmetic frame.

## Player upgrades

Player upgrades are personal and are paid from the player’s own wallet. Day upgrades cost **Tips** and are bought at the **Staff Locker** in the restaurant. Combat and movement upgrades cost **Blight Essence** and are bought at the **Training Post** next to the Arena Gate, or at the arena shop between waves. Every upgrade works in the day world and at night, unless it says otherwise.

### Jumps (replaces the current built-in double jump)

Every player starts with **one jump**. Extra jumps are bought in order. In-air jumps get their own visual and sound, so players can feel which jump they are on.

| Level | Name | Effect | Cost (Essence) | Requires | Air-jump feedback |
| --- | --- | --- | --- | --- | --- |
| 0 | Grounded | 1 jump | free | none | none |
| 1 | Espresso Legs | 2 jumps (double jump) | 150 | First arena clear | Small puff of flour dust under the feet |
| 2 | Light Step | Air jump keeps 100% of horizontal speed. Landing noise -50% | 400 | Level 1 | Sage leaf swirl |
| 3 | Triple Shot | 3 jumps | 1,200 | Level 2 and Training Post II | Brass ring burst |
| 4 | Hang Time | Holding jump at the apex slows the fall for 0.6 s once per airtime | 2,500 | Level 3 | Ember glide trail |
| 5 | Mythic: Nonna’s Broom | Jump from a wall once per airtime (resets the air jumps) | 6,000 plus one Mythic shard | Level 4 | Red-and-gold streak |

Implementation note: the current arena character has 2 jumps hard-coded. Set the default to 1 and read the count from the player’s saved upgrade level (`JumpMaxCount = 1 + AirJumps`). Server owns the value, and it is replicated.

### Other personal upgrades

All personal upgrades are in [Upgrades_Catalogue](Upgrades_Catalogue.md), section "Player upgrades". Day ones cost Tips; Espresso Legs (jumps) and Dash cost Essence. Combat-only tracks:

| Track | Levels | Per level | Currency | Cost curve |
| --- | --- | --- | --- | --- |
| Slide | 3 | lv1 unlocks the slide, then longer and keeps more momentum | Essence | 250, 700, 1,800 |
| Vitality | 5 | +10 max HP (night) | Essence | 120 x 2^(n-1) |
| Shield Cell | 5 | +10 max shield, and lv5 regenerates shield 25% faster | Essence | 120 x 2^(n-1) |

The dash and the second jump are deliberately not free, so the first nights feel heavier and the upgrades feel like a real power jump.

### Job levels

Every player levels four jobs by doing them: Farmer, Rancher, Chef and Host, 20 levels each. Each level gives a small bonus. Levels 5, 10, 15 and 20 offer one of two perks, which the player can change for free. Nobody is locked into a role.

### Gun mastery (per player, per gun)

Each gun has a mastery track of 10 levels, earned by Essence and kills with that gun. Levels 1 to 3 are the damage, magazine and reload upgrades from GDD page 05. The track then continues:

| Mastery level | Reward |
| --- | --- |
| 4 | Faster chamber and bolt cycle animation (-15% between-shot delay, such as the Heron bolt) |
| 5 | Uncommon gun mod slot |
| 6 | +10% crit damage |
| 7 | Rare mod slot |
| 8 | Gun charm and a kill-counter on the gun |
| 9 | Epic mod slot |
| 10 | Mastery skin (gold engraving) and the gun’s Legendary perk |

The between-shot delay on the Heron and the Maw is intentional, so it needs a visible bolt or break-action animation and a small HUD chamber pip. That fix belongs to the combat work, and mastery level 4 only makes it shorter.

## Power-ups

Power-ups come in five kinds. Every kind uses the shared modifier system (`UPestModifierSubsystem`), carries a rarity, and is one row in `DT_PowerUps`.

| Kind | Lasts | Where it comes from | Reference-game equivalent |
| --- | --- | --- | --- |
| **Tonic** (timed) | 1 in-game day or a set number of minutes | Bought at the Market with coins, or given by achievements | Potions and boosts |
| **Zone** | Only while you stand in it | Built objects (Bathhouse, Nonna’s Bench, Blight Shrine) | The onsen pack-speed pool |
| **Relic** (permanent, equipped) | Permanent while equipped. 2 slots, up to 4 | Combat drops, Ricettario pages, achievements | Auras and coaches |
| **Run pickup** | One arena run | Enemy drops | (combat only) |
| **Event** | Until the event ends | Golden Guests, Gilded Blight, weekly events | Rare enemies for huge multipliers, Diamond events |

### Stacking rules

- Two of the same consumable **extend** the timer (up to three helpings, or 3 days). They never stack the magnitude.
- Upgrades add up; different consumables on the same stat multiply, and that product is capped at x3.
- Zones never stack with themselves, but they do stack with tonics.
- Each player equips **one Aura relic** (a big bonus) and **one Charm relic** (a small bonus), plus two more Charm slots bought with Tips.
- Team-scope power-ups show on every player’s HUD in a top-right strip with rarity frames and timers.

### Consumables

The full list is in [Upgrades_Catalogue](Upgrades_Catalogue.md). There are three kinds: food and drinks for one player, things to throw or place on a spot, and tonics for the whole team.

- **Market** sells Common and Uncommon ones for coins.
- **Your kitchen** cooks personal food from your own crops, so farming feeds the team as well as the guests.
- **Rare and better** ones only come from arena drops and achievements (D-16).
- A player can have one meal active at a time, or two with Second Stomach.

### Zones (built objects)

| Zone | Section tier | Effect while inside |
| --- | --- | --- |
| Bathhouse | Restaurant IV | Tasks done by a player who soaked 10 s here earn 1.5x Tips for the next 2 in-game hours |
| Nonna’s Bench | Restaurant II | Regain stamina 3x faster. Players resting here give +5% tips |
| Herb Spiral | Farm III | Plots within 6 m grow 15% faster while a player tends them |
| Blight Shrine | Armory IV | Before a run, standing here 10 s gives +10% Essence that night |

### Relics (permanent, equipped)

| Relic | Slot | Rarity | Effect |
| --- | --- | --- | --- |
| Copper Thimble | Charm | Common | +5% interaction speed |
| Bay Leaf Brooch | Charm | Uncommon | +8% drop luck |
| Ember Aura | Aura | Rare | +12% move speed, a warm glow trail |
| Olive Branch Aura | Aura | Epic | Guests you seat tip +20% |
| Quick Loader | Charm | Epic | +25% reload speed |
| Sun of the Valley Aura | Aura | Legendary | +20% all coin income while you are in the restaurant |
| Basilisk Heart | Aura | Mythic | +30% damage, and kills heal 3 HP |
| Nonna’s Rolling Pin | Charm | Secret | Every 10th dish you plate becomes one rarity tier higher |

Relics upgrade with Shards of their rarity (up to 5 stars).

### Run pickups (night)

The current four stay: Overcharge, Rapid Hands, Second Wind and Blight Ward. They now roll a rarity on drop. A higher rarity gives a longer duration or a bigger effect, using the stat budget column of the rarity ladder.

### Rare targets for multipliers

This is our version of “fight rare enemies for huge multipliers”, and it works on both sides of the day.

| Target | When | Odds per spawn | Reward |
| --- | --- | --- | --- |
| Golden Guest (Uncommon to Mythic) | Day service | 1 in 40, raised by Reputation | Their bill is x2, x3, x5, x7 or x10 by rarity. A Mythic guest also leaves a Rare-or-better seed or recipe for the team |
| Gilded Blight (any enemy type) | Night waves | 1 in 60, max 1 alive | Gold armour plating. Killing it gives Essence x3 to x10 for 30 s for the whole team, and one extra legendary-table roll |
| Blight Courier | Night, wave 3+ | 1 in 200 | Flees through a portal after 12 s. If killed, gives each player a drop roll of at least Epic |

## Co-op rules

| Thing | Owner | Rule |
| --- | --- | --- |
| Bank, buy-pads, tracks, Market, day tonics | Team | Anyone can buy. Purchases over 25% of the bank need a second player to tap “OK” within 10 s, or the buyer holds E for 3 s when solo. |
| Tips and Essence | Player | Each player earns their own from their own actions. Wave-clear Essence goes to every player. |
| Jumps, mobility, handling, gun mastery, relics, cosmetics | Player | Personal and saved per player. They carry over into any host’s game. |
| Seeds and animals from drops | Team | Go to the shared pantry or Vault, credited to the player who rolled them. |
| Relics, gun mods and skins from drops | Player | Each player rolls separately, with no loot stealing. Duplicates become that player’s shards. |
| Golden Guest and Gilded Blight rewards | Team | Shared by everyone in the map. |
| Scaling | Team | Bank prices scale x1.0, x1.3, x1.6 and x1.9 for 1 to 4 players, matching the higher income of bigger teams. Personal prices never scale. |

A late joiner keeps their personal upgrades and wallet and plays in the host’s base. Only the host’s save holds base progress.

## Growing the game

There are no seasons, rebirths or resets. Pest & Pesto is a standard co-op game that keeps growing. Later updates add new section tiers (Tier VI and beyond), new pads, new upgrade levels, new rarity tiers, new arenas with their own drop tables, and new achievements. Each is a set of data rows that unlocks for any save that meets its gate.

## UX and feedback

- **Office board** (restaurant) and **Farm board** (homestead): tabs for Planner, Tracks, Market, Ricettario, Achievements, Ledger and Team records.
- **HUD**: the bank top-left with a +coins ticker. Under it, the player’s own Tips by day and Essence by night, each with a small +ticker on every task or kill. The power-up strip sits top-right.
- **Task payouts**: a small “+3 Tips” pops near the crosshair when a task finishes, so players feel their work count.
- **Purchase moment**: a coin flies from the HUD to the pad, the object builds itself, a chime plays and a “New!” marker appears on newly available pads.
- **Drop reveal**: a drop lands as a glowing satchel in the rarity colour. Picking it up shows the item card. Legendary and above get a slow-motion beat and a team banner.
- **Colour-blind safety**: every rarity also has a shape on its frame (circle, rounded square, diamond, hexagon, star, crown, eye).
- **Tone**: day UI uses brass, linen and painted wood. Night UI uses the darker combat style. The same rarity colours appear in both.

## Data model

Everything is a data table, and the systems read through `UPestModifierSubsystem` as in GDD page 04.

| Table | Row = | Key columns |
| --- | --- | --- |
| `DT_Rarity` | Tier | Name, colour, drop weight, stat budget, VFX, shape icon, pity threshold |
| `DT_Currencies` | Currency | Id, shared or personal, icon, HUD order |
| `DT_TaskPayouts` | Task | Task id, currency, amount, daily cap |
| `DT_TycoonPads` | Buy-pad | Section, tier, cost, prerequisites, actor class to spawn, unlocks |
| `DT_SectionTiers` | Section tier | Section, tier, Reputation needed, other gate |
| `DT_UpgradeTracks` | Track level | Track id, level, cost, modifier list |
| `DT_MarketStock` | Shop item | Item id, price, unlock (section tier) |
| `DT_DropTables` | Drop entry | Table id (arena, boss, milestone, Gilded), item id, rarity, weight |
| `DT_Achievements` | Achievement | Id, condition, team or personal, reward item, hidden |
| `DT_PlayerUpgrades` | Personal level | Track (Jumps, Dash and so on), level, currency, cost, requirements, modifier |
| `DT_PowerUps` | Power-up | Kind, scope, rarity, stat, op, value, duration, cost, source |
| `DT_Ricettario` | Book slot | Page, item id, set bonus |

Save data: base state lives in the host save (`PestPesto_Tycoon`): pads owned, track levels, Reputation, pantry, Vault and Ricettario. Player state lives in each player’s own save (`PestPesto_Player`): Tips, Essence, personal upgrades, relics, shards and pity counters.

## Build plan

1. **Rarity, currencies and modifiers**: `DT_Rarity`, the personal wallet with Tips and Essence, task payouts, the rarity frame widget, and moving current power-ups onto the modifier subsystem.
2. **Jumps**: default to 1 jump, add the Jumps track and the Training Post. This is small and fixes the playtest feedback.
3. **Buy-pads**: the pad actor, the build animation, the Planner tab and Restaurant plus Kitchen tiers I and II.
4. **Market and combat drops**: default stock, drop tables with pity and shards, the drop satchel and reveal.
5. **Achievements and the Ricettario**.
6. **Farm, Animals, Storage and Armory tiers**, then the rest of the player upgrades and gun mastery.
7. **Rare targets** (Golden Guests and Gilded Blight), then **relics and zones**.

## Decisions (2026-12-18)

- The reference game is Anime Girl Base Tycoon by 20XX Studio.
- One shared currency (the bank) builds the base. Each player has personal currencies earned by their own work: Tips by day and Essence in combat, with room for more later.
- Seven rarity tiers for now, with more possible later.
- No seasons, rebirths or resets. New content is added and unlocked over time.
- No crates. The Market sells default seeds and basic animals. Rare and better items come from combat drops and achievements.
- Tips and Essence stay separate currencies, so each can be tuned on its own.
- The Market’s basic animals are chicken, goat, cow, bees, sheep and duck. Made-up animals at higher rarities come later, with their own products for legendary and unique dishes.

## Sources

- [Anime Girl Base Tycoon on Roblox](https://www.roblox.com/games/126067936733239/Anime-Girl-Base-Tycoon)
- [RoRizz listing and history](https://rorizz.com/g/10259316976/anime-girl-base-tycoon)
- [Zing stats page](https://zing.co.uk/industry-resources/roblox/experience/10259316976-anime-girl-base-tycoon/)
- [Nerds Chalk: 1.5x Pack Speed onsen](https://nerdschalk.com/anime-girl-base-tycoon-pack-speed)
- [All Things How: Steal an Anime Pack upgrades guide](https://allthings.how/steal-an-anime-pack-upgrades-guide-every-base-upgrade-and-its-cost/)
- Current design: [GDD page 04](https://github.com/Ferid2003/PEST-PESTO/blob/main/Docs/GDD/04_Economy_Upgrades_Powerups.md), [page 05](https://github.com/Ferid2003/PEST-PESTO/blob/main/Docs/GDD/05_Combat.md) and [page 06](https://github.com/Ferid2003/PEST-PESTO/blob/main/Docs/GDD/06_Legendaries_and_Achievements.md)
