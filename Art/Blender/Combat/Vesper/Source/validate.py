"""Run under Blender 4.3 to check the design draft and both exchange meshes."""
import bpy, json, struct
from pathlib import Path
from mathutils import Vector
import numpy as np
root=Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(root/'Vesper.blend'))
assert len([im for im in bpy.data.images if im.packed_file])==3
def inspect():
    scene=bpy.context.scene
    bpy.context.view_layer.update()
    objs=[o for o in scene.objects if o.type=='MESH']
    assert len(objs)==len(scene.objects)
    assert all(o.data.uv_layers.active for o in objs)
    points=[o.matrix_world@v.co for o in objs for v in o.data.vertices]
    dims=Vector(max(c)-min(c) for c in zip(*points))
    tris=sum(len(f.vertices)-2 for o in objs for f in o.data.polygons)
    print(len(objs),'meshes',tris,'triangles',dims)
    return tris,dims
tris,dims=inspect()
stem=root/'SM_Combat_Vesper_Draft'
b=stem.with_suffix('.glb').read_bytes()
size=struct.unpack_from('<I',b,12)[0]
doc=json.loads(b[20:20+size])
def data(index):
    a=doc['accessors'][index]; view=doc['bufferViews'][a['bufferView']]
    dtype=np.dtype({5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']])
    return np.frombuffer(b,dtype,count=view['byteLength']//dtype.itemsize,offset=28+size+view.get('byteOffset',0)).reshape(a['count'],-1)
assert len(doc['images'])==3
for prim in doc['meshes'][0]['primitives']:
    indices=data(prim['indices']).reshape(-1,3)
    attrs={k:data(i) for k,i in prim['attributes'].items()}
    assert all(np.isfinite(a).all() for a in attrs.values())
    assert np.abs(np.linalg.norm(attrs['NORMAL'],axis=1)-1).max()<.001
    assert np.abs(np.linalg.norm(attrs['TANGENT'][:,:3],axis=1)-1).max()<.001
    assert attrs['TEXCOORD_0'].min()>=0 and attrs['TEXCOORD_0'].max()<=1
    v=attrs['POSITION'][indices]
    assert np.all(np.linalg.norm(np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]),axis=1)>1.e-12)
for ext in ['.glb','.fbx']:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    file=str(stem.with_suffix(ext))
    if ext=='.glb':bpy.ops.import_scene.gltf(filepath=file)
    else:bpy.ops.import_scene.fbx(filepath=file)
    count,extent=inspect()
    assert count==tris and (dims-extent).length<1e-4
print('Exchange checks passed')
