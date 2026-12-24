# Night Chest

The reward chest that waits by the portal after a cleared night (`BP_RewardChest`). It is the [Treasure Chest from Poly Haven](https://polyhaven.com/a/treasure_chest) (CC0), split into a body and a lid that turns on its hinge. 36,000 triangles, one material, 1.1 m wide, front facing +X.

| Closed | Open |
| --- | --- |
| ![Closed](preview_closed.jpg) | ![Open](preview_open.jpg) |

The pictures are Blender renders, not Unreal screenshots.

## Rebuild
Download the 2K glTF and `treasure_chest_nor_dx_2k.jpg` from Poly Haven into one folder, textures in `textures/`, then:

```bash
python night_chest.py <that folder> render
```

It writes the two FBX files and three textures to `Unreal/SourceArt/Combat/NightChest`. In the editor, `Unreal/Content/Python/night_chest.py` imports them and puts them into `BP_RewardChest`.
