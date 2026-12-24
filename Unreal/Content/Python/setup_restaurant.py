"""Puts the restaurant into a map: the rules actor, every station, the tables, the pass, the way in and the queue.

Re-runnable. Stop Play first, open the map, then in the editor's Python console:
    import setup_restaurant; setup_restaurant.build()

Needs the compiled PestPesto module. Knows two maps:
    FarmValley  the old farm, no longer the place to test (D-47). Stations go over the counters of Trattoria L1, and the old kitchen Blueprints
                are swapped for plain meshes. The map is copied to Farm/Maps/Backup first.
    L_Valley    the day map of the game, with the Soft Ink trattoria. The kitchen gets furnished in the slots K01 to K17 of LevelArchitecture.md, and
                tables come from the dining tables that already stand in the sala.
Everything it adds has the tag PestRestaurantSetup and is replaced on the next run. To move something, change its line here.
"""
import math

import unreal

TAG = "PestRestaurantSetup"
ART = "/Game/Restaurant/Service"                       # materials and drink variants made by this script
OLD = ("BP_Restaurant_C", "BP_CookStation_C", "BP_ServingPass_C", "BP_Customer_C")
FLOOR = 0.09                                           # L_Valley: floor of the trattoria, metres
SEAT, PLATE, TOP = 0.80, 0.32, 0.765                   # L_Valley: feet and plate from the table's centre, plate height

EAL, MEL = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
Kind = unreal.PestSpotKind if hasattr(unreal, "PestSpotKind") else None

KINDS = ("BOARD", "MORTAR", "BENCH", "DAIRY", "STOVE", "OVEN", "PLATING", "BAR", "SINK", "TABLE", "PASS", "MENU_BOARD", "PANTRY", "SIGN",
         "ENTRANCE", "QUEUE")

# What the rules ask for by name, and the meshes that can play the part. The first one that is imported wins.
MODELS = {
    "Plate": ("SM_Restaurant_DinnerPlate",), "SidePlate": ("SM_Restaurant_SidePlate",), "Bowl": ("SM_Restaurant_SoupBowl",),
    "PastaBowl": ("SM_Restaurant_PastaBowl",), "Board": ("SM_Kitchen_CuttingBoard",),
    "Glass": ("SM_Drink_Glass",), "TallGlass": ("SM_Drink_TallGlass", "SM_Drink_Glass"),
    "Cup": ("SM_Drink_Cup",), "WineGlass": ("SM_Drink_WineGlass", "SM_Drink_Glass"),
    "Pot": ("SM_Kitchen_StockPot",), "Pan": ("SM_Kitchen_FryingPan",), "Tray": ("SM_Restaurant_OvalPlatter",),
    "DirtyPlate": ("SM_Plates_Dirty", "SM_Restaurant_DinnerPlate"), "Spill": ("SM_Decal_Spill",),
    "Tool_Chop": ("SM_Kitchen_ChefKnife",), "Tool_Stir": ("SM_Kitchen_CookingSpoon",), "Tool_Flip": ("SM_Kitchen_Spatula",),
    "Tool_Mop": ("SM_Prop_Mop",), "Tool_Write": ("SM_Prop_OrderPad",),
}
# Dishes whose plated model came after the data file. The others name their mesh in restaurant_data.json.
PLATED = ("Minestrone", "RoastGarden", "GardenSalad", "GrilledCorn", "PumpkinSoup", "GnocchiPomodoro", "Parmigiana", "StuffedPeppers",
          "TruffleTagliatelle", "GardenLasagna", "LemonRavioli")
BOILS = ("CookSoup", "CookMinestrone", "CookSauce", "BoilSpaghetti", "BoilGnocchi", "BoilTagliatelle", "BoilRavioli", "CookPumpkin",
         "CookCurd", "CookSyrup", "CookNonnasSoup", "CookPumpkinGnocchi", "CookHoneyCandy")   # these steps use the pot, the rest the pan
