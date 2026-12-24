"""Frame rate fixes that leave the picture as it is. Each one can be undone and is measured on its own with perf_measure.py.

Stop Play first, then in the editor:
    import perf_fixes as pf
    pf.still_fur(); pf.ink_early_out()       # shared materials, once
    pf.far_sway()                            # in every day map, with the whole map loaded; then look around and save the map
    pf.undo("far_sway")                      # any of the three; the old values are in Saved/Perf/undo.json
"""
import json
import os
import unreal

MATERIALS = "/Game/SoftInk/Materials"
MEL, EAL, MP = unreal.MaterialEditingLibrary, unreal.EditorAssetLibrary, unreal.MaterialProperty
UNDO = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + "Perf/undo.json"
# Leaves sway 3.3 cm at most (SWAY in softink_materials.py). At 60 m a pixel of a 1080p picture is 6 cm wide, so nobody can see it move there.
SWAY_ENDS = 6000
FADE, FADE_FAST = "if (fade <= 0) return 0;", "[branch] if (fade <= 0) return 0;"


def _ready():
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError("Stop Play first")


def _notes():
    if not os.path.isfile(UNDO):
        return {}
    with open(UNDO, encoding="utf-8") as f:
        return json.load(f)


def _note(key, value):
    notes = _notes()
    notes[key] = value
    os.makedirs(os.path.dirname(UNDO), exist_ok=True)
    with open(UNDO, "w", encoding="utf-8") as f:
        json.dump(notes, f, indent=1)


def _map():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_path_name().split(".")[0]


def _sways(material, seen={}):
    """True when a material moves its surface."""
    if not material:
        return False
    key = material.get_path_name()
    if key not in seen:
        base = material.get_base_material()
        seen[key] = MEL.get_material_property_input_node(base, MP.MP_WORLD_POSITION_OFFSET) is not None
        if seen[key] and isinstance(material, unreal.MaterialInstanceConstant) and "Wind" in [str(n) for n in MEL.get_scalar_parameter_names(base)]:
            seen[key] = MEL.get_material_instance_scalar_parameter_value(material, "Wind") > 0
    return seen[key]


def _meshes():
    """(name to find it again, component) for every static mesh in the open map, instanced ones too."""
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            yield f"{a.get_name()}/{c.get_name()}", a, c


def _set_distance(actor, component, value):
    actor.modify()                               # without these two the change is lost when the map is saved
    component.modify()
    component.set_editor_property("world_position_offset_disable_distance", value)


def far_sway():
    """Plants farther than 60 m stop swaying."""
    _ready()
    key, old = f"far_sway:{_map()}", {}
    with unreal.ScopedEditorTransaction("Plants stand still far away"):
        for name, a, c in _meshes():
            now = c.get_editor_property("world_position_offset_disable_distance")
            if now != SWAY_ENDS and any(_sways(c.get_material(i)) for i in range(c.get_num_materials())):
                old[name] = now
                _set_distance(a, c, SWAY_ENDS)
    _note(key, {**old, **_notes().get(key, {})})     # a second run keeps the first old values
    unreal.log(f"Perf: {len(old)} plant components changed. Look around, then save the map")
    return len(old)


def still_fur():
    """Fur and feathers use the leaf material with the wind at 0, so the graphics card moves every hair by nothing. A switch takes that work out."""
    _ready()
    leaf = unreal.load_asset(f"{MATERIALS}/M_SoftInk_Foliage")
    sway = MEL.get_material_property_input_node(leaf, MP.MP_WORLD_POSITION_OFFSET)
    if not isinstance(sway, unreal.MaterialExpressionStaticSwitchParameter):
        switch = MEL.create_material_expression(leaf, unreal.MaterialExpressionStaticSwitchParameter, 0, 900)
        switch.set_editor_property("parameter_name", "Sways")
        switch.set_editor_property("default_value", True)
        still = MEL.create_material_expression(leaf, unreal.MaterialExpressionConstant3Vector, -260, 1000)
        for src, dst, pin in ((sway, switch, "True"), (still, switch, "False")):
            if not MEL.connect_material_expressions(src, "", dst, pin):
                raise RuntimeError(f"M_SoftInk_Foliage: {pin} did not connect. Nothing was saved, reload the material")
        if not MEL.connect_material_property(switch, "", MP.MP_WORLD_POSITION_OFFSET):
            raise RuntimeError("M_SoftInk_Foliage: the switch did not connect. Nothing was saved, reload the material")
        MEL.recompile_material(leaf)
        EAL.save_loaded_asset(leaf, only_if_is_dirty=False)
    done = _wind(leaf, False)
    _note("still_fur", done)
    unreal.log(f"Perf: {len(done)} fur and feather surfaces stand still: {done}")
    return done


def _wind(leaf, sways):
    """Set the switch on every instance whose wind is 0."""
    done = []
    for path in EAL.list_assets(MATERIALS, False):
        mi = unreal.load_asset(path)
        if isinstance(mi, unreal.MaterialInstanceConstant) and mi.get_base_material() == leaf and MEL.get_material_instance_scalar_parameter_value(mi, "Wind") == 0:
            MEL.set_material_instance_static_switch_parameter_value(mi, "Sways", sways)
            MEL.update_material_instance(mi)
            EAL.save_loaded_asset(mi, only_if_is_dirty=False)
            done.append(mi.get_name())
    return done


def _ink(old, new):
    ink = unreal.load_asset(f"{MATERIALS}/M_PP_SoftInk")
    node = MEL.get_material_property_input_node(ink, MP.MP_EMISSIVE_COLOR)
    code = node.get_editor_property("code")
    if new in code and (old not in code or old in new):
        return False
    if code.count(old) != 1:
        raise RuntimeError("M_PP_SoftInk: the ink code is not the one this fix knows. Nothing changed")
    node.set_editor_property("code", code.replace(old, new))
    MEL.recompile_material(ink)
    EAL.save_loaded_asset(ink, only_if_is_dirty=False)
    return True


def ink_early_out():
    """The line fades out by 44 m, but the sky and the mountains still paid for the full edge search. Now they leave after the depth test."""
    _ready()
    changed = _ink(FADE, FADE_FAST)
    unreal.log("Perf: ink line leaves early" if changed else "Perf: ink line already leaves early")
    return changed


def undo(which):
    _ready()
    if which == "far_sway":
        old = _notes().get(f"far_sway:{_map()}", {})
        n = 0
        for name, a, c in _meshes():
            if name in old:
                _set_distance(a, c, old[name])
                n += 1
        unreal.log(f"Perf: {n} of {len(old)} plant components are back. Save the map")
    elif which == "still_fur":
        _wind(unreal.load_asset(f"{MATERIALS}/M_SoftInk_Foliage"), True)
    elif which == "ink_early_out":
        _ink(FADE_FAST, FADE)
    else:
        raise ValueError("Pick far_sway, still_fur or ink_early_out")
