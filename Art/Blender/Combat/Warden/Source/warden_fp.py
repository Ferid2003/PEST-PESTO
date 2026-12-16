"""WARDEN 02 — first-person animation spec (exec'd by Kit/kit_fp.py).
reload : cylinder swings out on the crane, muzzle up, ejector slap throws six cases, speedloader in, twist, cylinder
         flicked shut with a spin, hammer cocked.
inspect: halo muzzle to the eye, flick the cylinder open, let it spin, flick it shut, roll to the reliquary grip."""
LENS = 30
BASE = Matrix.Translation((0.47, -0.11, -0.11)) @ Matrix.Rotation(D(8), 4, 'Z') @ Matrix.Rotation(D(-2), 4, 'Y')
GRIP = gp(10, 0, -5)
ACCENT = (1.0, 0.7, 0.4)
R_GRIP = pose((-0.16, -0.034, -0.026), (90, 20, 0)); R_CURL = (0.85, 0.75, 0.3)
R_BODY = (-0.5, -0.4, -0.75)
L_REST = pose((-0.05, 0.3, -0.42), (-60, 20, 30))
CRANE = gp(0, -1.2, 0.2); CYL = gp(0.9, 0, 2.3)
L_CUP = pose((-0.075, 0.012, -0.024), (180, 0, 0))                    # palm up under the cylinder (Cylinder space)
L_ROD = pose((0.126, 0.0, 0.07), (0, 90, 0))                           # flat palm on the ejector-rod head
L_LOAD = pose((-0.062, 0.088, 0.045), (0, 10, -90))                     # from the left, pinching the speedloader knob (Loader space)
T = lambda x, y, z: Matrix.Translation((x, y, z))

am = amats
def carts(name, tip):
    bm = bmesh.new()
    for k in range(6):
        a = math.pi/2 + math.tau*k/6; y = -1.85*math.cos(a)/100; z = (2.3 + 1.85*math.sin(a))/100
        cyl(bm, (-0.02, y, z), (1, 0, 0), .0055, .04, 10, 0); cyl(bm, (-0.0405, y, z), (1, 0, 0), .0064, .002, 10, 0)
        if tip: cyl(bm, (0.006, y, z), (1, 0, 0), .0046, .013, 10, 1)
    return mesh_obj(name, bm, [am['brass'], am['buckle']])
bm = bmesh.new(); cyl(bm, (-0.047, 0, 0.023), (1, 0, 0), .024, .01, 18, 0); cyl(bm, (-0.059, 0, 0.023), (1, 0, 0), .008, .014, 12, 1)
PROPS = {'Casings': carts('Casings', False), 'Rounds': carts('Rounds', True), 'Loader': mesh_obj('Loader', bm, [am['dark'], am['brass']])}
Z0 = ((0, 0, 0), (0, 0, 0))

