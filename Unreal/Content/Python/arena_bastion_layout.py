"""Layout data for the Bastion night arena (/Game/Combat/Maps/L_Arena_Bastion).

Pure data with no Unreal import, so the layout can be checked (tools/check_arena.py)
and previewed (Art/Blender/Combat/Bastion/Source) outside the editor.
`build_arena_bastion.py` turns it into actors.

Two layers:
  boxes, ramps   simple collision, always hidden in the game
  kit            what the player sees: placed pieces of the Bastion mesh kit

Metres. x east, y north, z up, origin at the courtyard centre, floor at z = 0.
Yaw is counter-clockwise degrees. Kit fronts face -y at yaw 0.
Unreal conversion: X = x * 100, Y = -y * 100, Z = z * 100, yaw = -yaw.
"""

import math
import random

HALF = 22.0          # the courtyard is 44 x 44 m inside its walls
WALL_T = 2.0         # wall thickness
WALL_H = 10.0        # courtyard wall height
LOW_H = 7.0          # side hall and gatehouse wall height
WALK_Z = 4.0         # rampart walkway height
INNER = 18.0         # inner edge of the 4 m wide rampart walkway
WALK_T = 0.5
DOOR_H = 3.4
RAMP_T = 0.4

boxes, ramps, kit, lights = [], [], [], []
_rng = random.Random(7)


# --- Collision helpers ------------------------------------------------------
def box(name, x0, x1, y0, y1, z0, z1):
    boxes.append(dict(name=name, min=(min(x0, x1), min(y0, y1), z0), max=(max(x0, x1), max(y0, y1), z1)))


def block(name, cx, cy, sx, sy, z0, z1):
    box(name, cx - sx / 2, cx + sx / 2, cy - sy / 2, cy + sy / 2, z0, z1)


def ramp(name, low, high, width, fill=True):
    """Walkable slope along one axis. `fill` blocks the space underneath it."""
    ramps.append(dict(name=name, low=low, high=high, width=width, thickness=RAMP_T))
    for i in range(1, 5) if fill else ():
        a, b = i / 5, (i + 1) / 5
        xa, xb = (low[0] + (high[0] - low[0]) * t for t in (a, b))
        ya, yb = (low[1] + (high[1] - low[1]) * t for t in (a, b))
        top = low[2] + (high[2] - low[2]) * a - RAMP_T * 1.15
        if xa == xb:
            box(f"{name}_Fill{i}", xa - width / 2, xa + width / 2, ya, yb, low[2], top)
        else:
            box(f"{name}_Fill{i}", xa, xb, ya - width / 2, ya + width / 2, low[2], top)


def wall(name, axis, line, a, b, height, openings=()):
    """Wall along `axis`, growing outward from `line`. openings = [(start, end, door height)]."""
    out = WALL_T if line >= 0 else -WALL_T

    def part(suffix, s, e, z0, z1):
        if e - s > 0.01:
            span = (s, e, line, line + out) if axis == "x" else (line, line + out, s, e)
            box(f"{name}_{suffix}", *span, z0, z1)
    cursor = a
    for i, (s, e, h) in enumerate(sorted(openings)):
        part(f"Seg{i}", cursor, s, 0, height)
        part(f"Lintel{i}", s, e, h, height)
        cursor = e
    part("SegEnd", cursor, b, 0, height)


# --- Kit helpers ------------------------------------------------------------
def place(mesh, x, y, z=0.0, yaw=0.0, scale=1.0):
    kit.append(dict(mesh="SM_BA_" + mesh, pos=(x, y, z), yaw=yaw, scale=scale))


def light(name, x, y, z, color, intensity, radius):
    lights.append(dict(name=name, pos=(x, y, z), color=color, intensity=intensity, radius=radius))


