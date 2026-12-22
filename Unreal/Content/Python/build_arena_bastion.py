"""Build /Game/Combat/Maps/L_Arena_Bastion from arena_bastion_layout.py.

Run in the editor with Play stopped:
    import build_arena_bastion as b
    b.import_kit(r"<folder with the SM_BA_*.fbx files>")    first time, or after a kit change
    b.build()
Safe to run again: build() only deletes and rebuilds actors tagged `BastionBuild`,
so anything placed by hand stays. Check the layout first: python tools/check_arena.py

The boxes and ramps are hidden collision. Everything visible comes from the kit
in /Game/Combat/Art/Bastion/Kit (source: Art/Blender/Combat/Bastion).

The map tells the game where things go through actor tags:
  CustomArena  the game mode must not spawn the Cellar geometry here
  PlayerSpawn  player start spots
  EnemySpawn   enemy spots, 1.2 m above the floor
  BossSpawn    the wave 5 boss spot
"""

import glob
import importlib
import math
import os

import unreal

import arena_bastion_layout as layout
import bastion_look as look

MAP = "/Game/Combat/Maps/L_Arena_Bastion"
GAME_MODE = "/Game/Combat/Blueprints/BP_CombatGameMode"
KIT = "/Game/Combat/Art/Bastion/Kit"
MATERIALS = "/Game/Combat/Art/Bastion/Materials"
TAG = "BastionBuild"

LIGHT_SCALE = 0.02   # one knob for all point lights
LIGHT_COLORS = {"blight": (70, 255, 60), "torch": (255, 160, 92), "rune": (255, 40, 20)}
SKY_LIGHT = 0.7
MOON_INTENSITY = 3.6


def _vec(x, y, z):
    return unreal.Vector(x * 100.0, -y * 100.0, z * 100.0)


def _spawn(cls, name, location, rotation=None, tags=(), folder=""):
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actor = actors.spawn_actor_from_class(cls, location, rotation or unreal.Rotator())
    actor.set_actor_label(name)
    actor.set_folder_path(f"Bastion/{folder}")
    actor.set_editor_property("tags", [unreal.Name(t) for t in (TAG, *tags)])
    return actor


def import_kit(folder, only=None):
    """Import or re-import the kit FBX files as Nanite meshes and assign the arena materials.

    Mesh slots are named M_BA_<Stone|Trim|Slate|Iron|Blight|Glow> and take MI_BA_<same>.
    """
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    subsystem = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    for path in sorted(glob.glob(os.path.join(folder, "SM_BA_*.fbx"))):
        name = os.path.splitext(os.path.basename(path))[0]
        if only and name[6:] not in only:
            continue
        options = unreal.FbxImportUI()
        options.import_mesh = True
        options.import_materials = options.import_textures = options.import_as_skeletal = False
        options.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
        data = options.static_mesh_import_data
        data.combine_meshes = True
        data.auto_generate_collision = False
        data.generate_lightmap_u_vs = False
        data.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
        data.vertex_color_import_option = unreal.VertexColorImportOption.REPLACE
        task = unreal.AssetImportTask()
        task.filename, task.destination_path, task.destination_name = path, KIT, name
        task.automated = task.replace_existing = task.save = True
        task.options = options
        tools.import_asset_tasks([task])
        mesh = unreal.load_asset(f"{KIT}/{name}")
        if not mesh:
            raise RuntimeError(f"{name} did not import")
        nanite = mesh.get_editor_property("nanite_settings")
        nanite.enabled = True
        subsystem.set_nanite_settings(mesh, nanite, apply_changes=True)
        for i, slot in enumerate(mesh.static_materials):
            kind = str(slot.material_slot_name).split("_")[-1]
            material = unreal.load_asset(f"{MATERIALS}/MI_BA_{kind}")
            if material:
                mesh.set_material(i, material)
            else:
                unreal.log_warning(f"{name}: no MI_BA_{kind} yet")
        unreal.EditorAssetLibrary.save_loaded_asset(mesh)
        unreal.log(f"Imported {name}")


