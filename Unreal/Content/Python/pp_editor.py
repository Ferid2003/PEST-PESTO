"""Look development utilities. Importing the module does not build or start a server."""
from pathlib import Path
from datetime import datetime
import unreal as ue
import pp_mesh

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "SourceArt"
TASK = None
CAMERAS = {"Bistro": "CAM_01_Pass", "Foundry": "CAM_02_CinderWorks"}
V = ue.Vector
ASSETS = ue.EditorAssetLibrary
M = ue.MaterialEditingLibrary


def project_guard():
    project = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())).resolve()
    if project != ROOT or not (ROOT/"PestPesto.uproject").is_file():
        raise RuntimeError("Run this only inside the extracted PestPesto project.")
    editor = ue.get_editor_subsystem(ue.UnrealEditorSubsystem)
    if ue.get_editor_subsystem(ue.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError("Stop Play in Editor before using the shot tools.")
    return editor


def material(path, name, glow, baseline, roughness, metallic):
    tools = ue.AssetToolsHelpers.get_asset_tools()
    mat = tools.create_asset(name, path, ue.Material, ue.MaterialFactoryNew())
    if not mat:
        raise RuntimeError(f"Could not create {name}")
    mat.set_editor_property("two_sided", True)
    prop = ue.MaterialProperty

    def node(cls, x, y):
        return M.create_material_expression(mat, cls, x, y)

    def number(x, y, value):
        n = node(ue.MaterialExpressionConstant, x, y)
        n.set_editor_property("r", float(value))
        return n

    def wire(n, p):
        if not M.connect_material_property(n, "", p):
            raise RuntimeError(f"Could not connect {p} in {name}")

    vertex = node(ue.MaterialExpressionVertexColor, -650, -210)
    if not glow:
        wire(vertex, prop.MP_BASE_COLOR)
        wire(number(-330, -100, roughness), prop.MP_ROUGHNESS)
        wire(number(-330, 0, metallic), prop.MP_METALLIC)
    gain = node(ue.MaterialExpressionMultiply, -280, 190)
    if not M.connect_material_expressions(vertex, "", gain, "A"):
        raise RuntimeError("Missing vertex color output")
    if not M.connect_material_expressions(number(-650, 310, baseline), "", gain, "B"):
        raise RuntimeError("Missing emission scale")
    wire(gain, prop.MP_EMISSIVE_COLOR)
    M.recompile_material(mat)
    if not ASSETS.save_loaded_asset(mat, False):
        raise RuntimeError(f"Could not save {name}")
    return mat


def place(cls, label, folder, xyz, rotation=None):
    actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    obj = actors.spawn_actor_from_class(cls, V(*xyz), rotation if rotation is not None else ue.Rotator())
    if obj is None:
        raise RuntimeError("Could not place " + label)
    obj.set_actor_label(label)
    obj.set_folder_path(ue.Name(folder))
    return obj


def buffers(faces, origin):
    coords, colors, normals, triangles = [], [], [], []
    ox, oy, oz = origin
    for vertices, normal, rgba in faces:
        i = len(coords)
        coords.extend(V(x-ox, y-oy, z-oz) for x, y, z in vertices)
        normals.extend([V(*normal)]*3)
        colors.extend([ue.LinearColor(*rgba)]*3)
        triangles.append(ue.IntVector(i, i+1, i+2))
    uv = [ue.Vector2D(0.0, 0.0), ue.Vector2D(1.0, 0.0), ue.Vector2D(0.0, 1.0)]
    return ue.GeometryScriptSimpleMeshBuffers(vertices=coords, normals=normals,
                uv0=uv*len(faces), vertex_colors=colors, triangles=triangles)


def add_group(shot, name, raw, mats):
    center, slots = pp_mesh.geometry(shot, raw)
    actor = place(ue.DynamicMeshActor, name, shot + "/Set", center)
    comp = actor.get_dynamic_mesh_component()
    mesh = comp.get_dynamic_mesh()
    # Hard normals. Luminous details move together with their owner.
    used = []
    for kind, faces in enumerate(slots):
        if not faces:
            continue
        for start in range(0, len(faces), 4096):
            buf = buffers(faces[start:start+4096], center)
            ue.GeometryScript_MeshEdits.append_buffers_to_mesh(mesh, buf, material_id=len(used))
        used.append(mats[kind])
    for i, mat in enumerate(used):
        comp.set_material(i, mat)
    if not slots[0]:
        comp.set_cast_shadow(False)
    expected = len(raw)//pp_mesh.FACE.size
    if mesh.get_triangle_count() != expected:
        raise RuntimeError(f"{name} imported {mesh.get_triangle_count()} of {expected} faces")
    return expected


def camera_for(shot, eye, aim, fov):
    rot = ue.MathLibrary.find_look_at_rotation(V(*eye), V(*aim))
    camera = place(ue.CameraActor, CAMERAS[shot], shot + "/Camera", eye, rot)
    lens = camera.get_component_by_class(ue.CameraComponent)
    lens.set_editor_property("field_of_view", fov)
    lens.set_editor_property("aspect_ratio", 16.0/9.0)
    lens.set_editor_property("constrain_aspect_ratio", True)
    return camera


def lamp(shot, name, xyz, rgb, cd, radius, shadow=False):
    p = place(ue.PointLight, name, shot + "/Light", pp_mesh.position(shot, xyz))
    c = p.get_component_by_class(ue.PointLightComponent)
    c.set_mobility(ue.ComponentMobility.MOVABLE)
    c.set_editor_property("intensity_units", ue.LightUnits.CANDELAS)
    c.set_editor_property("attenuation_radius", 100.0*radius)
    c.set_editor_property("source_radius", 14.0 if shadow else 25.0)
    c.set_editor_property("cast_shadows", shadow)
    c.set_light_color(ue.LinearColor(*pp_mesh.color(rgb)))
    c.set_intensity(float(cd))


def lighting():
    lamp("Bistro", "Skylight at the pass", (-2.0,-3.3,3.55), 0xffe6bf, 125, 8, True)
    lamp("Bistro", "Garden bounce", (3.4,-2.8,3.1), 0xd6edff, 65, 7)
    lamp("Bistro", "Server edge", (2.1,1.42,3.52), 0xffbb65, 105, 6, True)
    lamp("Bistro", "Menu wash", (-0.5,3.26,3.6), 0xffedc4, 105, 6)
    for side in (-1, 1):
        for row in (-1, 0, 1):
            lamp("Bistro", f"Pendant {side} {row}", (side*3.47, 3.98*row, 2.45),
                 0xffcc88, 27, 3.9)
    lamp("Foundry", "Arc light", (-3.7,-5,6.35), 0x9fcaff, 460, 16, True)
    lamp("Foundry", "Furnace lip", (-3,2.4,1.6), 0xff4a12, 340, 11, True)
    lamp("Foundry", "Launch pad spill", (0.25,0.12,0.53), 0x26e5ff, 28, 4)
    lamp("Foundry", "Scout edge", (4.1,-2.4,3.58), 0x47d5ff, 85, 6)
    lamp("Foundry", "High bridge", (4,5,10.45), 0xcad4ff, 395, 14, True)
    lamp("Foundry", "Kiln wash", (-3.8,12.4,6.3), 0xff7025, 550, 20)
    lamp("Foundry", "Vault fill", (-3,2,12.1), 0x8594f3, 380, 31)


def build():
    """Create one new level with two sets, never replacing an existing take."""
    editor = project_guard()
    if ue.EditorLoadingAndSavingUtils.get_dirty_map_packages():
        raise RuntimeError("Save your current level first, then run build again.")
    sets = {s: pp_mesh.read_set(ART, s) for s in CAMERAS}
    for api in ("GeometryScriptSimpleMeshBuffers", "GeometryScript_MeshEdits", "DynamicMeshActor"):
        if not hasattr(ue, api):
            raise RuntimeError("Enable Geometry Script in Plugins and restart the editor")
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    package = "/Game/Shots/Take_" + stamp
    level = package + "/LookDev"
    if ASSETS.does_directory_exist(package) or not ASSETS.make_directory(package):
        raise RuntimeError(f"Cannot create fresh take in {package}")
    le = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    if not le.new_level(level):
        raise RuntimeError("Could not create " + level)
    paints = {
        "Bistro": (material(package, "M_Glaze", False, 0.46, 0.65, 0.0),
                   material(package, "M_Window", True, 15.0, 0.0, 0.0)),
        "Foundry": (material(package, "M_CastIron", False, 0.12, 0.50, 0.16),
                    material(package, "M_Kiln", True, 8.0, 0.0, 0.0))}
    count = 0
    with ue.ScopedSlowTask(27.0, "Assembling the two sets") as progress:
        progress.make_dialog(False)
        for shot, (eye, aim, fov, groups) in sets.items():
            camera_for(shot, eye, aim, fov)
            for name, raw in groups:
                progress.enter_progress_frame(1.0, shot + " / " + name)
                count += add_group(shot, name, raw, paints[shot])
    lighting()
    if not le.save_current_level():
        raise RuntimeError("Save the level manually. The editor could not save " + level)
    eye, aim = sets["Bistro"][:2]
    editor.set_level_viewport_camera_info(V(*eye), ue.MathLibrary.find_look_at_rotation(V(*eye),V(*aim)))
    ue.log(f"Pest & Pesto | Built {level} with {count:,} triangles. Wait for shaders, then capture.")
    return level


def capture(shot):
    """Submit one still from the current level. Run one capture at a time."""
    global TASK
    project_guard()
    label = CAMERAS[shot]
    actors = ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors()
    found = [a for a in actors if isinstance(a, ue.CameraActor) and a.get_actor_label() == label]
    if len(found) != 1:
        raise RuntimeError(f"Open a built LookDev map with exactly one {label} camera.")
    if TASK is not None and hasattr(TASK, "is_task_done") and not TASK.is_task_done():
        raise RuntimeError("Wait until the previous screenshot has finished.")
    directory = ROOT/"Saved"/"Shots"
    directory.mkdir(parents=True, exist_ok=True)
    dest = directory/(shot + datetime.now().strftime("_%Y%m%d_%H%M%S_%f.png"))
    TASK = ue.AutomationLibrary.take_high_res_screenshot(
        1920, 1080, dest.as_posix(), camera=found[0], delay=3.0, force_game_view=True)
    ue.log("Screenshot requested. Check the PNG after capture completes at " + str(dest))
    return str(dest)
