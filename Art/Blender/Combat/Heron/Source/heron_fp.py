"""HERON 05 — first-person animation spec (exec'd by Kit/kit_fp.py).
reload : the coils power down, the battery is pulled and thrown, a fresh one slapped in, the charger is drawn back and
         the coils surge back to life.
inspect: copper coil side to the eye, roll the digital scope up, tap a coil — the arcs flare — back to the rail."""
LENS = 30
BASE = Matrix.Translation((0.64, -0.13, -0.17)) @ Matrix.Rotation(D(9), 4, 'Z') @ Matrix.Rotation(D(-4), 4, 'Y')
GRIP = gp(8, 0, -12)
ACCENT = (0.5, 0.7, 1.0)
R_GRIP = pose((-0.152, -0.05, -0.092), (90, 18, 0)); R_CURL = (0.8, 0.7, 0.45)
L_RAIL = pose((0.24, 0.04, -0.035), (180, 0, -35))                    # palm up under the lower rail
L_REST = pose((0.0, 0.35, -0.45), (-60, 20, 30))
L_BATT = pose((0.098, 0.034, -0.168), (180, 0, -25))                   # palm under the battery (Battery space)
L_CHG = pose((-0.12, 0.075, 0.05), (-90, 8, 0))                        # pinch the charger knob (Charger space)
L_TAP = pose((0.32, 0.09, -0.01), (-70, -10, -15))
T = lambda x, y, z: Matrix.Translation((x, y, z))
Z0 = ((0, 0, 0), (0, 0, 0))
GLOWS = {m: m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value
         for m in bpy.data.materials if m.name.startswith('M_Heron_') and m.name.split('_')[-1] in ('Glow', 'Hot', 'Ember', 'Arc')}
def power(keys):
    def fx(t):
        k = track(keys, t)[0]
        for m, base in GLOWS.items(): m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = base*k
    return fx

def reload():
    gun = [(0, (0, 0, 0), (0, 0, 0)), (9, (0.0, 0.05, 0.09), (48, -2, 18)), (22, (0.0, 0.05, 0.095), (50, -2, 19)),
           (38, (0.0, 0.05, 0.09), (48, -1, 18)), (40, (0.004, 0.05, 0.096), (51, -2, 19)),
           (48, (0.0, 0.02, 0.05), (6, -4, 10)), (56, (0.008, 0.02, 0.05), (5, -5, 10)), (58, (-0.004, 0.02, 0.054), (4, -3, 9)),
           (64, (0.0, 0.02, 0.048), (5, -4, 10)), (84, (0, 0, -0.004), (-2, 1, -1)), (96, (0, 0, 0.001), (0.5, 0, 0)), (110, (0, 0, 0), (0, 0, 0))]
    batt = [(0, *Z0), (14, *Z0), (17, (0, 0, -0.012), (0, 0, 0)), (21, (0, 0.02, -0.08), (0, 0, 0)),
            (27, (-0.04, 0.2, -0.36), (40, 0, -30)), (28, (0.02, 0.1, -0.42), (-20, 0, 10), True), (34, (0, 0.006, -0.06), (0, 0, 2)),
            (38, *Z0), (39, (0, 0, 0.003), (0, 0, 0)), (41, *Z0)]
    chg = [(0, *Z0), (52, *Z0), (56, (-0.055, 0, 0), (0, 0, 0)), (57, (-0.055, 0, 0), (0, 0, 0)), (59, *Z0)]
    L = [(0, 'gun', L_RAIL, .8, .6), (6, 'gun', T(-0.03, 0.03, -0.04) @ L_RAIL, .4, .3),
         (12, 'Battery', T(0, 0, -0.03) @ L_BATT, .3, .3), (15, 'Battery', L_BATT, .85, .6), (27, 'Battery', L_BATT, .85, .6),
         (34, 'Battery', L_BATT, .85, .6), (36, 'Battery', T(0, 0, -0.03) @ L_BATT, .1, .1), (38, 'Battery', L_BATT, .05, .1),
         (41, 'Battery', T(0, 0, -0.02) @ L_BATT, .2, .2),
         (49, 'Charger', T(0, 0.02, 0.02) @ L_CHG, .3, .3), (52, 'Charger', L_CHG, .9, .8), (56, 'Charger', L_CHG, .9, .8),
         (58, 'gun', T(-0.05, 0.03, 0.02) @ L_CHG, .3, .2), (70, 'gun', T(-0.02, 0.03, -0.03) @ L_RAIL, .4, .3),
         (76, 'gun', L_RAIL, .8, .6), (110, 'gun', L_RAIL, .8, .6)]
    pw = [(0, (1,)), (8, (1,)), (14, (0.04,)), (56, (0.04,)), (58, (2.6,)), (62, (0.7,)), (66, (1.3,)), (72, (1,))]
    return dict(n=110, gun=gun, parts={'Battery': dict(keys=batt), 'Charger': dict(keys=chg)}, L=L, fx=power(pw))

def inspect():
    gun = [(0, (0, 0, 0), (0, 0, 0)), (28, (0.0, 0.07, 0.06), (-6, -4, 30)), (50, (0.0, 0.075, 0.062), (-8, -5, 32)),
           (70, (0.0, 0.06, 0.07), (-24, 4, 18)), (88, (0.0, 0.06, 0.072), (-27, 5, 17)),
           (102, (0.0, 0.07, 0.06), (10, -8, 26)), (126, (0.0, 0.07, 0.06), (12, -8, 26)),
           (140, (0, 0, -0.004), (-2, 1, -1)), (150, (0, 0, 0), (0, 0, 0))]
    L = [(0, 'gun', L_RAIL, .8, .6), (8, 'gun', T(-0.03, 0.03, -0.04) @ L_RAIL, .4, .3), (22, 'gun', L_REST, .4, .3),
         (98, 'gun', L_REST, .4, .3), (108, 'gun', T(0, 0.04, -0.03) @ L_TAP, .9, .8, .1), (112, 'gun', L_TAP, .9, .8, 0),
         (114, 'gun', T(0, -0.01, 0) @ L_TAP, .9, .8, 0), (118, 'gun', T(0, 0.03, -0.02) @ L_TAP, .8, .7),
         (142, 'gun', L_RAIL, .8, .6), (150, 'gun', L_RAIL, .8, .6)]
    pw = [(0, (1,)), (112, (1,)), (114, (3.2,)), (117, (0.6,)), (120, (1.8,)), (126, (1,))]
    return dict(n=150, gun=gun, L=L, fx=power(pw))

ANIMS = {'reload': reload, 'inspect': inspect}
POSES = {'reload': (0, 16, 26, 38, 54, 58), 'inspect': (40, 80, 114)}