def torch(x, y, z, yaw):
    """Wall brazier with its light. yaw as for the wall it hangs on."""
    place("Brazier", x, y, z, yaw)
    a = math.radians(yaw)
    light(f"Torch{sum(l['name'].startswith('Torch') for l in lights) + 1}",
          x + 0.75 * math.sin(a), y - 0.75 * math.cos(a), z + 0.95, "torch", 1700, 14)


GRID = [-20 + 4 * i for i in range(11)]        # centres of the 4 m wall modules
SIDE_GRID = [-4, 0, 4, 8, 12, 16]              # modules along the ramparts and side halls
DOORS = (0, 12)                                # door centres in the west and east walls
WALLS = ("WallA", "WallB", "WallA", "WallC", "WallB", "WallA", "WallC", "WallB", "WallA", "WallB", "WallC")


def tiles(xs, ys, z=0.0):
    for x in xs:
        for y in ys:
            place(_rng.choice(("FloorA", "FloorA", "FloorB", "FloorC")), x, y, z, _rng.choice((0, 90, 180, 270)))


# --- Ground -----------------------------------------------------------------
box("Floor_Court", -24, 24, -24, 24, -1, 0)
box("Floor_West", -38, -24, -8, 20, -1, 0)
box("Floor_East", 24, 38, -8, 20, -1, 0)
box("Floor_Gate", -8, 8, -38, -24, -1, 0)
tiles(GRID, GRID)
tiles((-4, 0, 4), (-34, -30, -26))
for s in (-1, 1):
    tiles((s * 26, s * 30, s * 34), SIDE_GRID)
    for y in DOORS:
        place("FloorB", s * 23, y, -0.03, 90)
for x in (-6, -2, 2, 6):
    place("FloorA", x, -23, -0.03)

# --- Courtyard walls ----------------------------------------------------------
side_doors = [(y - 2, y + 2, DOOR_H) for y in DOORS]
wall("Wall_North", "x", HALF, -24, 24, WALL_H)
wall("Wall_South", "x", -HALF, -24, 24, WALL_H, [(-4, 4, 6.0)])
wall("Wall_West", "y", -HALF, -HALF, HALF, WALL_H, side_doors)
wall("Wall_East", "y", HALF, -HALF, HALF, WALL_H, side_doors)
RUINS = {("N", -16), ("S", 16), ("W", -12)}    # collapsed bays that open the view; still closed by hidden walls


def court_wall(side, mesh, c, x, y, yaw):
    """One 4 m wall module with its merlon. Every third merlon or so is broken."""
    ruin = (side, c) in RUINS
    place("WallRuin" if ruin else mesh, x, y, yaw=yaw)
    if not ruin:
        out = math.radians(yaw)
        place(_rng.choice(("Merlon", "Merlon", "MerlonBroken")), x - 0.3 * math.sin(out), y + 0.3 * math.cos(out), WALL_H, yaw)


for i, c in enumerate(GRID):
    court_wall("N", WALLS[i], c, c, HALF, 0)
    if abs(c) > 6:
        court_wall("S", WALLS[-i], c, c, -HALF, 180)
    else:
        place("Merlon", c, -HALF - 0.3, WALL_H, 180)
    for side, s in (("W", -1), ("E", 1)):
        court_wall(side, "DoorWall" if c in DOORS else WALLS[(i + 3) % 11], c, s * HALF, c, -90 * s)
place("GateWall", 0, -HALF, yaw=180)
place("GateWall", 0, -HALF - WALL_T)

for x in (-HALF - 0.2, HALF + 0.2):
    for y in (-HALF - 0.2, HALF + 0.2):
        place("Corner", x, y)

# Tall hidden walls on top: a double jump plus dash from the rampart must not get out.
for side, s in (("West", -1), ("East", 1)):
    box(f"Blocker_{side}", s * HALF, s * (HALF + WALL_T), -24, 24, WALL_H, WALL_H + 12)
