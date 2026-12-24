# Night combat

**Status:** Prototype · **Design target:** [GDD 05](../GDD/05_Combat.md), [GDD 06](../GDD/06_Legendaries_and_Achievements.md), [Tycoon_Economy](../Design/Tycoon_Economy.md) (Essence, drops, gun mastery). Combat art is the owner's own plan and is not covered by Soft Ink.

Everything for combat lives in `Content/Combat`. Each arena is a separate map in `Content/Combat/Maps`:

| Map | What it is |
| --- | --- |
| `L_Arena_Cellar` | Flooded wine cellar under the valley, lit by torches and glowing Blight pools. The starter arena. |
| `L_Arena_Bastion` | Ruined gothic fortress in the style of the 2025 Doom game: a 44 x 44 m courtyard around a Blight altar, ramparts 4 m up on three sides, and two side halls that work as flanking loops. |

## How to get there
Pressing **E** at a gate takes the whole team to an arena. Use a listen server for co-op.

| From | Gate | Arena |
| --- | --- | --- |
| `L_Valley` | Portal in the ruined chapel, ahead of the start point. Always open, because this map has no clock yet. | Bastion |
| `FarmValley` | **Arena Gate** west of the pens, at night | Cellar |

You can also open an arena map directly and press Play to test combat alone. When the night ends, by victory or by defeat, everyone returns to the map they came from.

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

Enemy weak spots are the glowing sacs and eyes.

## Gunplay
The target is a snappy, Apex-like feel (see [GDD 05](../GDD/05_Combat.md)).

- **Recoil** is a fixed pattern per gun, so it can be learned. The view recovers when you stop firing.
- **Accuracy:** aimed shots are close to exact. Hip fire spreads, more so while moving or firing continuously.
- **Responsiveness:** a click just before a gun is ready is kept for 0.1 s and fires as soon as it can. Firing out of a sprint takes 0.2 s and swapping guns 0.35 s. The fire rate does not depend on the frame rate.
- **Moving parts:** reloads move the real cylinder, magazine, bolt, barrels, shells, battery and charger. The Maw and the Heron also cycle between shots.
- **Ammo colour:** the ammo number goes from blue to orange to red as the magazine empties.
- **Hit markers** appear after the server confirms the hit: white for body, yellow for a weak spot, blue for armour, a blue hexagon when armour breaks, red for a kill. Damage from one burst adds up in one number.

The shooter sees the shot at once. The server decides hits, damage and ammo, and refuses shots that come faster than the gun allows or during a reload.

`BP_CombatCharacter` holds the guns, recoil and view model (`UpdateViewModel`); `BP_CombatHUD` draws the crosshair and markers. The moving gun parts are in `Content/Combat/Art/Guns/Parts`. `Unreal/Scripts/export_gun_parts.py` exports them from the Blender files and `Unreal/Content/Python/combat_gun_parts.py` imports them and sets up their components.

## Data
Placeholder numbers, set in `BP_CombatCharacter`.

| | Warden | Hornet | Maw | Heron |
| --- | --- | --- | --- | --- |
| Damage | 45 | 12 | 10 × 9 | 120 |
| Weak-spot multiplier | 2 | 1.5 | 1.5 | 2.5 |
| Time between shots | 0.43 s | 0.067 s | 0.5 s | 1.5 s |
| Magazine | 6 | 32 | 2 | 4 |
| Reload | 2.4 s | 1.9 s | 2.6 s | 3.0 s |
| Aim time | 0.22 s | 0.20 s | 0.24 s | 0.30 s |
| Aim field of view | 70° | 75° | 80° | 30° |
| Spread, aimed | 0.03° | 0.12° | 2.0° | 0° |
| Spread, hip | 0.7° | 1.5° | 6.0° | 1.0° |
| Extra spread when moving | 0.8° | 1.0° | 0.7° | 1.5° |
| Extra spread per shot (max) | 0.6° (1.5°) | 0.3° (1.9°) | 0 | 1.0° (1.5°) |

## Enemies and waves
- **Gnawling**: fast fodder that leaps at you.
- **Sporemaw**: keeps its distance and spits acid.
- **Husk**: armoured heavy that charges. Shoot the weak spots.
- **Brood Tyrant**: boss of wave 5. It spawns Gnawlings.

There are five waves with a 15 s break between them. Enemy counts grow 60% for each extra player, with at most 24 alive at once.

## How the Bastion is built
Everything visible comes from a kit of stone pieces, and everything solid is a separate set of hidden boxes and ramps. So the look can change without touching how it plays.

| Step | File |
| --- | --- |
| Model the pieces (Blender) | [`Art/Blender/Combat/Bastion`](../../Art/Blender/Combat/Bastion/README.md) |
| Positions of pieces, collision, lights, spawns | `Unreal/Content/Python/arena_bastion_layout.py` |
| Check that players and the boss can walk everywhere | `python tools/check_arena.py` |
| Materials | `Unreal/Content/Python/bastion_materials.py` |
| Sky, fog, flames, decals | `Unreal/Content/Python/bastion_look.py` |
| Import the kit and build the map | `Unreal/Content/Python/build_arena_bastion.py` |

