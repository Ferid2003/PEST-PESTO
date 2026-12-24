"""Player characters: import the two bodies with their animations, then connect them to BP_Farmer.

Re-runnable. Needs the compiled PestPesto module. Stop Play first, then one step at a time in the editor:
    import import_player as p
    p.textures(); p.materials(); p.meshes("Marco"); p.meshes("Lucia"); p.looks()
    p.farmer()          # components on BP_Farmer
    p.inventory()       # BPC_Inventory becomes a child of the C++ inventory
    p.check()           # prints what is missing
Source files: unpack the output of Art/Blender/Characters/Player/Source/export.py into Unreal/SourceArt/Player, so that it holds
Marco/, Lucia/ and Textures/. The hand steps that remain are in Docs/Systems/Player_Inventory.md.
"""
import json
import os

import unreal

SRC = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "SourceArt/Player"
ROOT = "/Game/Characters/Player"
TEX, MAT = ROOT + "/Textures", ROOT + "/Materials"
CHARACTERS = ("Marco", "Lucia")
FARMER = "/Game/Farm/Blueprints/BP_Farmer"
INVENTORY = "/Game/Farm/Blueprints/BPC_Inventory"

EAL, MEL = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
BEL = unreal.BlueprintEditorLibrary
SDL = unreal.SubobjectDataBlueprintFunctionLibrary
MP = unreal.MaterialProperty
TC = unreal.TextureCompressionSettings

# material instance: (master, textures, numbers). The textures without a character in the name are shared.
SHARED = {
    "Boots": ("Cloth", dict(Base="Boots_D", Normal="Boots_N"), dict(Roughness=0.5, Fuzz=0.0)),
    "Straw": ("Cloth", dict(Base="Straw_D", Normal="Straw_N"), dict(Roughness=0.75, Fuzz=0.0)),
}
PER_CHARACTER = {
    "Skin": ("Skin", dict(Base="{0}_Skin_D"), dict(Roughness=0.55)),
    "Eyes": ("Skin", dict(Base="{0}_Eyes_D"), dict(Roughness=0.25, Scatter=0.0)),
    "Shirt": ("Cloth", dict(Base="{0}_Shirt_D", Normal="Cloth_N"), dict(Roughness=0.9, Fuzz=0.3)),
    "Trousers": ("Cloth", dict(Base="{0}_Trousers_D", Normal="Cloth_N"), dict(Roughness=0.88, Fuzz=0.3)),
    # 1.655 is 1 / 0.8 in linear colour: the detail texture's middle grey is 0.8, so the cloth keeps the player's exact colour
    "Apron": ("Tinted", dict(Base="Apron_Detail", Normal="Apron_N", Mask="Apron_Mask"), dict(Roughness=0.9, Fuzz=0.4, DetailGain=1.655)),
    "Scarf": ("Tinted", dict(Normal="Scarf_N", Mask="Scarf_Mask"), dict(Roughness=0.85, Fuzz=0.4, DetailGain=1.0)),
    "Hair": ("Hair", dict(Base="{0}_Hair_D"), dict(Roughness=0.55)),
    "Brows": ("Hair", dict(Base="{0}_Brows_D"), dict(Roughness=0.8)),
    "Lashes": ("Hair", dict(Base="{0}_Lashes_D"), dict(Roughness=0.8)),
}
MARCO_ONLY = {"Moustache": ("Skin", dict(Base="{0}_Moustache_D"), dict(Roughness=0.6, Scatter=0.0))}
WHITE = "/Engine/EngineResources/WhiteSquareTexture"


def _import(files, folder, options=None, factory=None):
    """files: {asset name: file}. Returns the loaded assets by name."""
    tasks = []
    for name, path in files.items():
        if not os.path.isfile(path):
            raise RuntimeError(f"Missing source file {path}")
        t = unreal.AssetImportTask()
        t.filename, t.destination_path, t.destination_name = path, folder, name
        t.automated = t.replace_existing = True
        t.save = False
        t.factory = factory()       # the newer importer writes this PC's full folder path into the asset
        if options:
            t.options = options
        tasks.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    out = {n: unreal.load_asset(f"{folder}/{n}") for n in files}
    missing = [n for n, a in out.items() if not a]
    if missing:
        raise RuntimeError(f"Import failed: {missing}")
    return out


