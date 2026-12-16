# Pest & Pesto • Trattoria

Open **Trattoria.blend** to see all 31 static meshes side by side at real scale. The board contains only the models. The textures are packed. Use the individual folders for exports at the origin. [Collection.png](Previews/Collection.png) shows the menu, ceramics and four utensil sets. Each item in the sheet is framed individually.

The accompanying **Trattoria.html** works offline in a WebGL 2 browser. Choose a dish, utensil or set, then drag to rotate or scroll to zoom. The front, rear, left, right, top and three-quarter buttons reset the view. Its simplified studio shader uses the actual GLB geometry. For exact materials, open the Blender library.

## Assembling orders

Use a mesh from `Plated` for a single static dish. To let the player serve or clear food, pair a `Food` portion with its `Ceramics` vessel. Align both local origins in X and Y, then move the portion up in local Z by the amount below. These offsets reproduce the plated mesh.

| Portion | Ceramic | Z in Unreal (cm) | Plated triangles |
|---|---|---:|---:|
| Bruschetta | Oval platter | 0.7 | 3,588 |
| Mushroom risotto | Pasta bowl | 0.8 | 3,388 |
| Herb omelette | Dinner plate | 0.6 | 3,552 |
| Tiramisu | Side plate | 0.6 | 3,240 |
| Lemon tart | Side plate | 0.6 | 3,528 |

The soup bowl and olive bowl are empty serving pieces. The food models represent finished portions. Cooking stages and gameplay logic are outside this collection.

## Utensils

Each place setting includes four individual meshes, a fork, table knife, spoon and teaspoon. Osteria uses riveted olivewood and steel. Limone pairs glazed green handles with a small lemon inlay and brass collars. Festa uses fluted brass with a dark accent. The Cucina tools include a wooden spoon, a spatula and a copper ladle. Handles point toward negative Y in Blender. Add grip sockets to fit your hand rig.

## Import and materials

- Choose GLB for embedded base color and metallic/roughness. Each item uses one material slot. Reuse a single `M_Trattoria` instance and its two 1,024 × 1,024 textures across imports to avoid duplicate maps.
- The FBX files reference the base color through the relative `Textures` path. Keep the folder structure intact. For FBX, connect the shared packed map manually in Unreal.
- Use `T_Trattoria_BaseColor.png` in sRGB. Import `T_Trattoria_ORM.png` as linear masks with sRGB off. Green controls roughness and blue controls metallic. Red is neutral white. There is no baked occlusion, lighting, or separate normal map.
- UV0 addresses the shared atlas. Repeated surfaces intentionally share regions. UV1 is a separate smart projection for lightmaps. Check lightmap padding at your target resolution if baking lighting.
- Blender uses metres. The dinner plate should measure 27.2 cm across after import. `report.json` lists dimensions in metres and triangle counts. All individual models have their origin at the support plane. Use the named vertex groups in Blender to edit components.
- The package contains source models and exchange files. No Unreal project, collision meshes, additional LODs, or native Unreal assets are included. Import and test collision, material sharing and scale in the target project.

## Rebuild

From the directory containing `Restaurant` and `Scripts`, use a fresh output directory. The supplied models were exported with Blender 4.3.2 and Python packages Pillow and NumPy. The render pass used the bpy 5.3 Python package with Cycles CPU denoising. The sheet uses DejaVu Sans, Noto Serif and Noto Serif Display fonts.

```bash
EXPORT_ONLY=1 blender -b --python-exit-code 1 -P Scripts/restaurant/build.py -- Rebuilt
blender -b --python-exit-code 1 -P Scripts/restaurant/check.py -- Rebuilt
python Scripts/restaurant/catalog.py Rebuilt Trattoria.html
RENDER_ONLY=1 python Scripts/restaurant/build.py Rebuilt
python Scripts/restaurant/sheet.py Rebuilt
```

The check reopens the library and all three formats, compares triangle counts and dimensions, checks both UV channels and the bottom plane, and inspects the GLB and Blender textures. The render command produces Cycles previews, including individual views for small items. The viewer can be regenerated independently from the GLBs and shared textures.
