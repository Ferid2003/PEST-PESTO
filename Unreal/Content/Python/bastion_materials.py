"""Materials for the Bastion kit: M_BA_Master with MI_BA_Stone, Trim, Slate, Iron, plus Blight and Glow.

Re-runnable. Stop Play first, then: import bastion_materials; bastion_materials.build()
Textures: Poly Haven, CC0, 2K, in SourceArt/Combat/Bastion/Textures
  https://polyhaven.com/a/rock_boulder_dry   https://polyhaven.com/a/rock_surface   https://polyhaven.com/a/rusty_metal_04
Every kit stone is modelled on its own, so the textures are plain rock without painted joints.
Vertex colour: R random per stone, G edge exposure (0 in joints), B closeness to the ground.
"""
import unreal

ROOT = "/Game/Combat/Art/Bastion/Materials"
TEX = ROOT + "/Textures"
SRC = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "SourceArt/Combat/Bastion/Textures"
SETS = ("rock_boulder_dry", "rock_surface", "rusty_metal_04")
# name: (texture set, scalars, vectors)
INSTANCES = {
    "Stone": ("rock_boulder_dry", dict(Tiling=1.0, TintVar=0.48, RoughMul=1.3, Metallic=0.0, Moss=0.8, NormalFlat=0.0, JointDark=0.26, EdgeWear=0.2, PaleLow=0.45),
              dict(Tint=(0.50, 0.44, 0.40, 1))),
    "Vault": ("rock_boulder_dry", dict(Tiling=1.0, TintVar=0.48, RoughMul=1.5, Metallic=0.0, Moss=0.0, NormalFlat=0.0, JointDark=0.32, EdgeWear=0.0),
              dict(Tint=(0.50, 0.44, 0.40, 1))),
    "Trim": ("rock_surface", dict(Tiling=1.6, TintVar=0.34, RoughMul=1.2, Metallic=0.0, Moss=0.55, NormalFlat=0.0, JointDark=0.12, EdgeWear=0.45, Chisel=0.22, Contrast=1.7),
             dict(Tint=(0.92, 0.86, 0.82, 1))),
    "Slate": ("rock_surface", dict(Tiling=1.6, TintVar=0.4, RoughMul=0.8, Metallic=0.0, Moss=0.3, NormalFlat=0.0, JointDark=0.3),
              dict(Tint=(0.32, 0.36, 0.46, 1))),
    "Iron": ("rusty_metal_04", dict(Tiling=1.5, TintVar=0.2, RoughMul=0.95, Metallic=0.65, Moss=0.0, NormalFlat=0.0, JointDark=0.5),
             dict(Tint=(0.42, 0.38, 0.38, 1))),
}
NOISE_HLSL = """struct Fn {
 float h(float3 p) { return frac(sin(dot(p, float3(127.1, 311.7, 74.7))) * 43758.5453); }
 float n(float3 p) { float3 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f);
  return lerp(lerp(lerp(h(i), h(i + float3(1,0,0)), f.x), lerp(h(i + float3(0,1,0)), h(i + float3(1,1,0)), f.x), f.y),
   lerp(lerp(h(i + float3(0,0,1)), h(i + float3(1,0,1)), f.x), lerp(h(i + float3(0,1,1)), h(i + float3(1,1,1)), f.x), f.y), f.z); }
} F;
"""
MEL, EAL = unreal.MaterialEditingLibrary, unreal.EditorAssetLibrary
MP = unreal.MaterialProperty


def import_textures():
    tasks = []
    for s in SETS:
        for kind in ("diff", "nor_dx", "arm"):
            t = unreal.AssetImportTask()
            t.filename, t.destination_path, t.destination_name = f"{SRC}/{s}_{kind}_2k.jpg", TEX, f"T_BA_{s}_{kind}"
            t.automated = t.replace_existing = True
            t.save = False
            t.factory = unreal.TextureFactory()   # the newer importer writes this PC's full folder path into the asset
            tasks.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    for s in SETS:
        for kind in ("diff", "nor_dx", "arm"):
            tex = unreal.load_asset(f"{TEX}/T_BA_{s}_{kind}")
            tex.set_editor_property("srgb", kind == "diff")
            tex.set_editor_property("compression_settings", {
                "diff": unreal.TextureCompressionSettings.TC_DEFAULT, "nor_dx": unreal.TextureCompressionSettings.TC_NORMALMAP,
                "arm": unreal.TextureCompressionSettings.TC_MASKS}[kind])
            EAL.save_loaded_asset(tex, only_if_is_dirty=False)


