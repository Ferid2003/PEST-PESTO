"""Combat guns: import the moving gun parts and set up their components on BP_CombatCharacter.

Re-runnable. Stop Play first, then run one step at a time in the editor:
    import combat_gun_parts as g; g.import_parts(); g.setup_components(); g.setup_input()
Source meshes come from Scripts/export_gun_parts.py. The animation lives in BP_CombatCharacter.UpdateViewModel.
"""
import unreal

SRC = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "SourceArt/Combat/Guns/Parts"
GUNS = "/Game/Combat/Art/Guns"
DEST = GUNS + "/Parts"
BP = "/Game/Combat/Blueprints/BP_CombatCharacter"
INPUT = "/Game/Combat/Input"
PARTS = {
    "Warden": ["Body", "Cylinder"], "Hornet": ["Body", "Mag", "Bolt"], "Maw": ["Body", "Barrels", "Shells"],
    "MawBasilisk": ["Body", "Barrels", "Shells"], "Heron": ["Body", "Battery", "Charger"],
}
# component: (parent, mesh, pivot in the gun model's space). The model faces -X, left is +Y.
COMPONENTS = {
    "P0_Cylinder": ("W0_Model", "SM_Warden_Cylinder", (0, 1.2, .2)),
    "P1_Mag": ("W1_Model", "SM_Hornet_Mag", (0, 0, 0)),
    "P1_Bolt": ("W1_Model", "SM_Hornet_Bolt", (0, 0, 0)),
    "P2_Barrels": ("W2_Model", "SM_Maw_Barrels", (-2.5, 0, -.4)),
    "P2_Shells": ("P2_Barrels", "SM_Maw_Shells", (0, 0, 0)),
    "P3_Battery": ("W3_Model", "SM_Heron_Battery", (0, 0, 0)),
    "P3_Charger": ("W3_Model", "SM_Heron_Charger", (0, 0, 0)),
}
BODIES = {"W0_Model": "SM_Warden_Body", "W1_Model": "SM_Hornet_Body", "W2_Model": "SM_Maw_Body", "W3_Model": "SM_Heron_Body"}

EAL = unreal.EditorAssetLibrary
SDL = unreal.SubobjectDataBlueprintFunctionLibrary


def import_parts():
    tasks = []
    for gun, parts in PARTS.items():
        for part in parts:
            t = unreal.AssetImportTask()
            t.filename = f"{SRC}/SM_{gun}_{part}.fbx"
            t.destination_path = DEST
            t.automated = t.replace_existing = True
            t.save = False
            o = unreal.FbxImportUI()
            o.import_mesh, o.import_as_skeletal = True, False
            o.import_materials = o.import_textures = o.import_animations = False
            o.static_mesh_import_data.combine_meshes = True
            o.static_mesh_import_data.auto_generate_collision = False
            o.static_mesh_import_data.generate_lightmap_u_vs = False
            t.options = o
            tasks.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    out = []
    for gun, parts in PARTS.items():
        for part in parts:
            m = unreal.load_asset(f"{DEST}/SM_{gun}_{part}")
            if not m:
                out.append(f"MISSING SM_{gun}_{part}")
                continue
            names = []
            for i, s in enumerate(m.static_materials):
                mat = f"{GUNS}/SM_Combat_{gun}_Draft/{s.material_slot_name}"
                names.append(str(s.material_slot_name))
                if EAL.does_asset_exist(mat):
                    m.set_material(i, unreal.load_asset(mat))
                else:
                    out.append(f"no material {mat}")
            EAL.save_loaded_asset(m, only_if_is_dirty=False)
            b = m.get_bounding_box()
            out.append(f"{m.get_name()} {tuple(round(v, 1) for v in b.min.to_tuple())} {tuple(round(v, 1) for v in b.max.to_tuple())} {names}")
    return out


def setup_components():
    bp = unreal.load_asset(BP)
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    handles = lambda: {str(SDL.get_variable_name(SDL.get_data(h))): h for h in sds.k2_gather_subobject_data_for_blueprint(bp)}

    def comp(name, parent, cls, loc=(0, 0, 0), yaw=0.0, mesh=None):
        hs = handles()
        h = hs.get(name)
        if h is None:
            h, fail = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=hs[parent], new_class=cls, blueprint_context=bp))
            if not SDL.is_handle_valid(h):
                raise RuntimeError(f"{name}: {fail}")
            sds.rename_subobject(h, unreal.Text(name))
        o = SDL.get_object_for_blueprint(SDL.get_data(h), bp)
        o.set_editor_property("relative_location", unreal.Vector(*loc))
        o.set_editor_property("relative_rotation", unreal.Rotator(pitch=0, yaw=yaw, roll=0))
        if cls is unreal.StaticMeshComponent:
            if mesh:
                o.set_editor_property("static_mesh", unreal.load_asset(f"{DEST}/{mesh}"))
            o.set_editor_property("only_owner_see", True)
            o.set_editor_property("cast_shadow", False)
            o.set_collision_profile_name("NoCollision")
        return o

    for name, mesh in BODIES.items():
        SDL.get_object_for_blueprint(SDL.get_data(handles()[name]), bp).set_editor_property("static_mesh", unreal.load_asset(f"{DEST}/{mesh}"))
    for name, (parent, mesh, pivot) in COMPONENTS.items():
        comp(name, parent, unreal.StaticMeshComponent, pivot, 0.0, mesh)
    # Slot 5, the automatic rifle. The model is added when the pack is imported.
    comp("W4", "ViewModel", unreal.SceneComponent, (26, 13, -21))
    comp("W4_Model", "W4", unreal.StaticMeshComponent)
    comp("M4", "W4", unreal.SceneComponent, (45, 0, 3))
    EAL.save_loaded_asset(bp, only_if_is_dirty=False)
    return sorted(k for k in handles() if k[:2] in ("W4", "M4") or k[:1] == "P")


def setup_input():
    path = f"{INPUT}/IA_CWeap5"
    if not EAL.does_asset_exist(path):
        EAL.duplicate_asset(f"{INPUT}/IA_CWeap4", path)
        EAL.save_asset(path, only_if_is_dirty=False)
    ia, imc = unreal.load_asset(path), unreal.load_asset(f"{INPUT}/IMC_Combat")
    maps = lambda: imc.get_editor_property("default_key_mappings").get_editor_property("mappings")
    if not any(m.action == ia for m in maps()):
        key = unreal.Key()
        key.import_text("Five")
        imc.map_key(ia, key)
        EAL.save_loaded_asset(imc, only_if_is_dirty=False)
    return [f"{m.key.export_text()} {m.action.get_name()} {[type(x).__name__ for x in m.modifiers]}" for m in maps()]
