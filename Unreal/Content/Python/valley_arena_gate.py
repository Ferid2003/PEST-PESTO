"""The way from L_Valley to the arena: a stone portal in the nave of the ruined chapel, and the Night Chest by its steps.

Re-runnable. Stop Play first, run night_chest.py once (the chest's model), then: import valley_arena_gate; valley_arena_gate.build()
Only adds actors tagged ArenaPortal (and replaces them on the next run). Terrain, planting, rocks, lights and
buildings of the valley are not touched. L_Valley stays on the owner's PC, so run this on the local map.
The gate logic is BP_ArenaGate: without a day/night clock in the map it is always open.
"""
import unreal

import bastion_materials as bm

MAP, ARENA = "/Game/Valley/Maps/L_Valley", "/Game/Combat/Maps/L_Arena_Bastion"
ROOT = "/Game/Combat/Art/Portal"
KIT = "/Game/Combat/Art/Bastion/Kit/SM_BA_"
GAME_MODE = "/Game/Farm/Blueprints/BP_FarmGameMode"
GATE = "/Game/Combat/Blueprints/BP_ValleyGate"
CHEST = "/Game/Combat/Blueprints/BP_RewardChest"
TAG = "ArenaPortal"
# Plan metres (east, north, up). The chapel door, the nave and the portal share the axis x = 68.
FLOOR, PORTAL, DOOR_STEP = 7.66, (68.0, 62.0), 55.55
STARTS = ((66.4, 44.5), (69.6, 44.5), (66.4, 42.3), (69.6, 42.3))      # the open lawn, facing the portal
RUBBLE = ((64.5, 53.9, 75, 0.75), (71.9, 53.8, 310, 0.9))        # beside the steps; the nave has its own in SM_VC_Debris
CHAPEL_STONE = {"Trim": (2.85, 2.75, 2.62), "Stone": (1.65, 1.48, 1.28)}     # the pale limestone of the ruin
CHEST_AT, CHEST_YAW = (71.1, 51.7), 112.0      # on the lawn right of the steps, turned to the path; clear of the way up
EAL, MEL, MP = bm.EAL, bm.MEL, bm.MP


def _vec(x, y, z):
    return unreal.Vector(x * 100, -y * 100, z * 100)


def _asset_material(name, root=ROOT):
    path = f"{root}/{name}"
    mat = unreal.load_asset(path) if EAL.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name, root, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(mat)
    return mat


def assets():
    """M_PortalSwirl, two stone instances in the colour of the chapel, and the gate Blueprint."""
    mat = _asset_material("M_PortalSwirl")
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
    g = bm.Graph(mat)
    swirl = g.custom(bm.NOISE_HLSL + """
float2 p = (UV - 0.5) * float2(3.3, 4.4); p.y += 0.25;
float r = length(p), a = atan2(p.y, p.x) + 2.6 / (r + 0.45) - T * 0.45;
float2 q = float2(cos(a), sin(a)) * r;
float n = F.n(float3(q * 1.7, T * 0.22)) * 0.5 + F.n(float3(q * 4.1, T * 0.35 + 7)) * 0.32 + F.n(float3(q * 9.5, T * 0.5 + 3)) * 0.18;
float arms = 0.5 + 0.5 * sin(a * 3 + n * 5);
float veins = pow(saturate(1 - abs(n - 0.5) * 5), 3);
float rim = smoothstep(0.75, 1.75, r);
return float3(saturate(n * n * 0.7 + arms * 0.22 * n), veins * (0.35 + 0.65 * arms), rim);""", "CMOT_FLOAT3",
                     UV=g.node("TextureCoordinate"), T=g.node("Time"))
    body, veins, rim = (g.one("ComponentMask", swirl, r=i == 0, g=i == 1, b=i == 2) for i in range(3))
    colour = g.vector("Color", (0.10, 1.0, 0.16, 1))
    light = g.add(g.add(g.mul(body, 0.22), g.mul(veins, 0.95)), g.mul(rim, 0.30))
    g.out(g.mul(g.mul(colour, light), g.scalar("Power", 1.05)), MP.MP_EMISSIVE_COLOR)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat, only_if_is_dirty=False)

    for kind, tint in CHAPEL_STONE.items():
        path = f"{ROOT}/MI_Portal{kind}"
        mi = unreal.load_asset(path) if EAL.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            f"MI_Portal{kind}", ROOT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mi.set_editor_property("parent", unreal.load_asset(f"{bm.ROOT}/MI_BA_{kind}"))
        MEL.set_material_instance_vector_parameter_value(mi, "Tint", unreal.LinearColor(*tint, 1))
        MEL.set_material_instance_scalar_parameter_value(mi, "PaleLow", 0.0)
        MEL.set_material_instance_scalar_parameter_value(mi, "Contrast", 1.0)
        MEL.set_material_instance_scalar_parameter_value(mi, "Moss", 0.6)
        MEL.update_material_instance(mi)
        EAL.save_loaded_asset(mi, only_if_is_dirty=False)
    gate_blueprint()


