"""Every day-side upgrade, area level, job level and consumable, as data.

No Unreal import: tools/check_upgrades.py validates this file and writes
Docs/Design/Upgrades_Catalogue.md from it. Prices and amounts come from the first balancing
pass (Docs/Design/Balance.md). After changing one, run python tools/balance/run.py.

Text placeholders: {0}, {1}... = value of that modifier per level; {every} = the trigger's counts.
"""

# ---------------------------------------------------------------- stats
# kind: pct -> StatMult (0.08 = +8%), add -> StatAdd (counts, seconds, chances), flag -> HasFlag
STATS = {}


def _stats(owner, kind, text):
    for line in text.strip().splitlines():
        name, meaning = line.split(":", 1)
        STATS[name.strip()] = dict(kind=kind, owner=owner, meaning=meaning.strip())


_stats("farm", "pct", """
Farm.GrowthSpeed: how fast crops grow
Farm.WaterUse: water spent per plot, lower is better
Farm.WitherTime: how long ripe crops wait before withering
Farm.WeedChance: chance of weeds, lower is better
Farm.PestChance: chance of pests, lower is better
Farm.PeakTime: how long a ripe crop keeps its grade
Farm.CompostPower: how much fertility compost gives
Farm.RefillSpeed: how fast the watering can fills
Farm.YieldMult: size of every harvest
Farm.HoseLength: length of the hose
Farm.MillSpeed: mill speed
Farm.PressSpeed: olive press speed
Animal.Speed: how fast animals make products
Animal.HappinessDecay: how fast happiness drops, lower is better
""")
_stats("farm", "add", """
Farm.YieldAdd: extra items per harvest
Farm.BonusCropChance: chance of one extra item
Farm.QualityAdd: extra points on a crop's care score (0 to 100)
Farm.CanSize: extra waterings per can
Farm.SprinklerRange: reach of sprinklers in plots, 0 means none
Farm.Pickings: extra pickings from plants that regrow
Farm.SeedReturn: chance to get the seed back
Farm.WaterRadius: extra plots watered around the target
Farm.TillWidth: extra plots tilled per swing
Farm.PlantWidth: extra plots planted at once
Farm.HarvestWidth: extra plots harvested per swing
Animal.Yield: extra products per collection
Animal.DoubleChance: chance of a double product
Animal.PenSlots: extra animals per pen
""")
_stats("farm", "flag", """
Farm.GiantPlot: superb crops can grow giant
""")
_stats("restaurant", "pct", """
Kitchen.CookSpeed: speed of every station
Kitchen.OvenSpeed: oven speed
Kitchen.StoveSpeed: stove speed
Kitchen.PrepSpeed: less work per prep step: fewer cuts, turns and presses
Kitchen.BurnTime: time before food burns
Kitchen.PerfectWindow: size of the perfect zone in cooking steps
Kitchen.FreshTime: how long a plated dish stays hot
Kitchen.HeatLoss: how fast the wood oven cools, lower is better
Kitchen.WashSpeed: dish washing speed
Kitchen.MasteryGain: how fast dishes gain mastery
Bar.PourWindow: size of the perfect zone when pouring
Dining.Patience: how long guests wait
Dining.QueuePatience: how long guests wait at the door
Dining.GuestRate: how often guests arrive
Dining.PriceMult: price of every dish
Dining.DrinkPrice: price of every drink
Dining.TipMult: tips from guests
Dining.EatSpeed: how fast guests finish eating
Dining.CleanSpeed: table clearing and mopping speed
Dining.SpillChance: chance of a spill, lower is better
Dining.ReputationGain: Reputation from happy guests
""")
_stats("restaurant", "add", """
Kitchen.StationSlots: extra slots on every station
Kitchen.MiseSlots: extra prep tubs
Kitchen.QualityBonus: extra points on the dish score (0 to 100)
Kitchen.IngredientSaveChance: chance that a dish uses no ingredients
Kitchen.BatchSize: extra portions per cook
Pantry.KeepDays: extra days ingredients stay fresh
Menu.DrinkSlots: extra drinks on the menu board
Menu.Slots: extra dishes on the menu board
Dining.Tables: extra tables
Dining.PartySize: extra guests in the largest parties
Dining.PlateStock: extra clean plates
Dining.GoldenGuestChance: chance that a guest is golden
Dining.StreakHold: bad tables forgiven a day before the serving streak ends
""")
_stats("restaurant", "flag", """
Kitchen.NoPanFires: pans can't catch fire
Kitchen.WarmPass: dishes on the pass never cool
Kitchen.SignatureDish: the daily special gains mastery twice as fast
Kitchen.AutoStir: pots stir themselves
Kitchen.SeasoningHint: the pan shows when the salt is right
Dining.BreadBasket: bread can be given to waiting tables
Dining.CoffeeOnHouse: coffee can be given to calm a guest
Dining.DessertCart: dessert can be given to raise a rating
Bar.Espresso: the espresso machine is open
Dining.HostStand: guests can be seated from a stand at the door
Dining.GoodTable: one table can be made the Good Table
Dining.PlateThrow: plates reach a teammate 12 m away
""")
_stats("player", "pct", """
Player.MoveSpeed: walking speed
Player.SprintSpeed: sprinting speed
Player.InteractSpeed: speed of every hold action
Player.Reach: how far you can grab things
Player.EffectDuration: how long your own consumables last
Player.TipsEarned: Tips you earn from tasks
Player.XPEarned: job XP you earn
Player.Scale: body size
Player.DashCooldown: wait between dashes, lower is better
""")
_stats("player", "add", """
Player.Jumps: extra jumps
Player.DashCharges: dashes stored, 0 means no dash
Player.CarrySlots: extra backpack slots
Player.PlateCarry: extra plates in hand
Player.ConsumableSlots: extra quick consumable slots, 2 at most
Player.MealSlots: extra meals active at once
Player.CharmSlots: extra relic Charm slots
Player.MaxHealth: extra health in the arena
""")
_stats("player", "flag", """
Player.LightStep: air jumps keep all your speed
Player.HangTime: hold jump to float for a moment
Player.HighFive: two players can high-five
Player.WallJump: jump off a wall once per airtime
""")
_stats("effects", "add", "Drops.Luck: luck on arena drop rolls")

# Read without a player, so personal upgrades, perks and meals can't use them.
TEAM_ONLY = """Farm.GrowthSpeed Farm.WeedChance Farm.PestChance Farm.WitherTime Farm.SprinklerRange Farm.PeakTime Animal.Speed
Animal.HappinessDecay Animal.PenSlots Dining.GuestRate Dining.Patience Dining.QueuePatience Dining.PriceMult Dining.DrinkPrice Dining.EatSpeed
Dining.SpillChance Dining.Tables Dining.PartySize Dining.PlateStock Dining.GoldenGuestChance Pantry.KeepDays
Menu.Slots Menu.DrinkSlots Dining.ReputationGain Dining.StreakHold Kitchen.StationSlots Kitchen.MiseSlots Kitchen.NoPanFires Kitchen.WarmPass Kitchen.FreshTime Kitchen.HeatLoss Drops.Luck""".split()

EVENTS = """
Day.Started Farm.Composted Farm.PestRemoved Farm.JobDone Farm.SuperbHarvest Farm.Milled Farm.Pressed Farm.Tilled Farm.Planted Farm.Watered Farm.Weeded Farm.Harvested
Animal.Fed Animal.Petted Animal.Collected
Kitchen.PrepDone Kitchen.Cooked Kitchen.PerfectCook Kitchen.Burnt Kitchen.Plated Kitchen.DishWashed Kitchen.PanFireOut
Bar.DrinkMade Dining.Seated Dining.OrderTaken Dining.Served Dining.DrinkServed Dining.PerfectServe Dining.Paid
Dining.FiveStar Dining.PatienceLow Dining.WalkedOut Dining.TableCleaned Dining.SpillMopped Dining.StreakUp
Dining.RegularHappy Dining.CriticReview Player.HighFived Combat.WaveCleared Combat.ArenaCleared Combat.BossKilled
""".split()

