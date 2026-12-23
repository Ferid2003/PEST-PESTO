# Valley background (pass 2)

This folder holds the L_Valley level and its background work: the Gaea backdrop terrain, Fab Megascans imports, sky, clouds and scatter. It is kept apart from `Unreal/` for now.

## Use it in the Unreal project

1. Copy `Background/Content/` into `PestPesto/Content/`, merging folders:
   - `Content/Valley/`
   - `Content/__ExternalActors__/Valley/`
   - `Content/__ExternalObjects__/Valley/`
   - `Content/Python/` (the `valley*.py` scripts and `init_unreal.py`)
2. Open `/Game/Valley/Maps/L_Valley` in Unreal 5.9.

The level also uses `/Game/Farm/...` and `/Game/Animals/...` meshes and materials. Those are already in `Unreal/Content` on main and are not duplicated here. All 311 outside references were checked against main.

## Contents

- `Content/`: the level, its World Partition actors, every asset under `/Game/Valley` (Fab imports, backdrop tiles, materials, masks) and the build scripts.
- `SourceArt/Valley/`: the fetch/prepare scripts and the Gaea source.
  - `Gaea/PP_Backdrop.terrain`
  - `Gaea/Build/Height.exr`: the Gaea build output.
  - `Gaea/Guide/`: the layout guide maps.
  - `Gaea/tools/`: guide, compose and scatter scripts.
  - `Gaea/Out/`: masks, tile manifest and the sea arch.
- `VALLEY.md`: the review notes and the step-by-step pass-2 rebuild.
- `SOURCES.md`: the raw downloads left out of git and where to get them again.

Binary files are stored with Git LFS.