def _asset(name, folder, cls, factory):
    path = f"{folder}/{name}"
    if EAL.does_asset_exist(path):
        return unreal.load_asset(path)
    return unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, cls, factory)


# ---------------------------------------------------------------- textures and materials

def textures():
    files = {os.path.splitext(f)[0]: f"{SRC}/Textures/{f}" for f in sorted(os.listdir(SRC + "/Textures")) if f.startswith("T_Player_")}
    # the baked apron and scarf colours are for Blender only: in the game each player has their own colour
    files = {n: f for n, f in files.items() if not n.endswith(("_Apron_D", "_Scarf_D"))}
    for name, tex in _import(files, TEX, factory=unreal.TextureFactory).items():
        normal, mask = name.endswith("_N"), name.endswith("_Mask")
        tex.set_editor_property("srgb", not (normal or mask))
        tex.set_editor_property("compression_settings", TC.TC_NORMALMAP if normal else TC.TC_MASKS if mask else TC.TC_DEFAULT)
        tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_CHARACTER_NORMAL_MAP if normal else unreal.TextureGroup.TEXTUREGROUP_CHARACTER)
        if normal:
            tex.set_editor_property("flip_green_channel", True)     # made for Blender (OpenGL), Unreal reads DirectX
        EAL.save_loaded_asset(tex, only_if_is_dirty=False)
    return len(files)


def _master(kind):
    """Cloth, Tinted (cloth in the player's colour), Skin or Hair."""
    mat = _asset(f"M_Player_{kind}", MAT, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(mat)
    mat.set_editor_property("used_with_skeletal_mesh", True)
    mat.set_editor_property("used_with_morph_targets", True)
    row = [0]

    def node(cls, **props):
        row[0] += 160
        n = MEL.create_material_expression(mat, getattr(unreal, "MaterialExpression" + cls), -300 - row[0] % 960, row[0] // 2)
        for k, v in props.items():
            n.set_editor_property(k, v)
        return n

    def link(src, dst, pin):
        a, out = src if isinstance(src, tuple) else (src, "")
        if not MEL.connect_material_expressions(a, out, dst, pin):
            raise RuntimeError(f"M_Player_{kind}: {a.get_name()}.{out} -> {pin}")

    def op(cls, a, b, alpha=None):
        n = node(cls)
        link(a, n, "A")
        link(b, n, "B")
        if alpha:
            link(alpha, n, "Alpha")
        return n

    def out(src, prop):
        a, pin = src if isinstance(src, tuple) else (src, "")
        if not MEL.connect_material_property(a, pin, prop):
            raise RuntimeError(f"M_Player_{kind}: output {prop}")

    def tex(name, asset, sampler):
        return node("TextureSampleParameter2D", parameter_name=name, texture=unreal.load_asset(asset), sampler_type=sampler)

    def number(name, value):
        return node("ScalarParameter", parameter_name=name, default_value=value)

    st = unreal.MaterialSamplerType
    base = tex("Base", WHITE, st.SAMPLERTYPE_COLOR)
    colour = (base, "RGB")
    if kind == "Tinted":
        tint = node("VectorParameter", parameter_name="Tint", default_value=unreal.LinearColor(0.014, 0.112, 0.098, 1))
        ivory = node("VectorParameter", parameter_name="Ivory", default_value=unreal.LinearColor(0.896, 0.775, 0.539, 1))
        mask = tex("Mask", f"{TEX}/T_Player_Apron_Mask", st.SAMPLERTYPE_MASKS)
        cloth = op("Multiply", op("Multiply", colour, number("DetailGain", 1.0)), tint)
        colour = op("LinearInterpolate", cloth, ivory, (mask, "R"))
    out(colour, MP.MP_BASE_COLOR)
    out(number("Roughness", 0.8), MP.MP_ROUGHNESS)
    if kind in ("Cloth", "Tinted"):
        mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_CLOTH)
        out(tex("Normal", f"{TEX}/T_Player_Cloth_N", st.SAMPLERTYPE_NORMAL), MP.MP_NORMAL)
        out(op("Multiply", colour, number("Fuzz", 0.3)), MP.MP_SUBSURFACE_COLOR)     # fuzz colour
        out(number("ClothAmount", 0.35), MP.MP_CUSTOM_DATA0)
        mat.set_editor_property("two_sided", True)
    elif kind == "Skin":
        mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_PREINTEGRATED_SKIN)
        warm = node("Constant3Vector", constant=unreal.LinearColor(1.0, 0.35, 0.2, 1))
        out(op("Multiply", op("Multiply", colour, warm), number("Scatter", 0.35)), MP.MP_SUBSURFACE_COLOR)
        opacity = node("Constant", r=0.6)
        out(opacity, MP.MP_OPACITY)
    else:
        mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
        mat.set_editor_property("two_sided", True)
        mat.set_editor_property("opacity_mask_clip_value", 0.35)
        mat.set_editor_property("dithered_lod_transition", True)
        out((base, "A"), MP.MP_OPACITY_MASK)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat, only_if_is_dirty=False)
    return mat


