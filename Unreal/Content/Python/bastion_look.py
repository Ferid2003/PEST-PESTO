"""Sky, fire, fog and camera look for the Bastion arena.

assets() creates M_BA_Sky, M_BA_Flame and BP_BA_Flame (re-runnable). build_arena_bastion.build() calls
dress(spawn, vec, layout) to place them. Textures come from the engine (cloud and variation masks) only.
"""
import math
import random

import unreal

import bastion_materials as bm

ROOT = bm.ROOT
FLAME_BP = "/Game/Combat/Blueprints/BP_BA_Flame"
FLAME_KIT = (0.0, -0.55, 0.62)      # flame position in brazier space, metres, kit axes
EAL, MEL, MP = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.MaterialProperty
CLOUDS, NOISE = "/Engine/EngineSky/T_Sky_Clouds_M", "/Engine/EngineMaterials/T_Default_MacroVariation"


def _tex(g, path, uv):
    tex = unreal.load_asset(path)
    st, tc, srgb = unreal.MaterialSamplerType, unreal.TextureCompressionSettings, tex.get_editor_property("srgb")
    kind = {tc.TC_GRAYSCALE: st.SAMPLERTYPE_GRAYSCALE if srgb else st.SAMPLERTYPE_LINEAR_GRAYSCALE, tc.TC_ALPHA: st.SAMPLERTYPE_ALPHA,
            tc.TC_MASKS: st.SAMPLERTYPE_MASKS}.get(tex.get_editor_property("compression_settings"),
                                                   st.SAMPLERTYPE_COLOR if srgb else st.SAMPLERTYPE_LINEAR_COLOR)
    n = g.node("TextureSample", texture=tex, sampler_type=kind)
    g.link(uv, n, "UVs")
    return n


def _pan(g, uv, x, y):
    p = g.node("Panner", speed_x=x, speed_y=y)
    g.link(uv, p, "Coordinate")
    return p


def _finish(mat):
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat, only_if_is_dirty=False)


def sky():
    """Blood red dusk: glowing horizon, dark top, two layers of drifting cloud lit from below."""
    mat = bm._material("M_BA_Sky")
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("is_sky", True)
    g = bm.Graph(mat)
    view = g.mul(g.node("CameraVectorWS"), -1.0)          # direction from the eye to the sky
    z = g.one("Saturate", g.one("ComponentMask", view, r=False, g=False, b=True))
    xy = g.one("ComponentMask", view, r=True, g=True, b=False)
    plane = g.op("Divide", xy, g.add(z, 0.22))            # clouds as a flat layer that converges at the horizon
    a = _tex(g, CLOUDS, _pan(g, g.mul(plane, 0.16), 0.0016, 0.0007))
    b = _tex(g, CLOUDS, _pan(g, g.mul(plane, 0.41), 0.0030, -0.0012))
    cover = g.one("Saturate", g.mul(g.op("Subtract", g.add(g.mul((a, "R"), 0.75), g.mul((b, "R"), 0.45)), 0.22), 1.9))
    fall = g.one("Power", g.op("Subtract", 1.0, z), const_exponent=4.0)
    clear = g.lerp(g.vector("Top", (0.050, 0.020, 0.028, 1)), g.vector("Horizon", (0.40, 0.145, 0.055, 1)), fall)
    cloud = g.lerp(g.vector("CloudDark", (0.020, 0.010, 0.014, 1)), g.vector("CloudLit", (0.56, 0.20, 0.075, 1)),
                   g.one("Saturate", g.mul(fall, 0.9)))
    g.out(g.mul(g.lerp(clear, cloud, g.mul(cover, 0.85)), g.scalar("Power", 1.0)), MP.MP_EMISSIVE_COLOR)
    _finish(mat)


