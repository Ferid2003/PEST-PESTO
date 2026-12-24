"""Connects the farming system: items, BP_FarmPlot, the player's tools, and the farm objects of a map.

Re-runnable. Needs the compiled PestPesto module, the Soft Ink farm models and import_player.farmer(). Stop Play first, one step at a time:
    import farm_setup as f
    f.stand_ins("C:/.../PEST-PESTO/Art/Blender/Crops")   # older models for six crops that have no Soft Ink ones yet
    f.icons()       # inventory pictures from SourceArt/Farm/Icons
    f.items()       # crops, seeds, compost, flour and oil in DA_GameData
    f.plot()        # BP_FarmPlot. First empty its events: the old growth logic fights the new one (see Docs/Systems/Farm.md)
    f.tools()       # what the farmer holds for each job
    f.pens()        # BP_AnimalPen. First empty its timer and Interact, see Docs/Systems/Animals.md
    f.build()       # taps, compost bin, mill, press, seed drawers, sprinkler, trees, vines, forage and beds of the open map: FarmValley or L_Valley
    f.hide_bed_decor()   # L_Valley only: the show crops in the beds make room for the players' own
    f.parcels()     # L_Valley only: the fields for sale (Parcels 2 and 3) and the four animal pens
    f.check()       # prints what is missing
build() is for a map that has no farm yet. Running it again makes every plot, machine and tree anew under another name, and crops planted there in
saved games are lost, so it refuses without build(again=True). parcels() adds only what is missing and leaves the rest where it is.
"""
import glob
import json
import os
import random
import shutil

import unreal

from import_player import BEL, EAL, FARMER, _compile, _component

TAG = "PestFarmSetup"
PARCEL = "PestFarmParcels"      # what parcels() added
ZONE = "PestFarmZone"
PLOT = "/Game/Farm/Blueprints/BP_FarmPlot"
DATA = "/Game/Farm/Data/DA_GameData"
ITEMS = "/Game/Farm/Data/Items"
ICONS = "/Game/Farm/UI/Icons"
CROPS = json.load(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()) + "Data/farm_crops.json"))["Crops"]

# item: (asset, category, text, models that can stand for it)
GOODS = {
    "Greens": ("DA_Item_Crop_Greens", "Harvest", "Weeds and trimmings. Put them in the compost bin.", ("SM_Farm_Weed_A",)),
    "Compost": ("DA_Item_Crop_Compost", "Harvest", "Spread it on a plot to make the soil rich.", ("SM_Farm_CompostSack",)),
    "Flour": ("DA_Item_Crop_Flour", "Harvest", "Ground at the mill from two sheaves of wheat.", ("SM_Food_Flour",)),
    "OliveOil": ("DA_Item_Crop_OliveOil", "Harvest", "Pressed from three baskets of olives.", ("SM_Food_OliveOil",)),
}
# Crops whose models have other names: the four stages, then the harvest.
MODELS = {
    "Pepper": (*(f"SM_Farm_Pepper_Stage0{i}" for i in (1, 2, 3)), "SM_Farm_Pepper_Stage04_Bell", "SM_Farm_Pepper_Bell_Red_Harvest"),
    "Grape": (*(f"SM_Farm_Grapevine_Stage0{i}" for i in (1, 2, 3)), "SM_Farm_Grapevine_Stage04_Sangiovese", "SM_Farm_Grape_Sangiovese_Harvest"),
    "Cocoa": (*(f"SM_Farm_Cocoa_Stage0{i}" for i in (1, 2, 3, 4)), "SM_Farm_Cocoa_Harvest"),
    "Mushroom": (*(f"SM_Farm_Porcini_Stage0{i}" for i in (1, 1, 1, 3)), "SM_Farm_Porcini_Harvest"),
    "Truffle": (*("SM_Farm_Truffle_Dug",) * 3, "SM_Farm_Truffle_DigSpot", "SM_Food_Truffle_Black"),
}
# Not remade in Soft Ink yet: these older models stand in.
STAND_INS = ("Rice", "Watermelon", "Cocoa", "Grapevine", "Grapevine/Varieties", "Mushroom/Porcini", "Truffle")
# BP_AnimalPen's Kind: row of farm_animals.json, model of the animals that upgrades add
PENS = {0: ("Chicken", "SM_Animal_Chicken_Stage03_Hen"), 1: ("Cow", "SM_Animal_Cow_Stage03_Adult"), 2: ("Sheep", "SM_Animal_Sheep_Stage03_Adult"),
        3: ("Bee", "SM_Animal_Beehive_Stage03_Full")}
PEN = "/Game/Farm/Blueprints/BP_AnimalPen"
TOOLS = {"Hoe": "SM_Tool_Hoe", "Water": "SM_Tool_WateringCan", "Scythe": "SM_Tool_Scythe", "Weed": "SM_Tool_HandFork", "Tend": "SM_Tool_PruningSnips",
         "Spread": "SM_Farm_CompostSack"}
