# Player, input, inventory and HUD

**Status:** Prototype · **Design target:** [GDD 01](../GDD/01_World_and_Coop.md), [Tycoon_Economy](../Design/Tycoon_Economy.md) (player upgrades, jumps)

## Where it lives
`Unreal/Content/Farm/` (Blueprints, `Input/IMC_Farm`, `UI/Icons`, `Character/`).

## How it works
- `BP_Farmer`: first-person Character with Enhanced Input (`Content/Farm/Input/IMC_Farm`). It line-traces 3.5 m from the camera to find interactables.
- `BP_Interactable`: parent class with `Interact(User, Inv, Slot)` and `GetPrompt(Inv)`. Anything derived from it works with E and the HUD prompt automatically.
- `BPC_Inventory` is a child of the C++ `UPestInventoryComponent` (`Source/PestPesto/Player`), which holds the slots, quality and quick slots. The moving body is described in [Player_Body](Player_Body.md).
- `BPC_Inventory`: component on the farmer. 36 slots (0 to 8 are the hotbar), stacks up to 64. Functions: `AddItem`, `GetSelectedItem`, `IsSeed`, `ConsumeSelected`, `ClickSlot`, `CycleSelected`. Item ids come from `DA_GameData.Items` (see [Economy_Progression](Economy_Progression.md)).
- `BP_FarmHUD`: draws text, station menu (`DrawStation`), recipe book (`DrawRecipeBook`), shop (`ShopLayout`, `DrawShop`), power-up list (`DrawBoosts`) and the journal. It is a Canvas HUD, not UMG.
- Customers use the older segmented body in `Content/Farm/Character/Rig`, animated by `BPC_PuppetAnim`.
- Multiplayer: the server owns all game state. Players act through RunOnServer events on `BP_Farmer`: `Server_Interact`, `Server_ClickSlot`, `Server_StationClick`, `Server_StationFill`, `Server_ShopBuy`, `Server_Upgrade`, `Server_UseItem`.

## Controls (day side)
| Key | Action |
| --- | --- |
| W A S D, mouse | Move and look |
| Space | Jump |
| E or left click | Interact: plant, harvest, buy a field, take an order, serve, open a station |
| 1 to 9, Q / R, mouse wheel | Select hotbar slot |
| Tab or I | Inventory (tabs filter by category; last tab is the Shop) |
| B | Recipe book |
| U | Upgrade what you're looking at |
| F | Use the selected power-up for the whole team |
| J | Journal (collection, achievements, stats) |
| V | First / third person |
| Shift | Run |
| Z, X, C, G | Use the consumable in that quick slot |
| Right click in the backpack | Take half a stack, or put down one |
| N | Drop one of the held item, or the stack on the mouse |
| H | Wave |
| K | Upgrade board, see [Upgrades](Upgrades.md) |
| Escape or F10 | Settings menu (only F10 in the editor). Keys can be changed there; this table lists the normal ones. See [Settings](Settings.md) |
| In the restaurant | Keys for cooking, serving and paying are in [Kitchen_Restaurant](Kitchen_Restaurant.md#how-it-works) |

## Data
Start inventory: 8 seeds of each crop. Inventory categories come from `DA_GameData.Categories`.

## How to test
Open `Content/Valley/Maps/L_Valley`, Play with 2 players (listen server). Check E prompts, hotbar switching, Tab inventory click-to-move, and that the second player sees the same world.

## Known limits
- The player starts with a double jump in the arena; the design says 1 jump, extra jumps as upgrades (not built yet).
- In an editor test, a player who left and came back in the same session got the starting items again, not what they carried. Not checked in a real build.
- Recompiling a Blueprint while Play is running crashed the editor once: stop Play before editing.

## Changes
- 2026-12-24: settings menu written; the hotbar shows the player's own keys and can be resized. Not run in Unreal yet.
- 2026-12-23: the C++ inventory, moving body, consumable slots, splitting and dropping are in the game.
- 2026-12-22: C++ replacement for the body, inventory and hotbar written, not connected yet ([Player_Body](Player_Body.md)).
- 2026-12-18: WASD bug fixed (PR 16). `BP_Interactable` replaced cast chains in `BP_Farmer`.
