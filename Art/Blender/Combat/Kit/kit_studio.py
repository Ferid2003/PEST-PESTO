"""Render a Vesper-family weapon with the Vesper studio (same lights, backdrop, AgX look).
Usage: python kit_studio.py <path/to/Name.blend> Hero Profile Player ...   (env SAMPLES, PCT)
Framing is derived from the model's bounds so every weapon reads at the same size as the Vesper sheet."""
import bpy, sys, os
from pathlib import Path
from mathutils import Vector as V
from math import radians
blend = Path(sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else sys.argv[1]).resolve()
names = (sys.argv[sys.argv.index('--') + 2:] if '--' in sys.argv else sys.argv[2:])
bpy.ops.wm.open_mainfile(filepath=str(blend))
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = int(os.getenv('SAMPLES', '24'))
sc.cycles.max_bounces = 3; sc.cycles.diffuse_bounces = 2; sc.cycles.use_denoising = True
sc.render.resolution_percentage = int(os.getenv('PCT', '100'))
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
meshes = [o for o in sc.objects if o.type == 'MESH']
pts = [o.matrix_world @ V(c) for o in meshes for c in o.bound_box]
lo = V([min(p[i] for p in pts) for i in range(3)]); hi = V([max(p[i] for p in pts) for i in range(3)])
ctr = (lo + hi)/2; L = hi.x - lo.x; H = hi.z - lo.z
k = max(L, H*2.15)/0.98                 # Vesper is ~0.98 m long and ~0.45 m tall
sc.world = bpy.data.worlds.new('Vault'); sc.world.use_nodes = True
bg = sc.world.node_tree.nodes['Background']; bg.inputs[0].default_value = (.105, .142, .206, 1); bg.inputs[1].default_value = .39
def aim(o, p): o.rotation_euler = (V(p) - o.location).to_track_quat('-Z', 'Y').to_euler()
def softbox(p, w, h, color, energy):
    bpy.ops.object.light_add(type='AREA', location=ctr + V(p)*max(k, .5)); l = bpy.context.object
    l.data.shape = 'RECTANGLE'; l.data.size = w*max(k, .5); l.data.size_y = h*max(k, .5); l.data.color = color
    l.data.energy = energy*max(k, .5)**2; aim(l, ctr)
softbox((-.34, -.53, .81), .84, .32, (.8, .89, 1), 9)
softbox((-.23, .48, .54), .83, .21, (.33, .68, 1), 24)
softbox((.66, -.20, .38), .44, .55, (1, .62, .44), 7)
softbox((-.08, -.28, -.48), .87, .14, (1, .22, .11), 4)
softbox((-.9, -.08, .04), .19, .47, (1, .48, .31), 6)
softbox((.18, -.65, .03), .4, .48, (.49, .62, 1), 1.85)
bpy.ops.mesh.primitive_plane_add(size=2); back = bpy.context.object
m = bpy.data.materials.new('Backdrop'); m.use_nodes = True; n = m.node_tree.nodes; l = m.node_tree.links
t = n.new('ShaderNodeTexCoord'); dist = n.new('ShaderNodeVectorMath'); dist.operation = 'DISTANCE'; dist.inputs[1].default_value = (.48, .55, .5)
l.new(t.outputs['Generated'], dist.inputs[0]); r = n.new('ShaderNodeValToRGB')
r.color_ramp.elements[0].color = (.049, .071, .104, 1); r.color_ramp.elements[1].color = (.003, .004, .008, 1)
r.color_ramp.elements[1].position = .52; r.color_ramp.interpolation = 'EASE'
l.new(dist.outputs['Value'], r.inputs[0]); em = n.new('ShaderNodeEmission'); l.new(r.outputs[0], em.inputs[0])
l.new(em.outputs[0], n.get('Material Output').inputs[0]); back.data.materials.append(m)
back.visible_diffuse = back.visible_glossy = back.visible_shadow = False
bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam; cam.data.clip_start = .005
def shot(name, pos, focus, w, h, ortho=0, lens=45, roll=0):
    sc.render.resolution_x = w; sc.render.resolution_y = h
    cam.location = pos; aim(cam, focus); cam.rotation_euler.rotate_axis('Z', radians(roll))
    if ortho: cam.data.type = 'ORTHO'; cam.data.ortho_scale = ortho; size = ortho
    else: cam.data.type = 'PERSP'; cam.data.lens = lens; size = 4*36/lens
    back.location = cam.location + (V(focus) - cam.location).normalized()*4; back.rotation_euler = cam.rotation_euler
    back.scale = (size*.55,)*3
    sc.render.filepath = str(blend.parent/(name + '.png')); bpy.ops.render.render(write_still=True)
c = ctr
shots = {'Hero': (c + V((-1.0, -1.62, .65))*k, c + V((-.02, 0, -.02))*k, 1440, 810, 0, 68, -5),
         'Profile': (c + V((0, -1.6, 0))*max(k, .4), c, 1220, 576, max(L*1.12, H*1.18*1220/576)),
         'Player': (V((hi.x + .1*k + .12, c.y - .2 - .08*k, hi.z + .06)), V((lo.x - .2, c.y - .02, c.z + .02)), 1152, 648, 0, 29)}
for nm in names: shot(nm, *shots[nm])
