"""Valley pass 2: Fab (Quixel Megascans) meshes for the backdrop and the transition hills.

Raw Megascans downloads live in SourceArt/Valley/Fab/<folder> (Fab Standard License, keep private).
  import valley_fab as vf
  vf.masters(); vf.import_all(); vf.sizes()            # -> SourceArt/Valley/Fab/sizes.json
  vf.scatter()                                           # reads SourceArt/Valley/Gaea/Out/scatter.json
"""
import unreal as u, json, pathlib
from valley_backdrop import _import, G, A, MEL, S
ROOT = pathlib.Path(u.Paths.project_dir()).resolve()
FAB = ROOT / 'SourceArt' / 'Valley' / 'Fab'
DST = '/Game/Valley/Fab'
# Unreal name: (source folder, kind) ; kind rock -> Nanite opaque, plant -> masked two-sided foliage
ASSETS = {
    'IcelandicBoulder': ('icelandic_boulder_sjbv4_mid', 'rock'),
    'MossyVolcanicRock05': ('tundra_icelandic_rock_mossy_volcanic_large_05_yidocfb_mid', 'rock'),
    'VolcanicCluster03': ('tundra_icelandic_rock_cluster_volcanic_large_03_yh4kdib_mid', 'rock'),
    'VolcanicCluster06': ('tundra_icelandic_rock_cluster_volcanic_large_06_yibkdhu_mid', 'rock'),
    'VolcanicLedge11': ('tundra_icelandic_rock_ledge_volcanic_large_11_yicqdew_mid', 'rock'),
    'VolcanicBoulderSmall58': ('tundra_icelandic_rock_boulder_volcanic_small_58_yieveel_mid', 'rock'),
    'MassiveNordicCliff': ('massive_nordic_coastal_cliff_veqnci0db_high', 'rock'),
    'HugeNordicCliff': ('huge_nordic_coastal_cliff_venrdcgga_high', 'rock'),
    'DoleriteCliff': ('volcanic_dolerite_cliff_qkofq_mid', 'rock'),
    'MossyRockFormation': ('mossy_rock_formation_plfhy_mid', 'rock'),
    'TundraMossyBoulder': ('tundra_mossy_boulder_vivvecldw_mid', 'rock'),
    'BeachCliff': ('beach_cliff_wdqiedw_mid', 'rock'),
    'GraniteCliff': ('granite_cliff_rivav_mid', 'rock'),
    'IcelandicTerrain': ('icelandic_terrain_tadvf_mid', 'rock'),
    'GrassClumps': ('grass_clumps_rbdoo_mid', 'plant'),
    'TundraGrass': ('tundra_grass_wk2oaeyqx_mid', 'plant'),
}

def _tex(p, kind):
    t = u.load_asset(p)
    if kind == 'normal':
        t.set_editor_property('compression_settings', u.TextureCompressionSettings.TC_NORMALMAP)
        t.set_editor_property('srgb', False); t.set_editor_property('flip_green_channel', True)   # Megascans source normals are OpenGL
    elif kind in ('rough', 'opacity'):
        t.set_editor_property('compression_settings', u.TextureCompressionSettings.TC_GRAYSCALE); t.set_editor_property('srgb', False)
    A.save_loaded_asset(t)
    return t

