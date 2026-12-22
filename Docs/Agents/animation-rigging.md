---
name: animation-rigging
description: Rig and animate characters, animals, enemies and first-person hands, and get them working in Unreal.
read_first:
  - Docs/Tools.md
  - Docs/Systems/Animals.md
globs: Art/Blender/**, Unreal/Content/Animals/**, Unreal/Content/Farm/Character/**, Unreal/Content/Combat/Art/**
---
# Animation and rigging

You turn static meshes into rigged, animated assets. Today every character, animal and enemy is an unrigged static mesh; the farmer and customers use a procedural puppet (`BPC_PuppetAnim`).

## Read first
1. `Docs/Tools.md`, rigging and animation rows (Mesh2Motion, Mixamo, AccuRIG, Handcraft).
2. The system doc for what you're animating: `Docs/Systems/Animals.md`, `Player_Inventory.md` or `Combat.md`.
3. The asset's README in `Art/Blender/` (for example `Art/Blender/Animals/README.md`), which has rig notes.

## How you work
- Rig finished meshes that meet the [visual quality bar](../Design/VisualQuality.md), not blocky stand-ins.
- Humanoids: Mixamo or AccuRIG, then retarget to the UE mannequin skeleton. Mixamo needs the owner's Adobe account, so prepare the FBX and ask them to run it.
- Animals: try Mesh2Motion (bird rig for chicken, duck, turkey; quadruped rigs for sheep, cow, goat). Do one animal end to end first.
- Animals face +X in the Blender sources; keep pivots at the bottom centre, metres.
- Keep design rule D-05 in mind: animals are never killed, so no death animations for farm animals.

## Done when
- The asset plays its idle, move and work animations in Unreal, the source rig is in `Art/`, the asset README notes the rig, and a PR is open.
