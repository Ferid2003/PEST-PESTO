# Vesper 07 · First-person action study

Play **Vesper_Player.mp4** to review one second of Hold, the full reload and one second of Hold. Both clips use the original 29 mm Player view at 16:9. The camera stays fixed. Vesper lifts with the right glove to show the cell, moves briefly on contact, then settles into the original pose. The largest rotation from rest is 4.92°.

**Vesper_Reload_SFX.mp4** isolates the reload. **Vesper_Reload_Slow.mp4** plays it at half speed without audio. **Vesper_Actions.mp4** shows Inspect, Recoil and Reload in sequence with labels. The player preview, action reel and SFX clip use temporary synthesized sound. The four individual clip videos are silent and have no titles.

| Clip | Blender frames, inclusive | Duration at 30 fps | Action |
| --- | --- | --- | --- |
| Inspect | 1–115 | 3.80 s | The hands turn Vesper toward the player. Its pupil glances back before the arms lower. |
| Recoil | 116–150 | 1.13 s | An amber pulse jolts both arms. The eye flinches and the hands settle. |
| Reload | 151–217 | 2.20 s | The cell meets Vesper at frame 191. The eye opens and the left hand returns. |
| Hold | 218–278 | 2.00 s | The pupil shifts subtly while both arms stay still. |

The clips share a rest pose. Each video omits the repeated end pose. The action reel runs for 214 frames at 30 fps. The player preview runs for 252 frames at 60 fps. For Hold and Reload the renderer samples the GLB between keyframes to produce 60 fps. The Blender scene and GLB include all four endpoints.

## Edit

Open **Vesper_Actions.blend** in Blender 4.3.2 and press Space in the camera view. Use the timeline markers to move between actions. Set the playback range from the table to loop one section. The maps are packed into the scene.

- Vesper carries the model and right glove. Gauntlet.L moves independently. Its Clasp and Release shape keys animate the fingers.
- Bracer.L and Bracer.R animate the forearms. These custom preview gloves are separate from any player character.
- Glance, Dilation and Blink control the parasite. The four emissive materials have animated strengths. The power cell, light burst and motes are animated meshes. A single cell mesh moves below the camera during the exchange. Its three illuminated stripes brighten on the return in the video renderer.
- The MP4 renderer uses its own studio lighting, light spill and bloom. Blender and other renderers will shade the assets differently.

## Exchange

**Vesper_Actions.glb** includes the view camera, packed textures and four named animations using object transforms and morph weights. Play one action at a time from the supplied camera at 16:9. Material emission stays constant in the GLB. The pulse multiplier for each frame is in **motion.json**. All motion samples in that file use Blender coordinates and quaternions in WXYZ order.

These are game animation prototypes. No character skeleton is included. Integration with the game's arm rig, animation states, sounds and effects, and validation in UE5 remain separate work.

## Rebuild and verify

Keep the Actions and Idle folders together. From their parent directory, the first command regenerates the source scene, GLB and motion data using Idle/Vesper_Idle.blend. The second compares the Blender and reimported GLB poses with every saved motion sample and checks the original Player framing, the fixed Hold, the rotation range in Reload, visibility of the cell and glove alignment during contact.

```bash
blender -b -t 2 --python-exit-code 1 -P Actions/build.py
blender -b -t 2 --python-exit-code 1 -P Actions/verify.py
python Actions/preview.py
python Actions/reel.py
```

Video generation uses Python 3, NumPy, Pillow, ModernGL with EGL and FFmpeg with libx264. The optional reel adds SciPy, DejaVu Sans and Mono from the standard Debian font directory, and the FFmpeg drawtext filter. SS defaults to 2 for supersampling. Set SS=1 for quicker previews.