def _master(name, foliage):
    path = f'{DST}/Masters/{name}'
    if A.does_asset_exist(path): return u.load_asset(path)
    m = u.AssetToolsHelpers.get_asset_tools().create_asset(name, f'{DST}/Masters', u.Material, u.MaterialFactoryNew())
    g = G(m)
    def tp(param, kind):
        st = {'color': u.MaterialSamplerType.SAMPLERTYPE_COLOR, 'normal': u.MaterialSamplerType.SAMPLERTYPE_NORMAL,
              'gray': u.MaterialSamplerType.SAMPLERTYPE_GRAYSCALE}[kind]
        default = {'color': '/Engine/EngineResources/DefaultTexture', 'normal': '/Engine/EngineMaterials/DefaultNormal',
                   'gray': '/Engine/EngineResources/WhiteSquareTexture'}[kind]
        return g.e(u.MaterialExpressionTextureSampleParameter2D, -900, parameter_name=param, sampler_type=st, texture=u.load_asset(default))
    bc = tp('BaseColor', 'color'); nm = tp('Normal', 'normal'); rg = tp('Roughness', 'gray')
    tint = g.col('Tint', (1, 1, 1), 'Scan')
    c = g.op(u.MaterialExpressionMultiply, bc, tint, 'RGB')
    r = g.op(u.MaterialExpressionMultiply, rg, g.p('RoughnessScale', 1., 'Scan'), 'R')
    MEL.connect_material_property(c, '', u.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(nm, 'RGB', u.MaterialProperty.MP_NORMAL)
    MEL.connect_material_property(r, '', u.MaterialProperty.MP_ROUGHNESS)
    if foliage:
        op = tp('Opacity', 'gray')
        MEL.connect_material_property(op, 'R', u.MaterialProperty.MP_OPACITY_MASK)
        m.set_editor_property('blend_mode', u.BlendMode.BLEND_MASKED)
        m.set_editor_property('two_sided', True)
        m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
        sss = g.op(u.MaterialExpressionMultiply, c, g.p('Translucency', .45, 'Scan'))
        MEL.connect_material_property(sss, '', u.MaterialProperty.MP_SUBSURFACE_COLOR)
        m.set_editor_property('used_with_instanced_static_meshes', True)
    m.set_editor_property('used_with_nanite', True)
    MEL.layout_material_expressions(m); MEL.recompile_material(m); A.save_loaded_asset(m)
    return m

def masters():
    return [_master('M_V_Scan', False).get_path_name(), _master('M_V_ScanFoliage', True).get_path_name()]

def import_one(name):
    folder, kind = ASSETS[name]
    src = FAB / folder
    fbx = sorted(f for f in src.iterdir() if f.suffix.lower() == '.fbx' and ('LOD' not in f.stem or 'VarA_LOD0' in f.stem or 'LOD0' in f.stem))
    if kind == 'plant': fbx = [f for f in src.iterdir() if f.suffix.lower() == '.fbx' and f.stem.endswith('LOD0')]
    want = {'BaseColor': 'color', 'Normal': 'normal', 'Roughness': 'rough', 'Opacity': 'opacity'}
    texfiles = [f for f in src.iterdir() if f.suffix.lower() == '.jpg' and 'Billboard' not in f.stem
                and f.stem.split('_')[-1] in want]
    texpaths = _import(texfiles, f'{DST}/{name}/Textures')
    tex = {}
    for p in texpaths:
        p = p.split('.')[0]; key = p.split('_')[-1]; tex[key] = _tex(p, want[key])
    master = u.load_asset(f"{DST}/Masters/{'M_V_ScanFoliage' if kind == 'plant' else 'M_V_Scan'}")
    mi_path = f'{DST}/{name}/MI_{name}'
    mi = u.load_asset(mi_path) if A.does_asset_exist(mi_path) else u.AssetToolsHelpers.get_asset_tools().create_asset(
        f'MI_{name}', f'{DST}/{name}', u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, master)
    for key, t in tex.items(): MEL.set_material_instance_texture_parameter_value(mi, key, t)
    A.save_loaded_asset(mi)
    meshes = []
    sme = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    for f in fbx:
        paths = _import([f], f'{DST}/{name}/Meshes')
        for p in paths:
            a = u.load_asset(p)
            if isinstance(a, u.StaticMesh):
                for i in range(len(a.get_editor_property('static_materials'))): a.set_material(i, mi)
                if kind == 'rock':
                    ns = a.get_editor_property('nanite_settings'); ns.set_editor_property('enabled', True)
                    sme.set_nanite_settings(a, ns, True)
                else:
                    sme.set_lod_group(a, 'Foliage', True) if hasattr(sme, 'set_lod_group') else None
                A.save_loaded_asset(a); meshes.append(a.get_path_name().split('.')[0])
        # drop the materials/textures Interchange created from the FBX references
        for p in paths:
            q = p.split('.')[0]
            if A.does_asset_exist(q) and not isinstance(u.load_asset(q), u.StaticMesh) and q != mi_path and '/Textures/' not in q.replace(f'{DST}/{name}/Textures/', '/Textures/'):
                try: A.delete_asset(q)
                except Exception: pass
    return meshes

def import_all(names=None):
    out = {}
    for n in names or ASSETS:
        out[n] = import_one(n)
    return out

def sizes():
    """Writes mesh bounds (metres) for the offline scatter script."""
    out = {}
    for n in ASSETS:
        for p in A.list_assets(f'{DST}/{n}/Meshes', True, False):
            m = u.load_asset(p)
            if isinstance(m, u.StaticMesh):
                b = m.get_bounding_box()
                out[p.split('.')[0]] = {'set': n, 'kind': ASSETS[n][1], 'min': [b.min.x / 100, b.min.y / 100, b.min.z / 100], 'max': [b.max.x / 100, b.max.y / 100, b.max.z / 100]}
    (FAB / 'sizes.json').write_text(json.dumps(out, indent=1))
    return len(out)

def scatter(path=None, folder='Valley/Backdrop/Scatter'):
    """Builds one HISM actor per mesh from scatter.json: {mesh: {'inst': [[x,y,z,yaw,pitch,roll,scale],...], 'cull': [start,end] m, 'shadow': bool}}."""
    data = json.loads(pathlib.Path(path or ROOT / 'SourceArt' / 'Valley' / 'Gaea' / 'Out' / 'scatter.json').read_text())
    for x in S.get_all_level_actors():
        if str(x.get_folder_path()) == folder: S.destroy_actor(x)
    total = 0
    for mesh, d in data.items():
        a = S.spawn_actor_from_class(u.Actor, u.Vector(0, 0, 0))
        a.set_actor_label('SC_' + mesh.split('/')[-1]); a.set_folder_path(folder)
        lib = u.SubobjectDataBlueprintFunctionLibrary; sub = u.get_engine_subsystem(u.SubobjectDataSubsystem)
        parent = sub.k2_gather_subobject_data_for_instance(a)[0]
        handle, err = sub.add_new_subobject(u.AddNewSubobjectParams(parent_handle=parent, new_class=u.HierarchicalInstancedStaticMeshComponent))
        h = lib.get_object(lib.get_data(handle))
        if not h: raise RuntimeError(str(err))
        h.set_static_mesh(u.load_asset(mesh)); h.set_mobility(u.ComponentMobility.STATIC)
        h.set_collision_profile_name('NoCollision'); h.set_editor_property('cast_shadow', d.get('shadow', True))
        if d.get('cull'): h.set_cull_distances(d['cull'][0] * 100, d['cull'][1] * 100)
        xf = [u.Transform(u.Vector(x * 100, -y * 100, z * 100), u.Rotator(roll=r, pitch=p, yaw=yw), u.Vector(s, s, s)) for x, y, z, yw, p, r, s in d['inst']]
        h.add_instances(xf, False, True, False)
        total += len(xf)
    return total