CONDITIONS = {
    "OnFarm": "while you're on the farm",
    "InKitchen": "while you're in the kitchen",
    "NearTeammate": "while a teammate is within 4 m",
    "LastOrders": "during last orders",
}

# Things a trigger can do. Each is one function in the effects component.
ACTIONS = {
    "GrantStatus": "give a timed effect", "ClearStatus": "end a timed effect",
    "GrowPlots": "push growth of plots in a radius", "GrowField": "push growth of one random owned field",
    "GrowAll": "push growth of every planted plot", "HarvestPlots": "harvest ripe plots in a radius",
    "WaterAll": "water every planted plot",
    "AddPatience": "refill patience", "PayTips": "pay Tips", "GiveItem": "give an item",
    "RaiseGrade": "raise this item's grade", "SpawnGoldenGuest": "bring a Golden Guest", "CleanTables": "clean dirty tables",
}

AREAS = {
    "farm": "Farm and animals", "kitchen": "Kitchen", "dining": "Dining room", "player": "Player",
}


def m(stat, value, when=None):
    """value: number = per level, list = total at each level."""
    return dict(stat=stat, value=value, when=when)


def t(on, do, every=1, chance=1.0, cooldown=0, match=None, **args):
    """every, chance, cooldown and any argument may be a list with one value per level."""
    return dict(on=on, do=do, every=every, chance=chance, cooldown=cooldown, match=match, args=args)


# ---------------------------------------------------------------- timed effects
STATUSES = {}


def status(id, name, secs, mods, scope="player", stacks=1, until=None, then=None):
    STATUSES[id] = dict(id=id, name=name, secs=secs, mods=mods, scope=scope, stacks=stacks, until=until, then=then)


status("Pollinated", "Pollinated", 60, [m("Farm.BonusCropChance", .15)], "team")
status("WarmHands", "Warm Hands", 60, [m("Player.InteractSpeed", .2)])
status("HotPlate", "Hot Plate!", 8, [m("Player.MoveSpeed", .12)], "team")
status("InTheZone", "In the Zone", 12, [m("Kitchen.CookSpeed", 1.0)])
status("OnARoll", "On a Roll", 0, [m("Dining.PriceMult", .01)], "team", stacks=15, until="Dining.WalkedOut")
status("MiseEnPlace", "Mise en Place", 15, [m("Kitchen.CookSpeed", .1)])
status("CleanSweep", "Clean Sweep", 6, [m("Player.SprintSpeed", .2)])
status("NightAppetite", "Night Appetite", 0, [m("Player.MaxHealth", 1)], stacks=30, until="Day.Started")
status("SlapHappy", "Slap Happy", 60, [m("Player.MoveSpeed", .1), m("Player.InteractSpeed", .15)])
status("TableTalk", "Table Talk", 30, [m("Dining.TipMult", .2)])
status("BarnBuzz", "Barn Buzz", 30, [m("Animal.Yield", 1)], "team")

# ---------------------------------------------------------------- upgrades
UPGRADES = []
# First price of a shared upgrade by the area level that opens it. Each level costs GROWTH times the one before.
TIER_PRICE = [80, 210, 480, 1100, 3500]
GROWTH = 1.65

# Shown on the board as "Coming later" and not for sale, because nothing in the game reads their effect yet.
# Delete a name when its system works, then run `python tools/check_upgrades.py --write`. No C++ build is needed.
COMING_LATER = {
    "SoftStraw", "BiggerPens", "LongTrough", "TwinPails", "BarnRadio", "BeeHighway", "GoldenNest", "WarmHands",  # animal pens
    "EspressoMachine",  # espresso at the bar
    "CharmSlots",       # relic Charms
}


def up(area, id, name, tier, levels, desc, look, mods=(), triggers=(), currency=None, base=0, growth=GROWTH,
       paths=None, replaces=None, custom=None, requires=()):
    """tier: area level that unlocks it (player upgrades: 1 = from the start).
    paths: two or three choices at the last level; the team can switch for free each morning.
    custom: what has to be built besides reading stats and running triggers."""
    UPGRADES.append(dict(area=area, id=id, name=name, tier=tier, levels=levels, desc=desc, look=look,
                         mods=list(mods), triggers=list(triggers), currency=currency or ("Tips" if area == "player" else "Coins"),
                         base=base or TIER_PRICE[tier - 1], growth=growth, paths=paths or [], replaces=replaces,
                         custom=custom, requires=list(requires), coming_later=id in COMING_LATER))


def path(name, desc, mods=(), triggers=()):
    return dict(name=name, desc=desc, mods=list(mods), triggers=list(triggers))


# Farm and animals
up("farm", "LivingSoil", "Living Soil", 1, 5, "Crops grow {0} faster.",
   "The soil turns darker, with worms and tiny mushrooms at the edges.", [m("Farm.GrowthSpeed", .08)], replaces="Soil",
   paths=[path("Deep Beds", "Every harvest gives 1 more, but crops grow 15% slower.", [m("Farm.YieldAdd", 1), m("Farm.GrowthSpeed", -.15)]),
          path("Quick Beds", "Crops grow another 25% faster, but ripe crops wither twice as soon.", [m("Farm.GrowthSpeed", .25), m("Farm.WitherTime", -.5)])])
up("farm", "LongMemory", "Clay That Remembers", 1, 4, "Each plot needs {0} less water.",
   "Terracotta water jars sunk between the rows.", [m("Farm.WaterUse", -.12)])
up("farm", "WideRose", "Sunflower Nozzle", 2, 3, "Watering also reaches {0} more plot beside the one you aim at.",
   "The can and hose get a wide brass rose shaped like a sunflower.", [m("Farm.WaterRadius", 1)])
up("farm", "BottomlessCan", "The Bottomless Can", 1, 4, "The watering can holds {0} more waterings and fills {1} faster.",
   "A dented copper can that never quite looks empty.", [m("Farm.CanSize", 2), m("Farm.RefillSpeed", .15)])
up("farm", "SeedDrill", "Clockwork Seeder", 2, 2, "Till and plant {0} more plot in the same row at once.",
   "A brass hand seeder that clicks as it drops seeds.", [m("Farm.TillWidth", 1), m("Farm.PlantWidth", 1)])
up("farm", "GrandadScythe", "Grandad's Scythe", 2, 3, "One swing harvests {0} more ripe plot.",
   "An old curved scythe with a family name carved in the handle.", [m("Farm.HarvestWidth", 1)])
up("farm", "SeedDrawer", "Seed Saver's Drawer", 1, 5, "{0} chance to get your seed back when you harvest.",
   "A cabinet of labelled seed drawers by the homestead door.", [m("Farm.SeedReturn", .1)])
up("farm", "PrizeBaskets", "Prize Baskets", 1, 3, "Every superb crop you harvest pays you {amount} more Tips.",
   "Ribbons in three colours on the harvest baskets.",
   triggers=[t("Farm.SuperbHarvest", "PayTips", amount=[1, 2, 3])])
up("farm", "ScarecrowNonno", "Scarecrow Nonno", 2, 3, "Weeds and pests show up {0} less often.",
   "A scarecrow in Grandad's old jacket. It turns to face you when you aren't looking.", [m("Farm.WeedChance", -.15), m("Farm.PestChance", -.15)])
up("farm", "SingingGreenhouse", "Singing Greenhouse", 3, 3,
   "Every {every} plots watered, the greenhouse hums a chord and every crop on the farm grows by {percent}.",
   "Glass panes that ring softly and glow when the chord plays.",
   triggers=[t("Farm.Watered", "GrowAll", every=[24, 20, 16], percent=[.03, .04, .05])])
