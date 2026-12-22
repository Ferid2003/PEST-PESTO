# Night combat: the Cellar arena

**Status:** Prototype · **Design target:** [GDD 05](../GDD/05_Combat.md), [GDD 06](../GDD/06_Legendaries_and_Achievements.md), [Tycoon_Economy](../Design/Tycoon_Economy.md) (Essence, drops, gun mastery). Combat art is the owner's own plan and is not covered by Soft Ink.

Everything for combat lives in `Content/Combat`. The arena is a separate map, `/Game/Combat/Maps/L_Arena_Cellar`: a flooded wine cellar under the valley, lit by torches and glowing Blight pools.

## How to get there
1. Play FarmValley as usual (listen server for co-op).
2. At night, walk to the **Arena Gate** and press **E**. The whole team travels to the arena.
3. You can also open `L_Arena_Cellar` directly and press Play to test combat alone.

When the night ends, by victory or by defeat, everyone returns to FarmValley automatically.

## Controls
| Key | Action |
| --- | --- |
| WASD, mouse | Move and look |
| Left mouse | Fire (hold for automatic weapons) |
| Right mouse | Aim down sights (Heron zooms) |
| R | Reload |
| 1–4, mouse wheel | Switch weapon |
| Left Shift | Sprint |
| Left Ctrl or C | Dash |
| Space (twice) | Double jump |
| E (hold) | Revive a downed teammate |

## Weapons
| Slot | Gun | Role |
| --- | --- | --- |
| 1 | Warden 02 | Revolver, 6 rounds, heavy headshots |
| 2 | Hornet 04 | SMG, 32 rounds, fast automatic fire |
| 3 | Maw 03 | Over/under shotgun, 2 shells, 9 pellets |
| 4 | Heron 05 | Railgun, 4 rounds, scope, huge crits |

Hits show a white hit marker, yellow for weak-spot crits, red for kills. Damage numbers pop up (yellow crit, blue armoured). Enemy weak spots are the glowing sacs and eyes.

## Enemies and waves
- **Gnawling**: fast fodder that leaps at you.
- **Sporemaw**: keeps its distance and spits acid.
- **Husk**: armoured heavy that charges. Shoot the weak spots.
- **Brood Tyrant**: boss of wave 5. It spawns Gnawlings.

There are five waves with a 15 s break between them. Enemy counts grow 60% for each extra player, with at most 24 alive at once.

## Where it lives
`Unreal/Content/Combat/` (Blueprints, Input, Materials, Audio, Art). Source art: `Art/Blender/Combat/` (guns on the shared Kit, enemies in `Combat/Enemies`).

## Health, downed and revive
You have 100 health and a 50 shield. At zero you are **downed** for 30 s, and a teammate holds E next to you to revive. If everyone is down, the pests win the night and the team keeps half its Essence.

## Rewards
- **Essence** comes from every kill (Gnawling 1, Sporemaw 3, Husk 10, Tyrant 100) plus a wave bonus.
- Killing the Tyrant also unlocks the Maw "Basilisk" skin.
- After a cleared night, a **Night Chest** appears next to the Arena Gate on the farm. Press E to open it. It adds the Essence and rolls a Legendary-or-better reward from the shared progression (`BFL_Progression.GrantRandomReward(3)`).
- Combat never pays coins: money comes only from the restaurant.
- The arena reports `Kills` and `WavesCleared` to the shared progression stats, which drive the Pest Control and Night Survivor achievements.
- Unlocked bonuses for `WeaponDamage`, `MaxHealth` and `MoveSpeed` apply in the arena. The Pest-Slayer Regalia also gilds the Warden and Hornet.
- Combat-only achievements (Night Shift, Mother's Day Off, Untouchable, Pest Control) show in the kill feed and are saved in the `PestPesto_Combat` save slot.

## Testing notes
- Test in a separate `-game` process, not Play-in-Editor in the shared editor. For example: `UnrealEditor.exe PestPesto.uproject /Game/Combat/Maps/L_Arena_Cellar?listen -game -windowed`, then a second `UnrealEditor.exe PestPesto.uproject 127.0.0.1 -game -windowed` to join.
- Checked on 2026-12-18:
  - solo and two-player join;
  - the replicated arena;
  - waves spawning and attacking;
  - firing, ammo and weapon switching;
  - downed state and team defeat;
  - the automatic return to FarmValley.
- Not yet checked by hand: a full five-wave victory, opening the Night Chest on the farm, and reviving.

## Known limits
- All four guns are carried at once. The GDD's two-slot loadout is not in yet.
- The arena still uses the first, smooth enemy meshes. The Doom-style replacements in `Art/Blender/Combat/Enemies` (D-31) are not imported yet, and they are unrigged static meshes.
- The Heron has no pierce or charge shot yet.
- The Cellar arena is built from engine shapes with the combat materials, so it does not meet the [visual quality bar](../Design/VisualQuality.md) yet.
- Large Blueprints with about 90 or more collision components break physics bounds, which is why the arena is split into `BP_Arena`, `BP_ArenaCover` and `BP_ArenaDecor`.

## Changes
- 2026-12-22: all four enemy models redesigned as Doom-style monsters in the source art. Unreal import still to do.
- 2026-12-18: arena, guns, enemies, waves (PR 13). Hit registration, travel and empty-arena fixes (PRs 14, 15).
