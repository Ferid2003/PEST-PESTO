"""Build, export and render the kitchen props.

    python Scripts/kitchen/build.py <output-folder>              # export + previews
    EXPORT_ONLY=1 python Scripts/kitchen/build.py <output-folder>

Needs the `bpy` Python package (tested with 5.3) or `blender -b -P ... --`.
Writes <out>/Kitchen/<Name>/<Name>.{blend,glb,fbx} + preview.png, <out>/Kitchen/report.json
and <out>/Kitchen/Previews/*.png.
"""
import os, sys, json, math
from pathlib import Path
import bpy, bmesh
from mathutils import Vector, Matrix
sys.path.insert(0, str(Path(__file__).resolve().parent))
bpy.ops.wm.read_factory_settings(use_empty=True)
import shapes, props

OUT = Path(sys.argv[-1]).resolve()/'Kitchen'
OUT.mkdir(parents=True, exist_ok=True)
sc = bpy.context.scene
sc.unit_settings.system = 'METRIC'

# Assets whose pivot is moved to the bottom centre of their bounds. The others keep the
# pivot they were built around: pan and pot centres, the door hinge, the lid seat.
RECENTRE = {'SM_Kitchen_ChefKnife', 'SM_Kitchen_CuttingBoard', 'SM_Kitchen_RollingPin'}
SOCKETS = {
    'SM_Kitchen_Oven_Door': ('SM_Kitchen_Oven', (0, -props.OVEN_D/2, props.DOOR['z'])),
    'SM_Kitchen_StockPot_Lid': ('SM_Kitchen_StockPot', (0, 0, props.POT_H)),
}


def finish(asset):
    bpy.ops.object.select_all(action='DESELECT')
    for o in asset.objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = asset.objs[0]
    if len(asset.objs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = ob.data.name = asset.name
    me = ob.data
    me.transform(ob.matrix_world)
    ob.matrix_world = Matrix()
    if asset.name in RECENTRE:
        xs, ys, zs = zip(*(v.co for v in me.vertices))
        me.transform(Matrix.Translation((-(max(xs)+min(xs))/2, -(max(ys)+min(ys))/2, -min(zs))))
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4],
                          quad_method='BEAUTY', ngon_method='EAR_CLIP')
    bm.to_mesh(me)
    bm.free()
    me.validate()
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(40))
    # UV0: smart projection for tiling materials. UV1: lightmap.
    me.uv_layers.new(name='UVMap')
    me.uv_layers.new(name='Lightmap')
    for i, (angle, margin) in enumerate([(66, .003), (60, .006)]):
        me.uv_layers.active_index = i
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=margin,
                                 scale_to_bounds=False, correct_aspect=True)
        bpy.ops.object.mode_set(mode='OBJECT')
    me.uv_layers.active_index = 0
    me.uv_layers[0].active_render = True
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    sc.collection.objects.link(ob)
    bpy.data.collections.remove(asset.col)
    return ob


def export(ob, folder):
    folder.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.gltf(filepath=str(folder/(ob.name+'.glb')), use_selection=True,
                              export_animations=False, export_tangents=True)
    bpy.ops.export_scene.fbx(filepath=str(folder/(ob.name+'.fbx')), use_selection=True,
                             mesh_smooth_type='FACE', bake_anim=False, add_leaf_bones=False)
    # A .blend holding just this object, for editing.
    bpy.data.libraries.write(str(folder/(ob.name+'.blend')), {ob}, fake_user=True, compress=True)


objects, report = {}, []
for build in props.ALL:
    asset = build()
    ob = finish(asset)
    me = ob.data
    dims = [round(d, 4) for d in ob.dimensions]
    tris = sum(len(p.vertices)-2 for p in me.polygons)
    entry = dict(name=ob.name, label=asset.label, tris=tris, dims_m=dims,
                 materials=[m.name for m in me.materials])
    if ob.name in SOCKETS:
        parent, at = SOCKETS[ob.name]
        entry['attach_to'] = parent
        entry['attach_offset_cm'] = [round(v, 2) for v in at]
    report.append(entry)
    print(ob.name, dims, tris, flush=True)
    objects[ob.name] = ob
    export(ob, OUT/ob.name)

