# Maw 03 "Basilisk": legendary skin

![Hero](Hero.png)

This is a legendary skin for the Maw over/under shotgun. It is meant as an arena reward. The skin has polished gold over deep enamel-green steel, ivory inlays, and a basil-green glow in place of the forge orange.

It uses the same geometry, part objects (Receiver, Barrels, Latch, Shells, Stock) and pivots as the base Maw. The Maw first-person reload and inspect animations therefore work unchanged. Only the textures and the glow colour differ.

- `SM_Combat_MawBasilisk_Draft.glb` / `.fbx`, `MawBasilisk.blend`, and `Textures/T_MawBasilisk_BaseColor.png`.
- In Unreal, you can import just the textures and make a material instance of the Maw material. You don't need a second mesh.

## Rebuild
```bash
python Art/Blender/Combat/Maw/Legendary/maw_basilisk.py
SAMPLES=24 python Art/Blender/Combat/Kit/kit_studio.py Art/Blender/Combat/Maw/Legendary/MawBasilisk.blend Hero Profile
```
Make another skin by copying `maw_basilisk.py`, then change `NAME`, the source weapon script and the `THEME` colours.