def reload():
    gun = [(0, (0, 0, 0), (0, 0, 0)), (8, (0.0, 0.02, 0.04), (18, -10, 14)), (16, (0.0, 0.03, 0.045), (24, -14, 16)),
           (20, (0.0, 0.03, 0.03), (12, -36, 14)), (23, (-0.01, 0.03, 0.026), (10, -40, 14)), (26, (0.0, 0.03, 0.03), (12, -34, 14)),
           (34, (0.0, 0.04, 0.05), (34, 10, 22)), (46, (0.0, 0.04, 0.05), (36, 12, 22)), (56, (0.0, 0.04, 0.05), (34, 10, 22)),
           (62, (0.0, 0.03, 0.05), (36, 6, 18)), (64, (0.0, 0.02, 0.055), (-14, 2, 10)), (68, (0.0, 0.02, 0.05), (-6, 0, 8)),
           (74, (0.0, 0.0, 0.03), (-2, -3, 4)), (90, (0, 0, -0.003), (0, 1, -1)), (110, (0, 0, 0), (0, 0, 0))]
    crane = [(0, *Z0), (11, *Z0), (16, (0, 0, 0), (-88, 0, 0)), (17, (0, 0, 0), (-84, 0, 0)), (60, (0, 0, 0), (-84, 0, 0)),
             (64, *Z0)]
    spin = [(0, *Z0), (64, *Z0), (70, (0, 0, 0), (-120, 0, 0)), (110, (0, 0, 0), (-120, 0, 0))]
    eject = [(0, *Z0), (21, *Z0), (24, (-0.05, 0, 0), (0, 0, 0)), (31, (-0.16, 0.02, -0.22), (40, 80, 20))]
    load = [(0, (-0.3, 0.3, -0.4), (0, 0, 0)), (34, (-0.3, 0.3, -0.4), (0, 0, 0)), (41, (-0.06, 0.005, 0.002), (0, 0, 0)),
            (45, *Z0), (49, (0, 0, 0), (25, 0, 0))]
    loader = load + [(52, (-0.03, 0.01, 0), (25, 0, 0)), (58, (-0.2, 0.2, -0.3), (25, 30, 0))]
    hammer = [(0, *Z0), (70, *Z0), (74, (0, 0, 0), (0, -32, 0)), (110, (0, 0, 0), (0, -32, 0))]
    L = [(0, 'gun', L_REST, .4, .3), (6, 'gun', L_REST, .4, .3), (11, 'Cylinder', T(-0.02, 0.02, -0.03) @ L_CUP, .5, .5),
         (13, 'Cylinder', L_CUP, .6, .7), (17, 'Cylinder', L_CUP, .6, .7), (20, 'Cylinder', T(0.01, 0, 0) @ L_CUP, .6, .2),
         (22, 'Cylinder', T(-0.004, 0, 0) @ L_CUP, .6, .05), (24, 'Cylinder', L_CUP, .6, .5),
         (30, 'gun', L_REST, .5, .4), (34, 'Loader', T(0, 0, -0.02) @ L_LOAD, .75, .6), (49, 'Loader', L_LOAD, .75, .6),
         (52, 'Loader', L_LOAD, .75, .6), (57, 'Cylinder', T(0.0, 0.04, 0.0) @ L_CUP, .3, .3), (60, 'Cylinder', L_CUP, .5, .6),
         (63, 'gun', T(0, 0.04, -0.02) @ L_CUP, .3, .3), (76, 'gun', L_REST, .4, .3), (110, 'gun', L_REST, .4, .3)]
    parts = {'Crane': dict(pivot=CRANE, keys=crane), 'Cylinder': dict(pivot=CYL, parent='Crane', keys=spin),
             'Hammer': dict(pivot=gp(10.5, 0, 3.6), keys=hammer)}
    props = {'Casings': dict(space='Cylinder', keys=eject, show=[(0, 30)]),
             'Rounds': dict(space='Cylinder', keys=load, show=[(34, 110)]),
             'Loader': dict(space='Cylinder', keys=loader, show=[(34, 57)])}
    R = [(0, 'gun', R_GRIP, .85, .75, .3), (68, 'gun', R_GRIP, .85, .75, .3), (71, 'gun', R_GRIP, .85, .2, .3),
         (75, 'gun', R_GRIP, .85, .75, .3)]
    return dict(n=110, gun=gun, parts=parts, props=props, L=L, R=R)

def inspect():
    gun = [(0, (0, 0, 0), (0, 0, 0)), (24, (0.0, 0.05, 0.05), (-10, -6, 40)), (40, (0.0, 0.052, 0.052), (-12, -7, 42)),
           (44, (0.0, 0.04, 0.05), (-34, -12, 40)), (48, (0.0, 0.05, 0.06), (10, -18, 50)), (80, (0.0, 0.055, 0.062), (14, -20, 52)),
           (86, (0.0, 0.05, 0.06), (18, -18, 50)), (89, (0.0, 0.05, 0.058), (-20, -14, 44)), (94, (0.0, 0.05, 0.06), (-10, -12, 44)),
           (112, (0.0, 0.03, 0.05), (-72, -8, 24)), (128, (0.0, 0.03, 0.05), (-76, -8, 22)),
           (142, (0, 0, -0.003), (2, 1, -1)), (150, (0, 0, 0), (0, 0, 0))]
    crane = [(0, *Z0), (43, *Z0), (47, (0, 0, 0), (-90, 0, 0)), (48, (0, 0, 0), (-84, 0, 0)), (87, (0, 0, 0), (-84, 0, 0)),
             (90, *Z0)]
    spin = [(0, *Z0), (47, *Z0), (52, (0, 0, 0), (-300, 0, 0)), (66, (0, 0, 0), (-900, 0, 0)), (84, (0, 0, 0), (-1080, 0, 0)),
            (150, (0, 0, 0), (-1080, 0, 0))]
    parts = {'Crane': dict(pivot=CRANE, keys=crane), 'Cylinder': dict(pivot=CYL, parent='Crane', keys=spin)}
    props = {'Rounds': dict(space='Cylinder', keys=[(0, *Z0)])}
    return dict(n=150, gun=gun, parts=parts, props=props, L=[(0, 'gun', L_REST, .4, .3)])

ANIMS = {'reload': reload, 'inspect': inspect}
POSES = {'reload': (0, 13, 22, 40, 47, 60, 75), 'inspect': (30, 60, 120)}