DRINKS = {                                             # id: (vessel, colour of the liquid)
    "Lemonade": ("SM_Drink_TallGlass", (0.95, 0.78, 0.22)), "CarrotJuice": ("SM_Drink_TallGlass", (0.95, 0.30, 0.03)),
    "WatermelonGranita": ("SM_Drink_TallGlass", (0.85, 0.09, 0.10)), "Canarino": ("SM_Drink_Cup", (0.90, 0.66, 0.16)),
    "GrainCoffee": ("SM_Drink_Cup", (0.07, 0.028, 0.012)), "HoneyMilk": ("SM_Drink_Cup", (0.92, 0.80, 0.56)),
    "Cappuccino": ("SM_Drink_Cup", (0.62, 0.38, 0.20)), "HotChocolate": ("SM_Drink_Cup", (0.10, 0.03, 0.012)),
    "BasilSpritz": ("SM_Drink_WineGlass", (0.62, 0.66, 0.18)), "HouseRed": ("SM_Drink_WineGlass", (0.16, 0.006, 0.018)),
    "ValleyWhite": ("SM_Drink_WineGlass", (0.88, 0.76, 0.34)),
}
# Kitchen tools as they were modelled: (direction of the working end, direction of its edge or upper side).
# A hand holds a tool with the working end down (-Z) and the edge or upper side forward (+X).
TOOLS = {"Tool_Chop": ((-1, 0, 0), (0, 0, 1)), "Tool_Stir": ((1, 0, 0), (0, 0, 1)), "Tool_Flip": ((1, 0, 0), (0, 0, 1)),
         "Tool_Mop": ((0, 0, -1), (1, 0, 0)), "Tool_Write": ((0, 1, 0), (0, 0, 1))}


# ------------------------------------------------------------------ frames: layout numbers to world centimetres

class TrattoriaL1:
    """Centimetres in the frame of TrattoriaL1_Root: x along the front, y negative towards the kitchen, z from its floor."""
    @staticmethod
    def pos(x, y, z=0.0): return unreal.Vector(-1000 - x, 540 - y, 5 + z)
    @staticmethod
    def yaw(angle): return angle + 180


class Valley:
    """Plan metres of LevelArchitecture.md: x east, y north, z up. Angles are Unreal's."""
    @staticmethod
    def pos(x, y, z=0.0): return unreal.Vector(x * 100, -y * 100, z * 100)
    @staticmethod
    def yaw(angle): return angle


# A model's front, where the cook stands, is its +Y side.
SOUTH, NORTH, EAST, WEST = 0, 180, -90, 90


# ------------------------------------------------------------------ helpers

def _actors(): return unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
def _world(): return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
def _rot(yaw): return unreal.Rotator(roll=0, pitch=0, yaw=yaw)


def _index(class_path):
    """Every asset of a class by name. A Soft Ink version wins over an older one with the same name."""
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    found = {}
    for data in registry.get_assets_by_class(unreal.TopLevelAssetPath(*class_path)):
        name, path = str(data.asset_name), str(data.package_path)
        if name not in found or "SoftInk" in path: found[name] = data
    return found


class Build:
    def __init__(self, frame, folder):
        self.frame, self.folder = frame, folder
        self.meshes, self.missing, self.spots = _index(("/Script/Engine", "StaticMesh")), set(), []

    def mesh(self, *names):
        for name in names:
            if name in self.meshes: return self.meshes[name].get_asset()
        self.missing.add(names[0])
        return None

    def spawn(self, cls, label, at, yaw=0.0, tag=TAG):
        actor = _actors().spawn_actor_from_class(cls, at, _rot(yaw))
        actor.set_actor_label(label)
        actor.set_folder_path(self.folder)
        actor.tags = [tag]
        return actor

    def prop(self, names, at, yaw=0.0, scale=1.0, label=None):
        """A visible piece. Returns None when no such model is imported yet."""
        mesh = self.mesh(*((names,) if isinstance(names, str) else names))
        if not mesh: return None
        actor = self.spawn(unreal.StaticMeshActor, label or mesh.get_name().replace("SM_", ""), self.frame.pos(*at), self.frame.yaw(yaw))
        actor.static_mesh_component.set_static_mesh(mesh)
        actor.set_actor_scale3d(unreal.Vector(scale, scale, scale))
        return actor

    def spot(self, kind, at, half, yaw=0.0, order=0, places=(), plates=(), route=(), approach=(), start=True, furniture=()):
        """at: middle of the box a player looks at. half: half its size in cm. Places and plates: (x, y, z, yaw, scale)."""
        label = f"Spot_{str(kind).split('.')[-1].split(':')[0].title()}_{order + 1}"
        actor = self.spawn(unreal.PestSpot, label, self.frame.pos(*at), self.frame.yaw(yaw))
        actor.get_editor_property("area").set_box_extent(unreal.Vector(*half), True)
        own = actor.get_actor_transform()

        def inside(p):
            world = unreal.Transform(location=self.frame.pos(*p[:3]), rotation=_rot(self.frame.yaw(p[3] if len(p) > 3 else 0)),
                                    scale=unreal.Vector(1, 1, 1) * (p[4] if len(p) > 4 else 1.0))
            return unreal.MathLibrary.make_relative_transform(world, own)
        for name, value in (("kind", kind), ("order", order), ("places", [inside(p) for p in places]), ("plates", [inside(p) for p in plates]),
                            ("route", [inside(p).translation for p in route]), ("approach", [inside(p).translation for p in approach]),
                            ("from_start", start), ("furniture", [piece for piece in furniture if piece])):
            actor.set_editor_property(name, value)
        self.spots.append(actor)
        return actor

    def zone(self, tag, low, high):
        """An unseen box that marks a room for the upgrades."""
        a, b = self.frame.pos(*low), self.frame.pos(*high)
        actor = self.spawn(unreal.TriggerBox, "Zone_Kitchen", (a + b) * 0.5)
        actor.tags = [TAG, tag]
        actor.get_component_by_class(unreal.BoxComponent).set_box_extent(
            unreal.Vector(abs(a.x - b.x) / 2, abs(a.y - b.y) / 2, abs(a.z - b.z) / 2), True)


