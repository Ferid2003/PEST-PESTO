"""Valley pass 2: Gaea backdrop terrain, Fab surfaces and the layered backdrop material.

Source data: SourceArt/Valley/Gaea (guide.py -> Gaea PP_Backdrop.terrain -> compose.py).
  import valley_backdrop as vb
  vb.surfaces(); vb.masks(); vb.material(); vb.tiles(0,64); vb.place(); vb.retire_first_pass()
Plan metres east/north, UE X = x*100, Y = -y*100 (see valley.py).
"""
import unreal as u, json, pathlib
A = u.EditorAssetLibrary
MEL = u.MaterialEditingLibrary
S = u.get_editor_subsystem(u.EditorActorSubsystem)
ROOT = pathlib.Path(u.Paths.project_dir()).resolve()
GAEA = ROOT / 'SourceArt' / 'Valley' / 'Gaea' / 'Out'
FAB = ROOT / 'SourceArt' / 'Valley' / 'Fab'
BD = '/Game/Valley/Backdrop'
SURF = {  # Unreal folder name: (source folder, file stem)
    'IcelandicMoss': ('icelandic_moss_smkmagnb_2k', 'Icelandic_Moss_smkmagnb_2K'),
    'IcelandicBlackGravel': ('icelandic_black_gravel_tcflbekn_2k', None),
    'IcelandicGroundGravel': ('icelandic_ground_gravel_tcggfhpn_2k', None),
}

def _import(files, dest):
    tasks = []
    for f in files:
        t = u.AssetImportTask()
        for k, v in (('filename', str(f)), ('destination_path', dest), ('automated', True), ('replace_existing', True), ('save', True)):
            t.set_editor_property(k, v)
        tasks.append(t)
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    return [p for t in tasks for p in t.get_editor_property('imported_object_paths')]

def _tex(path, normal=False, srgb=True, masks=False):
    t = u.load_asset(path)
    if normal:
        t.set_editor_property('compression_settings', u.TextureCompressionSettings.TC_NORMALMAP); t.set_editor_property('srgb', False)
        t.set_editor_property('flip_green_channel', False)
    elif masks:
        t.set_editor_property('compression_settings', u.TextureCompressionSettings.TC_MASKS); t.set_editor_property('srgb', False)
    else:
        t.set_editor_property('srgb', srgb)
    A.save_loaded_asset(t)
    return t

def surfaces():
    """Imports BaseColor, Normal and Roughness of the three Fab surfaces to /Game/Valley/Fab/<Name>."""
    out = {}
    for name, (folder, _) in SURF.items():
        src = FAB / folder
        files = [f for f in src.iterdir() if f.suffix.lower() == '.jpg' and any(k in f.stem for k in ('BaseColor', 'Normal', 'Roughness'))]
        paths = _import(files, f'/Game/Valley/Fab/{name}')
        for p in paths:
            p = p.split('.')[0]
            if p.endswith('Normal'): _tex(p, normal=True)
            elif p.endswith('Roughness'): _tex(p, srgb=False)
            else: _tex(p)
        out[name] = sorted(p.split('.')[0] for p in paths)
    return out

def masks(BD=BD, GAEA=GAEA):
    paths = _import([GAEA / 'T_V_BackdropMaskA.png', GAEA / 'T_V_BackdropMaskB.png'], BD + '/Textures')
    for p in paths: _tex(p.split('.')[0], masks=True)
    return paths

def _find(folder, key):
    return next(p.split('.')[0] for p in A.list_assets(folder, True, False) if key in p.split('/')[-1])

