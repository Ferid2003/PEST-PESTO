"""Soft Ink materials and the ink line for Unreal, built from the same materials.json that the Blender previews use.

Re-runnable. Stop Play first, then in the editor's Python console:
    import softink_materials as sm; sm.build()
Needs SourceArt/SoftInk/ in the project folder: materials.json, materials_restyled.json and Textures/ (copy of Art/Blender/SoftInk).

Masters (in /Game/SoftInk/Materials)
  M_SoftInk_Master    solid surfaces: tint x painted detail map, edge wear, dirt, drift. Soil scalars: Wetness, Richness (0 to 1)
  M_SoftInk_Foliage   leaf, fur and feather cards from an atlas. Plant scalars: Wither (0 to 1), Wind
  M_SoftInk_Textured  the older hand-painted tableware
  M_SoftInk_Glass     clear glass
  M_PP_SoftInk        the ink line, a post-process material
Vertex colour: R = 1 - edge wear, G = 1 - dirt, B = random per part.
The ink line reads the Specular channel as a per-surface tag, so no custom depth is needed:
  0.50 normal lines   0.30 leaves, fur and feathers: outline only   0.20 paving, floor tiles, cords: almost no line
"""
import json
import os
import unreal

ROOT = "/Game/SoftInk"
MATERIALS, TEXTURES = ROOT + "/Materials", ROOT + "/Textures"
SRC = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "SourceArt/SoftInk"
MEL, EAL = unreal.MaterialEditingLibrary, unreal.EditorAssetLibrary
MP, MSM = unreal.MaterialProperty, unreal.MaterialShadingModel
INK_TAG = {0: 0.20, 1: 0.50, 2: 0.30}
# Thin sheets seen from both sides, such as tiles from under the eave. Unreal draws only the front unless told otherwise.
SHEETS = ("RoofTile", "Straw", "WoodCut", "Bark", "Linen", "ClothCheck", "ClothRed", "ClothGreen", "Burlap", "Pasta", "Steel", "DuckBill", "Comb")

