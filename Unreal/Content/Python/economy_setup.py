"""Puts the balanced numbers of Content/Data/economy.json into the assets that hold them.

Stop Play first, then in the editor's Python console:
    import economy_setup as e
    e.assets()    # starting coins and seed prices in DA_GameData and its items
    e.fields()    # prices of the fields in the open map (FarmValley). Save the map afterwards
    e.check()     # compares without changing anything, and lists what has to be typed in by hand
Safe to run again. Consumable prices come from upgrades.json instead: run setup_consumables.run().
"""
import json

import unreal

DATA = "/Game/Farm/Data/DA_GameData"
ITEMS = "/Game/Farm/Data/Items"
NUMBERS = json.load(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()) + "Data/economy.json", encoding="utf-8"))


def _guard():
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError("Stop Play first.")


def _apply(thing, name, value, change):
    """One line of the report when the value differs."""
    old = thing.get_editor_property(name)
    if old == value:
        return []
    if change:
        thing.set_editor_property(name, value)
    return [f"{thing.get_name()}.{name}: {old} -> {value}"]


def _assets(change):
    lines, data = [], unreal.load_asset(DATA)
    found = _apply(data, "StartingCoins", NUMBERS["startCoins"], change)
    if found and change:
        unreal.EditorAssetLibrary.save_loaded_asset(data, only_if_is_dirty=False)
    lines += found
    for crop, price in NUMBERS["seeds"].items():
        path = f"{ITEMS}/DA_Item_Seed_{crop}"
        if not unreal.EditorAssetLibrary.does_asset_exist(path):
            lines.append(f"missing: {path} (farm_setup.items() makes it)")
            continue
        item = unreal.load_asset(path)
        found = _apply(item, "ShopPrice", price, change)
        if found and change:
            unreal.EditorAssetLibrary.save_loaded_asset(item, only_if_is_dirty=False)
        lines += found
    return lines


def _fields(change):
    prices, lines = {f["id"]: f["price"] for f in NUMBERS["fields"]}, []
    for actor in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        if not actor.get_class().get_name().startswith("BP_FieldSection"):
            continue
        number = actor.get_editor_property("FieldId")
        if number in prices:
            lines += _apply(actor, "Price", prices[number], change)
        else:
            lines.append(f"{actor.get_actor_label()}: FieldId {number} is not in economy.json")
    return lines


def assets():
    _guard()
    return _assets(True)


def fields():
    _guard()
    return _fields(True)


def check():
    lines = _assets(False) + _fields(False)
    for pen, row in NUMBERS["pens"].items():
        lines.append(f"by hand in BP_AnimalPen: {pen} gives " + " and ".join(f"{n} {i}" for i, n in row["gives"].items()) + f" every {row['every']} s")
    for line in lines:
        unreal.log("Economy | " + line)
    return lines
