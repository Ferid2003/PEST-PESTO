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
    "Stone": ("rock_boulder_dry", dict(Tiling=1.0, TintVar=0.32, RoughMul=1.05, Metallic=0.0, Moss=0.85, NormalFlat=0.0, JointDark=0.32),
              dict(Tint=(0.50, 0.44, 0.40, 1))),
    "Vault": ("rock_boulder_dry", dict(Tiling=1.0, TintVar=0.32, RoughMul=1.1, Metallic=0.0, Moss=0.3, NormalFlat=0.6, JointDark=0.32),
              dict(Tint=(0.50, 0.44, 0.40, 1))),
    "Trim": ("rock_surface", dict(Tiling=2.3, TintVar=0.22, RoughMul=1.1, Metallic=0.0, Moss=0.6, NormalFlat=0.45, JointDark=0.35),
             dict(Tint=(1.05, 1.0, 0.98, 1))),
    "Slate": ("rock_surface", dict(Tiling=1.6, TintVar=0.4, RoughMul=0.8, Metallic=0.0, Moss=0.3, NormalFlat=0.0, JointDark=0.3),
              dict(Tint=(0.32, 0.36, 0.46, 1))),
    "Iron": ("rusty_metal_04", dict(Tiling=1.5, TintVar=0.2, RoughMul=0.95, Metallic=0.65, Moss=0.0, NormalFlat=0.0, JointDark=0.5),
             dict(Tint=(0.42, 0.38, 0.38, 1))),
}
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
    return g.add(g.mul(g.node("TextureCoordinate"), g.scalar("Tiling", 1.0)), shift)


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
    colour = g.mul(g.mul(g.mul((base, "RGB"), g.vector("Tint", (0.5, 0.45, 0.4, 1))), tint), joint)
    # moss: near the ground, more on top faces, broken up by the rock texture
    up = g.one("Saturate", g.one("ComponentMask", g.node("VertexNormalWS"), r=False, g=False, b=True))
    spread = g.mul((vc, "B"), g.add(g.mul(up, 0.6), 0.55))
    patch = g.one("Saturate", g.mul(g.op("Subtract", g.add(spread, g.mul((base, "G"), 1.1)), 1.08), 2.8))
    moss = g.mul(patch, g.scalar("Moss", 0.8))
    mossy = g.mul((base, "RGB"), g.vector("MossColor", (0.17, 0.21, 0.07, 1)))
    g.out(g.lerp(colour, mossy, moss), MP.MP_BASE_COLOR)
    rough = g.add(g.mul((arm, "G"), g.scalar("RoughMul", 1.0)), g.mul(centred, 0.16))
    g.out(g.one("Saturate", g.lerp(rough, 0.95, moss)), MP.MP_ROUGHNESS)
    g.out(g.node("Constant", r=0.22), MP.MP_SPECULAR)     # chamfers must not glint white next to torches
    g.out(g.mul(g.scalar("Metallic", 0.0), (arm, "B")), MP.MP_METALLIC)
    g.out(g.mul((arm, "R"), g.lerp(0.45, 1.0, (vc, "G"))), MP.MP_AMBIENT_OCCLUSION)
    flat = g.node("Constant3Vector", constant=unreal.LinearColor(0, 0, 1, 1))
    g.out(g.lerp((nor, "RGB"), flat, g.scalar("NormalFlat", 0.0)), MP.MP_NORMAL)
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
    body = g.lerp(deep, bright, g.one("Saturate", g.add(g.mul(rim, 0.8), g.mul(veins, 0.34))))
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
    g.out(g.node("Constant", r=0.35), MP.MP_ROUGHNESS)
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
