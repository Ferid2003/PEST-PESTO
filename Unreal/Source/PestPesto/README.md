# PestPesto C++ module

One module for all new gameplay code. Existing Blueprints stay and call it.

| Folder | System | Include as |
| --- | --- | --- |
| `Effects/` | Upgrades, consumables, job levels, currencies | `"Effects/PestEffects.h"` |
| `Swap/` | The interface every swappable thing implements | `"Swap/PestSwappable.h"` |
| `Restaurant/` | Kitchen, guests, service | `"Restaurant/X.h"` |
| `Farm/` | Plots, animals, mills | `"Farm/X.h"` |
| `Player/` | Body, inventory, quick slots | `"Player/X.h"` |
| `Settings/` | Settings menu, presets, key changes. Hints on screen use `KeyText` | `"Settings/PestSettings.h"` |
| `Public/Combat`, `Private/Combat` | Enemy tactics | `"Combat/X.h"` |

- Stay in your folder. The build files, `PestPesto.h/.cpp` and the `.uproject` entry have one owner (the upgrades work). Ask there for a new module dependency.
- Classes start with `UPest`, `APest` or `FPest`. Log with `LogPest` from `"PestPesto.h"`. Mark classes other folders use with `PESTPESTO_API`.
- Each file compiles on its own (`bUseUnity = false`), so include what you use.
- Tunable numbers go in JSON under `Content/Data/`, which is packaged as is, not in code.
- The server owns state. Only replicate what clients need.

## Building on a PC
Needs Visual Studio 2022 Build Tools with C++ (MSVC 14.44.35211 or newer), a Windows 10 SDK and the **.NET Framework 4.8 SDK** component. Without the last one the editor target stops with "Could not find NetFxSDK install dir". Build `PestPestoEditor Win64 Development` with the editor closed.
- In `GetLifetimeReplicatedProps`, name the parameter `OutLifetimeProps`; the `DOREPLIFETIME` macros use that name.
- Declare exported static members one per line (error C2487), and give `FString::Printf` a literal format, not a `?:`.