NOISE = """struct FInkNoise {
  float h(float3 p) { return frac(sin(dot(p, float3(127.1, 311.7, 74.7))) * 43758.5453); }
  float n(float3 p) { float3 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f);
    return lerp(lerp(lerp(h(i), h(i + float3(1,0,0)), f.x), lerp(h(i + float3(0,1,0)), h(i + float3(1,1,0)), f.x), f.y),
      lerp(lerp(h(i + float3(0,0,1)), h(i + float3(1,0,1)), f.x), lerp(h(i + float3(0,1,1)), h(i + float3(1,1,1)), f.x), f.y), f.z); }
  float fbm(float3 p) { return (n(p) * 4 + n(p * 2 + 17.3) * 2 + n(p * 4 + 41.9)) / 7; }
} Ink;
"""
# Slow colour drift in world space. Moves = 1 ties it to the object, for animals.
DRIFT = NOISE + "return Ink.fbm(fmod(P - O * Moves, 100000.0) * 0.0045);"
SHIFT = "float k = max((1 - Part + 1.5 * Part * VC.b) * (1 - Drift + 2 * Drift * Noise), 0.0001);\nC *= float3(k, pow(k, 1.12), pow(k, 1.35));\n"
SURFACE = """float3 C = Tint;
if (Check > 0) { float2 c = floor(UV / Check); C = fmod(abs(c.x + c.y), 2) < 1 ? Tint2 : Tint; }
C *= 1 - Amount + 2 * Amount * D.r;
""" + SHIFT + """float w = saturate(3.2 * WearAmount * ((1 - VC.r) * (0.55 + 0.5 * WearAmount) - 0.62 * D.b));
C = lerp(C, Wear, w);
float g = saturate((1 - VC.g) * (1.45 - D.b) * GrimeAmount);
C = lerp(C, Grime, g);
C *= lerp(float3(1, 1, 1), float3(0.62, 0.52, 0.44), saturate(Richness));
C *= lerp(1.0, 0.42 + 0.16 * D.b, saturate(Wetness));
return C;"""
CARD = """float3 C = A.rgb * Tint;
""" + SHIFT + """C = lerp(C, Grime, saturate((1 - VC.g) * 0.95 * GrimeAmount));
float l = dot(C, float3(0.3, 0.59, 0.11));
C = lerp(C, float3(1.45, 1.05, 0.46) * l, saturate(Wither));
return C;"""
SWAY = """float t = Time * 1.3 + dot(P.xy, float2(0.006, 0.0045));
float reach = saturate((P.z - O.z) / 250.0);
float s = (sin(t) + 0.45 * sin(t * 2.3 + 1.7)) * 3.0 * reach * reach + sin(Time * 5.1 + dot(P, float3(0.07, 0.05, 0.09))) * 0.35 * reach;
return float3(s, 0.6 * s, 0) * Wind;"""
# The same rule as stage.py: depth curvature and normal creases for solids, depth gaps only for cards and paving.
INK = """struct FInkLine {
  float2 lo, hi;
  float2 fit(float2 uv) { return clamp(uv, lo, hi); }
  float depth(float2 uv) { return min(SceneTextureLookup(fit(uv), 1, false).r, 500000.0) * 0.01; }
  float3 normal(float2 uv) { return SceneTextureLookup(fit(uv), 8, false).rgb; }
  float tag(float2 uv) { return SceneTextureLookup(fit(uv), 6, false).r; }
  float edge(float2 uv, float2 px, bool cheap) {
    float2 x = float2(px.x, 0), y = float2(0, px.y);
    float z = depth(uv), l = depth(uv - x), r = depth(uv + x), u = depth(uv - y), d = depth(uv + y);
    float near = min(z, min(min(l, r), min(u, d)));
    float fade = pow(saturate(1 - (near - FadeStart) / max(FadeLength, 0.01)), 0.8);
    if (fade <= 0) return 0;
    float iz = 1 / max(z, 0.05);
    float bend = (abs(1 / max(l, 0.05) + 1 / max(r, 0.05) - 2 * iz) + abs(1 / max(u, 0.05) + 1 / max(d, 0.05) - 2 * iz)) / iz;
    float e = saturate((bend - 0.012) * 55);
    float crease = (1 - clamp(dot(normal(uv - x), normal(uv + x)), -1, 1)) + (1 - clamp(dot(normal(uv - y), normal(uv + y)), -1, 1));
    float n = saturate((crease - 0.42) * 2.2) * 0.8;
    if (!cheap) {
      float gap = max(z, max(max(l, r), max(u, d))) - near;
      float t0 = tag(uv), t1 = tag(uv - x), t2 = tag(uv + x), t3 = tag(uv - y), t4 = tag(uv + y);
      float4 ts = float4(t1, t2, t3, t4);
      bool card = abs(t0 - 0.30) < 0.025 || any(abs(ts - 0.30) < 0.025);
      bool calm = abs(t0 - 0.20) < 0.025 || any(abs(ts - 0.20) < 0.025);
      if (card) { e = min(saturate((gap - 0.7) * 1.2), 0.36); n = 0; }
      else if (calm) { e = min(saturate((gap - 0.5) * 0.8), 0.30); n = 0; }
    }
    return max(e, n) * fade;
  }
} Line;
"""
INK = INK.replace("struct FInkLine {\n", "struct FInkLine {\n  float FadeStart, FadeLength;\n") + """Line.FadeStart = FadeStart; Line.FadeLength = FadeLength;
Line.lo = View.BufferBilinearUVMinMax.xy; Line.hi = View.BufferBilinearUVMinMax.zw;
float2 uv = GetDefaultSceneTextureUV(Parameters, 1), px = View.BufferSizeAndInvSize.zw * Width * max(1.0, View.ViewSizeAndInvSize.y / 1080.0);
float3 C = Scene.rgb;
float e = Line.edge(uv, px, false);
if (e <= 0.001) return C;
float2 q = px * 7;
float busy = (Line.edge(uv + q * float2(1, 0.4), px, true) + Line.edge(uv + q * float2(-1, -0.4), px, true) + Line.edge(uv + q * float2(-0.4, 1), px, true) + Line.edge(uv + q * float2(0.4, -1), px, true) + e) / 5;
e *= 1 - 0.8 * saturate((busy - 0.42) * 2.2);
return lerp(C, C * InkTint, saturate(min(e * 0.92, 0.72) * Strength));"""


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return unreal.LinearColor(*[v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c], 1.0)


