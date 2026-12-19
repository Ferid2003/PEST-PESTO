# Valley environment assets

Open `/Game/Valley/Sourced` in the Unreal Content Browser. The first ten downloads yielded 12 static meshes including one display plane, 31 textures, eight material instances and two ground materials. [The valley study](../../VALLEY.md) uses selected models and materials from this collection. Its terrain also uses [Aerial Grass Rock](https://polyhaven.com/a/aerial_grass_rock) from Poly Haven under CC0. The two 2K JPEG files in PolyHaven/aerial_grass_rock are additional downloads outside the original fetch script.

## First placements to test

| Source | Unreal asset or folder | Intended use |
| --- | --- | --- |
| [Quixel Nordic Coastal Cliff](https://www.fab.com/listings/35d695d8-ac00-4ac5-8bba-1d46e973af68) | Fab/NordicCoastalCliff, mesh `ulmiccava_tier_2` | Open mesh. Face the rock toward the player and bury its edges in the headland beside the dock. Keep the horizon open south of the terrace. |
| [Quixel Layered Rock Cliff](https://www.fab.com/listings/79b84e82-541b-49db-869b-ce3e83d292f5) | Fab/LayeredRockCliff, material `MI_tjtmcg3g` | Test the stratification on exposed slopes below the north-east ruin. The included plane is a material preview. |
| [Poly Haven Coastal Cliff 02](https://polyhaven.com/a/coastal_cliff_02) and [Coast Rocks 02](https://polyhaven.com/a/coast_rocks_02) | PolyHaven/coastal_cliff_02 and coast_rocks_02 | Flank the bay. Inspect seams from the pier, the terrace and the highest rooftop viewpoint. |
| [Rock Face 02](https://polyhaven.com/a/rock_face_02) and [Boulder 01](https://polyhaven.com/a/boulder_01) | PolyHaven/rock_face_02 and boulder_01 | Windmill knoll and vineyard edges. Keep the farm track and future purchase areas clear. |
| [Grass Medium 02](https://polyhaven.com/a/grass_medium_02) and [Shrub 01](https://polyhaven.com/a/shrub_01) | PolyHaven/grass_medium_02 and shrub_01 | Five grass variants for verges. Restrict the 156,012-triangle source shrub to a close-up trial before any PCG scatter. Check opacity, wind and fallback appearance. |
| [ambientCG Ground 091](https://ambientcg.com/view?id=Ground091) and [Gravel 028](https://ambientcg.com/view?id=Gravel028) | ambientCG/Ground091/M_Ground091 and Gravel028/M_Gravel028 | Fine dirt for the Strada and rounded stones along the water. Both use 2K base color, DirectX normal and linear roughness. |

## Sources and verification

The two Quixel downloads are covered by the [Fab Standard License](https://www.fab.com/eula). Keep their source files and imported assets inside the private project. Do not redistribute them as standalone assets. See [Fab/sources.json](Fab/sources.json) for archive and file checksums. The free web downloads do not require adding the listings to an Epic account.

[Poly Haven](https://polyhaven.com/license) and [ambientCG](https://docs.ambientcg.com/license/) supplied the CC0 files recorded in [sources.json](sources.json). The raw downloads are under their respective provider folders. The four GLBs in TestMeshes are derived from Poly Haven. The two coastal meshes together went from 2,203,707 to 100,000 source triangles. See [mesh_stats.json](mesh_stats.json) for counts before Unreal import.

Run `fetch.py` with Python 3 and curl to restore missing CC0 source files. Running Blender 5.3 in background mode with `--factory-startup --disable-autoexec --threads 4 --python-exit-code 1 --python SourceArt/Valley/prepare.py` verifies those sources and regenerates the test GLBs. Neither script changes Unreal content.

Unreal 5.9 loaded all 53 saved assets. Each mesh had a material assigned and both ground materials had all three inputs connected. Nanite was enabled automatically on all 12 meshes. Check foliage shading, fallback silhouettes, material scale, palette, shadow cost and memory in real valley views before approving use at scale. Source triangle counts are not a frame-time measurement.
