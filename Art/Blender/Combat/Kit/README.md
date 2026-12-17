# Combat Kit — Vesper-family weapon pipeline

Shared Blender (bpy 5.3) tooling for the combat weapons. The **Vesper** is the reference build, and the kit reuses its atlas,
materials and modelling helpers. Each new weapon has its own base model, theme and first-person animations.

| Weapon | Class | Base model | Theme | Reload | Inspect |
|---|---|---|---|---|---|
| **Warden 02** | Pistol | Six-shot revolver, swing-out cylinder | Blued steel, aged ivory, smoked brass · ember-gold glow | Cylinder out, eject six cases, speedloader, flick shut, cock | Flick open, spin, flick shut, roll to the grip |
| **Hornet 04** | SMG | Side-fed (horizontal magazine on the left) | Grimy hazard mustard/black · toxic green | Pull and toss the side mag, seat and slap, rack bolt | Hazard side, rail roll, tap the venom canister |
| **Maw 03** | Shotgun | Over/under break-action | Hellforge iron, forge scales · smouldering seams | Lever, break, extract, two shells, snap shut | Crack open to the glowing chambers, snap, rib roll |
| **Heron 05** | Sniper | Coil railgun, battery magazine | Arctic night grey, copper coils · electric blue | Coils power down, battery swap, charger, surge | Coil side, scope roll, tap a coil, the arcs flare |
| **Lantern 09** | Special | Fork arc-caster, floating crystal | Void violet, tarnished silver · violet glow | Crystal gutters, pulled out and tossed, fresh crystal slid in, re-ignition | Open hand under the crystal, spin-up, prong roll |

## Files
- `kit_base.py`: the Vesper atlas material, glow materials, primitive helpers (`plate`, `block`, `disk`, `ring`, `orb`, `strand`, `stud`, `stripe`, `inset`).
- `kit_parts.py`: shared parts:
  - `vgrip()`: the Vesper grip. Every long gun shares it, so the right-hand pose is shared too.
  - `serial`, `eye`, `talon`, `ribs`.
  - Detail helpers: `panel` (trim and screws), `seam`, `screw`, `grille`, `cable`.
- `kit_finish.py`: the per-weapon `THEME`:
  - Recolours the atlas tiles into `T_<Name>_BaseColor.png`, keeping the Vesper wear.
  - Sets the glow colours and strength, and builds the serial plate.
  - Builds one object per part, saves `<Name>.blend` and exports `SM_Combat_<Name>_Draft.glb/.fbx`.
- `kit_studio.py`: Vesper studio renders (`Hero`, `Profile`, `Player`).
- `kit_fp.py`: the first-person animation engine:
  - Placeholder gloved arms with finger FK.
  - PCHIP-keyed gun, part and prop tracks, with space-switching wrist poses for hands locked to magazines, drums and shells.
  - Per-frame glow effects.
- `make_showcase.py`: title cards plus every reload and inspect, concatenated into one video.
- `Design_Review.png`: the design sheet that was approved.

## Build
```bash
python Art/Blender/Combat/Warden/Source/warden.py                    # model -> Warden.blend, glb, fbx, textures
SAMPLES=24 PCT=80 python Art/Blender/Combat/Kit/kit_studio.py Art/Blender/Combat/Warden/Warden.blend Hero Profile
python Art/Blender/Combat/Kit/kit_fp.py Warden reload 75 12 fp_frames # frames -> fp_frames/Warden/reload/
python Art/Blender/Combat/Kit/make_showcase.py Combat_FP_Showcase.mp4  # after each FP_<Weapon>_<anim>.mp4 exists
```
Use `SIDECAM=L` or `SIDECAM=R` with `kit_fp.py <Weapon> poses` to check hand placement from outside the first-person view.

## Spaces used by the animation specs (`<Weapon>/Source/<weapon>_fp.py`)
- **Model space:** the modelling scripts' centimetres, muzzle toward −X. `gp(x, y, z)` converts a model point.
- **Gun space:** metres, muzzle toward +X, with +Y as the side the player sees.
- **World:** the camera sits at the origin looking down +X. `BASE` places the gun at the lower right.
