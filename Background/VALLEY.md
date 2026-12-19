# Pest & Pesto valley review

Open `/Game/Valley/Maps/L_Valley` in the Unreal 5.9 Content Browser. The original FarmValley prototype, LookDev takes and arena stay separate. The level shows a proposed expanded estate, with construction stages visible together. Plan coordinates use metres east and north. Unreal uses centimetres with north toward negative Y.

## Pass 5 · Terrain and rock integration · 19 December 2026

Compare [the new Unreal captures](../Art/Renders/ValleyPass5) with [the planting pass](../Art/Renders/ValleyPass4). Grove looks across the western ledge. Mill checks the orchard margin. Belvedere shows the ridge and mountain materials at the estate scale. The buildings, roads, mountain silhouettes and 64 Gaea tiles retain their previous positions and shapes.

The terrain now reads a 608 m placement map. Its red channel controls contact shading, green controls exposed gravel and the final two channels store the height of the valley triangles. The rock shader reads the same height to darken the base of each stone and combines the original Fab textures with Icelandic moss and gravel. Overrides are local to 21 actor components. Two new terrain parents use the ridge material instances so the existing seasonal controls remain available. The mountain shader uses a second mask baked from differences between the Gaea height field and progressively smoother versions of it.

The pass lowered 303 exposed boulders and added 4,326 loose stone instances, 301 young 3D pines and 1,504 distant representations. The reopened level contained 290 actors, 12 cameras and 81 populated Flora groups. The 50,987 Flora placements include stones and tree crown pieces. They exclude the older Backdrop scatter groups. Check cost on target hardware separately.

### Rebuild and recovery

The saved assets are sufficient for viewing. For a rebuild from Pass 4, load the entire valley, import `valley_surface as w` in the Unreal editor, then use the following stages.

1. Run `w.export()` for the base tree, shrub and rock placements. In Blender's Python, run `-I SourceArt/Valley/Surface/bake.py` with the existing Gaea Out3 height field. The two masks are data textures. Keep the footprint texture linear and uncompressed to preserve the packed elevation.
2. Run `w.masks()`, `w.build_ground()`, `w.ground()`, `w.rock_master()`, `w.rock_instances()` and `w.build_peaks()` in separate editor calls. Allow shader workers to settle between builds. The first combined build triggered a DirectX 12 GPU hang. The separate builds completed with three shader workers and a temporary 24 FPS cap. Those settings were supplied at launch and leave project configuration unchanged.
3. Run `w.r.palette()`, `w.seat()`, `w.pockets()` and `w.bark()`. Check `w.p.audit()` and the cameras before saving with `w.v.save()`. Regenerate the footprint mask if the original planting or boulder locations change substantially. Small loose stones and new saplings are deliberately excluded from the footprint bake.

The partial snapshot in `Saved/ValleyReview/PreSurface_20261219_220423/Before.zip` contains the preceding map, external actors and objects, scripts, Ridge and Flora materials, and notes. It requires the rest of the project. Restore in a separate copy and replace the valley actor and object folders as units to avoid leaving newer actors in place.

## Pass 4 · Pines, orchard and meadow · 19 December 2026

The saved level opens in Summer / Morning. Review the western ledge at `CAM_V_Grove`, the mill meadow at `CAM_V_Verge`, the gardens at `CAM_V_Mill` and the whole estate at `CAM_V_Belvedere`. Unreal captures are in [Art/Renders/ValleyPass4](../Art/Renders/ValleyPass4). The four seasonal frames share the Verge camera. The two Mill frames share the garden camera.

In the Unreal Python console, import `valley_flora as p` and call `p.study('Autumn','Sunset')`. Use Spring, Summer, Autumn or Winter with Morning, Sunset or BlueHour. This extends the ridge studies with seasonal shrub and grass tints. The presets write shared material instances immediately. Use `p.study('Summer','Morning')` to restore the default before saving. In async Unreal Python use `import valley as v` and `await v.render('Grove',1920)` after the light settles.

These are static previews. Pine, olive and citrus keep their leaves. There is no automatic clock, wind, leaf drop or snow accumulation on branches. The pass leaves the buildings, crops, garden flowers and two piazza cypresses as staged. The new instances use distance culling and no collision. Check shadows, transparency cost, memory and transitions in play on the 4 GB target before performance sign-off.

### Planting and source assets

