"""Makes one item asset per entry of "consumables" in Content/Data/upgrades.json.

Run it in the editor with Play stopped:  import setup_consumables; setup_consumables.run()
Then, once the other systems are connected:  setup_consumables.stock_shop()
Safe to run again: it updates the items it made before, adds missing ones at the end, and never
reorders DA_GameData.Items, because item ids are positions in that list.
Icons and meshes are placeholders borrowed from existing items. Once an item has an icon or mesh
of its own, later runs leave it alone.
"""
import json
import os

import unreal

FOLDER = "/Game/Farm/Data/Items"
PREFIX = "DA_Item_FX_"
ITEM_CLASS = "/Game/Farm/Data/PDA_Item"
GAME_DATA = "/Game/Farm/Data/DA_GameData"
MAX_STACK = 16  # the same as the old power-ups

# Market items that stay out of the shop, because nothing in the game reads their stats yet.
NOT_ON_SALE = {"HappyPasture"}  # the animal pens don't read Animal.*; the old Golden Feed still works

# Closest existing item for each consumable: (icon, mesh). Power-ups have no mesh, so the mesh can differ.
BORROW = {
    "EspressoShot": ("PU_ChefsEspresso", "Dish_Tiramisu"),
    "DoubleEspresso": ("PU_ChefsEspresso", "Dish_Tiramisu"),
    "FirecrackerPepper": ("Crop_Tomato", "Crop_Tomato"),
    "NonnasSoup": ("Dish_TomatoSoup", "Dish_TomatoSoup"),
    "CornFritters": ("Crop_Corn", "Crop_Corn"),
    "PumpkinGnocchi": ("Crop_Pumpkin", "Crop_Pumpkin"),
    "CloudMeringue": ("Dish_LemonTart", "Dish_LemonTart"),
    "HoneyCandy": ("Animal_Honey", "Animal_Honey"),
    "WarriorsLasagna": ("Dish_Pizza", "Dish_Pizza"),
    "ScholarsBiscotti": ("Dish_Bruschetta", "Dish_Bruschetta"),
    "OvertimeCookie": ("Dish_Tiramisu", "Dish_Tiramisu"),
    "BreadBasket": ("Dish_Bruschetta", "Dish_Bruschetta"),
    "FertileMoon": ("PU_QuickGrowth", "Crop_Cabbage"),
    "GoldenLadle": ("PU_ChefsEspresso", "Dish_TomatoSoup"),
    "HappyPasture": ("PU_GoldenFeed", "Animal_Wool"),
    "StreetBand": ("PU_LiveMusic", "Animal_Honey"),
    "BountifulBarn": ("PU_BountifulBarn", "Animal_CowMilk"),
    "BumperCrop": ("PU_MegaHarvest", "Crop_Pumpkin"),
    "LuckyHarvest": ("PU_LuckyHarvest", "Crop_Cabbage"),
    "GrandmasSecret": ("Dish_PestoSpaghetti", "Dish_PestoSpaghetti"),
    "FourLeafBasil": ("PU_LuckyHarvest", "Crop_Cabbage"),
    "LuckyCoin": ("PU_GenerousTips", "Animal_Honey"),
    "HarvestFestival": ("PU_DoubleHarvest", "Crop_Pumpkin"),
    "SaintsDay": ("Dish_Pizza", "Dish_Pizza"),
}
# Everything else, by how it is used.
BORROW_BY_STYLE = {
    "Drink": ("Animal_Milk", "Animal_Milk"),
    "Eat": ("Dish_Bruschetta", "Dish_Bruschetta"),
    "Place": ("PU_GenerousTips", "Dish_Bruschetta"),
    "Throw": ("Animal_Egg", "Animal_Egg"),
    "Ring": ("PU_LiveMusic", "Animal_Honey"),
}


def _set(asset, name, value):
    """Sets a property only when it differs. Returns True when it changed."""
    old = asset.get_editor_property(name)
    if isinstance(old, float):
        same = abs(old - float(value)) < 1e-4
    elif isinstance(old, int):
        same = old == int(value)
    elif old is None or value is None or isinstance(old, unreal.Object):
        same = old == value
    else:
        same = str(old) == str(value)
    if not same:
        asset.set_editor_property(name, value)
    return not same


def _entries():
    path = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()), "Data", "upgrades.json")
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)["consumables"]


def _borrowed(which, prop):
    source = unreal.load_asset("%s/DA_Item_%s" % (FOLDER, which))
    if not source:
        raise RuntimeError("Missing item to borrow from: " + which)
    return source.get_editor_property(prop)


