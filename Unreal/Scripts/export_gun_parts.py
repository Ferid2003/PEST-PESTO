"""Blender: export the moving parts of the combat guns as separate FBX files.

  blender -b --factory-startup -P Scripts/export_gun_parts.py -- <folder with the .blend files> <output folder>

The .blend files are Art/Blender/Combat/<Gun>/<Gun>.blend in the repo. Each part is written with its
pivot at the origin; Content/Python/combat_gun_parts.py puts it back at the same pivot.
"""
import bpy, sys
from pathlib import Path
from mathutils import Matrix, Vector

# gun: {part: (objects to join, pivot in Blender metres)}
PARTS = {
    "Warden": {"Body": (["Frame", "Hammer"], (0, 0, 0)), "Cylinder": (["Cylinder"], (0, -.012, .002))},
    "Hornet": {"Body": (["Receiver", "Stock"], (0, 0, 0)), "Mag": (["Mag"], (0, 0, 0)), "Bolt": (["Bolt"], (0, 0, 0))},
    "Maw": {"Body": (["Receiver", "Stock", "Latch"], (0, 0, 0)), "Barrels": (["Barrels"], (-.025, 0, -.004)),
            "Shells": (["Shells"], (-.025, 0, -.004))},
    "Heron": {"Body": (["Receiver", "Rails", "Scope", "Bipod", "Stock"], (0, 0, 0)), "Battery": (["Battery"], (0, 0, 0)),
              "Charger": (["Charger"], (0, 0, 0))},
}
PARTS["MawBasilisk"] = PARTS["Maw"]

src, out = map(Path, sys.argv[sys.argv.index("--") + 1:])
for gun, parts in PARTS.items():
    for part, (names, pivot) in parts.items():
        bpy.ops.wm.open_mainfile(filepath=str(src / f"{gun}.blend"))
        bpy.ops.object.select_all(action="DESELECT")
        for n in names:
            o = bpy.data.objects[n]
            o.hide_set(False); o.select_set(True)
        bpy.context.view_layer.objects.active = bpy.data.objects[names[0]]
        if len(names) > 1:
            bpy.ops.object.join()
        o = bpy.context.object
        o.name = o.data.name = f"SM_{gun}_{part}"
        o.data.transform(Matrix.Translation(-Vector(pivot)) @ o.matrix_world)
        o.matrix_world = Matrix.Identity(4)
        o.modifiers.new("Tri", "TRIANGULATE")
        bpy.ops.export_scene.fbx(filepath=str(out / f"{o.name}.fbx"), use_selection=True, mesh_smooth_type="EDGE",
                                 path_mode="STRIP", embed_textures=False, bake_anim=False, use_mesh_modifiers=True)
        print("EXPORTED", o.name, len(o.data.polygons))
