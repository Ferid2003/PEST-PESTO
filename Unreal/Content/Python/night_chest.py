"""The Night Chest gets a real model: BP_RewardChest was built from engine shapes.

    import night_chest as n
    n.assets()        meshes, textures and material (first time, or after a change to the source files)
    n.blueprint()     puts them into BP_RewardChest, for every map that has one. Back the Blueprint up first

Re-runnable. Stop Play first. Source: Art/Blender/Combat/NightChest (Poly Haven, CC0), files in SourceArt/Combat/NightChest.
The front of the chest is +X. BP_RewardChest keeps all its logic: only meshes, places and visibility change.
"""
import unreal

import bastion_materials as bm

ROOT = "/Game/Combat/Art/NightChest"
CHEST = "/Game/Combat/Blueprints/BP_RewardChest"
SRC = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "SourceArt/Combat/NightChest"
HINGE = unreal.Vector(-29.6, 0, 48.6)          # printed by night_chest.py in Art/Blender
OLD_PARTS = ("Bands", "Lock", "Beam", "Halo")  # engine shapes that the model replaces
EAL, MEL, MP = bm.EAL, bm.MEL, bm.MP


def _import(filename, name, setup):
    task = unreal.AssetImportTask()
    task.filename, task.destination_path, task.destination_name = f"{SRC}/{filename}", ROOT, name
    task.automated = task.replace_existing = True
    task.save = False
    setup(task)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    asset = unreal.load_asset(f"{ROOT}/{name}")
    if not asset:
        raise RuntimeError(f"{filename} did not import")
    return asset


def _texture(kind, compression):
    def setup(task):
        task.factory = unreal.TextureFactory()
    tex = _import(f"treasure_chest_{kind}_2k.jpg", f"T_NightChest_{kind}", setup)
    tex.set_editor_property("srgb", kind == "diff")
    tex.set_editor_property("compression_settings", compression)
    EAL.save_loaded_asset(tex, only_if_is_dirty=False)
    return tex


def _mesh(name, material):
    def setup(task):
        ui = unreal.FbxImportUI()
        ui.import_mesh = True
        ui.import_materials = ui.import_textures = ui.import_as_skeletal = False
        ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
        data = ui.static_mesh_import_data
        data.combine_meshes = True
        data.auto_generate_collision = data.generate_lightmap_u_vs = False
        data.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
        task.options = ui
    mesh = _import(f"{name}.fbx", name, setup)
    subsystem = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    nanite = mesh.get_editor_property("nanite_settings")
    nanite.enabled = True
    subsystem.set_nanite_settings(mesh, nanite, apply_changes=True)
    subsystem.remove_collisions(mesh)
    subsystem.add_simple_collisions(mesh, unreal.ScriptCollisionShapeType.BOX)
    mesh.set_material(0, material)
    EAL.save_loaded_asset(mesh, only_if_is_dirty=False)


def assets():
    tc, st = unreal.TextureCompressionSettings, unreal.MaterialSamplerType
    diff = _texture("diff", tc.TC_DEFAULT)
    normal = _texture("nor_dx", tc.TC_NORMALMAP)
    arm = _texture("arm", tc.TC_MASKS)

    path = f"{ROOT}/M_NightChest"
    mat = unreal.load_asset(path) if EAL.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        "M_NightChest", ROOT, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(mat)
    mat.set_editor_property("used_with_nanite", True)
    g = bm.Graph(mat)
    colour = g.node("TextureSample", texture=diff, sampler_type=st.SAMPLERTYPE_COLOR)
    relief = g.node("TextureSample", texture=normal, sampler_type=st.SAMPLERTYPE_NORMAL)
    masks = g.node("TextureSample", texture=arm, sampler_type=st.SAMPLERTYPE_MASKS)
    g.out((colour, "RGB"), MP.MP_BASE_COLOR)
    g.out((relief, "RGB"), MP.MP_NORMAL)
    for pin, target in (("R", MP.MP_AMBIENT_OCCLUSION), ("G", MP.MP_ROUGHNESS), ("B", MP.MP_METALLIC)):
        g.out((masks, pin), target)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat, only_if_is_dirty=False)

    for name in ("SM_NightChest_Body", "SM_NightChest_Lid"):
        _mesh(name, mat)


def blueprint():
    bp = unreal.load_asset(CHEST)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    system = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    part = {str(lib.get_variable_name(lib.get_data(h))): lib.get_object_for_blueprint(lib.get_data(h), bp)
            for h in system.k2_gather_subobject_data_for_blueprint(bp)}
    missing = [n for n in ("Base", "Lid", "Label", *OLD_PARTS) if n not in part]
    if missing:
        raise RuntimeError(f"BP_RewardChest has no {missing}. Read the Blueprint again before changing it")

    one, straight = unreal.Vector(1, 1, 1), unreal.Rotator()
    for name, mesh, place in (("Base", "Body", unreal.Vector()), ("Lid", "Lid", HINGE)):
        comp = part[name]
        comp.set_editor_property("static_mesh", unreal.load_asset(f"{ROOT}/SM_NightChest_{mesh}"))
        comp.set_editor_property("override_materials", [])
        comp.set_editor_property("relative_location", place)
        comp.set_editor_property("relative_rotation", straight)
        comp.set_editor_property("relative_scale3d", one)
    for name in OLD_PARTS + ("Label",):         # hidden in game, so a SetVisibility in the graph can't bring them back
        part[name].set_editor_property("hidden_in_game", True)
        part[name].set_editor_property("visible", False)
    for name in OLD_PARTS:
        part[name].set_collision_profile_name("NoCollision")
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    EAL.save_loaded_asset(bp, only_if_is_dirty=False)
    unreal.log("Night Chest: check by eye that the lid turns up and back on its hinge, that E works from the front, and that the light still shows")
