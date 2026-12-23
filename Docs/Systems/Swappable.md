# Swappable things (versions, skins, upgraded models)

**Status:** Planned: the C++ is written but not compiled or played yet · **Decision:** D-36

Every piece of gameplay can have several versions of itself. A version can change the look, the stats and the behaviour. There is one interface, `IPestSwappable`, and each class implements it in its own way.

## Where it lives
| File | What |
| --- | --- |
| `Unreal/Source/PestPesto/Swap/PestSwappable.h` | The interface, `FPestVariant` and the functions to call (`UPestSwap`) |
| `.../Swap/PestSwapSubsystem.h/.cpp` | Loads, saves and checks choices, on the server |
| `.../Swap/PestModelVariants.h/.cpp` | Ready-made implementation for things built from static meshes |
| `.../Effects/EffectsCore.h` | The rules (`IsUnlocked`, `PickVariant`) in plain C++, and the saved choices |
| `Unreal/Content/Python/setup_variants.py` | Makes the version assets and adds the component to Blueprints |

## How it works
The interface has four functions, for C++ and Blueprint:

| Function | What the class does |
| --- | --- |
| `GetSwapName` | Gives its name in the save, such as `Gun.Maw`. Things with the same name and the same holder swap together |
| `GetVariants` | Lists its versions, from the first to the best. The first needs nothing |
| `GetVariant` | Says which one is in use. It has to be known on every machine, so the class replicates it |
| `SetVariant` | Server: becomes that version, and changes its own look, stats and behaviour |

- **Register** in `BeginPlay` with `UPestSwap::Register(this)` when players choose the version. The server then sets the saved one.
- **Don't register** when the game chooses, such as an elite enemy or a guest. The spawner calls `SetVariant`.
- **Choosing:** `UPestSwap::Choose(Thing, Id, Player)` on the owning client or the server. The server refuses locked versions and another player's things.
- **Opening versions:** `Needs` is an upgrade from the catalogue with its level, or a reward key given with `UPestSwap::Unlock`. A version that has just opened is put on at once if the thing is in the map.
- **No choice made yet:** the last version that was bought or earned is used, so upgrades show by themselves. When only free versions are open, the thing keeps the one it has, such as a random outfit.
- **Holder:** a thing on a player (its pawn, or an actor owned by it) belongs to that player. Everything else belongs to the team.
- **Stats:** `UPestSwap::GetStat(Thing, "Damage")` is the multiplier of the version in use, 1 when it isn't listed. Multiply it with `UPestEffects::StatMult`; the two are separate.
- **Saving:** in the upgrade save (`PestPestoEffects`), per player or for the team.

### Adding a version to something swappable
Add a row to `VERSIONS` in `setup_variants.py` and name it in `THINGS`. New meshes need the same pivots as the first version. No code.

### Making a new kind of thing swappable
- **Static meshes only:** add `UPestModelVariants` to the Blueprint through `THINGS`.
- **Also different behaviour:** make a child class of it, or bind `OnChanged`.
- **It has its own look code** (player, enemies, plots): implement the four functions there and keep that code.

## Data
| Thing | Save name | Versions |
| --- | --- | --- |
| Maw 03 shotgun | `Gun.Maw` | Standard, Basilisk (needs the reward `MawBasilisk`) |

## How to test
Without Unreal: `python tools/tests/run_effects_test.py`.

In an arena, 2 players on a listen server, with the console (there is no menu yet):
1. `Pest.Swap` lists Standard (in use) and Basilisk (locked). `Pest.Swap Gun.Maw Basilisk` changes nothing.
2. On the host, `Pest.Unlock MawBasilisk`. The host's Maw turns gold; the other player's doesn't.
3. `Pest.Swap Gun.Maw Standard` and back. Reload in both versions: all parts move.
4. Choose Standard, stop and play again. It is still Standard.

## Known limits
- To do in the editor: compile, run `setup_variants.build()`, then in `BP_CombatCharacter` remove the nodes that set the `SM_MawBasilisk_*` meshes, call `Unlock("MawBasilisk")` where they were, and multiply the Maw's damage by `GetStat`.
- No menu to choose versions yet.
- Only the Maw uses it. The gilded Warden and Hornet are still set in `BP_CombatCharacter`.
- `UPestModelVariants` swaps static meshes and materials, not skeletal meshes.

## Changes
- 2026-12-23: interface, saving, unlocking and the Maw example written.
