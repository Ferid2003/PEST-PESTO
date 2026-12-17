# Night arena enemies: the parasite brood

Four original enemy designs for the after-hours arena fights. They are supernatural parasites, built from dark chitin over raw flesh, with bone, teeth and a sickly green ichor glow. The glow always marks a weak point, so players can read where to aim from across the arena. The green also contrasts with the orange and amber glow on the player's guns.

![Line-up](Lineup.png)

The grey capsule in the line-up is 1.8 m tall, for scale.

| Enemy | Role | Size L × W × H (m) | Triangles | Weak point | Combat idea |
|---|---|---|---|---|---|
| **Gnawling** | Swarmer / fodder | 1.34 × 0.85 × 0.72 | 21k | Glowing sacs along the abdomen | Comes in packs, fast and leaping. A sac hit pops it. |
| **Husk** | Melee bruiser | 1.89 × 1.27 × 2.24 | 29k | Parasite heart in the open ribcage, and the blister on its back | A host body taken over by the brood. It closes distance with scythe forearms. |
| **Sporemaw** | Artillery | 2.03 × 1.94 × 1.86 | 27k | Glowing spore sack | Braces on four legs and lobs acid spores from the proboscis cannon. It keeps distance. |
| **Brood Tyrant** | Heavy / mini-boss | 4.19 × 2.39 × 2.80 | 41k | Chest rift and the pustules along the spine | Armoured from the front. It charges and slams with its knuckles, so players flank it to hit the pustules. |

Each folder holds `SM_Enemy_<Name>.blend`, `.glb`, `.fbx`, plus `Hero.png`, `Profile.png` and `Back.png` previews.

## Conventions
- The enemies face +X (Unreal forward), with Z up. Units are metres, and the pivot is at the bottom centre, on the ground.
- Each enemy is one static mesh in a neutral stance with smooth shading and smart-projected UVs. Flat PBR materials are shared across the brood:
  - `M_Parasite_Chitin`, `M_Parasite_ChitinRidge`, `M_Parasite_Flesh`, `M_Parasite_Sinew`, `M_Parasite_Bone`, `M_Parasite_Teeth` and `M_Parasite_Maw` (dark mouth interior).
  - `M_Parasite_Ichor` (emissive weak points) and `M_Parasite_Eye` (emissive).
  - `M_Parasite_SporeSack` (Sporemaw only, a dim emissive).
- In Unreal, make the Ichor and Eye materials into one master material with an `EmissiveStrength` parameter. You can then pulse it, or flash it on a hit.

## Rigging notes (not rigged yet)
- **Gnawling:** a spine chain from the head through the thorax to four abdomen segments. Add six 3-bone legs and four mandible bones.
- **Husk:** a humanoid biped with digitigrade legs (hip, knee, ankle, ball). The blades are parented to the wrists. Add 2-bone chains for the tendrils for secondary motion.
- **Sporemaw:** a root with the sack, a 4-bone proboscis chain and four 3-bone legs. Scale the sack bone to pulse it before each shot.
- **Brood Tyrant:** a quadruped with arms as forelegs. Add a 5-bone tail, plus jaw and mandible bones.

Retopology and baked normal maps are the next art pass if these need to go above draft quality.

## Rebuild
```bash
pip install bpy pillow
python Art/Blender/Combat/Enemies/Source/enemies.py               # all four, previews and the line-up
python Art/Blender/Combat/Enemies/Source/enemies.py husk          # one enemy (gnawling|husk|sporemaw|tyrant)
SAMPLES=16 PCT=50 python Art/Blender/Combat/Enemies/Source/enemies.py tyrant   # quick previews
```
All four with full previews take about 6 minutes on 4 CPU cores.
