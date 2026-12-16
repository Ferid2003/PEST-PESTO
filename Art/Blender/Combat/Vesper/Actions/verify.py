"""Reopen both exports in Blender 4.3 and compare every animated pose."""
import bpy, json, math
from bpy_extras.object_utils import world_to_camera_view
from pathlib import Path
from mathutils import Quaternion, Vector
folder=Path(__file__).resolve().parent
clips=json.loads((folder/'motion.json').read_text())
assert [(c,len(data)) for c,data in clips.items()]==[('Inspect',115),('Recoil',35),('Reload',67),('Hold',61)]
def near(a,b):
    return (Vector(a)-Vector(b)).length<.00005
def compare(sc,frame,ref):
    sc.frame_set(frame)
    for name,(pos,quat,scale) in ref['nodes'].items():
        obj=sc.objects[name]
        assert near(pos,obj.location), (name,frame,pos,obj.location)
        assert near(scale,obj.scale), (name,frame,scale,obj.scale)
        assert abs(Quaternion(quat).dot(obj.rotation_quaternion))>.99999,(name,frame)
    for name,weights in ref['weights'].items():
        keys=sc.objects[name].data.shape_keys.key_blocks
        for key,value in zip(list(keys)[1:],weights,strict=True):
            assert abs(key.value-value)<.0001,(key.name,frame,value,key.value)
# Hold the glove in the same local pose relative to the cell through both arcs.
def relative(sample,parent,child):
    p,q,s=sample['nodes'][parent]
    v,r,_=sample['nodes'][child]
    inverse=Quaternion(q).inverted()
    return (inverse@(Vector(v)-Vector(p)))/s[0], inverse@Quaternion(r)
for i,sample in enumerate(clips['Reload']):
    if 10<=i<=45:
        delta,rot=relative(sample,'Vesper • Power cell','Gauntlet.L')
        assert near(delta,(0,0,-.0214)) and abs(rot.w)>.99999,i
    if i<=12 or i>=40:
        delta,rot=relative(sample,'Vesper','Vesper • Power cell')
        assert near(delta,(-.1455,0,-.1848)) and abs(rot.w)>.99999,i
print('Cell contact and rest pose passed')
base=clips['Inspect'][0]
for sample in clips['Hold']:
    for obj in ('Vesper','Bracer.R'):
        assert sample['nodes'][obj]==base['nodes'][obj],(sample['frame'],obj)
q0=Quaternion(base['nodes']['Vesper'][1])
angles=[math.degrees(q0.rotation_difference(Quaternion(s['nodes']['Vesper'][1])).angle)
        for s in clips['Reload']]
assert 1<max(angles)<5,max(angles)
print('Fixed hold and small rotation passed',max(angles))
for samples in clips.values():
    for ref in [samples[0],samples[-1]]:
        assert ref['weights']==base['weights'] and ref['pulse']==1
        for name,(pos,quat,scale) in ref['nodes'].items():
            p,q,s=base['nodes'][name]
            assert near(scale,s)
            if s[0]>.001:
                assert near(p,pos) and abs(Quaternion(q).dot(Quaternion(quat)))>.99999
bpy.ops.wm.open_mainfile(filepath=str(folder/'Vesper_Actions.blend'))
sc=bpy.context.scene
assert sc.render.fps==30 and sc.frame_end==278 and sc.camera
assert {m.name:m.frame for m in sc.timeline_markers}=={'Inspect':1,'Recoil':116,'Reload':151,'Hold':218}
sc.frame_set(151)
view=sc.objects['Vesper'].matrix_world.inverted() @ sc.camera.matrix_world
assert near(view.translation,(.536,-.284,.214)),view.translation
assert near((view.to_3x3()@Vector((0,0,-1))).normalized(),Vector((-.986,.179,-.118)).normalized())
assert abs(sc.camera.data.lens-29)<1e-5
assert not sc.camera.animation_data and not sc.camera.data.animation_data
print('Player camera passed')
# Check the visible striped panel throughout the final rise and the base at contact.
def screen_y(index,offset):
    sc.frame_set(clips['Reload'][index]['frame'])
    cell=sc.objects['Vesper • Power cell']
    pt=world_to_camera_view(sc,sc.camera,cell.matrix_world@Vector((0,0,offset)))
    assert .45<pt.x<.75 and pt.z>0
    return pt.y
rise=[screen_y(i,.072) for i in range(37,42)]
assert min(rise)>0 and all(a<b for a,b in zip(rise,rise[1:])),rise
assert all(.10<screen_y(i,0)<.2 for i in range(40,46))
print('On-screen cell contact passed')
for clip,samples in clips.items():
    for ref in samples:
        compare(sc,ref['frame'],ref)
        tree=bpy.data.materials['M_Vesper_Cinder'].node_tree
        assert abs(tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value-4.5*ref['pulse'])<.0001
    print('Blend passed',clip,flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.fps=30
bpy.ops.import_scene.gltf(filepath=str(folder/'Vesper_Actions.glb'))
for clip,samples in clips.items():
    for obj in [*sc.objects,*bpy.data.shape_keys]:
        if not obj.animation_data:continue
        ad=obj.animation_data
        track=ad.nla_tracks.get(clip)
        ad.action=track.strips[0].action if track else None
        if obj.name=='Gauntlet.L' and isinstance(obj,bpy.types.Key) and not track:
            for k in obj.key_blocks:k.value=0.
    for i,ref in enumerate(samples):compare(sc,i,ref)
    print('GLB passed',clip,flush=True)
