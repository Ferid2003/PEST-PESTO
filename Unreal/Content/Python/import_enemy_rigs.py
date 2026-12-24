"""Rigged enemies: textures, materials, skeletal meshes, clips, one PestEnemyLook per kind, and the body component.

Needs the compiled PestPesto module. Stop Play first, then in the editor's Python console, one step at a time:
  import import_enemy_rigs as r
  r.textures(); r.materials(); r.meshes(); r.clips(); r.sounds(); r.looks(); r.component(); r.report()
Every step can run again. Source files: copy Art/Blender/Combat/Enemies/<Name>/ (SK_*.fbx, Anims, Textures) and
Rig/rigs.json to SourceArt/Combat/Enemies, or set SRC. Then write the graphs in Scripts/enemy_body_blueprint.dsl.
"""
import glob
import json
import os

import unreal

from bastion_materials import Graph

SRC = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "SourceArt/Combat/Enemies"
ROOT = "/Game/Combat/Art/EnemyRigs"
AUDIO = "/Game/Combat/Audio"
BP = "/Game/Combat/Blueprints/BP_EnemyBase"
KINDS = ("Gnawling", "Sporemaw", "Husk", "BroodTyrant")          # the order of Kind in the Blueprint and in C++
TEXTURE_SIZE = 2048                                              # sources are 4K, this caps what the game loads
LODS = 4
MEL, EAL = unreal.MaterialEditingLibrary, unreal.EditorAssetLibrary
MP = unreal.MaterialProperty


def _facts():
    with open(f"{SRC}/rigs.json", encoding="utf-8") as f:
        return json.load(f)


def _import(filename, folder, name, options=None, factory=None):
    task = unreal.AssetImportTask()
    task.filename, task.destination_path, task.destination_name = filename, folder, name
    task.automated = task.replace_existing = True
    task.save = False
    if options:
        task.options = options
    if factory:
        task.factory = factory
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    asset = unreal.load_asset(f"{folder}/{name}")
    if not asset:
        raise RuntimeError(f"{name} did not import from {filename}")
    return asset


def _asset(name, folder, cls, factory):
    path = f"{folder}/{name}"
    if EAL.does_asset_exist(path):
        return unreal.load_asset(path)
    return unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, cls, factory)


def textures():
    c = unreal.TextureCompressionSettings
    for kind in KINDS:
        for suffix, srgb, packing in (("BC", True, c.TC_DEFAULT), ("N", False, c.TC_NORMALMAP), ("ORM", False, c.TC_MASKS), ("E", True, c.TC_DEFAULT)):
            name = f"T_Enemy_{kind}_{suffix}"
            t = _import(f"{SRC}/{kind}/Textures/{name}.png", f"{ROOT}/{kind}", name, factory=unreal.TextureFactory())
            t.set_editor_property("srgb", srgb)
            t.set_editor_property("compression_settings", packing)
            t.set_editor_property("flip_green_channel", suffix == "N")          # baked for OpenGL
            t.set_editor_property("max_texture_size", TEXTURE_SIZE)
            EAL.save_loaded_asset(t, only_if_is_dirty=False)


def materials():
    """M_EnemyRig: the baked maps, a green glow the attacks swell, and a warm flash when hit."""
    mat = _asset("M_EnemyRig", ROOT, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(mat)
    for flag in ("used_with_skeletal_mesh", "used_with_nanite"):
        mat.set_editor_property(flag, True)
    g = Graph(mat)

    def sample(name, suffix, kind):
        return g.node("TextureSampleParameter2D", parameter_name=name, texture=unreal.load_asset(f"{ROOT}/Gnawling/T_Enemy_Gnawling_{suffix}"), sampler_type=kind)

    def scalar(name, value):
        return g.node("ScalarParameter", parameter_name=name, default_value=value)

    s = unreal.MaterialSamplerType
    orm = sample("ORM", "ORM", s.SAMPLERTYPE_MASKS)
    warm = g.node("Constant3Vector", constant=unreal.LinearColor(1.0, 0.32, 0.12))
    glow = g.mul(g.mul(sample("Emissive", "E", s.SAMPLERTYPE_COLOR), scalar("EmissiveStrength", 6.0)), scalar("Glow", 1.0))
    flash = g.mul(warm, g.mul(scalar("Flash", 0.0), scalar("FlashStrength", 0.35)))
    for source, target in (((sample("BaseColor", "BC", s.SAMPLERTYPE_COLOR), "RGB"), MP.MP_BASE_COLOR), ((sample("Normal", "N", s.SAMPLERTYPE_NORMAL), "RGB"), MP.MP_NORMAL),
                           ((orm, "R"), MP.MP_AMBIENT_OCCLUSION), ((orm, "G"), MP.MP_ROUGHNESS), ((orm, "B"), MP.MP_METALLIC), ((g.add(glow, flash), ""), MP.MP_EMISSIVE_COLOR)):
        if not MEL.connect_material_property(source[0], source[1], target):
            raise RuntimeError(f"M_EnemyRig: could not connect {target}")
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat, only_if_is_dirty=False)
    for kind in KINDS:
        mi = _asset(f"MI_EnemyRig_{kind}", f"{ROOT}/{kind}", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi, mat)
        for name, suffix in (("BaseColor", "BC"), ("Normal", "N"), ("ORM", "ORM"), ("Emissive", "E")):
            MEL.set_material_instance_texture_parameter_value(mi, name, unreal.load_asset(f"{ROOT}/{kind}/T_Enemy_{kind}_{suffix}"))
        EAL.save_loaded_asset(mi, only_if_is_dirty=False)