# recipe: (name in the prompt, inputs, value of any other crop, cost of a batch, output, seconds, keeps grade, speed stat, event)
MACHINES = {
    "Mill": ("mill", {"Wheat": 1}, 0, 2, "Flour", 20, True, "Farm.MillSpeed", "Farm.Milled"),
    "Press": ("olive press", {"Olive": 1}, 0, 3, "OliveOil", 30, True, "Farm.PressSpeed", "Farm.Pressed"),
    "Compost": ("compost bin", {"Greens": 1}, 2, 4, "Compost", 45, False, "", ""),
}


# ------------------------------------------------------------------ helpers

def _actors(): return unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
def _world(): return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def _guard():
    if not hasattr(unreal, "PestPlotComponent"): raise RuntimeError("The PestPesto module is not compiled in this editor. Build it first.")
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor(): raise RuntimeError("Stop Play first.")


_meshes = {}
def mesh(*names):
    """The first of these models that is imported, or None. A Soft Ink version wins over an older one with the same name."""
    if not _meshes:
        for data in unreal.AssetRegistryHelpers.get_asset_registry().get_assets_by_class(unreal.TopLevelAssetPath("/Script/Engine", "StaticMesh")):
            name, path = str(data.asset_name), str(data.package_path)
            if name not in _meshes or "SoftInk" in path: _meshes[name] = data
    found = next((n for n in names if n in _meshes), None)
    if not found: unreal.log_warning(f"Farm: model {names[0]} is not imported")
    return _meshes[found].get_asset() if found else None


def models(crop):
    """The names of the four stages and the harvest. The two old trees have three models for the four stages."""
    name = crop["Name"]
    if name in MODELS: return MODELS[name]
    stages = (f"SM_Farm_{name}Tree_Stage0{i}" for i in (1, 2, 2, 3)) if crop["bTree"] else (f"SM_Farm_{name}_Stage0{i}" for i in (1, 2, 3, 4))
    return (*stages, f"SM_Farm_{name}_Harvest")


def plants():
    """Every crop and stage."""
    out = {}
    for crop in CROPS:
        for stage, model in enumerate(models(crop)[:4], 1):
            found = mesh(model)
            if found: out[f"{crop['Name']}_{stage}"] = found
    return out


def _dress(look):
    for name, value in (("plants", plants()), ("untilled", mesh("SM_Farm_UntilledPlot")), ("tilled", mesh("SM_Farm_SoilPlot")),
                        ("weeds", [m for m in (mesh("SM_Farm_Weed_A"), mesh("SM_Farm_Weed_B")) if m]), ("pests", mesh("SM_Farm_PestCluster")),
                        ("stake", mesh("SM_Farm_CropStake"))):
        look.set_editor_property(name, value)


# ------------------------------------------------------------------ items

def stand_ins(folder):
    """Imports the older models of STAND_INS that are not in the project yet, from Art/Blender/Crops of a clone of the repo."""
    _guard()
    mesh("SM_Farm_SoilPlot")      # reads the list of models
    tasks = []
    for part in STAND_INS:
        files = sorted(glob.glob(f"{folder}/{part}/SM_*.fbx"))
        if not files: raise RuntimeError(f"No models in {folder}/{part}")
        for file in files:
            name = os.path.splitext(os.path.basename(file))[0]
            if name in _meshes or (part == "Grapevine/Varieties" and "Sangiovese" not in name): continue
            task = unreal.AssetImportTask()
            task.filename, task.destination_path, task.destination_name = file, f"/Game/Farm/Crops/{part.split('/')[0]}", name
            task.automated = task.save = True
            options = unreal.FbxImportUI()
            options.import_mesh, options.import_as_skeletal, options.import_materials, options.import_textures, options.import_animations = True, False, True, True, False
            options.automated_import_should_detect_type = False
            options.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
            options.static_mesh_import_data.combine_meshes = True
            task.options = options
            tasks.append(task)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    _meshes.clear()
    missing = [str(task.destination_name) for task in tasks if not mesh(str(task.destination_name))]
    if missing: raise RuntimeError(f"Did not import: {', '.join(missing)}")
    return len(tasks)


def icons():
    """The pictures made by Art/Blender/Scripts/softink/farm_goods.py. Old ones with the same name are replaced in place."""
    _guard()
    folder = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "SourceArt/Farm/Icons/SoftInk"
    tasks = []
    for file in sorted(glob.glob(f"{folder}/T_Icon_*.png")):
        task = unreal.AssetImportTask()
        task.filename, task.destination_path, task.destination_name = file, ICONS, os.path.splitext(os.path.basename(file))[0]
        task.automated = task.replace_existing = True
        task.factory = unreal.TextureFactory()
        tasks.append(task)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    for task in tasks:
        icon = unreal.load_asset(f"{ICONS}/{task.destination_name}")
        icon.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
        icon.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_EDITOR_ICON)
        EAL.save_loaded_asset(icon, only_if_is_dirty=False)
    return len(tasks)


