"""MAW 03 — first-person animation spec (exec'd by Kit/kit_fp.py).
reload : thumb the top lever, the barrels drop open, extractors flick both spent shells past the cheek, two fresh
         shells pressed in, barrels snapped shut with an upward wrist flick.
inspect: forge-scale side to the eye, crack the action to look into the glowing chambers, snap shut, roll to the rib."""
LENS = 30
BASE = Matrix.Translation((0.62, -0.13, -0.165)) @ Matrix.Rotation(D(10), 4, 'Z') @ Matrix.Rotation(D(-4), 4, 'Y')
GRIP = gp(8, 0, -12)
ACCENT = (1.0, 0.5, 0.25)
R_GRIP = pose((-0.152, -0.05, -0.092), (90, 18, 0)); R_CURL = (0.8, 0.7, 0.45)
HINGE = gp(-2.5, 0, -0.4)
L_FORE = pose((0.13, 0.042, -0.04), (180, 0, -35))                    # palm up under the forend, fingers over the far side
L_REST = pose((0.0, 0.35, -0.45), (-60, 20, 30))
L_SHELL = pose((-0.1, 0.018, 0.0), (180, -12, -10))                      # palm up under both shells, pushing them home (NewShells space)
T = lambda x, y, z: Matrix.Translation((x, y, z))
Z0 = ((0, 0, 0), (0, 0, 0))
PROPS = {'NewShells': dup('NewShells', gun['Shells'])}

def reload():
    gun = [(0, (0, 0, 0), (0, 0, 0)), (8, (0.0, 0.02, 0.04), (14, -4, 10)), (14, (0.0, 0.02, 0.035), (16, 2, 10)),
           (18, (-0.012, 0.02, 0.06), (18, -12, 12)), (22, (0.0, 0.02, 0.05), (16, -6, 10)),
           (34, (0.0, 0.04, 0.05), (34, -8, 22)), (44, (0.0, 0.04, 0.052), (36, -10, 24)), (52, (0.0, 0.04, 0.05), (34, -8, 22)),
           (58, (0.0, 0.02, 0.04), (14, 6, 10)), (61, (-0.008, 0.02, 0.07), (8, -16, 8)), (65, (0.0, 0.01, 0.05), (6, -6, 6)),
           (82, (0, 0, -0.004), (-2, 1, -1)), (95, (0, 0, 0.001), (0.5, 0, 0)), (110, (0, 0, 0), (0, 0, 0))]
    brl = [(0, *Z0), (9, *Z0), (16, (0, 0, 0), (0, 36, 0)), (19, (0, 0, 0), (0, 33, 0)), (57, (0, 0, 0), (0, 33, 0)),
           (61, *Z0), (62, (0, 0, 0), (0, -1, 0)), (64, *Z0)]
    latch = [(0, *Z0), (5, *Z0), (8, (0, 0, 0), (0, 0, 28)), (60, (0, 0, 0), (0, 0, 28)), (62, *Z0)]
    shells = [(0, *Z0), (16, *Z0), (18, (-0.07, 0, 0.02), (0, -20, 0)), (27, (-0.26, 0.1, 0.12), (60, -200, 30))]
    new = [(0, (-0.2, 0.3, -0.35), (0, 0, 0)), (30, (-0.2, 0.3, -0.35), (0, 0, 0)), (44, (-0.07, 0.006, 0.004), (0, 0, 0)),
           (49, *Z0)]
    L = [(0, 'gun', L_FORE, .8, .6), (9, 'Barrels', L_FORE, .8, .6), (22, 'Barrels', L_FORE, .8, .6),
         (30, 'NewShells', T(0, 0, -0.02) @ L_SHELL, .5, .5), (44, 'NewShells', L_SHELL, .55, .55), (49, 'NewShells', L_SHELL, .55, .55),
         (51, 'NewShells', T(-0.03, 0.02, 0) @ L_SHELL, .3, .3), (57, 'Barrels', L_FORE, .8, .6), (62, 'Barrels', L_FORE, .8, .6),
         (110, 'gun', L_FORE, .8, .6)]
    parts = {'Barrels': dict(pivot=HINGE, keys=brl), 'Latch': dict(pivot=gp(10, 0, 8.2), keys=latch),
             'Shells': dict(parent='Barrels', keys=shells, show=[(0, 26)])}
    props = {'NewShells': dict(space='Barrels', keys=new, show=[(30, 110)])}
    R = [(0, 'gun', R_GRIP, .8, .7, .45), (4, 'gun', R_GRIP, .8, .1, .45), (9, 'gun', R_GRIP, .8, .7, .45)]
    return dict(n=110, gun=gun, parts=parts, props=props, L=L, R=R)

def inspect():
    gun = [(0, (0, 0, 0), (0, 0, 0)), (26, (0.0, 0.06, 0.06), (-8, -6, 32)), (46, (0.0, 0.065, 0.062), (-10, -7, 34)),
           (60, (0.02, 0.05, 0.07), (6, -26, 42)), (82, (0.02, 0.05, 0.072), (8, -28, 44)),
           (86, (0.0, 0.05, 0.06), (4, -6, 34)), (89, (-0.006, 0.05, 0.075), (2, -18, 32)), (93, (0.0, 0.05, 0.065), (2, -10, 30)),
           (112, (0.0, 0.04, 0.05), (-52, -8, 20)), (128, (0.0, 0.04, 0.052), (-56, -8, 19)),
           (142, (0, 0, -0.004), (-2, 1, -1)), (150, (0, 0, 0), (0, 0, 0))]
    brl = [(0, *Z0), (55, *Z0), (62, (0, 0, 0), (0, 24, 0)), (85, (0, 0, 0), (0, 24, 0)), (89, *Z0)]
    latch = [(0, *Z0), (52, *Z0), (55, (0, 0, 0), (0, 0, 28)), (88, (0, 0, 0), (0, 0, 28)), (90, *Z0)]
    L = [(0, 'gun', L_FORE, .8, .6), (8, 'gun', T(-0.02, 0.04, -0.04) @ L_FORE, .4, .3), (22, 'gun', L_REST, .4, .3),
         (128, 'gun', L_REST, .4, .3), (142, 'gun', L_FORE, .8, .6), (150, 'gun', L_FORE, .8, .6)]
    parts = {'Barrels': dict(pivot=HINGE, keys=brl), 'Latch': dict(pivot=gp(10, 0, 8.2), keys=latch), 'Shells': dict(parent='Barrels', keys=[(0, *Z0)])}
    R = [(0, 'gun', R_GRIP, .8, .7, .45), (50, 'gun', R_GRIP, .8, .7, .45), (53, 'gun', R_GRIP, .8, .1, .45), (57, 'gun', R_GRIP, .8, .7, .45)]
    return dict(n=150, gun=gun, parts=parts, L=L, R=R, props={'NewShells': dict(space='gun', show=[])})

ANIMS = {'reload': reload, 'inspect': inspect}
POSES = {'reload': (0, 16, 22, 40, 47, 61), 'inspect': (36, 72, 120)}
