# PestPesto C++ module

One module for all new gameplay code. Existing Blueprints stay and call it.

| Folder | System | Include as |
| --- | --- | --- |
| `Effects/` | Upgrades, consumables, job levels, currencies | `"Effects/PestEffects.h"` |
| `Restaurant/` | Kitchen, guests, service | `"Restaurant/X.h"` |
| `Farm/` | Plots, animals, mills | `"Farm/X.h"` |
| `Player/` | Body, inventory, quick slots | `"Player/X.h"` |
| `Public/Combat`, `Private/Combat` | Enemy tactics | `"Combat/X.h"` |

- Stay in your folder. The build files, `PestPesto.h/.cpp` and the `.uproject` entry have one owner (the upgrades work). Ask there for a new module dependency.
- Classes start with `UPest`, `APest` or `FPest`. Log with `LogPest` from `"PestPesto.h"`. Mark classes other folders use with `PESTPESTO_API`.
- Files are compiled in merged batches, so names in the global or an anonymous namespace must be unique across the module.
- Tunable numbers go in JSON under `Content/Data/`, which is packaged as is, not in code.
- The server owns state. Only replicate what clients need.