up("farm", "BottledThunder", "Bottled Thunder", 4, 3,
   "Each morning there is a {chance} chance that lightning strikes one of your fields and every crop in it is ripe at once.",
   "Copper lightning rods with blue sparks in glass jars.",
   triggers=[t("Day.Started", "GrowField", chance=[.1, .2, .3], percent=1.0)])
up("farm", "DominoHarvest", "Domino Harvest", 3, 3,
   "Every {every} harvests, ripe crops within 3 m harvest themselves in a chain.",
   "Baskets hop along the row, one after another.",
   triggers=[t("Farm.Harvested", "HarvestPlots", every=[14, 11, 8], radius=3)])
up("farm", "GiantsBed", "The Giant's Bed", 4, 1,
   "A superb crop has a 3% chance to grow giant. A giant crop gives three times as much.",
   "White stones ring the best beds, and a ladder leans on the fence, just in case.", [m("Farm.GiantPlot", 1)])
up("farm", "MoonGarden", "Moon Garden", 3, 4,
   "Each arena wave you clear at night grows every planted crop by {percent}. You see it when you come home.",
   "Pale night flowers open between the rows while the team is away.",
   triggers=[t("Combat.WaveCleared", "GrowAll", percent=[.04, .06, .08, .1])],
   custom="Effects: keep the growth in the save while the farm map is unloaded.")
up("farm", "SoftStraw", "Soft Straw", 1, 5, "Animals make products {0} faster.",
   "Deep golden straw and little name signs over each stall.", [m("Animal.Speed", .08)], replaces="Animals")
up("farm", "BiggerPens", "Room for One More", 2, 4, "Each pen holds {0} more animal.",
   "Pens grow a new fenced corner with its own gate.", [m("Animal.PenSlots", 1)])
up("farm", "LongTrough", "The Long Table", 2, 4, "Happiness drops {0} slower.",
   "A feeding trough laid like a dinner table, tablecloth included.", [m("Animal.HappinessDecay", -.12)])
up("farm", "TwinPails", "Twin Pails", 2, 5, "{0} chance of a double product.",
   "Pairs of polished pails and egg baskets.", [m("Animal.DoubleChance", .06)])
up("farm", "BarnRadio", "Barn Radio", 3, 1, "Pick the station the animals listen to.",
   "A wooden radio on a barn beam. The animals sway to it.",
   paths=[path("Opera Hour", "One more product from every collection.", [m("Animal.Yield", 1)]),
          path("Barn Jazz", "Animals work 35% faster.", [m("Animal.Speed", .35)]),
          path("Farm Report", "Crops grow 20% faster, because someone finally listens to the forecast.", [m("Farm.GrowthSpeed", .2)])])
up("farm", "DuckPatrol", "Duck Stampede", 3, 3,
   "Chase off a pest and the ducks charge after it. Crops within 3 m grow by {percent}.",
   "Three ducks wait by the field in single file. The first one has a tiny cap.",
   triggers=[t("Farm.PestRemoved", "GrowPlots", radius=3, percent=[.1, .15, .2])],
   custom="Farm: ducks that run to the pest. The effect works without them.")
up("farm", "BeeHighway", "Bee Highway", 3, 1,
   "Collecting honey sends the bees over the fields: 15% more chance of extra crops for 60 seconds.",
   "Flower garlands strung on poles from the hives to the fields.",
   triggers=[t("Animal.Collected", "GrantStatus", match="Bee", status="Pollinated")])
up("farm", "GoldenNest", "The Golden Nest", 4, 3, "Every {every} collections, someone lays a golden egg. Cook with it to raise a dish by one grade.",
   "A velvet-lined nest box with a small lamp.",
   triggers=[t("Animal.Collected", "GiveItem", every=[40, 32, 25], item="GoldenEgg", count=1)])
up("farm", "CopperRain", "Copper Rain", 4, 3, "Sprinklers water every plot within {0} more plot of them, so nobody has to.",
   "Copper pipes along the rows and small spinning roses. They leave rainbows in the morning.", [m("Farm.SprinklerRange", 1)])
up("farm", "OldVines", "Second Wind Vines", 3, 2, "Tomatoes, basil and other regrowing plants give {0} more picking.",
   "Thicker stems tied with red string.", [m("Farm.Pickings", 1)])
up("farm", "MillPress", "The Stubborn Donkey Wheel", 2, 4, "The mill and the olive press work {0} faster.",
   "Wind, water and gears take over from the donkey, who now supervises.", [m("Farm.MillSpeed", .15), m("Farm.PressSpeed", .15)])

# Kitchen
up("kitchen", "StoneHearth", "Stone Hearth", 1, 5, "The oven bakes {0} faster.",
   "The oven gains new brickwork, then brass doors, then a gold rim.", [m("Kitchen.OvenSpeed", .1)], replaces="Oven")
up("kitchen", "BigBurners", "Big Burners", 1, 5, "The stove cooks {0} faster.",
   "Wider burners with taller blue flames.", [m("Kitchen.StoveSpeed", .1)], replaces="Stove")
up("kitchen", "OliveBoards", "Olive-Wood Boards", 1, 5, "Prep takes {0} less work: fewer cuts, turns and presses.",
   "Thick olive-wood boards and a heavier mortar.", [m("Kitchen.PrepSpeed", .1)], replaces="PrepCounter",
   paths=[path("Rhythm Section", "Every 8 prep steps make the whole team 12% faster for 8 seconds.", triggers=[t("Kitchen.PrepDone", "GrantStatus", every=8, status="HotPlate")]),
          path("Butcher's Block", "Prep takes another 25% less work.", [m("Kitchen.PrepSpeed", .25)])])
up("kitchen", "HooksRacks", "Hooks and Racks", 2, 3, "Every station gets {0} more slot.",
   "Copper pans hang over each station.", [m("Kitchen.StationSlots", 1)])
up("kitchen", "PrepShelf", "The Prep Shelf", 1, 4, "Keep {0} more tubs of prepared ingredients.",
   "Labelled tubs line up on a marble shelf.", [m("Kitchen.MiseSlots", 2)])
up("kitchen", "CopperBottoms", "Copper Bottoms", 1, 4, "Food takes {0} longer to burn.",
   "Thick copper pans that glow at the base.", [m("Kitchen.BurnTime", .15)])
up("kitchen", "NonnasEar", "Nonna's Ear", 2, 4, "The perfect zone in every cooking step is {0} larger.",
   "A small brass bell that rings just before the perfect moment.", [m("Kitchen.PerfectWindow", .1)])
up("kitchen", "EmberBed", "Ember Bed", 2, 4, "The wood oven loses heat {0} slower.",
   "A deep bed of olive-pit embers.", [m("Kitchen.HeatLoss", -.12)])
up("kitchen", "HeatLamps", "Heat Lamps", 2, 4, "Plated dishes stay hot {0} longer.",
   "Copper lamps lowered over the pass.", [m("Kitchen.FreshTime", .2)])
up("kitchen", "TastingSpoon", "The Tasting Spoon", 2, 5, "Every {every} dishes plated, Nonna's spoon finds the missing pinch and the dish goes up one grade.",
   "A silver spoon hangs over the pass and tips by itself.",
   triggers=[t("Kitchen.Plated", "RaiseGrade", every=[14, 12, 10, 8, 6], steps=1)])
up("kitchen", "PatientSpoon", "The Patient Spoon", 3, 1, "Pots stir themselves.",
   "Wooden spoons walk in slow circles. Nobody asks how.", [m("Kitchen.AutoStir", 1)])
up("kitchen", "SaltWhisperer", "Salt Whisperer", 2, 1, "The pan tells you when the salt is just right.",
   "A salt pig with one raised eyebrow.", [m("Kitchen.SeasoningHint", 1)])