def surfaces():
    out = {}
    for f in ("materials.json", "materials_restyled.json"):
        with open(os.path.join(SRC, f), encoding="utf-8") as s:
            out.update({k: v for k, v in json.load(s).items() if isinstance(v, dict)})
    return out


# ------------------------------------------------------------------ textures
def import_textures():
    files = [(os.path.join(SRC, "Textures", f), f) for f in sorted(os.listdir(os.path.join(SRC, "Textures"))) if f.endswith(".png")]
    tasks = []
    for path, f in files:
        t = unreal.AssetImportTask()
        t.filename, t.destination_path, t.destination_name = path, TEXTURES, os.path.splitext(f)[0]
        t.automated = t.replace_existing = True
        t.save = False
        t.factory = unreal.TextureFactory()          # the newer importer writes this PC's full folder path into the asset
        tasks.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    tcs = unreal.TextureCompressionSettings
    for _, f in files:
        name = os.path.splitext(f)[0]
        tex = unreal.load_asset(f"{TEXTURES}/{name}")
        if not tex:
            raise RuntimeError(f"{name} did not import")
        colour = name.endswith("_C") or name.endswith("BaseColor")
        tex.set_editor_property("srgb", colour)
        tex.set_editor_property("compression_settings", tcs.TC_NORMALMAP if name.endswith("_N") else tcs.TC_DEFAULT if colour else tcs.TC_MASKS)
        if name.endswith("_C"):                      # leaf atlases: keep thin leaves in the distance
            tex.set_editor_property("do_scale_mips_for_alpha_coverage", True)
            tex.set_editor_property("alpha_coverage_thresholds", unreal.Vector4(0, 0, 0, 0.42))
        EAL.save_loaded_asset(tex, only_if_is_dirty=False)
    return len(files)