# ------------------------------------------------------------------ materials and models

def _material(name):
    path = f"{ART}/{name}"
    if EAL.does_asset_exist(path): return unreal.load_asset(path), False
    return unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, ART, unreal.Material, unreal.MaterialFactoryNew()), True


def _node(mat, cls, **values):
    node = MEL.create_material_expression(mat, cls)
    for key, value in values.items(): node.set_editor_property(key, value)
    return node


def liquid():
    """A glossy drink with one colour to set."""
    mat, new = _material("M_Drink")
    if new:
        colour = _node(mat, unreal.MaterialExpressionVectorParameter, parameter_name="Color", default_value=unreal.LinearColor(0.9, 0.7, 0.2, 1))
        rough = _node(mat, unreal.MaterialExpressionConstant, r=0.12)
        MEL.connect_material_property(colour, "", unreal.MaterialProperty.MP_BASE_COLOR)
        MEL.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
        MEL.recompile_material(mat)
        EAL.save_loaded_asset(mat)
    return mat


def golden():
    """The soft gold rim of a golden guest, drawn over their own clothes."""
    mat, new = _material("M_GoldenGuest")
    if new:
        mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
        mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
        mat.set_editor_property("used_with_skeletal_mesh", True)
        rim = _node(mat, unreal.MaterialExpressionFresnel, exponent=2.4, base_reflect_fraction=0.08)
        colour = _node(mat, unreal.MaterialExpressionVectorParameter, parameter_name="Color", default_value=unreal.LinearColor(1.0, 0.62, 0.16, 1))
        light = _node(mat, unreal.MaterialExpressionMultiply)
        MEL.connect_material_expressions(rim, "", light, "A")
        MEL.connect_material_expressions(colour, "", light, "B")
        MEL.connect_material_property(light, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        MEL.recompile_material(mat)
        EAL.save_loaded_asset(mat)
    return mat


def drink(name, source, colour):
    """A copy of the glass with its own liquid. None when the glass has no liquid of its own."""
    slots = [str(slot.material_slot_name) for slot in source.static_materials]
    slot = next((i for i, slot_name in enumerate(slots) if slot_name.endswith("Liquid")), -1)
    if slot < 0: return None
    path = f"{ART}/SM_Drink_{name}"
    mesh = unreal.load_asset(path) if EAL.does_asset_exist(path) else EAL.duplicate_asset(source.get_path_name().split(".")[0], path)
    paint = f"{ART}/MI_Drink_{name}"
    instance = unreal.load_asset(paint) if EAL.does_asset_exist(paint) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        f"MI_Drink_{name}", ART, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(instance, liquid())
    MEL.set_material_instance_vector_parameter_value(instance, "Color", unreal.LinearColor(*colour, 1))
    MEL.update_material_instance(instance)
    mesh.set_material(slot, instance)
    for asset in (instance, mesh): EAL.save_loaded_asset(asset)
    return mesh


def grip(work, face):
    """Turns a tool so that its working end points down and its face forward. Its origin has to be where the hand holds it."""
    turn = unreal.MathLibrary.make_rot_from_xz(unreal.Vector(*face), unreal.Vector(*(-v for v in work)))
    return unreal.MathLibrary.invert_transform(unreal.Transform(location=unreal.Vector(0, 0, 0), rotation=turn))


def rules(b, at):
    """The restaurant actor with everything it can show."""
    models = {}
    for name, meshes in MODELS.items(): models[name] = b.mesh(*meshes)
    for name in PLATED: models[name] = b.mesh(f"SM_Food_{name}_Plated")
    for name, (vessel, colour) in DRINKS.items():
        source = b.mesh(vessel)
        models[name] = drink(name, source, colour) if source else None
    for name in BOILS: models[name] = models["Pot"]

    actor = b.spawn(unreal.PestRestaurant, "PestRestaurant", b.frame.pos(*at))
    actor.set_editor_property("models", {unreal.Name(name): mesh for name, mesh in models.items() if mesh})
    actor.set_editor_property("tool_grips", {unreal.Name(name): grip(*TOOLS[name]) for name in TOOLS})
    actor.set_editor_property("golden_overlay", golden())
    looks = [data.get_asset() for _, data in sorted(_index(("/Script/PestPesto", "PestPlayerLook")).items())]
    actor.set_editor_property("guest_looks", looks)
    if not looks: unreal.log_warning("Restaurant: no character looks yet. Run import_player.py, or guests borrow the players' looks.")
    return actor


# ------------------------------------------------------------------ FarmValley

def _retire(b):
    """The old kitchen Blueprints go, what you see of them stays."""
    old = [actor for actor in _actors().get_all_level_actors() if actor.get_class().get_name() in OLD]
    if not old: return
    path = _world().get_path_name().split(".")[0]
    backup = f"{path.rsplit('/', 1)[0]}/Backup/{path.rsplit('/', 1)[1]}_OldKitchen"
    if not EAL.does_asset_exist(backup) and not EAL.duplicate_asset(path, backup): raise RuntimeError(f"Could not back up {path}. Nothing was changed.")
    for actor in old:
        for part in actor.get_components_by_class(unreal.StaticMeshComponent):
            # Pots, lids and plates on a station are drawn by the new restaurant when somebody cooks.
            if not part.static_mesh or part.get_name() not in ("Base", "Door", "Counter", "Tool1"): continue
            where = part.get_world_transform()
            kept = _actors().spawn_actor_from_class(unreal.StaticMeshActor, where.translation, where.rotation.rotator())
            kept.set_actor_scale3d(where.scale3d)
            kept.static_mesh_component.set_static_mesh(part.static_mesh)
            for slot in range(part.get_num_materials()): kept.static_mesh_component.set_material(slot, part.get_material(slot))
            kept.set_actor_label(f"{actor.get_actor_label()}_{part.get_name()}")
            kept.set_folder_path(b.folder)
        _actors().destroy_actor(actor)


def farm_valley(b):
    _retire(b)
    back, top, half = -610, 92, 34                     # the counter along the back wall

    def station(kind, x, width, y=back, z=top, places=(), order=0):
        b.spot(kind, (x, y, z + 22), (width / 2, half, 30), order=order, places=places or [(x, y, z)])
    b.spot(Kind.PANTRY, (-362, back, 110), (40, 36, 100))
    station(Kind.BOARD, -240, 88, places=[(-234, back + 18, top)])
    station(Kind.MORTAR, -176, 36)
    station(Kind.STOVE, -118, 66, places=[(x, y, 143.5, 0, 0.55) for x, y in ((-105, -612), (-131, -612), (-105, -596), (-131, -596))])
    station(Kind.BENCH, 0, 120)
    station(Kind.SINK, 98.5, 74)
    station(Kind.DAIRY, 182, 78)
    station(Kind.OVEN, 262, 68, places=[(262, -600, z, 0, 0.55) for z in (108, 118, 128)])
    station(Kind.BAR, 356, 96)
    station(Kind.PLATING, -160, 130, y=-440, z=96)
    b.spot(Kind.PASS, (85, -438, 112), (85, 34, 34), places=[(85 + 34 * (i % 3 - 1), -438 + 15 * (1 if i > 2 else -1), 96) for i in range(6)])

    b.prop("SM_Station_Mortar", (-176, back, top), scale=0.8)
    b.prop("SM_Station_Mortar_Pestle", (-172, back, top + 11), scale=0.8)
    for names, x, y, z, yaw in (
            ("SM_Kitchen_RollingPin", -10, back + 6, top, 0),
            ("SM_Kitchen_StockPot", 170, back, top, 0), ("SM_Kitchen_MokaPot", 326, back, top, 30), ("SM_Drink_Glass", 352, back + 8, top, 0),
            ("SM_Drink_Glass", 362, back + 2, top, 0), ("SM_Restaurant_DinnerPlate", -205, -440, 96, 0), ("SM_Restaurant_SoupBowl", -180, -444, 96, 0),
            ("SM_Farm_Basil_Potted", -118, -446, 96, 0)):
        b.prop(names, (x, y, z), yaw)

    # Menu: the till inside, and the board on the porch next to the door.
    b.spot(Kind.MENU_BOARD, (-55, -430, 125), (28, 30, 30))
    b.spot(Kind.MENU_BOARD, (139, 107, 60), (40, 30, 65), order=1)
    b.spot(Kind.SIGN, (-88, 14, 150), (26, 22, 50))
    b.prop("SM_Sign_OpenClosed", (-88, 20, 178))

    b.spot(Kind.ENTRANCE, (0, 100, 60), (60, 60, 60), places=[(1300, 420, -5), (0, 420, -5), (0, 240, -5), (0, -60, 0)])
    b.spot(Kind.QUEUE, (-175, 200, 60), (60, 60, 60), places=[(-175, 90, 0, -90), (-175, 260, -5, -90), (260, 330, -5, 180), (430, 330, -5, 180)])

    # The two tables of Trattoria L1: guests sit left and right of each.
    for order, (centre, side) in enumerate(((-236.6, 1), (236.6, -1))):
        y = -175.5
        b.spot(Kind.TABLE, (centre, y, 80), (62, 48, 45), order=order, route=[(0, y, 0)],
               places=[(centre + side * 78, y, 0, 180 if side > 0 else 0), (centre - side * 78, y, 0, 0 if side > 0 else 180)],
               plates=[(centre + side * 29.6, y, 81, 180 if side > 0 else 0), (centre - side * 29.6, y, 81, 0 if side > 0 else 180)],
               approach=[(centre + side * 136, y, 0), (centre - side * 48, y + 86, 0)])

    b.zone("PestKitchenZone", (-420, -670, -20), (420, -390, 300))
    rules(b, (0, -300, 0))


# ------------------------------------------------------------------ L_Valley

def _sala_tables():
    """Dining tables that already stand in the sala, with the chairs around them. Nearest to the door first."""
    tables, chairs = [], []
    for actor in _actors().get_all_level_actors():
        if not isinstance(actor, unreal.StaticMeshActor) or not actor.static_mesh_component.static_mesh or TAG in [str(t) for t in actor.tags]: continue
        name, at = actor.static_mesh_component.static_mesh.get_name(), actor.get_actor_location()
        if not (-2200 < at.x < -1000 and -2000 < at.y < -800 and at.z < 200): continue
        if name == "SM_SI_DiningTable": tables.append(actor)
        elif name == "SM_Trat_Chair": chairs.append(actor)
    return [(table.get_actor_location().x / 100, -table.get_actor_location().y / 100, -table.get_actor_rotation().yaw,
             [table] + [c for c in chairs if c.get_distance_to(table) < 130]) for table in tables]


def l_valley(b):
    F, counter = FLOOR, FLOOR + 0.90
    # Station by station, in the kitchen slots of the plan.
    b.prop("SM_Kitchen_Oven", (-23.9, 15.45, F), SOUTH, label="K01_Stove")
    b.spot(Kind.STOVE, (-23.9, 15.45, F + 1.05), (58, 42, 45), SOUTH,
           places=[(-24.1, 15.45, F + 0.937), (-23.7, 15.45, F + 0.937), (-24.1, 15.25, F + 0.937), (-23.7, 15.25, F + 0.937)])
    for x in (-26.55, -28.10): b.prop("SM_Station_CounterOak", (x, 12.0, F), SOUTH, label="Island")
    b.prop("SM_Kitchen_CuttingBoard", (-26.35, 11.80, counter), SOUTH, label="K02_Board")
    b.spot(Kind.BOARD, (-26.45, 12.0, counter + 0.18), (62, 50, 34), SOUTH, places=[(-26.35, 11.80, counter)])
    b.prop("SM_Station_Mortar", (-28.2, 11.95, counter), label="K07_Mortar")
    b.prop("SM_Station_Mortar_Pestle", (-28.16, 11.95, counter + 0.14), label="K07_Pestle")
    b.spot(Kind.MORTAR, (-28.2, 12.0, counter + 0.18), (55, 50, 34), SOUTH, places=[(-28.2, 11.95, counter)])
    b.prop("SM_Station_Sink", (-27.0, 8.66, F), NORTH, label="K03_Sink")
    b.spot(Kind.SINK, (-27.0, 8.70, F + 0.95), (72, 40, 45), NORTH, places=[(-27.0, 8.66, F + 0.9)])
    b.prop("SM_Station_Bench", (-28.95, 8.72, F), NORTH, label="K08_Bench")
    b.spot(Kind.BENCH, (-28.95, 8.75, F + 1.0), (80, 42, 42), NORTH, places=[(-28.95, 8.72, F + 0.88)])
    # The domed wood oven once it is imported, with its mouth at 92 cm. Until then the old range stands there.
    dome = bool(b.prop("SM_Station_WoodOven", (-31.4, 12.5, F), EAST, label="K06_Oven"))
    if not dome: b.prop("SM_Kitchen_Oven", (-31.25, 12.5, F), EAST, label="K06_Oven")
    b.prop("SM_Prop_FirewoodRack", (-31.4, 13.75, F), EAST)
    b.spot(Kind.OVEN, (-31.25, 12.5, F + 0.75), (58, 42, 70), EAST,
           places=[(-31.25 - 0.18 * (i == 1), 12.28 + 0.22 * i, F + 0.93) if dome else (-31.2, 12.5, F + 0.35 + 0.15 * i) for i in range(3)])
    b.prop("SM_Station_Plating", (-22.68, 11.5, F), WEST, label="K04_Plating")
    b.spot(Kind.PLATING, (-22.75, 11.5, counter + 0.06), (80, 34, 14), WEST, places=[(-22.68, 11.5, counter)])
    # The shelf of the pass window is part of the building. Cooks and waiters reach it from both rooms.
    b.spot(Kind.PASS, (-21.85, 11.5, 1.42), (150, 26, 22), WEST, places=[(-21.85, 10.35 + 0.46 * i, 1.20, WEST) for i in range(6)])
    b.prop("SM_Station_Bar", (-22.66, 9.27, F), WEST)
    b.spot(Kind.BAR, (-22.7, 9.27, F + 1.2), (92, 36, 45), WEST, places=[(-22.66, 9.27, F + 1.10)])
    b.prop("SM_Shelf_Warm", (-27.4, 15.62, F), SOUTH)
    # The pantry behind the kitchen arch. Milk is worked there until the dairy in the cortile is built.
    b.prop("SM_Station_Dairy", (-25.5, 16.48, F), NORTH)
    b.spot(Kind.DAIRY, (-25.5, 16.5, F + 0.95), (78, 38, 55), NORTH, places=[(-25.5, 16.48, F + 0.62)])
    for order, x in enumerate((-27.0, -23.45)):
        b.prop("SM_Shelf_Pantry", (x, 19.38, F), SOUTH)
        b.spot(Kind.PANTRY, (x, 19.36, F + 1.1), (100, 34, 110), SOUTH, order=order)

    b.prop("SM_Board_Menu", (-21.67, 16.6, F + 0.75), EAST)
    b.spot(Kind.MENU_BOARD, (-21.62, 16.6, F + 1.55), (64, 16, 84), EAST)
    b.prop("SM_Sign_OpenClosed", (-9.93, 15.12, F + 1.95), EAST)
    b.spot(Kind.SIGN, (-9.95, 15.12, F + 1.70), (34, 24, 42), EAST)

    # From the cart stop down the lane, over the piazzetta and through the front door.
    b.spot(Kind.ENTRANCE, (-9.0, 14.0, 0.7), (60, 60, 60), places=[(0.5, 34, 0.05), (-0.5, 22, 0.05), (-3.8, 13.8, F), (-8.6, 14, F), (-11.2, 14, F)])
    b.spot(Kind.QUEUE, (-7.0, 15.3, 0.7), (60, 60, 60), places=[(-8.3 + 1.25 * i, 15.0 + 0.15 * i, F, 180) for i in range(4)])

    tables = _sala_tables()
    if not tables:
        for i in range(6):
            x, y = -19.5 + 3.65 * (i % 3), 10.5 + 6.7 * (i // 3)
            pieces = [b.prop(("SM_SI_DiningTable", "SM_Trat_Table"), (x, y, F))]
            for k in range(4):
                q = math.radians(90 * k)
                pieces.append(b.prop("SM_Trat_Chair", (x - 0.84 * math.sin(q), y + 0.84 * math.cos(q), F), -90 * k))
            tables.append((x, y, 0.0, pieces))
    tables.sort(key=lambda t: math.dist(t[:2], (-15.8, 9.0)))        # the first ones close to the pass and in sight of the door
    for order, (x, y, turn, furniture) in enumerate(tables):
        aisle = 1 if y < 14 else -1                    # the free lane between the two rows
        free = -1 if x > -13 else 1                    # the wider side of the table
        places, plates, approach = [], [], []
        for k in range(4):
            q = math.radians(turn + 90 * k)
            dx, dy = -math.sin(q), math.cos(q)
            facing = math.degrees(math.atan2(dy, -dx))  # towards the table, with y turned over for Unreal
            places.append((x + SEAT * dx, y + SEAT * dy, F, facing))
            plates.append((x + PLATE * dx, y + PLATE * dy, F + TOP - 0.006, facing))
            if dy * aisle > 0.5: approach.append((x + free * 0.75, y + aisle * 0.95, F))
            elif dy * aisle < -0.5: approach.append((x + free * 0.85, y - aisle * 0.85, F))
            elif dx * free > 0: approach.append((x + free * 1.30, y + aisle * 0.45, F))
            else: approach.append((x - free * 0.75, y + aisle * 0.95, F))
        b.spot(Kind.TABLE, (x, y, F + 0.75), (70, 70, 42), order=order, places=places, plates=plates, approach=approach,
               route=[(x + free * 1.75, 13.9, F)], start=order < 2, furniture=furniture)

    b.zone("PestKitchenZone", (-31.8, 8.2, -0.2), (-22.2, 19.8, 3.6))
    rules(b, (-16, 14, F))


LAYOUTS = {"FarmValley": (farm_valley, TrattoriaL1, "Trattoria/Service"), "L_Valley": (l_valley, Valley, "Valley/Trattoria/Service")}


# ------------------------------------------------------------------ run and check

def check():
    """Says what is missing. Returns the number of problems."""
    actors = _actors().get_all_level_actors()
    spots = [a for a in actors if isinstance(a, unreal.PestSpot)]
    kinds = {}
    for spot in spots: kinds.setdefault(spot.get_editor_property("kind"), []).append(spot)
    problems = [f"no spot for {name}" for name in KINDS if getattr(Kind, name) not in kinds]
    count = len([a for a in actors if isinstance(a, unreal.PestRestaurant)])
    if count != 1: problems.append(f"{count} restaurant actors instead of 1")
    for table in kinds.get(Kind.TABLE, []):
        sizes = [len(table.get_editor_property(name)) for name in ("places", "plates", "approach")]
        if len(set(sizes)) != 1: problems.append(f"{table.get_actor_label()}: seats, plates and approaches don't match {sizes}")
    old = [a.get_actor_label() for a in actors if a.get_class().get_name() in OLD]
    if old: problems.append(f"the old kitchen is still here: {', '.join(old)}")
    for line in problems: unreal.log_warning(f"Restaurant: {line}")
    unreal.log(f"Restaurant: {len(spots)} spots, {len(problems)} problems")
    return len(problems)


def build():
    if not Kind: raise RuntimeError("The PestPesto module is not compiled in this editor. Build it first.")
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor(): raise RuntimeError("Stop Play first.")
    name = _world().get_name()
    if name not in LAYOUTS: raise RuntimeError(f"No layout for {name}. Open one of: {', '.join(LAYOUTS)}")
    layout, frame, folder = LAYOUTS[name]
    for actor in _actors().get_all_level_actors():
        if TAG in [str(tag) for tag in actor.tags]: _actors().destroy_actor(actor)
    b = Build(frame, folder)
    layout(b)
    if b.missing: unreal.log_warning(f"Restaurant: these models are not imported yet: {', '.join(sorted(b.missing))}")
    problems = check()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    return problems
