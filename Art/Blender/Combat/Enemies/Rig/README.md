# Skeletons and animations of the arena enemies

Built by script from the finished `SM_Enemy_<Name>.blend` files. A new model with the same pose only needs a rerun.

| File | What it does |
| --- | --- |
| `skeletons.py` | Bones, the flesh each bone moves, and `FACTS`: weak spots, muzzle, legs |
| `solve.py` | Poses bones, keeps feet planted, computes skin weights and cuts limbs that touch in the sculpted pose |
| `motion.py` | All clips. Walks and runs are made at a fixed ground speed (`SPEED`), so feet never slide |
| `build_rig.py` | Exports, contact sheets, test clips and a skin stretch check |
| `rigs.json` | Written by the export. The Unreal import script reads it |

```bash
pip install bpy numpy scipy pillow
cd Art/Blender/Combat/Enemies/Rig
python build_rig.py                      # SK_Enemy_<Name>.fbx and Anims/A_<Name>_<Clip>.fbx for all four
python build_rig.py Husk --sheet Walk    # eight frames of one clip in one picture, in /tmp/prev
python build_rig.py --stretch            # where the skin stretches too far
```

| Enemy | Bones | Clips besides Idle, Walk, Run, Stagger, Death |
| --- | --- | --- |
| Gnawling | 26 | Bite, Leap, Climb |
| Husk | 27 | Cleave, Slam, ChargeWindup, Charge, Land |
| Sporemaw | 23 | Spit, Bite, Land |
| Brood Tyrant | 33 | Cleave, Slam, ChargeWindup, Charge, Spit, Summon |

- Attack clips have the same wind-up, strike and recovery times as `Unreal/Content/Data/Combat/enemies.json`. When those numbers change, the game stretches the clip to fit; a big change deserves a new clip.
- The export is in centimetres and every bone has scale 1. The forward axis is X.
- To import into Unreal, follow the header of `Unreal/Content/Python/import_enemy_rigs.py`.
- Footsteps and slams come from `../Audio/make_sounds.py`.
- Known: the skin at the Brood Tyrant's cheeks stretches when the jaw opens wide. It reads as torn sinew.
