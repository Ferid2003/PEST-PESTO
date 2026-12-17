"""Shared finish step for Vesper-family weapons (exec'd after a weapon's parts are built).
Expects NAME (e.g. 'Wasp'), NUMBER (e.g. '02') and OUTDIR in the calling namespace.
Builds one object per part group, gives decal faces on the serial tile the weapon's own serial plate,
saves <Name>.blend and exports SM_Combat_<Name>_Draft.glb/.fbx."""
from PIL import Image as _Img, ImageDraw as _Draw, ImageFont as _Font
import numpy as _np
OUTDIR.mkdir(parents=True, exist_ok=True)
(OUTDIR/'Textures').mkdir(exist_ok=True)
# --- per-weapon theme: recolour atlas tiles (keeping the Vesper wear/grime detail) and the four glow materials
THEME = globals().get('THEME', {})
_bc = _np.array(_Img.open(OUT/'Textures'/'T_Vesper_BaseColor.png').convert('RGB')).astype(float)
for _i, _rgb in THEME.get('tiles', {}).items():
    _r, _c = (_i//4)*512, (_i%4)*512
    _l = _bc[_r:_r+512, _c:_c+512].mean(2); _l = 1 + (_l/_l.mean() - 1)*THEME.get('wear', 1.0)
    _bc[_r:_r+512, _c:_c+512] = _np.array(_rgb, float)[None, None, :]*_l[:, :, None]
_bc_png = OUTDIR/'Textures'/f'T_{NAME}_BaseColor.png'
_Img.fromarray(_np.uint8(_np.clip(_bc, 0, 255))).save(_bc_png)
for _n in mat.node_tree.nodes:
    if _n.type == 'TEX_IMAGE' and 'BaseColor' in _n.image.name: _n.image = bpy.data.images.load(str(_bc_png))
mat.name = f'M_{NAME}_Patina'
for _m, _lab, _col in zip(materials[1:5], ('Glow', 'Hot', 'Ember', 'Arc'), THEME.get('glow', [None]*4)):
    _m.name = f'M_{NAME}_{_lab}'
    if _col:
        _sh = _m.node_tree.nodes.get('Principled BSDF')
        _sh.inputs['Base Color'].default_value = (*_col, 1); _sh.inputs['Emission Color'].default_value = (*_col, 1)
        _m.diffuse_color = (*_col, 1)
    _sh = _m.node_tree.nodes.get('Principled BSDF'); _sh.inputs['Emission Strength'].default_value *= THEME.get('power', 1.0)
# --- serial plate texture in the Vesper style: dark enamel tile, cream stencil number and name
_atlas = _np.array(_Img.open(OUT/'Textures'/'T_Vesper_BaseColor.png'))
_tile = _atlas[1024:1536, 0:512].astype(float)            # tile 8 (rubber black) as the worn base
_tile = _tile*0.75 + _np.array([0x29, 0x23, 0x29])*0.25
_mask = _Img.new('L', (512, 512)); _d = _Draw.Draw(_mask)
def _f(pt, mono=False):
    import os as _os
    base = '/usr/share/fonts/truetype/dejavu/DejaVuSans'
    if mono: return _Font.truetype(base+'Mono-Bold.ttf', pt)
    if _os.path.exists(base+'Condensed-Bold.ttf'): return _Font.truetype(base+'Condensed-Bold.ttf', pt)
    return _Font.truetype(base+'-Bold.ttf', int(pt*.86))   # condensed face missing: plain bold, slightly smaller
_d.text((245, 220), NUMBER, font=_f(304), anchor='mm', fill=255, stroke_width=5)
_d.text((246, 406), ' '.join(NAME.upper()), font=_f(51, True), anchor='mm', fill=255)
_d.line((75, 357, 416, 357), fill=255, width=9)
_rs = _np.random.default_rng(len(NAME)*31 + int(NUMBER))
_w = (_np.array(_mask)/255.0)*_np.clip(1.08 - _np.abs(_rs.normal(size=(512, 512)))*0.12, 0, 1)
_tile = _tile + (_np.array(THEME.get('ink', (0xE7, 0xD3, 0xA7)), float) - _tile)*_w[:, :, None]
_serial_png = OUTDIR/'Textures'/f'T_{NAME}_Serial.png'
_Img.fromarray(_np.uint8(_np.clip(_tile, 0, 255))).save(_serial_png)
_sm = bpy.data.materials.new(f'M_{NAME}_Serial'); _sm.use_nodes = True
_sb = _sm.node_tree.nodes.get('Principled BSDF'); _sb.inputs['Roughness'].default_value = .5; _sb.inputs['Metallic'].default_value = .5
_st = _sm.node_tree.nodes.new('ShaderNodeTexImage'); _st.image = bpy.data.images.load(str(_serial_png))
_sm.node_tree.links.new(_st.outputs[0], _sb.inputs['Base Color'])
mats_all = materials + [_sm]

objs = []
for label, bm in groups.items():
    bm.normal_update()
    for ed in bm.edges:
        if ed.is_manifold and ed.calc_face_angle() > radians(61): ed.smooth = False
    me = bpy.data.meshes.new(label); bm.to_mesh(me); bm.free(); me.update()
    assert not me.validate(verbose=True), label
    for m in mats_all: me.materials.append(m)
    uvl = me.uv_layers.get('Surface')
    for p in me.polygons:   # decal faces on tile 12 (bottom-left atlas cell) -> own serial plate, UV 0..1
        if p.material_index == 0 and uvl:
            uvs = [uvl.data[li].uv for li in p.loop_indices]
            if all(u.x < .25 and u.y < .25 for u in uvs) and max(u.x for u in uvs) - min(u.x for u in uvs) > .2:
                p.material_index = len(mats_all) - 1
                for li in p.loop_indices: uvl.data[li].uv = uvl.data[li].uv*4
    obj = bpy.data.objects.new(label, me); sc.collection.objects.link(obj); objs.append(obj)
    obj.vertex_groups.new(name=label).add(list(range(len(me.vertices))), 1, 'REPLACE')
    bpy.context.view_layer.objects.active = obj; obj.select_set(True)
    mod = obj.modifiers.new('Face weighting', 'WEIGHTED_NORMAL'); mod.keep_sharp = True; mod.weight = 65
    bpy.ops.object.modifier_apply(modifier=mod.name); obj.select_set(False)
tris = sum(len(f.vertices) - 2 for o in objs for f in o.data.polygons)
print('MODEL', NAME, tris, 'triangles', flush=True)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(OUTDIR/(NAME+'.blend')), compress=True)
(OUTDIR/'report.txt').write_text(f'{NAME} {NUMBER}: {tris} triangles, parts: ' + ', '.join(o.name for o in objs) + '\n')
if not os.getenv('PREVIEW'):
    bpy.ops.object.select_all(action='SELECT'); bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join(); prop = bpy.context.object; prop.name = prop.data.name = f'SM_Combat_{NAME}_Draft'
    tri = prop.modifiers.new('Game topology', 'TRIANGULATE'); tri.keep_custom_normals = True
    bpy.ops.object.modifier_apply(modifier=tri.name)
    bpy.ops.export_scene.gltf(filepath=str(OUTDIR/(prop.name+'.glb')), export_tangents=True, export_animations=False, use_selection=True)
    bpy.ops.export_scene.fbx(filepath=str(OUTDIR/(prop.name+'.fbx')), use_selection=True, mesh_smooth_type='EDGE', path_mode='COPY', embed_textures=True, bake_anim=False)
