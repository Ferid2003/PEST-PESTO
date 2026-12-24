# Blender assets

Assets made in Blender for Pest & Pesto, following the master art direction.

| Folder | Contents |
|---|---|
| `Dishes/` | Finished dishes: pesto spaghetti, pizza margherita, tomato soup, caprese salad |
| `Restaurant/` | [Trattoria collection](Restaurant/README.md) with five new dishes, separate portions, six ceramics, three cutlery sets and three kitchen tools |
| `Plants/` | Potted basil, lemon tree, olive tree, fruiting tomato plant |
| `Crops/` | Crop growth stages (`Tomato/`, `Cabbage/`, `Beet/`, `Potato/`, `Onion/`, `Carrot/`, `Rice/`, `Grapevine/` with `Grapevine/Varieties/`, `Basil/`, `Cucumber/`, `Garlic/`, `Pepper/`, `Eggplant/`, `Watermelon/`, `Melon/`, `RedCabbage/`, `Lettuce/`, `SpringOnion/`, `Radish/`, `SweetPotato/`, `Pumpkin/`, `Beans/`, `Corn/`, `Mushroom/` with `Champignon/`, `Porcini/`, `Chanterelle/`, `Truffle/`, `Vanilla/`, `Cocoa/`, `Wheat/`, `Orchard/` with `Lemon/`, `Olive/`), plus shared soil plot, paddy, stake, vine trellis and mushroom log (`Shared/`). Each crop has a `Previews/sheet.png` |
| `Animals/` | [Farm animals tracking list](Animals/README.md): growth stages, timer products and model status. `Sheep/` has lamb, juvenile, adult and shorn adult, plus wool, milk, pecorino and leg of lamb |
| `Characters/` | [Player characters](Characters/Player/README.md) Marco and Lucia: rigged, with 45 animations each |
| `Combat/` | Arena combat art. Six weapons built on the shared [Kit](Combat/Kit/README.md): Vesper, Warden pistol, Hornet SMG, Maw shotgun, Heron railgun and Lantern arc-caster. Also the [Maw "Basilisk" legendary skin](Combat/Maw/Legendary/README.md), and four [parasite enemies](Combat/Enemies/README.md): Gnawling, Husk, Sporemaw and Brood Tyrant |
| `Combat/Bastion/` | [Gothic fortress kit](Combat/Bastion/README.md) for the night arena: walls, arcades, vaults, stairs, altar, towers and the valley portal |
| `SoftInk/` | [Soft Ink set](SoftInk/README.md): the whole day side in the current art style (buildings, farm, crops, animals, restaurant, kitchen). Replaces the older flat-coloured models in the game |
| `Previews/` | `design_sheet.png` (all assets side by side) and `report.json` (triangle counts, sizes, materials) |
| `Scripts/` | Python scripts that build, export and render the assets |
| `ASSET_LIST.md` | The plan: what's done and what's next |

Each asset folder has `.blend` (editable source), `.glb`, `.fbx` and `preview.png`.
Scale is real-world metres, pivot at the bottom centre. Meshes are UV-unwrapped and use
PBR materials. The restaurant collection uses a shared texture atlas. The original dishes, plants and crops use flat palette colours.

## Rebuilding

```bash
pip install bpy pillow
python Scripts/build_assets.py <output-folder>                 # all assets
ONLY=P2,P3 python Scripts/build_assets.py <output-folder>      # selected assets
python Scripts/contact_sheet.py <output-folder>
python Scripts/crops.py <tomato|cabbage|beet|potato|onion|carrot|rice|grapevine|grapevarieties|basil|cucumber|garlic|pepper|eggplant|watermelon|melon|redcabbage|lettuce|springonion|radish|sweetpotato|pumpkin|beans|corn|champignon|porcini|chanterelle|truffle|vanilla|cocoa|wheat|lemon|olive> <output-folder>       # one crop: stages, shared plot/stake, previews
python Scripts/crop_sheet.py <output-folder>/Tomato
python Scripts/animals.py sheep <output-folder>       # sheep stages + products, previews
python Scripts/crop_sheet.py <output-folder>/Sheep
```