def _material(name):
    path = f"{ROOT}/{name}"
    mat = unreal.load_asset(path) if EAL.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name, ROOT, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(mat)
    mat.set_editor_property("used_with_nanite", True)
    return mat


class Graph:
    def __init__(self, mat):
        self.mat, self.y = mat, 0

    def node(self, cls, **props):
        self.y += 90
        n = MEL.create_material_expression(self.mat, getattr(unreal, "MaterialExpression" + cls), -300 - (self.y % 1200), self.y // 3)
        for k, v in props.items():
            n.set_editor_property(k, v)
        return n

    def link(self, src, dst, pin=""):
        a, out = src if isinstance(src, tuple) else (src, "")
        if not MEL.connect_material_expressions(a, out, dst, pin):
            raise RuntimeError(f"{self.mat.get_name()}: {a.get_name()}.{out} -> {dst.get_name()}.{pin}")

    def op(self, cls, a, b=None, **props):
        n = self.node(cls, **props)
        for pin, v in (("A", a), ("B", b)):
            if isinstance(v, (int, float)):
                n.set_editor_property("const_" + pin.lower(), float(v))
            elif v is not None:
                self.link(v, n, pin)
        return n

    def mul(self, a, b): return self.op("Multiply", a, b)
    def add(self, a, b): return self.op("Add", a, b)

    def lerp(self, a, b, t):
        n = self.op("LinearInterpolate", a, b)
        self.link(t, n, "Alpha")
        return n

    def one(self, cls, v, **props):
        n = self.node(cls, **props)
        self.link(v, n)
        return n

    def switch(self, name, on, off):
        n = self.node("StaticSwitchParameter", parameter_name=name, default_value=False)
        self.link(on, n, "True")
        self.link(off, n, "False")
        return n

    def custom(self, code, kind, **inputs):
        n = self.node("Custom", code=code, output_type=getattr(unreal.CustomMaterialOutputType, kind))
        pins = []
        for name in inputs:
            pin = unreal.CustomInput()
            pin.set_editor_property("input_name", name)
            pins.append(pin)
        n.set_editor_property("inputs", pins)
        for name, src in inputs.items():
            self.link(src, n, name)
        return n

    def scalar(self, name, v): return self.node("ScalarParameter", parameter_name=name, default_value=v)
    def vector(self, name, v): return self.node("VectorParameter", parameter_name=name, default_value=unreal.LinearColor(*v))

    def tex(self, name, asset, uv, kind):
        st = unreal.MaterialSamplerType
        n = self.node("TextureSampleParameter2D", parameter_name=name, texture=unreal.load_asset(f"{TEX}/{asset}"),
                      sampler_type={"diff": st.SAMPLERTYPE_COLOR, "nor_dx": st.SAMPLERTYPE_NORMAL, "arm": st.SAMPLERTYPE_MASKS}[kind])
        self.link(uv, n, "UVs")
        return n

    def out(self, src, prop):
        a, pin = src if isinstance(src, tuple) else (src, "")
        if not MEL.connect_material_property(a, pin, prop):
            raise RuntimeError(f"{self.mat.get_name()}: output {prop}")


def _stone_uv(g, vc):
    """World scale UVs, shifted per stone so neighbours never show the same patch of rock."""
    shift = g.op("AppendVector", g.mul((vc, "R"), 7.31), g.mul((vc, "R"), 3.17))
    near = g.add(g.mul(g.node("TextureCoordinate"), g.scalar("Tiling", 1.0)), shift)
    # the cliffs and the far fortress: one tile covers 24 m, so the rock never repeats in small squares
    return g.custom("""
if (max(abs(O.x), abs(O.y)) < 10000) return UV;
float3 a = abs(N); return (a.z > max(a.x, a.y) ? P.xy : (a.x > a.y ? P.yz : P.xz)) / 2400.0;""", "CMOT_FLOAT2", UV=near,
                    P=g.node("WorldPosition"), N=g.node("VertexNormalWS"), O=g.node("ObjectPositionWS"))


def _world_uv(g):
    """World projection along the main axis of the surface, for curved vaults where mesh UVs stretch. 1 tile = 2 m."""
    return g.custom("float3 a = abs(N); float2 uv = a.z > max(a.x, a.y) ? P.xy : (a.x > a.y ? P.yz : P.xz); return uv / 200.0;",
                    "CMOT_FLOAT2", P=g.node("WorldPosition"), N=g.node("VertexNormalWS"))


def master():
    mat = _material("M_BA_Master")
    g = Graph(mat)
    vc = g.node("VertexColor")
    uv = g.switch("WorldUV", _world_uv(g), _stone_uv(g, vc))
    s = SETS[0]
    base, nor, arm = (g.tex(n, f"T_BA_{s}_{k}", uv, k) for n, k in (("Base", "diff"), ("Normal", "nor_dx"), ("ARM", "arm")))
    var = g.scalar("TintVar", 0.3)
    centred = g.op("Subtract", (vc, "R"), 0.5)
    tint = g.add(g.mul(g.mul(centred, 2.0), var), g.node("Constant", r=1.0))
    joint = g.lerp(g.scalar("JointDark", 0.3), 1.0, (vc, "G"))
    rock = g.custom("float l = max(dot(C, float3(0.3, 0.59, 0.11)), 0.001); return C * pow(l / 0.2, K - 1);", "CMOT_FLOAT3", C=(base, "RGB"), K=g.scalar("Contrast", 1.0))
    colour = g.mul(g.mul(g.mul(rock, g.vector("Tint", (0.5, 0.45, 0.4, 1))), tint), joint)
    pos, up = g.node("WorldPosition"), g.one("Saturate", g.one("ComponentMask", g.node("VertexNormalWS"), r=False, g=False, b=True))
    # x: broad dirt, y: damp hollows. Two sizes of smooth noise in world space, so nothing repeats with the kit
    macro = g.custom(NOISE_HLSL + "return float2(F.n(P / 520.0) * 0.6 + F.n(P / 170.0) * 0.4, F.n(P / 760.0 + 31.7) * 0.7 + F.n(P / 210.0 + 9.1) * 0.3);",
                     "CMOT_FLOAT2", P=pos)
    dirt, damp = (g.one("ComponentMask", macro, r=i == 0, g=i == 1, b=False) for i in (0, 1))
    wet = g.mul(g.mul(g.one("Saturate", g.mul(g.op("Subtract", damp, 0.56), 6.0)), up), g.mul((vc, "B"), 0.8))
    # chipped edges show paler rock; the lower 3 m of the walls stay pale so that dark enemies stand out
    chip = g.mul(g.one("Saturate", g.mul(g.op("Subtract", g.add((vc, "G"), g.mul((base, "G"), 0.5)), 1.05), 3.0)), g.scalar("EdgeWear", 0.2))
    pale = g.custom("return 1 + K * saturate(1 - abs(N.z) * 2) * saturate((380 - P.z) / 160);", "CMOT_FLOAT1", P=pos, N=g.node("VertexNormalWS"),
                    K=g.scalar("PaleLow", 0.0))     # wall stone only: on steps it would make fronts and treads the same grey
    shade = g.mul(g.mul(g.lerp(0.62, 1.3, dirt), g.lerp(1.0, 0.5, wet)), g.mul(pale, g.add(chip, 1.0)))
    calm = g.custom("return max(abs(O.x), abs(O.y)) < 10000 ? C : C * 0.45;", "CMOT_FLOAT3", C=g.mul(colour, shade), O=g.node("ObjectPositionWS"))
    colour = calm
    # moss: only in joints, at the foot of walls and in damp spots, never as a carpet on the walked stone
    where = g.custom("return saturate((0.5 - E) * 2.2) + saturate((D - 0.6) * 5) * 0.9 + saturate(1 - U * 3) * saturate((B - 0.72) * 3) * 0.8;",
                     "CMOT_FLOAT1", E=(vc, "G"), D=damp, U=up, B=(vc, "B"))
    patch = g.one("Saturate", g.mul(g.mul(g.op("Subtract", g.add(g.mul(where, 0.75), (base, "G")), 0.78), 2.4), (vc, "B")))
    moss = g.mul(patch, g.scalar("Moss", 0.8))
    mossy = g.mul((base, "RGB"), g.vector("MossColor", (0.17, 0.21, 0.07, 1)))
    g.out(g.lerp(colour, mossy, moss), MP.MP_BASE_COLOR)
    rough = g.add(g.mul((arm, "G"), g.scalar("RoughMul", 1.0)), g.mul(centred, 0.16))
    g.out(g.one("Saturate", g.lerp(g.lerp(rough, 0.55, wet), 0.95, moss)), MP.MP_ROUGHNESS)
    far = g.custom("return step(10000, max(abs(O.x), abs(O.y)));", "CMOT_FLOAT1", O=g.node("ObjectPositionWS"))
    g.out(g.lerp(0.13, 0.0, far), MP.MP_SPECULAR)     # no white glints on chamfers, wet floor or the far cliffs
    g.out(g.mul(g.scalar("Metallic", 0.0), (arm, "B")), MP.MP_METALLIC)
    g.out(g.mul((arm, "R"), g.lerp(0.45, 1.0, (vc, "G"))), MP.MP_AMBIENT_OCCLUSION)
    flat = g.node("Constant3Vector", constant=unreal.LinearColor(0, 0, 1, 1))
    mesh_n = g.lerp((nor, "RGB"), flat, g.scalar("NormalFlat", 0.0))
    # slanted chisel strokes, uneven in length and depth
    chisel = g.custom(NOISE_HLSL + """
float2 u = float2(UV.x * 0.8 + UV.y * 0.6, UV.y * 0.8 - UV.x * 0.6);
float row = floor(u.y * 61), h = frac(sin(row * 12.99) * 43758.5);
float on = smoothstep(0.48, 0.72, F.n(float3(u.x * 13 + h * 40, row * 0.71, 1)));
float t = frac(u.y * 61) - 0.5;
return normalize(float3(T.xy + float2(0.6, 0.8) * t * on * S * 1.6, T.z));""", "CMOT_FLOAT3", UV=uv, T=mesh_n, S=g.scalar("Chisel", 0.0))
    # vaults: rebuild the normal from the world projection, their stretched mesh UVs smear it into shiny streaks
    world_n = g.custom("""
float3 a = abs(N); float2 t = T.xy;
float3 d = a.z > max(a.x, a.y) ? float3(t, 0) : (a.x > a.y ? float3(0, t) : float3(t.x, 0, t.y));
return normalize(N + d);""", "CMOT_FLOAT3", N=g.node("VertexNormalWS"), T=(nor, "RGB"))
    turn = g.node("Transform", transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD,
                  transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_TANGENT)
    g.link(world_n, turn)
    g.out(g.switch("WorldUV", turn, chisel), MP.MP_NORMAL)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat, only_if_is_dirty=False)
    return mat


