import bpy
from pathlib import Path
base=Path(__file__).parent
for n in 'BDC':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(base/f'Source_{n}.fbx'))
    obj=bpy.context.selected_objects[0]
    bpy.context.view_layer.objects.active=obj
    print(n, len(obj.data.polygons),flush=True)
    obj.name=f'SM_Aleppo_{n}'
    obj.data.validate()
    mod=obj.modifiers.new('Triangulate','TRIANGULATE')
    bpy.ops.object.modifier_apply(modifier=mod.name)
    assert all(len(p.vertices)==3 for p in obj.data.polygons)
    bpy.ops.export_scene.fbx(filepath=str(base/f'SM_Aleppo_{n}.fbx'),use_selection=True,use_triangles=True,mesh_smooth_type='FACE',bake_anim=False)