def materials():
    masters = {k: _master(k) for k in ("Cloth", "Tinted", "Skin", "Hair")}
    todo = [(f"MI_Player_{n}", spec, "") for n, spec in SHARED.items()]
    for who in CHARACTERS:
        todo += [(f"MI_Player_{who}_{n}", spec, who) for n, spec in {**PER_CHARACTER, **(MARCO_ONLY if who == "Marco" else {})}.items()]
    for name, (kind, maps, numbers), who in todo:
        mi = _asset(name, MAT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi, masters[kind])
        for param, tex in maps.items():
            texture = unreal.load_asset(f"{TEX}/T_Player_{tex.format(who)}")
            if not texture:
                raise RuntimeError(f"{name}: no texture {tex.format(who)}")
            MEL.set_material_instance_texture_parameter_value(mi, param, texture)
        for param, value in numbers.items():
            MEL.set_material_instance_scalar_parameter_value(mi, param, value)
        MEL.update_material_instance(mi)
        EAL.save_loaded_asset(mi, only_if_is_dirty=False)
    return len(todo)


# ---------------------------------------------------------------- meshes and animations

def _mesh_options(skeleton):
    o = unreal.FbxImportUI()
    o.automated_import_should_detect_type = False
    o.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH
    o.import_mesh = o.import_as_skeletal = True
    o.import_materials = o.import_textures = o.import_animations = False
    o.create_physics_asset = False
    o.skeleton = skeleton
    d = o.skeletal_mesh_import_data
    d.set_editor_property("import_morph_targets", True)
    d.set_editor_property("use_t0_as_ref_pose", False)
    d.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    return o