def blight():
    """Crystal: dark core, bright rim, and cloudy veins that drift slowly inside."""
    mat = _material("M_BA_Blight")
    g = Graph(mat)
    vc = g.node("VertexColor")
    uv = g.mul(g.node("TextureCoordinate"), 0.8)
    pan = g.node("Panner", speed_x=0.012, speed_y=0.02)
    g.link(uv, pan, "Coordinate")
    veins = g.one("Saturate", g.mul(g.op("Subtract", (g.tex("Veins", "T_BA_rock_boulder_dry_diff", pan, "diff"), "G"), 0.30), 3.2))
    rim = g.node("Fresnel", exponent=3.2, base_reflect_fraction=0.02)
    deep, bright = g.vector("Deep", (0.004, 0.045, 0.012, 1)), g.vector("Bright", (0.13, 1.0, 0.16, 1))
    # dark core, lit edges, cloudy veins inside
    # the tip (vertex G) and thin cracks glow, the core stays dark
    lit = g.custom("return saturate(R * 0.35 + pow(saturate((G - 0.42) * 1.9), 2.2) * (0.45 + V * 0.6) + smoothstep(0.55, 0.95, 1 - abs(V - 0.5) * 6) * 0.5);",
                   "CMOT_FLOAT1", R=rim, G=(vc, "G"), V=veins)
    # flat strips are engraved runes (ring round the altar): each one flickers in its own rhythm, vertex R tells them apart
    rune = g.custom("""
float flat = step(0.9, N.z) * step(abs(G - 0.4), 0.06);
return lerp(1.0, 0.25 + 0.75 * smoothstep(0.2, 0.9, 0.5 + 0.5 * sin(T * (0.7 + R * 1.9) + R * 40.0)), flat);""", "CMOT_FLOAT1",
                    N=g.node("VertexNormalWS"), G=(vc, "G"), R=(vc, "R"), T=g.node("Time"))
    body = g.mul(g.lerp(deep, bright, lit), rune)
    # every crystal and every cluster has its own strength, a few are almost dead
    cluster = g.custom("return frac(sin(dot(P.xy, float2(0.0129, 0.0782))) * 4375.85);", "CMOT_FLOAT1", P=g.node("ObjectPositionWS"))
    strength = g.mul(g.lerp(0.22, 1.25, (vc, "R")), g.lerp(0.45, 1.1, cluster))
    pulse = g.add(g.mul(g.one("Sine", g.add(g.mul(g.node("Time"), 0.18), (vc, "R"))), 0.12), 0.95)
    g.out(g.mul(g.mul(g.mul(body, strength), g.scalar("Power", 3.4)), pulse), MP.MP_EMISSIVE_COLOR)
    g.out(g.mul(body, 0.35), MP.MP_BASE_COLOR)
    g.out(g.node("Constant", r=0.16), MP.MP_ROUGHNESS)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat, only_if_is_dirty=False)
    return mat