for side, s in (("South", -1), ("North", 1)):
    box(f"Blocker_{side}", -HALF, HALF, s * HALF, s * (HALF + WALL_T), WALL_H, WALL_H + 12)

# --- Side halls: two doors each, so they are flanking loops, never dead ends -----
for side, s in (("West", -1), ("East", 1)):
    box(f"{side}Hall_Back", s * 36, s * 38, -8, 20, 0, LOW_H)
    box(f"{side}Hall_South", s * 24, s * 36, -8, -6, 0, LOW_H)
    box(f"{side}Hall_North", s * 24, s * 36, 18, 20, 0, LOW_H)
    block(f"{side}Hall_Tomb", s * 30, 6, 2.4, 5, 0, 1.2)
    place("Tomb", s * 30, 6)
    for y in SIDE_GRID:
        place("WallLow", s * 36, y, yaw=-90 * s)
        place("DoorWall" if y in DOORS else "WallA", s * 24, y, yaw=90 * s)
    for x in (26, 30, 34):
        place("WallLow", s * x, -6, yaw=180)
        place("WallLow", s * x, 18)
    for y in (-6.2, 18.2):
        place("Corner", s * 23.8, y)
        place("CornerLow", s * 36.2, y)
    place("BlightCluster", s * 35, -5, yaw=40)
    light(f"{side}Hall_GrowthS", s * 34.3, -4.3, 0.9, "blight", 700, 5.5)
    place("RubblePile", s * 34.8, 16.8, yaw=70)
    place("BlightCluster", s * 25, 17.2, yaw=200)
    light(f"{side}Hall_GrowthN", s * 25.7, 16.5, 0.9, "blight", 700, 5.5)
    torch(s * 36, 2, 2.7, -90 * s)
    torch(s * 36, 10, 2.7, -90 * s)

# --- Gatehouse: players start here --------------------------------------------
box("Gate_West", -8, -6, -38, -24, 0, LOW_H)
box("Gate_East", 6, 8, -38, -24, 0, LOW_H)
box("Gate_South", -6, 6, -38, -36, 0, LOW_H)
for c in (-34, -30, -26):
    place("WallLow", -6, c, yaw=90)
    place("WallLow", 6, c, yaw=-90)
for x in (-4, 0, 4):
    place("WallLow", x, -36, yaw=180)
for x in (-6.2, 6.2):
    place("CornerLow", x, -36.2)
    place("CornerLow", x, -23.8)
torch(-6, -32, 2.7, 90)
torch(6, -32, 2.7, -90)

# --- Ramparts: a U over the north, west and east sides ------------------------
box("Walk_North", -HALF, HALF, INNER, HALF, WALK_Z - WALK_T, WALK_Z)
for x in GRID:
    place("VaultBay", x, 20)
tiles(GRID, (20,), WALK_Z)
for side, s in (("West", -1), ("East", 1)):
    box(f"Walk_{side}", s * INNER, s * HALF, -6, INNER, WALK_Z - WALK_T, WALK_Z)
    tiles((s * 20,), SIDE_GRID, WALK_Z)
    for y in SIDE_GRID:
        place("VaultBay", s * 20, y)
        place("ArcadeBay", s * INNER, y, yaw=-90 * s)
    for x in (8, 12, 16):
        place("ArcadeBay", s * x, INNER)
    for i, y in enumerate((-2, 2, 6, 10, 14)):
        block(f"Pier_{side}{i}", s * (INNER + 0.4), y, 0.8, 0.8, 0, WALK_Z - WALK_T)
    for i, x in enumerate((10, 14)):
        block(f"Pier_North{side}{i}", s * x, INNER + 0.4, 0.8, 0.8, 0, WALK_Z - WALK_T)
    block(f"Pier_Corner{side}", s * (INNER + 0.4), INNER + 0.4, 0.8, 0.8, 0, WALK_Z - WALK_T)

    ramp(f"Ramp_{side}", (s * 20, -16, 0), (s * 20, -6, WALK_Z), 4)
    for x in (19, 21):
        place("Stairs", s * x, -16)

    # Low parapets with gaps, so players can still drop into the courtyard.
    for a, b in ((-5, -2), (2, 6), (9, 14)):
        box(f"Parapet_{side}{a}", s * INNER, s * (INNER + 0.4), a, b, WALK_Z, WALK_Z + 0.8)
        for y in range(a, b):
            place("Parapet", s * INNER, y + 0.5, WALK_Z, -90 * s)
    for a, b in ((7, 10), (13, 17)):
        box(f"Parapet_North{side}{a}", s * a, s * b, INNER, INNER + 0.4, WALK_Z, WALK_Z + 0.8)
        for x in range(a, b):
            place("Parapet", s * (x + 0.5), INNER, WALK_Z)

