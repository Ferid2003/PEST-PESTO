"""Generate Vesper's idle from Vesper.blend. Run through Blender 4.3."""
from pathlib import Path
import bpy, math, sys, json, runpy
from math import sin, cos, pi, tau, radians
from mathutils import Vector
out=Path(__file__).resolve().parent
sys.argv=['studio.py']
studio=runpy.run_path(str(out.parent/'Source/studio.py'))
sc=bpy.context.scene
sc.cycles.use_denoising=False
sc.cycles.samples=24
sc.render.fps=24
sc.frame_start=1
sc.frame_end=144
sc.render.resolution_x=1280
sc.render.resolution_y=720
sc.render.filepath='//Frames/Vesper_'
cam=sc.camera
cam.data.type='PERSP'
cam.data.lens=64
cam.location=(-.68,-1.47,.394)
studio['aim'](cam,(-.047,0,-.032))
cam.rotation_euler.rotate_axis('Z',radians(-4))
back=studio['back']
back.location=cam.location+(Vector((-.047,0,-.032))-cam.location).normalized()*4
back.rotation_euler=cam.rotation_euler
back.scale=(1.34,)*3
assets=[o for o in sc.objects if o.type=='MESH' and o!=back]
eye=next(o for o in assets if 'Parasite' in o.name)
root=bpy.data.objects.new('Vesper • Idle',None)
sc.collection.objects.link(root)
root.empty_display_size=.07
for obj in assets:obj.parent=root

# Locate the independently sculpted iris, pupil, and catchlight shells by their centres.
parts=[]
adj=[[] for v in eye.data.vertices]
for e in eye.data.edges:
    a,b=e.vertices;adj[a].append(b);adj[b].append(a)
seen=set()
for v in eye.data.vertices:
    if v.index in seen:continue
    q=[v.index];seen.add(v.index)
    for i in q:
        for j in adj[i]:
            if j not in seen:q.append(j);seen.add(j)
    center=sum((eye.data.vertices[i].co for i in q),Vector())/len(q)
    if abs(center.y)>.098 and len(q) in [218,128,52]:
        parts.append((q,center))
print('Ocular shells:',[(len(q),tuple(round(c,4) for c in xyz)) for q,xyz in parts],flush=True)
assert len(parts)==6
eye.shape_key_add(name='Basis')
gaze=eye.shape_key_add(name='Glance')
gaze.slider_min=-1
dilate=eye.shape_key_add(name='Dilation')
for q,center in parts:
    for j in q:
        p=eye.data.vertices[j].co
        gaze.data[j].co.x+=.006 if len(q)==218 else .011
        if len(q)==128:
            dilate.data[j].co.x+=.63*(p.x-center.x)
            gaze.data[j].co.z-=.105*(p.z-center.z)
        if len(q)==52:dilate.data[j].co.x-=.0028
# Keep the entire gaze range inside 0..1 for importers that clamp negative weights.
# Move the neutral reference and the additive dilation target in unison.
basis=eye.data.shape_keys.key_blocks[0]
for q,_ in parts:
    for j in q:
        delta=gaze.data[j].co-basis.data[j].co
        basis.data[j].co-=delta
        dilate.data[j].co-=delta
        eye.data.vertices[j].co=basis.data[j].co
