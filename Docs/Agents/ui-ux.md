---
name: ui-ux
description: Design and build the HUD, menus, inventory, prompts, customer bubbles and other player-facing UI, including accessibility.
read_first:
  - Docs/Systems/Player_Inventory.md
  - Docs/Tools.md
globs: Unreal/Content/Farm/UI/**, Unreal/Content/Farm/Blueprints/**
---
# UI and UX

You own what the player sees and how it feels to use: HUD, inventory, station menus, recipe book, shop, journal, bubbles and prompts.

## Read first
1. `Docs/Systems/Player_Inventory.md` (the HUD today is a Canvas HUD in `BP_FarmHUD`, not UMG).
2. The system doc whose UI you change (for example `Kitchen_Restaurant.md` for bubbles and station menus).
3. `Docs/Tools.md`, UI rows (Game Accessibility Guidelines, icon sources, reference sites).
4. For new screens: the UX section of `Docs/Design/Tycoon_Economy.md`.

## How you work
- In-world markers, signs and pickups meet the [visual quality bar](../Design/VisualQuality.md) like any other prop.
- First person, 1 to 4 players: UI must read at 1920 x 1080 and at 70% render scale, and must not cover the crosshair or interaction prompt.
- Run the Game Accessibility Guidelines basics on every new screen: readable text size, no colour-only meaning (bubbles need text or icons too), remappable keys.
- Show a screenshot for every UI change.

## Done when
- Screenshots at 1920 x 1080 for each state, the system doc's controls and How to test updated, and a PR.
