# Settings menu

**Status:** Planned (written and checked outside Unreal, not compiled there yet) · **Decision:** D-39

## Where it lives
- `Unreal/Content/Data/settings.json`: every page, row, choice, preset and key. Most changes need only this file.
- `Unreal/Source/PestPesto/Settings/`: `SettingsCore` (rules, no Unreal), `PestSettings` (saves and applies), `PestGameViewport` (keys, mouse, frame counter), `PestSettingsMenu` (the screen).
- `Unreal/Content/Python/setup_settings.py`: makes the sound groups in `Content/Audio`.
- `Config/DefaultEngine.ini`: `GameViewportClientClassName`, and Lumen off in the finished game, as in the editor.

## How it works
- **Escape** or **F10** opens it. In the editor Escape stops the game, so use F10. Close the backpack or shop first. The game goes on behind the menu, because it is co-op. A Blueprint can call `OpenSettings`.
- **Presets:** `Standard` is the look the game is tested with (all quality groups 1, Lumen off, 100% resolution). `Light` is for graphics inside the processor, and the first start of a finished game picks it there. `High` and `Ultra` go above Standard. A changed row means that no preset is lit.
- **Graphics rows** set console variables. `null` gives a variable back to its quality group, so every choice of a row names the same variables.
- **Other rows** have a `use` that `PestSettings.cpp` or `PestGameViewport.cpp` handles.
- **Keys:** the viewport turns the pressed key into the one the game listens to, so Blueprints, Enhanced Input and C++ keep their normal keys. Choosing a key that is taken swaps the two. A key may do one thing by day and another in the arena.
- **Hints on screen** must ask for the player's key: `GetKeyText(E)` in Blueprint, `UPestSettings::KeyText` in C++.
- **New window** settings go back after 15 seconds unless the player keeps them.
- Everything is per PC, never replicated. Only values that differ from normal are saved, in `GameUserSettings.ini` under `[PestPesto.Settings]`.
- In the editor, graphics stay as they are until someone changes a graphics row or preset. That change lasts until the editor restarts.

## Data
| Preset | Resolution | Shadows | Shadow distance | Textures | Clouds | Other groups |
| --- | --- | --- | --- | --- | --- | --- |
| Light | 65% | Low | Near | Medium | Off | Low |
| Standard | 100% | Medium | Normal | Medium | On | Medium |
| High | 100% | High | Normal | High | On | High |
| Ultra | 100% | Ultra | Far | Ultra | On | Ultra |

New gameplay key: add it to `keys`. New sound: add it to a group in `setup_settings.py`.

## How to test
- Without Unreal: `python tools/settings/check_settings.py`.
- Once in the editor: `import setup_settings; setup_settings.run()`, then restart the editor.
- In Play: F10, go through every page, move Use to another key and try it at a plot, a stove and in the arena. `Pest.Settings` in the console logs every value and the console variables behind it.
- In a finished game: first start on a PC with integrated graphics, window modes, frame limit, saving.

## Known limits
- Never compiled or run in Unreal. Preset values are estimates until the frame rate work measures them.
- The Blueprint HUDs (farm prompts, arena hints) still show the normal letters until they use `GetKeyText`.
- No music slider, because there is no music. No gamepad support in the game at all.
- Hotbar size changes only the C++ hotbar, not the text of the Blueprint HUDs.
- The ink outline row shows only in levels that use `PP_SoftInk`.

## Changes
- 2026-12-24: first version.
