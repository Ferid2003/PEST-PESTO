# Visual quality bar: no blocky visuals

Applies to **every** agent and to everything the player can see: levels, props, buildings, weapons, enemies, pickups, portals and effects, day side and combat side. Decision [D-29](../DECISIONS.md).

> Unreal Engine 5 costs players a lot of frame rate. What they see has to be worth it. Plain polygons and blocky shapes are not.

## Never ship or show as a result
- Engine basic shapes (cube, cone, cylinder, sphere, plane) as visible geometry.
- Untextured, single-colour or flat low-poly surfaces.
- Large flat walls or floors with no depth, trim, wear or second material.
- Perfectly sharp box edges, and stretched textures from scaled meshes.
- Asset packs with a low-poly or voxel look, even as placeholders in a playable map.

## What to do instead
1. **Ready-made first.** Look for free realistic assets that fit: Fab Megascans, Poly Haven, ambientCG ([Tools](../Tools.md)). Check the license and log it in [CREDITS](../CREDITS.md).
2. **Model a kit for the rest.** Real architectural parts (arches, buttresses, mouldings, individual stones) with bevelled edges and worn, uneven surfaces.
3. **Three reads of detail.** A strong silhouette from far away, structural parts from mid range, and material wear up close.
4. **Real materials.** Base colour, normal and roughness from a PBR set, at an even texel density, with moss, dirt or damage breaking up repetition.
5. **Light it.** Give each space a clear key light, contrast and some atmosphere. Decals, rubble and foliage hide seams where surfaces meet.

Style still comes from the area: [Soft Ink](ArtDirection_SoftInk.md) for farm, restaurant and kitchen (rich materials, not photo textures); arenas follow the Doom-like direction in [GDD 05](../GDD/05_Combat.md).

## Working without art
Layout still has to be tested before it is dressed. Plain shapes are allowed only as **hidden collision**, or as a private layout test that is never shown to the owner as a result and never merged as the visible version of a map.

## Keeping it fast
Good looks stay inside the budget in [`Unreal/AGENTS.md`](../../Unreal/AGENTS.md): Nanite for dense static meshes, instancing for repeated kit parts, shared materials, 2K textures, few shadow-casting lights, simple hidden collision. If quality and frame rate conflict, report the numbers instead of quietly removing detail.

## Before you call it done
Take a screenshot at player eye height. If any surface reads as a plain box, or you would describe it as a placeholder, it is not done.
