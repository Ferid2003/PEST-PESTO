"""HORNET 04 — first-person animation spec (exec'd by Kit/kit_fp.py).
reload : pull the side magazine out to the left and toss it, seat a fresh one, palm-slap, rack the left-side bolt.
inspect: show the hazard side, roll to the rail and ring sight, roll under to the venom canister and tap it."""
LENS = 30
FOLD = dict(pivot=gp(14.4, 4.2, 0), keys=[(0, (0, 0, 0), (0, 0, 180))])     # side-folding stock, folded
BASE = Matrix.Translation((0.56, -0.13, -0.15)) @ Matrix.Rotation(D(10), 4, 'Z') @ Matrix.Rotation(D(-3), 4, 'Y')
GRIP = gp(8, 0, -12)
ACCENT = (0.55, 1.0, 0.35)
R_GRIP = pose((-0.152, -0.05, -0.092), (90, 18, 0)); R_CURL = (0.8, 0.7, 0.45)
L_FORE = pose((0.098, 0.05, -0.072), (-90, 6, 0))                  # vertical foregrip, thumb up
L_REST = pose((0.05, 0.35, -0.45), (-60, 20, 30))                    # dropped out of view (gun space)
L_MAG = pose((-0.055, 0.155, 0.063), (0, 8, 0))                      # palm on top of the side mag, fingers over its front
L_SLAP = pose((0.05, 0.228, 0.03), (-90, 0, 0))                      # flat palm on the mag's end plate
L_BOLT = pose((-0.05, 0.078, 0.058), (-90, 10, 0))                   # pinch the bolt handle from the left
L_POKE = pose((0.21, 0.07, -0.06), (-60, -25, -10))                  # index out under the canister
T = lambda x, y, z: Matrix.Translation((x, y, z))

def reload():
    cant = ((0.0, 0.03, 0.05), (24, -8, 14))
    gun = [(0, (0, 0, 0), (0, 0, 0)), (9, *cant), (24, (0.0, 0.03, 0.055), (26, -8, 15)), (30, (0.0, 0.03, 0.05), (24, -8, 14)),
           (43, (0.0, 0.026, 0.044), (22, -7, 13)), (45, (0.004, 0.03, 0.052), (25, -8, 14)),
           (52, (0.0, 0.02, 0.05), (8, -6, 10)), (59, (0.008, 0.02, 0.05), (7, -7, 10)), (61, (-0.004, 0.02, 0.054), (6, -4, 9)),
           (64, (0.0, 0.02, 0.048), (7, -6, 10)), (82, (0, 0, -0.004), (-2, 1, -1)), (90, (0, 0, 0.001), (0.5, 0, 0)), (100, (0, 0, 0), (0, 0, 0))]
    mag = [(0, (0, 0, 0), (0, 0, 0)), (14, (0, 0, 0), (0, 0, 0)), (17, (0, 0.012, 0), (0, 0, 0)), (21, (0, 0.11, 0.01), (0, 0, 0)),
           (27, (-0.06, 0.26, -0.36), (40, 0, -25)), (28, (0.02, 0.3, -0.4), (-20, 0, 20), True), (36, (0, 0.12, 0.008), (0, 0, 3)),
           (40, (0, 0.03, 0), (0, 0, 0)), (43, (0, 0.0, 0), (0, 0, 0)), (44, (0, -0.002, 0), (0, 0, 0)), (46, (0, 0, 0), (0, 0, 0))]
    bolt = [(0, (0, 0, 0), (0, 0, 0)), (55, (0, 0, 0), (0, 0, 0)), (59, (-0.048, 0, 0), (0, 0, 0)), (60, (-0.048, 0, 0), (0, 0, 0)),
            (62, (0, 0, 0), (0, 0, 0))]
    L = [(0, 'gun', L_FORE, .8, .6), (6, 'gun', T(-0.02, 0.04, -0.03) @ L_FORE, .4, .3),
         (12, 'Mag', T(0, 0.01, 0.03) @ L_MAG, .3, .3), (15, 'Mag', L_MAG, .85, .6), (26, 'Mag', L_MAG, .85, .6),
         (36, 'Mag', L_MAG, .85, .6), (40, 'Mag', L_MAG, .85, .6), (41, 'Mag', T(0, 0.04, 0) @ L_SLAP, .05, .1),
         (43, 'Mag', L_SLAP, 0, .05), (46, 'Mag', T(0, 0.03, 0) @ L_SLAP, .2, .2),
         (52, 'Bolt', T(0, 0.02, 0.02) @ L_BOLT, .3, .3), (55, 'Bolt', L_BOLT, .9, .8), (59, 'Bolt', L_BOLT, .9, .8),
         (61, 'gun', T(-0.05, 0.03, 0.02) @ L_BOLT, .3, .2),
         (72, 'gun', T(-0.01, 0.03, -0.03) @ L_FORE, .4, .3), (78, 'gun', L_FORE, .8, .6), (100, 'gun', L_FORE, .8, .6)]
    return dict(n=100, gun=gun, parts={'Mag': dict(keys=mag), 'Bolt': dict(keys=bolt), 'Stock': FOLD}, L=L)

def inspect():
    gun = [(0, (0, 0, 0), (0, 0, 0)), (10, (0, 0, 0.01), (0, 0, 0)),
           (28, (0.0, 0.06, 0.06), (-8, -6, 32)), (48, (0.0, 0.065, 0.062), (-11, -7, 35)),          # hazard side to the eye
           (66, (0.0, 0.05, 0.05), (-55, -8, 22)), (84, (0.0, 0.05, 0.052), (-60, -8, 20)),          # roll: rail + ring sight
           (102, (0.0, 0.05, 0.07), (45, -14, 18)), (128, (0.0, 0.05, 0.072), (48, -14, 17)),        # roll under: canister
           (122, (0.0, 0.05, 0.072), (48, -14, 17)), (124, (0.0, 0.052, 0.074), (50, -13, 17)),
           (140, (0, 0, -0.004), (-2, 1, -1)), (150, (0, 0, 0), (0, 0, 0))]
    gun = sorted(gun, key=lambda k: k[0])
    L = [(0, 'gun', L_FORE, .8, .6), (8, 'gun', T(-0.02, 0.04, -0.04) @ L_FORE, .4, .3), (22, 'gun', L_REST, .4, .3),
         (100, 'gun', L_REST, .4, .3), (112, 'gun', T(0, 0.03, -0.04) @ L_POKE, .9, .8, .1), (118, 'gun', L_POKE, .9, .8, 0),
         (121, 'gun', T(0, 0, 0.008) @ L_POKE, .9, .8, 0), (124, 'gun', L_POKE, .9, .8, 0), (127, 'gun', T(0, 0, 0.008) @ L_POKE, .9, .8, 0),
         (130, 'gun', T(0, 0.03, -0.03) @ L_POKE, .7, .6), (142, 'gun', L_FORE, .8, .6), (150, 'gun', L_FORE, .8, .6)]
    return dict(n=150, gun=gun, L=L, parts={'Stock': FOLD})

ANIMS = {'reload': reload, 'inspect': inspect}
POSES = {'reload': (0, 15, 24, 36, 43, 57), 'inspect': (40, 75, 118)}