def _animation_options(skeleton):
    o = unreal.FbxImportUI()
    o.automated_import_should_detect_type = False
    o.mesh_type_to_import = unreal.FBXImportType.FBXIT_ANIMATION
    o.import_mesh = o.import_materials = o.import_textures = False
    o.import_as_skeletal = o.import_animations = True
    o.skeleton = skeleton
    d = o.anim_sequence_import_data
    d.set_editor_property("animation_length", unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
    d.set_editor_property("import_bone_tracks", True)
    d.set_editor_property("use_default_sample_rate", False)
    d.set_editor_property("custom_sample_rate", 30)
    return o


def _fill_slots(mesh):
    """Gives every material slot the instance with its name. Reading the slots returns copies, so the whole list is written back."""
    slots = []
    for slot in mesh.get_editor_property("materials"):
        name = str(slot.get_editor_property("material_slot_name"))
        mi = unreal.load_asset(f"{MAT}/MI_{name[2:]}")
        if not mi:
            raise RuntimeError(f"{mesh.get_name()}: no instance for slot {name}")
        slot.set_editor_property("material_interface", mi)
        slots.append(slot)
    mesh.set_editor_property("materials", slots)
    if not all(s.get_editor_property("material_interface") for s in mesh.get_editor_property("materials")):
        raise RuntimeError(f"{mesh.get_name()}: material slots stayed empty")


def meshes(who):
    folder = f"{ROOT}/{who}"
    file = lambda n: f"{SRC}/{who}/{n}.fbx"
    skeleton_path = f"{folder}/SKEL_Player_{who}"
    skeleton = unreal.load_asset(skeleton_path) if EAL.does_asset_exist(skeleton_path) else None
    body_name, head_name = f"SK_Player_{who}_Body", f"SK_Player_{who}_Head"
    body = _import({body_name: file(body_name)}, folder, _mesh_options(skeleton), unreal.FbxFactory)[body_name]
    if not skeleton:
        skeleton = body.get_editor_property("skeleton")
        EAL.rename_loaded_asset(skeleton, skeleton_path)
    head = _import({head_name: file(head_name)}, folder, _mesh_options(skeleton), unreal.FbxFactory)[head_name]
    bones = set()
    for mesh in (body, head):
        _fill_slots(mesh)
        unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem).regenerate_lod(mesh, 3)
        EAL.save_loaded_asset(mesh, only_if_is_dirty=False)
        bones.add(mesh.get_editor_property("skeleton"))
    if len(bones) != 1:
        raise RuntimeError(f"{who}: the head has its own skeleton")
    EAL.save_loaded_asset(skeleton, only_if_is_dirty=False)

    with open(f"{SRC}/{who}/clips.json") as f:
        clips = json.load(f)
    names = {f"A_Player_{who}_{c}": file(f"A_Player_{who}_{c}") for c in clips}
    for name, anim in _import(names, f"{folder}/Animations", _animation_options(skeleton), unreal.FbxFactory).items():
        wanted = clips[name.rsplit(f"{who}_", 1)[1]]["seconds"]
        if abs(anim.get_play_length() - wanted) > 0.05:
            raise RuntimeError(f"{name} is {anim.get_play_length():.2f} s long, expected {wanted}")
        EAL.save_loaded_asset(anim, only_if_is_dirty=False)
    b = body.get_bounds()
    return f"{who}: {len(names)} clips, body half size {b.box_extent}"


def looks():
    """One UPestPlayerLook per character, which is all the C++ body component needs."""
    out = []
    for who in CHARACTERS:
        factory = unreal.DataAssetFactory()
        factory.set_editor_property("data_asset_class", unreal.PestPlayerLook)
        look = _asset(f"DA_Player_{who}", ROOT, unreal.PestPlayerLook, factory)
        with open(f"{SRC}/{who}/clips.json") as f:
            clips = json.load(f)
        look.set_editor_property("display_name", unreal.Text(who))
        look.set_editor_property("body", unreal.load_asset(f"{ROOT}/{who}/SK_Player_{who}_Body"))
        look.set_editor_property("head", unreal.load_asset(f"{ROOT}/{who}/SK_Player_{who}_Head"))
        look.set_editor_property("clips", {c: unreal.load_asset(f"{ROOT}/{who}/Animations/A_Player_{who}_{c}") for c in clips})
        look.set_editor_property("clip_speed", {c: v["speed"] for c, v in clips.items() if "speed" in v})
        EAL.save_loaded_asset(look, only_if_is_dirty=False)
        out.append(look)
    return out


# ---------------------------------------------------------------- Blueprints

def _component(bp, name, cls):
    """The component template on a Blueprint, added when it isn't there yet."""
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    handles = sds.k2_gather_subobject_data_for_blueprint(bp)
    found = {str(SDL.get_variable_name(SDL.get_data(h))): h for h in handles}
    if name not in found:
        h, why = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=handles[0], new_class=cls, blueprint_context=bp))
        if not SDL.is_handle_valid(h):
            raise RuntimeError(f"{name}: {why}")
        sds.rename_subobject(h, unreal.Text(name))
        found[name] = h
    return SDL.get_object_for_blueprint(SDL.get_data(found[name]), bp)


def _compile(bp):
    if not BEL.compile_blueprint(bp):
        raise RuntimeError(f"{bp.get_name()} doesn't compile. It was not saved: open it and read the errors.")


