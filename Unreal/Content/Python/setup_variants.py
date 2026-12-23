"""Swappable things: make the version assets and put the component on the Blueprint.

Re-runnable. Stop Play first, then in the editor:
    import setup_variants as v; print(v.build()); print(v.check())
To add a version, add a row to VERSIONS and run it again. How it works: Docs/Systems/Swappable.md.
"""
import unreal

PARTS = "/Game/Combat/Art/Guns/Parts/"
# asset: folder, Id, name, description, what opens it (None = always open), its level, stats, {component: mesh}
VERSIONS = {
    "DA_Variant_Maw_Standard": ("/Game/Combat/Variants", "Standard", "Maw 03", "Over/under shotgun.", None, 1, {}, {}),
    "DA_Variant_Maw_Basilisk": ("/Game/Combat/Variants", "Basilisk", "Maw 03 Basilisk", "Gold and basil green, taken from the Brood Tyrant.",
                                "MawBasilisk", 1, {}, {"W2_Model": PARTS + "SM_MawBasilisk_Body", "P2_Barrels": PARTS + "SM_MawBasilisk_Barrels",
                                                       "P2_Shells": PARTS + "SM_MawBasilisk_Shells"}),
}
# Blueprint: {component to add: (save name, versions from the first to the best)}
THINGS = {
    "/Game/Combat/Blueprints/BP_CombatCharacter": {"MawVariants": ("Gun.Maw", ["DA_Variant_Maw_Standard", "DA_Variant_Maw_Basilisk"])},
}
EAL = unreal.EditorAssetLibrary
SDL = unreal.SubobjectDataBlueprintFunctionLibrary


def _asset(name):
    folder, vid, title, text, needs, level, stats, parts = VERSIONS[name]
    path = f"{folder}/{name}"
    asset = unreal.load_asset(path) if EAL.does_asset_exist(path) else None
    if asset is None:
        factory = unreal.DataAssetFactory()
        factory.set_editor_property("data_asset_class", unreal.PestModelVariant)
        asset = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, unreal.PestModelVariant, factory)
    info = unreal.PestVariant()
    info.set_editor_property("id", vid)
    info.set_editor_property("name", title)
    info.set_editor_property("description", text)
    info.set_editor_property("needs", needs or "None")
    info.set_editor_property("needs_level", level)
    info.set_editor_property("stats", stats)
    looks = {}
    for component, mesh in parts.items():
        loaded = unreal.load_asset(mesh)
        if loaded is None:
            raise RuntimeError(f"{name}: no mesh {mesh}")
        part = unreal.PestModelPart()
        part.set_editor_property("mesh", loaded)
        looks[component] = part
    asset.set_editor_property("info", info)
    asset.set_editor_property("parts", looks)
    EAL.save_loaded_asset(asset, only_if_is_dirty=False)
    return asset


def _handles(bp):
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    return sds.k2_gather_subobject_data_for_blueprint(bp)


def _component(bp, name):
    for h in _handles(bp):
        if str(SDL.get_variable_name(SDL.get_data(h))) == name:
            return SDL.get_object_for_blueprint(SDL.get_data(h), bp)
    return None


def build():
    assets = {name: _asset(name) for name in VERSIONS}
    done = []
    for path, things in THINGS.items():
        bp = unreal.load_asset(path)
        sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
        for name, (save_name, versions) in things.items():
            if _component(bp, name) is None:
                params = unreal.AddNewSubobjectParams(parent_handle=_handles(bp)[0], new_class=unreal.PestModelVariants, blueprint_context=bp)
                handle, why = sds.add_new_subobject(params)
                if not SDL.is_handle_valid(handle):
                    raise RuntimeError(f"{name}: {why}")
                sds.rename_subobject(handle, unreal.Text(name))
            part = _component(bp, name)
            part.set_editor_property("swap_name", save_name)
            part.set_editor_property("variants", [assets[v] for v in versions])
            done.append(f"{bp.get_name()}.{name}: {', '.join(versions)}")
        unreal.BlueprintEditorLibrary.compile_blueprint(bp)
        EAL.save_loaded_asset(bp, only_if_is_dirty=False)
    return done


def check():
    """Problems, or an empty list. Component names are the ones the versions swap."""
    bad = []
    for path, things in THINGS.items():
        bp = unreal.load_asset(path)
        for name, (save_name, versions) in things.items():
            part = _component(bp, name)
            if part is None:
                bad.append(f"{path} has no {name}")
                continue
            if str(part.get_editor_property("swap_name")) != save_name or len(part.get_editor_property("variants")) != len(versions):
                bad.append(f"{name} is not filled in")
            for v in versions:
                for component in VERSIONS[v][7]:
                    if _component(bp, component) is None:
                        bad.append(f"{v}: {path} has no component {component}")
    return bad
