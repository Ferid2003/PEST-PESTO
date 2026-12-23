# Soft Ink style guide: farm, restaurant and kitchen

> **Status:** Chosen direction (Soft Ink, 2026-12-18). Covers farm, restaurant and kitchen; combat art is excluded · **Synced from:** [Claude Doc](https://claude.ai/artifact/DsDqgZee455R8zs2SUhM6t) on 2026-12-20  
> Background landscapes do NOT get the ink outline (2026-12-18 decision).
> This file is the repo copy. If you change the design, edit this file in a PR and log the change in [`Docs/DECISIONS.md`](../DECISIONS.md).

Soft Ink is the look for everything on the day side of Pest & Pesto: animated-film materials and warm light, outlined with a thin warm-brown ink line. Combat and the night arenas are out of scope and keep their own style. Reference renders are in the [visual identity doc](https://claude.ai/artifact/3DwNfkcrriC53eL3EGzJa2), variant C.

![Soft Ink reference: restaurant terrace](img/softink_restaurant.jpg)

![Soft Ink reference: kitchen](img/softink_kitchen.jpg)

![Soft Ink reference: farm beds](img/softink_closefarm.jpg)

These are look-development blockouts. They set the mood, palette, light and line, not final model quality.

## Palette

The art bible palette stays the backbone, nudged warmer and a little richer. Large surfaces (walls, ground, sky) stay calm. Full saturation is kept for food, flowers, signage and interactable items, so the eye lands on what matters.

| Role | Hex | Where it goes |
| --- | --- | --- |
| Plaster | #F3D6A6 | Walls, chimney hoods, interior plaster |
| Bottle green | #1F5E58 | Shutters, doors, stove, chairs |
| Sage | #518476 | Cabinets, sheds, secondary wood paint |
| Terracotta | #C0633D | Roof tiles, pots, floor tiles indoors |
| Honey oak | #B57140 | Tables, counters, cutting boards |
| Chestnut | #75412B | Beams, posts, fences, tool handles |
| Antique brass | #E0A556 | Knobs, lamps, signage letters, hardware |
| Copper | #C8703A | Pans and pots |
| Ivory linen | #FFF1D0 | Cloth, aprons, plates, cushions |
| Deep red | #AA3931 | Checked tablecloths, accents |
| Lemon | #FBB320 | Lemons, flowers, UI highlights |
| Leaf green | #4A8A38 | Crops and foliage, light side |
| Deep leaf | #2F5232 | Foliage shadow mass, cypress |
| Grass | #7FA848 | Lawns and verges |
| Soil | #5A3A26 | Farm beds |
| Ink line | #3A2418 | Outlines: warm dark brown, never pure black |

## Shape and proportion

The soft look comes from edges, not scale. That is the difference between “animated film” and “toy”.

- **Real-world sizes.** Door 2.1 m, table 75 cm, counter 90 cm, chair seat 46 cm, eye height about 165 cm. Check every asset against a 1.8 m mannequin before import.
- **Rounded edges.** Every hard edge gets a bevel: about 1 to 2 cm on furniture and 3 to 5 cm on walls and stone. Bevels use weighted normals so lit edges catch a soft highlight.
- **Gentle inflation.** Silhouettes swell slightly (cushions, loaves, cabbages, fleece). Small things are never scaled up to be cute.
- **Characters and animals.** Near-real body proportions with slightly larger hands and expressive faces. No big heads, and no chibi. Animals stay anatomically believable with soft fur and fleece masses.
- **Plants.** Leaves are grouped into clusters of small leaf cards or sculpted clumps, never single smooth balls. Crops must read clearly as ripe or unripe from 3 m.
- **Wear.** Light chips on painted wood, softened corners, flour dust in the kitchen and dirt at the base of farm beds. It should feel used, not dirty.

## Materials

All surfaces are physically based but painted in spirit: smooth colour fields with soft variation, not photo textures. Every material is an instance of one master material, so the whole world shifts together when we tune it.

| Surface | Roughness | Special layer | Notes |
| --- | --- | --- | --- |
| Plaster, stone | 0.75 to 0.9 | Large soft colour drift, faint bump | No sharp cracks; variation reads at room scale |
| Painted wood | 0.45 to 0.6 | Edge chips showing oak underneath | Soft grain under the paint |
| Bare wood | 0.5 to 0.7 | Visible, gentle grain | Grain follows the plank, low contrast |
| Ceramics, tiles | 0.2 to 0.3 | Clear coat 0.5 | Glaze catches highlights and the ink line sits on it cleanly |
| Copper, brass | 0.3 to 0.4 | Metallic | Warm reflections; slightly tarnished at handles |
| Cloth, linen | 0.85 to 0.95 | Sheen 0.5 | Soft fold forms; checks and stripes as pattern masks |
| Leaves, crops | 0.5 | Subsurface 0.5 | Backlit leaves glow; this is the signature of the look |
| Fruit, vegetables | 0.3 | Subsurface 0.5, clear coat 0.5 | Juicy, saturated, slight specular |
| Dough, cheese, bread | 0.6 | Subsurface 0.4 | Soft and edible-looking |
| Soil | 1.0 | Damp darkening near crops | Darker when watered (gameplay feedback) |

## Ink line

The line is what makes Soft Ink feel authored and grown-up. It sits on top of the rich materials and never replaces them.

- **Colour:** warm dark brown #3A2418, never black. In shadow it can shift slightly toward the shadow colour.
- **Width:** about 1 px at 1080p for most objects, 1.5 px on hero props and characters. It thins with distance and fades out beyond about 40 m, so hills and the skyline stay soft.
- **Where:** silhouettes, object borders and strong creases (above about 55 degrees). There are no lines on soft forms inside one surface, and no line on the sky.
- **Foliage, fur and feathers:** silhouette only, with clumps outlined, not every leaf. This keeps plants calm when the camera moves.
- **Floors and cords:** paving, floor tiles and cables get almost no line. A line on every tile joint makes the ground busier than the furniture on it.
- **Crowded spots:** where many lines meet (distant shutters, railings), they fade by up to 80% so they never turn into a dark patch.
- **Interactables:** the same line, a touch thicker on highlight. It doubles as the “you can use this” cue, instead of a glowing outline.

## Lighting and grade

Warm sun and cool sky, with soft shadows that are never black. Each part of the day has a fixed exposure and colour grade, so it looks the same every session.

| Time | Sun | Shadows | Feel |
| --- | --- | --- | --- |
| Morning prep (clock frozen) | Low, from the east, pale gold #FFE8C8 | Long, cool blue-violet | Fresh, quiet, dew on the farm |
| Day service | High, warm white #FFECD0 | Short and soft, sky-blue fill | Bright, busy, readable |
| Evening service | Low orange #FFB070 setting behind hills | Deep warm, string lights and lamps on | Lamplit, cozy, Farm & Feast plum sky |
| Kitchen interior (all day) | Window daylight plus warm pendants | Soft, warm bounce | Golden, clean, food is the brightest thing |

The grade is slightly punchy and warm, with gentle bloom on lamps and windows and a soft vignette. Avoid an orange-teal film look and grey haze.

## UE5 setup

- **Outline:** a post-process material that finds edges from scene depth and world normals (Sobel), tinted #3A2418 and faded by distance. Each material tags its own line through the Specular value: 0.50 full line, 0.30 outline only (foliage, fur, feathers), 0.20 almost none (floors, cords). No custom depth is needed. The thicker line on highlighted interactables is still to be built.
- **Scripts:** `Unreal/Content/Python/softink_materials.py` builds all of this from `Art/Blender/Scripts/softink/materials.json`, the same file the Blender previews use. Change a colour there, not in the editor. How to run it: [`Art/Blender/SoftInk/README.md`](../../Art/Blender/SoftInk/README.md).
- **Master material:** M\_SoftInk\_Master with switches for macro colour drift, edge wear, grain, pattern mask (checks, stripes, tiles), clear coat, sheen and subsurface. Every asset uses an instance of it.
- **Plants and food:** the subsurface or two-sided foliage shading model, with one shared subsurface profile for leaves and one for fruit and dough.
- **Light:** Lumen GI and reflections, virtual shadow maps, Sky Atmosphere with a directional sun, a real-time sky light and light height fog. Time of day is driven by the game clock, with the presets in the table above.
- **Exposure and grade:** fixed exposure per area (outdoors, kitchen, storage) instead of free eye adaptation, plus one colour LUT per time-of-day preset.
- **Geometry:** bevels baked into the meshes with weighted normals, and Nanite for dense props and foliage clumps. No coplanar faces, so there is no z-fighting.
- **First person:** held tools and arms rendered with UE’s first-person rendering so they never clip into counters, and a near clip of 1 to 5 cm.

## Do and don’t

| Do | Don’t |
| --- | --- |
| Round edges at real scale | Scale props up to look cute |
| Warm brown ink, thin and distance-faded | Black, thick comic outlines everywhere |
| Subsurface glow on leaves, fruit and dough | Flat single-colour plastic surfaces |
| Saturate food, flowers and signage | Saturate walls, ground and sky |
| Cool, soft shadows with colour | Black or grey shadows |
| Leaf clusters with readable ripeness | Smooth ball trees and lollipop plants |
| Near-real characters with expressive faces | Big heads, chibi bodies |
| Lived-in wear (chips, flour, dirt at bed edges) | Grime and heavy realism |

## Rollout

State on 2026-12-23: the models for steps 3 to 5 are remade in Blender (309 meshes, no player or customers). The materials, ink line, import and valley swap are scripted but have not run in Unreal yet, so steps 1, 2 and 6 still need the editor and the owner's review.

1. **Look-dev in UE5:** the outline post-process, the master material and three time-of-day presets, tested on the existing terrace.
2. **Vertical slice:** the terrace, one kitchen station (stove and prep counter) and one farm plot with tomatoes, rebuilt fully to this guide and the quality bar. You sign it off before wider work.
3. **Restaurant and kitchen assets:** furniture, kitchen props, dishes and signage, reworked to the guide.
4. **Farm:** crops by growth stage, beds, tools, the hose and storage.
5. **Animals and characters:** rework the existing animal models and the farmer and chef to the proportion rules.
6. **Polish:** a lighting pass per area, a clipping and scale audit, and screenshots against the reference renders.
