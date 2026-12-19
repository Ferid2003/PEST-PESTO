"""Bake a distant tree proxy from the same static Aleppo model."""
from pathlib import Path
import bpy, math
import numpy as np
ROOT=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(ROOT/'SM_Aleppo_C.fbx'))
tree=bpy.context.selected_objects[0]
print(tree.dimensions[:],[m.name for m in tree.data.materials])
for mat in tree.data.materials:
    mat.use_nodes=True
    nt=mat.node_tree
    bs=nt.nodes.get('Principled BSDF')
    if 'Bark' in mat.name:
        bs.inputs['Base Color'].default_value=(.13,.081,.042,1.)
        continue
    im=nt.nodes.new('ShaderNodeTexImage')
    im.image=bpy.data.images.load(str(ROOT/'T_AleppoSpray.png'))
    cut=nt.nodes.new('ShaderNodeMath')
    cut.operation='GREATER_THAN'
    cut.inputs[1].default_value=.21
    nt.links.new(im.outputs['Alpha'],cut.inputs[0])
    nt.links.new(cut.outputs[0],bs.inputs['Alpha'])
    nt.links.new(im.outputs['Color'],bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value=.94
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=4
scene.cycles.use_denoising=False
scene.cycles.max_bounces=1
scene.cycles.transparent_max_bounces=128
scene.render.film_transparent=True
scene.world=bpy.data.worlds.new('Sky')
scene.world.use_nodes=True
scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.97,1.,.96,1.)
scene.world.node_tree.nodes.get('Background').inputs[1].default_value=1.65
scene.render.resolution_x=scene.render.resolution_y=512
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
scene.view_settings.view_transform='Standard'
bpy.ops.object.light_add(type='SUN',location=(0,0,10))
bpy.context.object.data.energy=2.8
bpy.context.object.rotation_euler=(.32,-.45,.27)
bpy.ops.object.camera_add(location=(0,-21,5.9),rotation=(math.pi/2,0,0))
cam=bpy.context.object
cam.data.type='ORTHO'
cam.data.ortho_scale=12.4
scene.camera=cam
scene.render.filepath=str(ROOT/'T_AleppoDistant.png')
bpy.ops.render.render(write_still=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
me=bpy.data.meshes.new('SM_Aleppo_Far')
pts=[]
for a in [0,math.pi/3,2*math.pi/3]:
    for x,z in [(-6.2,-.3),(6.2,-.3),(6.2,12.1),(-6.2,12.1)]:
        pts.append((x*math.cos(a),x*math.sin(a),z))
me.from_pydata(pts,[],[(i,i+1,i+2,i+3) for i in [0,4,8]])
uv=me.uv_layers.new(name='UVMap')
uv.data.foreach_set('uv',np.tile([0.,0.,1.,0.,1.,1.,0.,1.],3).astype('f'))
o=bpy.data.objects.new(me.name,me)
bpy.context.collection.objects.link(o)
o.data.materials.append(bpy.data.materials.new('DistantPine'))
bpy.ops.export_scene.fbx(filepath=str(ROOT/'SM_Aleppo_Far.fbx'),object_types={'MESH'},add_leaf_bones=False,bake_anim=False)