# ---------- material helpers ----------
class G:
    def __init__(self, m): self.m = m; self.y = 0
    def e(self, cls, x=0, **props):
        self.y += 140
        n = MEL.create_material_expression(self.m, cls, x, self.y)
        for k, v in props.items(): n.set_editor_property(k, v)
        return n
    def c(self, a, b, inp='', out=''):
        assert MEL.connect_material_expressions(a, out, b, inp), (a, b, inp, out)
        return b
    def op(self, cls, a, b, ao='', bo='', x=0):
        n = self.e(cls, x); self.c(a, n, 'A', ao); self.c(b, n, 'B', bo) if not isinstance(b, float) else n.set_editor_property('const_b', b); return n
    def k(self, v): return self.e(u.MaterialExpressionConstant, -1600, r=v)
    def p(self, name, v, group='Backdrop'): return self.e(u.MaterialExpressionScalarParameter, -1600, parameter_name=name, default_value=v, group=group)
    def col(self, name, c, group='Backdrop'):
        return self.e(u.MaterialExpressionVectorParameter, -1600, parameter_name=name, default_value=u.LinearColor(*c, 1), group=group)
    def mask(self, a, chans, out=''):
        n = self.e(u.MaterialExpressionComponentMask, -600, **{k: k in chans for k in ('r', 'g', 'b', 'a')})
        return self.c(a, n, '', out)
    def lerp(self, a, b, t, ao='', bo='', to=''):
        n = self.e(u.MaterialExpressionLinearInterpolate, 200); self.c(a, n, 'A', ao); self.c(b, n, 'B', bo); self.c(t, n, 'Alpha', to); return n
    def tex(self, path, uv, kind='color'):
        st = {'color': u.MaterialSamplerType.SAMPLERTYPE_COLOR, 'normal': u.MaterialSamplerType.SAMPLERTYPE_NORMAL,
              'masks': u.MaterialSamplerType.SAMPLERTYPE_MASKS, 'linear': u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR}[kind]
        n = self.e(u.MaterialExpressionTextureSample, -900, texture=u.load_asset(path), sampler_type=st,
                   sampler_source=u.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
        if uv is not None: self.c(uv, n, 'UVs')
        return n

def material(BD=BD, name='M_V_Backdrop', refine=None):
    """Builds M_V_Backdrop (layered by the Gaea masks) and MI_V_Backdrop."""
    path = BD + '/Materials/' + name
    if A.does_asset_exist(path):
        m = u.load_asset(path)
        MEL.delete_all_material_expressions(m)
    else:
        m = u.AssetToolsHelpers.get_asset_tools().create_asset(name, BD + '/Materials', u.Material, u.MaterialFactoryNew())
    g = G(m)
    wp = g.e(u.MaterialExpressionWorldPosition, -1600)
    # mask UV from world position: u = (X/100 + 4000)/8000, v = (Y/100 + 5200)/8000 (plan y = -Y/100)
    mu = g.op(u.MaterialExpressionAdd, g.op(u.MaterialExpressionDivide, g.mask(wp, 'r'), g.k(800000.)), g.k(.5))
    mv = g.op(u.MaterialExpressionAdd, g.op(u.MaterialExpressionDivide, g.mask(wp, 'g'), g.k(800000.)), g.k(.65))
    uv0 = g.e(u.MaterialExpressionAppendVector, -1300); g.c(mu, uv0, 'A'); g.c(mv, uv0, 'B')
    mA = g.tex(BD + '/Textures/T_V_BackdropMaskA', uv0, 'masks')
    mB = g.tex(BD + '/Textures/T_V_BackdropMaskB', uv0, 'masks')
    top = g.mask(wp, 'rg')
    def uvs(src, size_param, size):
        return g.op(u.MaterialExpressionDivide, src, g.p(size_param, size))
    xz = g.e(u.MaterialExpressionAppendVector, -1300); g.c(g.mask(wp, 'r'), xz, 'A'); g.c(g.mask(wp, 'b'), xz, 'B')
    yz = g.e(u.MaterialExpressionAppendVector, -1300); g.c(g.mask(wp, 'g'), yz, 'A'); g.c(g.mask(wp, 'b'), yz, 'B')
    base_uv = uvs(top, 'GroundTile', 1800.); moss_uv = uvs(top, 'MossTile', 1400.); scree_uv = uvs(top, 'ScreeTile', 1100.)
    rx = uvs(xz, 'RockTile', 4200.); ry = uvs(yz, 'RockTile', 4200.)
    gg = '/Game/Valley/Fab/IcelandicGroundGravel'; mo = '/Game/Valley/Fab/IcelandicMoss'; bg = '/Game/Valley/Fab/IcelandicBlackGravel'
    rock_b = '/Game/Valley/Sourced/Fab/LayeredRockCliff/tjtmcg3g_tier_2/Textures/T_tjtmcg3g_2K_B'
    rock_n = '/Game/Valley/Sourced/Fab/LayeredRockCliff/tjtmcg3g_tier_2/Textures/T_tjtmcg3g_2K_N'
    base_c = g.tex(_find(gg, 'BaseColor'), base_uv); base_n = g.tex(_find(gg, 'Normal'), base_uv, 'normal')
    moss_c = g.tex(_find(mo, 'BaseColor'), moss_uv); moss_n = g.tex(_find(mo, 'Normal'), moss_uv, 'normal')
    scr_c = g.tex(_find(bg, 'BaseColor'), scree_uv); scr_n = g.tex(_find(bg, 'Normal'), scree_uv, 'normal')
    rx_c = g.tex(rock_b, rx); ry_c = g.tex(rock_b, ry); rx_n = g.tex(rock_n, rx, 'normal'); ry_n = g.tex(rock_n, ry, 'normal')
    # biplanar weight from the vertex normal
    vn = g.e(u.MaterialExpressionVertexNormalWS, -1600)
    ax = g.e(u.MaterialExpressionAbs, -1300); g.c(g.mask(vn, 'r'), ax)
    ay = g.e(u.MaterialExpressionAbs, -1300); g.c(g.mask(vn, 'g'), ay)
    wsum = g.op(u.MaterialExpressionAdd, ax, ay); wsum2 = g.op(u.MaterialExpressionAdd, wsum, g.k(.001))
    wy = g.op(u.MaterialExpressionDivide, ay, wsum2)
    # A Y-facing wall exposes the XZ plane. Projecting onto YZ collapsed
    # the horizontal coordinate across a whole cliff.
    rock_c = g.lerp(ry_c, rx_c, wy, 'RGB', 'RGB'); rock_nn = g.lerp(ry_n, rx_n, wy, 'RGB', 'RGB')
    # tints: Death Stranding greens and wet basalt, cool high rock
    base_t = g.op(u.MaterialExpressionMultiply, base_c, g.col('GroundTint', (.92, .86, .74)), 'RGB')
    moss_t = g.op(u.MaterialExpressionMultiply, moss_c, g.col('MossTint', (.78, 1.0, .62)), 'RGB')
    scr_t = g.op(u.MaterialExpressionMultiply, scr_c, g.col('ScreeTint', (.9, .9, .92)), 'RGB')
    rock_t = g.op(u.MaterialExpressionMultiply, rock_c, g.col('RockTint', (.72, .74, .78)))
    alt = g.mask(mB, 'a', 'RGBA'); flow = g.mask(mB, 'r')
    hi_rock = g.op(u.MaterialExpressionMultiply, rock_t, g.col('HighRockTint', (.88, .93, 1.08)))
    rock_t = g.lerp(rock_t, hi_rock, alt)
    c = g.lerp(base_t, moss_t, g.mask(mA, 'g'))
    c = g.lerp(c, scr_t, g.mask(mA, 'b'))
    rk = g.op(u.MaterialExpressionMax, g.mask(mA, 'r'), g.p('ForceRock', 0.))   # 1 on the sea arch
    c = g.lerp(c, rock_t, rk)
    wet = g.op(u.MaterialExpressionMultiply, c, g.p('WetDarken', .55))
    flow_w = g.op(u.MaterialExpressionMultiply, flow, g.p('FlowStrength', .7))
    c = g.lerp(c, wet, flow_w)
    snow = g.mask(mA, 'a', 'RGBA')
    # The crest keeps permanent snow. Seasonal cover follows elevation,
    # slope and the baked erosion channels on the lower shoulders.
    line = g.p('Snowline', 122000., 'Season')
    height = self_sat(g,g.op(u.MaterialExpressionDivide,g.op(u.MaterialExpressionSubtract,g.mask(wp,'b'),line),g.k(24500.)))
    shelf = self_sat(g,g.op(u.MaterialExpressionMultiply,g.op(u.MaterialExpressionSubtract,g.mask(vn,'b'),g.k(.42)),g.k(2.)))
    cap = g.op(u.MaterialExpressionMultiply,height,shelf)
    snow = g.op(u.MaterialExpressionMax,snow,g.op(u.MaterialExpressionMultiply,cap,g.p('SnowCover',.38,'Season')))
    if refine:
        c,snow=refine.alpine(g,wp,uv0,mB,c,snow,rk)
    c = g.lerp(c, g.col('SnowColor', (.86, .9, .96)), snow)
    # normal blend
    n = g.lerp(base_n, moss_n, g.mask(mA, 'g'), 'RGB', 'RGB')
    n = g.lerp(n, scr_n, g.mask(mA, 'b'), '', 'RGB')
    n = g.lerp(n, rock_nn, rk)
    flat = g.e(u.MaterialExpressionConstant3Vector, -900, constant=u.LinearColor(0, 0, 1, 1))
    n = g.lerp(n, flat, g.op(u.MaterialExpressionMultiply, snow, g.k(.8)))
    n = g.lerp(flat,n,g.p('NormalStrength',.64))
    rough = g.lerp(g.p('Roughness', .9), g.p('WetRoughness', .38), flow_w)
    MEL.connect_material_property(c, '', u.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(n, '', u.MaterialProperty.MP_NORMAL)
    MEL.connect_material_property(rough, '', u.MaterialProperty.MP_ROUGHNESS)
    MEL.layout_material_expressions(m)
    MEL.recompile_material(m)
    A.save_loaded_asset(m)
    mi_path = BD + '/Materials/MI_V_Backdrop'
    if not A.does_asset_exist(mi_path):
        mi = u.AssetToolsHelpers.get_asset_tools().create_asset('MI_V_Backdrop', BD + '/Materials', u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
    else:
        mi = u.load_asset(mi_path)
    MEL.set_material_instance_parent(mi, m); A.save_loaded_asset(mi)
    return m.get_path_name(), MEL.get_num_material_expressions(m)

def hills_material(assign=True, BD=BD, name='M_V_Hills', refine=None):
    """M_V_Hills for 'A01  Limestone valley': the meadow look of M_V_Field on the valley floor, and on the
    outer slopes (higher than ~12 m and beyond ~90 m from the centre) world-aligned moss, gravel and
    biplanar rock by slope, with no emissive lift. M_V_Field itself is left as it was."""
    path = BD + '/Materials/' + name
    if A.does_asset_exist(path):
        m = u.load_asset(path)
        MEL.delete_all_material_expressions(m)
    else:
        m = u.AssetToolsHelpers.get_asset_tools().create_asset(name, BD + '/Materials', u.Material, u.MaterialFactoryNew())
    m.set_editor_property('two_sided', True)
    g = G(m)
    wp = g.e(u.MaterialExpressionWorldPosition, -1600)
    top = g.mask(wp, 'rg')
    def uvs(src, name, size): return g.op(u.MaterialExpressionDivide, src, g.p(name, size, 'Hills'))
    xz = g.e(u.MaterialExpressionAppendVector, -1300); g.c(g.mask(wp, 'b'), xz, 'A'); g.c(g.mask(wp, 'r'), xz, 'B')
    yz = g.e(u.MaterialExpressionAppendVector, -1300); g.c(g.mask(wp, 'b'), yz, 'A'); g.c(g.mask(wp, 'g'), yz, 'B')
    gr = '/Game/Valley/Sourced/PolyHaven/AerialGrassRock/T_ValleyGrass_'
    gg = '/Game/Valley/Fab/IcelandicGroundGravel'; mo = '/Game/Valley/Fab/IcelandicMoss'
    rock_b = '/Game/Valley/Sourced/Fab/LayeredRockCliff/tjtmcg3g_tier_2/Textures/T_tjtmcg3g_2K_B'
    rock_n = '/Game/Valley/Sourced/Fab/LayeredRockCliff/tjtmcg3g_tier_2/Textures/T_tjtmcg3g_2K_N'
    # meadow, as M_V_Field but world-aligned: (c + .49 d) * 2.3 + .38, times vertex colour
    c1 = g.tex(gr + 'Diffuse', uvs(top, 'GrassTile', 444.)); d1 = g.tex(gr + 'Diffuse', uvs(top, 'GrassDetail', 73.))
    gn = g.tex(gr + 'nor_dx', uvs(top, 'GrassTile', 444.), 'normal')
    avg = g.op(u.MaterialExpressionAdd, c1, g.op(u.MaterialExpressionMultiply, d1, g.k(.49), 'RGB'), 'RGB')
    lush = g.op(u.MaterialExpressionAdd, g.op(u.MaterialExpressionMultiply, avg, g.k(2.3)), g.k(.38))
    vc = g.e(u.MaterialExpressionVertexColor, -1300)
    meadow = g.op(u.MaterialExpressionMultiply, lush, vc, '', 'RGB')
    meadow = g.op(u.MaterialExpressionMultiply, meadow, g.col('MeadowTint', (1,1,1), 'Season'))
    # outer-slope layers
    moss_c = g.tex(_find(mo, 'BaseColor'), uvs(top, 'MossTile', 900.)); moss_n = g.tex(_find(mo, 'Normal'), uvs(top, 'MossTile', 900.), 'normal')
    grv_c = g.tex(_find(gg, 'BaseColor'), uvs(top, 'GravelTile', 700.)); grv_n = g.tex(_find(gg, 'Normal'), uvs(top, 'GravelTile', 700.), 'normal')
    rx = uvs(xz, 'RockTile', 2400.); ry = uvs(yz, 'RockTile', 2400.)
    rx_c = g.tex(rock_b, rx); ry_c = g.tex(rock_b, ry); rx_n = g.tex(rock_n, rx, 'normal'); ry_n = g.tex(rock_n, ry, 'normal')
    vn = g.e(u.MaterialExpressionVertexNormalWS, -1600)
    ax = g.e(u.MaterialExpressionAbs, -1300); g.c(g.mask(vn, 'r'), ax)
    ay = g.e(u.MaterialExpressionAbs, -1300); g.c(g.mask(vn, 'g'), ay)
    wy = g.op(u.MaterialExpressionDivide, ay, g.op(u.MaterialExpressionAdd, g.op(u.MaterialExpressionAdd, ax, ay), g.k(.001)))
    rock_c = g.lerp(ry_c, rx_c, wy, 'RGB', 'RGB'); rock_n2 = g.lerp(ry_n, rx_n, wy, 'RGB', 'RGB')
    moss_t = g.op(u.MaterialExpressionMultiply, moss_c, g.col('MossTint', (.8, .95, .6), 'Hills'), 'RGB')
    grv_t = g.op(u.MaterialExpressionMultiply, grv_c, g.col('GravelTint', (.85, .8, .7), 'Hills'), 'RGB')
    rock_t = g.op(u.MaterialExpressionMultiply, rock_c, g.col('RockTint', (.62, .64, .6), 'Hills'))
    sat = lambda a: self_sat(g, a)
    # macro breakup: the grass albedo sampled at 60 m
    brk = g.mask(g.tex(gr + 'Diffuse', uvs(top, 'BreakupTile', 6000.)), 'g')
    brk = sat(g.op(u.MaterialExpressionMultiply, g.op(u.MaterialExpressionSubtract, brk, g.k(.25)), g.k(3.)))
    nz = g.mask(vn, 'b')
    steep = sat(g.op(u.MaterialExpressionMultiply, g.op(u.MaterialExpressionSubtract, g.p('RockSlope', .6, 'Hills'), nz), g.k(6.)))
    # outer: height above the floor x distance from the centre
    hz = sat(g.op(u.MaterialExpressionDivide, g.op(u.MaterialExpressionSubtract, g.mask(wp, 'b'), g.p('OuterZ', 1200., 'Hills')), g.k(1800.)))
    rl = g.e(u.MaterialExpressionLength, -1300); g.c(top, rl)
    rr = sat(g.op(u.MaterialExpressionDivide, g.op(u.MaterialExpressionSubtract, rl, g.p('OuterR', 9000., 'Hills')), g.k(4000.)))
    outer = g.op(u.MaterialExpressionMultiply, hz, rr)
    slope_c = g.lerp(moss_t, grv_t, g.op(u.MaterialExpressionMultiply, brk, g.k(.45)))
    slope_n = g.lerp(moss_n, grv_n, g.op(u.MaterialExpressionMultiply, brk, g.k(.45)), 'RGB', 'RGB')
    slope_c = g.lerp(slope_c, rock_t, steep); slope_n = g.lerp(slope_n, rock_n2, steep)
    # the meadow keeps a share of the vertex colour on the slopes so the hills stay tied to the valley palette
    mixed = g.lerp(slope_c, g.op(u.MaterialExpressionMultiply, slope_c, g.op(u.MaterialExpressionMultiply, vc, g.k(1.6), 'RGB')), g.p('VertexTieIn', .5, 'Hills'))
    col = g.lerp(meadow, mixed, outer)
    if refine:
        col=refine.valley(g,top,col,moss_t,grv_t,rock_t,steep,outer,nz)
    frost = g.op(u.MaterialExpressionMultiply,g.p('Frost',0.,'Season'),g.op(u.MaterialExpressionMultiply,nz,outer))
    col = g.lerp(col,g.col('Rime',(.62,.73,.80),'Season'),frost)
    nrm = g.lerp(gn, slope_n, outer, 'RGB')
    emis = g.op(u.MaterialExpressionMultiply, col, g.lerp(g.p('MeadowLift', .36),g.p('HillsLift', 0.),outer))
    MEL.connect_material_property(col, '', u.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(emis, '', u.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(nrm, '', u.MaterialProperty.MP_NORMAL)
    MEL.connect_material_property(g.lerp(g.k(.92), g.k(.86), outer), '', u.MaterialProperty.MP_ROUGHNESS)
    MEL.layout_material_expressions(m); MEL.recompile_material(m); A.save_loaded_asset(m)
    if assign:
        a = next(x for x in S.get_all_level_actors() if x.get_actor_label() == 'A01  Limestone valley')
        a.get_component_by_class(u.DynamicMeshComponent).set_material(0, m)
    return m.get_path_name()

def self_sat(g, a):
    n = g.e(u.MaterialExpressionSaturate, -300); g.c(a, n); return n

def tiles(a=0, b=64, BD=BD, GAEA=GAEA):
    """Imports GLB tiles [a,b) to /Game/Valley/Backdrop/Tiles with Nanite, no collision, MI_V_Backdrop."""
    man = json.loads((GAEA / 'tiles.json').read_text())[a:b]
    mi = u.load_asset(BD + '/Materials/MI_V_Backdrop')
    sme = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    done = []
    for t in man:
        paths = _import([GAEA / 'Tiles' / (t['name'] + '.glb')], BD + '/Tiles')
        mesh = next(u.load_asset(p) for p in paths if isinstance(u.load_asset(p), u.StaticMesh))
        mesh.set_material(0, mi)
        ns = mesh.get_editor_property('nanite_settings'); ns.set_editor_property('enabled', True)
        sme.set_nanite_settings(mesh, ns, True)
        sme.remove_collisions(mesh)
        A.save_loaded_asset(mesh)
        for p in paths:
            if 'Materials' in p and A.does_asset_exist(p.split('.')[0]): A.delete_asset(p.split('.')[0])
        done.append(mesh.get_path_name())
    return len(done)

def arch():
    """Imports SourceArt/Valley/Gaea/Out/Arch/BD_SeaArch.glb (compose.arch) and places it with MI_V_Arch (ForceRock 1)."""
    meta = json.loads((GAEA / 'Arch' / 'arch.json').read_text())
    paths = _import([GAEA / 'Arch' / 'BD_SeaArch.glb'], BD + '/Arch')
    mesh = next(u.load_asset(p) for p in paths if isinstance(u.load_asset(p), u.StaticMesh))
    for p in paths:
        if 'Materials' in p and A.does_asset_exist(p.split('.')[0]): A.delete_asset(p.split('.')[0])
    mi_path = BD + '/Materials/MI_V_Arch'
    mi = u.load_asset(mi_path) if A.does_asset_exist(mi_path) else u.AssetToolsHelpers.get_asset_tools().create_asset(
        'MI_V_Arch', BD + '/Materials', u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, u.load_asset(BD + '/Materials/M_V_Backdrop'))
    MEL.set_material_instance_scalar_parameter_value(mi, 'ForceRock', 1.)
    MEL.set_material_instance_scalar_parameter_value(mi, 'RockTile', 3000.)
    A.save_loaded_asset(mi)
    mesh.set_material(0, mi)
    sme = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    ns = mesh.get_editor_property('nanite_settings'); ns.set_editor_property('enabled', True); sme.set_nanite_settings(mesh, ns, True)
    sme.remove_collisions(mesh); A.save_loaded_asset(mesh)
    for x in S.get_all_level_actors():
        if x.get_actor_label() == 'BD_SeaArch': S.destroy_actor(x)
    a = S.spawn_actor_from_object(mesh, u.Vector(meta['cx'] * 100, -meta['cy'] * 100, meta['cz'] * 100))
    a.set_actor_label('BD_SeaArch'); a.set_folder_path('Valley/Backdrop')
    a.get_component_by_class(u.StaticMeshComponent).set_collision_profile_name('NoCollision')
    return mesh.get_path_name()

def place():
    """Places the tiles in the Outliner folder Valley/Backdrop (replaces earlier placements)."""
    for x in S.get_all_level_actors():
        if x.get_actor_label().startswith('BD_') or x.get_actor_label() == 'TEST_tile': S.destroy_actor(x)
    n = 0
    for t in json.loads((GAEA / 'tiles.json').read_text()):
        mesh = u.load_asset(f"{BD}/Tiles/{t['name']}/StaticMeshes/{t['name']}")
        a = S.spawn_actor_from_object(mesh, u.Vector(t['cx'] * 100, -t['cy'] * 100, 0))
        a.set_actor_label(t['name']); a.set_folder_path('Valley/Backdrop')
        c = a.get_component_by_class(u.StaticMeshComponent)
        c.set_collision_profile_name('NoCollision'); c.set_editor_property('cast_shadow', True)
        c.set_mobility(u.ComponentMobility.STATIC)
        n += 1
    return n

def retire_first_pass(hide=True):
    """Hides the first-pass procedural peaks and islands (A03, A04); they stay in the level, hidden."""
    out = []
    for x in S.get_all_level_actors():
        if x.get_actor_label() in ('A03  Serrated watershed', 'A04  The outer islands'):
            x.set_is_temporarily_hidden_in_editor(hide); x.set_actor_hidden_in_game(hide)
            x.set_editor_property('hidden', hide) if hasattr(x, 'hidden') else None
            out.append(x.get_actor_label())
    return out

# ---------- review shots ----------
REVIEW = ['Arrival', 'Plan', 'Estate', 'Piazza', 'Bay', 'Mill', 'WideNorth', 'WideSE', 'TerraceNorth']
def wide_cams():
    """Adds two backdrop review cameras (plan metres): north toward the Split Crown, south-east toward the sea stack."""
    import valley
    have = {a.get_actor_label() for a in S.get_all_level_actors()}
    made = []
    for label, eye, at, fov in [('WideNorth', (25, -150, 28), (110, 2000, 620), 68),
                                ('WideSE', (-120, 70, 55), (860, -560, 60), 70),
                                ('TerraceNorth', (7.8, 6.8, 1.76), (110, 2000, 480), 78)]:   # eye level in the piazza
        if 'CAM_V_' + label not in have:
            valley.cam(label, eye, at, fov); made.append(label)
    return made

async def shots(prefix, labels=None, w=1600):
    """Renders the review cameras to Saved/Shots/Pass2/<prefix>_<label>.png and returns the paths."""
    import valley, shutil
    dest = ROOT / 'Saved' / 'Shots' / 'Pass2'; dest.mkdir(parents=True, exist_ok=True)
    out = []
    for label in labels or REVIEW:
        p = pathlib.Path(await valley.render(label, w))
        q = dest / f'{prefix}_{label}.png'
        shutil.move(str(p), str(q)); out.append(str(q))
    return out

# ---------- sky, clouds, moon (pass 2) ----------
MOON_DIR = (-35., 18.)          # yaw (UE degrees), elevation above horizon
SKY = {   # per lighting preset: atmosphere, height fog (thin, falls off fast so peaks punch through), clouds, moon
    'Morning': dict(lum=(2.6, 3.2, 3.9), mie=.0028, ap=5., fog=.004, falloff=.09, fog_col=(.09, .19, .25), dir_col=(.6, .4, .22),
                    cover=.2, dens=.015, cloud_tint=(1., .97, .93), moon=.22),
    'Sunset': dict(lum=(4.6, 2.6, 2.9), mie=.0045, ap=4.5, fog=.005, falloff=.09, fog_col=(.12, .07, .13), dir_col=(1.2, .55, .22),
                   cover=.22, dens=.015, cloud_tint=(1., .78, .7), moon=.55),
    'BlueHour': dict(lum=(3.4, 3.4, 5.4), mie=.003, ap=4., fog=.005, falloff=.09, fog_col=(.012, .028, .06), dir_col=(.05, .08, .2),
                     cover=.12, dens=.012, cloud_tint=(.6, .66, .85), moon=1.),
}
def _one(cls, label, folder='Valley/Sky'):
    a = next((x for x in S.get_all_level_actors() if x.get_actor_label() == label), None)
    if not a:
        a = S.spawn_actor_from_class(cls, u.Vector(0, 0, 0)); a.set_actor_label(label); a.set_folder_path(folder)
    return a

def moon_material():
    path = BD + '/Materials/M_V_Moon'
    if A.does_asset_exist(path): return u.load_asset(path)
    m = u.AssetToolsHelpers.get_asset_tools().create_asset('M_V_Moon', BD + '/Materials', u.Material, u.MaterialFactoryNew())
    m.set_editor_property('blend_mode', u.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property('two_sided', True)
    g = G(m)
    uv = g.e(u.MaterialExpressionTextureCoordinate, -1300)
    cen = g.op(u.MaterialExpressionSubtract, uv, g.e(u.MaterialExpressionConstant2Vector, -1600, r=.5, g=.5))
    dist = g.e(u.MaterialExpressionLength, -900); g.c(cen, dist)
    disc = g.e(u.MaterialExpressionSmoothStep, -600); g.c(g.k(.5), disc, 'Min'); g.c(g.k(.47), disc, 'Max'); g.c(dist, disc, 'Value')
    # maria: two soft noise blobs from the engine's noise node
    n = g.e(u.MaterialExpressionNoise, -600, scale=6., levels=4, output_min=.55, output_max=1.)
    shade = g.op(u.MaterialExpressionMultiply, disc, n)
    col = g.op(u.MaterialExpressionMultiply, shade, g.col('MoonColor', (.85, .9, 1.)))
    out = g.op(u.MaterialExpressionMultiply, col, g.p('MoonIntensity', .25))
    MEL.connect_material_property(out, '', u.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.layout_material_expressions(m); MEL.recompile_material(m); A.save_loaded_asset(m)
    return m

def moon():
    import math
    a = _one(u.StaticMeshActor, 'Pale moon')
    c = a.get_component_by_class(u.StaticMeshComponent)
    c.set_static_mesh(u.load_asset('/Engine/BasicShapes/Plane'))
    c.set_mobility(u.ComponentMobility.MOVABLE)
    mi_path = BD + '/Materials/MI_V_Moon'
    mi = u.load_asset(mi_path) if A.does_asset_exist(mi_path) else u.AssetToolsHelpers.get_asset_tools().create_asset(
        'MI_V_Moon', BD + '/Materials', u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, moon_material()); A.save_loaded_asset(mi)
    c.set_material(0, mi); c.set_collision_profile_name('NoCollision'); c.set_editor_property('cast_shadow', False)
    yaw, el = MOON_DIR; D = 9_000_000.   # 90 km
    d = u.Vector(math.cos(math.radians(el)) * math.cos(math.radians(yaw)), math.cos(math.radians(el)) * math.sin(math.radians(yaw)), math.sin(math.radians(el)))
    a.set_actor_location(d * D, False, True)
    rot = u.MathLibrary.make_rot_from_z(-d)          # plane faces the valley
    a.set_actor_rotation(rot, True)
    s = 2 * D * math.tan(math.radians(4.2)) / 100     # ~8.4 degree disc, exaggerated like a NMS moon
    a.set_actor_scale3d(u.Vector(s, s, 1))
    return mi

def cloud_mi():
    path = BD + '/Materials/MI_V_Clouds'
    if A.does_asset_exist(path): return u.load_asset(path)
    mi = u.AssetToolsHelpers.get_asset_tools().create_asset('MI_V_Clouds', BD + '/Materials', u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, u.load_asset('/Engine/EngineSky/VolumetricClouds/m_SimpleVolumetricCloud_Inst'))
    A.save_loaded_asset(mi); return mi

def clouds(cover=.2, dens=.015):
    """'Peak clouds': a low volumetric layer from 0.7 to 1.9 km, between the peaks rather than above them."""
    a = _one(u.VolumetricCloud, 'Peak clouds')
    c = a.get_component_by_class(u.VolumetricCloudComponent)
    mi = cloud_mi()
    MEL.set_material_instance_scalar_parameter_value(mi, 'Cloud_GlobalCoverage', cover)
    MEL.set_material_instance_scalar_parameter_value(mi, 'Cloud_GlobalDensity', dens)
    MEL.set_material_instance_scalar_parameter_value(mi, 'Layout_CloudGlobalScale', 140.)
    A.save_loaded_asset(mi)
    c.set_material(mi)
    c.set_layer_bottom_altitude(.7); c.set_layer_height(1.2)
    for k, v in (('view_sample_count_scale', .9), ('reflection_view_sample_count_scale_value', .25), ('shadow_view_sample_count_scale', .5),
                 ('shadow_tracing_distance', 8.), ('stop_tracing_transmittance_threshold', .01)):
        try: c.set_editor_property(k, v)
        except Exception: pass
    return c

def sky_pass(preset='Morning'):
    """Pass-2 atmosphere on top of valley.lighting_preset: aerial perspective gives the depth (warm near, blue-teal far),
    the height fog is a thin coastal layer that falls off within ~30 m, clouds sit between the peaks."""
    import valley
    p = SKY[preset]
    sky = valley.find('Valley air').get_component_by_class(u.SkyAtmosphereComponent)
    valley.prop(sky, sky_luminance_factor=u.LinearColor(*p['lum'], 1), mie_scattering_scale=p['mie'],
                aerial_pespective_view_distance_scale=p['ap'], height_fog_contribution=.35, multi_scattering_factor=1.)
    f = valley.find('Coastal haze').get_component_by_class(u.ExponentialHeightFogComponent)
    f.set_fog_density(p['fog']); f.set_fog_height_falloff(p['falloff'])
    valley.prop(f, fog_inscattering_luminance=u.LinearColor(*p['fog_col'], 1), start_distance=6000.,
                directional_inscattering_luminance=u.LinearColor(*p['dir_col'], 1), directional_inscattering_exponent=6.,
                directional_inscattering_start_distance=8000., fog_max_opacity=.85)
    clouds(p['cover'], p['dens'])
    mi = moon()
    MEL.set_material_instance_scalar_parameter_value(mi, 'MoonIntensity', p['moon'])
    valley.find('Sea bounce').get_component_by_class(u.SkyLightComponent).recapture_sky()
    return preset

def preset(name):
    """valley.lighting_preset plus the pass-2 sky: use this instead of lighting_preset in L_Valley."""
    import valley
    valley.lighting_preset(name); return sky_pass(name)

def cypress(lift=1.3):
    """Valley-only override for the cypress ISMs: lifted vertex colour + foliage SSS so they stop reading as black spikes.
    The Farm Env meshes and FarmValley keep their own material."""
    path = BD + '/Materials/M_V_Cypress'
    if A.does_asset_exist(path): A.delete_asset(path)
    m = u.AssetToolsHelpers.get_asset_tools().create_asset('M_V_Cypress', BD + '/Materials', u.Material, u.MaterialFactoryNew())
    m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    m.set_editor_property('used_with_instanced_static_meshes', True)
    g = G(m)
    vc = g.e(u.MaterialExpressionVertexColor, -1300)
    base = g.op(u.MaterialExpressionMultiply, vc, g.p('Lift', lift, 'Cypress'), 'RGB')
    base = g.op(u.MaterialExpressionMultiply, base, g.col('Tint', (.86, .93, .78), 'Cypress'))
    sss = g.op(u.MaterialExpressionMultiply, base, g.col('Subsurface', (.35, .5, .2), 'Cypress'))
    MEL.connect_material_property(base, '', u.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(sss, '', u.MaterialProperty.MP_SUBSURFACE_COLOR)
    MEL.connect_material_property(g.p('Roughness', .82, 'Cypress'), '', u.MaterialProperty.MP_ROUGHNESS)
    MEL.layout_material_expressions(m); MEL.recompile_material(m); A.save_loaded_asset(m)
    n = 0
    for a in S.get_all_level_actors():
        if a.get_actor_label().startswith('V_Cypress'):
            for c in a.get_components_by_class(u.InstancedStaticMeshComponent):
                for i in range(c.get_num_materials()): c.set_material(i, m)
                n += 1
    return n
