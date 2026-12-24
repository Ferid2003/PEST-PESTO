"""The ruined stone chapel round the arena portal in L_Valley. Run after valley_arena_gate.build().

    import valley_chapel_build as c
    c.import_kit(r"<folder with the SM_VC_*.fbx files>")    first time, or after a change to valley_chapel.py
    c.assets()                                              materials
    c.build()                                               places everything, safe to run again

Source of the meshes: Art/Blender/Combat/Bastion/Source/valley_chapel.py. Only actors tagged ValleyChapel are
rebuilt. The first-pass chapel is not deleted: its actor K01 is hidden and a copy without the chapel's triangles
takes its place, because the same mesh also holds the gate pillars and the tiled shelter. restore() undoes it all.
L_Valley stays on the owner's PC, so run this on the local map.
"""
import glob
import math
import os
import random

import unreal

import bastion_materials as bm
import valley_arena_gate as gate

MAP = gate.MAP
ROOT = "/Game/Combat/Art/Chapel"
KIT = f"{ROOT}/Kit"
TAG = "ValleyChapel"
ORIGIN = (68.0, 64.0, 7.66)                                       # plan metres, middle of the chapel floor
PIECES = ("Podium", "Front", "WestWall", "EastWall", "BackWall", "BellTower", "Debris",
          "FrontIvy", "WestWallIvy", "EastWallIvy", "BackWallIvy", "BellTowerIvy")
OLD_BOX = ((6050, -7350, -200), (7550, -5450, 3000))              # first-pass chapel inside K01, world cm
MATERIALS = {"Stone": f"{gate.ROOT}/MI_PortalStone", "Trim": f"{gate.ROOT}/MI_PortalTrim", "Slate": f"{ROOT}/MI_ChapelTile",
             "Iron": f"{bm.ROOT}/MI_BA_Iron", "Leaf": f"{ROOT}/M_Ivy"}

# Hidden boxes (min, max), chapel space in metres. Same numbers as COLLISION in valley_chapel.py.
COLLISION = {
    "Podium": ((-6.5, -8.5, -2.6), (6.5, 8.5, 0)),
    "Front left": ((-6.2, -7.49, 0), (-1.9, -6.51, 5.8)),
    "Front right": ((1.9, -7.49, 0), (6.2, -6.51, 4.7)),
    "Front arch": ((-1.9, -7.49, 5.5), (1.9, -6.51, 7.4)),
    "Front buttress left": ((-6.03, -8.11, 0), (-5.17, -7.49, 5.0)),
    "Front buttress right": ((5.17, -8.11, 0), (6.03, -7.49, 4.6)),
    "West wall south": ((-6.6, -6.55, 0), (-5.22, -1.5, 4.5)),
    "West wall gap": ((-6.2, -1.5, 0), (-5.22, 1.6, 1.5)),
    "West wall north": ((-6.6, 1.6, 0), (-5.22, 6.55, 4.5)),
    "East wall south": ((5.22, -6.55, 0), (6.6, -1.6, 4.5)),
    "East wall gap": ((5.22, -1.6, 0), (6.2, 1.0, 2.4)),
    "East wall north": ((5.22, 1.0, 0), (6.6, 4.05, 4.5)),
    "Back wall": ((-6.2, 6.51, 0), (1.8, 7.49, 6.0)),
    "Tower": ((1.74, 3.94, 0), (5.86, 8.06, 15.5)),
    "Column 1": ((-4.05, -2.95, 0), (-3.35, -2.25, 1.7)),
    "Column 2": ((-4.05, 2.05, 0), (-3.35, 2.75, 0.9)),
    "Column 3": ((3.35, -2.95, 0), (4.05, -2.25, 2.4)),
    "Fallen drums": ((-3.4, 3.5, 0), (-1.2, 5.9, 0.6)),
}
TREE_FROM, TREE_TO = (6800, -4986), (6190, -4900)                 # world cm
# name: mesh, count, spread from the wall in metres, size range, sink in cm at size 1
_FAB = "/Game/Valley/Fab"
PLANTS = {
    "Clump A": (f"{_FAB}/GrassClumps/Meshes/Grass_Clumps_rbdoo_Mid_rbdoo_VarA_LOD0", 130, 0.45, (1.0, 2.3), 2),
    "Clump C": (f"{_FAB}/GrassClumps/Meshes/Grass_Clumps_rbdoo_Mid_rbdoo_VarC_LOD0", 130, 0.6, (1.0, 2.2), 2),
    "Tall grass": (f"{_FAB}/TundraGrass/Meshes/Tundra_Grass_wk2oaeyqx_Mid_wk2oaeyqx_VarC_LOD0", 70, 0.35, (0.6, 1.1), 3),
    "Dry grass": ("/Game/Valley/Flora/Xeric/Meshes/Xeric_Grass_xjfgdhaqx_High_xjfgdhaqx_VarC_LOD0", 34, 0.3, (0.22, 0.42), 4),
    "Shrub B": ("/Game/Valley/Flora/Spindle/Meshes/European_Spindle_wk1ncbxja_High_wk1ncbxja_VarB_LOD2", 9, 0.35, (0.3, 0.55), 8),
    "Shrub J": ("/Game/Valley/Flora/Spindle/Meshes/European_Spindle_wk1ncbxja_High_wk1ncbxja_VarJ_LOD2", 10, 0.4, (0.35, 0.7), 8),
}
LEAVES = {word: f"/Game/Valley/Flora/Materials/MI_Valley_{name}" for word, name in      # the valley's own tints
          (("Clump", "GrassClumps"), ("Tall", "TundraGrass"), ("Dry", "Xeric"), ("Shrub", "Spindle"))}
