# Night arena enemies: the parasite brood

Four original monsters for the after-hours arena fights: torn hide over real muscle, exposed bone, horns, claws and rusted kitchen iron. They replace the first smooth models, which the owner rejected on 2026-12-22 in favour of Doom-style monsters. They are our own designs, not copies of any Doom demon.

The sickly green glow always marks a weak point, so players can read where to aim from across the arena. It also contrasts with the orange glow on the player's guns.

![Line-up](Lineup.png)

| Enemy | Role | Look | Weak point | Told apart by |
|---|---|---|---|---|
| **Gnawling** | Swarm fodder | Starved rat-hound with bare ribs and hips, chisel incisors and a lower jaw split in two | Glowing sacs burst through the spine | Low and long, whip tail, brown scabbed hide |
| **Husk** | Armoured melee heavy | Hunched brute with a ram's skull, one horn snapped, a rusted cleaver grown into the right arm, an iron pauldron and a butcher's apron | The knotted core inside its torn-open ribs, and the eyes | Upright, raised cleaver, ash-grey hide, iron |
| **Sporemaw** | Ranged artillery | Four plated stilt legs, a ring of teeth under half a skull, bone vents on the back | The spore sack slung under its spine, and the eyes | Tall and thin-legged, olive hide, black bark-like plates |
| **Brood Tyrant** | Wave 5 boss | Knuckle-walking mother with a crown of horns, dark bone armour, and half-born Gnawlings tearing out of her back | The toothed rift down her chest, the egg sacs and the eyes | Size, horn crown, oxblood hide, dark bone |

For hit volumes, these are the main weak points in model space (metres from the pivot, X forward, Y left, Z up):

| Enemy | Centre | Radius |
|---|---|---|
| Gnawling | -0.13, 0.00, 0.60 | 0.14 |
| Husk | 0.19, -0.07, 1.37 | 0.13 |
| Sporemaw | -0.18, 0.00, 1.00 | 0.36 |
| Brood Tyrant | 0.80, 0.00, 1.60 | 0.32 |

Sizes and triangle counts of the built files are in [`report.json`](report.json).

Each folder holds `SM_Enemy_<Name>.blend`, `.glb` and `.fbx`, a `Textures/` folder, and `Hero`, `Front`, `Back` and `Close` previews. The previews show the game mesh with its baked textures, not the dense sculpt.

## Conventions
- They face +X (Unreal forward), Z up, in metres, with the pivot on the ground.
- Each enemy is one static mesh with one material and one UV set. The texture set is `T_Enemy_<Name>_`:
  - `BC`: base colour (sRGB).
  - `N`: tangent-space normal, OpenGL style. In Unreal, tick **Flip Green Channel**.
  - `ORM`: occlusion in red, roughness in green, metalness in blue. Turn sRGB off.
  - `E`: glow colour (sRGB). Multiply it by an `EmissiveStrength` parameter, which can pulse or flash on a hit.
- `BC` and `N` are 4K, `ORM` and `E` are 2K. Cap them with **Maximum Texture Size** in Unreal if memory is tight.
- The triangle budgets (50k to 150k) assume Nanite. Without it, let Unreal generate LODs.

## How they are built
The models are sculpted by script, in `Source/`:

| File | What it does |
|---|---|
| `gnawling.py`, `husk.py`, `sporemaw.py`, `broodtyrant.py` | One creature each: anatomy, pose, colours and camera shots |
| `sculpt/volume.py` | Blends muscles, bones and plates in a voxel volume and extracts one dense mesh |
| `sculpt/anatomy.py` | Shared parts: muscles, hands, feet, teeth, spikes, chains, hooks, torn leather |
| `sculpt/surface.py` | Real surface relief and paint for hide, torn muscle, bone, horn, iron, plates and glow |
| `sculpt/game.py` | Reduces the sculpt to a game mesh, unwraps it, and bakes the detail into textures |
| `sculpt/detail.py` | Adds pores, creases, muscle strands, bone cracks and scratches to the baked textures |
| `sculpt/studio.py` | Arena lighting and preview renders |

```bash
pip install bpy pillow numba scipy scikit-image xatlas
cd Art/Blender/Combat/Enemies/Source
python preview.py husk 1.5            # quick look at the dense sculpt, into /tmp/prev
python build.py husk                  # full build of one monster
python build.py                       # all four, then the line-up
```

To change a monster, edit its file. `muscle()` makes flat, stranded sheets on purpose: round balls and tubes are what got the first models rejected.

## Rigging notes (not rigged yet)
- **Gnawling:** a spine chain, two bones for the split jaw, four 3-bone legs and a 5-bone tail.
- **Husk:** a humanoid with legs that bend backwards at the ankle (hip, knee, ankle, ball). The cleaver follows the right wrist. Add short chains for the apron, hook and shoulder chain.
- **Sporemaw:** a root with the sack, a 3-bone neck and four 4-bone legs. Scale the sack bone to pulse it before each shot.
- **Brood Tyrant:** a quadruped with arms as forelegs, a 5-bone tail, two jaw bones, and one bone per half-born Gnawling so they can writhe.

The models are posed mid-threat rather than in a T-pose, so bind the skeleton to this pose.