def glow():
    """Stained glass lit from behind: irregular amber and red panes in dark lead, uneven like fire."""
    mat = _material("M_BA_Glow")
    g = Graph(mat)
    uv = g.node("TextureCoordinate")
    pane = g.custom("""
float2 p = UV * S, c = floor(p), f = frac(p); float d1 = 9, d2 = 9, id = 0;
for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
    float2 o = float2(x, y), k = c + o;
    float2 r = frac(sin(float2(dot(k, float2(127.1, 311.7)), dot(k, float2(269.5, 183.3)))) * 43758.5453);
    float d = length(o + 0.15 + 0.7 * r - f);
    if (d < d1) { d2 = d1; d1 = d; id = frac(r.x * 17.3 + r.y * 5.1); } else if (d < d2) d2 = d;
}
float e = d2 - d1;
return float2(id, smoothstep(0.02, 0.10, e) * (0.45 + 0.55 * smoothstep(0.05, 0.55, e)));""", "CMOT_FLOAT2", UV=uv, S=g.scalar("Panes", 6.0))
    ident, lead = g.one("ComponentMask", pane, r=True, g=False, b=False), g.one("ComponentMask", pane, r=False, g=True, b=False)
    pan = g.node("Panner", speed_x=0.012, speed_y=0.03)
    g.link(g.mul(uv, 0.3), pan, "Coordinate")
    fire = g.add(g.mul((g.tex("Fire", "T_BA_rock_boulder_dry_diff", pan, "diff"), "R"), 1.3), 0.25)
    colour = g.lerp(g.vector("Red", (0.55, 0.018, 0.012, 1)), g.vector("Amber", (0.95, 0.30, 0.045, 1)), ident)
    g.out(g.mul(g.mul(g.mul(colour, fire), g.add(g.mul(lead, 0.98), 0.02)), g.scalar("Power", 1.5)), MP.MP_EMISSIVE_COLOR)
    g.out(g.node("Constant", r=0.8), MP.MP_ROUGHNESS)      # smoother glass mirrors the sky and turns pink
    g.out(g.node("Constant", r=0.08), MP.MP_SPECULAR)
    g.out(g.mul(colour, 0.05), MP.MP_BASE_COLOR)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat, only_if_is_dirty=False)
    return mat


