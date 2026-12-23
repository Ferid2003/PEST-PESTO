"""Run in background Blender to check the downloads and make lighter cliff and rock GLBs."""
import bpy
import json
import hashlib
from pathlib import Path

root = Path(__file__).resolve().parent
targets = dict(coastal_cliff_02=48000, coast_rocks_02=52000, rock_face_02=8000, boulder_01=6000)
out = root / 'TestMeshes'
out.mkdir(exist_ok=True)

def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert bpy.ops.import_scene.gltf(filepath=str(path),import_pack_images=False) == {'FINISHED'}
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    assert meshes and all(o.data.uv_layers and o.data.materials for o in meshes)
    images = [i for i in bpy.data.images if i.source=='FILE']
    assert len(images)>=3 and all(min(i.size)>0 for i in images),path
    return meshes

def triangles(objects):
    return sum(len(o.data.loop_triangles) for o in objects)

stats = {}
for entry in json.loads((root / 'sources.json').read_text()):
    key = entry['asset']
    for file in entry['files']:
        assert hashlib.sha256((root / file['file']).read_bytes()).hexdigest()==file['sha256']
    if key not in targets and key not in ('shrub_01','grass_medium_02'):
        for channel in ('Color','NormalDX','Roughness'):
            img = bpy.data.images.load(str(root / 'ambientCG' / key / f'{key}_2K-JPG_{channel}.jpg'))
            assert tuple(img.size)==(2048,2048)
        print('Verified',key,flush=True)
        continue
    meshes = load(root / entry['files'][0]['file'])
    count = triangles(meshes)
    stats[key] = dict(meshes=len(meshes),source_triangles=count)
    if key in targets:
        assert len(meshes)==1
        obj = meshes[0]
        bpy.context.view_layer.objects.active = obj
        obj.name = 'SM_Valley_' + key
        obj.data.name = obj.name
        mod = obj.modifiers.new(name='Background', type='DECIMATE')
        mod.ratio = targets[key]/count
        mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod.name)
        path = out / (obj.name+'.glb')
        assert bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',
            export_image_format='AUTO',export_cameras=False,export_animations=False)=={'FINISHED'}
        reduced = triangles(load(path))
        assert 0 < reduced < count
        stats[key]['test_triangles'] = reduced
    print('Verified',key,stats[key],flush=True)
(root/'mesh_stats.json').write_text(json.dumps(stats,indent=2)+'\n')