def _collision(name, location, scale, rotation=None, folder="Collision"):
    """Hidden box that blocks players, enemies and shots."""
    actor = _spawn(unreal.StaticMeshActor, name, location, rotation, folder=folder)
    actor.set_actor_scale3d(scale)
    comp = actor.static_mesh_component
    comp.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Cube"))
    comp.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
    comp.set_collision_profile_name("BlockAll")
    comp.set_cast_shadow(False)
    actor.set_actor_hidden_in_game(True)
    actor.set_is_temporarily_hidden_in_editor(True)


def _build_collision():
    for b in layout.boxes:
        lo, hi = b["min"], b["max"]
        _collision(b["name"], _vec(*((p + q) / 2 for p, q in zip(lo, hi))),
                   unreal.Vector(*(q - p for p, q in zip(lo, hi))))
    for r in layout.ramps:
        low, high = r["low"], r["high"]
        dx, dy, rise = (h - l for l, h in zip(low, high))
        run = math.hypot(dx, dy)
        pitch = math.atan2(rise, run)
        # Move the slab down along its own normal, so its top face is the walking line.
        half = r["thickness"] / 2
        back = half * math.sin(pitch) / run
        centre = _vec((low[0] + high[0]) / 2 + dx * back, (low[1] + high[1]) / 2 + dy * back,
                      (low[2] + high[2]) / 2 - half * math.cos(pitch))
        rotation = unreal.Rotator(roll=0, pitch=math.degrees(pitch), yaw=math.degrees(math.atan2(-dy, dx)))
        _collision(r["name"], centre, unreal.Vector(math.hypot(run, rise), r["width"], r["thickness"]), rotation)


def _build_kit():
    for i, item in enumerate(layout.kit):
        mesh = unreal.load_asset(f"{KIT}/{item['mesh']}")
        if not mesh:
            raise RuntimeError(f"{item['mesh']} is missing: run import_kit() first")
        actor = _spawn(unreal.StaticMeshActor, f"{item['mesh'][6:]}_{i:03d}", _vec(*item["pos"]),
                       unreal.Rotator(roll=0, pitch=0, yaw=-item["yaw"]), folder=f"Kit/{item['mesh'][6:]}")
        actor.set_actor_scale3d(unreal.Vector(*[item["scale"]] * 3))
        comp = actor.static_mesh_component
        comp.set_static_mesh(mesh)
        if item["mesh"] == "SM_BA_VaultBay":
            comp.set_material(0, unreal.load_asset(f"{look.ROOT}/MI_BA_Vault"))   # world mapping, the curved UVs stretch
        if max(abs(v) for v in item["pos"][:2]) > layout.FAR:
            comp.set_cast_shadow(False)
        comp.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
        comp.set_collision_profile_name("NoCollision")
        comp.set_editor_property("can_ever_affect_navigation", False)


def _build_lights():
    for spec in layout.lights:
        comp = _spawn(unreal.PointLight, spec["name"], _vec(*spec["pos"]), folder="Lights").point_light_component
        comp.set_mobility(unreal.ComponentMobility.MOVABLE)
        comp.set_intensity(spec["intensity"] * LIGHT_SCALE)
        comp.set_light_color(unreal.LinearColor(*(c / 255 for c in LIGHT_COLORS[spec["color"]])))
        comp.set_attenuation_radius(spec["radius"] * 100)
        comp.set_cast_shadows(False)   # GPU budget: the moon is the only shadow caster
    moon = _spawn(unreal.DirectionalLight, "BloodMoon", _vec(0, 0, 40),
                  unreal.Rotator(roll=0, pitch=-42, yaw=-60), folder="Lights").light_component
    moon.set_mobility(unreal.ComponentMobility.MOVABLE)
    moon.set_intensity(MOON_INTENSITY)
    moon.set_light_color(unreal.LinearColor(0.50, 0.66, 1.0))
    sky = _spawn(unreal.SkyLight, "SkyLight", _vec(0, 0, 30), folder="Lights").light_component
    sky.set_mobility(unreal.ComponentMobility.MOVABLE)
    sky.set_intensity(SKY_LIGHT)
    sky.set_light_color(unreal.LinearColor(0.62, 0.66, 1.0))
    sky.set_editor_property("source_type", unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP)
    sky.set_editor_property("cubemap", unreal.load_asset("/Engine/MapTemplates/Sky/DaylightAmbientCubemap"))
    sky.set_editor_property("lower_hemisphere_is_black", False)


