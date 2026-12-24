"""Import the Soft Ink models. A mesh that already exists in the project is updated in place, so Blueprints, data assets and levels keep their references.

Stop Play first, then:
    import softink_materials as sm; sm.build()          # once, before the meshes
    import softink_import as si
    si.plan()                                           # says what would change, changes nothing
    si.run("Farm")                                      # one set at a time: Farm Crops2 Animals Env Restaurant Kitchen Buildings
Needs SourceArt/SoftInk/FBX/<Set>/ (the unpacked zips): one .fbx and one .json per mesh.
Every mesh is measured against its .json after import, and against its old size when it replaces one.
Results go to Saved/SoftInk/import_<Set>.json. Copy Content/ (or commit it) before the first run: updating in place cannot be undone from here.
"""
import glob
import json
import os
import unreal

ROOT, MATERIALS = "/Game/SoftInk", "/Game/SoftInk/Materials"
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
FBX = PROJECT + "SourceArt/SoftInk/FBX"
LOGS = PROJECT + "Saved/SoftInk"
SETS = ("Env", "Farm", "Crops2", "Animals", "Restaurant", "Kitchen", "Buildings")
EAL = unreal.EditorAssetLibrary
WALK_ON = ("Buildings",)                                # collide with the real shape, so players can walk inside
SOLID = ("SM_Station_", "SM_Shelf_", "SM_SI_Sideboard", "SM_SI_WineRack", "SM_SI_Planter", "SM_SI_DiningTable", "SM_Trat_", "SM_Prop_FirewoodRack", "SM_Farm_Compost", "SM_Farm_RaisedBed")
NANITE_FROM = 1500                                      # triangles
SIZE_TOLERANCE = 0.35                                   # a replaced mesh may differ this much per axis before it is reported


def meshes_by_name():
    """name -> asset path of every static mesh outside combat and engine content."""
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    found = {}
    for a in reg.get_assets_by_class(unreal.TopLevelAssetPath("/Script/Engine", "StaticMesh")):
        path = str(a.package_name)
        if path.startswith("/Game/") and not path.startswith("/Game/Combat"):
            found.setdefault(str(a.asset_name), []).append(path)
    return found


def sources(which, only=None):
    out = []
    for f in sorted(glob.glob(f"{FBX}/{which}/**/*.fbx", recursive=True)):
        name = os.path.splitext(os.path.basename(f))[0]
        if not only or name in only:
            out.append((name, f, facts(which, name)))
    return out


_reports = {}
def facts(which, name):
    """tris, min, max (metres) and slots, from <name>.json or the set's report.json."""
    f = f"{FBX}/{which}/{name}.json"
    if os.path.isfile(f):
        with open(f, encoding="utf-8") as s:
            return json.load(s)
    if which not in _reports:
        with open(f"{FBX}/{which}/report.json", encoding="utf-8") as s:
            _reports[which] = json.load(s)
    return _reports[which][name]


def expected(j):
    """Blender metres to Unreal centimetres: x stays, y flips."""
    (x0, y0, z0), (x1, y1, z1) = j["min"], j["max"]
    return (x0 * 100, -y1 * 100, z0 * 100), (x1 * 100, -y0 * 100, z1 * 100)


def box(mesh):
    b = mesh.get_bounding_box()
    return tuple(b.min.to_tuple()), tuple(b.max.to_tuple())


def fmt(b): return [[round(v, 1) for v in p] for p in b]


def plan(sets=SETS):
    have = meshes_by_name()
    for which in sets:
        old, new = [], []
        for name, _, j in sources(which):
            (old if name in have else new).append(name)
            if len(have.get(name, [])) > 1:
                unreal.log_warning(f"{name} exists {len(have[name])} times: {have[name]}")
            for path in have.get(name, [])[:1]:
                a, b = box(unreal.load_asset(path)), expected(j)
                odd = size_change(a, b)
                if odd:
                    unreal.log_warning(f"{name}: size changes, {odd}. Old {fmt(a)}, new {fmt(b)}")
        unreal.log(f"{which}: {len(old)} updated in place, {len(new)} new")


def size_change(a, b):
    out = []
    for i, axis in enumerate("XYZ"):
        p, q = a[1][i] - a[0][i], b[1][i] - b[0][i]
        if abs(p - q) > max(SIZE_TOLERANCE * max(p, q), 6):
            out.append(f"{axis} {p:.0f} to {q:.0f} cm")
    if abs(a[0][2] - b[0][2]) > 8:
        out.append(f"floor {a[0][2]:.0f} to {b[0][2]:.0f} cm")
    return ", ".join(out)


def _options():
    o = unreal.FbxImportUI()
    o.import_mesh, o.import_as_skeletal, o.import_materials, o.import_textures, o.import_animations = True, False, False, False, False
    o.automated_import_should_detect_type = False
    o.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
    _mesh_options(o.static_mesh_import_data)
    return o


def _mesh_options(d):
    d.combine_meshes = True
    d.auto_generate_collision = d.generate_lightmap_u_vs = False
    d.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    d.vertex_color_import_option = unreal.VertexColorImportOption.REPLACE


def _prepare(mesh, file):
    """Updating in place runs as a re-import, which takes the file and the options from the old mesh.
    Meshes made inside Unreal have neither, and the editor would stop at a file dialog."""
    d = unreal.new_object(unreal.FbxStaticMeshImportData, mesh)
    _mesh_options(d)
    d.scripted_add_filename(file, 0, "")
    mesh.set_editor_property("asset_import_data", d)