gaze.slider_min=0
# Shape-keyed upper and lower folds on both sides. A thickened lip sweeps
# over the convex eye while the outer margin stays anchored to the rim.
verts=[];closed=[];faces=[];uvs=[]
for s in (-1,1):
    for h in (-1,1):
        start=len(verts)
        for i in range(41):
            u=sin((i/40-.5)*pi)*.999
            span=math.sqrt(1-u*u)
            for j in range(11):
                v=j/10
                for target,shut in [(verts,False),(closed,True)]:
                    zopen=.0296*span*(1-.05*abs(u))
                    zshut=span*(-.002*h-.00013)
                    z=h*((zshut if shut else zopen)*(1-v)+v*.0385*span)
                    x=.042*u
                    r2=(x/.042)**2+(z/.0385)**2
                    depth=.1009+.016*(1-r2)+(.0008 if j==1 else 0)+.00013*h
                    target.append((x-.01,s*depth,z+.01))
                if i<40 and j<10:
                    a=start+i*11+j
                    face=[a,a+11,a+12,a+1]
                    tile=11 if j==0 else (0 if j==1 else 10)
                    coords=[((tile%4+.075+.85*x/40)/4,(3-tile//4+.08+.84*y/10)/4)
                            for x,y in [(i,j),(i+1,j),(i+1,j+1),(i,j+1)]]
                    if s*h==1:face.reverse();coords.reverse()
                    faces.append(face);uvs.extend(coords)
me=bpy.data.meshes.new('Eyelids')
me.from_pydata(verts,[],faces)
me.materials.append(bpy.data.materials['M_Vesper_Patina'])
layer=me.uv_layers.new(name='Surface')
for loop,uv in zip(layer.data,uvs):loop.uv=uv
for f in me.polygons:f.use_smooth=True
lid=bpy.data.objects.new('Parasite • Eyelids',me)
sc.collection.objects.link(lid);lid.parent=root;assets.append(lid)
lid.shape_key_add(name='Basis')
blink=lid.shape_key_add(name='Blink')
for p,v in zip(blink.data,closed):p.co=v

# Frame 145 equals frame 1. Playback stops at frame 144 to avoid a held frame.
def animate(prop,keys):
    for frame,val in keys:
        prop.value=(val+1)/2 if prop==gaze else val
        prop.keyframe_insert(data_path='value',frame=frame,group='Parasite')
animate(blink,[(1,.065),(17,0),(26,.06),(29,.89),(30,1),(32,1),(34,.48),(39,0),
               (54,.055),(70,.19),(81,.075),(90,.035),(92,.71),(93,1),(94,1),
               (96,.19),(100,0),(118,.115),(137,.065),(145,.065)])
animate(gaze,[(1,0),(12,0),(15,-.86),(17,-.76),(28,-.73),(32,.25),(36,.32),
              (51,.26),(54,.95),(57,.83),(71,.79),(75,.45),(88,.45),(95,-.63),
              (108,-.59),(111,-.22),(129,-.25),(134,0),(145,0)])
animate(dilate,[(1,.25),(12,.25),(17,.05),(24,.09),(37,.93),(47,.61),(55,.11),
                (67,.17),(90,.32),(98,.85),(112,.15),(134,.25),(145,.25)])
for i in range(0,145,3):
    ph=tau*i/144
    root.location=(.0048*sin(ph),.004*cos(ph*2),.0105*sin(2*ph)+.0022*sin(ph))
    root.rotation_euler=tuple(map(radians,(1.8*sin(ph*2-.6),1.05*cos(ph*2+.3),2.6*sin(ph))))
    for prop in ['location','rotation_euler']:root.keyframe_insert(data_path=prop,frame=i+1,group='Breath')
for fc in root.animation_data.action.fcurves:
    for p in fc.keyframe_points:p.interpolation='LINEAR'
for f,label in [(1,'Idle'),(15,'Glance'),(30,'Long blink'),(39,'Open'),(54,'Track'),(93,'Quick blink'),(134,'Settle')]:
    sc.timeline_markers.new(label,frame=f)
# Native Blender emission keyframes. A sidecar records the curves for preview
# renderers that cannot play material animation from the glTF format.
channels={}
for i,(k,delay) in enumerate([('Blood',0),('Cinder',3),('Solar',6),('Frost',8)]):
    mat=bpy.data.materials['M_Vesper_'+k]
    power=mat.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    base=power.default_value
    for frame in range(1,146):
        t=(frame-1-delay)%144
        pulse=sum(math.exp(-((t-p)/w)**2)*amp for p,w,amp in [(33,4,.86),(41,3,.32),(95,4,.82),(104,3,.27)])
        power.default_value=base*(.62+.23*sin(tau*t/72-.4)+pulse) if i<3 else base
        power.keyframe_insert(data_path='default_value',frame=frame,group='Pulse')
    channels[k]=(power,base)
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active=root
root.select_set(True)
sc.frame_set(1)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective='CAMERA'
        area.spaces.active.overlay.show_overlays=False
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Vesper_Idle.blend'),compress=True)
samples=[]
for f in range(1,146):
    sc.frame_set(f)
    samples.append(dict(frame=f,transform=[list(row) for row in root.matrix_world],blink=blink.value,
                   glance=gaze.value,dilation=dilate.value,glow={k:src.default_value/base for k,(src,base) in channels.items()}))
(out/'motion.json').write_text(json.dumps(samples,indent=1))
sc.frame_set(1)
for obj in assets:
    obj.select_set(True)
    # Triangulate the planar hard-surface n-gons for tangent export.
    if not obj.data.shape_keys:
        bpy.context.view_layer.objects.active=obj
        mod=obj.modifiers.new('Triangles','TRIANGULATE')
        mod.keep_custom_normals=True
        bpy.ops.object.modifier_apply(modifier=mod.name)
bpy.ops.export_scene.gltf(filepath=str(out/'Vesper_Idle.glb'),use_selection=True,export_morph=True,
                        export_animations=True,export_animation_mode='SCENE',export_frame_range=True,
                        export_force_sampling=True,export_tangents=False,export_morph_normal=True)

# Blender writes separate animations for each animated mesh. Consolidate them
# into one action, start at t=0 and add the closing sample at exactly 6 seconds.
import struct
file=out/'Vesper_Idle.glb'
original=file.read_bytes()
n=struct.unpack_from('<I',original,12)[0]
doc=json.loads(original[20:20+n])
binary=bytearray(original[28+n:])
clip=dict(name='Vesper_Idle',channels=[],samplers=[])
times=set()
for source in doc['animations']:
    for ch in source['channels']:
        sampler=source['samplers'][ch['sampler']]
        times.add(sampler['input'])
        ch['sampler']=len(clip['samplers'])
        clip['channels'].append(ch)
        clip['samplers'].append(sampler)
def replace(index,raw):
    acc=doc['accessors'][index]
    view=doc['bufferViews'][acc['bufferView']]
    view['byteOffset']=len(binary)
    view['byteLength']=len(raw)
    binary.extend(raw)
for i in times:
    acc=doc['accessors'][i]
    assert acc['count']==144
    acc.update(count=145,min=[0.0],max=[6.0])
    replace(i,struct.pack('<145f',*(i/24 for i in range(145))))
for i in {s['output'] for s in clip['samplers']}:
    acc=doc['accessors'][i]
    view=doc['bufferViews'][acc['bufferView']]
    pos=view['byteOffset']
    raw=binary[pos:pos+view['byteLength']]
    replace(i,raw+raw[:len(raw)//144])
    acc['count']=acc['count']//144*145
doc['animations']=[clip]
doc['buffers'][0]['byteLength']=len(binary)
data=json.dumps(doc,separators=(',',':')).encode()
data+=b' '*(-len(data)%4)
file.write_bytes(struct.pack('<4s4I',b'glTF',2,28+len(data)+len(binary),len(data),0x4e4f534a)+data+
                 struct.pack('<I4s',len(binary),b'BIN\x00')+binary)
print('Exported single 6 second clip',clip['name'],flush=True)