EAL, MEL, MP = bm.EAL, bm.MEL, bm.MP


def import_kit(folder, only=None):
    """Nanite meshes from the SM_VC_*.fbx files, with the same settings as the arena kit."""
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    subsystem = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    for path in sorted(glob.glob(os.path.join(folder, "SM_VC_*.fbx"))):
        name = os.path.splitext(os.path.basename(path))[0]
        if only and name[6:] not in only:
            continue
        options = unreal.FbxImportUI()
        options.import_mesh = True
        options.import_materials = options.import_textures = options.import_as_skeletal = False
        options.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
        data = options.static_mesh_import_data
        data.combine_meshes = True
        data.auto_generate_collision = data.generate_lightmap_u_vs = False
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
        nanite.enabled = not name.endswith("Ivy")                  # Nanite melts loose leaves together, so ivy uses plain LODs
        subsystem.set_nanite_settings(mesh, nanite, apply_changes=True)
        if name.endswith("Ivy"):
            lods = [unreal.StaticMeshReductionSettings(percent_triangles=p, screen_size=s) for p, s in ((1.0, 1.0), (0.5, 0.35), (0.2, 0.12))]
            subsystem.set_lods(mesh, unreal.StaticMeshReductionOptions(auto_compute_lod_screen_size=False, reduction_settings=lods))
        EAL.save_loaded_asset(mesh)
        unreal.log(f"Imported {name}")


def _ivy():
    """Dark to mid ivy green by vertex colour R, thin enough to let a little light through."""
    mat = gate._asset_material("M_Ivy", ROOT)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    mat.set_editor_property("two_sided", True)
    g = bm.Graph(mat)
    vc, pos = g.node("VertexColor"), g.node("WorldPosition")
    patch = g.custom(bm.NOISE_HLSL + "return F.n(P * 0.02) * 0.6 + F.n(P * 0.11) * 0.4;", "CMOT_FLOAT1", P=pos)
    leaf = g.custom("""float3 c = lerp(float3(0.012, 0.034, 0.010), float3(0.070, 0.125, 0.026), saturate(R * 0.75 + (N - 0.5) * 0.7));
return lerp(c, float3(0.13, 0.105, 0.03), step(0.955, R) * 0.7);""", "CMOT_FLOAT3", R=(vc, "R"), N=patch)
    g.out(leaf, MP.MP_BASE_COLOR)
    g.out(g.mul(leaf, 0.5), MP.MP_SUBSURFACE_COLOR)
    g.out(g.custom("return 0.6 + 0.2 * N;", "CMOT_FLOAT1", N=patch), MP.MP_ROUGHNESS)
    g.out(g.node("Constant", r=0.12), MP.MP_SPECULAR)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat, only_if_is_dirty=False)


