# Sources not stored in git

The raw downloads are left out of git. The imported uassets under Content/Valley are enough to open the level. To rebuild from source, download these again into SourceArt/Valley/Fab/<folder> and SourceArt/Valley/PolyHaven or ambientCG.

## Fab (Quixel Megascans, free, Fab Standard License)

Where the exact listing URL was not recorded, the link is a Fab search for the asset name. The Megascans id is in each folder's json.

| Asset | Megascans id | Archive | Link |
|---|---|---|---|
| Beach Cliff | wdqiedw | beach_cliff_wdqiedw_mid.zip | https://www.fab.com/search?q=Beach%20Cliff |
| Granite Cliff | rivav | granite_cliff_rivav_mid.zip | https://www.fab.com/search?q=Granite%20Cliff |
| Grass Clumps | rbdoo | grass_clumps_rbdoo_mid.zip | https://www.fab.com/search?q=Grass%20Clumps |
| Huge Nordic Coastal Cliff | venrdcgga | huge_nordic_coastal_cliff_venrdcgga_high.zip | https://www.fab.com/search?q=Huge%20Nordic%20Coastal%20Cliff |
| Icelandic Black Gravel | tcflbekn | icelandic_black_gravel_tcflbekn_2k.zip | https://www.fab.com/search?q=Icelandic%20Black%20Gravel |
| Icelandic Boulder | sjbv4 | icelandic_boulder_sjbv4_mid.zip | https://www.fab.com/search?q=Icelandic%20Boulder |
| Icelandic Ground Gravel | tcggfhpn | icelandic_ground_gravel_tcggfhpn_2k.zip | https://www.fab.com/search?q=Icelandic%20Ground%20Gravel |
| Icelandic Moss | smkmagnb | icelandic_moss_smkmagnb_2k.zip | https://www.fab.com/search?q=Icelandic%20Moss |
| Icelandic Terrain | taDvf | icelandic_terrain_tadvf_mid.zip | https://www.fab.com/search?q=Icelandic%20Terrain |
| Layered Rock Cliff | tjtmcg3g | layered_rock_cliff_tjtmcg3g_2k_ue_mid.zip | https://www.fab.com/listings/79b84e82-541b-49db-869b-ce3e83d292f5 |
| Massive Nordic Coastal Cliff | veqnci0db | massive_nordic_coastal_cliff_veqnci0db_high.zip | https://www.fab.com/search?q=Massive%20Nordic%20Coastal%20Cliff |
| Mossy Rock Formation | plFhY | mossy_rock_formation_plfhy_mid.zip | https://www.fab.com/search?q=Mossy%20Rock%20Formation |
| Nordic Coastal Cliff | ulmiccava | nordic_coastal_cliff_ulmiccava_ue_mid.zip | https://www.fab.com/listings/35d695d8-ac00-4ac5-8bba-1d46e973af68 |
| tree_aleppo_pine_01_usd |  | tree_aleppo_pine_01_usd.zip | https://www.fab.com/search?q=tree_aleppo_pine_01_usd |
| Tundra Grass | wk2oaeyqx | tundra_grass_wk2oaeyqx_mid.zip | https://www.fab.com/search?q=Tundra%20Grass |
| Tundra Icelandic Rock Boulder Volcanic Small 58 | yieveel | tundra_icelandic_rock_boulder_volcanic_small_58_yieveel_mid.zip | https://www.fab.com/search?q=Tundra%20Icelandic%20Rock%20Boulder%20Volcanic%20Small%2058 |
| Tundra Icelandic Rock Cluster Volcanic Large 03 | yh4kdib | tundra_icelandic_rock_cluster_volcanic_large_03_yh4kdib_mid.zip | https://www.fab.com/search?q=Tundra%20Icelandic%20Rock%20Cluster%20Volcanic%20Large%2003 |
| Tundra Icelandic Rock Cluster Volcanic Large 06 | yibkdhu | tundra_icelandic_rock_cluster_volcanic_large_06_yibkdhu_mid.zip | https://www.fab.com/search?q=Tundra%20Icelandic%20Rock%20Cluster%20Volcanic%20Large%2006 |
| Tundra Icelandic Rock Ledge Volcanic Large 11 | yicqdew | tundra_icelandic_rock_ledge_volcanic_large_11_yicqdew_mid.zip | https://www.fab.com/search?q=Tundra%20Icelandic%20Rock%20Ledge%20Volcanic%20Large%2011 |
| Tundra Icelandic Rock Mossy Volcanic Large 05 | yidocfb | tundra_icelandic_rock_mossy_volcanic_large_05_yidocfb_mid.zip | https://www.fab.com/search?q=Tundra%20Icelandic%20Rock%20Mossy%20Volcanic%20Large%2005 |
| Tundra Mossy Boulder | vivvecldw | tundra_mossy_boulder_vivvecldw_mid.zip | https://www.fab.com/search?q=Tundra%20Mossy%20Boulder |
| Volcanic Dolerite Cliff | qkofQ | volcanic_dolerite_cliff_qkofq_mid.zip | https://www.fab.com/search?q=Volcanic%20Dolerite%20Cliff |

Not downloaded: Megaplants Utah Juniper, Lavender, Heather and Bracken. These are UE-format only and need a Fab sign-in in the launcher.

## Poly Haven and ambientCG (CC0)

Listed with file URLs and sha256 in SourceArt/Valley/sources.json and fetched by SourceArt/Valley/fetch.py:

- coastal_cliff_02: https://polyhaven.com/a/coastal_cliff_02 (CC0-1.0)
- coast_rocks_02: https://polyhaven.com/a/coast_rocks_02 (CC0-1.0)
- rock_face_02: https://polyhaven.com/a/rock_face_02 (CC0-1.0)
- boulder_01: https://polyhaven.com/a/boulder_01 (CC0-1.0)
- shrub_01: https://polyhaven.com/a/shrub_01 (CC0-1.0)
- grass_medium_02: https://polyhaven.com/a/grass_medium_02 (CC0-1.0)
- Ground091: https://ambientcg.com/view?id=Ground091 (CC0-1.0)
- Gravel028: https://ambientcg.com/view?id=Gravel028 (CC0-1.0)

## Left out as regenerable

- SourceArt/Valley/Gaea/Out/Tiles/*.glb (64 tiles) and PP_Backdrop_Height.npy: regenerate with Gaea/tools/compose.py.
- SourceArt/Valley/Gaea/Out/scatter.json: regenerate with Gaea/tools/scatter.py.
- SourceArt/Valley/TestMeshes: early test exports.