# --- Grand stair up to the north rampart ----------------------------------------
ramp("GrandStair", (0, 8, 0), (0, INNER, WALK_Z), 8)
box("GrandStair_Back", -6, 6, INNER - 0.4, INNER, 0, WALK_Z - WALK_T)
for x in (-3, -1, 1, 3):
    place("Stairs", x, 8)
for x in (-4, 0, 4):
    place("ArcadeBlind", x, INNER, yaw=180)
for s in (-1, 1):
    block(f"Pedestal_{'W' if s < 0 else 'E'}", s * 5, 17, 2, 2, 0, WALK_Z)
    place("Pedestal", s * 5, 17)
    place("BlightCluster", s * 5, 17, WALK_Z, 90 * s)
    light(f"Pedestal_{'W' if s < 0 else 'E'}_Glow", s * 5, 16.4, WALK_Z + 1.6, "blight", 800, 5.5)

# A sealed door instead of a blank wall at the top.
place("SealedDoor", 0, HALF, WALK_Z)
light("SealedDoor_Glow", 0, HALF - 1.3, WALK_Z + 2.4, "rune", 900, 7)
for s in (-1, 1):
    block(f"SealedDoor_{'W' if s < 0 else 'E'}", s * 2.5, HALF - 0.2, 0.9, 0.4, WALK_Z, WALK_Z + 3)

# Stepped side walls. The piece grows to its left, so x is the east face of each.
for name, x, y0 in (("GrandW", -4, 8), ("GrandE", 4.5, 8), ("RampW", -INNER + 0.5, -16), ("RampE", INNER, -16)):
    place("StairCheek", x, y0 + 5, yaw=90)
    for i in range(5):
        box(f"Cheek_{name}{i}", x - 0.5, x, y0 + i * 2, y0 + i * 2 + 2, 0, 0.8 * (i + 1) + 0.15)

# --- Blight altar: the landmark that everyone circles --------------------------
ALTAR = (0.0, -4.0)
block("Altar", *ALTAR, 8, 8, 0, 1.2)
block("Altar_Heart", *ALTAR, 2.8, 2.8, 1.2, 7)
place("Altar", *ALTAR)
place("FloorSeal", *ALTAR)
for s in (-1, 1):
    ramp(f"AltarRamp_{'W' if s < 0 else 'E'}", (s * 8, ALTAR[1], 0), (s * 4, ALTAR[1], 1.2), 4, fill=False)
    place("StairsAltar", s * 8, ALTAR[1], yaw=90 * s)
light("Altar_Glow", ALTAR[0], ALTAR[1] - 2.6, 3.2, "blight", 1200, 6)
light("Altar_GlowBack", ALTAR[0], ALTAR[1] + 2.6, 3.2, "blight", 1200, 6)