def _import(name, file, folder):
    if EAL.does_asset_exist(f"{folder}/{name}"):
        _prepare(unreal.load_asset(f"{folder}/{name}"), file)
    t = unreal.AssetImportTask()
    t.filename, t.destination_path, t.destination_name = file, folder, name
    t.automated = t.replace_existing = True
    t.replace_existing_settings = True
    t.save = False
    t.options = _options()
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    mesh = unreal.load_asset(f"{folder}/{name}")
    if not mesh:
        raise RuntimeError(f"{name} did not import")
    return mesh


def _names(slot):
    """Imported name first: Python has no attribute for it, only the editor property."""
    return str(slot.get_editor_property("imported_material_slot_name")), str(slot.material_slot_name)


def _slots(mesh, want):
    """Give every new slot its MI_SI material by name. Slots of the old model stay in front, unused: placed actors
    may override materials by slot number, and those overrides must not land on the new surfaces."""
    problems, found = [], set()
    for i, slot in enumerate(mesh.static_materials):
        name = next((n for n in _names(slot) if n in want), None)
        if not name:
            continue
        found.add(name)
        mat = unreal.load_asset(f"{MATERIALS}/{name}")
        if mat:
            mesh.set_material(i, mat)
        else:
            problems.append(f"slot {i} '{name}' has no Soft Ink material")
    sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    for i in range(mesh.get_num_sections(0)):
        k = sub.get_lod_material_slot(mesh, 0, i)
        if not set(_names(mesh.static_materials[k])) & set(want):
            problems.append(f"part {i} still uses the old slot {k}")
    return problems + [f"slot '{m}' is missing" for m in sorted(set(want) - found)]


def _leafy(j):
    """True when a mesh has atlas cards: leaves, fur or feathers."""
    foliage = unreal.load_asset(f"{MATERIALS}/M_SoftInk_Foliage")
    return any(m and m.get_base_material() == foliage for m in (unreal.load_asset(f"{MATERIALS}/{n}") for n in j["slots"]))


def _finish(mesh, which, j, had):
    sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    glassy = any("Glass" in s and "Pane" not in s and "Day" not in s and "Green" not in s for s in j["slots"])
    nanite = mesh.get_editor_property("nanite_settings")
    nanite.enabled = j["tris"] >= NANITE_FROM and not glassy           # Nanite can't draw see-through glass
    keep = unreal.NaniteShapePreservation                              # without this, Nanite drops loose leaves even at 3 m
    nanite.set_editor_property("shape_preservation", keep.PRESERVE_AREA if _leafy(j) else keep.NONE)
    sub.set_nanite_settings(mesh, nanite, apply_changes=True)
    body = mesh.get_editor_property("body_setup")
    if which in WALK_ON or mesh.get_name().startswith(SOLID):
        if body:
            body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    elif had and had["simple"] and not sub.get_simple_collision_count(mesh):
        sub.add_simple_collisions(mesh, unreal.ScriptCollisionShapeType.BOX)
    EAL.save_loaded_asset(mesh, only_if_is_dirty=False)


def run(which, only=None):
    """Import one set. only = list of mesh names, to redo a few."""
    if which not in SETS:
        raise ValueError(f"Pick one of {SETS}")
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError("Stop Play first")
    if not EAL.does_asset_exist(f"{MATERIALS}/MI_SI_Plaster"):
        raise RuntimeError("Build the materials first: import softink_materials; softink_materials.build()")
    # The options below belong to the classic FBX importer; the newer one ignores them.
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
    sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    have, todo, report = meshes_by_name(), sources(which, only), {}
    if not todo:
        raise RuntimeError(f"No .fbx files in {FBX}/{which}")
    try:
        with unreal.ScopedSlowTask(len(todo), f"Soft Ink {which}") as task:
            task.make_dialog(True)
            for name, file, j in todo:
                if task.should_cancel():
                    unreal.log_warning("Cancelled. Finished meshes are saved")
                    break
                task.enter_progress_frame(1, name)
                old, had, notes = have.get(name, []), None, []
                folder = old[0].rsplit("/", 1)[0] if old else f"{ROOT}/{which}"
                if old:
                    m = unreal.load_asset(old[0])
                    had = dict(box=box(m), simple=sub.get_simple_collision_count(m))
                mesh = _import(name, file, folder)
                if not set(j["slots"]) & {n for s in mesh.static_materials for n in _names(s)}:
                    raise RuntimeError(f"{name}: the new model did not arrive, the old one is still there. Nothing was saved for it")
                notes += _slots(mesh, j["slots"])
                a, b = box(mesh), expected(j)
                if any(abs(p - q) > 1.5 for r, s in zip(a, b) for p, q in zip(r, s)):
                    notes.append(f"imported at the wrong size or turned: {fmt(a)}, expected {fmt(b)}")
                if had and size_change(had["box"], a):
                    notes.append("differs from the old mesh: " + size_change(had["box"], a))
                _finish(mesh, which, j, had)
                report[name] = dict(path=f"{folder}/{name}", replaced=bool(old), notes=notes)
                for n in notes:
                    unreal.log_warning(f"{name}: {n}")
    finally:
        unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 1")
        os.makedirs(LOGS, exist_ok=True)
        with open(f"{LOGS}/import_{which}.json", "w", encoding="utf-8") as s:
            json.dump(report, s, indent=1)
    bad = [n for n, r in report.items() if r["notes"]]
    unreal.log(f"Soft Ink {which}: {len(report)} meshes, {sum(r['replaced'] for r in report.values())} updated in place, {len(bad)} with notes")
    return bad