def flame():
    """A camera facing flame: two scrolling noise layers eat into a teardrop shape."""
    mat = bm._material("M_BA_Flame")
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    g = bm.Graph(mat)
    uv = g.node("TextureCoordinate")
    u, v = (g.one("ComponentMask", uv, r=i == 0, g=i == 1, b=False) for i in (0, 1))
    up = g.op("Subtract", 1.0, v)
    seed = g.one("Frac", g.mul(g.one("ComponentMask", g.node("ObjectPositionWS"), r=True, g=False, b=False), 0.0137))
    shift = g.op("AppendVector", seed, g.mul(seed, 1.7))
    n1 = _tex(g, NOISE, g.add(_pan(g, g.mul(uv, 0.32), 0.02, 0.55), shift))
    n2 = _tex(g, NOISE, g.add(_pan(g, g.mul(uv, 0.75), -0.05, 0.95), shift))
    noise = g.add(g.mul((n1, "R"), 0.6), g.mul((n2, "G"), 0.4))
    sway = g.mul(g.mul(g.op("Subtract", noise, 0.5), up), 0.55)
    side = g.mul(g.one("Abs", g.add(g.op("Subtract", u, 0.5), sway)), 2.0)
    width = g.mul(g.one("SquareRoot", g.one("Saturate", g.mul(up, 5.0))), g.op("Subtract", 1.0, g.mul(up, 0.92)))
    body = g.op("Subtract", g.mul(width, 0.72), side)
    heat = g.one("Saturate", g.mul(g.op("Subtract", body, g.mul(g.mul(noise, up), 0.55)), 2.6))
    colour = g.lerp(g.vector("Edge", (0.9, 0.10, 0.012, 1)), g.vector("Core", (1.0, 0.58, 0.16, 1)), g.one("Saturate", g.mul(heat, 1.1)))
    g.out(g.mul(g.mul(colour, heat), g.scalar("Power", 4.0)), MP.MP_EMISSIVE_COLOR)
    _finish(mat)


def embers_and_smoke():
    mat = bm._material("M_BA_Embers")
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    g = bm.Graph(mat)
    spark = g.custom("""
float s = 0;
for (int i = 0; i < 7; i++) {
    float h = frac(sin((i + 1) * 12.9898 + dot(P.xy, float2(0.013, 0.027))) * 43758.5453);
    float h2 = frac(h * 57.31), t = frac(T * (0.22 + 0.25 * h2) + h);
    float2 c = float2(0.5 + (h2 - 0.5) * (0.25 + 0.6 * t) + 0.06 * sin(t * 9 + h * 20), 0.95 - 0.9 * t);
    float d = length((UV - c) * float2(1.0, 1.7));
    s += smoothstep(0.022, 0.004, d) * (1 - t) * smoothstep(0, 0.08, t);
}
return s;""", "CMOT_FLOAT1", UV=g.node("TextureCoordinate"), T=g.node("Time"), P=g.node("ObjectPositionWS"))
    g.out(g.mul(g.mul(g.vector("Color", (1.0, 0.33, 0.06, 1)), spark), 9.0), MP.MP_EMISSIVE_COLOR)
    _finish(mat)

    mat = bm._material("M_BA_Smoke")
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    g = bm.Graph(mat)
    uv = g.node("TextureCoordinate")
    n1 = _tex(g, NOISE, _pan(g, g.mul(uv, 0.30), 0.015, 0.16))
    n2 = _tex(g, NOISE, _pan(g, g.mul(uv, 0.62), -0.02, 0.27))
    puff = g.custom("""
float up = 1 - UV.y; float w = lerp(0.16, 0.42, up);
float side = saturate(1 - abs(UV.x - 0.5 - (A - 0.5) * 0.35 * up) / w);
return side * side * saturate(up * 5) * saturate((1 - up) * 1.6) * saturate((A * 0.6 + B * 0.7) * 1.7 - 0.45);""",
                    "CMOT_FLOAT1", UV=uv, A=(n1, "R"), B=(n2, "G"))
    g.out(g.vector("Color", (0.022, 0.017, 0.018, 1)), MP.MP_EMISSIVE_COLOR)
    g.out(g.mul(puff, g.scalar("Density", 0.5)), MP.MP_OPACITY)
    _finish(mat)