def _instance(name, parent):
    path = f"{ROOT}/{name}"
    mi = unreal.load_asset(path) if EAL.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name, ROOT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mi.set_editor_property("parent", parent)
    return mi


def instances():
    parent = unreal.load_asset(f"{ROOT}/M_BA_Master")
    for name, (s, scalars, vectors) in INSTANCES.items():
        mi = _instance(f"MI_BA_{name}", parent)
        for param, kind in (("Base", "diff"), ("Normal", "nor_dx"), ("ARM", "arm")):
            MEL.set_material_instance_texture_parameter_value(mi, param, unreal.load_asset(f"{TEX}/T_BA_{s}_{kind}"))
        for k, v in scalars.items():
            MEL.set_material_instance_scalar_parameter_value(mi, k, v)
        for k, v in vectors.items():
            MEL.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*v))
        MEL.set_material_instance_static_switch_parameter_value(mi, "WorldUV", name == "Vault")
        MEL.update_material_instance(mi)
        EAL.save_loaded_asset(mi, only_if_is_dirty=False)
    for name in ("Blight", "Glow"):
        EAL.save_loaded_asset(_instance(f"MI_BA_{name}", unreal.load_asset(f"{ROOT}/M_BA_{name}")), only_if_is_dirty=False)


def build():
    import_textures()
    master()
    blight()
    glow()
    instances()
