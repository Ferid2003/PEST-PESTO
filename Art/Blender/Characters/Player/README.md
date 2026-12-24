# Player characters: Marco and Lucia

![Marco and Lucia](Previews/players_marco_lucia.jpg)

Two players in the trattoria's work clothes: straw hat, neckerchief, linen shirt, apron with the leaf emblem, boots. Near-real proportions with slightly larger eyes and hands, as the [Soft Ink](../../../../Docs/Design/ArtDirection_SoftInk.md) character rule asks. The game gives each player their own apron, hat band and scarf colour.

| | Marco | Lucia |
| --- | --- | --- |
| Height with hat | 192 cm | 173 cm |
| Triangles, body + head | 41,554 + 24,864 | 41,428 + 26,010 |

## Build and export
```bash
pip install bpy numpy scipy pillow
python Source/export.py <output folder> marco lucia      # about 90 seconds per character
```
The first run downloads the free base data (see below). The output (`.blend`, one FBX for the body, one for the head, one per animation, textures, `clips.json`) isn't in the repo. Unreal reads it from `Unreal/SourceArt/Player` with [`import_player.py`](../../../../Unreal/Content/Python/import_player.py): put `Marco/` and `Lucia/` there and both `Textures/` folders together in one.

| Script | What it does |
| --- | --- |
| `mhdata.py` | Downloads the MakeHuman data and reads it as plain data |
| `build_player.py` | Body shape, clothes, hair, hat, moustache, skeleton and skin weights |
| `textures.py` | Skin, cloth, apron, straw, boots, eyes and hair textures |
| `motion.py` | Turns hand and foot targets into poses, and reads the captured walks and runs |
| `clips.py` | The list of 45 animations |
| `export.py` | Writes the FBX files |

## Rig notes
- 76 bones with Unreal mannequin names, plus `HandProp_R`, `HandProp_L` and `CarryProp` for things in the hands. Centimetres, faces -Y in Blender and +Y in Unreal. Marco and Lucia each have their own skeleton and clips.
- The head is a separate mesh on the same skeleton, so that a player's own camera can leave it out. Its shape keys are Blink, Smile, Talk and Strain.
- **Tools:** origin at the grip, working end to -Z, face (blade edge, spout) to +X. `TOOLS` in `clips.py` turns the hand bone per animation. Hoe, scythe, watering can, hand fork and snips were checked with the real farm models. The kitchen tools were not.
- **Carried things** stand upright on `CarryProp`.

## Animations
- **Moving:** Idle, Walk_F, Walk_B, Run_F, Turn_Step, Jump_Start, Jump_Loop, Jump_Land, Sit_Down, Sit_Idle
- **Carrying:** Idle_Item, Idle_Plates, Idle_Tray, Idle_Crate, Idle_Tub
- **Kitchen:** Chop, Knead, Grind, Stir, Flip, Pour, Plate, Wash, Mop, Write
- **Farm:** Hoe, Shovel, Scythe, Water, Plant, Harvest, Weed, Tend, Spread, Pump, Pet
- **Consumables and gestures:** Use_Drink, Use_Eat, Use_Throw, Use_Place, Use_Ring, Wave, HighFive, Cheer, Interact

Walks and runs come from motion capture. The rest are made by script.

## Sources
Body, hair, clothes and skin start from [MakeHuman](http://www.makehumancommunity.org/) assets (CC0). Walks and runs use the CMU motion capture database, which needs the credit line in [CREDITS](../../../../Docs/CREDITS.md) and may not be sold as motion data.
