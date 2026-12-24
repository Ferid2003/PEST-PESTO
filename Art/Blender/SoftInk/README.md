# Soft Ink set

Everything on the day side of the game, remade in the [Soft Ink style](../../../Docs/Design/ArtDirection_SoftInk.md): 309 meshes. Combat art is not part of it.

> **State on 2026-12-23:** all 309 meshes and their materials are in the owner's Unreal project, and `L_Valley` has the new buildings. **Paused** while the gameplay systems come first. Still to do: re-import the four woolly meshes (three sheep stages and `SM_Food_SheepWool`), run `setup_restaurant.py`, remove doubled flower pots at the trattoria front, compare with the approved pictures, check frame rate, play it solo and with two players, then add the assets to `Unreal/` and regenerate the content index.

![Trattoria front](Previews/Trattoria_Front.jpg)
![Second dining room](Previews/Dining_Room.jpg)
![Wood oven](Previews/Wood_Oven.jpg)
![Hen, duck, turkey and chicks](Previews/Birds.jpg)

The pictures are Blender renders. Unreal light will differ.

| Set | Meshes | Contents | Script |
| --- | --- | --- | --- |
| Env | 29 | Trees, bushes, grass, flowers, rocks, fences, well, crates | `env.py` |
| Farm | 51 | Soil plots, weeds, compost, tools, scarecrow; tomato, cabbage, carrot, corn, pumpkin, wheat | `farm.py` |
| Crops2 | 62 | Basil, onion, garlic, lettuce, potato, eggplant, peppers, cucumber, beans, lemon, olive; potted plants | `crops2.py` |
| Animals | 24 | Cow, sheep, goat, chicken, duck, turkey, bee and hive at every stage; wool | `livestock.py` |
| Restaurant | 55 | Stations, wood oven, shelves, furniture, lamps, pictures, drinks, dishes | `restaurant.py` |
| Kitchen | 59 | Older cookware, tableware, dairy and dishes: same shapes, new surfaces | `restyle.py` |
| Buildings | 29 | Trattoria, Sala Due, terrace, cortile, winery, farmhouse, barns, pens, mill, market, dock, vineyard | `buildings.py` |

Shared code in `Art/Blender/Scripts/softink/`: `kit.py` (modelling and materials), `arch.py` (walls, windows, roofs), `terrain.py` (valley ground heights), `stage.py` (preview render with the ink line), `facing.py` (finds surfaces that face the wrong way: Unreal hides the back of a face, Blender doesn't, so run it on every new model).

## Rules of the set
- Names, pivots and stage numbers match the older meshes, so Unreal updates them in place. Stations are worked from Blender -Y, which is Unreal +Y. Animals face +X.
- `Scripts/softink/materials.json` is the single source for every surface, in Blender and in Unreal. Slots are `MI_SI_<Surface>`. `materials_restyled.json` holds colours carried over from older models.
- Vertex colour: R = 1 minus edge wear, G = 1 minus dirt, B = random per part.
- Slots ending in `Liquid` are drinks; the restaurant code colours them.
- Buildings are modelled at their place in the valley. Each `.json` beside an `.fbx` says where it goes (`place`) and which old actor it replaces (`replaces`). `dressing.json` lists the furniture.

## Rebuild
Textures and FBX files are not in git because the scripts make them. Finished copies are in the project's shared folder, `softink/fbx/*.zip`.

```bash
pip install bpy scipy pillow scikit-image OpenEXR
cd Art/Blender/Scripts/softink
T=../../SoftInk/Textures; F=../../SoftInk/FBX
python textures.py /tmp/polyhaven $T                       # downloads CC0 textures from Poly Haven
python leaves.py $T; python cropleaves.py $T; python furleaves.py $T
python env.py $F/Env
python farm.py $F/Farm; python crops2.py $F/Crops2; python livestock.py $F/Animals
python restaurant.py $F/Restaurant; python buildings.py $F/Buildings
python restyle.py $F/Kitchen <folders or .glb files of the older props>
```
All scripts except `restyle.py` take part of a mesh name at the end, to build only the matches: `python farm.py $F/Farm Corn`.

## Put it into Unreal
Needs the editor, but not the game. Close Play first and make a copy of `Content/`: updating meshes in place can't be undone from the scripts.

1. In the Unreal project make `SourceArt/SoftInk/` with `materials.json`, `materials_restyled.json`, `Textures/` (also copy the two `T_Trattoria_*.png` from `Art/Blender/Restaurant/Textures/` into it) and `FBX/<Set>/`.
2. In the editor's Python console:
   ```python
   import softink_materials as sm; sm.build()      # 29 textures, 5 master materials, 183 surfaces
   import softink_import as si; si.plan()          # lists what will change, changes nothing
   si.run("Env")                                   # then Farm, Crops2, Animals, Restaurant, Kitchen, Buildings
   ```
3. Open `L_Valley`, then `import softink_world as sw; sw.check()`. When the list is empty, run `sw.swap()`. Old actors are set aside, not deleted, and `sw.restore()` brings them back.
4. Run `setup_restaurant.py` for the kitchen stations, look around, save the level.
5. Regenerate `Docs/Generated/CONTENT_INDEX.md` and update the Known limits of the system docs.

Import big buildings a few at a time and restart the editor in between: on 16 GB of memory, free memory fell to 0.5 GB.

Check on the first run
- Colours against the previews. If the wear looks washed out, the importer changed the vertex colours.
- The ink line on trees, on floors and at a distance (`M_PP_SoftInk`: `Strength`, `Width`, `FadeStart`, `FadeLength`).
- Frame rate on the 4 GB target. The dining rooms add 12 lamps without shadows.

Gameplay can drive these scalars on a dynamic material: `Wetness` and `Richness` on soil, `Wither` and `Wind` on plants.