def farmer():
    """BP_Farmer gets the body and movement, plus the farm work component once that class is compiled in."""
    bp = unreal.load_asset(FARMER)
    body = _component(bp, "PlayerBody", unreal.PestPlayerBodyComponent)
    body.set_editor_property("looks", [unreal.load_asset(f"{ROOT}/DA_Player_{who}") for who in CHARACTERS])
    body.set_editor_property("old_body", ["Rig", "BodyMesh"])  # empty until now, so the old farmer stayed visible without a look
    _component(bp, "PlayerMove", unreal.PestPlayerMoveComponent)
    added = ["PlayerBody", "PlayerMove"]
    # the restaurant adds its own PestChefComponent to every player controller, so that one doesn't belong here
    if hasattr(unreal, "PestFarmWorkComponent"):
        _component(bp, "FarmWork", unreal.PestFarmWorkComponent)
        added.append("FarmWork")
    _compile(bp)
    EAL.save_loaded_asset(bp, only_if_is_dirty=False)
    return added


# the C++ parent has these under the same names, so every Blueprint that calls them keeps working
OLD_FUNCTIONS = ("AddItem", "GetSelectedItem", "ConsumeSelected", "ConsumeSlot", "ClickSlot", "ReturnCursor", "CycleSelected", "IsSeed", "CountOf",
                 "RemoveItem", "RemoveAllOf", "HasIngredients", "RemoveIngredients", "StackOf", "CategoryOf", "TabName", "SlotMatchesTab", "InitFromData")


def _start_items(inventory_defaults):
    return {name: list(inventory_defaults.get_editor_property(name)) for name in ("SlotItem", "SlotCount")}


def inventory(start=None):
    """start: the slot defaults, only for a second run after old variables were removed by hand (the first run prints them).
    BPC_Inventory keeps its name, GameData and the start items, which are the default values of its slots. Everything else comes from UPestInventoryComponent."""
    bp = unreal.load_asset(INVENTORY)
    default = lambda: unreal.get_default_object(BEL.generated_class(bp))
    data = default().get_editor_property("GameData")
    if not data:
        raise RuntimeError("BPC_Inventory has no GameData to keep. Nothing was changed.")
    start = start or _start_items(default())
    for name in OLD_FUNCTIONS:
        BEL.remove_function_graph(bp, name)
    BEL.remove_unused_variables(bp)
    # the C++ parent reads GameData by name, so no graph uses it and the line above may have removed it too
    if "GameData" not in [str(n) for n in BEL.list_member_variable_names(bp, False)]:
        BEL.add_member_variable(bp, "GameData", BEL.get_object_reference_type(data.get_class()))
    left = [str(n) for n in BEL.list_member_variable_names(bp, False) if str(n) != "GameData"]
    if left:
        raise RuntimeError(f"Remove these variables by hand, the C++ parent has them: {left}. Then run inventory(start={start}).")
    BEL.reparent_blueprint(bp, unreal.PestInventoryComponent)
    _compile(bp)
    default().set_editor_property("GameData", data)
    for name, values in start.items():
        default().set_editor_property(name, values)
    bp.modify()
    _compile(bp)
    if default().get_editor_property("GameData") != data or _start_items(default()) != start:
        raise RuntimeError("BPC_Inventory lost its GameData or start items. Reload the asset without saving.")
    EAL.save_loaded_asset(bp, only_if_is_dirty=False)
    return str(BEL.get_blueprint_parent_class(bp))


def check():
    out = []
    for who in CHARACTERS:
        look = unreal.load_asset(f"{ROOT}/DA_Player_{who}")
        if not look:
            out.append(f"no look for {who}")
            continue
        clips = look.get_editor_property("clips")
        out += [f"{who}: no clip {c}" for c, a in clips.items() if not a]
        out.append(f"{who}: {len(clips)} clips, speeds {dict(look.get_editor_property('clip_speed'))}")
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    bp = unreal.load_asset(FARMER)
    out.append("BP_Farmer: " + ", ".join(sorted({str(SDL.get_variable_name(SDL.get_data(h))) for h in sds.k2_gather_subobject_data_for_blueprint(bp)})))
    return out