def _spawn(cls, label, pos, yaw=0.0, roll=0.0):
    actor = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(
        cls, pos, unreal.Rotator(roll=roll, pitch=0, yaw=yaw))
    actor.set_actor_label(label)
    actor.set_folder_path("Valley/Night quarter/Arena portal")
    actor.tags = [TAG]
    return actor


def _piece(mesh, label, pos, yaw=0.0, scale=(1, 1, 1)):
    actor = _spawn(unreal.StaticMeshActor, label, pos, yaw)
    actor.set_actor_scale3d(unreal.Vector(*scale))
    comp = actor.static_mesh_component
    comp.set_static_mesh(unreal.load_asset(KIT + mesh))
    for i, slot in enumerate(comp.static_mesh.static_materials):
        kind = str(slot.material_slot_name).replace("M_BA_", "")
        if kind in CHAPEL_STONE:
            comp.set_material(i, unreal.load_asset(f"{ROOT}/MI_Portal{kind}"))
    comp.set_collision_profile_name("NoCollision")
    return actor


def gate_blueprint():
    """BP_ValleyGate: BP_ArenaGate with a swirling surface in place of the wooden frame. The old posts only block."""
    if not EAL.does_asset_exist(GATE):
        factory = unreal.BlueprintFactory()
        factory.set_editor_property("parent_class", EAL.load_blueprint_class("/Game/Farm/Blueprints/BP_ArenaGate"))
        folder, name = GATE.rsplit("/", 1)
        unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, unreal.Blueprint, factory)
    bp = unreal.load_asset(GATE)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    system = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    part = {str(lib.get_variable_name(lib.get_data(h))): lib.get_object_for_blueprint(lib.get_data(h), bp)
            for h in system.k2_gather_subobject_data_for_blueprint(bp)}

    def put(name, **values):
        for key, value in values.items():
            part[name].set_editor_property(key, value)

    for name, side in (("PillarL", -205), ("PillarR", 205)):
        put(name, relative_location=unreal.Vector(0, side, 240), relative_scale3d=unreal.Vector(0.9, 0.9, 4.8), visible=False, cast_shadow=False)
    put("Lintel", relative_location=unreal.Vector(0, 0, 500), visible=False, cast_shadow=False)
    put("Label", visible=False)
    put("Portal", relative_location=unreal.Vector(0, 0, 220), relative_scale3d=unreal.Vector(0.06, 3.3, 4.4), cast_shadow=False,
        override_materials=[unreal.load_asset(f"{ROOT}/M_PortalSwirl")])
    put("Glow", relative_location=unreal.Vector(130, 0, 200), light_color=unreal.Color(r=70, g=255, b=90, a=255), attenuation_radius=750.0)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    defaults = unreal.get_default_object(EAL.load_blueprint_class(GATE))
    defaults.set_editor_property("ArenaMap", ARENA)
    defaults.set_editor_property("OpenColor", unreal.LinearColor(0.10, 1.0, 0.16, 1))
    EAL.save_loaded_asset(bp, only_if_is_dirty=False)