def assets():
    _ivy()
    path = MATERIALS["Slate"]
    tile = unreal.load_asset(path) if EAL.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        "MI_ChapelTile", ROOT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    tile.set_editor_property("parent", unreal.load_asset(f"{bm.ROOT}/MI_BA_Slate"))
    MEL.set_material_instance_vector_parameter_value(tile, "Tint", unreal.LinearColor(2.1, 0.80, 0.42, 1))      # terracotta
    for name, value in dict(TintVar=0.5, RoughMul=1.15, Moss=0.35, JointDark=0.35).items():
        MEL.set_material_instance_scalar_parameter_value(tile, name, value)
    MEL.update_material_instance(tile)
    EAL.save_loaded_asset(tile, only_if_is_dirty=False)
    for piece in PIECES:
        mesh = unreal.load_asset(f"{KIT}/SM_VC_{piece}")
        for i, slot in enumerate(mesh.static_materials):
            mesh.set_material(i, unreal.load_asset(MATERIALS[str(slot.material_slot_name).split("_")[-1]]))
        EAL.save_loaded_asset(mesh)


def _actors():
    return unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def _find(start):
    return next((a for a in _actors().get_all_level_actors() if a.get_actor_label().startswith(start) and not a.actor_has_tag(TAG)), None)


def _spawn(cls, label, x=0.0, y=0.0, z=0.0, folder="Stone"):
    """x, y, z in chapel space, metres."""
    actor = _actors().spawn_actor_from_class(cls, unreal.Vector((ORIGIN[0] + x) * 100, -(ORIGIN[1] + y) * 100, (ORIGIN[2] + z) * 100))
    actor.set_actor_label(label)
    actor.set_folder_path(f"Valley/Night quarter/Chapel/{folder}")
    actor.tags = [TAG]
    return actor


def _show(actor, on):
    """Switch a first-pass actor off without deleting it."""
    comp = actor.get_component_by_class(unreal.MeshComponent)
    actor.modify()                                                  # otherwise the change is not saved with the map
    comp.modify()
    actor.set_actor_hidden_in_game(not on)
    actor.set_is_temporarily_hidden_in_editor(not on)
    comp.set_visibility(on)
    comp.set_collision_profile_name("BlockAll" if on else "NoCollision")


def _old_chapel():
    """Copy K01 without its chapel, keep the gate pillars and the shelter. The original stays in the map, hidden."""
    original = _find("K01")
    _show(original, True)
    copy = _actors().duplicate_actor(original)
    copy.set_actor_label("Chapel K01 without the old chapel")
    copy.set_folder_path("Valley/Night quarter/Chapel")
    copy.tags = [TAG]
    mesh = copy.get_component_by_class(unreal.DynamicMeshComponent).get_dynamic_mesh()
    before = mesh.get_triangle_count()
    _, selection = unreal.GeometryScript_MeshSelection.select_mesh_elements_in_box(
        mesh, unreal.Box(unreal.Vector(*OLD_BOX[0]), unreal.Vector(*OLD_BOX[1])))
    unreal.GeometryScript_MeshEdits.delete_selected_triangles_from_mesh(mesh, selection)
    _show(original, False)
    _show(_find("K02"), False)
    return before, mesh.get_triangle_count()


def _tree():
    """One tree stands in front of the door. Two instance sets hold it: the pine that shows and an older hidden cypress."""
    moved = 0
    for actor in _actors().get_all_level_actors():
        if actor.get_actor_label().startswith(("Flora_Aleppo", "V_Cypress_A")):
            comp = actor.get_component_by_class(unreal.InstancedStaticMeshComponent)
            for i in range(comp.get_instance_count()):
                t = comp.get_instance_transform(i, True)
                p = t.translation
                if math.hypot(p.x - TREE_FROM[0], p.y - TREE_FROM[1]) < 100:
                    actor.modify()
                    comp.modify()
                    drop = _ground(TREE_TO[0], TREE_TO[1]).z - _ground(p.x, p.y).z
                    t.translation = unreal.Vector(TREE_TO[0], TREE_TO[1], p.z + drop)
                    comp.update_instance_transform(i, t, True, True, True)
                    moved += 1
    return moved


def _ground(x, y):
    """Terrain height under a world point, past the chapel and the steps."""
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    skip = [a for a in _actors().get_all_level_actors() if a.actor_has_tag(TAG) or a.actor_has_tag(gate.TAG) or a.get_actor_label().startswith("V_")]
    hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, 3000), unreal.Vector(x, y, -500), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
                                                 True, skip, unreal.DrawDebugTrace.NONE, False)
    return hit.to_tuple()[4]