(OUT/'report.json').write_text(json.dumps(report, indent=2)+'\n')
if os.getenv('EXPORT_ONLY'):
    sys.exit(0)

# ---------------------------------------------------------------- previews
import studio
studio.setup(sc)
for ob in objects.values():
    ob.hide_render = True


def show(names, place=None):
    for o in objects.values():
        o.hide_render = o.name not in names
        o.matrix_world = Matrix()
    for name, m in (place or {}).items():
        objects[name].matrix_world = m


def at(name, loc=(0, 0, 0), rz=0, rx=0):
    return Matrix.Translation(Vector(loc)*.01) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(rx, 4, 'X')


door = SOCKETS['SM_Kitchen_Oven_Door'][1]
lid = SOCKETS['SM_Kitchen_StockPot_Lid'][1]
views = {
    'SM_Kitchen_Toaster': ([], {}, 24, -38),
    'SM_Kitchen_Oven': (['SM_Kitchen_Oven_Door'], {'SM_Kitchen_Oven_Door': at('', door)}, 18, -32),
    'SM_Kitchen_Oven_Door': ([], {}, 14, -30),
    'SM_Kitchen_ChefKnife': ([], {'SM_Kitchen_ChefKnife': at('', rz=math.radians(-60))}, 52, -10),
    'SM_Kitchen_CuttingBoard': ([], {'SM_Kitchen_CuttingBoard': at('', rz=math.radians(-60))}, 40, -10),
    'SM_Kitchen_FryingPan': ([], {'SM_Kitchen_FryingPan': at('', rz=math.radians(-130))}, 36, -20),
    'SM_Kitchen_StockPot': (['SM_Kitchen_StockPot_Lid'], {'SM_Kitchen_StockPot_Lid': at('', lid)}, 22, -30),
    'SM_Kitchen_StockPot_Lid': ([], {}, 32, -30),
    'SM_Kitchen_MokaPot': ([], {'SM_Kitchen_MokaPot': at('', rz=math.radians(-75))}, 18, -20),
    'SM_Kitchen_RollingPin': ([], {'SM_Kitchen_RollingPin': at('', rz=math.radians(-60))}, 38, -10),
}
only = os.getenv('ONLY')
for name, (extra, place, el, az) in views.items():
    if only and name not in only.split(','):
        continue
    show([name]+extra, place)
    studio.shot(sc, [objects[n] for n in [name]+extra], OUT/name/'preview.png', el, az, 900, 900)

# Hero shot: the range with the door dropped open and cookware on the burners.
if not only or 'hero' in only:
    p = {'SM_Kitchen_Oven_Door': at('', door, rx=math.radians(88)),
         'SM_Kitchen_StockPot': at('', (-24, -12, 93.7)),
         'SM_Kitchen_StockPot_Lid': at('', (-24, -12, 93.7+props.POT_H+.2), rz=.4),
         'SM_Kitchen_FryingPan': at('', (24, -12, 93.7), rz=math.radians(-60)),
         'SM_Kitchen_MokaPot': at('', (18, 14, 93.7), rz=math.radians(20)),
         'SM_Kitchen_Toaster': at('', (-66, 8, 0), rz=math.radians(15)),
         }
    show(['SM_Kitchen_Oven']+list(p), p)
    studio.shot(sc, [objects[n] for n in ['SM_Kitchen_Oven']+list(p)], OUT/'Previews'/'Hero.png', 16, -28, 1600, 1100, fill=.9)
    p = {'SM_Kitchen_CuttingBoard': at('', (0, 0, 0), rz=math.radians(90)),
         'SM_Kitchen_ChefKnife': at('', (2, -4, 2.6), rz=math.radians(80)),
         'SM_Kitchen_RollingPin': at('', (0, 20, 0), rz=math.radians(85)),
         'SM_Kitchen_Toaster': at('', (-40, 18, 0), rz=math.radians(10)),
         'SM_Kitchen_MokaPot': at('', (34, 18, 0), rz=math.radians(-30))}
    show(list(p), p)
    studio.shot(sc, [objects[n] for n in p], OUT/'Previews'/'Counter.png', 34, -18, 1600, 1000, fill=.9)