up("kitchen", "WasteNot", "Waste-Not Shelf", 3, 5, "{0} chance that a dish uses no ingredients.",
   "Jars of stock, peel and rind on a high shelf.", [m("Kitchen.IngredientSaveChance", .04)])
up("kitchen", "BigPot", "The Big Pot", 3, 3, "Cook {0} more portion of the same dish at once.",
   "A pot so large that it needs its own stool.", [m("Kitchen.BatchSize", 1)])
up("kitchen", "RootCellar", "Root Cellar", 2, 5, "Ingredients keep {0} more day.",
   "Stone steps down to cool shelves and hanging braids of garlic.", [m("Pantry.KeepDays", 1)])
up("kitchen", "CopperPass", "The Copper Pass", 3, 1, "A perfect cook makes the whole team 12% faster for 8 seconds.",
   "The pass gets a copper top and a brass service bell.",
   triggers=[t("Kitchen.PerfectCook", "GrantStatus", status="HotPlate")])
up("kitchen", "FlameShow", "Flame Show", 3, 3, "Each perfect cook sends up a tall flame. The whole room gets {percent} of its patience back.",
   "The kitchen wall opens so that guests can watch.",
   triggers=[t("Kitchen.PerfectCook", "AddPatience", percent=[.03, .05, .08], scope="room")])
up("kitchen", "InTheZone", "In the Zone", 3, 3, "Every {every} dishes you cook, your stations run at double speed for 12 seconds.",
   "The tiles around your station light up in sequence.",
   triggers=[t("Kitchen.Cooked", "GrantStatus", every=[9, 7, 5], status="InTheZone")])
up("kitchen", "TwinStations", "Two Cooks, One Soup", 2, 3, "Cook {0} faster while a teammate is within 4 m.",
   "Paired aprons on one hook, tied together.", [m("Kitchen.CookSpeed", .08, "NearTeammate")])
up("kitchen", "BurntOfferings", "Burnt Offerings", 2, 2, "Burnt food becomes {count} Black Compost, which you can throw on your fields.",
   "A cast-iron bin with a smiling face on the lid.",
   triggers=[t("Kitchen.Burnt", "GiveItem", item="BlackCompost", count=[1, 2])])
up("kitchen", "SudsMachine", "The Suds Machine", 2, 4, "Dishes wash {0} faster, and you own {1} more plates.",
   "A copper washing machine that hiccups bubbles.", [m("Kitchen.WashSpeed", .2), m("Dining.PlateStock", 2)])
up("kitchen", "SignatureDish", "Signature Dish", 3, 1, "The daily special gains mastery twice as fast.",
   "The special gets a painted portrait by the menu board.", [m("Kitchen.SignatureDish", 1)])
up("kitchen", "DragonHearth", "The Dragon Hearth", 5, 1, "A great oven shaped like a sleeping dragon. Choose how it breathes.",
   "Dragon-headed oven with ember eyes. It snores at night.",
   paths=[path("Dragon's Breath", "All cooking is 50% faster, but food burns 30% sooner.", [m("Kitchen.CookSpeed", .5), m("Kitchen.BurnTime", -.3)]),
          path("Ember Sleep", "Pans can't catch fire, dishes on the pass never cool, and food takes twice as long to burn.",
               [m("Kitchen.NoPanFires", 1), m("Kitchen.WarmPass", 1), m("Kitchen.BurnTime", 1.0)])])

# Dining room
up("dining", "MoreTables", "Pull Up a Table", 1, 5, "Room for {0} more tables.",
   "New tables appear, first inside, then on the terrace.", [m("Dining.Tables", 2)], replaces="Dining")
up("dining", "Cushions", "Wool Cushions", 1, 5, "Guests wait {0} longer.",
   "Cushions stuffed with your own sheep's wool.", [m("Dining.Patience", .08)])
up("dining", "Lanterns", "Lanterns on the Lane", 1, 5, "Guests arrive {0} more often.",
   "A string of lanterns leads from the road to the door.", [m("Dining.GuestRate", .08)])
up("dining", "MenuPrestige", "Hand-Lettered Menus", 2, 5, "Every dish sells for {0} more.",
   "Menus go from chalk to card to leather and gold.", [m("Dining.PriceMult", .08)])
up("dining", "LongerMenu", "One More Page", 2, 3, "Put {0} more dish and {1} more drink on the menu board.",
   "The menu board gets a hinged extra panel.", [m("Menu.Slots", 1), m("Menu.DrinkSlots", 1)])
up("dining", "TipJar", "The Smiling Tip Jar", 1, 5, "Guests tip {0} more.",
   "A ceramic pig in a chef's hat. It grins wider at each level.", [m("Dining.TipMult", .1)])
up("dining", "HostStand", "Host Stand", 2, 3, "The stand seats guests after 3 seconds instead of 15. They wait at the door {1} longer.",
   "A walnut stand with a guest book and a reading lamp.", [m("Dining.HostStand", [1, 1, 1]), m("Dining.QueuePatience", .2)])
up("dining", "QuickCloth", "Quick Cloth", 1, 4, "Clear and mop {0} faster. Spills happen {1} less often.",
   "Striped cloths on hooks by every table.", [m("Dining.CleanSpeed", .15), m("Dining.SpillChance", -.1)])
up("dining", "Hospitality", "On the House", 2, 3, "New gifts for impatient guests: first a bread basket, then coffee, then the dessert cart.",
   "A sideboard fills with bread, tiny cups and a cart with squeaky wheels.",
   [m("Dining.BreadBasket", [1, 1, 1]), m("Dining.CoffeeOnHouse", [0, 1, 1]), m("Dining.DessertCart", [0, 0, 1])])
up("dining", "EspressoMachine", "The Hissing Machine", 2, 1, "Make espresso at the bar.",
   "A brass espresso machine with an eagle on top. It hisses at strangers.", [m("Bar.Espresso", 1)])
up("dining", "GoldenBell", "Golden Guest Bell", 3, 4, "{0} more chance that a guest is golden and pays a multiple of the bill.",
   "A gold bell over the door with its own small balcony.", [m("Dining.GoldenGuestChance", .01)])
up("dining", "OnARoll", "On a Roll", 2, 1, "Every dish served raises all prices by 1%, up to 15%. One guest walking out resets it.",
   "A brass counter on the wall flips up with each plate.",
   triggers=[t("Dining.Served", "GrantStatus", status="OnARoll")])
up("dining", "GoodTable", "The Good Table", 3, 1, "Press R at a free table to make it the Good Table. Guests there stay 20% calmer and tip 30% more.",
   "White linen, a silver candlestick and the best view.", [m("Dining.GoodTable", 1)])
up("dining", "NonnaTable", "Nonna at Table Four", 3, 3, "Nonna scolds a guest who is about to leave, and that guest gets 40% patience back. She rests for {cooldown} seconds.",
   "Nonna sits with her knitting and wags a finger.",
   triggers=[t("Dining.PatienceLow", "AddPatience", cooldown=[90, 65, 40], percent=.4, scope="guest")],
   custom="Art: Nonna character with a sitting and a scolding animation.")
up("dining", "CatWindow", "Cat in the Window", 2, 3, "Every {every} parties seated, the cat picks a lap. That table's patience is full again and drains only when the cat leaves.",
   "A tabby asleep on the sill. It chooses, not you.",
   triggers=[t("Dining.Seated", "AddPatience", every=[12, 9, 6], percent=1.0, scope="table")],
   custom="Art: cat with sleeping, walking and lap animations. Restaurant: pause patience for 60 seconds.")
up("dining", "PhotoWall", "Wall of Fame", 4, 3, "Every {every} five-star guests, a photo goes up and a Golden Guest walks in.",
   "Framed photos of your real guests fill the wall.",
   triggers=[t("Dining.FiveStar", "SpawnGoldenGuest", every=[25, 20, 15])])
