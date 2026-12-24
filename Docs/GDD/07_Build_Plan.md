# 07 — Build plan

The Unreal project lives on the team's Windows PC (editor work goes through the Unreal MCP); this repo holds art
sources and this design. Prefix everything `Pest`. C++ for core systems that need replication, Blueprints for content.

## Shared framework (build first; everything else depends on it)
| Piece | Class / asset | Notes |
|---|---|---|
| Game mode / state | `APestGameMode`, `APestGameState` | GameState holds bank, time of day, rating, Blight meter (replicated) |
| Player | `APestCharacter`, `APestPlayerController`, `APestPlayerState` | FP body, hotbar, interaction trace |
| Interaction | `IPestInteractable` + `UPestInteractComponent` | Server RPC, prompt text, hold duration |
| Items | `DT_Items` (`FPestItemRow`), `UPestInventoryComponent` | Hotbar, backpack, pantry all use the same component |
| Bank | `UPestBankComponent` on GameState | `TrySpend(Amount, Reason)`, `Deposit` only from `UPestCustomerComponent` |
| Modifiers | `UPestModifierSubsystem`, `EPestStat` | Upgrades, power-ups and legendaries all write here |
| Time | `APestTimeOfDay` | Clock, open/close events, night trigger |
| Save | `USG_TeamWorld`, `UPestSaveSubsystem` | Host-only save/load |

## Data tables (each system is data-driven so content is a new row)
`DT_Items`, `DT_Crops`, `DT_Animals`, `DT_Recipes`, `DT_Stations`, `DT_Upgrades`, `DT_PowerUps`,
`DT_Weapons`, `DT_Enemies`, `DT_Waves`, `DT_LegendaryDrops`, `DT_Achievements`.

## Systems and suggested threads (can run in parallel once the framework compiles)
| Thread | Scope | Depends on |
|---|---|---|
| Core framework + co-op | Everything in the table above, session create/join, listen server | — |
| Farm and animals | `APestPlot`, `APestAnimal`, pens, mill/press, watering, timers, Blight infection visuals | framework |
| Kitchen | `APestStation` subclasses, recipe state machine, plating, sink | framework, items |
| Restaurant | `APestCustomer` AI (seat, order, eat, pay), tables, bubbles, rating, daily report, NPC staff | kitchen |
| Economy + UI | Upgrade boards, power-up shop, ledger, HUD, inventory UI, recipe book | modifiers |
| Combat | Weapon component + gun feel, 4 guns, 4 enemies, Director, waves, arena map, revive | framework |
| Legendaries + achievements | Drop tables, legendary variants of crops/animals/dishes, skins, achievement tracker | all above |

## Definition of done for v0.1 (first playable)
1. 2 players can join, plant and harvest tomatoes/basil, collect eggs and milk.
2. They cook Caprese and Tomato soup, serve 4 tables of guests, and the bank goes up.
3. They buy one upgrade per track type and one power-up.
4. At night they enter the Cellar arena with Warden + one gun, clear 5 waves incl. the Broodmother, and get a legendary roll.

## Open questions for the person
- How do friends connect over the internet? No Steam release is planned ([D-42](../DECISIONS.md)), so the choice is open: Epic Online Services, Steam without a release, or a direct address.
- Meat dishes: add a village supplier (costs bank money) or keep the menu meat-free?
- The night fight is optional ([D-41](../DECISIONS.md)). Does skipping it still cost something (the Blight in [05](05_Combat.md#why-fight), not built), or nothing at all?