def items():
    """Adds what is missing. Existing items keep their place in the list, because saves store the number."""
    _guard()
    data = unreal.load_asset(DATA)
    listed = list(data.get_editor_property("Items"))
    rows = [(asset, name, category, text, models) for name, (asset, category, text, models) in GOODS.items()]
    for crop in CROPS:
        name = crop["Name"]
        rows.append((f"DA_Item_Crop_{name}", name, "Harvest", "Found in the woods. Cook it in the trattoria." if crop.get("bWild") else "Fresh from the field. Cook it in the trattoria.", (models(crop)[4],)))
        if not crop["bTree"]: rows.append((f"DA_Item_Seed_{name}", f"{name} Seeds", "Seeds", "Plant on tilled soil.", ()))
    added = []
    for asset, name, category, text, shapes in rows:
        path = f"{ITEMS}/{asset}"
        item = unreal.load_asset(path) if EAL.does_asset_exist(path) else None
        if not item:
            item = EAL.duplicate_asset(f"{ITEMS}/DA_Item_{'Seed' if category == 'Seeds' else 'Crop'}_Tomato", path)
            icon = f"{ICONS}/T_Icon_{name.replace(' ', '')}"
            for key, value in (("DisplayName", "Olive Oil" if name == "OliveOil" else name), ("Description", text),
                               ("Category", category), ("Mesh", mesh(*shapes) if shapes else None),
                               ("Icon", unreal.load_asset(icon) if EAL.does_asset_exist(icon) else None)):
                item.set_editor_property(key, value)
            EAL.save_loaded_asset(item, only_if_is_dirty=False)
        if item not in listed:
            listed.append(item)
            added.append(asset)
    data.set_editor_property("Items", listed)
    EAL.save_loaded_asset(data, only_if_is_dirty=False)
    return added


# ------------------------------------------------------------------ Blueprints

def plot():
    """BP_FarmPlot keeps its box, name and place in the fields. The two C++ components do the rest."""
    _guard()
    bp = unreal.load_asset(PLOT)
    _component(bp, "Plot", unreal.PestPlotComponent)
    _dress(_component(bp, "Look", unreal.PestPlotLookComponent))
    for old in ("Soil", "Crop", "Stake"):
        part = _component(bp, old, unreal.StaticMeshComponent)
        part.set_editor_property("static_mesh", None)
        part.set_editor_property("visible", False)
        part.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    _compile(bp)
    EAL.save_loaded_asset(bp, only_if_is_dirty=False)


def tools():
    _guard()
    bp = unreal.load_asset(FARMER)
    held = {name: mesh(model) for name, model in TOOLS.items()}
    _component(bp, "FarmWork", unreal.PestFarmWorkComponent).set_editor_property("tools", {k: m for k, m in held.items() if m})
    _compile(bp)
    EAL.save_loaded_asset(bp, only_if_is_dirty=False)


def pens():
    """BP_AnimalPen keeps its fence, animals and sign. The C++ component does the rest. build() tells each pen in the map which animal it has."""
    _guard()
    bp = unreal.load_asset(PEN)
    _component(bp, "Animals", unreal.PestAnimalPenComponent)
    _compile(bp)
    EAL.save_loaded_asset(bp, only_if_is_dirty=False)


# ------------------------------------------------------------------ maps

