# Approved tools and libraries

Approved 2026-12-20 from a review of a public list of free game-dev resources. Licenses as stated by each project; check again before shipping. Every third-party file that goes into the game is logged in [`CREDITS.md`](CREDITS.md).

## In use now
| Tool | Use in Pest & Pesto | License | Notes |
| --- | --- | --- | --- |
| [Poly Haven](https://polyhaven.com/) | PBR textures (wood, plaster, terracotta, stone, fabric), HDRIs, scanned props | CC0 | Tint to the Soft Ink palette; photoreal raw textures are off-style |
| [ambientCG](https://ambientcg.com/) | Tileable PBR materials (soil, ground, tiles) | CC0 | Same as Poly Haven |
| [Fab free Megascans](https://www.fab.com/) | Rocks, foliage, ground for the valley backdrop | Fab EULA (approved by the owner) | Megaplants need an Epic sign-in |
| [Mesh2Motion](https://mesh2motion.org/) | Auto-rig and animations for animals (bird, fox and horse rigs) and humans | MIT code, CC0 animations | Browser or offline app; exports GLB or FBX. Trial on one animal first |
| [Mixamo](https://www.mixamo.com/) | Humanoid rigs and mocap (farmer, customers, humanoid enemies) | Free Adobe account | The owner runs it with their account |
| [Handcraft](https://kevintngo.github.io/handcraft/) | First-person hand animations | MIT | Trial: export format and skeleton not yet checked |
| [Freesound](https://freesound.org/) | Kitchen, farm and animal sounds | Use CC0 only (CC-BY needs credit) | Log each sound in CREDITS.md |
| [Sonniss GDC bundle](https://sonniss.com/gameaudiogdc/) | Studio SFX for combat | Royalty-free, no credit; no AI training | Fine to ship; never feed it to AI generators |
| [Game Programming Patterns](https://gameprogrammingpatterns.com/) | Architecture reference: Type Object (data assets), Observer and Event Queue (rewards, tycoon events), Component | Free book | Read one chapter, not the book |
| [The Level Design Book](https://book.leveldesignbook.com/) | Blockout, flow and sightlines | Free book | Read one chapter |
| [Game Accessibility Guidelines](https://gameaccessibilityguidelines.com/) | Checklist for every new UI screen | Free | |
| Gaea 3 (Community) | Terrain and backdrop heightmaps | Owner's install | GUI only, 1K builds |

## Approved for later
| Tool | When |
| --- | --- |
| [AccuRIG](https://actorcore.reallusion.com/auto-rig/accurig) | If Mixamo finger weights are poor on first-person arms |
| [Red Blob Games](https://www.redblobgames.com/) | Enemy pathfinding and flow fields, when the behaviour system starts |
| [EmberGen free VDBs](https://jangafx.com/software/embergen/download/free-vdb-animations) | Combat smoke and fire as Sparse Volume Textures (CC0), if the owner's combat art plan wants it |
| [RenderDoc](https://renderdoc.org/) | GPU performance pass (UE has a RenderDoc plugin) |
| [Game UI Database](https://www.gameuidatabase.com/), [Interface In Game](https://interfaceingame.com/) | Human reference before designing a new menu |
| [game-icons.net](https://game-icons.net/) | Placeholder icons (CC BY 3.0: needs a credit) |
| [glTF-Transform](https://gltf-transform.dev/) | Shrinking GLB exports if the repo grows |

## Already set up
- Unreal MCP (Epic's ModelContextProtocol plugin with All Toolsets) on the owner's PC.
- [Epic's Unreal Engine skills plugin for Claude Code](https://github.com/EpicGames/unreal-engine-skills-for-claude-code-plugin).
- Headless Blender Python (`pip install bpy`) for asset scripts.

## Not used
Engine-specific tools for Three.js, Godot or Unity; 2D level and pixel tools; TRELLIS.2 and SkinTokens (need a large GPU); Blockbench and the low-poly asset registries, including Kenney (off-style, and barred by the [visual quality bar](Design/VisualQuality.md)).
