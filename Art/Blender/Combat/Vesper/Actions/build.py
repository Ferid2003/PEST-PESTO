"""Generate an original first-person animation study from the Vesper idle model."""
import math,sys,bpy,json,struct,random
from pathlib import Path
from math import sin,cos,pi,tau

out=Path(__file__).resolve().parent
sys.path.insert(0,str(out))
sys.dont_write_bytecode=True
from hands import *
bpy.ops.wm.open_mainfile(filepath=str(out.parent/'Idle/Vesper_Idle.blend'))
sc=bpy.context.scene
sc.render.fps=30
sc.render.resolution_x=1280
sc.render.resolution_y=720
sc.render.filepath='//Frames/FP_'
bpy.context.preferences.filepaths.save_version=0
cam=sc.camera
cam.name='View'
cam.location=(0,0,0)
cam.rotation_euler=(-X).to_track_quat('-Z','Y').to_euler()
# Rebase the original Player camera (Source/studio.py) to the origin.
# This keeps all action channels in view space without any camera animation.
cam.data.lens=29
cam.data.clip_start=.005
player=V((.536,-.284,.214))
focus=V((-.45,-.105,.096))
basis=cam.rotation_euler.to_matrix() @ (focus-player).to_track_quat('-Z','Y').to_matrix().transposed()
home=basis @ (-78*player)
back=next(o for o in sc.objects if o.type=='MESH' and o.name=='Plane')
back.location=(-3.12,0,0);back.rotation_euler=cam.rotation_euler
back.scale=(3.12*36/29*.55,)*3
gun=next(o for o in sc.objects if o.type=='EMPTY')
gun.name='Vesper'
gun.animation_data_clear()
for o in bpy.data.objects:
    if o.type=='LIGHT':
        o.location=(basis@(o.location-player))*.78
        o.rotation_euler=(basis@o.rotation_euler.to_matrix()).to_euler()
        o.data.energy*=.78**2
        o.data.size*=.78
        o.data.size_y*=.78
    if o.type=='MESH' and o.data.shape_keys:o.data.shape_keys.animation_data_clear()
for m in bpy.data.materials:
    if m.use_nodes:m.node_tree.animation_data_clear()
sc.timeline_markers.clear()
ms=[bpy.data.materials['M_Vesper_'+n] for n in ('Patina','Cinder','Solar','Blood','Frost')]
eye=next(o for o in gun.children if '07' in o.name)
lid=next(o for o in gun.children if 'Eyelids' in o.name)
right_hand=right().object('Gauntlet.R',ms,gun)
left_hand=left().object('Gauntlet.L',ms)
left_hand.shape_key_add(name='Basis')
for i,name in [(1,'Clasp'),(2,'Release')]:
    key=left_hand.shape_key_add(name=name)
    tar=left(i)
    assert len(key.data)==len(tar.p)
    for p,v in zip(key.data,tar.p):p.co=v*.01
armL=arm().object('Bracer.L',ms)
armR=arm().object('Bracer.R',ms)

# Split the original striped artwork into a separately keyable, rigid prop.
# Pivot sits in the centre of the base trim. Preserve the atlas and normals.
import bmesh
cell_pivot=V((-14.55,0,-18.48))
panel=next(o for o in gun.children if o.name.startswith("03 "))
cell=bpy.data.objects.new('Vesper • Power cell',panel.data.copy())
sc.collection.objects.link(cell)
def separate(ob,keep_cell):
    bm=bmesh.new()
    bm.from_mesh(ob.data)
    assert len(bm.verts)==1760
    # Whole disconnected mesh islands in the original Vesper draft.
    def selected(i):
        return 342<=i<516 or 748<=i<1138 or 1370<=i
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if selected(v.index)!=keep_cell],context='VERTS')
    if keep_cell:
        for v in bm.verts:v.co-=cell_pivot*.01
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()
separate(cell,True)
separate(panel,False)

# Cinder pulse geometry for the unchanged recoil clip.
def halo(name,burst=False):
    g=Build()
    for i in range(3):
        g.ring(O,4.75,.115 if burst else .17,SUN if burst else EMBER,18,tau*.265,tau*i/3)
        g.ring(Z*.13,5.51,.059 if burst else .076,EMBER if burst else BRASS,12,tau*.211,tau*i/3+.51)
    for i in range(12):
        a=tau*i/12
        n=V((cos(a),sin(a),0))
        g.pad(n*4.15,n*(.69 if i%3==0 else .31),Z.cross(n)*.142,Z*.081,SUN)
    return g.object(name,ms)