def _legacy_fbx():
    """The options below belong to the classic FBX importer."""
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")


def meshes():
    _legacy_fbx()
    for kind in KINDS:
        o = unreal.FbxImportUI()
        o.import_mesh = o.import_as_skeletal = o.create_physics_asset = True
        o.import_materials = o.import_textures = o.import_animations = False
        o.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH
        data = o.skeletal_mesh_import_data
        data.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
        data.normal_generation_method = unreal.FBXNormalGenerationMethod.MIKK_T_SPACE
        data.use_t0_as_ref_pose = False
        name = f"SK_Enemy_{kind}"
        mesh = _import(f"{SRC}/{kind}/{name}.fbx", f"{ROOT}/{kind}", name, o)
        slots = mesh.materials
        for i in range(len(slots)):                                             # reading a slot gives a copy
            slot = slots[i]
            slot.material_interface = unreal.load_asset(f"{ROOT}/{kind}/MI_EnemyRig_{kind}")
            slots[i] = slot
        mesh.set_editor_property("materials", slots)
        unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem).regenerate_lod(mesh, LODS, False, False)
        EAL.save_loaded_asset(mesh, only_if_is_dirty=False)
        EAL.save_directory(f"{ROOT}/{kind}", only_if_is_dirty=True)


def clips():
    _legacy_fbx()
    for kind in KINDS:
        skeleton = unreal.load_asset(f"{ROOT}/{kind}/SK_Enemy_{kind}").skeleton
        for path in sorted(glob.glob(f"{SRC}/{kind}/Anims/A_{kind}_*.fbx")):
            o = unreal.FbxImportUI()
            o.import_mesh = o.import_materials = o.import_textures = False
            o.import_as_skeletal = o.import_animations = True
            o.mesh_type_to_import = unreal.FBXImportType.FBXIT_ANIMATION
            o.skeleton = skeleton
            o.anim_sequence_import_data.animation_length = unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME
            name = os.path.splitext(os.path.basename(path))[0]
            EAL.save_loaded_asset(_import(path, f"{ROOT}/{kind}/Anims", name, o), only_if_is_dirty=False)


def sounds():
    for path in sorted(glob.glob(f"{SRC}/Audio/S_Enemy_*.wav")):
        EAL.save_loaded_asset(_import(path, AUDIO, os.path.splitext(os.path.basename(path))[0]), only_if_is_dirty=False)


# Cue: (sound, volume, pitch). Heavier kinds play the same sound lower and louder.
SOUNDS = {
    "Windup.Bite": ("S_Enemy_Growl", 0.5, 1.5), "Windup.Leap": ("S_Enemy_Growl", 0.8, 1.35), "Windup.Spit": ("S_Enemy_Growl", 0.8, 1.1),
    "Windup.Cleave": ("S_Enemy_Growl", 1.2, 0.9), "Windup.Slam": ("S_Enemy_Roar", 1.1, 1.1), "Windup.Charge": ("S_Enemy_Roar", 1.5, 1.0), "Windup.Summon": ("S_Enemy_Roar", 1.6, 0.8),
    "Act.Bite": ("S_Melee", 0.8, 1.3), "Act.Leap": ("S_Melee", 0.6, 1.1), "Act.Cleave": ("S_Melee", 1.2, 0.8), "Act.Slam": ("S_Enemy_Slam", 1.4, 1.0), "Act.Spit": ("S_Enemy_Spit", 1.0, 1.0),
    "Step": ("S_Enemy_Step", 1.0, 1.0), "Land": ("S_Enemy_Slam", 0.7, 1.2),
}
STEPS = {"Gnawling": ("S_Enemy_Scuttle", 0.35, 1.0), "Sporemaw": ("S_Enemy_Scuttle", 0.55, 0.7), "Husk": ("S_Enemy_Step", 0.7, 1.0), "BroodTyrant": ("S_Enemy_Step", 1.3, 0.75)}
PITCH = {"Gnawling": 1.15, "Sporemaw": 1.0, "Husk": 0.85, "BroodTyrant": 0.65}


