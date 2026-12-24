# Decisions log

Every design or workflow decision the owner has made, newest first. This is the **only** place that says why the game is the way it is.

How to use it:
- **Add** a row whenever the owner decides something (in chat, a PR review, a doc comment). Quote their intent, not your interpretation.
- **Never delete** a row. When a decision changes, set the old row's status to `Superseded by D-nn` and add a new row.
- Status values: `Active`, `Superseded by D-nn`, `Dropped`.
- Design docs and system docs must agree with the `Active` rows. If you find a conflict, the newest `Active` row wins; fix the doc in the same PR.

| ID | Date | Area | Decision | Status |
| --- | --- | --- | --- | --- |
| D-47 | 2026-12-24 | World | `L_Valley`, the valley with the terrain and the architecture, is the day map of the final game, and tests are played there. The old `FarmValley` stays as a reference and is no longer the place to test ("you open our previous farm for testing when the final version with architecture included is present"). What still has to move: [World_DayNight](Systems/World_DayNight.md#what-l_valley-still-needs). | Active |
| D-44 | 2026-12-24 | Settings | The game gets a full settings section: visuals, shadows, sound, UI, key bindings and "all the regular stuff" of modern games, with graphics presets, so that PCs with only integrated graphics can run lighter. Raising the frame rate must not lower the visual quality of the normal look. How it is built: [Settings](Systems/Settings.md). | Active |
| D-43 | 2026-12-24 | Workflow | Untested work may always go on GitHub as a draft pull request without asking ("You don't have to ask me, but for the merging it needs to be tested"). Merging into main needs a test in the game. | Active |
| D-42 | 2026-12-24 | Project | No plan to release on Steam for now ("I just want a game that I can play with my friends"). That may change later, so nothing should rule it out. | Active |
| D-41 | 2026-12-24 | Combat | The night fight is optional: a team goes to the arena when it feels like it. A new day must always be able to start without it. | Active |
| D-40 | 2026-12-24 | Restaurant | Players keep typing the bill by hand at the card terminal, and tips keep going to whoever carried the food, not to the whole team. | Active |
| D-39 | 2026-12-24 | Combat | Rewards come from clearing the arena, killing the boss and team achievements. Ordinary enemies drop no items; the Essence for a kill (D-03) stays as it is. | Active |
| D-38 | 2026-12-24 | Economy | Pacing is right for now: a team of two reaches the last area level around day 36 and owns everything after about 30 hours. A solo player gets 1.5 times the money and Reputation of a bill, so playing alone keeps up. Both may be extended or tweaked later. Numbers: [Balance](Design/Balance.md). | Active |
| D-37 | 2026-12-22 | Combat | **Enemies fight as a squad.** They predict, flank, cut off and take turns instead of swarming, so running in circles while shooting is not enough. The logic reads any map by itself, including levels with several storeys, and enemies visibly walk, leap and climb instead of gliding. | Active |
| D-36 | 2026-12-23 | Tech | **Every piece of gameplay is swappable.** Most things get skins, upgrades and other looks, so there is one interface that every class implements in its own way ("I don't need one shared look but 1 interface that every class will implemented type of thing", "so every piece of gameplay will be swappable"). It is proven on one model first, then used for everything added later. How: [Swappable](Systems/Swappable.md). | Active |
| D-35 | 2026-12-22 | Farm | Farming must be more realistic and more engaging than plant, wait and harvest, taking its lead from well-reviewed farming games. Proposed design: [Farming](Design/Farming.md). | Active |
| D-34 | 2026-12-22 | Restaurant | The restaurant becomes a detailed simulator: guests come in, order from the menu, are served and pay, and players cook food and drinks by hand from the farm's crops. The builder decides the details and asks for feedback at the end. Design: [Kitchen_Service](Design/Kitchen_Service.md). | Active |
| D-33 | 2026-12-22 | Player | Every player gets a body with an inventory, a consumables section and a hotbar. It is animated (walking, running, hand and leg movement) and other players see those animations. It fits the look of the restaurant and farm. | Active |
| D-32 | 2026-12-22 | Economy | Lots of upgrades, levels and consumables with descriptions for the farm and restaurant, bold ideas included: "maybe 20s", not 50 (read as about 20 per area). Players pick and experiment. Prices and balance come in a later pass. Full list: [Upgrades_Catalogue](Design/Upgrades_Catalogue.md). | Active |
| D-31 | 2026-12-22 | Tech | New gameplay systems may be written in C++, in one shared module (`PestPesto`). Existing Blueprints stay and call it. | Active |
| D-30 | 2026-12-22 | Tech | The project targets DirectX 12 with Shader Model 6, so Nanite draws dense models at full detail. PCs without DirectX 12 can't run the game. | Active |
| D-29 | 2026-12-22 | Art | **No blocky visuals.** Nothing the player sees is built from plain polygons: no bare engine shapes, no untextured or flat-coloured low-poly forms. The look has to be worth Unreal's performance cost. Applies to every level, prop, weapon, character and effect, and to every agent. How to meet it: [Visual quality bar](Design/VisualQuality.md). | Active |
| D-28 | 2026-12-22 | World | Work builds on the latest valley world (`L_Valley` with its terrain, rocks and vegetation). A portal in that world leads to the combat arena; no separate stand-in world. | Active |
| D-27 | 2026-12-22 | Combat | Gunplay is similar to Apex Legends: snappy, with a clear indicator on every hit. The four current guns are enough for now; more come later and may use free marketplace models. Arenas imitate the levels of the 2025 Doom game (Doom: The Dark Ages). | Active |
| D-26 | 2026-12-20 | Workflow | Every change or decision updates all affected files per `Docs/CHANGE_MAP.md`, checked by `tools/check_docs.py`. A router (`Docs/Agents/ROUTING.md`, `/route` skill) picks which role handles a request. | Active |
| D-25 | 2026-12-20 | Workflow | Docs are tool-agnostic: `AGENTS.md` is the single entry point for every AI tool (Claude, Codex, Cursor, ChatGPT and others). Design docs, system docs and role agents live in the repo under `Docs/`. | Active |
| D-24 | 2026-12-20 | Workflow | The game design is not final. Features may be added, changed or removed; docs describe the current state and changes are logged here. | Active |
| D-23 | 2026-12-18 | Background | Backdrop work moved into Unreal (Gaea 3 + Fab/Megascans + Poly Haven/ambientCG). Ready-made assets are preferred over hand modelling. Backgrounds get no ink outline. | Active |
| D-22 | 2026-12-18 | Art | Farm, restaurant and kitchen use **Soft Ink** (rich materials, rounded edges, thin warm-brown ink line #3A2418). Combat art is excluded; the owner has their own plan for it. See [ArtDirection_SoftInk](Design/ArtDirection_SoftInk.md). | Active |
| D-21 | 2026-12-18 | Art | Earlier farm and restaurant art felt too childish. Combat feel is liked. | Active |
| D-20 | 2026-12-18 | Level | Level architecture answers: Tycoon doc is the source for counts (2 starting tables). Turkey is in (placeholder Animals IV). Legendary animals get their own area later (land reserved). Both hose and watering can. Both vineyard and fishing dock. See [LevelArchitecture](Design/LevelArchitecture.md#resolved-questions). | Active |
| D-19 | 2026-12-18 | Economy | Shared bank for base upgrades and fields, plus 2 to 3 personal currencies earned by each player's tasks. Tips (day) and Essence (combat) stay separate. | Active |
| D-18 | 2026-12-18 | Economy | 7 rarity tiers for now (more may come). Replaces the 5-tier ladder in the build. | Active |
| D-17 | 2026-12-18 | Economy | No seasons, rebirths or resets, ever. Content is only added and unlocked. | Active |
| D-16 | 2026-12-18 | Economy | No crates. A default Market sells basic seeds and animals (chicken, goat, cow, bees, sheep, duck). Rare items come only from combat drops and achievements. | Active |
| D-15 | 2026-12-18 | Animals | Made-up fantasy animals come later, at higher rarities, for legendary dishes. | Active |
| D-14 | 2026-12-18 | Restaurant | The clock freezes during morning prep. Players can always cook at stations; hired NPC cooks or farmers come later as optional upgrades and never lock players out. | Active |
| D-13 | 2026-12-18 | Farm | Farming is mandatory at the start. No ingredient shop. Compost for surplus later. Paid suppliers (hired farms or organisations) may come as an optional late-game feature. | Active |
| D-12 | 2026-12-18 | Progression | The never-spent progression number is called **Reputation** (Farm & Feast's Hype). Tiers are gated by it. | Active |
| D-11 | 2026-12-18 | Co-op | Solo-only pauses are the lowest priority; the game is co-op first. | Active |
| D-10 | 2026-12-18 | Player | Players start with 1 jump. Extra jumps are an upgrade. | Active |
| D-09 | 2026-12-18 | Combat | A real enemy behaviour system comes later. | Superseded by D-37 |
| D-08 | 2026-12-17 | World | One streamed day world (restaurant + farm). Combat arenas are separate maps. | Active |
| D-07 | 2026-12-17 | Co-op | One shared team bank for up to 4 players. | Active |
| D-06 | 2026-12-17 | Economy | Money comes only from serving restaurant food. Crops and animal products cannot be sold. | Active |
| D-05 | 2026-12-17 | Animals | Animals are never killed. They give products on timers; the final growth stage is the producing adult. | Active |
| D-04 | 2026-12-17 | Economy | Tycoon-style upgrades for every section, plus an extensible power-up shop. Balancing and prices are left for later. | Active |
| D-03 | 2026-12-17 | Combat | Combat never pays bank money; it pays Blight Essence and drops. | Active |
| D-02 | 2026-12-17 | Open | Still open: Steam vs EOS; is the night fight optional. (Meat: the dock smokehouse is fish-only and there is no meat anywhere for now.) | Superseded by D-41 and D-42 |
| D-01 | 2026-12-17 | Project | UE 5.9, first-person co-op for 1 to 4 players, PC. Working title Pest & Pesto. | Active |