wave=halo('Cinder wave',True)
g=Build()
rng=random.Random(741)
for i in range(19):
    a=tau*(i+rng.random()*.38)/19
    n=V((cos(a),sin(a),0))
    g.tube([n*.31,n*2.19,n*rng.uniform(6,14)+Z*rng.uniform(-1,1)],[.32,.68,.01],SUN if i%3 else EMBER,Z,5)
g.capsule(O,X*3.19,Y*3.19,Z*2.27,SUN)
flare=g.object('Radiance',ms)
def motes(name):
    g=Build()
    for i in range(38):
        a=tau*rng.random()
        n=V((cos(a),sin(a),0));r=rng.uniform(3.9,10.51)
        p=n*r+Z*rng.uniform(-1.6,1.6)
        w=rng.uniform(.034,.125)
        g.capsule(p,n*rng.uniform(.14,.66),Z.cross(n)*w,Z*w,SUN if i%3 else EMBER,n=4)
    return g.object(name,ms)
for _ in range(38*5):rng.random()  # Preserve the original recoil random sequence.
dust=motes('Scattered light')
shapes={k.name:k for o in (left_hand,eye,lid) for k in o.data.shape_keys.key_blocks[1:]}
weights={left_hand:['Clasp','Release'],eye:['Glance','Dilation'],lid:['Blink']}
power={m.name:m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'] for m in ms[1:]}
rest=(*home,*(math.degrees(a) for a in basis.to_euler("XYZ")))
print("Player reference",rest,flush=True)
def delta(*offset):
    return tuple(a+b for a,b in zip(rest,offset))
hold=V((-26.36,0,-10.65))
def ease(t):return t*t*(3-2*t)
def smooth(t):return ease(max(0,min(1,t)))
def interpolate(f,keys):
    if f<=keys[0][0]:return keys[0][1]
    for (a,x),(b,y) in zip(keys,keys[1:]):
        if f<=b:
            t=smooth((f-a)/(b-a))
            if isinstance(x,(int,float)):return (1-t)*x+t*y
            return [(1-t)*u+t*v for u,v in zip(x,y)]
    return keys[-1][1]
def C(f,*keys):return interpolate(f,keys)
def M(rx,ry,rz):return R('Z',rz)@R('Y',ry)@R('X',rx)
def pose(obj,p,rot,scale=.78):
    obj.location=p*.01
    obj.rotation_mode='QUATERNION'
    obj.rotation_quaternion=rot.to_quaternion()
    obj.scale=(max(.00002,scale),)*3
def forearm(o,start,end):
    direction=(V(end)-start).normalized()
    x,y,z=axis(direction,Z)
    mat=Matrix((x,y,z)).transposed()
    pose(o,start,mat,.84)
def sweep(f,keys):
    # Nonuniform Hermite curves with monotone tangents. Keep fast beats moving
    # through intermediate poses without rounding off the contact accents.
    for i,((a,u),(b,v)) in enumerate(zip(keys,keys[1:])):
        if f<=b:
            t=max(0,(f-a)/(b-a))
            def slope(j,k):
                if j==0 or j+1==len(keys):return 0
                x,p=keys[j-1];y,q=keys[j];z,r=keys[j+1]
                l=(q[k]-p[k])/(y-x);h=(r[k]-q[k])/(z-y)
                return 0 if l*h<=0 else 2*l*h/(l+h)
            return [x+(y-x)*ease(t)+(b-a)*t*(1-t)*((1-t)*slope(i,k)-t*slope(i+1,k))
                    for k,(x,y) in enumerate(zip(u,v))]
    return keys[-1][1]
def anim(name,f):
    blink=0;gaze=.5;dilate=.25;clasp=release=0
    kick=energy=dust_size=drag=0
    pulse=1
    if name=='Inspect':
        transform=sweep(f,[(0,rest),(8,delta(-4,1,-2,-2,-3,3)),
             (20,(-72,7,-5,-13,9,47)),(30,(-83,-1,-1.7,-8,14,74)),(47,(-81,-3,.74,2,11,82)),
             (66,(-84,-3,1,-29,-3,75)),(78,(-86,-2,.4,-32,-5,70)),
             (94,(-75,6,-5,4,10,42)),(106,delta(-2,1,-1,-1,-2,2)),(114,rest)])
        gaze=C(f,(0,.5),(18,.51),(23,.95),(34,.86),(49,.88),(53,.14),(67,.1),(77,.35),(105,.5),(114,.5))
        blink=C(f,(0,0),(14,0),(16,1),(20,0),(54,.1),(76,0),(79,1),(83,0),(114,0))
        dilate=C(f,(0,.25),(29,.66),(42,.82),(55,.11),(75,.8),(103,.25))
        pulse=C(f,(0,1),(26,1.38),(44,.73),(66,1.6),(77,.73),(103,1))
    elif name=='Recoil':
        transform=C(f,(0,rest),(4,rest),(5,delta(1,.1,.7,-.6,2.4,.4)),
                    (7,delta(3,.8,2.7,-2.5,7.2,1.3)),(9,delta(2.4,.6,2.3,-1.9,6.6,1)),
                    (16,delta(-.6,.1,-.6,1,-1.1,-.25)),(22,delta(.3,-.05,.17,-.2,.53,.1)),
                    (29,delta(-.1,0,-.05,0,-.13,0)),(34,rest))
        kick=C(f,(0,0),(4,0),(5,1.82),(6,1.55),(8,.37),(10,0))
        energy=C(f,(0,0),(4,0),(6,2.3),(9,4),(12,4.8))
        if f>=12:energy=0
        dust_size=C(f,(0,0),(4,0),(9,2.38),(16,3.8))
        if f>=16:dust_size=0
        drag=C(f,(4,0),(12,29))
        blink=C(f,(0,0),(4,0),(6,.86),(8,1),(12,.02),(17,.13),(28,0))
        dilate=C(f,(0,.25),(5,.02),(10,.9),(24,.25))
        pulse=C(f,(0,1),(4,1.43),(5,5),(8,2),(13,.55),(21,1.36),(32,1))
    elif name=='Hold':
        transform=rest
        gaze=C(f,(0,.5),(18,.5),(24,.38),(42,.38),(53,.5))
        dilate=C(f,(0,.25),(29,.38),(60,.25))
    else:
        # Lift the near end into the Player frame. The camera stays put.
        # A slight anticipation leads the hand. A delayed reaction at 41
        # and a diminishing follow-through carry the weight back to rest.
        transform=sweep(f,[
            (0,rest),(3,delta(0.56,0.25,-0.49,0.38,0.13,-0.1)),
            (9,delta(-3.92,-1.7,6.07,-3.07,-1.19,0.86)),
            (12,delta(-5.46,-2.3,7.63,-3.97,-1.51,1.15)),
            (15,delta(-5.88,-2.6,6.85,-4.35,-1.3,1.34)),
            (20,delta(-4.9,-2.0,7.67,-3.65,-1.55,1.1)),
            (28,delta(-4.2,-1.4,6.89,-3.14,-1.35,0.79)),
            (35,delta(-5.32,-2.0,7.95,-4.22,-1.66,1.08)),
            (39,delta(-5.6,-2.4,7.67,-4.42,-1.51,1.15)),
            (41,delta(-6.23,-2.15,8.65,-3.84,-1.31,1.01)),
            (44,delta(-5.46,-1.95,7.5,-4.1,-1.48,1.13)),
            (47,delta(-5.04,-1.8,7.58,-3.78,-1.42,1.03)),
            (52,delta(-3.71,-1.3,5.21,-2.14,-0.83,0.7)),
            (58,delta(0.59,0.3,-0.61,0.42,0.19,-0.12)),
            (62,delta(-0.14,-0.06,0.15,-0.08,-0.04,0.03)),(66,rest)])
        gaze=C(f,(0,.5),(12,.09),(31,.09),(41,.22),(47,.89),(61,.5))
        blink=C(f,(0,0),(10,.26),(16,.94),(38,.98),(40,1),(44,.01),(48,.14),(58,0))
        dilate=C(f,(0,.25),(14,.07),(39,.08),(45,.96),(58,.13),(65,.25))
        pulse=C(f,(0,1),(11,.43),(17,.07),(39,.08),(41,2.15),(45,1.03),(49,1.32),(60,1))
        clasp=C(f,(0,0),(8,0),(11,1),(44,1),(48,0))
        release=C(f,(0,0),(5,1),(8,1),(11,0),(44,0),(48,1),(52,.86),(57,0))
    origin=V(transform[:3]); rot=M(*transform[3:])
    def world(v):return origin+rot@V(v)*.78
    pose(gun,origin,rot)
    pos=world(hold);handrot=rot
    cp=world(cell_pivot)
    cr=rot
    if name=='Reload':
        # The hand and cell share a transform during contact. Matching copies
        # are represented by one mesh that passes entirely below the camera.
        if 12<f<40:
            approach=sweep(f,[
                (12,(0,0,0,0,0,0)),(14,(0,-.35,-7,-1,0,1)),
                (16,(-1,-6,-13,-6,5,9)),(19,(-2,-24,-5,-14,14,30)),
                (22,(2,-33,-25,-19,23,42)),(25,(11,-36,-40,-18,-21,55)),
                (27,(13,-34,-28,-13,-22,54)),(30,(10,-31,-4,-10,-18,46)),
                (32,(5,-24,0,-8,-13,39)),(34,(2,-13,-7,-5,-8,22)),
                (36,(0,-2.5,-12,-1,-2,5)),(37,(0,-.35,-11,0,0,1)),
                (39,(0,0,-3,0,0,0)),
                (40,(0,0,0,0,0,0))])
            cp+=rot@V(approach[:3])*.78
            cr=rot@M(*approach[3:])
        if 10<=f<=45:
            pos=cp+cr@V((0,0,-2.14))*.78
            handrot=cr
        else:
            offset=sweep(f,[(0,hold),(2,hold),(5,(-25,-8,-13)),(7,(-20,-6,-17)),
                 (10,(-14.55,0,-20.62)),(45,(-14.55,0,-20.62)),
                 (48,(-18,-9,-18)),(51,(-26,-13,-12)),(55,(-28,-4,-11.2)),
                 (58,hold),(66,hold)])
            pos=world(offset)
            handrot=rot@M(*C(f,(0,(0,0,0)),(5,(9,3,8)),(10,(0,0,0)),
                     (45,(0,0,0)),(50,(24,9,13)),(54,(13,6,5)),(58,(0,0,0))))
    pose(cell,cp,cr)
    pose(left_hand,pos,handrot)
    wr=world((16.74,2.9,-18.48));wl=pos+handrot@V((5.24,-3.34,-1.25))*.78
    forearm(armR,wr,(-3,34,-38))
    forearm(armL,wl,(-16,-32,-33))
    tip=world((-49,0,1.2))
    spin=f if name=='Recoil' else 0
    sky=rot@R('Y',-90)
    pose(flare,tip,sky@R('Z',spin*17),kick)
    pose(wave,tip+rot@(-X)*drag,sky@R('Z',spin*6),energy)
    pose(dust,tip+rot@(-X)*drag*.43,sky@R('Z',spin*1.6),dust_size)
    for k,v in zip(['Glance','Dilation','Blink','Clasp','Release'],[gaze,dilate,blink,clasp,release]):
        shapes[k].value=v
    return pulse

# Retain a single editable take with timeline markers in Blender. Split into
# independent named clips with a shared end pose in the exchange file.
clips={'Inspect':114,'Recoil':34,'Reload':66,'Hold':60}
sc.render.fps=30
def curves(obj):return [list(obj.location),list(obj.rotation_quaternion),list(obj.scale)]
animated=[gun,left_hand,armL,armR,cell,flare,wave,dust]
for o in animated:o.rotation_mode='QUATERNION'
bpy.ops.object.select_all(action='DESELECT')
sc.frame_start=1
start=1
meta={}
for which,length in clips.items():
    samples=[]
    sc.timeline_markers.new(which,frame=start)
    previous={}
    for i in range(length+1):
        f=start+i
        pulse=anim(which,i)
        sample={'frame':f,'pulse':pulse,'nodes':{},'weights':{}}
        for o in animated:
            if o in previous and previous[o].dot(o.rotation_quaternion)<0:o.rotation_quaternion.negate()
            previous[o]=o.rotation_quaternion.copy()
            sample['nodes'][o.name]=curves(o)
            for k in ('location','rotation_quaternion','scale'):
                o.keyframe_insert(data_path=k,frame=f,group=which)
        for obj,keys in weights.items():
            sample['weights'][obj.name]=[shapes[k].value for k in keys]
            for k in keys:shapes[k].keyframe_insert(data_path='value',frame=f,group=which)
        for name,value in zip(('Cinder','Solar','Blood','Frost'),(4.5,5.4,1.85,4)):
            key=power['M_Vesper_'+name]
            key.default_value=value*pulse
            key.keyframe_insert(data_path='default_value',frame=f,group=which)
        samples.append(sample)
    meta[which]=samples
    start+=length+1
sc.frame_end=start-1
for action in bpy.data.actions:
    for fc in action.fcurves:
        for p in fc.keyframe_points:p.interpolation='LINEAR'
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective='CAMERA'
        area.spaces.active.overlay.show_overlays=False
sc.frame_set(1)
bpy.context.view_layer.update()
for obj in sc.objects:
    if obj!=back and obj.type in ('MESH','CAMERA','EMPTY'):obj.select_set(True)
bpy.context.view_layer.objects.active=gun
(out/'motion.json').write_text(json.dumps(meta,separators=(',',':')))
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Vesper_Actions.blend'),compress=True)
file=out/'Vesper_Actions.glb'
bpy.ops.export_scene.gltf(filepath=str(file),use_selection=True,export_animations=False,
    export_cameras=True,export_morph=True,export_morph_normal=True,export_skins=False)
original=file.read_bytes()
n=struct.unpack_from('<I',original,12)[0]
doc=json.loads(original[20:20+n])
binary=bytearray(original[28+n:])
ids={node['name']:i for i,node in enumerate(doc['nodes'])}
doc['animations']=[]
def append(data,kind,bounds=False):
    a=len(doc['accessors']);v=len(doc['bufferViews'])
    vec=[x for row in data for x in row]
    doc['bufferViews'].append(dict(buffer=0,byteLength=len(vec)*4,byteOffset=len(binary)))
    binary.extend(struct.pack('<%df'%len(vec),*vec))
    item=dict(bufferView=v,componentType=5126,count=len(vec) if kind=='SCALAR' else len(data),type=kind)
    if bounds:item.update(min=[min(vec)],max=[max(vec)])
    doc['accessors'].append(item)
    return a
def glpos(x,y,z):return [x,z,-y]
def glrot(w,x,y,z):return [x,z,-y,w]
def glscale(x,y,z):return [x,z,y]
for name,samples in meta.items():
    clip=dict(name=name,channels=[],samplers=[])
    time=append([[i/30] for i in range(len(samples))],'SCALAR',True)
    def channel(node,path,values,kind):
        if all(v==values[0] for v in values) and path=='scale' and node not in {flare.name,wave.name,dust.name}:return
        clip['channels'].append(dict(sampler=len(clip['samplers']),target=dict(node=ids[node],path=path)))
        clip['samplers'].append(dict(input=time,output=append(values,kind),interpolation='LINEAR'))
    for o in animated:
        for i,(path,convert) in enumerate(zip(['translation','rotation','scale'],[glpos,glrot,glscale])):
            values=[convert(*s['nodes'][o.name][i]) for s in samples]
            channel(o.name,path,values,'VEC4' if i==1 else 'VEC3')
    for o,names in weights.items():
        mesh=doc['meshes'][doc['nodes'][ids[o.name]]['mesh']]
        assert mesh['extras']['targetNames']==names
        channel(o.name,'weights',[s['weights'][o.name] for s in samples],'SCALAR')
    doc['animations'].append(clip)
    print('Take',name,len(clip['channels']),len(samples),flush=True)
doc['buffers'][0]['byteLength']=len(binary)
info=json.dumps(doc,separators=(',',':')).encode()
info+=b' '*(-len(info)%4)
file.write_bytes(struct.pack('<4s4I',b'glTF',2,28+len(info)+len(binary),len(info),0x4e4f534a)+info+
                 struct.pack('<I4s',len(binary),b'BIN\x00')+binary)