up("dining", "MusicCorner", "Music Corner", 2, 1, "Hire the band and choose what they play.",
   "A small stage with an accordion, a mandolin and a stool.",
   paths=[path("Tarantella", "Guests eat 30% faster, so tables free up sooner.", [m("Dining.EatSpeed", .3)]),
          path("Serenade", "Guests tip 25% more and eat 10% slower.", [m("Dining.TipMult", .25), m("Dining.EatSpeed", -.1)]),
          path("Lullaby", "Guests wait 25% longer.", [m("Dining.Patience", .25)])])
up("dining", "FlyingPlates", "Flying Plates", 3, 1, "Pass a plate to a teammate up to 12 m away, instead of 3 m.",
   "Rubber-rimmed plates and a painted warning sign.", [m("Dining.PlateThrow", 1)],
   custom="Player: throw and catch animations. The effect works without them.")
up("dining", "FrontPage", "Front Page News", 4, 1, "Every critic's review brings in a Golden Guest who read it.",
   "A newspaper stand by the door, with your best review on the front page.",
   triggers=[t("Dining.CriticReview", "SpawnGoldenGuest")])
up("dining", "LastOrders", "Last Orders Fever", 3, 3, "During last orders, dishes sell for {0} more.",
   "Red lamps come on and the room starts to sing.", [m("Dining.PriceMult", .1, "LastOrders")])
up("dining", "Sommelier", "The Cellar Key", 3, 4, "Drinks sell for {0} more, and the perfect pour is {1} easier.",
   "A locked cellar door, then racks, then a tasting barrel.", [m("Dining.DrinkPrice", .1), m("Bar.PourWindow", .1)])
up("dining", "FamilyNights", "The Whole Family", 3, 2, "Parties can be {0} guest larger.",
   "Tables that pull together under one long cloth.", [m("Dining.PartySize", 1)])
up("dining", "FamousName", "Name on the Map", 2, 5, "Happy guests give {0} more Reputation.",
   "Your sign appears on the road, then in the village, then on the coast.", [m("Dining.ReputationGain", .06)])
up("dining", "ThemeNights", "Theme Nights", 5, 1, "Choose tonight's theme each morning.",
   "The room redecorates itself: bunting, candles or white linen.",
   paths=[path("Festa", "40% more guests, with 15% less patience.", [m("Dining.GuestRate", .4), m("Dining.Patience", -.15)]),
          path("Candlelight", "25% fewer guests, who pay 25% more and tip 25% more.",
               [m("Dining.GuestRate", -.25), m("Dining.PriceMult", .25), m("Dining.TipMult", .25)]),
          path("Critics' Table", "Reputation gain is doubled, but guests wait 20% less.",
               [m("Dining.ReputationGain", 1.0), m("Dining.Patience", -.2)])])

# Player (personal)
up("player", "Jumps", "Espresso Legs", 1, 5, "One new trick per level: a second jump, full speed in the air, a third jump, a short float, and a jump off walls.",
   "Flour dust, then sage leaves, then a brass ring under your feet.",
   [m("Player.Jumps", [1, 1, 2, 2, 2]), m("Player.LightStep", [0, 1, 1, 1, 1]), m("Player.HangTime", [0, 0, 0, 1, 1]), m("Player.WallJump", [0, 0, 0, 0, 1])],
   currency="Essence", base=150, growth=2.5,
   custom="Player: the float and the wall jump.")
up("player", "Sprint", "Delivery Shoes", 1, 5, "Sprint {0} faster.", "Shoes get new laces, then small brass wings.", [m("Player.SprintSpeed", .04)], base=80, growth=2)
up("player", "Carry", "Deep Pockets", 1, 5, "{0} more backpack slots.", "A bigger satchel, with one more buckle each time.", [m("Player.CarrySlots", 3)], base=60, growth=2)
up("player", "QuickHands", "Quick Hands", 1, 5, "Every hold action is {0} faster.", "Rolled sleeves, then leather cuffs.", [m("Player.InteractSpeed", .06)], base=60, growth=2)
up("player", "PlateJuggler", "Plate Juggler", 1, 3, "Carry {0} more plate.", "Plates stack along your arm.", [m("Player.PlateCarry", 1)], base=150)
up("player", "LongArms", "Long Arms", 1, 3, "Reach {0} farther.", "A folding grabber on your belt.", [m("Player.Reach", .12)], base=120)
up("player", "SidePouch", "Side Pouch", 1, 2, "{0} more quick consumable slot.", "A small pouch on each hip.", [m("Player.ConsumableSlots", 1)], base=300, growth=3)
up("player", "SlowDigestion", "Slow Digestion", 1, 5, "Your own consumables last {0} longer.", "A tin lunchbox with your name on it.", [m("Player.EffectDuration", .1)], base=100)
up("player", "SecondStomach", "Second Stomach", 1, 1, "Keep two different meals active at once.", "Your belt gets a second hole.", [m("Player.MealSlots", 1)], base=1500)
up("player", "CharmSlots", "Charm Bracelet", 1, 2, "{0} more relic Charm slot.", "Charms jingle on your wrist.", [m("Player.CharmSlots", 1)], base=1500, growth=3.3)
up("player", "GoodShoes", "Sensible Shoes", 1, 5, "Move {0} faster on the farm and in the kitchen.", "Boots outside, clogs inside. They swap themselves at the door.",
   [m("Player.MoveSpeed", .04, "OnFarm"), m("Player.MoveSpeed", .04, "InKitchen")], base=90)
up("player", "FireMarshal", "Fire Marshal", 1, 3, "Put out a pan fire and the whole room claps: every guest gets {percent} patience back. Once every 90 seconds.", "A shiny red helmet hangs from your belt.",
   triggers=[t("Kitchen.PanFireOut", "AddPatience", cooldown=90, percent=[.1, .15, .2], scope="room")], base=160)
up("player", "FastLearner", "Little Black Notebook", 1, 5, "Earn {0} more job XP, and dishes you cook gain mastery {1} faster.", "A notebook that fills with sketches.", [m("Player.XPEarned", .06), m("Kitchen.MasteryGain", .06)], base=120)
up("player", "GreenFingers", "Green Fingers", 1, 4, "{chance} chance that a seed you plant starts half grown.", "Your gloves sprout a few leaves.",
   triggers=[t("Farm.Planted", "GrowPlots", chance=[.05, .1, .15, .2], radius=0, percent=.5)], base=100)
up("player", "MiseEnPlace", "Mise en Place", 1, 3, "After you finish a prep step, you cook {power} faster for 15 seconds.", "A neat row of bowls on your apron.",
   triggers=[t("Kitchen.PrepDone", "GrantStatus", status="MiseEnPlace", power=[1, 2, 3])], base=140)
up("player", "CleanSweep", "Clean Sweep", 1, 1, "Clearing a table makes you sprint 20% faster for 6 seconds.", "A cloth trails from your shoulder.",
   triggers=[t("Dining.TableCleaned", "GrantStatus", status="CleanSweep")], base=250)
up("player", "WarmHands", "Warm Hands", 1, 1, "Petting an animal makes your hold actions 20% faster for 60 seconds.", "Tiny hearts knitted on your gloves.",
   triggers=[t("Animal.Petted", "GrantStatus", status="WarmHands")], base=250)
up("player", "NightAppetite", "Night Appetite", 1, 1, "Each dish you serve gives you 1 more health in tonight's arena, up to 30.", "A small fork charm that glows at dusk.",
   triggers=[t("Dining.Served", "GrantStatus", status="NightAppetite")], base=600)