def _plants():
    """The valley's own grass and shrubs where the walls and the steps meet the ground."""
    rng = random.Random(7)
    spots = {name: [] for name in PLANTS}
    for name, (_, count, reach, sizes, _) in PLANTS.items():
        clusters = [rng.uniform(0, 30 + 0.001) for _ in range(9)]
        while len(spots[name]) < count:
            # Walk round the platform (13 x 17 m), denser near a few clusters, thinning out from the wall.
            s = (rng.choice(clusters) * 2 + rng.gauss(0, 1.3)) % 60 if rng.random() < 0.6 else rng.uniform(0, 60)
            out = 0.05 + abs(rng.gauss(0, reach))
            if s < 13:
                x, y = s - 6.5, -8.5 - out
            elif s < 30:
                x, y = 6.5 + out, s - 13 - 8.5
            elif s < 43:
                x, y = 36.5 - s, 8.5 + out
            else:
                x, y = -6.5 - out, 51.5 - s
            if y < -8.4 and abs(x) < 2.35 and y > -12.5:            # keep the steps clear
                continue
            spots[name].append((x, y, rng.uniform(0, 360), rng.uniform(*sizes)))
    lib, system, total = unreal.SubobjectDataBlueprintFunctionLibrary, unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem), 0
    for name, points in spots.items():
        path, _, _, _, sink = PLANTS[name]
        mesh = unreal.load_asset(path)
        if not mesh:
            raise RuntimeError(f"{path} is missing")
        actor = _spawn(unreal.Actor, f"Chapel plants {name}", folder="Plants")
        handle, error = system.add_new_subobject(unreal.AddNewSubobjectParams(
            parent_handle=system.k2_gather_subobject_data_for_instance(actor)[0], new_class=unreal.HierarchicalInstancedStaticMeshComponent))
        comp = lib.get_object(lib.get_data(handle))
        if not comp:
            raise RuntimeError(str(error))
        comp.set_static_mesh(mesh)
        comp.set_material(0, unreal.load_asset(LEAVES[name.split()[0]]))
        comp.set_collision_profile_name("NoCollision")
        comp.set_cast_shadow(name.startswith("Shrub"))
        comp.set_cull_distances(9000, 12000)
        transforms = []
        for x, y, yaw, size in points:
            at = _ground((ORIGIN[0] + x) * 100, -(ORIGIN[1] + y) * 100)
            transforms.append(unreal.Transform(location=at - unreal.Vector(0, 0, sink * size), rotation=unreal.Rotator(yaw=yaw), scale=unreal.Vector(size, size, size)))
        comp.add_instances(transforms, False, True, False)
        total += len(points)
    return total


def _clear():
    old = [a for a in _actors().get_all_level_actors() if a.actor_has_tag(TAG)]
    if old:
        _actors().destroy_actors(old)


def restore():
    """Take the new chapel out and show the first-pass one again. Does not save."""
    _clear()
    for start in ("K01", "K02"):
        _show(_find(start), True)


def build(save=True):
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if levels.is_in_play_in_editor():
        raise RuntimeError("Stop Play first")
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if world.get_path_name().split(".")[0] != MAP and not levels.load_level(MAP):
        raise RuntimeError(f"Could not open {MAP}")
    _clear()
    triangles = _old_chapel()
    for piece in PIECES:
        actor = _spawn(unreal.StaticMeshActor, f"Chapel {piece}")
        actor.static_mesh_component.set_static_mesh(unreal.load_asset(f"{KIT}/SM_VC_{piece}"))
        actor.static_mesh_component.set_collision_profile_name("NoCollision")
    for name, (low, high) in COLLISION.items():
        actor = _spawn(unreal.StaticMeshActor, f"Chapel block {name}", *((a + b) / 2 for a, b in zip(low, high)), folder="Collision")
        actor.set_actor_scale3d(unreal.Vector(*(b - a for a, b in zip(low, high))))
        actor.static_mesh_component.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Cube"))
        actor.static_mesh_component.set_collision_profile_name("BlockAll")
        actor.static_mesh_component.set_cast_shadow(False)
        actor.set_actor_hidden_in_game(True)
        actor.static_mesh_component.set_visibility(False)
    result = dict(old_mesh_triangles=triangles, trees_moved=_tree(), plants=_plants())
    if save and not levels.save_current_level():
        raise RuntimeError("The chapel was placed but the level was not saved")
    unreal.log(f"Valley chapel: {result}")
    return result
