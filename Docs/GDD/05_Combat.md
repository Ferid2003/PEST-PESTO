# 05 — Combat (night arenas)

Tone: the day is warm and cosy; the night is the opposite. Dark, violent, heavy metal energy, fast movement,
enemies that rush you. Gun handling and hit feedback are snappy and readable like a hero shooter's.
Enemy designs are our own (the "Blight" parasites). Weapons are our own kit for now; later guns may use ready-made models from the free marketplace.

Gunplay target: similar to Apex Legends, snappy, with a clear indicator on every hit. Arena target: levels like the 2025 Doom game (Doom: The Dark Ages), meaning large gothic spaces to circle-strafe in, with height, flanking loops and one strong landmark. Arenas meet the [visual quality bar](../Design/VisualQuality.md): no blocky shapes.

## Why fight
- Each night the **Blight meter** rises (+1 per night, placeholder). At meter ≥ 1 the portal opens at 22:00.
- If nobody clears the arena that night, the Blight **infects** 10% of plots and 1 animal per pen (growth/production paused, never death) and lowers restaurant rating by 0.2 next day.
- Clearing all waves cleanses everything and resets the meter. Clearing gives Essence and legendary drop rolls.
- The fight is optional ([D-41](../DECISIONS.md)). Whether skipping it keeps the cost above is still open; nothing of the Blight on the farm is built.
- Players can also enter the arena voluntarily on any night (farming Essence/legendaries).

## Run structure (Cellar arena, starter)
| Wave | Enemies (placeholder, ×1.0 for 1 player, +60% per extra player) |
|---|---|
| 1 | 12 Gnawers |
| 2 | 14 Gnawers, 4 Spitters |
| 3 | 10 Gnawers, 6 Spitters, 1 Husk |
| 4 | 16 Gnawers, 6 Spitters, 2 Husks |
| 5 | **Broodmother** boss + continuous Gnawer adds |

- 15 s break between waves: shop terminal (Essence) refills ammo, swaps guns, buys run power-ups.
- Enemies spawn from **spawn portals** around the arena (Director picks portals out of the players' view, max 24 alive).
- **Downed, not dead**: at 0 HP a player is downed for 30 s; a teammate revives (hold 4 s). All downed = run fails (keep 50% Essence, no legendary roll).
- Difficulty tiers (later): *Simmer, Boil, Scorched*: enemy HP/damage ×1, ×1.5, ×2.2 and better drop tables.

## Gun feel spec (applies to every gun)
- **Hitscan** for all starter guns except the Heron charge shot (fast projectile with no drop).
- **Hit marker**: white X on body, larger yellow X + higher-pitched "tink" on a crit (weak spot), red skull flash on kill.
- **Damage numbers** pop from the hit point, stack per burst, colour by armour (white = flesh, blue = shell, purple = Blight armour).
- **Shield crack** sound/visual when an enemy's armour breaks; enemies stagger.
- **Recoil**: fixed, learnable patterns per gun (vertical + small horizontal), visual kick on the camera, recovery 0.15 s. Small random bloom only when hip-firing.
- **ADS**: 0.2–0.3 s, FOV zoom per gun, slower move speed.
- **Audio layers**: mechanical close shot, tail by room size, impact on enemy flesh, kill confirm.
- **Kill feedback**: enemies burst into Blight goo with a short hitstop (30 ms) on headshot kills; gibs are dark, not gory-realistic.
- Net: client predicts shots and plays effects; server validates and sends confirm (marker turns from grey to white if delayed).

## Starter guns (models exist in `Art/Blender/Combat`)
| Gun | Class | Damage / shot | Crit × | RPM | Mag | Reload | Role |
|---|---|---:|---:|---:|---:|---:|---|
| **Warden 02** | Revolver pistol | 45 | 2.0 | 140 | 6 | 2.4 s | Precise sidearm, always owned |
| **Hornet 04** | SMG | 12 | 1.5 | 900 | 32 | 1.9 s | Close range, swarm control |
| **Maw 03** | O/U shotgun | 10 × 9 pellets | 1.5 | 120 | 2 | 2.6 s | Burst damage vs Husks |
| **Heron 05** | Coil railgun | 120 (charge 0.6 s → 200, pierces) | 2.5 | 40 | 4 | 3.0 s | Long range, Spitters and weak spots |
| *Lantern 09* | Arc-caster (later) | chain beam | — | — | crystal | — | Unlock with Essence |
| *Vesper 07* | Legendary (later) | — | — | — | — | — | Legendary drop |

Loadout: 2 guns + Warden can't be dropped in v1 (slot 1 = Warden, slot 2 = choice). Each gun has 3 Essence upgrade levels (damage, mag, reload).

## Starter enemies (the Blight)
| Enemy | Role | HP | Behaviour | Weak spot |
|---|---|---:|---|---|
| **Gnawer** | Fodder swarm | 60 | Fast, leaps at players, comes in packs of 4–6, climbs walls | Glowing sac on the back (×2) |
| **Spitter** | Ranged | 120 | Keeps distance, lobs acid arcs that leave a damage puddle 4 s, relocates after 3 spits | Throat bulb |
| **Husk** | Heavy | 600 (300 armour) | Armoured brute, slow walk then a charge in a straight line; ground slam | Exposed Blight core after armour breaks |
| **Broodmother** | Boss (wave 5) | 6,000 | Three phases: spawns Gnawers from her abdomen; acid rain; enraged charges. Opens to a core at 66% and 33% | Core (×3) |

**Squad behaviour:** the enemies of an arena share one squad brain. It predicts where each player is heading, gives every enemy
a job (press, flank, cut off, ambush, shoot, escort, fall back) and lets only a few attack at once, so every attack can be read
and dodged. It learns the level by itself, storeys included. When a player is low on health, fewer enemies attack them.
A shared **Director** controls spawns and pacing.

## Run pickups (drop from enemies)
Health orb (+25), Shield cell (+25), Ammo, and rare power-ups for the rest of the run:
**Overcharge** (+30% damage, 20 s), **Rapid Hands** (+50% reload speed), **Second Wind** (self-revive once), **Blight Ward** (−30% damage taken, 20 s).

## Rewards
- Essence per kill (Gnawer 1, Spitter 3, Husk 10, Broodmother 100) + wave clear bonus.
- On a full clear: each player rolls once on the **legendary table** (see 06). Drops are shared to the team pantry/vault.
