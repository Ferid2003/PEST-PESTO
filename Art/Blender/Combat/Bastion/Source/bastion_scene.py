"""Render the assembled Bastion from the same placement data the Unreal script uses."""

import math

import bpy
from mathutils import Vector

import arena_bastion_layout as layout
import bastion_kit as kit

VIEWS = {   # camera position, target, field of view
    "start": ((0, -29.5, 1.75), (0, 6, 5.2), 82),
    "courtyard": ((14.5, -19, 1.75), (-7, 12, 4.4), 86),
    "rampart": ((-19.6, 20, 5.75), (9, -9, 1.5), 86),
    "arcade": ((-20, 15.5, 1.75), (-15, -12, 1.9), 84),
    "hall": ((26, 16.5, 1.75), (33.5, -4, 1.7), 84),
    "aerial": ((34, -58, 44), (0, -1, 2), 52),
}
COLORS = dict(blight=(0.30, 1.0, 0.12), torch=(1.0, 0.42, 0.13), rune=(1.0, 0.10, 0.04))


def _world(scene):
    world = bpy.data.worlds.new("Dusk")
    scene.world = world
    world.use_nodes = True
    tree = world.node_tree
    tree.nodes.clear()
    new, link = tree.nodes.new, tree.links.new
    coord, split, ramp = new("ShaderNodeTexCoord"), new("ShaderNodeSeparateXYZ"), new("ShaderNodeValToRGB")
    clouds, mix, back, out = new("ShaderNodeTexNoise"), new("ShaderNodeMixRGB"), new("ShaderNodeBackground"), new("ShaderNodeOutputWorld")
    link(coord.outputs["Generated"], split.inputs[0])
    link(split.outputs[2], ramp.inputs[0])
    ramp.color_ramp.elements[0].color = (0.50, 0.12, 0.045, 1)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (0.018, 0.012, 0.022, 1)
    mid = ramp.color_ramp.elements.new(0.28)
    mid.color = (0.14, 0.035, 0.03, 1)
    clouds.inputs["Scale"].default_value, clouds.inputs["Detail"].default_value = 3.2, 9
    link(coord.outputs["Generated"], clouds.inputs["Vector"])
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 0.85
    link(ramp.outputs[0], mix.inputs[1])
    link(clouds.outputs[0], mix.inputs[2])
    link(mix.outputs[0], back.inputs[0])
    back.inputs[1].default_value = 4.0
    link(back.outputs[0], out.inputs[0])


def render(path, view, size=(1600, 900), samples=40):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    materials, meshes = kit.make_materials(), {}
    for item in layout.kit:
        name = item["mesh"]
        if name not in meshes:
            obj = kit.make(name, materials)
            meshes[name] = obj.data
            bpy.data.objects.remove(obj)
        obj = bpy.data.objects.new(name, meshes[name])
        obj.location, obj.scale = item["pos"], [item["scale"]] * 3
        obj.rotation_euler.z = math.radians(item["yaw"])
        scene.collection.objects.link(obj)
    for spec in layout.lights:
        lamp = bpy.data.lights.new(spec["name"], "POINT")
        lamp.energy, lamp.color, lamp.shadow_soft_size = spec["intensity"] * 0.34, COLORS[spec["color"]], 0.25
        obj = bpy.data.objects.new(spec["name"], lamp)
        obj.location = spec["pos"]
        scene.collection.objects.link(obj)
    sun = bpy.data.lights.new("Moon", "SUN")
    sun.energy, sun.color, sun.angle = 5.0, (1.0, 0.55, 0.36), 0.02
    obj = bpy.data.objects.new("Moon", sun)
    obj.rotation_euler = (math.radians(52), 0, math.radians(-38))
    scene.collection.objects.link(obj)
    _world(scene)

    eye, target, fov = VIEWS[view]
    cam = bpy.data.cameras.new("Cam")
    cam.angle = math.radians(fov)
    obj = bpy.data.objects.new("Cam", cam)
    obj.location = eye
    obj.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(obj)
    scene.camera = obj
    scene.render.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.max_bounces = samples, True, 4
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 92
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
