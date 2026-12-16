"""Render the model using bpy 5.3 with Cycles. Scenes are transient."""
from pathlib import Path
import bpy,sys,os
from mathutils import Vector as V
from math import radians
root=Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(root/'Vesper.blend'))
sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.render.threads_mode='FIXED';sc.render.threads=2
sc.cycles.samples=int(os.getenv('SAMPLES','5'))
sc.cycles.max_bounces=3
sc.cycles.diffuse_bounces=2
sc.cycles.use_denoising=True
sc.render.use_persistent_data=True
sc.render.resolution_percentage=int(os.getenv('PCT','100'))
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.world=bpy.data.worlds.new('Vault')
sc.world.use_nodes=True
bg=sc.world.node_tree.nodes['Background']
bg.inputs[0].default_value=(.105,.142,.206,1)
bg.inputs[1].default_value=.39
def aim(o,p):
    o.rotation_euler=(V(p)-o.location).to_track_quat('-Z','Y').to_euler()
def softbox(p,w,h,color,energy,target=(0,0,0)):
    bpy.ops.object.light_add(type='AREA',location=p)
    l=bpy.context.object
    l.data.shape='RECTANGLE';l.data.size=w;l.data.size_y=h
    l.data.color=color;l.data.energy=energy
    aim(l,target)
softbox((-.34,-.53,.81),.84,.32,(.8,.89,1),9)
softbox((-.23,.48,.54),.83,.21,(.33,.68,1),24)
softbox((.66,-.20,.38),.44,.55,(1,.62,.44),7)
softbox((-.08,-.28,-.48),.87,.14,(1,.22,.11),4)
softbox((-.9,-.08,.04),.19,.47,(1,.48,.31),6)
softbox((.18,-.65,.03),.4,.48,(.49,.62,1),1.85)
# Low-key backdrop with a subtle cool pool in the centre.
bpy.ops.mesh.primitive_plane_add(size=2)
back=bpy.context.object
m=bpy.data.materials.new('Backdrop')
m.use_nodes=True
n=m.node_tree.nodes; l=m.node_tree.links
t=n.new('ShaderNodeTexCoord')
dist=n.new('ShaderNodeVectorMath');dist.operation='DISTANCE'
dist.inputs[1].default_value=(.48,.55,.5)
l.new(t.outputs['Generated'],dist.inputs[0])
r=n.new('ShaderNodeValToRGB')
r.color_ramp.elements[0].color=(.049,.071,.104,1)
r.color_ramp.elements[1].color=(.003,.004,.008,1)
r.color_ramp.elements[1].position=.52
r.color_ramp.interpolation='EASE'
l.new(dist.outputs['Value'],r.inputs[0])
em=n.new('ShaderNodeEmission')
l.new(r.outputs[0],em.inputs[0])
l.new(em.outputs[0],n.get('Material Output').inputs[0])
back.data.materials.append(m)
back.visible_camera=True
back.visible_diffuse=back.visible_glossy=back.visible_shadow=False
bpy.ops.object.camera_add()
cam=bpy.context.object
sc.camera=cam
cam.data.clip_start=.005
def shot(name,pos,focus,w,h,ortho=0,lens=45,roll=0):
    sc.render.resolution_x=w;sc.render.resolution_y=h
    cam.location=pos;aim(cam,focus)
    cam.rotation_euler.rotate_axis('Z',radians(roll))
    if ortho:
        cam.data.type='ORTHO';cam.data.ortho_scale=ortho
        size=ortho
    else:
        cam.data.type='PERSP';cam.data.lens=lens;size=4*36/lens
    back.location=cam.location+(V(focus)-cam.location).normalized()*4
    back.rotation_euler=cam.rotation_euler
    back.scale=(size*.55,)*3
    sc.render.filepath=str(root/(name+'.png'))
    bpy.ops.render.render(write_still=True)
shots={'Hero':((-1.04,-1.62,.65),(-.073,0,-.04),1440,810,0,68,-5),
       'Profile':((-.015,-1.6,-.05),(-.015,0,-.05),1220,576,1.103),
       'Player':((.536,-.284,.214),(-.45,-.105,.096),1152,648,0,29),
       'Detail':((.244,-.7,.252),(-.038,0,.002),1250,912,0,65)}
for name in sys.argv[1:]:
    shot(name,*shots[name])
