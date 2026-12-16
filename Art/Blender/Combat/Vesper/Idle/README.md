# Vesper 07 · Parasite idle

Six seconds at 24 fps. The eye follows an unseen movement, closes for a long blink, looks back, then blinks more quickly. The red pulse peaks just after each blink. The silhouette rises and falls twice per loop.

- **Vesper_Idle.mp4** shows the animated model with a slow studio camera move and glow. The camera move is for review only.
- **Vesper_Idle.blend** is the editable scene with packed maps, a fixed camera, lights, motion and emissive keyframes. Press Space in the 3D viewport to play. Use Material Preview or Rendered view for the glow. The timeline plays frames 1 through 144, with a matching key at 145 for a smooth repeat.
- **Vesper_Idle.glb** contains a single six-second clip with root movement and eye morphs. The material glow stays constant in this export.
- **motion.json** records each sample, including the closing pose. The three eye controls run from 0 to 1. The centred glance is 0.5. Glow values multiply the original materials' emission strengths. Transform matrices use Blender coordinates.

## Blender controls

| Animated element | Control |
|---|---|
| Overall idle sway | Vesper • Idle object transform |
| Pupil direction and width | Glance and Dilation shape keys on the Parasite mesh |
| Eyelids | Blink shape key on Parasite • Eyelids |
| Pulse | Emission Strength in the Blood, Cinder and Solar material node trees |

## Unreal handoff

The loop is a visual prototype. Gameplay transitions, character rig binding and UE5 testing are separate steps. Check that the selected Unreal import workflow supports morph animations and object transforms. The three glow channels can be recreated with material parameters driven by the supplied values. The exported scene contains no armature.

## Rebuild

The .blend and .glb are self-contained. To regenerate from the original draft, leave this folder under Vesper beside Vesper.blend and Source/studio.py. Run the following from the Vesper folder using Blender 4.3.2. The optional video renderer uses Python with NumPy, Pillow, ModernGL, EGL and FFmpeg.

```bash
blender -b --python-exit-code 1 -P Idle/animate.py
SS=2 python Idle/preview.py
```