- Change the layout file or the kit and run the build script again. It replaces only the actors it made (tag `BastionBuild`), so don't move those by hand.
- The map tells the shared combat Blueprints about itself with actor tags: `CustomArena` (don't spawn the Cellar), `PlayerSpawn`, `EnemySpawn` and `BossSpawn`.
- Enemies follow a saved navmesh around walls and up the ramps. In a map without one, such as the Cellar, they walk straight at the nearest player.
- The kit needs Nanite, which needs DirectX 12 with Shader Model 6 ([Unreal notes](../../Unreal/AGENTS.md)). Without it, Unreal draws coarse stand-in meshes.

## The valley portal
`BP_ValleyGate` is a child of `BP_ArenaGate` with a turning green surface in a stone arch. `Unreal/Content/Python/valley_arena_gate.py` makes its materials and places the arch, steps, gate, four start points and the Night Chest beside the steps in `L_Valley` (tag `ArenaPortal`). `valley_chapel_build.py` places the ruined chapel around it (tag `ValleyChapel`): stone by stone from `Art/Blender/Combat/Bastion/Source/valley_chapel.py`, with hidden collision boxes. It hides the valley's old block chapel, moves one tree out of the view and plants grass along the walls. `restore()` brings the old chapel back. `L_Valley` is not in this repo, so run both scripts on a copy of that map.

## Where it lives
`Unreal/Content/Combat/` (Blueprints, Input, Materials, Audio, Art). Source art: `Art/Blender/Combat/` (guns on the shared Kit, enemies in `Combat/Enemies`).

## Health, downed and revive
You have 100 health and a 50 shield. At zero you are **downed** for 30 s, and a teammate holds E next to you to revive. If everyone is down, the pests win the night and the team keeps half its Essence.

## Rewards
- **Essence** comes from every kill (Gnawling 1, Sporemaw 3, Husk 10, Tyrant 100) plus a wave bonus.
- Killing the Tyrant also unlocks the Maw "Basilisk" skin, through the [swappable interface](Swappable.md). When a player enters an arena, the server looks for "Mother's Day Off" in the host's `PestPesto_Combat` save and opens the skin for that player. Before 2026-12-24 every PC read its own save and showed the skin on everyone.
- After a cleared night, a **Night Chest** appears where the team left for the arena: beside the chapel steps in `L_Valley`, next to the Arena Gate in FarmValley. Press E to open it. Its model comes from `Unreal/Content/Python/night_chest.py` ([source](../../Art/Blender/Combat/NightChest/README.md)). It adds the Essence and rolls a Legendary-or-better reward from the shared progression (`BFL_Progression.GrantRandomReward(3)`).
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
- Checked on 2026-12-22, solo and with a host plus one joining player on the same PC:
  - fire rate, ammo, reloads and every hit marker type;
  - the server refusing shots that are too fast or during a reload.
- For gunplay changes, test at 60 FPS and again at about 20 FPS (`t.MaxFPS 20`), and check the markers on the joining player's screen. Pictures: `Art/Renders/CombatGunplay/`.
- Checked on 2026-12-22 with a scripted player, solo and with a host plus one joining player on the same PC: `L_Valley`, the portal, five waves in the Bastion, victory, and the return to `L_Valley`. The script refilled health, and removed enemies left after 40 s and the Tyrant after 75 s.
- Checked solo with the new chapel: walking from a start point up the steps and round the arch, travel to the Bastion, defeat, and the return to `L_Valley`.
- In the same session: from FarmValley to the Cellar and back, with the run ended by command during wave 1.
- Frame time at 1920 x 1080 on the owner's PC, average in Bastion fights: 14 to 16 ms on Medium, 19 ms on High. The graphics card is the limit: 13 to 15 ms on Medium, over the 12 ms budget.
- When measuring frame time, don't take screenshots and keep the test script light: both add long stalls of their own. Watch the PC's heat too.
- Not yet checked: play over a real internet connection, killing the Tyrant by gunfire, difficulty, sound, reviving, two players in the new chapel, and opening the Night Chest.

## Known limits
- A few frames in a five-wave run take 50 to 90 ms. Not traced yet.
- Not in the game yet: the Night Chest in `L_Valley`, its new model, and the changes in `Unreal/Scripts/valley_return_blueprint.dsl` (victory text, and `L_Valley` as the way home when the arena is opened on its own). They wait for the next editor session.
- The portal and the Blight crystals glow green. [GDD 01](../GDD/01_World_and_Coop.md) describes a violet glow; the owner has not chosen yet.
- The victory banner is cut off in small windows (960 x 540).
- All four guns are carried at once. The GDD's two-slot loadout is not in yet.
- The Heron has no pierce or charge shot yet.
- The Cellar arena is built from engine shapes with the combat materials, so it does not meet the [visual quality bar](../Design/VisualQuality.md) yet.
- Large Blueprints with about 90 or more collision components break physics bounds, which is why the arena is split into `BP_Arena`, `BP_ArenaCover` and `BP_ArenaDecor`.

## Changes
- 2026-12-24: Night Chest prepared for `L_Valley`, with a real model in place of engine shapes.
- 2026-12-24: the Maw's Basilisk look is a version that each player can switch, and the Maw's damage is multiplied by the version's `Damage` (1 for now).
- 2026-12-22: portal from `L_Valley` to the Bastion and back, in a new ruined chapel. Ammo colour.
- 2026-12-22: Bastion arena, enemies that find their way around walls, dimmer hit and kill flashes.
- 2026-12-22: gunplay reworked: recoil patterns, faster aiming, moving reload parts, server-confirmed hit markers, server fire-rate check.
- 2026-12-18: arena, guns, enemies, waves (PR 13). Hit registration, travel and empty-arena fixes (PRs 14, 15).