def looks():
    facts = _facts()

    def spot(d, radius=15.0):
        w = unreal.PestWeakSpot()
        w.set_editor_property("bone", d["bone"])
        w.set_editor_property("centre", unreal.Vector(*d["centre"]))
        w.set_editor_property("radius", d.get("radius", radius))
        return w

    for kind in KINDS:
        f = facts[kind]
        factory = unreal.DataAssetFactory()
        factory.set_editor_property("data_asset_class", unreal.PestEnemyLook)
        look = _asset(f"DA_EnemyLook_{kind}", ROOT, unreal.PestEnemyLook, factory)
        look.set_editor_property("mesh", unreal.load_asset(f"{ROOT}/{kind}/SK_Enemy_{kind}"))
        found = {c: unreal.load_asset(f"{ROOT}/{kind}/Anims/A_{kind}_{c}") for c in f["clips"]}
        missing = [c for c, a in found.items() if not a]
        if missing:
            raise RuntimeError(f"{kind}: no clips {missing}")
        look.set_editor_property("clips", found)
        look.set_editor_property("clip_speeds", {c: float(d["speed"]) for c, d in f["clips"].items() if d["speed"]})
        legs = []
        for upper, lower, foot in f["legs"]:
            leg = unreal.PestLeg()
            for prop, bone in (("upper", upper), ("lower", lower), ("foot", foot)):
                leg.set_editor_property(prop, bone)
            legs.append(leg)
        look.set_editor_property("legs", legs)
        look.set_editor_property("look_bones", f["look"])
        look.set_editor_property("weak_spots", [spot(w) for w in f["weak"]])
        look.set_editor_property("muzzle", spot(f["muzzle"]))
        look.set_editor_property("height", float(f["height"]))
        look.set_editor_property("tilts", f["tilt"])
        cues = {}
        for cue, (sound, volume, pitch) in {**SOUNDS, "Step": STEPS[kind]}.items():
            asset = unreal.load_asset(f"{AUDIO}/{sound}")
            if not asset:
                unreal.log_warning(f"{kind}: no sound {sound} for {cue}")
                continue
            s = unreal.PestEnemySound()
            s.set_editor_property("sound", asset)
            s.set_editor_property("volume", volume)
            s.set_editor_property("pitch", pitch if cue == "Step" else pitch * PITCH[kind])
            cues[cue] = s
        look.set_editor_property("sounds", cues)
        EAL.save_loaded_asset(look, only_if_is_dirty=False)


def component():
    """Adds the PestEnemyBody component, named Body, to BP_EnemyBase and gives it the four looks."""
    bp = unreal.load_asset(BP)
    sds, sdl = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem), unreal.SubobjectDataBlueprintFunctionLibrary
    handles = lambda: {str(sdl.get_variable_name(sdl.get_data(h))): h for h in sds.k2_gather_subobject_data_for_blueprint(bp)}
    if "Body" not in handles():
        root = sds.k2_gather_subobject_data_for_blueprint(bp)[0]
        h, fail = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=root, new_class=unreal.PestEnemyBody, blueprint_context=bp))
        if not sdl.is_handle_valid(h):
            raise RuntimeError(f"Body: {fail}")
        sds.rename_subobject(h, unreal.Text("Body"))
    body = sdl.get_object_for_blueprint(sdl.get_data(handles()["Body"]), bp)
    body.set_editor_property("looks", [unreal.load_asset(f"{ROOT}/DA_EnemyLook_{k}") for k in KINDS])
    EAL.save_loaded_asset(bp, only_if_is_dirty=False)


def nanite(on=True):
    """Optional: compare frame times with and without before keeping it."""
    for kind in KINDS:
        mesh = unreal.load_asset(f"{ROOT}/{kind}/SK_Enemy_{kind}")
        settings = mesh.get_editor_property("nanite_settings")
        settings.enabled = on
        mesh.set_editor_property("nanite_settings", settings)
        EAL.save_loaded_asset(mesh, only_if_is_dirty=False)


def report():
    """Sizes and facing against rigs.json. Everything should say ok."""
    for kind, f in _facts().items():
        mesh = unreal.load_asset(f"{ROOT}/{kind}/SK_Enemy_{kind}")
        b = mesh.get_bounds().box_extent
        tall = b.z * 2
        n = len(glob.glob(f"{SRC}/{kind}/Anims/*.fbx"))
        got = len([c for c in f["clips"] if EAL.does_asset_exist(f"{ROOT}/{kind}/Anims/A_{kind}_{c}")])
        good = abs(tall - f["height"]) < 0.35 * f["height"] and got == len(f["clips"]) == n
        unreal.log(f"{kind}: {'ok' if good else 'CHECK'} height {tall:.0f} of {f['height']:.0f} cm, extent x {b.x:.0f} y {b.y:.0f}, clips {got}/{len(f['clips'])}, physics {bool(mesh.physics_asset)}")