DECALS = {   # colour, roughness, amount, noise tiling
    "Moss": ((0.030, 0.034, 0.015), 0.95, 0.75, 0.9), "Soot": ((0.006, 0.005, 0.005), 0.98, 0.95, 0.4),
    "Wet": ((0.022, 0.020, 0.021), 0.16, 0.7, 0.35), "Grime": ((0.020, 0.015, 0.011), 0.85, 0.8, 0.6),
    "Streak": ((0.012, 0.011, 0.010), 0.9, 0.85, 0.6)}


def decals():
    """Soft patches with ragged noise edges: moss, soot, wet stone and grime share one material."""
    mat = bm._material("M_BA_Decal")
    mat.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    g = bm.Graph(mat)
    uv = g.node("TextureCoordinate")
    world = g.custom("return (P.xy + P.z * float2(0.7, 1.3)) / 420.0 * S;", "CMOT_FLOAT2", P=g.node("WorldPosition"), S=g.scalar("NoiseTiling", 0.6))
    n1, n2 = _tex(g, NOISE, world), _tex(g, NOISE, g.mul(world, 3.7))
    # patch: noise decides the outline, the box edge only fades it. streak: thin runs of soot and leaks down a wall
    shape = g.custom(bm.NOISE_HLSL + """
float2 q = (UV - 0.5) * 2; float edge = saturate((1 - max(abs(q.x), abs(q.y))) * 2.2);
float n = F.n(P / 95.0 * S2) * 0.5 + F.n(P / 34.0 * S2) * 0.3 + F.n(P / 11.0) * 0.2;
float patch = smoothstep(0.42, 0.72, n + 0.28 * (1 - dot(q, q)) + (A - 0.5) * 0.25) * edge;
float3 w = float3(P.xy / 13.0, P.z / 420.0);
float runs = smoothstep(0.50, 0.85, F.n(w) * 0.65 + F.n(w * 2.7 + 5) * 0.35 + (B - 0.5) * 0.1) * edge * (0.35 + 0.65 * n);
return lerp(patch, runs, K);""", "CMOT_FLOAT1", UV=uv, A=(n1, "R"), B=(n2, "G"), P=g.node("WorldPosition"), S2=g.scalar("Detail", 1.0), K=g.scalar("Streak", 0.0))
    g.out(g.mul(g.vector("Color", (0.03, 0.03, 0.03, 1)), g.add(g.mul((n2, "R"), 0.9), 0.55)), MP.MP_BASE_COLOR)
    g.out(g.scalar("Rough", 0.8), MP.MP_ROUGHNESS)
    g.out(g.mul(shape, g.scalar("Amount", 0.8)), MP.MP_OPACITY)
    _finish(mat)
    for name, (colour, rough, amount, tiling) in DECALS.items():
        mi = bm._instance(f"MI_BA_Decal{name}", mat)
        MEL.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(*colour, 1))
        for key, value in (("Rough", rough), ("Amount", amount), ("NoiseTiling", tiling), ("Streak", float(name == "Streak"))):
            MEL.set_material_instance_scalar_parameter_value(mi, key, value)
        EAL.save_loaded_asset(mi, only_if_is_dirty=False)