def _steps():
    """Up to the chapel door: 1.2 m over 2.1 m, with a hidden ramp to walk on."""
    length, rise = 2.07, 1.21
    _piece("StairsAltar", "Chapel steps", _vec(PORTAL[0], DOOR_STEP - length, FLOOR - rise + 0.01), scale=(0.93, 0.5, 1))
    slope = unreal.MathLibrary.deg_atan2(rise, length)
    size = (length * length + rise * rise) ** 0.5
    ramp = _spawn(unreal.StaticMeshActor, "Chapel steps ramp", _vec(PORTAL[0], DOOR_STEP - length / 2, FLOOR - rise / 2 - 0.12), roll=slope)
    ramp.set_actor_scale3d(unreal.Vector(3.7, size + 0.1, 0.2))
    ramp.static_mesh_component.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Cube"))
    ramp.set_actor_hidden_in_game(True)
    ramp.static_mesh_component.set_visibility(False)


def _ground(world, x, y):
    return unreal.SystemLibrary.line_trace_single(world, _vec(x, y, 30), _vec(x, y, -5), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
                                                  True, [], unreal.DrawDebugTrace.NONE, False).to_tuple()[4]


def _check_chest():
    """Before anything is touched: the chest has its model, and the map has no second one."""
    if not EAL.does_asset_exist("/Game/Combat/Art/NightChest/SM_NightChest_Lid"):
        raise RuntimeError("Run night_chest.assets() and night_chest.blueprint() first")
    others = [a.get_actor_label() for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
              if a.get_class().get_name() == "BP_RewardChest_C" and not a.actor_has_tag(TAG)]
    if others:
        raise RuntimeError(f"There is another Night Chest in the map: {others}")


def build():
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if levels.is_in_play_in_editor():
        raise RuntimeError("Stop Play first")
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if world.get_path_name().split(".")[0] != MAP:
        if not levels.load_level(MAP):
            raise RuntimeError(f"Could not open {MAP}")
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    _check_chest()
    old = [a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG)]
    if old:
        actors.destroy_actors(old)
    before = len(actors.get_all_level_actors())
    _piece("PortalArch", "Arena portal arch", _vec(*PORTAL, FLOOR - 0.02))
    _spawn(EAL.load_blueprint_class(GATE), "Arena portal gate", _vec(*PORTAL, FLOOR), yaw=90)
    _steps()
    for i, (x, y, yaw, size) in enumerate(RUBBLE):         # fallen stone ties the arch and the steps to the ruin
        _piece("RubblePile", f"Portal rubble {i + 1}", _vec(x, y, FLOOR if y > DOOR_STEP else FLOOR - 1.05), yaw, (size,) * 3)
    for i, (x, y) in enumerate(STARTS):
        look = unreal.MathLibrary.find_look_at_rotation(_vec(x, y, 0), _vec(*PORTAL, 0)).yaw
        _spawn(unreal.PlayerStart, f"Valley start {i + 1}", _ground(world, x, y) + unreal.Vector(0, 0, 100), yaw=look)
    # The Night Chest shows itself only when the team comes home with a reward.
    _spawn(EAL.load_blueprint_class(CHEST), "Night Chest", _ground(world, *CHEST_AT) - unreal.Vector(0, 0, 3), yaw=CHEST_YAW)
    world.get_world_settings().set_editor_property("default_game_mode", EAL.load_blueprint_class(GAME_MODE))
    if not levels.save_current_level():
        raise RuntimeError("The portal was placed but the level was not saved")
    unreal.log(f"Valley portal: {before} valley actors kept, {len(actors.get_all_level_actors()) - before} portal actors")
    return before
