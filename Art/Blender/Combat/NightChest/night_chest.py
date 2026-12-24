"""Prepares the Poly Haven treasure chest (CC0) as the Night Chest: a body and a lid that turns on its hinge.

    python night_chest.py <folder with treasure_chest_2k.gltf, its .bin and textures/, plus treasure_chest_nor_dx_2k.jpg> [render]

Source: https://polyhaven.com/a/treasure_chest. Writes SM_NightChest_Body.fbx, SM_NightChest_Lid.fbx and three 2K
textures to Unreal/SourceArt/Combat/NightChest. Front of the chest: +X. Pivots: the middle of the floor, and the
middle of the hinge. "render" also writes the preview pictures next to this file.
"""
import math
import os
import shutil
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, *[".."] * 4, "Unreal", "SourceArt", "Combat", "NightChest")
SCALE, KEEP = 1.15, 0.35            # 1.1 m wide; part of the triangles to keep (the relief is in the normal map)
OPEN = 100


def join(name, parts, pivot):
    bpy.ops.object.select_all(action="DESELECT")
    for part in parts:
        part.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    turn = Matrix.Rotation(math.radians(90), 4, "Z") @ Matrix.Scale(SCALE, 4) @ Matrix.Translation(-pivot)
    obj.data.transform(turn @ obj.matrix_world)
    obj.matrix_world = Matrix()
    obj.name = obj.data.name = name
    mod = obj.modifiers.new("fewer", "DECIMATE")
    mod.ratio = KEEP
    bpy.ops.object.modifier_apply(modifier=mod.name)
    return obj


def main(folder, render):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(folder, "treasure_chest_2k.gltf"))
    part = {o.name.replace("treasure_chest_", ""): o for o in bpy.data.objects}
    bpy.context.view_layer.update()
    low = min((part["bottom"].matrix_world @ v.co).z for v in part["bottom"].data.vertices)
    hinge = part["lid"].matrix_world.translation.copy()
    body = join("SM_NightChest_Body", [part["bottom"], part["handle_left"], part["handle_right"]], Vector((0, 0, low)))
    lid = join("SM_NightChest_Lid", [part["lid"], part["lock"]], hinge)
    os.makedirs(OUT, exist_ok=True)
    for obj in (body, lid):
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, obj.name + ".fbx"), use_selection=True, mesh_smooth_type="FACE",
                                 add_leaf_bones=False, bake_anim=False)
        points = [v.co for v in obj.data.vertices]
        print(obj.name, sum(len(p.vertices) - 2 for p in obj.data.polygons), "triangles",
              [[round(f(p[i] for p in points), 3) for i in range(3)] for f in (min, max)])
    for kind in ("diff", "nor_dx", "arm"):
        shutil.copy(os.path.join(folder, "textures", f"treasure_chest_{kind}_2k.jpg"), OUT)
    at = Matrix.Rotation(math.radians(90), 4, "Z") @ Matrix.Scale(SCALE, 4) @ (hinge - Vector((0, 0, low)))
    print("hinge in cm", [round(c * 100, 1) for c in at])
    lid.location = at
    if render:
        pictures(lid)


def pictures(lid):
    scene = bpy.context.scene
    scene.render.engine, scene.cycles.samples, scene.cycles.use_denoising = "CYCLES", 32, False
    scene.render.resolution_x, scene.render.resolution_y = 800, 600
    scene.render.image_settings.file_format = "JPEG"
    scene.world = bpy.data.worlds.new("sky")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.6, 0.7, 0.9, 1)
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.rotation_euler = 3, (0.5, 0.6, 0.4)
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    camera.location = (2.2, 1.3, 1.5)
    camera.rotation_euler = (Vector((0, 0, 0.42)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    for obj in (sun, camera):
        scene.collection.objects.link(obj)
    scene.camera = camera
    for name, angle in (("closed", 0), ("open", OPEN)):
        lid.rotation_mode, lid.rotation_euler = "XYZ", (0, -math.radians(angle), 0)
        scene.render.filepath = os.path.join(HERE, f"preview_{name}.jpg")
        bpy.ops.render.render(write_still=True)


main(sys.argv[1], "render" in sys.argv)
