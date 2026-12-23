"""Exports a built player to FBX for Unreal: one file for the body, one for the head, one per animation.

    python export.py <output folder> [marco|lucia ...]

Unreal reads the files with Unreal/Content/Python/import_player.py.
"""
import json
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_player as B  # noqa: E402
import clips  # noqa: E402
import motion as M  # noqa: E402

COMMON = dict(use_selection=True, global_scale=1.0, apply_unit_scale=True, axis_forward="-Z", axis_up="Y", add_leaf_bones=False,
              primary_bone_axis="Y", secondary_bone_axis="X", use_armature_deform_only=False, armature_nodetype="NULL")


def select(*obs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]


def rest(rig):
    if rig.animation_data:
        rig.animation_data.action = None
    for b in rig.pose.bones:
        b.rotation_mode = "QUATERNION"
        b.rotation_quaternion = (1, 0, 0, 0)
        b.location = (0, 0, 0)


def export(name, out):
    title = name.title()
    rig, body, head, j = B.build(name, out)
    folder = os.path.join(out, title)
    os.makedirs(folder, exist_ok=True)
    scene = bpy.context.scene
    scene.render.fps = M.FPS
    for ob in (body, head):
        rest(rig)
        select(rig, ob)
        bpy.ops.export_scene.fbx(filepath=os.path.join(folder, ob.name + ".fbx"), object_types={"ARMATURE", "MESH"}, bake_anim=False,
                                 mesh_smooth_type="FACE", use_mesh_modifiers=False, use_tspace=False, **COMMON)
    solver = M.Body(rig, j)
    info = {}
    for clip in clips.names():
        frames, loop = clips.make(solver, clip)
        act, n = M.bake(solver, clip, frames, loop)
        scene.frame_start, scene.frame_end = 0, n - 1
        select(rig)
        bpy.ops.export_scene.fbx(filepath=os.path.join(folder, f"A_Player_{title}_{clip}.fbx"), object_types={"ARMATURE"}, bake_anim=True,
                                 bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False, bake_anim_use_all_actions=False,
                                 bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0, **COMMON)
        info[clip] = {"seconds": round((n - 1) / M.FPS, 3), "loop": loop}
        if clip in clips.WALKS:
            info[clip]["speed"] = round(M.ground_speed(solver, frames), 1)      # cm per second at normal rate
    rest(rig)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, f"Player_{title}.blend"), compress=True)
    return info


if __name__ == "__main__":
    out = os.path.abspath(sys.argv[1])
    os.makedirs(out, exist_ok=True)
    for n in sys.argv[2:] or list(B.CHARACTERS):
        info = export(n, out)
        with open(os.path.join(out, n.title(), "clips.json"), "w") as f:
            json.dump(info, f, indent=1)
        print(n, len(info), "clips")
