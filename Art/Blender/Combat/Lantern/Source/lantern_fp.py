"""LANTERN 09 — first-person animation spec (exec'd by Kit/kit_fp.py).
reload : the crystal gutters and sinks, the capacitor drum is twisted, lifted out and tossed, a fresh drum dropped in and
         locked — the crystal re-ignites with a surge and spins up.
inspect: open the hand under the crystal to feel it, the crystal spins faster, roll to the prongs and the drum."""
LENS = 30
BASE = Matrix.Translation((0.62, -0.13, -0.165)) @ Matrix.Rotation(D(10), 4, 'Z') @ Matrix.Rotation(D(-4), 4, 'Y')
GRIP = gp(8, 0, -12)
ACCENT = (0.75, 0.5, 1.0)
R_GRIP = pose((-0.152, -0.05, -0.092), (90, 18, 0)); R_CURL = (0.8, 0.7, 0.45)
L_PRONG = pose((0.17, 0.036, -0.04), (180, 0, -35))                    # palm up around the lower prong
L_REST = pose((0.0, 0.35, -0.45), (-60, 20, 30))
L_DRUM = pose((-0.03, 0.012, 0.152), (0, 0, 0))                       # palm down over the drum (Drum space)
L_FEEL = pose((0.33, 0.07, -0.05), (180, 0, -15))                     # open palm under the floating crystal
T = lambda x, y, z: Matrix.Translation((x, y, z))
Z0 = ((0, 0, 0), (0, 0, 0))
CRY = gp(-40, 0, 4); DRUM = gp(-2, 0, 11.9)
GLOWS = {m: m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value
         for m in bpy.data.materials if m.name.startswith('M_Lantern_') and m.name.split('_')[-1] in ('Glow', 'Hot', 'Ember', 'Arc')}
def power(keys):
    def fx(t):
        k = track(keys, t)[0]
        for m, base in GLOWS.items(): m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = base*k
    return fx
def crystal(spin_keys, life_keys):
    """Floating crystal: bob + spin (integrated speed), drop and scale follow a 'life' track (1 = lit)."""
    def fn(t):
        ang = 0.0; f = 0.0
        while f < t: ang += track(spin_keys, f)[0]*min(1.0, t - f); f += 1.0
        life = track(life_keys, t)[0]
        bob = 0.003*math.sin(t/30*math.tau*0.6)*life - 0.012*(1 - life)
        return (0, 0, bob), (ang, 0, 0), 0.55 + 0.45*life
    return fn

def reload():
    gun = [(0, (0, 0, 0), (0, 0, 0)), (9, (0.0, 0.02, 0.04), (16, -8, 12)), (22, (0.0, 0.02, 0.045), (18, -9, 13)),
           (30, (0.0, 0.03, 0.05), (20, -6, 14)), (46, (0.0, 0.03, 0.05), (20, -6, 14)), (48, (0.004, 0.03, 0.044), (18, -6, 13)),
           (56, (0.0, 0.02, 0.05), (10, -6, 10)), (60, (-0.01, 0.02, 0.058), (8, -10, 9)), (66, (0.0, 0.02, 0.05), (10, -6, 10)),
           (88, (0, 0, -0.004), (-2, 1, -1)), (100, (0, 0, 0.001), (0.5, 0, 0)), (120, (0, 0, 0), (0, 0, 0))]
    drum = [(0, *Z0), (14, *Z0), (19, (0, 0, 0), (-90, 0, 0)), (24, (0, 0, 0.035), (-90, 0, 0)),
            (31, (-0.06, 0.2, -0.2), (-150, 20, 30)), (32, (0.02, 0.25, -0.35), (-60, 0, 0), True), (42, (0, 0, 0.035), (-90, 0, 0)),
            (46, (0, 0, 0), (-90, 0, 0)), (51, *Z0)]
    L = [(0, 'gun', L_PRONG, .8, .6), (7, 'gun', T(-0.03, 0.03, -0.03) @ L_PRONG, .4, .3),
         (12, 'Drum', T(0, 0, 0.03) @ L_DRUM, .4, .4), (14, 'Drum', L_DRUM, .75, .7), (31, 'Drum', L_DRUM, .75, .7),
         (42, 'Drum', L_DRUM, .75, .7), (51, 'Drum', L_DRUM, .75, .7), (54, 'Drum', T(-0.01, 0.03, 0.03) @ L_DRUM, .3, .3),
         (68, 'gun', T(-0.02, 0.03, -0.03) @ L_PRONG, .4, .3), (74, 'gun', L_PRONG, .8, .6), (120, 'gun', L_PRONG, .8, .6)]
    spin = [(0, (4,)), (10, (4,)), (20, (0.5,)), (52, (0.5,)), (58, (30,)), (75, (8,)), (120, (4,))]
    life = [(0, (1,)), (8, (1,)), (20, (0,)), (52, (0,)), (56, (1.25,)), (62, (0.95,)), (68, (1,))]
    pw = [(0, (1,)), (8, (1,)), (20, (0.08,)), (52, (0.08,)), (55, (3.0,)), (60, (0.8,)), (66, (1.3,)), (72, (1,))]
    parts = {'Drum': dict(pivot=DRUM, keys=drum), 'Crystal': dict(pivot=CRY, fn=crystal(spin, life))}
    return dict(n=120, gun=gun, parts=parts, L=L, fx=power(pw))

def inspect():
    gun = [(0, (0, 0, 0), (0, 0, 0)), (26, (0.0, 0.05, 0.05), (-4, -4, 24)), (64, (0.0, 0.055, 0.052), (-5, -5, 26)),
           (84, (0.0, 0.06, 0.07), (-30, 6, 30)), (104, (0.0, 0.06, 0.072), (-34, 7, 30)),
           (118, (0.0, 0.06, 0.06), (24, -10, 20)), (132, (0.0, 0.06, 0.06), (26, -10, 20)),
           (144, (0, 0, -0.004), (-2, 1, -1)), (150, (0, 0, 0), (0, 0, 0))]
    L = [(0, 'gun', L_PRONG, .8, .6), (8, 'gun', T(-0.03, 0.03, -0.04) @ L_PRONG, .4, .3),
         (24, 'gun', T(0, 0, -0.04) @ L_FEEL, .15, .1), (34, 'gun', L_FEEL, .1, .05), (58, 'gun', T(0.01, 0, 0.006) @ L_FEEL, .2, .1),
         (70, 'gun', T(0, 0.04, -0.06) @ L_FEEL, .4, .3), (80, 'gun', L_REST, .4, .3), (130, 'gun', L_REST, .4, .3),
         (144, 'gun', L_PRONG, .8, .6), (150, 'gun', L_PRONG, .8, .6)]
    spin = [(0, (4,)), (30, (4,)), (50, (22,)), (70, (22,)), (95, (4,)), (150, (4,))]
    life = [(0, (1,))]
    pw = [(0, (1,)), (30, (1,)), (50, (1.7,)), (70, (1.6,)), (95, (1,))]
    return dict(n=150, gun=gun, parts={'Crystal': dict(pivot=CRY, fn=crystal(spin, life))}, L=L, fx=power(pw))

ANIMS = {'reload': reload, 'inspect': inspect}
POSES = {'reload': (0, 18, 28, 44, 58), 'inspect': (40, 95, 125)}