# ------------------------------------------------------------------ masters
class Graph:
    def __init__(self, name, **props):
        path = f"{MATERIALS}/{name}"
        self.mat = unreal.load_asset(path) if EAL.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, MATERIALS, unreal.Material, unreal.MaterialFactoryNew())
        MEL.delete_all_material_expressions(self.mat)
        for k, v in props.items():
            self.mat.set_editor_property(k, v)
        self.count = 0

    def node(self, cls, **props):
        n = MEL.create_material_expression(self.mat, getattr(unreal, "MaterialExpression" + cls), -1500 + 260 * (self.count % 5), 150 * (self.count // 5))
        self.count += 1
        for k, v in props.items():
            n.set_editor_property(k, v)
        return n

    def link(self, src, dst, pin=""):
        a, out = src if isinstance(src, tuple) else (src, "")
        if not MEL.connect_material_expressions(a, out, dst, pin):
            raise RuntimeError(f"{self.mat.get_name()}: {a.get_name()}.{out} -> {dst.get_name()}.{pin}")

    def custom(self, code, kind, **inputs):
        n = self.node("Custom", code=code, output_type=getattr(unreal.CustomMaterialOutputType, "CMOT_" + kind))
        pins = []
        for name in inputs:
            pin = unreal.CustomInput()
            pin.set_editor_property("input_name", name)
            pins.append(pin)
        n.set_editor_property("inputs", pins)
        for name, src in inputs.items():
            self.link(src, n, name)
        return n

    def scalar(self, name, v): return self.node("ScalarParameter", parameter_name=name, default_value=float(v))
    def vector(self, name, v=(1, 1, 1, 1)): return self.node("VectorParameter", parameter_name=name, default_value=unreal.LinearColor(*v))

    def tex(self, name, asset, kind, uv=None):
        st = unreal.MaterialSamplerType
        n = self.node("TextureSampleParameter2D", parameter_name=name, texture=unreal.load_asset(f"{TEXTURES}/{asset}"),
                      sampler_type={"colour": st.SAMPLERTYPE_COLOR, "normal": st.SAMPLERTYPE_NORMAL, "masks": st.SAMPLERTYPE_MASKS}[kind])
        if uv:
            self.link(uv, n, "UVs")
        return n

    def out(self, src, prop):
        a, pin = src if isinstance(src, tuple) else (src, "")
        if not MEL.connect_material_property(a, pin, prop):
            raise RuntimeError(f"{self.mat.get_name()}: output {prop}")

    def done(self):
        MEL.layout_material_expressions(self.mat)
        MEL.recompile_material(self.mat)
        EAL.save_loaded_asset(self.mat, only_if_is_dirty=False)
        return self.mat


def coat_pins():
    """Clear Coat amount and roughness pins; their Python names differ between engine versions."""
    names = [n for n in dir(MP) if n.upper().replace("_", "") in ("MPCUSTOMDATA0", "MPCUSTOMDATA1")]
    return [getattr(MP, n) for n in sorted(names)]


def drift(g): return g.custom(DRIFT, "FLOAT1", P=g.node("WorldPosition"), O=g.node("ObjectPositionWS"), Moves=g.scalar("Moves", 0))


def master():
    g = Graph("M_SoftInk_Master", used_with_nanite=True)
    uv = g.node("TextureCoordinate")
    tile = g.custom("return UV / max(Metres, 0.001);", "FLOAT2", UV=uv, Metres=g.scalar("MetresPerTile", 1))
    d, n = g.tex("Detail", "T_SI_Clay_D", "masks", tile), g.tex("DetailNormal", "T_SI_Clay_N", "normal", tile)
    noise = drift(g)
    grime, wear, vc = g.vector("Grime"), g.vector("Wear"), g.node("VertexColor")
    base = g.custom(SURFACE, "FLOAT3", D=(d, "RGB"), UV=uv, VC=vc, Noise=noise, Tint=g.vector("Tint"), Tint2=g.vector("Tint2"), Check=g.scalar("Check", 0), Amount=g.scalar("Amount", 0.1),
                    Part=g.scalar("Part", 0), Drift=g.scalar("Drift", 0), Wear=wear, WearAmount=g.scalar("WearAmount", 0), Grime=grime, GrimeAmount=g.scalar("GrimeAmount", 0),
                    Wetness=(wet := g.scalar("Wetness", 0)), Richness=g.scalar("Richness", 0))
    g.out(base, MP.MP_BASE_COLOR)
    rough = g.custom("return lerp(lerp(RoughMin, RoughMax, D.g), 0.28 + 0.2 * D.g, saturate(Wetness) * 0.8);", "FLOAT1", D=(d, "RGB"), RoughMin=g.scalar("RoughMin", 0.5), RoughMax=g.scalar("RoughMax", 0.6), Wetness=wet)
    g.out(rough, MP.MP_ROUGHNESS)
    g.out(g.custom("return normalize(float3(N.xy * Strength, max(N.z, 0.001)));", "FLOAT3", N=(n, "RGB"), Strength=g.scalar("NormalStrength", 1)), MP.MP_NORMAL)
    g.out(g.scalar("Metallic", 0), MP.MP_METALLIC)
    g.out(g.scalar("InkTag", INK_TAG[1]), MP.MP_SPECULAR)
    g.out(g.custom("return C * Glow * GlowScale;", "FLOAT3", C=base, Glow=g.scalar("Glow", 0), GlowScale=g.scalar("GlowScale", 3)), MP.MP_EMISSIVE_COLOR)
    g.out(g.custom("return C * Through;", "FLOAT3", C=base, Through=g.vector("Through", (0.6, 0.35, 0.2, 1))), MP.MP_SUBSURFACE_COLOR)     # used by soft and thin instances
    g.out(g.scalar("Body", 0.8), MP.MP_OPACITY)
    pins = coat_pins()
    if len(pins) == 2:                               # used by glossy instances
        g.out(g.scalar("Coat", 0), pins[0])
        g.out(g.scalar("CoatRoughness", 0.15), pins[1])
    return g.done()


def foliage():
    g = Graph("M_SoftInk_Foliage", used_with_nanite=True, blend_mode=unreal.BlendMode.BLEND_MASKED, shading_model=MSM.MSM_TWO_SIDED_FOLIAGE, two_sided=True, opacity_mask_clip_value=0.42)
    a, vc, pos = g.tex("Atlas", "T_SI_Leaves_C", "colour"), g.node("VertexColor"), g.node("WorldPosition")
    base = g.custom(CARD, "FLOAT3", A=(a, "RGB"), VC=vc, Noise=drift(g), Tint=g.vector("Tint"), Part=g.scalar("Part", 0), Drift=g.scalar("Drift", 0),
                    Grime=g.vector("Grime"), GrimeAmount=g.scalar("GrimeAmount", 0), Wither=(wither := g.scalar("Wither", 0)))
    g.out(base, MP.MP_BASE_COLOR)
    g.out((a, "A"), MP.MP_OPACITY_MASK)
    g.out(g.custom("return lerp(R, 0.9, saturate(Wither));", "FLOAT1", R=g.scalar("RoughMin", 0.5), Wither=wither), MP.MP_ROUGHNESS)
    g.out(g.scalar("InkTag", INK_TAG[2]), MP.MP_SPECULAR)
    g.out(g.custom("return float3(0, 0, Side);", "FLOAT3", Side=g.node("TwoSidedSign")), MP.MP_NORMAL)               # keep the crown's soft normals on both faces of a card
    g.out(g.custom("return C * Through * (1 - 0.6 * saturate(Wither));", "FLOAT3", C=base, Through=g.vector("Through", (0.42, 0.46, 0.19, 1)), Wither=wither), MP.MP_SUBSURFACE_COLOR)
    g.out(g.custom(SWAY, "FLOAT3", P=pos, O=g.node("ObjectPositionWS"), Time=g.node("Time"), Wind=g.scalar("Wind", 0)), MP.MP_WORLD_POSITION_OFFSET)
    return g.done()


def textured():
    g = Graph("M_SoftInk_Textured", used_with_nanite=True)
    c, o = g.tex("Colour", "T_Trattoria_BaseColor", "colour"), g.tex("ORM", "T_Trattoria_ORM", "masks")
    g.out((c, "RGB"), MP.MP_BASE_COLOR)
    g.out((o, "R"), MP.MP_AMBIENT_OCCLUSION)
    g.out((o, "G"), MP.MP_ROUGHNESS)
    g.out((o, "B"), MP.MP_METALLIC)
    return g.done()


def glass():
    g = Graph("M_SoftInk_Glass", blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    f = g.node("Fresnel", exponent=3.0, base_reflect_fraction=0.04)
    g.out(g.vector("Tint"), MP.MP_BASE_COLOR)
    g.out(g.scalar("RoughMin", 0.04), MP.MP_ROUGHNESS)
    g.out(g.custom("return lerp(Clear, 0.75, F);", "FLOAT1", Clear=g.scalar("Clear", 0.10), F=f), MP.MP_OPACITY)
    return g.done()


def ink():
    """The ink line. It runs before anti-aliasing, so lines stay smooth, and it only darkens the lit picture, so lines are never brighter than what they outline."""
    where = unreal.BlendableLocation
    spot = next(getattr(where, n) for n in ("BL_SCENE_COLOR_BEFORE_DOF", "BL_BEFORE_TRANSLUCENCY", "BL_BEFORE_TONEMAPPING") if hasattr(where, n))
    g = Graph("M_PP_SoftInk", material_domain=unreal.MaterialDomain.MD_POST_PROCESS, blendable_location=spot)
    ids = unreal.SceneTextureId
    scene = g.node("SceneTexture", scene_texture_id=ids.PPI_POST_PROCESS_INPUT0)
    reads = {k: g.node("SceneTexture", scene_texture_id=getattr(ids, v)) for k, v in dict(Z="PPI_SCENE_DEPTH", N="PPI_WORLD_NORMAL", S="PPI_SPECULAR").items()}       # wired in so the engine binds these buffers
    line = g.custom(INK, "FLOAT3", Scene=(scene, "Color"), **{k: (v, "Color") for k, v in reads.items()},
                    InkTint=g.vector("InkTint", (0.20, 0.115, 0.075, 1)), Strength=g.scalar("Strength", 1), Width=g.scalar("Width", 1), FadeStart=g.scalar("FadeStart", 14), FadeLength=g.scalar("FadeLength", 30))
    g.out(line, MP.MP_EMISSIVE_COLOR)
    return g.done()


# ------------------------------------------------------------------ instances
def shading(p):
    """Shading model for one surface: thin sheets let light through, food and wool are soft, glazed things get a clear coat."""
    if p.get("atlas"):
        return None
    if p.get("two"):
        return MSM.MSM_TWO_SIDED_FOLIAGE
    if p.get("sss", 0) >= 0.3:
        return MSM.MSM_SUBSURFACE
    if p.get("coat", 0) >= 0.5:
        return MSM.MSM_CLEAR_COAT
    return None


def instance(name, p):
    kind = "Glass" if p.get("glass") else "Textured" if p.get("tex") else "Foliage" if p.get("atlas") else "Master"
    path = f"{MATERIALS}/MI_SI_{name}"
    mi = unreal.load_asset(path) if EAL.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(f"MI_SI_{name}", MATERIALS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, unreal.load_asset(f"{MATERIALS}/M_SoftInk_{kind}"))
    num = lambda k, v: MEL.set_material_instance_scalar_parameter_value(mi, k, float(v))
    col = lambda k, v: MEL.set_material_instance_vector_parameter_value(mi, k, v)
    tex = lambda k, v: MEL.set_material_instance_texture_parameter_value(mi, k, unreal.load_asset(f"{TEXTURES}/{v}"))
    tint = srgb(p["tint"])
    if kind == "Textured":
        MEL.update_material_instance(mi)
        EAL.save_loaded_asset(mi, only_if_is_dirty=False)
        return mi
    if kind == "Foliage":
        k = p.get("gain", 1)
        tint = unreal.LinearColor(tint.r * k, tint.g * k, tint.b * k, 1)
        tex("Atlas", os.path.splitext(p["atlas"])[0])
        num("Wind", 0 if "Fur" in p["atlas"] else 0.6)
    col("Tint", tint)
    num("RoughMin", p["rough"][0])
    if kind != "Glass":
        col("Grime", srgb(p["grime"]))
        for k, key in (("GrimeAmount", "grime_amt"), ("Part", "part"), ("Drift", "drift")):
            num(k, p.get(key, 0))
        num("Moves", name.startswith(("Coat", "Fur", "Wool", "Shorn", "Feather", "Down", "Skin", "Nose", "Hoof", "Horn", "Eye", "Beak")))
        num("InkTag", INK_TAG[p.get("ink", 2 if p.get("atlas") else 1)])
        if p.get("two"):
            t, amount = p.get("trans_tint", (1.25, 1.35, 0.55)), p.get("trans", 0.34)
            col("Through", unreal.LinearColor(*[v * amount for v in t], 1))
    if kind == "Master":
        tex("Detail", f"T_SI_{p['detail']}_D")
        tex("DetailNormal", f"T_SI_{p['detail']}_N")
        col("Wear", srgb(p["wear"]))
        if p.get("check"):
            col("Tint2", srgb(p["tint2"]))
        for k, v in dict(Check=p.get("check", 0), Amount=p["amt"], MetresPerTile=p["uv"], NormalStrength=p["nrm"], RoughMax=p["rough"][1], WearAmount=p.get("wear_amt", 0), Metallic=p.get("metal", 0),
                         Glow=p.get("glow", 0), Coat=p.get("coat", 0) * 0.6, Body=1 - 0.5 * p.get("sss", 0)).items():
            num(k, v)
        o = mi.get_editor_property("base_property_overrides")
        model = shading(p)
        o.set_editor_property("override_shading_model", model is not None)
        if model is not None:
            o.set_editor_property("shading_model", model)
        both = bool(p.get("two")) or name in SHEETS
        o.set_editor_property("override_two_sided", both)
        o.set_editor_property("two_sided", both)
        mi.set_editor_property("base_property_overrides", o)
    MEL.update_material_instance(mi)
    EAL.save_loaded_asset(mi, only_if_is_dirty=False)
    return mi


def build(textures=True):
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError("Stop Play first")
    n = import_textures() if textures else 0
    for f in (master, foliage, textured, glass, ink):
        f()
    names = surfaces()
    with unreal.ScopedSlowTask(len(names), "Soft Ink materials") as task:
        task.make_dialog(True)
        for name, p in names.items():
            if task.should_cancel():
                raise RuntimeError("Cancelled")
            task.enter_progress_frame(1, name)
            instance(name, p)
    unreal.log(f"Soft Ink: {n} textures, 5 masters, {len(names)} surfaces")
    return len(names)