up("player", "Encore", "Encore", 1, 3, "Every {every} dishes you serve, you take a bow and the room gets 15% patience back.", "A rose appears in your apron pocket.",
   triggers=[t("Dining.Served", "AddPatience", every=[14, 11, 8], percent=.15, scope="room")], base=250)
up("player", "HighFive", "High Five", 1, 1, "High-five a teammate: you both move and work faster for 60 seconds.", "Paint on your palms, in your player colour.",
   [m("Player.HighFive", 1)], [t("Player.HighFived", "GrantStatus", cooldown=90, status="SlapHappy", scope="both")], base=300,
   custom="Player: a two-player high-five interaction with animations.")
up("player", "Dash", "Dash", 1, 4, "A quick burst forward. Levels 2 and 3 shorten the wait, and level 4 stores a second dash.", "A sweep of flour behind you.",
   [m("Player.DashCharges", [1, 1, 1, 2]), m("Player.DashCooldown", [0, -.125, -.25, -.25])], currency="Essence", base=200, growth=2.5,
   custom="Player: the dash move, for day and arena.")

# ---------------------------------------------------------------- area levels
# Area levels are the section tiers of the Tycoon design. Reaching one gives a gift on top of new upgrades.
REPUTATION_GATES = [0, 300, 850, 2000, 3300]
AREA_LEVELS = {
    "farm": [("Kitchen Garden", None, "The first field, a coop and the watering can."),
             ("Family Farm", m("Farm.SeedReturn", .05), "Seeds come back 5% more often."),
             ("Working Estate", m("Farm.BonusCropChance", .05), "5% more chance of an extra crop."),
             ("Valley Harvest", m("Animal.Speed", .1), "Animals work 10% faster."),
             ("Land of Plenty", m("Farm.YieldAdd", 1), "One more item from every harvest.")],
    "kitchen": [("Camp Stove", None, "One stove, one board and a sink."),
                ("Home Kitchen", m("Kitchen.BurnTime", .1), "Food takes 10% longer to burn."),
                ("Trattoria Kitchen", m("Kitchen.MiseSlots", 2), "Two more prep tubs."),
                ("Chef's Kitchen", m("Kitchen.CookSpeed", .1), "All cooking is 10% faster."),
                ("Copper Palace", m("Kitchen.QualityBonus", 5), "Every dish scores 5 more points.")],
    "dining": [("Roadside Kitchen", None, "Two tables and a menu board."),
               ("Osteria", m("Dining.TipMult", .05), "Guests tip 5% more."),
               ("Trattoria", m("Menu.Slots", 1), "One more dish on the menu board."),
               ("Ristorante", m("Dining.PriceMult", .1), "Dishes sell for 10% more."),
               ("Valley Legend", m("Dining.GoldenGuestChance", .02), "2% more chance of a Golden Guest.")],
}

# ---------------------------------------------------------------- job levels
# Everyone levels every job by doing it. Levels 5, 10, 15 and 20 offer one of two perks, switchable for free.
JOB_MAX_LEVEL = 20
JOBS = {
    "Farmer": dict(xp={"Farm.Tilled": 1, "Farm.Planted": 1, "Farm.Watered": 1, "Farm.Weeded": 2, "Farm.Harvested": 2, "Farm.PestRemoved": 3, "Farm.JobDone": 4, "Farm.Composted": 1, "Farm.SuperbHarvest": 3},
        passive=m("Farm.QualityAdd", .5), passive_text="crops you grow score 0.5 more care points", perks={
        5: [path("Bare Feet", "Move 8% faster on the farm.", [m("Player.MoveSpeed", .08, "OnFarm")]),
            path("Pocketful of Seeds", "8% more chance to keep a seed.", [m("Farm.SeedReturn", .08)])],
        10: [path("Talk to Plants", "Every 20 plots you water, the crops within 3 m grow by a quarter.",
                  triggers=[t("Farm.Watered", "GrowPlots", every=20, radius=3, percent=.25)]),
             path("Sharp Eye", "Your crops score 6 more care points.", [m("Farm.QualityAdd", 6)])],
        15: [path("Side by Side", "Work 20% faster while a teammate is within 4 m.", [m("Player.InteractSpeed", .2, "NearTeammate")]),
             path("Lone Wolf of the Lettuce", "Harvest one more plot per swing.", [m("Farm.HarvestWidth", 1)])],
        20: [path("Rain Dance", "Weeding 10 times waters every field.", triggers=[t("Farm.Weeded", "WaterAll", every=10)]),
             path("Harvest Moon", "Every 30 harvests, the crops within 6 m ripen.",
                  triggers=[t("Farm.Harvested", "GrowPlots", every=30, radius=6, percent=1.0)])]}),
    "Rancher": dict(xp={"Animal.Fed": 2, "Animal.Petted": 1, "Animal.Collected": 3, "Farm.Milled": 2, "Farm.Pressed": 2},
        passive=m("Animal.DoubleChance", .003), passive_text="0.3% more chance of a double product", perks={
        5: [path("Gentle Voice", "Every animal you feed pays 1 more Tip.", triggers=[t("Animal.Fed", "PayTips", amount=1)]),
            path("Strong Back", "3 more backpack slots.", [m("Player.CarrySlots", 3)])],
        10: [path("Treats in Every Pocket", "Petting pays 1 more Tip.", triggers=[t("Animal.Petted", "PayTips", cooldown=20, amount=1)]),
             path("Quick Milker", "Your hold actions on the farm are 15% faster.", [m("Player.InteractSpeed", .15, "OnFarm")])],
        15: [path("Barn Party", "Every 12 collections, every collection gives 1 more for 30 seconds.",
                  triggers=[t("Animal.Collected", "GrantStatus", every=12, status="BarnBuzz")]),
             path("Lucky Horseshoe", "8% more chance of a double product.", [m("Animal.DoubleChance", .08)])],
        20: [path("Heart of the Herd", "One more product from every collection.", [m("Animal.Yield", 1)]),
             path("Prize Breeder", "Every 20 collections, you find a Golden Egg.",
                  triggers=[t("Animal.Collected", "GiveItem", every=20, item="GoldenEgg", count=1)])]}),
    "Chef": dict(xp={"Kitchen.PrepDone": 1, "Kitchen.Cooked": 3, "Kitchen.PerfectCook": 3, "Kitchen.Plated": 1, "Kitchen.DishWashed": 1, "Bar.DrinkMade": 2},
        passive=m("Kitchen.PerfectWindow", .01), passive_text="the perfect zone in your cooking steps is 1% larger", perks={
        5: [path("Knife Skills", "Prep takes 15% less work.", [m("Kitchen.PrepSpeed", .15)]),
            path("Steady Flame", "Food takes 15% longer to burn.", [m("Kitchen.BurnTime", .15)])],
        10: [path("Showman", "Each perfect cook gives the room 2% patience.",
                  triggers=[t("Kitchen.PerfectCook", "AddPatience", percent=.02, scope="room")]),
             path("Frugal Cook", "6% chance that a dish uses no ingredients.", [m("Kitchen.IngredientSaveChance", .06)])],
        15: [path("Kitchen Duet", "Cook 15% faster while a teammate is within 4 m.", [m("Kitchen.CookSpeed", .15, "NearTeammate")]),
             path("Solo Maestro", "Cook 10% faster, with or without company.", [m("Kitchen.CookSpeed", .1)])],
        20: [path("Golden Touch", "Every 10 perfect cooks, that dish goes up one grade.",
                  triggers=[t("Kitchen.PerfectCook", "RaiseGrade", every=10, steps=1)]),
             path("Double Portion", "Cook one more portion at once.", [m("Kitchen.BatchSize", 1)])]}),
    "Host": dict(xp={"Dining.Seated": 1, "Dining.OrderTaken": 1, "Dining.Served": 3, "Dining.DrinkServed": 2, "Dining.TableCleaned": 2, "Dining.SpillMopped": 2},
        passive=m("Dining.TipMult", .01), passive_text="guests tip you 1% more", perks={
        5: [path("Big Smile", "The table you take an order from gets 10% patience back.",
                 triggers=[t("Dining.OrderTaken", "AddPatience", percent=.1, scope="table")]),
            path("Light Feet", "Sprint 8% faster.", [m("Player.SprintSpeed", .08)])],
        10: [path("Storyteller", "A perfect serve makes guests tip you 20% more for 30 seconds.",
                  triggers=[t("Dining.PerfectServe", "GrantStatus", status="TableTalk")]),
             path("Third Arm", "Carry one more plate.", [m("Player.PlateCarry", 1)])],
        15: [path("Whirlwind", "Every 6 tables you clean, two more clean themselves.",
                  triggers=[t("Dining.TableCleaned", "CleanTables", every=6, count=2)]),
             path("Regulars' Favourite", "A happy regular pays you 5 more Tips.", triggers=[t("Dining.RegularHappy", "PayTips", amount=5)])],
        20: [path("Crowd Pleaser", "Each time the serving streak grows, the room gets 5% patience back.",
                  triggers=[t("Dining.StreakUp", "AddPatience", percent=.05, scope="room")]),
             path("Grand Finale", "Every 20 perfect serves, a Golden Guest walks in.",
                  triggers=[t("Dining.PerfectServe", "SpawnGoldenGuest", every=20)])]}),
}


