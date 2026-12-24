# Systems: what is built today

One file per game system. Each describes the game **as it runs now** in the Unreal project (`Unreal/`), not the target design. The target design is in [`Docs/Design/`](../Design/) and [`Docs/GDD/`](../GDD/).

| System | File | Status |
| --- | --- | --- |
| Player, input, inventory, HUD | [Player_Inventory.md](Player_Inventory.md) | Prototype |
| Player body, animations, consumables (C++) | [Player_Body.md](Player_Body.md) | Prototype |
| Farm, crops, fields, valley map | [Farm.md](Farm.md) | Prototype |
| Animals and pens | [Animals.md](Animals.md) | Prototype |
| Kitchen, restaurant, guests | [Kitchen_Restaurant.md](Kitchen_Restaurant.md) | Written, not played yet |
| Economy, upgrades, power-ups, progression, saving | [Economy_Progression.md](Economy_Progression.md) | Prototype |
| New upgrades, consumables, job and area levels, Tips (C++) | [Upgrades.md](Upgrades.md) | Planned |
| Versions, skins and upgraded models of anything (C++) | [Swappable.md](Swappable.md) | Planned |
| World, maps, day and night | [World_DayNight.md](World_DayNight.md) | Prototype |
| Settings menu, presets, changeable keys (C++) | [Settings.md](Settings.md) | Planned |
| Night combat arena | [Combat.md](Combat.md) | Prototype |

## Rules for these files
- Keep each file under about 6 KB. If a system grows past that, split it.
- Every file has the same sections: **Where it lives, How it works, Data, How to test, Known limits, Changes**.
- When you change a system, update its file in the same PR. When you remove a feature, delete its text here (git keeps the history) and add a line to [`Docs/DECISIONS.md`](../DECISIONS.md).
- Status values: `Planned`, `Prototype`, `Playable`, `Final`, `Removed`.