def flame_blueprint():
    if not EAL.does_asset_exist(FLAME_BP):
        factory = unreal.BlueprintFactory()
        factory.set_editor_property("parent_class", unreal.Actor)
        folder, name = FLAME_BP.rsplit("/", 1)
        unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, unreal.Blueprint, factory)
    bp = unreal.load_asset(FLAME_BP)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    system = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    handles = {str(lib.get_variable_name(lib.get_data(h))): h for h in system.k2_gather_subobject_data_for_blueprint(bp)}
    if "Flame" not in handles:
        root = system.k2_gather_subobject_data_for_blueprint(bp)[0]
        handle, fail = system.add_new_subobject(unreal.AddNewSubobjectParams(
            parent_handle=root, new_class=unreal.MaterialBillboardComponent, blueprint_context=bp))
        system.rename_subobject(handle, unreal.Text("Flame"))
        handles["Flame"] = handle
    comp = lib.get_object_for_blueprint(lib.get_data(handles["Flame"]), bp)
    elements = []
    for name, width, height in (("M_BA_Smoke", 60.0, 130.0), ("M_BA_Flame", 34.0, 60.0), ("M_BA_Embers", 55.0, 95.0)):
        element = unreal.MaterialSpriteElement()
        element.set_editor_property("material", unreal.load_asset(f"{ROOT}/{name}"))
        element.set_editor_property("size_is_in_screen_space", False)
        element.set_editor_property("base_size_x", width)
        element.set_editor_property("base_size_y", height)
        elements.append(element)
    comp.set_editor_property("elements", elements)
    comp.set_editor_property("cast_shadow", False)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    EAL.save_loaded_asset(bp, only_if_is_dirty=False)


def assets():
    sky()
    flame()
    embers_and_smoke()
    decals()
    flame_blueprint()


def _wear(spawn, vec, layout):
    """Moss, soot, wet stone, grime and small rubble. Same result on every build (fixed seed)."""
    rnd, count = random.Random(7), [0]

    def decal(kind, x, y, z, into, half, depth=0.35):
        """into: 'floor' or the kit direction (dx, dy) that points into the wall."""
        spin = rnd.uniform(0, 360)
        rot = unreal.Rotator(roll=spin, pitch=-90, yaw=0) if into == "floor" else unreal.Rotator(
            roll=0, pitch=0, yaw=math.degrees(math.atan2(-into[1], into[0])))
        actor = spawn(unreal.DecalActor, f"{kind}_{count[0]:03d}", vec(x, y, z), rot, folder="Wear")
        count[0] += 1
        comp = actor.decal
        comp.set_decal_material(unreal.load_asset(f"{ROOT}/MI_BA_Decal{kind}"))
        comp.set_editor_property("decal_size", unreal.Vector(depth * 100, half[0] * 100, half[1] * 100))
        comp.set_editor_property("fade_screen_size", 0.02)

    for item in layout.kit:
        name, (x, y, z), a = item["mesh"][6:], item["pos"], math.radians(item["yaw"])
        back = (-math.sin(a), math.cos(a))
        side = (math.cos(a), math.sin(a))
        if name == "Brazier":
            decal("Soot", x, y, z + 1.9, back, (1.1, 1.7))
            decal("Streak", x, y, z + 3.0, back, (0.8, 2.6))
            decal("Soot", x - back[0] * 0.8, y - back[1] * 0.8, z - (z % 4 if z < 4 else z - 4) + 0.02, "floor", (0.7, 0.7), 0.25)
        elif name in ("WallA", "WallB", "WallC", "WallLow") and z == 0:
            for kind, chance in (("Moss", 0.75), ("Grime", 0.5)):
                if rnd.random() < chance:
                    off = rnd.uniform(-1.3, 1.3)
                    decal(kind, x + side[0] * off, y + side[1] * off, rnd.uniform(0.1, 0.5), back, (rnd.uniform(1.6, 2.8), rnd.uniform(0.9, 1.7)))
            if rnd.random() < 0.55:      # leaks from the top of the wall
                decal("Streak", x + side[0] * rnd.uniform(-1, 1), y + side[1] * rnd.uniform(-1, 1), rnd.uniform(3.0, 4.6), back, (rnd.uniform(0.8, 1.8), rnd.uniform(1.8, 3.0)))
            if rnd.random() < 0.6:
                off, out = rnd.uniform(-1.4, 1.4), rnd.uniform(0.5, 1.1)
                decal(rnd.choice(("Moss", "Wet", "Grime")), x + side[0] * off - back[0] * out, y + side[1] * off - back[1] * out, 0.02,
                      "floor", (rnd.uniform(1.4, 2.6), rnd.uniform(1.4, 2.6)), 0.25)
            if rnd.random() < 0.3:
                off = rnd.uniform(-1.4, 1.4)
                rubble = spawn(unreal.StaticMeshActor, f"Rubble_{count[0]:03d}", vec(x + side[0] * off - back[0] * 0.45, y + side[1] * off - back[1] * 0.45, -0.02),
                               unreal.Rotator(roll=0, pitch=0, yaw=rnd.uniform(0, 360)), folder="Wear")
                rubble.set_actor_scale3d(unreal.Vector(*[rnd.uniform(0.22, 0.42)] * 3))
                rubble.static_mesh_component.set_static_mesh(unreal.load_asset("/Game/Combat/Art/Bastion/Kit/SM_BA_RubblePile"))
                rubble.static_mesh_component.set_collision_profile_name("NoCollision")
                rubble.static_mesh_component.set_editor_property("can_ever_affect_navigation", False)
        elif name == "Stairs" and rnd.random() < 0.8:
            decal(rnd.choice(("Moss", "Grime")), x + rnd.uniform(-0.8, 0.8), y + rnd.uniform(0.5, 6), 1.5, "floor", (1.1, 1.5), 2.2)
    for _ in range(16):      # puddles in the courtyard
        decal("Wet", rnd.uniform(-16, 16), rnd.uniform(-20, 6), 0.02, "floor", (rnd.uniform(1.8, 3.6), rnd.uniform(1.6, 3.0)), 0.25)