- The reopened map contained 282 actors. `p.audit()` checked 73 populated hierarchical instanced mesh components with 44,856 placements. That includes 1,053 3D pines, 2,005 distant pine cards, 3,704 shrubs, 37,063 grass clumps, 664 crown pieces on 166 existing orchard trees and 367 rocks. The empty former Ridgetop card group is excluded.
- The three new Quixel packs are [European Spindle](https://www.fab.com/listings/f3c45cd9-f301-4358-8699-b5bbf436c851), [Elderberry](https://www.fab.com/listings/d72dd7bb-d514-4a14-8b4b-3333c99057fb) and [Xeric Grass](https://www.fab.com/listings/5f33480b-6701-40e5-8bb6-5fe77504225c). The raw Fab packs stay private in `SourceArt/Valley/Fab`. This pass also uses the existing Aleppo Pine USD, Tundra Grass, Grass Clumps and four boulder scans.
- The Aleppo branches and trunks derive from the Fab USD. The needle texture and distant silhouette were baked locally. The orchard keeps the original wood, fruit and locations. A component material masks its old foliage. Tinted Spindle pieces approximate the olive and lemon crowns. They are not botanical scans of the fruit trees.

### Rebuilding the pass

1. The imported meshes in `/Game/Valley/Flora` and materials in `/Game/Valley/Fab` are ready to use. Skip imports when changing distribution. For a pine source rebuild, run `aleppo.py`, `triangulate.py`, then `far.py` under `SourceArt/Valley/Flora` in Blender 5.3 background mode with factory startup. The bake reuses an existing T_AleppoSpray.png. Then use `p.import_pines()`, `p.tint()` and `p.coverage()` in the editor.
2. To restore missing shrub and grass meshes run `p.import_set(key)` separately for Spindle, Elder and Xeric. Keep the existing Spindle material and textures under `/Game/Valley/Fab/Spindle`. The planted meshes use the lighter variants listed in `p.SPECIES`. The full source Spindle meshes are unnecessary for scattering.
3. Load the complete Pass 3 valley with its original planting groups. Keep the hidden original batches as placement sources. Back up local edits first. Run `p.canopy()`, `p.groundcover()`, `p.shade()`, `p.finish()`, `p.talus()`, `p.woodfloor()`, `p.glades()`, then `p.orchard()`. These calls replace instances in the corresponding Flora folders. Review `p.audit()` and the cameras before `v.save()`.

After applying the Background folder to a local project, call `p.coverage()` once to apply the Aleppo spray mip setting used for the renders. The local texture change is excluded from this public diff.

The pre-planting map, external actors and scripts are archived in `Saved/ValleyReview/PreFlora_20261219_143712/Before.zip`. This is a partial snapshot. Restore in a separate project copy with the original asset dependencies and replace the valley actor folder as a unit to avoid keeping newer actors.

## Pass 3 · Split Crown and the valley rim

The current level uses 64 separately imported Nanite meshes under `/Game/Valley/Ridge`. The earlier meshes remain in `Backdrop`. The coast, arch, roads, structures and gameplay markers retain their original locations. A03, A04 and the oversized first cliff scatter have their component visibility disabled so that World Partition reloads keep the old geometry out of the frame.

The day and season studies are editor controls. In Unreal Python, with the valley open and its actors loaded, run `import valley_ridge as r` and then `r.study('Summer','Morning')`. The first argument accepts Spring, Summer, Autumn or Winter. The second accepts Morning, Sunset or BlueHour. Let the sky settle before capturing. The terrain palette call writes the three shared Ridge material instances immediately. The light presets update the sky materials and level actors. Return to Summer and Morning after comparing. Use `await valley.render('WideNorth',1920)` in an async Unreal MCP Python session for the north frame.

Season changes currently affect the meadow, moss, high snow, and frost on the outer slopes. These controls do not simulate a running clock, weather, snow on props, deciduous tree changes or farm production.

### Rebuilding the pass

1. Keep the existing Gaea export and guide. Run `compose.py`, `scatter.py`, then `check_ridge.py` in `SourceArt/Valley/Gaea/tools` using Blender's bundled Python with `-I`. Output goes to `Out3`. The older `Out` files remain available. The geometry tests use the same route centre lines as the level.
2. In Unreal Python import `valley_backdrop as b, valley_ridge as r, valley as v`. Run `b.masks(r.DEST,r.SRC)` then `r.masters()` to rebuild the two material graphs if needed. These change shared assets. Back up local edits before rebuilding.
3. For each start index i = 0, 8, …, 56 run `b.tiles(i,i+8,r.DEST,r.SRC)` in its own call and allow it to finish. Skip tile imports for palette or scatter changes.
4. On the authored valley level with all 64 tile actors and original scatter groups loaded, run `r.switch_tiles()`, `r.retire()`, `r.surface()`, `r.trees()`, then `r.scatter()`. The scatter call refits existing HISM groups to the generated surface and adds contour ledges. Follow with `r.foothills()`, `r.backing()` and `r.overview()`. Review the map before saving with `v.save()`.

The summer morning save was reopened in UE 5.9. The check counted 206 actors, all 64 Ridge tiles, 30,313 Fab instances in 25 HISM actors and three hidden first-pass components. The hill belts use two additional instanced tree groups with shadows disabled. The steepest goods route measured 11.81% along its centre line. The pedestrian chapel path remains steep at 28.19%. Hardware performance, transitions and gameplay traversal still need testing.

The Unreal review frames are stored in `Saved/Shots/Pass3`. The pre-edit code, backdrop assets, map and valley actor packages are archived in `Saved/ValleyReview/20261219_140900/Before.zip`. This is a partial snapshot of the changed areas. It relies on the original Fab, farm and other project assets remaining installed. The Pass 2 instructions below describe the earlier version.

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
