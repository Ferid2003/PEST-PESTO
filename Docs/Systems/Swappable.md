# Swappable things (versions, skins, upgraded models)

**Status:** Prototype: works for the Maw shotgun, solo and with 2 players · **Decision:** D-36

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
| Farm machines and sprinkler | `Farm.<kind>` from `farm_setup.py`, `Farm.Sprinkler` | Standard only. `APestFarmObject` implements the interface; not run in Unreal yet |
| Player character and colour | `Player.Outfit` | `Marco_Basil` and so on, one per character and colour in `player.json`, all free. In `UPestPlayerBodyComponent`, not tried in the game yet |

## How to test
Without Unreal: `python tools/tests/run_effects_test.py`.

In an arena, 2 players on a listen server, with the console (there is no menu yet):
1. `Pest.Swap` lists Standard (in use) and Basilisk (locked). `Pest.Swap Gun.Maw Basilisk` changes nothing.
2. On the host, `Pest.Unlock MawBasilisk`. The host's Maw turns gold; the other player's doesn't.
3. `Pest.Swap Gun.Maw Standard` and back. Reload in both versions: all parts move.
4. Choose Standard, stop and play again. It is still Standard.

Checked on 2026-12-24 in Play-in-Editor, solo and with a host plus one joining player on the same PC:
- steps 1 to 4, also choosing from the joining player's machine;
- the server refuses a locked version, and a joining player who tries to change the host's gun;
- choices stay with the right player through three seamless trips between the Bastion and the Cellar;
- the Maw does the same damage in both versions, near and far. A test value of `Damage` 2 doubled it.

To test map travel in the editor, run `net.AllowPIESeamlessTravel 1` first. The packaged game travels that way, and the editor's normal hard travel hides mistakes.

## Known limits
- Not checked: a separate `-game` process, a packaged build, a real internet connection, more than 2 players, and versions that open by buying an upgrade.
- Players who are not signed in are matched to their save by join order. Someone who joins in another order next time gets another player's choices.
- No menu to choose versions yet.
- Only the Maw has more than one version. The gilded Warden and Hornet are still set in `BP_CombatCharacter`.
- `UPestModelVariants` swaps static meshes and materials, not skeletal meshes.

## Changes
- 2026-12-24: compiled, connected to the Maw in `BP_CombatCharacter` and tested. Fixed in `PestEffectsState.cpp`: seamless travel mixed up the saves of players who are not signed in, including their upgrades.
- 2026-12-23: interface, saving, unlocking and the Maw example written.
