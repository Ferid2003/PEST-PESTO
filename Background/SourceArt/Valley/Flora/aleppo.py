"""Convert Fab Aleppo pine USD to static game meshes. Blender background mode.
The needles are rendered directly from the original nested USD prototypes.
"""
import bpy, math, json, numpy as np
from pathlib import Path
from pxr import Usd,UsdGeom
from mathutils import Vector
ROOT=Path(__file__).resolve().parent
SRC=ROOT.parent/'Fab'/'tree_aleppo_pine_01_usd'
def stage_for(letter):
    return Usd.Stage.Open(str(SRC/f'Tree_Aleppo_Pine_01_{letter}.usd'))

def instancer(p):
    pi=UsdGeom.PointInstancer(p)
    t=Usd.TimeCode.Default()
    xforms=pi.ComputeInstanceTransformsAtTime(t,t)
    return [(pi.GetPrototypesRel().GetTargets()[i].name,np.asarray(x)) for i,x in zip(pi.GetProtoIndicesAttr().Get(),xforms)]

def shape(p):
    mesh=UsdGeom.Mesh(p)
    pts=np.array(mesh.GetPointsAttr().Get(),copy=True)
    idx=np.array(mesh.GetFaceVertexIndicesAttr().Get(),copy=True)
    counts=np.array(mesh.GetFaceVertexCountsAttr().Get(),copy=True)
    flip=mesh.GetOrientationAttr().Get()=='leftHanded'
    starts=np.cumsum(counts)-counts
    parts=[]
    for k in range(2,counts.max()):
        tri=starts[counts>k].reshape(-1,1)+[0,k-1,k]
        assert tri.max()<len(idx),(tri[-3:],len(idx),counts.sum(),counts[-3:])
        if flip:tri=tri[:,::-1]
        parts.append(idx[tri])
    return pts,np.vstack(parts)

def make(name,pts,tris):
    # Y-up right-handed USD to Blender Z-up
    geo=bpy.data.meshes.new(name)
    geo.from_pydata(np.asarray(pts)[:,[0,2,1]]*[1,-1,1],[],tris.tolist())
    geo.update()
    obj=bpy.data.objects.new(name,geo)
    bpy.context.collection.objects.link(obj)
    return obj

def mat(name,rgb):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*rgb,1)
    m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*rgb,1)
    bs.inputs['Roughness'].default_value=.89
    return m

def bake():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    stage=stage_for('C')
    proto={}
    for p in stage.Traverse():
        if p.GetTypeName()=='Mesh' and p.GetName().startswith('Branch_'):
            proto[p.GetName()]=shape(p)
        if p.GetTypeName()=='PointInstancer' and p.GetName()=='Twig_Alive1_Instancer':
            locals_=instancer(p)
        if p.GetTypeName()=='Mesh' and p.GetName()=='Twig_Alive1':
            twig=shape(p)
    for name,xf in locals_:
        pts,faces=proto[name]
        pts=pts@xf[:3,:3]+xf[3,:3]
        ob=make(name,pts,faces)
        ob.data.materials.append(mat('Leaf',(.156,.256,.077)))
    make('Stem',*twig).data.materials.append(mat('Branch',(.083,.048,.023)))
    scene=bpy.context.scene
    scene.render.engine='CYCLES'
    scene.cycles.samples=5
    scene.cycles.use_denoising=False
    scene.cycles.max_bounces=1
    scene.render.film_transparent=True
    scene.world=bpy.data.worlds.new('Sky')
    scene.world.use_nodes=True
    bg=scene.world.node_tree.nodes.get('Background')
    bg.inputs[0].default_value=(.94,.99,1.,1.)
    bg.inputs[1].default_value=1.45
    scene.render.resolution_x=scene.render.resolution_y=768
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGBA'
    scene.view_settings.view_transform='Standard'
    bpy.ops.object.light_add(type='SUN',location=(0,0,10))
    bpy.context.object.data.energy=2.2
    bpy.context.object.rotation_euler=(.33,.53,.27)
    bpy.ops.object.camera_add(location=(0,-10,1.10),rotation=(math.pi/2,0,0))
    cam=bpy.context.object
    cam.data.type='ORTHO'
    cam.data.ortho_scale=2.86
    scene.camera=cam
    scene.render.filepath=str(ROOT/'T_AleppoSpray.png')
    bpy.ops.render.render(write_still=True)

def export(letter):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    stage=stage_for(letter)
    main='Tree_Aleppo_Pine_01_'+letter
    for p in stage.Traverse():
        if p.GetTypeName()=='PointInstancer' and p.GetName()==main+'_Instancer':
            locs=instancer(p)
        if p.GetTypeName()=='Mesh' and p.GetName()==main:
            base=shape(p)
    trunk=make('Bark',*base)
    trunk.data.materials.append(mat('PineBark',(.139,.083,.047)))
    bpy.context.view_layer.objects.active=trunk
    mod=trunk.modifiers.new('trunk_lod','DECIMATE')
    mod.ratio=min(1.,8500/len(base[1]))
    bpy.ops.object.modifier_apply(modifier=mod.name)
    for p in trunk.data.polygons:p.use_smooth=True
    verts=[]
    for kind,xf in locs:
        if not kind.startswith('Twig_Alive'):continue
        for side in (0,1):
            quad=np.array([[-1.43,-.33,0],[1.43,-.33,0],[1.43,2.53,0],[-1.43,2.53,0]])
            if side:quad=quad[:,[2,1,0]]
            if kind.endswith('2'):quad*=1.16
            verts.extend(quad@xf[:3,:3]+xf[3,:3])
    verts=np.asarray(verts)
    faces=np.arange(len(verts)//4)[:,None]*4+[0,1,2,3]
    plant=make('Sprays',verts,faces)
    plant.data.materials.append(mat('PineSpray',(.13,.22,.075)))
    uv=plant.data.uv_layers.new(name='UVMap')
    uv.data.foreach_set('uv',np.tile([0.,0.,1.,0.,1.,1.,0.,1.],len(faces)).astype('f'))
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.join()
    trunk.name='SM_Aleppo_'+letter
    print('PINE',letter,len(trunk.data.polygons),trunk.dimensions[:],verts.min(0),verts.max(0))
    bpy.ops.export_scene.fbx(filepath=str(ROOT/('Source_'+letter+'.fbx')),use_selection=True,
        object_types={'MESH'},use_mesh_modifiers=True,add_leaf_bones=False,bake_anim=False,mesh_smooth_type='FACE')

if __name__=='__main__':
    if not (ROOT/'T_AleppoSpray.png').exists():bake()
    for letter in 'DCB':export(letter)