def dress(spawn, vec, layout):
    dome = spawn(unreal.StaticMeshActor, "SkyDome", vec(0, 0, 0), folder="Look")
    dome.set_actor_scale3d(unreal.Vector(60, 60, 60))
    comp = dome.static_mesh_component
    comp.set_static_mesh(unreal.load_asset("/Engine/EngineSky/SM_SkySphere"))
    comp.set_material(0, unreal.load_asset(f"{ROOT}/M_BA_Sky"))
    comp.set_collision_profile_name("NoCollision")
    comp.set_cast_shadow(False)
    comp.set_editor_property("can_ever_affect_navigation", False)

    fire = EAL.load_blueprint_class(FLAME_BP)
    for i, item in enumerate(k for k in layout.kit if k["mesh"] == "SM_BA_Brazier"):
        a, (fx, fy, fz) = math.radians(item["yaw"]), FLAME_KIT
        x, y, z = item["pos"]
        spawn(fire, f"Flame_{i:02d}", vec(x + fx * math.cos(a) - fy * math.sin(a), y + fx * math.sin(a) + fy * math.cos(a), z + fz + 0.42),
              folder="Look")

    _wear(spawn, vec, layout)

    fog = spawn(unreal.ExponentialHeightFog, "Fog", vec(0, 0, 0), folder="Look").component
    fog.set_editor_property("fog_density", 0.034)
    fog.set_editor_property("fog_height_falloff", 0.05)
    fog.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(0.31, 0.115, 0.045))   # warm haze: near walls, far walls and towers separate
    fog.set_editor_property("fog_max_opacity", 0.86)
    fog.set_editor_property("start_distance", 2500.0)
    fog.set_editor_property("fog_cutoff_distance", 200000.0)      # keeps the clouds: the sky brings its own warm horizon

    volume = spawn(unreal.PostProcessVolume, "Look", vec(0, 0, 0), folder="Look")
    volume.set_editor_property("unbound", True)
    s = volume.get_editor_property("settings")
    for key, value in dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL, auto_exposure_bias=EXPOSURE,
                           auto_exposure_apply_physical_camera_exposure=False, bloom_intensity=0.45, bloom_threshold=1.0,
                           vignette_intensity=0.2, film_toe=0.38, film_slope=0.82, ambient_occlusion_intensity=0.7, ambient_occlusion_radius=120.0).items():
        s.set_editor_property("override_" + key, True)
        s.set_editor_property(key, value)
    volume.set_editor_property("settings", s)


EXPOSURE = 1.0