def _ground(x, y):
    """Height of the land there, for places on a slope."""
    hit = unreal.SystemLibrary.line_trace_single(_world(), unreal.Vector(x, y, 20000), unreal.Vector(x, y, -20000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
                                                 True, [], unreal.DrawDebugTrace.NONE, True)
    if not hit: raise RuntimeError(f"No ground at {x}, {y}")
    return hit.to_tuple()[4].z      # location of the hit


def _set_pens():
    """Which animal lives in each BP_AnimalPen of the open map."""
    for actor in _actors().get_all_level_actors():
        part = actor.get_component_by_class(unreal.PestAnimalPenComponent)
        if part:
            animal, model = PENS[int(actor.get_editor_property("Kind"))]
            part.set_editor_property("animal", animal)
            part.set_editor_property("extra_model", mesh(model))


class Farm:
    def __init__(self, folder, tag=TAG): self.folder, self.tag = folder, tag

    def spawn(self, cls, label, at, yaw=0.0, half=None, model=None, scale=1.0, tags=()):
        """at: where it stands, in Unreal's centimetres."""
        actor = _actors().spawn_actor_from_class(cls, unreal.Vector(*at), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
        actor.set_actor_label(label)
        actor.set_folder_path(self.folder)
        actor.tags = [*tags, self.tag]
        shape = mesh(*((model,) if isinstance(model, str) else model)) if model else None
        if shape:
            actor.get_editor_property("model").set_static_mesh(shape)
            actor.get_editor_property("model").set_relative_scale3d(unreal.Vector(scale, scale, scale))
            box = shape.get_bounding_box()
            half = half or [max(20.0, scale * max(abs(low), abs(high))) for low, high in ((box.min.x, box.max.x), (box.min.y, box.max.y))] + [max(20.0, scale * box.max.z / 2)]
        if half: actor.set_editor_property("half_size", unreal.Vector(*half))
        return actor

    def zone(self, label, points, margin=250.0):
        """An unseen box around these places. Upgrades that work "on the farm" look for its tag (PestEffectsState.cpp)."""
        if not points: return
        low = [min(p[i] for p in points) - margin for i in (0, 1)]
        high = [max(p[i] for p in points) + margin for i in (0, 1)]
        actor = self.spawn(unreal.TriggerBox, f"Zone_{label}", ((low[0] + high[0]) / 2, (low[1] + high[1]) / 2, 150), tags=(ZONE,))
        actor.get_component_by_class(unreal.BoxComponent).set_box_extent(unreal.Vector((high[0] - low[0]) / 2, (high[1] - low[1]) / 2, 400), True)

    def water(self, label, at, yaw=0.0, seconds=1.2, **more):
        self.spawn(unreal.PestWaterSource, label, at, yaw, **more).get_editor_property("source").set_editor_property("fill_seconds", seconds)

    def machine(self, kind, at, yaw=0.0, full=None, **more):
        actor = self.spawn(unreal.PestFarmMachine, f"Farm_{kind}", at, yaw, **more)
        name, inputs, any_crop, cost, output, seconds, grade, stat, event = MACHINES[kind]
        part = actor.get_editor_property("machine")
        for key, value in (("name", unreal.Text(name)), ("inputs", inputs), ("any_crop_value", any_crop), ("batch_cost", cost), ("output", output),
                           ("batch_seconds", seconds), ("keeps_grade", grade), ("speed_stat", stat), ("done_event", event)):
            part.set_editor_property(key, value)
        actor.set_editor_property("swap_name", f"Farm.{kind}")
        if full: actor.set_editor_property("full_model", mesh(full))

    def seeds(self, at, yaw=0.0):
        self.spawn(unreal.PestSeedBox, "Farm_SeedDrawers", at, yaw, model=("SM_Farm_Crate_Harvest", "SM_Farm_HarvestBasket"))

    def grown(self, name, x, y, yaw=0.0, z=None):
        """A vine, cocoa tree or forage spot, on the ground, or at height z where a roof is above it or the land you see is not the land you walk on."""
        wild, half = name in ("Mushroom", "Truffle"), {"Grape": (100, 40, 90), "Cocoa": (60, 60, 110)}.get(name, (45, 45, 20))
        self.count = getattr(self, "count", 0) + 1
        actor = self.spawn(unreal.PestFarmPlot, f"{'Forage' if wild else 'Farm'}_{name}_{self.count}", (x, y, _ground(x, y) if z is None else z), yaw, half=half, tags=({"Grape": "Vineyard", "Cocoa": "Greenhouse"}.get(name, f"Forage_{self.count}"),))      # each place its own, because they lie far apart
        _dress(actor.get_editor_property("look"))
        actor.get_editor_property("look").set_editor_property("soil_height", 0.0)
        actor.get_editor_property("look").set_editor_property("turned", name != "Grape")
        actor.get_editor_property("plot").set_editor_property("fixed_tree", name)

    def plot(self, label, field, at, tree=None, yaw=0.0):
        actor = self.spawn(unreal.PestFarmPlot, label, at, yaw, half=(55, 55, 95) if tree else (50, 50, 20), tags=(field,))
        _dress(actor.get_editor_property("look"))
        if tree:
            actor.get_editor_property("plot").set_editor_property("fixed_tree", tree)
            actor.get_editor_property("look").set_editor_property("soil_height", 0.0)


def farm_valley(farm):
    for actor in _actors().get_all_level_actors():      # Field1_Plot_1_0 belongs to Field_1
        if actor.get_class().get_name() == "BP_FarmPlot_C" and "_Plot_" in actor.get_actor_label():
            actor.tags = [actor.get_actor_label().split("_")[0].replace("Field", "Field_")]
    # The work yard between the first field and the pens. The old well by the farmhouse works too.
    farm.water("Farm_Tap", (15, -420, 0), 0, model="SM_Farm_StandpipeTap")
    farm.water("Farm_Well", (-2050, -2300, -3), seconds=2, half=(115, 115, 110))
    farm.machine("Compost", (-180, -770, -3), 0, model="SM_Farm_CompostBin_Empty", full="SM_Farm_CompostBin_Full")
    farm.machine("Mill", (-170, -480, -3), 0, model="SM_Farm_HandMill")
    farm.machine("Press", (-170, -330, -3), 0, model="SM_Farm_OlivePress")
    farm.spawn(unreal.PestSprinkler, "Farm_Sprinkler_Field4", (1000, 530, 0), model="SM_Farm_Sprinkler").get_editor_property("sprinkler").set_editor_property("radius", 330)
    # Four trees of the old orchard, now real ones.
    for i, (tree, x, y) in enumerate((("Olive", 379, 1749), ("Lemon", 436, 1313), ("Lemon", 870, 1730), ("Olive", 865, 1304))):
        for actor in _actors().get_all_level_actors():
            if isinstance(actor, unreal.StaticMeshActor) and str(actor.get_folder_path()) == "Valley/Orchard" and "Tree" in actor.get_actor_label():
                at = actor.get_actor_location()
                if abs(at.x - x) < 60 and abs(at.y - y) < 60: _actors().destroy_actor(actor)
        farm.plot(f"Farm_{tree}Tree_{i + 1}", "Orchard", (x, y, -3), tree, yaw=i * 77)
    farm.seeds((-170, -200, -3))
    # A row of vines and a cocoa tree in the orchard, mushrooms and truffles under its trees. Check these places in the map: they were chosen from the plan.
    for x in (520, 730): farm.grown("Grape", x, 1530)
    farm.grown("Cocoa", 625, 1760)
    for name, x, y in (("Mushroom", 300, 1660), ("Mushroom", 950, 1220), ("Truffle", 470, 1830), ("Truffle", 780, 1220)): farm.grown(name, x, y)


def l_valley(farm):
    """Plan metres of LevelArchitecture.md turned into Unreal's centimetres: x east, y north becomes -y."""
    # The six beds of the Orto di Casa. The parcels follow when fields can be bought in this map.
    for i in range(3):
        for j in range(2):
            x, y = -49 + (i - 1) * 2.82, -1.5 + (j - 0.5) * 3.04
            for k in range(4):
                px, py = x + (0.52 if k % 2 else -0.52), y + (0.54 if k > 1 else -0.54)
                farm.plot(f"Orto_Plot_{i * 2 + j}_{k}", "Orto", (px * 100, -py * 100, 22))
    farm.water("Orto_Tap", (-4460, -90, 0), 180, model="SM_Farm_StandpipeTap")
    farm.water("Cortile_Well", (-4320, -1300, 0), seconds=2, half=(125, 125, 110))
    farm.machine("Compost", (-5200, -420, 8), 90, model="SM_Farm_CompostBin_Empty", full="SM_Farm_CompostBin_Full")
    farm.machine("Mill", (-6600, 2900, 210), half=(385, 385, 180))      # the windmill itself, on its knoll
    farm.machine("Press", (-4380, -1760, 8), model="SM_Farm_OlivePress")
    for tree, x, y in (("Lemon", -40.0, 8.0), ("Olive", -35.5, 15.0)): farm.plot(f"Cortile_{tree}Tree", "Orchard", (x * 100, -y * 100, 8), tree)
    farm.seeds((-4390, 120, 0), 180)
    # First row of the vineyard, cocoa in the greenhouse, forage at the edge of the valley. Check these places in the map: they were chosen from the plan.
    for i in range(4): farm.grown("Grape", -8600 + i * 220, -3040, z=148)
    farm.grown("Cocoa", -6400, 150, z=0)
    for name, x, y in (("Mushroom", -74, 15), ("Mushroom", -60, 16.5), ("Mushroom", -30, 30), ("Truffle", -65.5, 16.5), ("Truffle", -76, 8)): farm.grown(name, x * 100, -y * 100, z=3 if name == "Truffle" else None)


def _zones(farm):
    """One box per field, one around each pen and one around the machines, so the trattoria between them stays out."""
    groups = {}
    for actor in _actors().get_all_level_actors():
        at = actor.get_actor_location()
        if actor.get_component_by_class(unreal.PestPlotComponent): groups.setdefault(str(actor.tags[0]) if actor.tags else "Plots", []).append((at.x, at.y))
        elif actor.get_component_by_class(unreal.PestFarmMachineComponent): groups.setdefault("Yard", []).append((at.x, at.y))
        elif actor.get_class().get_name() == "BP_AnimalPen_C":
            middle, half = actor.get_actor_bounds(False)
            groups[actor.get_actor_label()] = [(middle.x - half.x, middle.y - half.y), (middle.x + half.x, middle.y + half.y)]
    for label, points in groups.items(): farm.zone(label, points)


LAYOUTS = {"FarmValley": (farm_valley, "Valley/Farming"), "L_Valley": (l_valley, "Valley/Farming")}


def _back_up(path, name):
    """Once, before the first build. A map that keeps its actors in separate files is copied as files, because duplicating it only takes the loaded ones."""
    full = unreal.Paths.convert_relative_path_to_full
    content, inside = full(unreal.Paths.project_content_dir()), path.replace("/Game/", "", 1)
    if not os.path.isdir(f"{content}__ExternalActors__/{inside}"):
        copy = f"{path.rsplit('/', 1)[0]}/Backup/{name}_BeforeFarming"
        if not EAL.does_asset_exist(copy) and not EAL.duplicate_asset(path, copy): raise RuntimeError(f"Could not back up {path}. Nothing was changed.")
        return
    target = f"{full(unreal.Paths.project_saved_dir())}Farming/Backup/{name}"
    if os.path.isdir(target): return
    shutil.rmtree(target + "_part", ignore_errors=True)      # a copy that was cut off
    os.makedirs(os.path.dirname(f"{target}_part/{inside}"))
    shutil.copy2(f"{content}{inside}.umap", f"{target}_part/{inside}.umap")
    for part in ("__ExternalActors__", "__ExternalObjects__"):
        if os.path.isdir(f"{content}{part}/{inside}"): shutil.copytree(f"{content}{part}/{inside}", f"{target}_part/{part}/{inside}")
    os.rename(target + "_part", target)


FARMLAND = (-9200, -2500, -3600, 4200)      # the farm and the trattoria
VALLEY = (-9200, 7000, -3600, 4200)         # and the animal yard


def _load(area):
    """Loads this part of a map that streams, so build() finds what it placed before and what stands there."""
    found = unreal.WorldPartitionBlueprintLibrary.get_actor_descs()
    x0, x1, y0, y1 = area
    unreal.WorldPartitionBlueprintLibrary.load_actors([d.guid for d in found if d.bounds.min.x < x1 and d.bounds.max.x > x0 and d.bounds.min.y < y1 and d.bounds.max.y > y0])


def build(again=False):
    _guard()
    name, path = _world().get_name(), _world().get_path_name().split(".")[0]
    if name not in LAYOUTS: raise RuntimeError(f"No layout for {name}. Open one of: {', '.join(LAYOUTS)}")
    _back_up(path, name)
    if name == "L_Valley": _load(FARMLAND)
    if not again and any(TAG in [str(t) for t in a.tags] and a.get_component_by_class(unreal.PestPlotComponent) for a in _actors().get_all_level_actors()):
        raise RuntimeError("This map has its farm already. Making it anew loses the crops planted there in saved games. build(again=True) does it anyway.")
    for actor in _actors().get_all_level_actors():
        if TAG in [str(t) for t in actor.tags]: _actors().destroy_actor(actor)
    layout, folder = LAYOUTS[name]
    farm = Farm(folder)
    layout(farm)
    _zones(farm)
    _set_pens()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    return check()


DECOR = "FarmHiddenDecor"


def hide_bed_decor(undo=False):
    """The valley's show cabbages and tomatoes that stand in the six beds of the Orto in L_Valley go into two hidden actors, so the players have the beds to themselves.
    Safe to run twice. hide_bed_decor(undo=True) puts the plants back into the actors they came from. Returns the visible and hidden numbers."""
    return _set_decor_aside(("Cabbage", "Tomato"), "Beds", lambda field: field == "Orto", undo)


def _set_decor_aside(crops, suffix, wanted, undo):
    """Moves the show crops that stand on the plots of the wanted fields into hidden actors named V_crop<Crop>_<suffix>."""
    _guard()
    if _world().get_name() != "L_Valley": raise RuntimeError("Open L_Valley first")
    _load(FARMLAND)
    actors = _actors().get_all_level_actors()
    by_name = {a.get_actor_label(): a for a in actors}
    part = lambda actor: actor.get_component_by_class(unreal.InstancedStaticMeshComponent)
    places = lambda comp: [comp.get_instance_transform(i, True) for i in range(comp.get_instance_count())]
    key = lambda t: tuple(round(v, 1) for v in (*t.translation.to_tuple(), *t.scale3d.to_tuple(), *(abs(q) for q in (t.rotation.x, t.rotation.y, t.rotation.z, t.rotation.w))))
    beds = [a.get_actor_location() for a in actors if a.get_component_by_class(unreal.PestPlotComponent) and any(wanted(str(t)) for t in a.tags)]
    if not beds: raise RuntimeError("These beds have no plots yet")
    in_bed = lambda t: any(abs(t.translation.x - b.x) < 60 and abs(t.translation.y - b.y) < 60 for b in beds)
    out = {}
    for crop in crops:
        copy_label = f"V_crop{crop}_{suffix}"
        label = next((n for n in by_name if n.startswith(f"V_crop{crop}_") and n.rsplit("_", 1)[1].isdigit()), None)      # the number is how many there were
        if not label: raise RuntimeError(f"No V_crop{crop}_<number> in this map")
        source, copy = by_name[label], by_name.get(copy_label)
        before = places(part(source))
        source.modify()      # adding and removing instances does not mark the map as changed, so it would not be saved
        part(source).modify()
        if undo and copy:
            there = set(map(key, before))
            for t in places(part(copy)):
                if key(t) not in there: part(source).add_instance(t, True)
            _actors().destroy_actor(copy)
            copy = None
        elif not undo:
            inside = {i for i, t in enumerate(before) if in_bed(t)}
            if inside and not copy:
                copy = _actors().duplicate_actor(source)
                copy.set_actor_label(copy_label)
                copy.set_actor_transform(source.get_actor_transform(), False, True)
                for i in reversed(range(len(before))):
                    if i not in inside: part(copy).remove_instance(i)
                copy.set_editor_property("tags", [DECOR])
                copy.set_actor_hidden_in_game(True)
                copy.set_actor_enable_collision(False)
                part(copy).set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
                part(copy).set_visibility(False)      # also in the editor
            if inside:
                if not {key(before[i]) for i in inside} <= set(map(key, places(part(copy)))): raise RuntimeError(f"{label}: {copy_label} does not hold the same plants. Nothing was removed.")
                for i in sorted(inside, reverse=True): part(source).remove_instance(i)
            if not set(map(key, before)) <= set(map(key, places(part(source)) + (places(part(copy)) if copy else []))): raise RuntimeError(f"{label}: plants moved or got lost. Don't save, reopen the map.")
        out[label] = (part(source).get_instance_count(), part(copy).get_instance_count() if copy else 0)
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    return out


# ------------------------------------------------------------------ the fields for sale and the animals of L_Valley

SECTION = "/Game/Farm/Blueprints/BP_FieldSection"
# Plan metres of LevelArchitecture.md. A field is one row of four beds with 16 plots, as in the balanced numbers. field: (middle x, y of the row, x of its sign).
# The signs stand on both sides of the path between the parcels. Only fields with a price in economy.json are made.
FIELDS = {2: (-36, -13.46, -42.6), 3: (-36, -16.5, -42.6), 4: (-36, -19.54, -42.6), 5: (-52, -13.46, -45.4), 6: (-52, -16.5, -45.4), 7: (-52, -19.54, -45.4)}
FIELD_CROPS = {2: "Carrot", 3: "Tomato", 4: "Cabbage", 5: "Pumpkin", 6: "Corn", 7: "Wheat"}      # the show crops that stand there
OVERGROWN = ("SM_Env_TallGrassDry", "SM_Env_WeedTuft", "SM_Env_Thistle", "SM_Env_Bramble")
# Kind: (label, middle x, y, size in cm, animals). The yards have their fences and houses already, so the pens stand in the free part of each yard.
YARDS = {0: ("Coop", 14, -2.8, 420, 4), 1: ("CowPaddock", 61, -1.6, 660, 2), 2: ("SheepFold", 19.5, -15, 640, 3), 3: ("Beehives", 37, 28.4, 560, 3)}


def _beds(field):
    """The middles of the 16 plots of a field, in plan metres."""
    x, y, _ = FIELDS[field]
    return [(x + (i - 1.5) * 2.82 + side * 0.52, y + end * 0.54) for i in range(4) for end in (-1, 1) for side in (-1, 1)]


def _part(actor, name):
    """A component of a Blueprint actor by its name there."""
    return next(c for c in actor.get_components_by_class(unreal.SceneComponent) if c.get_name() == name)


def _field(farm, have, number, price):
    x, y, sign_x = FIELDS[number]
    tag, folder = f"Field_{number}", f"Valley/Farming/Field_{number}"
    farm.folder = folder
    plots = []
    for i, (px, py) in enumerate(_beds(number)):
        label = f"Field{number}_Plot_{i}"
        if label not in have: have[label] = farm.spawn(unreal.load_asset(PLOT).generated_class(), label, (px * 100, -py * 100, 22), tags=(tag,))
        plots.append(have[label])
    wild, dice = [], random.Random(number)
    models = [m for m in map(mesh, OVERGROWN) if m]
    if not models: raise RuntimeError("None of the models for the overgrown fields is imported")
    for i in range(20):                                              # five on each bed
        label = f"Field{number}_Wild_{i}"
        if label not in have:
            at = x + (i // 5 - 1.5) * 2.82 + dice.uniform(-0.8, 0.8), y + dice.uniform(-0.8, 0.8)
            actor = have[label] = farm.spawn(unreal.StaticMeshActor, label, (at[0] * 100, -at[1] * 100, 24), dice.uniform(0, 360))
            part = actor.static_mesh_component
            part.set_static_mesh(models[i % len(models)])
            part.set_collision_profile_name("NoCollision")
            part.set_world_scale3d(unreal.Vector(*[dice.uniform(0.6, 0.9)] * 3))
        wild.append(have[label])
    label = f"Field_{number}"
    if label not in have: have[label] = farm.spawn(unreal.load_asset(SECTION).generated_class(), label, (x * 100, -y * 100, 0))
    section = have[label]
    for name, value in (("FieldId", number), ("Price", price), ("Plots", plots), ("WildActors", wild)): section.set_editor_property(name, value)
    for name in ("TilledGround", "WildGround"): _part(section, name).set_static_mesh(None)      # the raised beds have their own soil
    # The sign's text is on its +X side. It faces the path between the parcels.
    _part(section, "Sign").set_world_location_and_rotation(unreal.Vector(sign_x * 100, -y * 100, 0), unreal.Rotator(roll=0, pitch=0, yaw=180 if sign_x < x else 0), False, True)


def parcels(undo=False):
    """Adds the fields for sale and the animal pens to L_Valley. Safe to run twice: what is there stays, so planted crops do too, and only prices and sizes are set again.
    parcels(undo=True) takes away what it added, with every crop on it, and brings the show crops back."""
    _guard()
    if _world().get_name() != "L_Valley": raise RuntimeError("Open L_Valley first")
    _back_up(_world().get_path_name().split(".")[0], "L_Valley")
    _load(VALLEY)
    prices = {f["id"]: f["price"] for f in json.load(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()) + "Data/economy.json", encoding="utf-8"))["fields"]}
    fields = [n for n in FIELDS if n in prices]
    crops = [FIELD_CROPS[n] for n in fields]
    ours = lambda: {a.get_actor_label(): a for a in _actors().get_all_level_actors() if PARCEL in [str(t) for t in a.tags]}
    if undo:
        _set_decor_aside(crops, "Fields", lambda tag: tag.startswith("Field_"), True)
        for actor in ours().values(): _actors().destroy_actor(actor)
        unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
        return []
    missing = sorted(set(prices) - set(FIELDS) - {1})
    if missing: unreal.log_warning(f"Farm: no place in L_Valley for the fields {missing} of economy.json")
    have, farm = ours(), Farm("Valley/Farming", PARCEL)
    for number in fields: _field(farm, have, number, prices[number])
    farm.folder = "Valley/Farming"
    for parcel, x in ((2, -36), (3, -52)):
        if f"Parcel{parcel}_Tap" not in have: farm.water(f"Parcel{parcel}_Tap", ((x + 5.4) * 100, 1160, 0), 180, model="SM_Farm_StandpipeTap")
    for tree, y in (("Lemon", 1.0), ("Olive", -4.0)):                # between the Orto and the greenhouse. With the two in the cortile, two of each as in the balanced numbers
        if f"Farm_{tree}Tree_2" not in have: farm.plot(f"Farm_{tree}Tree_2", "Orchard", (-5540, -y * 100, 0), tree)
    for i, dx in enumerate((-2.82, 2.82)):                           # together they reach the 16 plots of field 4 and no others
        x, y, _ = FIELDS[4]
        if f"Farm_Sprinkler_Field4_{i}" not in have:
            farm.spawn(unreal.PestSprinkler, f"Farm_Sprinkler_Field4_{i}", ((x + dx) * 100, -y * 100, 0), model="SM_Farm_Sprinkler").get_editor_property("sprinkler").set_editor_property("radius", 230)
    for kind, (label, x, y, size, animals) in YARDS.items():
        if label not in have: have[label] = farm.spawn(unreal.load_asset(PEN).generated_class(), label, (x * 100, -y * 100, 0))
        pen = have[label]
        for name, value in (("Kind", kind), ("PenSize", size), ("AnimalCount", animals)): pen.set_editor_property(name, value)
        fence = _part(pen, "Fence")
        fence.set_visibility(kind == 3)                              # the meadow has no fence of its own
        fence.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS if kind == 3 else unreal.CollisionEnabled.NO_COLLISION)
    _set_pens()
    for number in fields:
        if f"Zone_Field_{number}" not in have: farm.zone(f"Field_{number}", [(x * 100, -y * 100) for x, y in _beds(number)], 100)
    for label, x, y, size, _ in YARDS.values():
        if f"Zone_{label}" not in have: farm.zone(label, [(x * 100 - size / 2, -y * 100 - size / 2), (x * 100 + size / 2, -y * 100 + size / 2)])
    print("show crops, visible and hidden:", _set_decor_aside(crops, "Fields", lambda tag: tag.startswith("Field_"), False))      # saves the map too
    return check()


