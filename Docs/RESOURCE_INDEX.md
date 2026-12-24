# Resource index

Look up your task, read only what the row points to. Keep this to one page: when a file moves or a system is added or removed, update the row in the same PR.

## Game systems (what's built)
| Task | Read | Unreal content |
| --- | --- | --- |
| Movement, input, interaction, inventory, HUD | [Systems/Player_Inventory](Systems/Player_Inventory.md) | `Content/Farm/Blueprints` (`BP_Farmer`, `BPC_Inventory`, `BP_FarmHUD`), `Content/Farm/Input` |
| Crops, plots, buying fields | [Systems/Farm](Systems/Farm.md) | `BP_FarmPlot`, `BP_FieldSection`, `Content/Farm/Crops`, `Content/Data/farm_crops.json`, C++ in `Source/PestPesto/Farm` |
| Player characters, animations, consumable slots, sprint and dash (C++) | [Systems/Player_Body](Systems/Player_Body.md) | `Unreal/Source/PestPesto/Player`, `Content/Python/import_player.py` |
| Animal pens and products | [Systems/Animals](Systems/Animals.md) | `BP_AnimalPen`, `Content/Animals` |
| Cooking, drinks, guests, serving, menu | [Systems/Kitchen_Restaurant](Systems/Kitchen_Restaurant.md) | C++ in `Unreal/Source/PestPesto/Restaurant`, data in `Content/Data/restaurant_data.json`, map setup in `Content/Python/setup_restaurant.py` |
| Bank, upgrades, power-ups, rewards, achievements, saving | [Systems/Economy_Progression](Systems/Economy_Progression.md) | `Content/Farm/Data`, `Content/Progression` (`BFL_Progression`) |
| Upgrades, consumables, job and area levels, Tips (C++, not in the game yet) | [Systems/Upgrades](Systems/Upgrades.md) | `Source/PestPesto/Effects`, `Content/Data/upgrades.json` |
| Skins, upgraded models, any thing with several versions (C++, not in the game yet) | [Systems/Swappable](Systems/Swappable.md) | `Source/PestPesto/Swap`, `Content/Python/setup_variants.py` |
| Settings menu, graphics presets, key changes, volume | [Systems/Settings](Systems/Settings.md) | `Content/Data/settings.json`, `Source/PestPesto/Settings`, `tools/settings` |
| Maps, day/night clock, Arena Gate | [Systems/World_DayNight](Systems/World_DayNight.md) | `BP_DayNight`, `BP_ArenaGate`, `Content/Farm/Maps` |
| Guns, enemies, waves, revive | [Systems/Combat](Systems/Combat.md) | `Content/Combat` |
| How enemies think and move, tactics simulator | [Systems/Combat](Systems/Combat.md) "How enemies think and move" | `Unreal/Source/PestPesto/*/Combat`, `tools/tactics_sim` |
| Find any asset path | `Generated/CONTENT_INDEX.md` (run `python tools/gen_content_index.py`) | |

## Design (where it's heading)
| Task | Read |
| --- | --- |
| Why something is the way it is | [DECISIONS](DECISIONS.md) |
| What to update after a change or decision | [CHANGE_MAP](CHANGE_MAP.md), then `python tools/check_docs.py` |
| Which agent should do a task | [Agents/ROUTING](Agents/ROUTING.md) (`/route` in Claude Code) |
| Game overview, pillars, the day | [GDD.md](GDD.md) |
| Prices, pacing targets, how the numbers were balanced | [Design/Balance](Design/Balance.md), then `python tools/balance/run.py` |
| Growing crops: soil, care, quality, crop list | [Design/Farming](Design/Farming.md) |
| Farm and animal design | [GDD/02](GDD/02_Farm_and_Animals.md), [Design/Restaurant_Farming](Design/Restaurant_Farming.md) "farming design" |
| Restaurant and kitchen design | [Design/Kitchen_Service](Design/Kitchen_Service.md), short version in [GDD/03](GDD/03_Kitchen_and_Restaurant.md); staff and decoration in [Design/Restaurant_Farming](Design/Restaurant_Farming.md) "restaurant design" |
| Currencies, rarity, buy-pads, power-ups, player upgrades | [Design/Tycoon_Economy](Design/Tycoon_Economy.md) (open the heading you need) |
| Full list of upgrades, levels and consumables | [Design/Upgrades_Catalogue](Design/Upgrades_Catalogue.md) (generated) |
| Combat design | [GDD/05](GDD/05_Combat.md), [GDD/06](GDD/06_Legendaries_and_Achievements.md) |
| Valley layout, coordinates, building sizes, kitchen stations K01 to K17 | [Design/LevelArchitecture](Design/LevelArchitecture.md) (open the heading you need) |
| UE5 level setup (World Partition, data layers, slots) | [Design/LevelArchitecture: UE5 level setup](Design/LevelArchitecture.md#ue5-level-setup) |
| Look of farm, restaurant, kitchen; palette; ink line; master material | [Design/ArtDirection_SoftInk](Design/ArtDirection_SoftInk.md) |
| How good anything visible must look (no blocky visuals) | [Design/VisualQuality](Design/VisualQuality.md) |
| Performance budget | [`Unreal/AGENTS.md`](../Unreal/AGENTS.md) |

## Making assets
| Task | Read |
| --- | --- |
| Build a Blender asset (props, crops, animals, guns) | [`Art/Blender/README.md`](../Art/Blender/README.md), `Art/Blender/Scripts/`, the asset folder README |
| What assets exist or are planned | [`Art/Blender/ASSET_LIST.md`](../Art/Blender/ASSET_LIST.md), [`Art/Blender/Animals/README.md`](../Art/Blender/Animals/README.md) |
| Textures, sounds, rigs from outside | [Tools](Tools.md), then log in [CREDITS](CREDITS.md) |

## Reference knowledge (external)
| Need | Go to |
| --- | --- |
| Data-driven items, recipes, upgrades | Game Programming Patterns: [Type Object](https://gameprogrammingpatterns.com/type-object.html) |
| Rewards, achievements, tycoon events | Game Programming Patterns: [Observer](https://gameprogrammingpatterns.com/observer.html), [Event Queue](https://gameprogrammingpatterns.com/event-queue.html) |
| Components on actors | Game Programming Patterns: [Component](https://gameprogrammingpatterns.com/component.html) |
| Blockouts and flow | [The Level Design Book](https://book.leveldesignbook.com/) |
| Enemy pathfinding | [Red Blob Games: A*](https://www.redblobgames.com/pathfinding/a-star/introduction.html) |
| Accessibility checklist | [Game Accessibility Guidelines](https://gameaccessibilityguidelines.com/full-list/) |
| Unreal editor Python, MCP | [Epic: Python scripting](https://dev.epicgames.com/documentation/en-us/unreal-engine/scripting-the-unreal-editor-using-python), [Epic: Unreal MCP](https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-mcp-in-unreal-editor) |