def stock_shop():
    """Sells the consumables whose source is "Market", and stops selling the old power-ups they replace.

    Run it after run(), once the farm, kitchen and dining systems read their stats: before that the
    old power-ups still do something and the new ones don't. Items from the kitchen, combat drops
    and achievements are never sold. The old power-ups stay in Items, so saved ones keep working.
    """
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError("Stop Play first.")
    entries = _entries()
    game_data = unreal.load_asset(GAME_DATA)
    items = list(game_data.get_editor_property("Items"))
    before = list(game_data.get_editor_property("ShopItems"))
    if not before:
        raise RuntimeError("ShopItems is empty, so its format can't be read. Nothing was changed.")
    by_id = isinstance(before[0], int)  # item ids, or the items themselves

    def entry(asset_name):
        found = [i for i, a in enumerate(items) if a and a.get_name() == asset_name]
        if not found:
            raise RuntimeError(asset_name + " is not in DA_GameData.Items. Run run() first.")
        return found[0] if by_id else items[found[0]]

    market = [e for e in entries if e["source"] == "Market" and e["id"] not in NOT_ON_SALE]
    hidden = [entry(PREFIX + name) for name in NOT_ON_SALE]
    retired = [entry("DA_Item_PU_" + e["replaces"]) for e in market if e["replaces"]]
    after = [x for x in before if x not in retired and x not in hidden]
    for e in market:
        new = entry(PREFIX + e["id"])
        if new not in after:
            after.append(new)
    if after != before:
        game_data.set_editor_property("ShopItems", after)
        unreal.EditorAssetLibrary.save_loaded_asset(game_data, False)
    report = "Pest & Pesto | Shop: %d entries before, %d now, %d consumables on sale" % (len(before), len(after), len(market))
    unreal.log(report)
    return report


def run():
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError("Stop Play first.")
    entries = _entries()
    ids = [e["id"] for e in entries]
    if len(ids) != len(set(ids)):
        raise RuntimeError("Two consumables share an id.")

    item_class = unreal.EditorAssetLibrary.load_blueprint_class(ITEM_CLASS)
    game_data = unreal.load_asset(GAME_DATA)
    before = list(game_data.get_editor_property("Items"))
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    made, updated, assets = [], [], []

    for e in entries:
        name = PREFIX + e["id"]
        full = "%s/%s" % (FOLDER, name)
        new = not unreal.EditorAssetLibrary.does_asset_exist(full)
        if new:
            factory = unreal.DataAssetFactory()
            factory.set_editor_property("data_asset_class", item_class)
            asset = tools.create_asset(name, FOLDER, None, factory)
        else:
            asset = unreal.load_asset(full)
        if not asset:
            raise RuntimeError("Could not make or load " + full)

        icon, mesh = BORROW.get(e["id"]) or BORROW_BY_STYLE[e["use_style"]]
        values = {
            "DisplayName": e["name"],
            "Description": e["desc"],
            "Category": "Consumables" if e["scope"] == "player" else "PowerUps",
            "MaxStack": MAX_STACK,
            "ShopPrice": int(e["cost"]),
            "EffectName": e["id"],
            "UseStyle": e["use_style"],
            "UseSeconds": float(e["use_seconds"]),
        }
        if not asset.get_editor_property("Icon"):
            values["Icon"] = _borrowed(icon, "Icon")
        if not asset.get_editor_property("Mesh"):
            values["Mesh"] = _borrowed(mesh, "Mesh")
        changed = [k for k, v in values.items() if _set(asset, k, v)]
        if new or changed:
            unreal.EditorAssetLibrary.save_loaded_asset(asset, False)
            (made if new else updated).append(e["id"])
        assets.append(asset)

    items = before + [a for a in assets if a not in before]
    categories = [str(c) for c in game_data.get_editor_property("Categories")]
    dirty = len(items) != len(before)
    if dirty:
        game_data.set_editor_property("Items", items)
    if "Consumables" not in categories:
        game_data.set_editor_property("Categories", categories + ["Consumables"])
        dirty = True
    after = list(game_data.get_editor_property("Items"))
    if after[:len(before)] != before:
        raise RuntimeError("The order of existing items changed. DA_GameData was not saved.")
    if dirty:
        unreal.EditorAssetLibrary.save_loaded_asset(game_data, False)

    gone = [a.get_name() for a in after if a and a.get_name().startswith(PREFIX) and a.get_name()[len(PREFIX):] not in ids]
    if gone:
        unreal.log_warning("Pest & Pesto | No longer in upgrades.json, kept so ids don't shift: " + ", ".join(gone))
    report = "Pest & Pesto | Consumables: %d made, %d updated, %d items in total" % (len(made), len(updated), len(after))
    unreal.log(report)
    return report
