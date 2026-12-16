"""Round-trip the whole library and each game export in a new Blender process."""
import bpy, json, sys
from pathlib import Path
from mathutils import Vector

base = Path(sys.argv[-1]).resolve()
items = json.loads((base/'report.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(base/'Trattoria.blend'))
assert set(o.name for o in bpy.context.scene.objects) == {r['name'] for r in items}
assert all(bpy.data.images['T_Trattoria_'+s+'.png'].packed_file for s in ['BaseColor','ORM'])
bpy.ops.wm.read_factory_settings(use_empty=True)
for r in items:
    name = r['name']
    stem = base/r['category']/name/name
    for ext in ['.blend','.glb','.fbx']:
        path = str(stem)+ext
        if ext=='.blend':
            with bpy.data.libraries.load(path) as (src,dst):
                assert src.objects==[name],(src.objects,name)
                dst.objects = [name]
            bpy.context.scene.collection.objects.link(dst.objects[0])
        elif ext=='.glb':
            bpy.ops.import_scene.gltf(filepath=path)
        else:
            bpy.ops.import_scene.fbx(filepath=path)
        bpy.context.view_layer.update()
        obj, = [o for o in bpy.context.scene.objects if o.type=='MESH']
        me = obj.data
        assert len(me.uv_layers)==2 and len(me.materials)==1
        assert sum(len(f.vertices)-2 for f in me.polygons)==r['tris'],name
        for layer in me.uv_layers:
            assert max(max(v.uv) for v in layer.data)<=1.0001
            assert min(min(v.uv) for v in layer.data)>=-.0001
            assert max(v.uv.x for v in layer.data)-min(v.uv.x for v in layer.data)>.03
        assert not me.validate(verbose=True), name
        points = [obj.matrix_world@v.co for v in me.vertices]
        dims = [max(col)-min(col) for col in zip(*points)]
        assert (Vector(dims)-Vector(r['dims_m'])).length<.00002,(path,dims)
        assert abs(min(p.z for p in points))<.00001
        if ext!='.fbx':
            images = [n.image for n in me.materials[0].node_tree.nodes if n.type=='TEX_IMAGE']
            assert len(images)==2 and all(im.size[0]==1024 for im in images)
            if ext=='.blend':
                assert all(im.packed_file for im in images)
        bpy.ops.object.select_all(action='SELECT')
        bpy.ops.object.delete(use_global=False)
        bpy.data.orphans_purge(do_recursive=True)
    print('PASS', name,flush=True)
print('Verified',len(items),'assets in all three formats and Trattoria.blend')
