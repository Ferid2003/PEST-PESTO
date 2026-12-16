# Blender assets

Assets made in Blender for Pest & Pesto, following the master art direction.

| Folder | Contents |
|---|---|
| `Dishes/` | Finished dishes: pesto spaghetti, pizza margherita, tomato soup, caprese salad |
| `Plants/` | Potted basil, lemon tree, olive tree, fruiting tomato plant |
| `Crops/` | Crop growth stages (`Tomato/`, `Cabbage/`, `Beet/`, `Potato/`, `Onion/`, `Carrot/`, `Rice/`, `Grapevine/` with `Grapevine/Varieties/`, `Basil/`, `Cucumber/`, `Garlic/`, `Pepper/`, `Eggplant/`, `Watermelon/`, `Melon/`, `RedCabbage/`, `Lettuce/`, `SpringOnion/`, `Radish/`, `SweetPotato/`, `Pumpkin/`, `Beans/`, `Corn/`, `Mushroom/` with `Champignon/`, `Porcini/`, `Chanterelle/`, `Truffle/`, `Vanilla/`, `Cocoa/`, `Wheat/`, `Orchard/` with `Lemon/`, `Olive/`), plus shared soil plot, paddy, stake, vine trellis and mushroom log (`Shared/`). Each crop has a `Previews/sheet.png` |
| `Weapons/` | Combat weapon concepts (`Rifle/`: draft rifle with separate magazine, charging handle and bolt; `Rifle/Anim/` has the skeletal mesh `SK_Weapon_Rifle` with actions `A_Rifle_Reload_Empty`, `A_Rifle_Reload_Tactical`, `A_Rifle_Inspect` and mp4 previews). Each has a `Previews/sheet.png` |
| `Previews/` | `design_sheet.png` (all assets side by side) and `report.json` (triangle counts, sizes, materials) |
| `Scripts/` | Python scripts that build, export and render the assets |
| `ASSET_LIST.md` | The plan: what's done and what's next |

Each asset folder has `.blend` (editable source), `.glb`, `.fbx` and `preview.png`.
Scale is real-world metres, pivot at the bottom centre. Meshes are UV-unwrapped and use
PBR materials with flat palette colours (no texture maps yet).

## Rebuilding

```bash
pip install bpy pillow
python Scripts/build_assets.py <output-folder>                 # all assets
ONLY=P2,P3 python Scripts/build_assets.py <output-folder>      # selected assets
python Scripts/contact_sheet.py <output-folder>
python Scripts/crops.py <tomato|cabbage|beet|potato|onion|carrot|rice|grapevine|grapevarieties|basil|cucumber|garlic|pepper|eggplant|watermelon|melon|redcabbage|lettuce|springonion|radish|sweetpotato|pumpkin|beans|corn|champignon|porcini|chanterelle|truffle|vanilla|cocoa|wheat|lemon|olive> <output-folder>       # one crop: stages, shared plot/stake, previews
python Scripts/crop_sheet.py <output-folder>/Tomato
python Scripts/weapons.py all <output-folder>                  # rifle concept: model, side/hero views, reload storyboard
python Scripts/weapon_sheet.py <output-folder>/Rifle
python Scripts/weapon_anim.py <output-folder> [render]          # rifle skeletal mesh + actions (reload empty/tactical, inspect), optional preview frames
```