def job_xp(level):
    """XP to go from this level to the next. """
    return round(180 * 1.16 ** (level - 1))


# ---------------------------------------------------------------- consumables
RARITIES = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic", "Secret"]
CONSUMABLES = []


def con(id, name, rarity, scope, style, secs, desc, source, mods=(), actions=(), lasts=0, cost=0, recipe=None,
        use=1.2, meal=False, replaces=None, custom=None, then=None):
    """scope: player, team or target. lasts: effect seconds, 'day' = until tomorrow morning, 0 = instant.
    recipe: ingredients for the kitchen. source: Market, Kitchen, Drop, Achievement or Upgrade."""
    CONSUMABLES.append(dict(id=id, name=name, rarity=rarity, scope=scope, use_style=style, use_seconds=secs, desc=desc,
                            source=source, mods=list(mods), actions=list(actions), lasts=lasts, cost=cost, recipe=recipe or {},
                            meal=meal, replaces=replaces, custom=custom, then=then))


def act(do, **args):
    return dict(do=do, args=args)


# Personal
con("EspressoShot", "Espresso Shot", "Common", "player", "Drink", .8, "Move 15% faster for 90 seconds.", "Market",
    [m("Player.MoveSpeed", .15)], lasts=90, cost=15)
con("DoubleEspresso", "Doppio Disaster", "Uncommon", "player", "Drink", .8,
    "Move 25% faster and work 25% faster for 60 seconds. Then your hands shake and you work 15% slower for 20.", "Market",
    [m("Player.MoveSpeed", .25), m("Player.InteractSpeed", .25)], lasts=60, cost=30, then="Jitters")
status("Jitters", "Jitters", 20, [m("Player.InteractSpeed", -.15)])
con("FirecrackerPepper", "Firecracker Pepper", "Uncommon", "player", "Eat", .6, "Work 60% faster for 30 seconds. Smoke comes out of your ears.", "Market",
    [m("Player.InteractSpeed", .6)], lasts=30, cost=40)
con("NonnasSoup", "Nonna's Soup", "Common", "player", "Eat", 2, "Food you cook takes twice as long to burn for 4 minutes.", "Kitchen",
    [m("Kitchen.BurnTime", 1.0)], lasts=240, recipe={"Tomato": 2, "Carrot": 1}, meal=True)
con("CornFritters", "Corn Fritters", "Common", "player", "Eat", 1.5, "Carry 2 more plates for 3 minutes.", "Kitchen",
    [m("Player.PlateCarry", 2)], lasts=180, recipe={"Corn": 2, "Egg": 1}, meal=True)
con("PumpkinGnocchi", "Pumpkin Gnocchi", "Uncommon", "player", "Eat", 2, "9 more backpack slots for 4 minutes. Anything left in them drops at your feet.", "Kitchen",
    [m("Player.CarrySlots", 9)], lasts=240, recipe={"Pumpkin": 1, "Wheat": 2}, meal=True)
con("CloudMeringue", "Cloud Meringue", "Uncommon", "player", "Eat", 1.2, "One more jump, and you can float, for 2 minutes.", "Kitchen",
    [m("Player.Jumps", 1), m("Player.HangTime", 1)], lasts=120, recipe={"Egg": 3, "Honey": 1}, meal=True)
con("HoneyCandy", "Honey Candy", "Uncommon", "player", "Eat", .8, "Your words get sweeter: guests tip you 30% more for 2 minutes.", "Kitchen",
    [m("Dining.TipMult", .3)], lasts=120, recipe={"Honey": 2})
con("WarriorsLasagna", "Warrior's Lasagna", "Uncommon", "player", "Eat", 2.5, "25 more health in tonight's arena.", "Kitchen",
    [m("Player.MaxHealth", 25)], lasts="day", recipe={"Wheat": 2, "Tomato": 2, "Mozzarella": 1}, meal=True)
con("ScholarsBiscotti", "Scholar's Biscotti", "Rare", "player", "Eat", 1.2, "Double job XP for 5 minutes.", "Drop",
    [m("Player.XPEarned", 1.0)], lasts=300)
con("OvertimeCookie", "Overtime Cookie", "Rare", "player", "Eat", 1.2, "Double Tips from every task for 3 minutes.", "Drop",
    [m("Player.TipsEarned", 1.0)], lasts=180)
con("ShrinkingCordial", "Shrinking Cordial", "Epic", "player", "Drink", 1.2,
    "Shrink to half size for 90 seconds. You run 20% faster and fit under the tables. Everyone will laugh.", "Drop",
    [m("Player.Scale", -.5), m("Player.MoveSpeed", .2)], lasts=90,
    custom="Player: scale the body, capsule and camera, and keep you small until there is room to grow.")

# For a table or a spot
con("BreadBasket", "Bread Basket", "Common", "target", "Place", .8, "Put it on a table: that party gets 40% of its patience back.", "Kitchen",
    actions=[act("AddPatience", percent=.4, scope="table")], recipe={"Wheat": 2})
con("BlackCompost", "Black Compost", "Common", "target", "Throw", .6, "Throw it on a field: crops within 3 m grow by half. Smells terrible.", "Upgrade",
    actions=[act("GrowPlots", radius=3, percent=.5)])
con("ScrubBomb", "Scrub Bomb", "Uncommon", "target", "Throw", .6, "Throw it into the room: the 3 nearest dirty tables are clean in a burst of soap.", "Market",
    actions=[act("CleanTables", count=3)], cost=40)

# Team
con("FertileMoon", "Fertile Moon", "Common", "team", "Ring", 1.5, "Crops grow 40% faster until tomorrow.", "Market",
    [m("Farm.GrowthSpeed", .4)], lasts="day", cost=120, replaces="QuickGrowth")
con("GoldenLadle", "Golden Ladle", "Uncommon", "team", "Ring", 1.5, "All cooking is 30% faster until tomorrow.", "Market",
    [m("Kitchen.CookSpeed", .3)], lasts="day", cost=150, replaces="ChefsEspresso")
con("RushHourSign", "Rush Hour Sign", "Uncommon", "team", "Place", 1.5, "35% more guests until tomorrow, with 10% less patience.", "Market",
    [m("Dining.GuestRate", .35), m("Dining.Patience", -.1)], lasts="day", cost=100)
