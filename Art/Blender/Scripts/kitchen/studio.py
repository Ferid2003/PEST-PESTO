"""Warm product-shot studio for the kitchen previews (Cycles, CPU)."""
import math, os
import bpy
from mathutils import Vector


def setup(sc):
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = int(os.getenv('SAMPLES', 48))
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.cycles.transparent_max_bounces = 8
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = -.75
    sc.render.image_settings.file_format = 'PNG'
    sc.world = bpy.data.worlds.new('Studio')
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes['Background']
    bg.inputs[0].default_value = (.78, .86, 1, 1)
    bg.inputs[1].default_value = .35
    # Key (warm, front left), rim (back right), fill (cool).
    for p, size, energy, color in [((-1.6, -1.8, 2.2), 1.6, 380, (1, .88, .72)),
                                   ((1.8, 1.4, 1.6), 1.0, 160, (1, .95, .88)),
                                   ((1.8, -1.6, .8), 1.4, 90, (.85, .92, 1))]:
        light = bpy.data.lights.new('Light', 'AREA')
        light.size, light.energy, light.color = size, energy, color
        ob = bpy.data.objects.new('Light', light)
        ob.location = p
        ob.rotation_euler = (-Vector(p)).to_track_quat('-Z', 'Y').to_euler()
        sc.collection.objects.link(ob)
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
    floor = bpy.context.object
    floor.name = 'Studio floor'
    mat = bpy.data.materials.new('Studio')
    mat.use_nodes = True
    mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.33, .26, .19, 1)
    mat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .8
    floor.data.materials.append(mat)
    cam = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera'))
    cam.data.lens = 70
    cam.data.clip_start = .001
    sc.collection.objects.link(cam)
    sc.camera = cam


def shot(sc, objs, path, elevation, azimuth, w, h, fill=.8):
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    centre = (lo+hi)/2
    el, az = math.radians(elevation), math.radians(azimuth)
    d = Vector((math.cos(el)*math.sin(az), -math.cos(el)*math.cos(az), math.sin(el)))
    cam = sc.camera
    q = (-d).to_track_quat('-Z', 'Y')
    cam.rotation_euler = q.to_euler()
    # Fit: project the points into camera space at a provisional distance, then solve.
    inv = q.to_matrix().inverted()
    local = [inv @ (p-centre) for p in pts]
    sensor = cam.data.sensor_width
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = int(os.getenv('PERCENT', 100))
    cam.data.sensor_fit = 'HORIZONTAL'
    tan_x = sensor/2/cam.data.lens
    tan_y = tan_x*h/w
    dist = 0
    for v in local:
        dist = max(dist, v.z + abs(v.x)/(tan_x*fill), v.z + abs(v.y)/(tan_y*fill))
    cam.location = centre + d*dist
    sc.render.filepath = str(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.render.render(write_still=True)
