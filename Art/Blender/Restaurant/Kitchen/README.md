# Kitchen props

![Kitchen props](Previews/Collection.png)

Stylized semi-realistic kitchen props in the master palette: bottle green and sage enamel,
cream and ivory, antique brass, honey oak and chestnut, with terracotta, deep red and lemon accents.
Every folder holds `.blend`, `.glb`, `.fbx` and `preview.png`. `Previews/` has the collection sheet,
a hero shot of the range in use (`Hero.png`) and a countertop shot (`Counter.png`).

| Mesh | Size (cm) | Tris | Notes |
|---|---|---:|---|
| `SM_Kitchen_Toaster` | 32 × 18 × 21 | 4,052 | Two deep slots, brass lever, browning dial, crumb tray pull |
| `SM_Kitchen_Oven` | 90 × 68 × 104 | 13,600 | Range with 4 burners and grates, open cavity with wire rack, warming drawer, backsplash |
| `SM_Kitchen_Oven_Door` | 74 × 9 × 44 | 2,068 | Separate so it can swing open; pivot on the hinge line |
| `SM_Kitchen_ChefKnife` | 5 × 34 × 2 | 1,870 | Ground blade, brass bolster, riveted chestnut handle |
| `SM_Kitchen_CuttingBoard` | 25 × 48 × 3 | 1,676 | Honey oak paddle board with hanging hole and chestnut inlay |
| `SM_Kitchen_FryingPan` | 27 × 50 × 8 | 2,026 | Cast iron with brass ferrule and chestnut handle |
| `SM_Kitchen_StockPot` | 31 × 25 × 20 | 2,384 | Copper with steel base band and brass handles |
| `SM_Kitchen_StockPot_Lid` | 25 × 25 × 7 | 1,448 | Separate so it can be lifted; pivot on the rim seat |
| `SM_Kitchen_MokaPot` | 10 × 16 × 19 | 1,008 | Octagonal, bottle green handle and finial |
| `SM_Kitchen_RollingPin` | 6 × 47 × 6 | 2,064 | Honey oak with brass collars |

## Import notes

- Blender units are metres; Unreal imports them as centimetres at the sizes above. Front faces −Y in Blender
  (+Y after Unreal's FBX axis conversion). Pivots sit at the bottom centre, except the pan and pot (centre of
  the vessel), the door (hinge) and the lid (seat).
- **Oven door**: attach at Blender (0, −31, 29.5) cm on the oven, which is (0, 31, 29.5) cm in Unreal.
  It opens by rotating about its local X axis by about 88°.
- **Pot lid**: attach at (0, 0, 20) cm on the stock pot.
- Burner tops sit at 93.7 cm for placing cookware on the range.
- Materials are flat PBR colours (`M_Kitchen_*`, one per palette entry, shared across all props), no textures.
  `M_Kitchen_Glass` is alpha blended; make it translucent in Unreal. UV0 is a smart projection for tiling
  detail textures, UV1 is a lightmap layout.
- Sharp edges are split by angle (40°); bevelled edges are real geometry so they read up close in first person.
- No collision or LODs are included. Use convex decomposition or simple boxes in Unreal.
  `report.json` lists dimensions, triangle counts, materials and attach offsets.

## Rebuild

```bash
pip install bpy pillow
python Scripts/kitchen/build.py <output-folder>        # models + previews (about 4 minutes on 4 CPU cores)
python Scripts/kitchen/sheet.py <output-folder>/Kitchen
```

`EXPORT_ONLY=1` skips rendering; `ONLY=SM_Kitchen_Toaster,hero` renders selected previews;
`SAMPLES` and `PERCENT` lower render quality for quick drafts. Shapes are in `Scripts/kitchen/props.py`.
