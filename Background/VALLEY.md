# Pest & Pesto valley review

Open `/Game/Valley/Maps/L_Valley` in the Unreal 5.9 Content Browser. The original FarmValley prototype, LookDev takes and arena stay separate. The level shows a proposed expanded estate, with construction stages visible together. Plan coordinates use metres east and north. Unreal uses centimetres with north toward negative Y.

## Camera review

These are Unreal SceneCapture2D renders from the level. The first six cameras and presets can be inspected using the Outliner folder Valley/Cameras. The two evening views use the same cameras as their morning counterparts.

| View | Review question |
| --- | --- |
| [Looking inland](Saved/Shots/Valley_Arrival_20261219_010332_753664.png) | Can the player distinguish the guest lane from the farm and stable tracks? |
| [Toward the sea](Saved/Shots/Valley_Estate_20261219_010249_054218.png) | Does the shoreline read clearly behind the windmill and the courtyard? |
| [North-up plan](Saved/Shots/Valley_Plan_20261219_010311_503714.png) | Are the arrival stop, junction, pens, fields, vineyard, ruined chapel and dock in the intended relation? |
| [Piazza morning](Saved/Shots/Valley_Piazza_20261219_010301_738622.png) and [after dark](Saved/Shots/Valley_Piazza_20261219_010224_637280.png) | Can a guest find the front door through the cypresses? |
| [Terrace morning](Saved/Shots/Valley_Bay_20261219_010322_979632.png) and [sunset](Saved/Shots/Valley_Bay_20261219_010237_827819.png) | How much of the bay should be visible through the fields? |
| [Farm track after reopening](Saved/Shots/Valley_Mill_20261219_010647_439982.png) | Does the mill work as a landmark from the lane? |

## What the first pass covers

