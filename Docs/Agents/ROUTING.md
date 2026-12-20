# Routing: which agent handles a request

Used by the `/route` skill and by any LLM asked "who should do this?". Give one **lead** role, add **helper** roles only when they own a real part of the work, and list them in the order they should run.

## How to route
1. Name what the request changes: design, gameplay behaviour, a bug, a level, an asset, an animation, UI, or the docs and workflow.
2. Pick the lead from the table. The lead owns the request end to end and hands parts to helpers.
3. Design first: if the request changes how the game should work and `Docs/DECISIONS.md` or the design docs don't already say so, `game-design` runs first and the owner decides. Then the builder runs.
4. Bugs go to `debugger`, even in a system another role built. "It doesn't work like it should" is a bug; "make it work differently" is a feature.
5. If two roles fit equally, pick the one that edits the most files and name the other as helper.
6. If nothing fits, say so and suggest a new role (see `Docs/CHANGE_MAP.md`, workflow section).

## Who owns what
| Request is about | Lead | Usual helpers |
| --- | --- | --- |
| New or changed gameplay (mechanics, abilities, interactions, co-op, economy logic, saving) | `feature-dev` | `game-design` (if design is new), `ui-ux` (new UI), `animation-rigging` (new moves) |
| Something broken, crashing, wrong, desynced between players | `debugger` | the role that owns the system, only if the fix needs new work |
| Adding, changing or removing a feature *on paper*, balancing, rules, decisions | `game-design` | none |
| Map layout, terrain, backdrop, foliage, lighting, streaming, blockout, performance of a level | `level-terrain` | `asset-artist` (new props) |
| Rigs, skeletons, animations, first-person hands, retargeting | `animation-rigging` | `asset-artist` (mesh fixes) |
| 3D models, materials, textures, sounds, importing art | `asset-artist` | `animation-rigging` (if it must move) |
| HUD, menus, inventory screens, prompts, bubbles, icons, accessibility | `ui-ux` | `feature-dev` (if it needs new game state) |
| Art style changes (the look as a whole) | `game-design` (logs the decision, updates docs) | `asset-artist`, `level-terrain`, `ui-ux` to apply it |

## Examples
| Request | Route |
| --- | --- |
| "Let the player double jump" | Design already says extra jumps are a player upgrade (D-10, Tycoon_Economy "Jumps"). **Lead `feature-dev`**; helper `ui-ux` for the upgrade screen. If the request means "everyone always double jumps", `game-design` first, since that contradicts D-10. |
| "Crops don't grow for the second player" | **`debugger`** (Farm system, replication). |
| "Add a goat pen" | **`feature-dev`** (new pen kind); helpers `asset-artist` (goat import, model exists) and `animation-rigging` if it should move. |
| "Remove the fishing dock" | **`game-design`** (decision, delete from LevelArchitecture and Tycoon docs); then `level-terrain` if anything was built. |
| "Make the farm look like autumn" | **`level-terrain`** (lighting, foliage); `asset-artist` for new textures. |
| "Switch the art style to cel shading" | **`game-design`** first (decision + docs per CHANGE_MAP), then `asset-artist`, `level-terrain`, `ui-ux`. |
| "The recipe book is hard to read" | **`ui-ux`**. |
| "Rig the cow and give it a walk cycle" | **`animation-rigging`**. |
| "Model a wood-fired pizza peel" | **`asset-artist`**. |
| "How much should a field cost?" | **`game-design`** (balancing). |

## Answer format
```
Lead: <role>  (Docs/Agents/<role>.md)
Helpers: <role> for <part>, ... | none
Why: <one sentence, citing a decision or doc if one applies>
Brief for the lead: <5 lines: goal, in scope, out of scope, acceptance test, systems touched>
Start it: Claude Code -> "use the <role> agent: <brief>" | Cursor -> @<role> | Codex/other -> "Act as Docs/Agents/<role>.md: <brief>" | ChatGPT -> python tools/agent_context.py <role> --system <System>
```
