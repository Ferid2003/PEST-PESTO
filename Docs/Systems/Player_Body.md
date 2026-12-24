# Player body, inventory and consumables (C++)

**Status:** Prototype: installed in `BP_Farmer`, played alone and with two players in FarmValley (2026-12-23) · **Design target:** [GDD 01](../GDD/01_World_and_Coop.md), [Soft Ink](../Design/ArtDirection_SoftInk.md). What runs today is in [Player_Inventory](Player_Inventory.md).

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
| `UPestBagSubsystem` | Keeps every player's bag, by player and not by join order, and saves it |
| `APestDroppedItem` | Dropped items and items that didn't fit. The same item dropped close by joins the pile. Walk over them to pick them up |
| `UPestPlayerLook` | Data asset with one character's meshes and clips |

- **Other players see everything.** The server shares the character, colour, carried things, work and gestures. Each machine then plays the animations itself, using the movement that Unreal already shares.
- **Own view:** you see your own body and hands. Your head is hidden from your camera but still casts a shadow.
- **Work:** the server calls `SetWorkAction("Hoe")`, and `None` to stop. An unknown name plays Stir. Every machine calls `SetHandProp` for the tool.
- **Carrying:** `SetCarry` and `ClearCarry`, for plates, a tray, a crate or a tub. Hotbar and consumables are off while both hands are full.
- **Consumables:** 4 slots, 6 at most with upgrades. The item is spent when the animation ends. Sprinting, jumping or switching slots cancels it. The effect comes from `UPestEffects::UseConsumable`.
- **Grades:** 0 normal, 1 fine, 2 superb. Different grades never share a stack.

### Whose bag is it
- A bag belongs to a player, not to a pawn or a join order. It survives arena trips, leaving and coming back, and restarts. Save slot: `PestPestoBags`, separate from `PestPesto`. Delete both for a fresh start.
- **Who is who:** the online account when someone is signed in. Otherwise the player's own computer makes an id once (slot `PestPestoPlayer`) and tells the server when joining.
- A player whose connection dropped can come back at once: they get the bag, and the lost pawn lets go of it.
- Two players on one computer share that id. The editor's test players get a number behind it, and a second game on the host's computer gets `-same2`.
- `BPC_Progression` calls `SaveBags` when it saves, so farm and bags are from the same moment. Bags from older saves are offered once with `OfferOldBag`.

## New keys
| Key | Action |
| --- | --- |
| Left Shift | Sprint |
| Left Ctrl | Dash (upgrade) |
| Z X C G, then T and Y | Use a consumable slot |
| N | Drop one of the item in hand. With the backpack open, drop the stack on the mouse |
| Right click in the backpack | Take half a stack, or put down one |
| E near a player | High five (upgrade) |
| H | Wave |

## Data
`player.json`: speeds, dash, consumable slots, high five, 6 player colours. All placeholders. `PDA_Item` gets `EffectName`, `UseStyle` (names) and `UseSeconds` (float).

## What is connected in the Blueprints
- `BPC_Inventory` is a child of `UPestInventoryComponent`. Its start items are the default values of its slots.
- `BP_Farmer` has `PlayerBody`, `PlayerMove` and `FarmWork`. Walking is 450 cm/s, running about 650. Holding E or left click on a farm spot calls `StartWork`, letting go calls `StopWork`. E skips Interact when `FindHighFive` returns a player. `BPC_PuppetAnim` is only on the customers now.
- `Server_UseItem` (F): an item with an `EffectName` goes through `UseConsumable` and is only taken when that works. Items without one still run the old boost code.
- `BP_FarmHUD` draws the grid and tabs on the Shop tab only. The C++ screen draws the rest.
- `SG_PestPesto` also saves grades and quick slots. Older saves still load.
- `PestFarmWorkComponent` is in `Source/PestPesto/Farm`, so `BP_Farmer` doesn't load without that folder.
- To import the characters again, run `export.py`, put its output in `Unreal/SourceArt/Player` and follow the top of `import_player.py`.

## How to test
- **Rules only, no Unreal needed:** compile `Tests/InventoryRulesTest.cpp` with `PEST_STANDALONE_TESTS` defined. It passed on 2026-12-23.
- **In the game, 2 players on a listen server:** each player watches the other walk, run, back up, turn, jump, hoe, carry plates, drink and high-five. Then fill the backpack, move stacks, use and cancel a consumable, and check that both players see the same.

## Known limits
- Items lose their quality when they go into an old kitchen station and come back.
- The consumable shows in the hand while it is used. Not tried in the game yet.
- In first person the held item only shows when you look down.
- Not tested: pressing Shift by hand (running was switched on by a script), turning on the spot, upgrades that add slots, dash, float and wall jump.
- No menu for picking a character. The server gives each player a free colour and the less used character. `SetLook` or `Pest.Swap Player.Outfit Lucia_Sea` changes it, and the choice is saved ([Swappable](Swappable.md)). Not tried in the game yet. Renaming a colour in `player.json` loses the choices that use it.
- The arena character doesn't use this body yet.
- Hands don't reach for the exact spot of a pot or plant.

## Changes
- 2026-12-24: bags are matched to the player. This fixes the start items after rejoining, and the host coming home from the arena with the other player's bag (written, not compiled yet).
- 2026-12-24: `FindItem` prefers the new consumable when an old power-up has the same name (`LuckyHarvest`, `BountifulBarn`). `DA_Item_Animal_Milk` is called `SheepMilk` (not compiled yet).
- 2026-12-23: character and colour go through `IPestSwappable`, and the consumable in use shows in the hand (written, not compiled yet).
- 2026-12-23: installed in the game. Stacks can be split and items dropped.
- 2026-12-22: first version written.
