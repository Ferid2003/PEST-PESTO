# Change map: what to update when something changes

Every agent, tool and person follows this before opening a PR. Find each kind of change your work made (usually more than one row applies), and update **every** file in its row in the same PR. If a file in the row doesn't mention the changed thing, leave it alone.

Run `python tools/check_docs.py` before you push. It catches the mechanical misses (broken links, stale generated files, content changed without a system doc). It can't judge meaning, so this table is still the rule.

## The rule in one line
> A decision or change is not done until every doc that describes it says the same thing. The newest `Active` row in `Docs/DECISIONS.md` wins; fix every other doc to match it.

## Decisions and design
| Change | Update |
| --- | --- |
| The owner makes any design decision | `Docs/DECISIONS.md` (new row; mark replaced rows `Superseded by D-nn`), then every row below that applies |
| A feature is **added** to the design | The GDD page or `Docs/Design/*` file for its area; `Docs/RESOURCE_INDEX.md` if it needs a new lookup row |
| A feature is **changed** in the design | Its GDD page or `Docs/Design/*` section; the system doc's **Known limits** (the build now differs from the design); role briefs in `Docs/Agents/` that mention it |
| A feature is **removed** from the design | Delete its text from GDD, `Docs/Design/*` and `Docs/Systems/*` (git keeps history); remove it from `Docs/RESOURCE_INDEX.md`; mention in the PR what build work removal needs |
| A design rule changes (money, animals, currencies, co-op, jumps...) | `Docs/DECISIONS.md`; `Docs/GDD.md` "Fixed design rules" if listed there; `AGENTS.md` "Rules that always apply" if listed there; every design and system doc that states the old rule (search for it) |
| Numbers rebalanced (prices, timers, counts) | The data file or asset; run `python tools/balance/run.py`; `Docs/Design/Balance.md` when a target or result moves; the system doc's **Data** section and any design doc that quotes the number |
| Level layout, coordinates, building sizes | `Docs/Design/LevelArchitecture.md`; `Docs/Systems/World_DayNight.md` or the system whose area moved; drawings source if a drawing changed |

## Art and assets
| Change | Update |
| --- | --- |
| **Art style** changes (palette, outline, materials, lighting, which areas use it) | `Docs/DECISIONS.md`; `Docs/Design/ArtDirection_SoftInk.md` (or a new style file, and delete the old one); `Docs/Design/VisualQuality.md` if the minimum quality changes; `AGENTS.md` rule 8; `Docs/Agents/asset-artist.md`, `level-terrain.md` and `ui-ux.md` where they name the style; `Docs/RESOURCE_INDEX.md` "Look of..." row; then run `python tools/sync_agents.py` |
| New or changed 3D asset | Asset folder README and `Art/Blender/ASSET_LIST.md` (or `Animals/README.md`); if imported into Unreal, regenerate `Docs/Generated/CONTENT_INDEX.md` |
| Third-party file added (texture, sound, rig, model) | `Docs/CREDITS.md` |
| Asset rigged or animated | Asset README rig notes; the system doc that uses it (Known limits no longer says "unrigged") |

## Build (Unreal)
| Change | Update |
| --- | --- |
| Gameplay behaviour added or changed | That system's `Docs/Systems/*.md`: How it works, Data, How to test, Known limits, Changes (dated line) |
| Controls or keys changed | `Docs/Systems/Player_Inventory.md` controls table (and `Combat.md` for arena keys); the `keys` list in `Unreal/Content/Data/settings.json` |
| Setting, preset or sound group added or changed | `Unreal/Content/Data/settings.json`, then `python tools/settings/check_settings.py`; `Docs/Systems/Settings.md` |
| Blueprint, data asset or map added, renamed, moved or deleted | Its system doc; `Docs/RESOURCE_INDEX.md` if it is listed there; regenerate `Docs/Generated/CONTENT_INDEX.md` |
| Upgrade, consumable, job level or area level added or changed | `Unreal/Content/Python/upgrade_catalog.py`, then `python tools/check_upgrades.py --write` and `python tools/check_systems.py`; `Docs/Systems/Upgrades.md` if a rule changed |
| Version or skin added, or a thing made swappable | `Unreal/Content/Python/setup_variants.py` or the class that implements it; the Data table in `Docs/Systems/Swappable.md` |
| New game system | New `Docs/Systems/<Name>.md` from the same sections; row in `Docs/Systems/README.md` and `Docs/RESOURCE_INDEX.md` |
| Feature removed from the build | Delete it from its system doc (keep one dated line under Changes); regenerate the content index |
| Bug fixed that the doc described wrongly | Correct the system doc |
| Performance budget or hardware changes | `Unreal/AGENTS.md` |
| Plugins, engine version, MCP setup | `Unreal/README.md`, `Unreal/AGENTS.md`, `AGENTS.md` "The project" |

## Workflow, tools and agents
| Change | Update |
| --- | --- |
| A role is added, renamed, split or removed | `Docs/Agents/<role>.md`; `Docs/Agents/README.md`; `Docs/Agents/ROUTING.md`; `AGENTS.md` roles table; then `python tools/sync_agents.py` |
| A role's reading list or scope changes | `Docs/Agents/<role>.md` front matter and body; `ROUTING.md` if what it owns changed; `python tools/sync_agents.py` |
| Tool or library adopted or dropped | `Docs/Tools.md`; `Docs/RESOURCE_INDEX.md` if it serves a task; role briefs that name it |
| Workflow step changes | `Docs/Workflow.md`; `AGENTS.md` if it changes a rule |
| A doc is moved or renamed | Every link to it (`python tools/check_docs.py` lists broken ones); `Docs/README.md`; `Docs/RESOURCE_INDEX.md` |

## PR description
List the rows from this map that your change hit, and the files you updated for each. A reviewer should be able to tick them off.
