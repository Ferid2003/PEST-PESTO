# Bastion kit: gothic fortress for the night arena

Modular pieces for `/Game/Combat/Maps/L_Arena_Bastion`, on a 4 m grid. Every wall, arch and floor is built from separate worn stones, so nothing reads as a plain box ([visual quality bar](../../../../Docs/Design/VisualQuality.md)). Own work, no third-party files.

| Pieces | Use |
| --- | --- |
| `WallA`, `WallB` (lancets), `WallC` (damaged), `WallLow`, `DoorWall`, `GateWall` (12 m, portcullis), `WallRuin` (collapsed bay), `Merlon`, `MerlonBroken`, `Corner` and `CornerLow` (close the joint where two walls meet) | Courtyard, halls, gatehouse |
| `ArcadeBay`, `ArcadeBlind`, `VaultBay`, `Parapet`, `Stairs`, `StairsAltar`, `StairCheek`, `Pedestal`, `SealedDoor` (above the grand stair) | Ramparts and stairs |
| `FloorA`, `FloorB`, `FloorC` (broken), `FloorSeal` | Paving and the rune ring around the altar |
| `Statue` (horned sentinel, 7 m), `Altar`, `BlightCluster`, `Tomb`, `Brazier`, `Pillar`, `LowWall3`, `LowWall4`, `RubblePile` | Landmark, cover and dressing |
| `Tower`, `Keep` | Skyline above the walls. The far fortress is the `Keep` at five times its size |
| `CragRidge`, `CragSpire` | Distant cliffs, 105 and 130 m high. Backdrop only, never close up |
| `PortalArch` | The portal in the valley's ruined chapel (opening 3.2 x 4.3 m) |

The build writes `Export/SM_BA_*.fbx` (metres, fronts facing -y) and `Export/report.json` with sizes and triangle counts. The FBX files (94 MB) are not in git, because the script recreates them exactly in about 20 seconds. Meshes are dense and meant for Nanite.

![The Bastion from the gatehouse](Previews/start.jpg)
![The far fortress, seen from the east rampart](Previews/west.jpg)

Previews are Blender renders with stand-in procedural stone, not Unreal screenshots.

## Valley chapel
`Source/valley_chapel.py` builds the ruined chapel around the portal in `L_Valley`: `SM_VC_Podium`, `Front`, `WestWall`, `EastWall`, `BackWall`, `BellTower` and `Debris`, 1.45 million triangles in all. The pieces share one origin, the middle of the chapel floor (plan x 68, y 64), so they need no placement work. Hidden collision boxes are in `COLLISION` in the same file. The build writes the ivy as separate files (`SM_VC_FrontIvy` and so on, slot `M_BA_Leaf`), because Nanite would merge loose leaves into a few big triangles. In Unreal the stone takes the pale valley limestone and the roof tiles (`Slate`) take terracotta. `Unreal/Content/Python/valley_chapel_build.py` imports and places everything.

![The chapel from the front](Previews/chapel_front.jpg)
![The chapel from the south-west](Previews/chapel_side.jpg)

```bash
python Source/valley_chapel.py build Export              # about 10 seconds
python Source/valley_chapel.py render front.jpg far      # views: far, near, nave, west
```

## Materials
Slots are `M_BA_Stone`, `Trim`, `Slate`, `Iron`, `Blight` (green crystal) and `Glow` (red light). UVs are world scale: 1 UV unit is 2 m. Vertex colour `Col`: R is a random value per stone (tint), G is edge exposure (0 in the joints), B is closeness to the ground (moss and dirt).

## Source files
`masonry.py` lays stones, mouldings, horns and crystals. `sculpt.py` makes the carved pieces (statue, skulls) from distance fields, and the cliffs. `bastion_kit.py` assembles the pieces, and `bastion_scene.py` renders previews.

## Rebuild
```bash
pip install bpy numpy
python Source/bastion_kit.py build Export                 # all pieces, about 20 seconds
python Source/bastion_kit.py scene courtyard.jpg courtyard  # the assembled arena
blender -b --python Source/bastion_kit.py -- build Export    # the same with an installed Blender
```
Views: `start`, `courtyard`, `rampart`, `west`, `stair`, `arcade`, `hall`, `aerial`. The scene uses the placements in `Unreal/Content/Python/arena_bastion_layout.py`, the same data that builds the Unreal map. Collision is separate: hidden boxes in that file, checked by `python tools/check_arena.py`.