con("HappyPasture", "Happy Pasture", "Uncommon", "team", "Ring", 1.5, "Animals don't lose happiness until tomorrow.", "Market",
    [m("Animal.HappinessDecay", -1.0)], lasts="day", cost=120, replaces="GoldenFeed")
con("StreetBand", "Street Band", "Uncommon", "team", "Ring", 1.5, "Guests wait 40% longer and tip 15% more for 5 minutes.", "Market",
    [m("Dining.Patience", .4), m("Dining.TipMult", .15)], lasts=300, cost=100, replaces="LiveMusic")
con("DinnerBell", "Dinner Bell", "Uncommon", "team", "Ring", 1, "Ring it once: everyone in the room gets half their patience back.", "Market",
    actions=[act("AddPatience", percent=.5, scope="room")], cost=80)
con("BountifulBarn", "Bountiful Barn", "Rare", "team", "Ring", 1.5, "One more product from every collection until tomorrow.", "Drop",
    [m("Animal.Yield", 1)], lasts="day", replaces="BountifulBarn")
con("BumperCrop", "Bumper Crop", "Rare", "team", "Ring", 1.5, "One more item from every harvest until tomorrow.", "Drop",
    [m("Farm.YieldAdd", 1)], lasts="day", replaces="DoubleHarvest")
con("LuckyHarvest", "Lucky Clover", "Rare", "team", "Ring", 1.5, "25% more chance of an extra crop until tomorrow.", "Drop",
    [m("Farm.BonusCropChance", .25)], lasts="day", replaces="LuckyHarvest")
con("GrandmasSecret", "Grandma's Secret", "Rare", "team", "Ring", 1.5, "Dishes sell for 25% more until tomorrow. She won't say why.", "Drop",
    [m("Dining.PriceMult", .25)], lasts="day")
con("RainBottle", "Rain in a Bottle", "Rare", "team", "Throw", 1, "Uncork it: rain waters every field, and crops grow 20% faster for 5 minutes.", "Drop",
    [m("Farm.GrowthSpeed", .2)], [act("WaterAll")], lasts=300)
con("ConfettiCannon", "Confetti Cannon", "Rare", "team", "Throw", 1, "Fire it indoors: guests tip double for 60 seconds.", "Drop",
    [m("Dining.TipMult", 1.0)], lasts=60, replaces="GenerousTips")
con("HeldBreath", "The Held Breath", "Epic", "team", "Ring", 1, "For 20 seconds, no guest loses patience and nothing burns.", "Drop",
    [m("Dining.Patience", 99), m("Kitchen.BurnTime", 99)], lasts=20)
con("FourLeafBasil", "Four-Leaf Basil", "Epic", "team", "Eat", 1.2, "Twice the luck on tonight's arena drops.", "Drop",
    [m("Drops.Luck", 1.0)], lasts="day")
con("LuckyCoin", "Lucky Coin", "Epic", "team", "Throw", 1, "5% more chance of a Golden Guest until tomorrow.", "Achievement",
    [m("Dining.GoldenGuestChance", .05)], lasts="day")
con("HarvestFestival", "Harvest Festival", "Legendary", "team", "Ring", 2, "Every planted crop is ripe, right now, everywhere.", "Achievement",
    actions=[act("GrowAll", percent=1.0)], replaces="MegaHarvest")
con("SaintsDay", "Saint's Day Feast", "Legendary", "team", "Ring", 2,
    "Until tomorrow: crops, cooking and animals are 25% faster, and guests pay 15% more.", "Achievement",
    [m("Farm.GrowthSpeed", .25), m("Kitchen.CookSpeed", .25), m("Animal.Speed", .25), m("Dining.PriceMult", .15)], lasts="day")
con("PostcardNonna", "Postcard to Nonna", "Legendary", "team", "Ring", 2, "Nonna arrives and cooks open orders with you for 3 minutes. Everything she makes is perfect.", "Achievement",
    lasts=180, custom="Restaurant: a temporary cook who fills open orders from the pantry. Art: the Nonna character.")

SPECIAL_ITEMS = {"GoldenEgg": "An ingredient. A dish cooked with it goes up one grade."}

# ---------------------------------------------------------------- where the rare ones come from
# D-16: arena drops and achievements only. 
# Rarity: (weight, Essence). A roll gives a random consumable of that rarity with source "Drop", or the Essence if there is none.
# Without either, it goes down to the next rarity that has something. Luck multiplies the weights of LUCKY_FROM and above.
DROP_TIERS = {"Common": (60, 50), "Uncommon": (25, 120), "Rare": (10, 0), "Epic": (4, 0), "Legendary": (0.9, 0), "Mythic": (0.1, 0)}
DROP_LUCKY_FROM = "Rare"
DROP_COMMON_FLOOR = 0.2     # luck never pushes Common below this share
# Event: what the player reads, and the lowest rarity. Every player rolls once for each.
DROP_ROLLS = {"Combat.ArenaCleared": ("Arena cleared", "Common"), "Combat.BossKilled": ("Boss defeated", "Rare")}

GOALS = []


def goal(id, name, desc, on, steps, item):
    """The team counts an event together. At each step every player gets the item, and after the last step again each time that number is added."""
    GOALS.append(dict(id=id, name=name, desc=desc, on=on, steps=steps, item=item))


goal("FiveStars", "Five Stars", "Get five stars from {n} tables.", "Dining.FiveStar", [10, 50, 150], "LuckyCoin")
goal("HarvestHome", "Harvest Home", "Harvest {n} crops.", "Farm.Harvested", [200, 1000, 3000], "HarvestFestival")
goal("SaintsCalendar", "The Saints' Calendar", "Start {n} new days.", "Day.Started", [7, 25, 50], "SaintsDay")
goal("NonnasPride", "Nonna's Pride", "Serve {n} dishes.", "Dining.Served", [100, 500, 2000], "PostcardNonna")

# ---------------------------------------------------------------- shared rules
UNCAPPED = ["Dining.Patience", "Kitchen.BurnTime"]     # not income or growth, so The Held Breath can stop them
CONSUMABLE_CAP = 3.0        # consumables on one stat multiply, up to this
UPGRADE_FLOOR = 0.2         # upgrades can't push a "lower is better" stat below this
UPGRADES_PER_LEVEL = 4      # an area needs this many upgrades per level already reached, plus Reputation

# Tips per finished task, from the Tycoon design. cap = most Tips a day from this task.
TASK_TIPS = {
    "Dining.OrderTaken": (1, 0), "Dining.Served": (2, 0), "Dining.DrinkServed": (1, 0), "Dining.TableCleaned": (1, 0),
    "Dining.SpillMopped": (1, 0), "Kitchen.Cooked": (2, 0), "Bar.DrinkMade": (1, 0), "Kitchen.DishWashed": (1, 0),
    "Farm.Planted": (1, 40), "Farm.Watered": (1, 40), "Farm.Weeded": (1, 40), "Farm.PestRemoved": (2, 0), "Farm.JobDone": (1, 0),
    "Farm.Harvested": (1, 0), "Farm.Milled": (1, 0), "Farm.Pressed": (1, 0), "Animal.Collected": (2, 0), "Animal.Fed": (1, 0),
}


def runtime():
    """The plain data the game reads: Unreal/Content/Data/upgrades.json."""
    names = "STATS EVENTS CONDITIONS STATUSES UPGRADES REPUTATION_GATES AREA_LEVELS JOBS CONSUMABLES UNCAPPED CONSUMABLE_CAP UPGRADE_FLOOR UPGRADES_PER_LEVEL TASK_TIPS AREAS SPECIAL_ITEMS DROP_TIERS DROP_LUCKY_FROM DROP_COMMON_FLOOR DROP_ROLLS GOALS"
    data = {n.lower(): globals()[n] for n in names.split()}
    data["job_xp"] = [job_xp(level) for level in range(1, JOB_MAX_LEVEL)]
    return data