# --- Cover: tall pillars break sightlines, low walls stop spit -----------------
for s in (-1, 1):
    tag = "W" if s < 0 else "E"
    for end, y in (("N", 9), ("S", -14)):
        block(f"Pillar_{tag}{end}", s * 11, y, 1.8, 1.8, 0, 6)
        place("Pillar", s * 11, y, yaw=90 * (s + 1) + y * 10)
    torch(s * 10.1, 9, 2.5, -90 * s)           # a warm pair at the foot of the grand stair
    block(f"LowWall_{tag}Mid", s * 13, -3, 0.8, 4, 0, 1.1)
    place("LowWall4", s * 13, -3, yaw=90)
    block(f"LowWall_{tag}Gate", s * 6.5, -17, 4, 0.8, 0, 1.1)
    place("LowWall4", s * 6.5, -17, yaw=90 - 90 * s)
    block(f"LowWall_{tag}Stair", s * 8, 3.5, 3, 0.8, 0, 1.1)
    place("LowWall3", s * 8, 3.5, yaw=90 + 90 * s)

    # Debris and growths against the walls, clear of the running lanes.
    place("RubblePile", s * 20.4, -20.4, yaw=30 * s)
    block(f"Statue_{tag}", s * 9.7, -20.6, 2.6, 2.6, 0, 7)
    place("Statue", s * 9.7, -20.6, yaw=180)
    place("RubblePile", s * 12.6, -21.2, yaw=110, scale=0.7)
    place("BlightCluster", s * 21, -18.6, yaw=75 * s)
    place("BlightCluster", s * 16.8, -21.2, yaw=10)
    place("BlightCluster", s * 21.2, 21.2, yaw=130)
    light(f"Growth_{tag}", s * 20, -19.5, 1.4, "blight", 800, 6)
    torch(s * 5.4, -HALF, 2.9, 180)
    torch(s * 14, -HALF, 2.9, 180)
    torch(s * HALF, 2, 6.4, -90 * s)
    torch(s * HALF, 14, 6.4, -90 * s)
    torch(s * 10, HALF, 6.4, 0)
    for y in (-2, 6, 18):                      # under the vaults
        torch(s * HALF, y, 2.2, -90 * s)
    torch(s * 6, HALF, 2.2, 0)

# --- Silhouette above the walls, all out of reach -------------------------------
for sx in (-1, 1):
    for sy in (-1, 1):
        place("Tower", sx * 27, sy * 27)
    place("Statue", sx * 18.7, 28.5, 5, scale=2.6)       # colossi beside the keep
place("Keep", 0, 27)
light("Keep_Glow", 0, 25, 20, "rune", 6000, 22)

# --- The land beyond: a fortress five times the size, and cliffs all round -------
FAR = 60.0                                    # pieces further out than this never cast shadows
place("Keep", -176, 68, -20, yaw=69, scale=5)
for mesh, x, y, yaw, scale in (
        ("CragRidge", 62, 195, 12, 1.0), ("CragSpire", -62, 215, 0, 1.1),
        ("CragRidge", 200, 40, 96, 1.2), ("CragSpire", 150, -78, 40, 0.95),
        ("CragRidge", -20, -205, 178, 1.2), ("CragSpire", 98, -165, 200, 0.9),
        ("CragSpire", -150, -62, 120, 0.8), ("CragRidge", -290, -20, 95, 1.3)):
    place(mesh, x, y, -10, yaw, scale)

# --- Gameplay points: (x, y, floor z) -------------------------------------------
player_starts = [(-3, -32, 0), (3, -32, 0), (-3, -28, 0), (3, -28, 0)]   # facing north
enemy_spawns = [
    (-16, 16, 0), (16, 16, 0),               # courtyard corners by the north arcade
    (-15.5, -19, 0), (15.5, -19, 0),         # south corners
    (-14, 20, WALK_Z), (14, 20, WALK_Z),     # north rampart
    (-16, 3, 0), (16, 3, 0),                 # courtyard sides, in front of the arcades
    (-32, 12, 0), (32, 12, 0),               # side halls
]
boss_spawn = (0, 4, 0)
nav_bounds = dict(min=(-40, -40, -2), max=(40, 26, 12))