def _build_gameplay():
    marker = unreal.TargetPoint
    _spawn(marker, "ArenaConfig", _vec(0, 0, 1), tags=["CustomArena"], folder="Gameplay")
    for i, (x, y, z) in enumerate(layout.player_starts):
        _spawn(unreal.PlayerStart, f"BastionStart{i + 1}", _vec(x, y, z + 1.0),
               unreal.Rotator(roll=0, pitch=0, yaw=-90), ["PlayerSpawn"], "Gameplay")
    for i, (x, y, z) in enumerate(layout.enemy_spawns):
        _spawn(marker, f"EnemySpawn{i + 1}", _vec(x, y, z + 1.2), tags=["EnemySpawn"], folder="Gameplay")
    x, y, z = layout.boss_spawn
    _spawn(marker, "BossSpawn", _vec(x, y, z + 1.6), tags=["BossSpawn"], folder="Gameplay")

    lo, hi = layout.nav_bounds["min"], layout.nav_bounds["max"]
    nav = _spawn(unreal.NavMeshBoundsVolume, "NavBounds",
                 _vec(*((p + q) / 2 for p, q in zip(lo, hi))), folder="Gameplay")
    extent = nav.get_actor_bounds(False)[1]
    if extent.x < 1:
        unreal.log_warning("NavBounds spawned without a brush: set its size by hand")
        return
    wanted = [(q - p) * 50 for p, q in zip(lo, hi)]
    nav.set_actor_scale3d(unreal.Vector(wanted[0] / extent.x, wanted[1] / extent.y, wanted[2] / extent.z))


def build_navigation():
    """Walkable area for the largest enemy (1.2 m radius)."""
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        if isinstance(a, unreal.RecastNavMesh):
            for key, value in dict(agent_radius=120.0, agent_height=200.0, agent_max_slope=44.0).items():
                a.set_editor_property(key, value)
        elif isinstance(a, unreal.NavMeshBoundsVolume):
            unreal.NavigationSystemV1.get_navigation_system(world).on_navigation_bounds_updated(a)
    unreal.SystemLibrary.execute_console_command(world, "BUILDPATHS")


def _finish_later():
    """The editor needs a few ticks before it accepts a path build, and a few more before the result can be saved."""
    steps = [(4.0, build_navigation), (14.0, build_navigation), (22.0, _save_with_paths)]
    clock = [0.0]

    def tick(dt):
        clock[0] += dt
        if steps and clock[0] >= steps[0][0]:
            steps.pop(0)[1]()
        if not steps:
            unreal.unregister_slate_post_tick_callback(handle)

    handle = unreal.register_slate_post_tick_callback(tick)


def _save_with_paths():
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    path = unreal.NavigationSystemV1.find_path_to_location_synchronously(world, _vec(-14, 20, layout.WALK_Z + 0.2), _vec(-30, 14, 0.2))
    ok = bool(path) and path.is_valid() and not path.is_partial()
    saved = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    unreal.log(f"Bastion: enemy paths {'ok' if ok else 'MISSING'}, saved {saved}")


def build():
    importlib.reload(layout)
    importlib.reload(look)
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if levels.is_in_play_in_editor():
        raise RuntimeError("Stop Play first")
    exists = unreal.EditorAssetLibrary.does_asset_exist(MAP)
    if not (levels.load_level(MAP) if exists else levels.new_level(MAP)):
        raise RuntimeError(f"Could not open {MAP}")

    old = [a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG)]
    if old:
        actors.destroy_actors(old)
    with unreal.ScopedEditorTransaction("Build Bastion arena"):
        _build_collision()
        _build_kit()
        _build_lights()
        look.dress(_spawn, _vec, layout)
        _build_gameplay()
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    world.get_world_settings().set_editor_property(
        "default_game_mode", unreal.EditorAssetLibrary.load_blueprint_class(GAME_MODE))
    if not levels.save_current_level():
        raise RuntimeError("The level was built but not saved")
    built = [a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG)]
    unreal.log(f"Bastion: replaced {len(old)} actors with {len(built)}, saved {MAP}")
    _finish_later()
    return len(built)