def check():
    """Says what is missing. An empty list is good."""
    problems = []
    names = {i.get_name() for i in unreal.load_asset(DATA).get_editor_property("Items") if i}
    need = {asset for asset, *_ in GOODS.values()} | {f"DA_Item_Crop_{c['Name']}" for c in CROPS} | {f"DA_Item_Seed_{c['Name']}" for c in CROPS if not c["bTree"]}
    problems += [f"DA_GameData has no {n}" for n in sorted(need - names)]
    have = plants()
    problems += [f"no model for {c['Name']} stage {s}" for c in CROPS for s in range(1, 5) if f"{c['Name']}_{s}" not in have]
    problems += [f"no model for the tool {name}" for name, model in TOOLS.items() if not mesh(model)]
    actors = _actors().get_all_level_actors()
    count = lambda cls: len([a for a in actors if a.get_component_by_class(cls)])
    plots, water, machines = count(unreal.PestPlotComponent), count(unreal.PestWaterSourceComponent), count(unreal.PestFarmMachineComponent)
    if not plots: problems.append("no plots in this map have the new component: run plot(), then reopen the map")
    if water < 1 or machines < 3: problems.append(f"{water} water sources and {machines} machines: run build()")
    if not any(ZONE in [str(t) for t in a.tags] for a in actors): problems.append(f"no box with the tag {ZONE}, so upgrades for being on the farm do nothing: run build()")
    if not count(unreal.PestSeedBoxComponent): problems.append("no seed drawers: run build()")
    grows = {str(a.get_component_by_class(unreal.PestPlotComponent).get_editor_property("fixed_tree")) for a in actors if a.get_component_by_class(unreal.PestPlotComponent)}
    problems += [f"no {c['Name']} grows in this map" for c in CROPS if c["bTree"] and c["Name"] not in grows]
    if _world().get_name() == "L_Valley":
        there = {a.get_actor_label() for a in actors}
        problems += [f"{label} is not in this map: run parcels()" for label in [f"Field_{n}" for n in range(2, 7)] + [y[0] for y in YARDS.values()] if label not in there]
    for actor in actors:
        part = actor.get_component_by_class(unreal.PestAnimalPenComponent)
        if part and str(part.get_editor_property("animal")) == "None": problems.append(f"{actor.get_actor_label()} doesn't know its animal: run build()")
    for line in problems: unreal.log_warning(f"Farm: {line}")
    unreal.log(f"Farm: {plots} plots, {water} water sources, {machines} machines, {len(problems)} problems")
    return problems