The terrain, sea, island silhouettes, road surfaces and building shells use procedural geometry in Unreal. The farm kit, Quixel and Poly Haven rocks, vegetation, crops and animals are instanced. The extra [Aerial Grass Rock material](https://polyhaven.com/a/aerial_grass_rock) from [Poly Haven](https://polyhaven.com/license) uses 2K CC0 color and DirectX normal maps. Both downloads passed the provider's checksum test. See [source asset inventory](SourceArt/Valley/README.md).

On reopening, the editor loads the Valley actor folders using [valley_review.py](Content/Python/valley_review.py). This keeps editor previews complete while leaving runtime streaming independent. The reload test counted 104 authored actors plus two World Partition actors, 6,567 instances, six cameras and 17 kitchen TargetPoints. Keep the project's external actor and object directories with the map when copying it.

In Unreal's Python console, run `import valley` then `valley.lighting_preset("Sunset")`, `valley.lighting_preset("BlueHour")` or `valley.lighting_preset("Morning")`. The saved state is Morning. Return to Morning before saving if you want to keep it as the default. For an interactive view, pilot a CAM_V_ actor. In the local editor MCP Python tool, `import valley` followed by `await valley.render("Bay")` writes a timestamped still under Saved/Shots. The camera names are Arrival, Estate, Plan, Piazza, Bay and Mill.

## Route check

`valley.grades()` reads successive centerline vertices of the reopened Unreal road mesh, spaced at most one metre apart. The Strada measurement stops at the dock square. The jetty continues out to sea.

| Segment | Length in m | Width in m | Peak longitudinal grade |
| --- | ---: | ---: | ---: |
| Strada | 218 | 5 | 11.00% |
| Farm and stable tracks combined | 197 | 4 | 0% |
| Service connection including overlaps | 9 | 4 | 0% |
| Vineyard staff gate | 12.4 | 1.92 | 2.58% |
| Vineyard cross path | 24 | 2.25 | 6.52% |
| Vineyard north turn | 18 | 2 | 2.85% |
| Vineyard guest path | 75 | 2 | 11.81% |
| Mill path | 21.84 | 2.6 | 11.43% |
| Chapel footpath | 62.8 | 2.5 | 28.19% |

The chapel approach is a steep pedestrian route. The brief's 12.5% limit applies to goods routes. These measurements exclude transitions, clearances, steps, collisions and playtesting. The mill uses the dedicated section's coordinate (−66, −29), one metre farther south than the overview table. The north service gate uses the gap between the press and cellar. The terrace camera looks southwest.

## Open work

The buildings, dock, shoreline and distant mountains are first-pass forms. The restaurant interior and utility buildings still need detailed apertures, circulation and furnishings. Check rock intersections, sparse slopes, foliage silhouettes, contact shadows, the chapel approach and water detail. The lighting presets are editor studies. The seasonal system, continuous gameplay clock, purchase states, navigation, multiplayer traversal tests, final streaming cells, HLODs and target-hardware profiling remain outstanding.

## Pass 2 backdrop (December 2026)

Beyond about 150 m the valley now sits inside an 8 × 8 km backdrop: eroded limestone range, the Split Crown gorge peak to the north, stepped sea islands, sea stacks and an arch to the south-east. The playable valley ground is unchanged.

Pipeline, all rerunnable:

1. `SourceArt/Valley/Gaea/tools/guide.py` writes the macro guide (`Guide/PP_Guide.png`).
2. Gaea 3 (`SourceArt/Valley/Gaea/PP_Backdrop.terrain`) erodes it. Gaea Community only builds from the GUI, at 1K; export Height as EXR into `Build/`.
3. `tools/compose.py` (Blender's Python) adds Gaea's erosion as detail, recuts the gorge, carves gullies and ledges on the crown, builds the islands, stacks and arch, and writes the masks, 64 GLB tiles and `Out/Arch/BD_SeaArch.glb`.
4. `tools/scatter.py` places the Fab meshes (about 29,400 instances) into `Out/scatter.json`.
5. In the editor, rebuild in small steps and save after each one (a single large call froze the editor once):
   `import valley_backdrop as vb, valley_fab as vf`
   - `vb.retire_first_pass(); vb.wide_cams(); vb.cypress(); vb.hills_material()`
   - `vb.material(); vb.masks()`
   - `vb.tiles(a, a+8)` for a = 0, 8 … 56
   - `vb.place(); vb.arch()`
   - `vf.scatter()`
   - `vb.preset('Morning')`

   Call `valley.save()` after each step.

Lighting: use `vb.preset('Morning' | 'Sunset' | 'BlueHour')`. It runs `valley.lighting_preset` and then `vb.sky_pass`, which sets the aerial perspective, the thin coastal height fog, the 'Peak clouds' volumetric layer (MI_V_Clouds) and the 'Pale moon'. `valley.lighting_preset` on its own restores the first-pass fog.

Assets: Fab Megascans are in `/Game/Valley/Fab/<Asset>`, with sources and zips in `SourceArt/Valley/Fab/`. Backdrop tiles, materials and masks are in `/Game/Valley/Backdrop`. 'A01  Limestone valley' now uses M_V_Hills: the meadow look on the floor, and moss, gravel and rock on the outer slopes. M_V_Field is unchanged, and `valley.ground()` would put M_V_Field back. The first-pass A03/A04 peaks and islands are hidden, not deleted.

Review cameras: the six originals plus CAM_V_WideNorth, CAM_V_WideSE and CAM_V_TerraceNorth (eye level in the piazza). Renders are in `Saved/Shots/Pass2/P2a_*`, `P2b_*` and `P2c_*`.

Open items for the backdrop:
- A vertical crease in the valley's own north hill. It comes from `valley.H` and is visible from WideNorth.
- The outer slopes still read brown rather than mossy green.
- No waterfalls yet.
- Megaplants (Utah juniper, lavender, heather, bracken) need a Fab sign-in. The Aleppo pine USD is not imported.
- The volumetric clouds are noisy at the reduced sample counts.
- Frame time on the 4 GB / 6 GB GPUs has not been profiled with the tiles and scatter loaded.
