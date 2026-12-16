# Vesper 07

**Pest & Pesto • Combat art • Draft 01**

A fictional arena prop with an eye trapped in a brass halo. The broken crest and four talons frame a second glow at the front. Oxblood enamel, worn graphite and narrow ceramic markings keep the eye distinct from the casing.

[Three-quarter view](Hero.png) · [Player view](Player.png) · [Side profile](Profile.png)

## Review

Open the accompanying `Vesper.html` in a WebGL 2 browser. Drag to orbit and scroll or pinch to zoom. The viewer reads the embedded game mesh and offers two material checks alongside the painted view. **Unlit core** disables the glow. **Clay** shows the silhouette and sculpted detail in neutral grey. The lighting is approximate. The three PNG images use Blender Cycles.

## Files

- `Vesper.blend` contains nine editable art groups with packed textures. Use Material Preview to see the painted surfaces.
- `SM_Combat_Vesper_Draft.glb` contains one static mesh with 61,264 triangles, five material slots, UVs, tangents and embedded textures. The four accent materials use emissive strength.
- `SM_Combat_Vesper_Draft.fbx` is an alternative geometry export. Reconnect texture masks and emissive colors manually if your importer drops them.
- `Textures/` contains the 2,048 × 2,048 base color, tangent-space normal and packed masks. Use sRGB for base color only. The normal map uses the OpenGL green-channel convention. The mask channels are neutral white, roughness and metallic in RGB order. The surface UVs deliberately reuse atlas regions.

This is a static visual draft for first-person review. There is no gameplay logic, animation rig, collision, secondary lightmap UV set or distance LOD. It has been round-tripped in Blender. Unreal import and performance remain untested.

## Rebuild

The source generates one art asset. Run the scripts from this directory in a working copy. Texture generation requires Python, NumPy, Pillow, SciPy and DejaVu Sans. Geometry and validation use Blender 4.3.2. The render script uses Python with bpy 5.3 and Cycles.

```bash
python Source/finish.py
blender -b --python-exit-code 1 -P Source/vesper.py
blender -b --python-exit-code 1 -P Source/validate.py
python Source/studio.py Hero Player Profile
python Source/viewer.py Vesper.html
```
