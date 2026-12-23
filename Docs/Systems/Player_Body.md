# Player body, inventory and consumables (C++)

**Status:** Prototype: installed in `BP_Farmer`, played alone and with two players in FarmValley. `BP_Farmer` also needs the farm code (`Source/PestPesto/Farm`) · **Design target:** [GDD 01](../GDD/01_World_and_Coop.md), [Soft Ink](../Design/ArtDirection_SoftInk.md). What runs today is in [Player_Inventory](Player_Inventory.md).

## Where it lives
`Unreal/Source/PestPesto/Player/`, numbers in `Unreal/Content/Data/player.json`, install script `Unreal/Content/Python/import_player.py`, characters in [`Art/Blender/Characters/Player`](../../Art/Blender/Characters/Player/README.md).

![Hotbar, consumables and backpack, drawn outside Unreal](../../Art/Blender/Characters/Player/Previews/hotbar_and_backpack.jpg)

## How it works
| Class | What it does |
| --- | --- |
| `UPestPlayerBodyComponent` | Character and colour, things in the hands, work loops, gestures, high five, using consumables, keys |
| `UPestPlayerAnimInstance` | Blends the clips: walk and run by speed and direction, turning, jumping, look up and down, and hands that work or carry while the legs walk |
| `UPestPlayerMoveComponent` | Sprint, and the upgrades for jumps, dash, float and wall jump |
| `UPestInventoryComponent` | Parent of `BPC_Inventory`, with the same functions and pins. Adds quality grades and consumable slots |
| `SPestPlayerHud` | Hotbar, consumable slots, backpack, dash and the high-five prompt |
| `APestDroppedItem` | Dropped items and items that didn't fit. The same item dropped close by joins the pile. Walk over them to pick them up |
| `UPestPlayerLook` | Data asset with one character's meshes and clips |

- **Other players see everything.** The server shares the character, colour, carried things, work and gestures. Each machine then plays the animations itself, using the movement that Unreal already shares.
- **Own view:** you see your own body and hands. Your head is hidden from your camera but still casts a shadow.
- **Work:** the server calls `SetWorkAction("Hoe")`, and `None` to stop. An unknown name plays Stir. Every machine calls `SetHandProp` for the tool.
- **Carrying:** `SetCarry` and `ClearCarry`, for plates, a tray, a crate or a tub. Hotbar and consumables are off while both hands are full.
- **Consumables:** 4 slots, 6 at most with upgrades. The item is spent when the animation ends. Sprinting, jumping or switching slots cancels it. The effect comes from `UPestEffects::UseConsumable`.
- **Grades:** 0 normal, 1 fine, 2 superb. Different grades never share a stack.

## New keys
| Key | Action |
| --- | --- |
| Left Shift | Sprint |
| Left Ctrl | Dash (upgrade) |
| Z X C G, then T and Y | Use a consumable slot |
| N | Drop one of the item in hand. With the backpack open, drop the stack on the mouse |
| Right click in the backpack | Take half a stack, or put down one |
| E near a player | High five |
| H | Wave |

## Data
`player.json`: speeds, dash, consumable slots, high five, 6 player colours. All placeholders. `PDA_Item` gets `EffectName`, `UseStyle` (names) and `UseSeconds` (float).

## To connect it in the editor
1. Compile the module. Unpack the characters into `Unreal/SourceArt/Player`, then run the steps at the top of `import_player.py`. Its `inventory()` step stops if old variables are left; remove those by hand.
2. `BP_FarmHUD`: stop drawing the hotbar. Draw the grid and tabs only on the Shop tab, and draw all tabs: it stops at 8 and Consumables is the ninth. Check that the shop opens by its name, not by its number.
3. `BP_Farmer`, `Server_UseItem` (F): when the item has an `EffectName`, call `UseConsumable` with it and take the item only if that returns true. The old boost code stays for items without one; today it uses up every item in PowerUps.
4. `BP_Farmer`: holding E or left click on a farm spot calls `StartWork`, letting go calls `StopWork`. Skip Interact when `FindHighFive` returns a player.
5. `SG_PestPesto`: save and load `SlotGrade`, `QuickItem` and `QuickCount` beside the old slot arrays.
6. Check that things stand upright in the hands (`PropUp`), and that feet don't slide.
7. Remove `BPC_PuppetAnim` from `BP_Farmer`. Customers still use it.

## How to test
- **Rules only, no Unreal needed:** compile `Tests/InventoryRulesTest.cpp` with `PEST_STANDALONE_TESTS` defined. It passed on 2026-12-22.
- **In the game, 2 players on a listen server:** each player watches the other walk, run, back up, turn, jump, hoe, carry plates, drink and high-five. Then fill the backpack, move stacks, use and cancel a consumable, and check that both players see the same.

## Known limits
- The code compiles as a game build, but nothing here has been installed or played in Unreal yet.
- No menu for picking a character. The server gives each player a free colour and the less used character; `SetLook` changes it.
- The arena character doesn't use this body yet.
- Hands don't reach for the exact spot of a pot or plant.

## Changes
- 2026-12-22: first version written.
