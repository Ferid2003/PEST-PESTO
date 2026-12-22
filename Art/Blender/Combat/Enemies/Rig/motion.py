"""How the monsters move. Every clip is a function of time that returns body, bone and foot targets for solve.Rig.

Walk and run cycles are built from footfalls: while a foot is down it travels back at exactly the speed the monster
moves, so nothing slides when the game plays the clip at speed / SPEED. Attack lengths match `actData` in
Unreal/Source/PestPesto/Private/Combat/TacticsBrain.cpp (wind-up, hit, recovery); keep the two in step.
"""
import numpy as np

TAU = 2*np.pi
sin, cos = (lambda a: np.sin(TAU*a)), (lambda a: np.cos(TAU*a))


def smooth(u):
    u = np.clip(u, 0, 1); return u*u*(3 - 2*u)


EASE = {"s": smooth, "in": lambda u: np.clip(u, 0, 1)**2.4, "out": lambda u: 1 - (1 - np.clip(u, 0, 1))**2.4, "lin": lambda u: np.clip(u, 0, 1)}


def track(keys, t):
    """keys: [(time, value, ease into this key)]. Values may be numbers or tuples."""
    ks = [(k[0], np.asarray(k[1], float), k[2] if len(k) > 2 else "s") for k in keys]
    if t <= ks[0][0]:
        return ks[0][1]
    for (t0, a, _), (t1, b, e) in zip(ks, ks[1:]):
        if t <= t1:
            return a + (b - a)*EASE[e]((t - t0)/max(t1 - t0, 1e-6))
    return ks[-1][1]


def footfall(p, duty, stride, lift, roll, reach=0.0):
    """One foot at phase p of its cycle, 0 = touch-down. Returns forward offset, height, pitch, on the ground?"""
    p = p % 1.0
    if p < duty:
        q = p/duty; return stride*(0.5 - q) + reach, 0.0, roll*smooth((q - 0.55)/0.45), True
    u = (p - duty)/(1 - duty); m = -stride*(1 - duty)/duty                                 # leaves and lands at ground speed
    x = (2*u**3 - 3*u**2 + 1)*-stride/2 + (u**3 - 2*u**2 + u)*m + (3*u**2 - 2*u**3)*stride/2 + (u**3 - u**2)*m
    z = lift*np.sin(np.pi*u**0.85)**1.2
    pitch = track([(0, roll), (0.3, roll*1.25), (0.8, -roll*0.45), (1, 0)], u); return x + reach, z, pitch, False


class Gait:
    def __init__(self, T, speed, duty, legs, lift, roll):
        """legs: leg -> phase of its touch-down. speed in m/s. lift and roll: number or leg -> number."""
        self.T, self.speed, self.duty, self.legs, self.lift, self.roll = T, speed, duty, legs, lift, roll

    def feet(self, c, home):
        out = {}
        for k, ph in self.legs.items():
            get = lambda v: v[k] if isinstance(v, dict) else v
            d = get(self.duty); x, z, pitch, down = footfall(c - ph, d, self.speed*d*self.T, get(self.lift), get(self.roll))
            h = np.array(home[k], float); out[k] = dict(at=h + (x, 0, z), pitch=pitch, toe=-pitch if down else -pitch*0.3)
        return out


def home(rig, squeeze=1.0, dx=None):
    """Even stance: left and right feet level, from the average of the bind pose."""
    out = {}
    for k, L in rig.legs.items():
        o = rig.legs[k[:-1] + ("r" if k[-1] == "l" else "l")]["rest"][3]; e = L["rest"][3]
        out[k] = np.array([(e[0] + o[0])/2 + (dx or {}).get(k[:-2], 0), np.sign(e[1])*(abs(e[1]) + abs(o[1]))/2*squeeze, min(e[2], o[2]) if "hand" not in L["chain"][2] else (e[2] + o[2])/2])
    return out


def still(h, **over):
    return {k: dict(at=over[k][0] + h[k], pitch=over[k][1] if len(over[k]) > 1 else 0, toe=over[k][2] if len(over[k]) > 2 else 0) if k in over else dict(at=h[k]) for k in h}


def whip(names, a, c, lag=0.13, up=0.0, amp2=0.0):
    """A wave running down a tail."""
    return {n: (up + amp2*sin(2*c - i*lag), a*(0.6 + 0.35*i)*sin(c - i*lag), 0) for i, n in enumerate(names)}


class Clip:
    """Keyed action over an even stance. body: [(t, (x, y, z, pitch, yaw, roll))], bones: name -> [(t, (pitch, yaw, roll))],
    feet: leg -> [(t, (x, y, z, pitch, toe))]. Times in seconds."""

    def __init__(self, length, home, body=(), bones=None, feet=None, base=None, hold=False):
        self.T, self.home, self.body, self.bones, self.feet_, self.base, self.hold = length, home, body, bones or {}, feet or {}, base or (lambda t: {}), hold

    def __call__(self, t):
        b = track(self.body, t) if len(self.body) else np.zeros(6); fk = dict(self.base(t))
        for n, ks in self.bones.items():
            v = track(ks, t); fk[n] = tuple(v + np.asarray(fk.get(n, (0, 0, 0)), float))
        feet = {}
        for k, h in self.home.items():
            v = track(self.feet_[k], t) if k in self.feet_ else np.zeros(5); feet[k] = dict(at=h + v[:3], pitch=v[3], toe=v[4])
        return dict(body=(b[:3], b[3:]), fk=fk, feet=feet)


def ready(keys, T):
    """Start and end a bone at rest."""
    return [(0, (0, 0, 0)), *keys, (T, (0, 0, 0))]


# ---------------------------------------------------------------------------------------------------------------------
def gnawling(rig, x):
    H = home(rig); tail = x["tail"]; hips = {k: H[k] for k in H}; clips = {}

    def idle(t):
        c = t/2.4; b = sin(c); tw = np.exp(-((c % 1 - .62)/.035)**2)                        # breath, and one nervous twitch
        fk = dict(spine_01=(-3 + 1.6*b, 0, 0), spine_02=(4 - 2.2*b, 3*sin(c + .1), 0), neck=(-6 + 3*sin(c + .2), 7*sin(c), 0), head=(6 - 3*sin(c + .2), 9*sin(c + .08) + 14*tw, 9*tw), jaw_l=(3 + 3*sin(2*c), 4 + 4*tw, 0), jaw_r=(3 + 3*sin(2*c), -4 - 4*tw, 0)); fk |= whip(tail, 7, c)
        return dict(body=((0, .006*sin(c), -.020 + .006*b), (1.0*b, 0, 0)), fk=fk, feet=still(H))
    clips["Idle"] = (2.4, idle, True)

    W = Gait(0.52, 2.2, .60, dict(hind_l=0.0, fore_l=.25, hind_r=.5, fore_r=.75), .075, dict(hind_l=32, hind_r=32, fore_l=38, fore_r=38))

    def walk(t):
        c = t/W.T; fk = dict(spine_01=(1.5*sin(2*c), 7*sin(c), 3*sin(c)), spine_02=(-1.5*sin(2*c), -8*sin(c + .05), -4*sin(c)), neck=(-5 + 3*sin(2*c + .2), 6*sin(c + .1), 0), head=(6 - 3*sin(2*c + .1), 1*sin(c), 4*sin(c)), jaw_l=(4, 3 + 2*sin(2*c), 0), jaw_r=(4, -3 - 2*sin(2*c), 0)); fk |= whip(tail, 11, c)
        return dict(body=((0, .010*sin(c + .1), -.030 + .010*cos(2*c + .1)), (0, -5*sin(c), 4*sin(c + .2))), fk=fk, feet=W.feet(c, H))
    clips["Walk"] = (W.T, walk, True)

    # A bounding gallop: hind pair, reach, fore pair, gather. The back folds and opens like a spring.
    R = Gait(0.36, 6.2, .24, dict(hind_l=0.0, hind_r=.09, fore_r=.42, fore_l=.53), dict(hind_l=.11, hind_r=.11, fore_l=.14, fore_r=.14), dict(hind_l=48, hind_r=48, fore_l=62, fore_r=62))
    HR = {k: h + (np.array([.10, 0, 0]) if "hind" in k else np.array([.02, 0, 0])) for k, h in home(rig, .72).items()}

    def run(t):
        c = t/R.T; f = cos(c - .02)                                                          # +1 folded with the hind feet far forward, -1 stretched
        fk = dict(spine_01=(13*f, 0, 0), spine_02=(12*f, 4*sin(c), 0), neck=(-12 - 12*f, 0, 0), head=(6 - 9*f, 0, 3*sin(c)), jaw_l=(10 - 6*f, 9, 0), jaw_r=(10 - 6*f, -9, 0)); fk |= {n: (8*sin(c - .15 - .13*i)*(1 + .4*i) - 6, 4*sin(c - .1*i), 0) for i, n in enumerate(tail)}
        return dict(body=((0, 0, -.005 + .045*sin(c - .10) - .02*cos(2*c)), (-11*f + 7*sin(c + .02), 0, 3*sin(c + .2))), fk=fk, feet=R.feet(c, HR))
    clips["Run"] = (R.T, run, True)

    base = lambda t: whip(tail, 5, t/1.2)
    low = (-.06, 0, -.085, -3, 0, 0)
    clips["Bite"] = (.85, Clip(.85, H, [(0, (0,)*6), (.22, (-.085, 0, -.06, -2, 0, 0), "out"), (.32, (.17, 0, -.01, 4, 0, 0), "in"), (.42, (.15, 0, -.03, 6, 0, 6)), (.85, (0,)*6)],
        dict(neck=ready([(.22, (-22, 0, 0)), (.32, (16, 0, 0), "in"), (.42, (10, 10, 0)), (.52, (8, -12, 0))], .85), head=ready([(.22, (-20, 0, 0)), (.32, (10, 0, 0), "in"), (.42, (6, 0, 16)), (.52, (4, 0, -14))], .85), spine_02=ready([(.22, (9, 0, 0)), (.32, (-7, 0, 0), "in")], .85),
             jaw_l=ready([(.20, (30, 26, 0)), (.30, (34, 28, 0)), (.35, (-4, -5, 0), "in"), (.6, (0, 0, 0))], .85), jaw_r=ready([(.20, (30, -26, 0)), (.30, (34, -28, 0)), (.35, (-4, 5, 0), "in"), (.6, (0, 0, 0))], .85)),
        dict(fore_l=[(0, (0,)*5), (.18, (0,)*5), (.26, (.09, 0, .08, 30, 0)), (.33, (.16, 0, 0, 0, 0)), (.6, (.16, 0, 0, 0, 0)), (.72, (.07, 0, .05, 20, 0)), (.85, (0,)*5)]), base), False)
    air = lambda a: (0, 0, .06, a, 0, 0)
    clips["Leap"] = (1.52, Clip(1.52, H, [(0, (0,)*6), (.30, (-.10, 0, -.13, -4, 0, 0), "out"), (.40, (-.11, 0, -.135, -8, 0, 0)), (.50, (.04, 0, .05, -20, 0, 0), "in"), (.72, air(-6)), (.95, (.02, 0, .02, 16, 0, 0)), (1.04, (.03, 0, -.13, 6, 0, 0), "out"), (1.22, (0, 0, -.05, 2, 0, 0)), (1.52, (0,)*6)],
        dict(neck=ready([(.35, (-16, 0, 0)), (.55, (-10, 0, 0)), (.95, (-18, 0, 0)), (1.05, (12, 0, 0), "in")], 1.52), head=ready([(.35, (-4, 0, 0)), (.55, (-6, 0, 0)), (.95, (-14, 0, 0)), (1.05, (10, 0, 0), "in")], 1.52), spine_01=ready([(.35, (12, 0, 0)), (.55, (-12, 0, 0), "in"), (.95, (6, 0, 0)), (1.05, (8, 0, 0))], 1.52), spine_02=ready([(.35, (8, 0, 0)), (.55, (-12, 0, 0), "in"), (.95, (4, 0, 0))], 1.52),
             jaw_l=ready([(.35, (14, 12, 0)), (.6, (32, 28, 0)), (.95, (34, 30, 0)), (1.03, (-4, -4, 0), "in")], 1.52), jaw_r=ready([(.35, (14, -12, 0)), (.6, (32, -28, 0)), (.95, (34, -30, 0)), (1.03, (-4, 4, 0), "in")], 1.52)),
        dict(hind_l=[(0, (0,)*5), (.28, (.05, 0, 0, 0, 0)), (.42, (.05, 0, 0, 25, -25)), (.52, (-.20, 0, .10, 70, 0), "in"), (.75, (-.16, 0, .16, 60, 0)), (.95, (.10, 0, .06, 0, 0)), (1.05, (.06, 0, 0, 0, 0)), (1.3, (.02, 0, .02, 10, 0)), (1.52, (0,)*5)],
             hind_r=[(0, (0,)*5), (.28, (.02, 0, 0, 0, 0)), (.42, (.02, 0, 0, 25, -25)), (.52, (-.22, 0, .08, 70, 0), "in"), (.75, (-.20, 0, .13, 60, 0)), (.95, (.06, 0, .06, 0, 0)), (1.05, (.03, 0, 0, 0, 0)), (1.52, (0,)*5)],
             fore_l=[(0, (0,)*5), (.36, (0, 0, 0, 0, 0)), (.48, (.10, 0, .20, 10, 0)), (.75, (.20, -.02, .22, -30, 0)), (.93, (.16, 0, .10, -10, 0)), (1.0, (.10, 0, 0, 0, 0)), (1.3, (.05, 0, .03, 15, 0)), (1.52, (0,)*5)],
             fore_r=[(0, (0,)*5), (.36, (0, 0, 0, 0, 0)), (.48, (.12, 0, .16, 10, 0)), (.75, (.23, .02, .19, -30, 0)), (.93, (.18, 0, .08, -10, 0)), (.99, (.12, 0, 0, 0, 0)), (1.4, (.06, 0, .03, 15, 0)), (1.52, (0,)*5)]), base), False)

    def climb(t):                                                                             # hauling itself up a wall, one loop
        c = t/.30; f = sin(c); feet = {}
        for k, h in H.items():
            ph = c + (0 if k in ("fore_l", "hind_r") else .5); feet[k] = dict(at=h + (.10*cos(ph) + (.08 if "fore" in k else .06), 0, .05*max(0, sin(ph))), pitch=20*max(0, sin(ph)))
        fk = dict(spine_01=(0, 10*f, 0), spine_02=(-4, -12*f, 0), neck=(-14, 8*f, 0), head=(-8, 0, 0)); fk |= whip(tail, 12, c)
        return dict(body=((0, 0, -.06), (0, -6*f, 5*f)), fk=fk, feet=feet)
    clips["Climb"] = (.30, climb, True)
    clips["Stagger"] = (.70, Clip(.70, H, [(0, (0,)*6), (.09, (-.10, .04, .02, -13, 9, -13), "out"), (.28, (-.12, .05, -.09, 3, 6, -8)), (.70, (0,)*6)],
        dict(neck=ready([(.10, (-26, 18, 0), "out"), (.28, (16, -8, 0))], .7), head=ready([(.12, (-20, 14, 18), "out"), (.30, (10, -8, -8))], .7), spine_02=ready([(.10, (-10, 10, 0), "out")], .7), jaw_l=ready([(.1, (30, 24, 0), "out")], .7), jaw_r=ready([(.1, (30, -24, 0), "out")], .7)),
        dict(fore_l=[(0, (0,)*5), (.12, (-.04, .02, .11, 30, 0)), (.26, (-.10, .05, 0, 0, 0)), (.5, (-.05, .02, .04, 15, 0)), (.7, (0,)*5)], hind_r=[(0, (0,)*5), (.10, (0,)*5), (.18, (-.06, -.02, .06, 20, 0)), (.28, (-.10, -.04, 0, 0, 0)), (.6, (0,)*5)]), base), False)
    clips["Death"] = (1.0, Clip(1.0, H, [(0, (0,)*6), (.12, (-.12, .02, .05, -22, 8, -18), "out"), (.45, (-.18, .10, -.27, 0, 14, -72), "in"), (.56, (-.18, .10, -.245, 0, 14, -78)), (.68, (-.18, .10, -.27, 0, 14, -80)), (1.0, (-.18, .10, -.275, 0, 14, -80))],
        dict(neck=[(0, (0, 0, 0)), (.12, (-30, 20, 0), "out"), (.46, (10, 22, 0)), (1, (4, 26, 0))], head=[(0, (0, 0, 0)), (.12, (-24, 10, 0), "out"), (.5, (12, 8, 0)), (1, (8, 12, 0))], spine_02=[(0, (0, 0, 0)), (.5, (8, 12, 0)), (1, (10, 14, 0))], jaw_l=[(0, (0, 0, 0)), (.12, (34, 26, 0)), (1, (22, 20, 0))], jaw_r=[(0, (0, 0, 0)), (.12, (34, -26, 0)), (1, (16, -12, 0))],
             **{n: [(0, (0, 0, 0)), (.5, (-10, 10, 0)), (1, (-14, 6, 0))] for n in tail}),
        dict(fore_l=[(0, (0,)*5), (.2, (.04, .02, .14, 40, 0)), (.5, (.02, .16, .06, 60, 0)), (.62, (.06, .14, .10, 60, 0)), (1, (.0, .16, .05, 70, 0))], fore_r=[(0, (0,)*5), (.3, (.06, .16, .02, 30, 0)), (.5, (.08, .30, .02, 40, 0)), (1, (.05, .30, 0, 50, 0))],
             hind_l=[(0, (0,)*5), (.25, (-.04, .04, .10, 40, 0)), (.5, (-.06, .20, .10, 50, 0)), (.64, (-.10, .18, .13, 60, 0)), (1, (-.08, .20, .08, 60, 0))], hind_r=[(0, (0,)*5), (.3, (0, .14, .02, 20, 0)), (.5, (.04, .30, .02, 30, 0)), (1, (.02, .30, 0, 40, 0))]), base), False)
    return clips


# ---------------------------------------------------------------------------------------------------------------------
def husk(rig, x):
    H = home(rig, .92); clips = {}; Z = (0, 0, 0)
    hang = dict(spine_01=(-4, 7, 0), spine_02=(-4, 6, 0), arm_r=(-4, 0, 0), fore_r=(34, 0, 0), hand_r=(46, 0, 0))                              # squares the twisted bind pose, lets the cleaver hang low

    def add(fk, extra=hang):
        out = dict(extra)
        for k, v in fk.items():
            out[k] = tuple(np.add(out.get(k, Z), v))
        return out

    def idle(t):
        c = t/3.2; b = sin(c); g = np.exp(-((c % 1 - .7)/.05)**2)
        return dict(body=((0, .012*sin(c + .1), -.035 + .008*b), (2, 1.5*sin(c), 1.2*sin(c + .1))), feet=still(H, leg_l=(np.array([.10, 0, 0]),), leg_r=(np.array([-.12, 0, 0]),)),
                    fk=add(dict(spine_01=(1.5*b, 0, 0), spine_02=(-2.0*b, 0, 0), spine_03=(-2.5*b, 2*sin(c + .1), 0), neck=(4 + 2*sin(c + .15), 5*sin(c + .2), 0), head=(-2 - 2*sin(c + .15), 7*sin(c + .25), 7*g), jaw=(6 + 4*sin(c + .1), 0, 0), clavicle_l=(0, 0, 2.5*b), clavicle_r=(0, 0, -2.5*b),
                                arm_l=(4*sin(c + .15), 0, 2*b), fore_l=(-5 + 4*sin(c + .25), 0, 0), hand_l=(4*sin(c + .3), 0, 0), fingers_l=(-10 + 12*sin(c + .35) - 22*g, 0, 0), arm_r=(3*sin(c + .2), 0, -2*b), fore_r=(3*sin(c + .3), 0, 0), hand_r=(4*sin(c + .35), 0, 0), apron_f=(3*sin(c + .2), 0, 0), apron_b=(3*sin(c + .25), 0, 0))))
    clips["Idle"] = (3.2, idle, True)

    def stride(G, lean, bob, twist, sway, armswing, headup, drag=0.0, lead=.0):
        def f(t):
            c = t/G.T; s, s1 = sin(c + lead), sin(c + lead - .06)                              # s = +1 when the left foot is forward
            s = cos(c - .02); s1 = cos(c - .09); st = cos(2*c - .16)                            # st: lowest just after each touch-down
            fk = add(dict(spine_01=(lean*.3 + 1.5*st, twist*.5*s1, -sway*.7*sin(c)), spine_02=(lean*.3, twist*.6*s1, -sway*.5*sin(c)), spine_03=(lean*.2 - 2*st, twist*.7*s1, 0), neck=(headup*.5 + 2*cos(2*c - .3), -twist*.8*s1, 0), head=(headup*.5 + 2*cos(2*c - .38), -twist*.7*s1, 3*sin(c)), jaw=(9 + 5*cos(2*c - .3), 0, 0),
                          clavicle_l=(0, 6*s, 3*st), clavicle_r=(0, 6*s, -3*st), arm_l=(armswing*s1, 0, 3), fore_l=(-10 + armswing*.55*cos(c - .16), 0, 0), hand_l=(armswing*.4*cos(c - .24), 0, 0), fingers_l=(-14, 0, 0),
                          arm_r=(-armswing*.75*s1 + drag, 0, -2), fore_r=(-armswing*.35*cos(c - .16) + drag*.6, 0, 0), hand_r=(-armswing*.3*cos(c - .26), 0, 0), apron_f=(-10*abs(s) + 6*cos(2*c - .3), 0, 6*sin(c - .1)), apron_b=(12 + 8*cos(2*c - .35), 0, 5*sin(c - .1))))
            return dict(body=((0, -sway*.0085*sin(c + .04), -bob*1.6 - bob*st), (lean*.35, -twist*.7*s, sway*sin(c + .02))), fk=fk, feet=G.feet(c, H))
        return f
    W = Gait(1.00, 1.5, .62, dict(leg_l=0.0, leg_r=.5), .13, 46); clips["Walk"] = (W.T, stride(W, 5, .024, 8, 4, 14, 6), True)
    R = Gait(.62, 3.0, .43, dict(leg_l=0.0, leg_r=.5), .22, 62); clips["Run"] = (R.T, stride(R, 17, .034, 12, 4, 26, -4, 8), True)
    C = Gait(.38, 10.5, .22, dict(leg_l=0.0, leg_r=.5), .30, 70)

    def charge(t):                                                                              # head down, horns first, cleaver trailing
        c = t/C.T; s = cos(c - .02); st = cos(2*c - .16)
        fk = add(dict(spine_01=(18, 9*s, 0), spine_02=(14, 8*s, 0), spine_03=(10 - 2*st, 6*s, 0), neck=(-10 + 2*st, -8*s, 0), head=(-14, -6*s, 0), jaw=(18, 0, 0), arm_l=(20 + 40*s, 0, 6), fore_l=(-50, 0, 0), fingers_l=(-30, 0, 0), arm_r=(38 + 8*s, 0, -10), fore_r=(24, 0, 0), hand_r=(10*st, 0, 0), apron_f=(30 + 10*st, 0, 0), apron_b=(45 + 10*st, 0, 0)))
        return dict(body=((0, 0, -.12 - .035*st), (14, -10*s, 3*sin(c))), fk=fk, feet=C.feet(c, H))
    clips["Charge"] = (C.T, charge, True)

    base = lambda t: dict(hang); wide = dict(leg_l=(.12, 0, 0, 0, 0), leg_r=(-.14, 0, 0, 0, 0)); K = lambda *k: list(k)
    feet = lambda T, l=(), r=(): dict(leg_l=[(0, wide["leg_l"]), *l, (T, wide["leg_l"])], leg_r=[(0, wide["leg_r"]), *r, (T, wide["leg_r"])])
    T = 1.0
    clips["ChargeWindup"] = (.80, Clip(.80, H, [(0, (0,)*6), (.45, (-.18, 0, -.16, 10, -8, 0), "out"), (.68, (-.22, 0, -.19, 14, -8, 0)), (.80, (.06, 0, -.13, 14, 0, 0), "in")],
        dict(spine_01=[(0, Z), (.4, (12, -6, 0)), (.8, (16, 0, 0))], spine_02=[(0, Z), (.4, (12, -6, 0)), (.8, (14, 0, 0))], neck=[(0, Z), (.22, (-26, 0, 0), "out"), (.5, (6, 0, 0)), (.8, (-10, 0, 0))], head=[(0, Z), (.22, (-18, 0, 0), "out"), (.34, (-14, 0, 14)), (.46, (4, 0, -12)), (.8, (-14, 0, 0))], jaw=[(0, Z), (.2, (30, 0, 0), "out"), (.45, (10, 0, 0)), (.8, (18, 0, 0))],
             arm_l=[(0, Z), (.45, (44, 0, 14)), (.8, (50, 0, 6), "in")], fore_l=[(0, Z), (.8, (-46, 0, 0))], arm_r=[(0, Z), (.45, (30, 0, -10)), (.8, (38, 0, -10))], fore_r=[(0, Z), (.8, (24, 0, 0))], apron_f=[(0, Z), (.6, (-10, 0, 0)), (.8, (26, 0, 0))], apron_b=[(0, Z), (.8, (40, 0, 0))]),
        dict(leg_l=[(0, wide["leg_l"]), (.8, wide["leg_l"])], leg_r=[(0, wide["leg_r"]), (.14, (-.14, 0, 0, 0, 0)), (.24, (.02, 0, .16, 30, 0)), (.32, (-.20, 0, .02, 40, 0), "in"), (.42, (-.30, 0, 0, 0, 0)), (.5, (-.10, 0, .13, 30, 0)), (.60, (-.32, 0, 0, 10, -10), "in"), (.8, (-.32, 0, 0, 35, -35))]), base), False)
    clips["Cleave"] = (1.40, Clip(1.40, H, [(0, (0,)*6), (.42, (-.12, 0, -.03, -8, -26, 3), "out"), (.52, (-.13, 0, -.03, -9, -28, 3)), (.62, (.22, 0, -.17, 16, 24, -4), "in"), (.80, (.22, 0, -.19, 18, 28, -4)), (1.40, (0,)*6)],
        dict(spine_01=ready([(.45, (-6, -12, 0)), (.62, (14, 14, 0), "in"), (.8, (16, 16, 0))], 1.4), spine_02=ready([(.45, (-10, -12, 0)), (.62, (14, 14, 0), "in"), (.8, (16, 16, 0))], 1.4), spine_03=ready([(.45, (-10, -8, 0)), (.63, (10, 10, 0), "in"), (.8, (12, 10, 0))], 1.4), neck=ready([(.45, (4, 26, 0)), (.62, (-16, -20, 0), "in"), (.8, (-18, -22, 0))], 1.4), head=ready([(.45, (6, 18, 0)), (.62, (-14, -14, 0), "in"), (.8, (-12, -16, 0))], 1.4), jaw=ready([(.4, (10, 0, 0)), (.6, (34, 0, 0)), (.8, (20, 0, 0))], 1.4),
             clavicle_r=ready([(.45, (0, 0, 22)), (.62, (0, 10, -14), "in")], 1.4), arm_r=ready([(.42, (-118, 0, -18), "out"), (.52, (-126, 0, -18)), (.63, (-46, 24, 6), "in"), (.80, (-22, 30, 10))], 1.4), fore_r=ready([(.42, (-60, 0, 0), "out"), (.52, (-66, 0, 0)), (.63, (6, 0, 0), "in"), (.80, (10, 0, 0))], 1.4), hand_r=ready([(.50, (-24, 0, 0)), (.64, (26, 0, 0), "in"), (.8, (30, 0, 0))], 1.4),
             arm_l=ready([(.45, (-30, 0, 20)), (.62, (44, 0, 24), "in"), (.8, (48, 0, 22))], 1.4), fore_l=ready([(.45, (-30, 0, 0)), (.62, (-10, 0, 0))], 1.4), fingers_l=ready([(.5, (-36, 0, 0))], 1.4), apron_f=ready([(.5, (12, 0, 0)), (.7, (-26, 0, 0)), (.9, (10, 0, 0))], 1.4)),
        feet(1.4, r=K((.42, (-.14, 0, 0, 0, 0)), (.52, (.06, 0, .14, 30, 0), "in"), (.60, (.34, 0, 0, 0, 0)), (.95, (.34, 0, 0, 0, 0)), (1.12, (.08, 0, .10, 25, 0)), (1.26, (-.14, 0, 0, 0, 0))), l=K((.50, (.12, 0, 0, 0, 0)), (.62, (.12, 0, 0, 34, -34)), (.95, (.12, 0, 0, 34, -34)), (1.2, (.12, 0, 0, 0, 0)))), base), False)
    up_ = lambda s: ready([(.55, (-150, 0, s*16), "out"), (.68, (-160, 0, s*14)), (.77, (-48, 0, s*4), "in"), (1.0, (-40, 0, s*4))], 1.75)
    clips["Slam"] = (1.75, Clip(1.75, H, [(0, (0,)*6), (.25, (-.04, 0, -.14, 6, 0, 0)), (.60, (-.12, 0, .05, -14, 0, 0), "out"), (.68, (-.12, 0, .05, -15, 0, 0)), (.77, (.18, 0, -.34, 28, 0, 0), "in"), (1.0, (.16, 0, -.32, 27, 0, 0)), (1.75, (0,)*6)],
        dict(spine_01=ready([(.6, (-12, 0, 0)), (.77, (20, 0, 0), "in"), (1.0, (18, 0, 0))], 1.75), spine_02=ready([(.6, (-14, 0, 0)), (.77, (18, 0, 0), "in"), (1.0, (16, 0, 0))], 1.75), spine_03=ready([(.6, (-12, 0, 0)), (.77, (12, 0, 0), "in")], 1.75), neck=ready([(.6, (-8, 0, 0)), (.77, (-20, 0, 0), "in"), (1.0, (-26, 0, 0))], 1.75), head=ready([(.6, (-12, 0, 0)), (.77, (-20, 0, 0), "in")], 1.75), jaw=ready([(.55, (34, 0, 0)), (.8, (20, 0, 0))], 1.75),
             arm_r=up_(-1), arm_l=up_(1), fore_r=ready([(.6, (-34, 0, 0)), (.77, (8, 0, 0), "in"), (1.0, (8, 0, 0))], 1.75), fore_l=ready([(.6, (-40, 0, 0)), (.77, (4, 0, 0), "in"), (1.0, (4, 0, 0))], 1.75), hand_r=ready([(.6, (-30, 0, 0)), (.78, (36, 0, 0), "in"), (1, (36, 0, 0))], 1.75), fingers_l=ready([(.6, (-44, 0, 0)), (1, (-40, 0, 0))], 1.75), apron_f=ready([(.7, (10, 0, 0)), (.85, (-34, 0, 0)), (1.1, (-20, 0, 0))], 1.75)),
        feet(1.75), base), False)
    clips["Stagger"] = (.70, Clip(.70, H, [(0, (0,)*6), (.10, (-.16, .02, -.02, -14, 14, 4), "out"), (.32, (-.22, .02, -.13, 2, 8, 2)), (.70, (0,)*6)],
        dict(spine_02=ready([(.1, (-14, 8, 0), "out"), (.34, (8, 0, 0))], .7), spine_03=ready([(.12, (-14, 8, 0), "out"), (.36, (8, 0, 0))], .7), neck=ready([(.10, (-18, 10, 0), "out"), (.32, (16, 0, 0))], .7), head=ready([(.13, (-24, 12, 14), "out"), (.36, (14, -6, -6))], .7), jaw=ready([(.1, (32, 0, 0), "out")], .7), arm_l=ready([(.14, (-34, 0, 30), "out"), (.4, (10, 0, 6))], .7), fore_l=ready([(.16, (-34, 0, 0), "out")], .7), arm_r=ready([(.14, (-26, 0, -26), "out"), (.4, (8, 0, 0))], .7), fingers_l=ready([(.15, (26, 0, 0), "out")], .7), apron_f=ready([(.16, (-30, 0, 0)), (.4, (12, 0, 0))], .7)),
        feet(.7, r=K((.06, (-.14, 0, 0, 0, 0)), (.16, (-.30, 0, .10, 16, 0)), (.26, (-.46, 0, 0, 0, 0)), (.45, (-.46, 0, 0, 0, 0)), (.58, (-.28, 0, .07, 14, 0)))), base), False)
    clips["Land"] = (.50, Clip(.50, H, [(0, (0, 0, .02, 0, 0, 0)), (.09, (.02, 0, -.27, 12, 0, 0), "out"), (.18, (.02, 0, -.25, 12, 0, 0)), (.50, (0,)*6)], dict(spine_02=ready([(.1, (12, 0, 0), "out")], .5), neck=ready([(.12, (8, 0, 0), "out")], .5), arm_l=ready([(.1, (-20, 0, 26), "out")], .5), arm_r=ready([(.1, (-10, 0, -20), "out")], .5), jaw=ready([(.1, (22, 0, 0))], .5)), feet(.5), base), False)
    clips["Death"] = (1.9, Clip(1.9, H, [(0, (0,)*6), (.14, (-.14, 0, 0, -14, 10, 4), "out"), (.50, (-.08, 0, -.30, 4, 4, 0)), (.78, (.10, 0, -.61, 10, 0, 0), "in"), (.98, (.10, 0, -.60, 12, 0, 0)), (1.12, (.14, 0, -.60, 16, 0, 2)), (1.48, (.52, -.06, -.80, 84, 6, 4), "in"), (1.56, (.52, -.06, -.77, 82, 6, 4)), (1.66, (.52, -.06, -.80, 84, 6, 4)), (1.9, (.52, -.06, -.80, 84, 6, 4))],
        dict(spine_02=[(0, Z), (.14, (-16, 6, 0), "out"), (.8, (14, 0, 0)), (1.48, (0, 0, 0)), (1.9, (0, 0, 0))], spine_03=[(0, Z), (.14, (-12, 6, 0), "out"), (.8, (12, 0, 0)), (1.48, (-6, 0, 0)), (1.9, (-6, 0, 0))], neck=[(0, Z), (.16, (-28, 0, 0), "out"), (.8, (24, 0, 0)), (1.1, (18, 0, 0)), (1.46, (-20, 10, 0)), (1.9, (-14, 14, 0))], head=[(0, Z), (.18, (-26, 0, 12), "out"), (.82, (18, 0, 0)), (1.46, (-20, 14, 0)), (1.9, (-12, 18, 0))], jaw=[(0, Z), (.15, (34, 0, 0), "out"), (1.0, (12, 0, 0)), (1.9, (22, 0, 0))],
             arm_l=[(0, Z), (.2, (-30, 0, 36), "out"), (.8, (6, 0, 6)), (1.45, (-70, 0, 26)), (1.9, (-78, 0, 24))], fore_l=[(0, Z), (.8, (-6, 0, 0)), (1.45, (-30, 0, 0)), (1.9, (-22, 0, 0))], arm_r=[(0, Z), (.2, (-20, 0, -30), "out"), (.8, (8, 0, -4)), (1.45, (-46, 0, -34)), (1.9, (-50, 0, -36))], fore_r=[(0, Z), (1.45, (-10, 0, 0)), (1.9, (-10, 0, 0))], hand_r=[(0, Z), (1.4, (0, 0, 0)), (1.55, (30, 0, 0)), (1.9, (30, 0, 0))], apron_f=[(0, Z), (.8, (-40, 0, 0)), (1.5, (-10, 0, 0)), (1.9, (-10, 0, 0))]),
        dict(leg_l=[(0, wide["leg_l"]), (.3, wide["leg_l"]), (.78, (-.36, 0, .05, 62, -30), "in"), (1.1, (-.36, 0, .05, 62, -30)), (1.5, (-.40, .04, .02, 82, 0)), (1.9, (-.40, .04, .02, 82, 0))], leg_r=[(0, wide["leg_r"]), (.3, wide["leg_r"]), (.80, (-.52, 0, .05, 66, -30), "in"), (1.1, (-.52, 0, .05, 66, -30)), (1.5, (-.56, -.04, .02, 84, 0)), (1.9, (-.56, -.04, .02, 84, 0))]), base), False)
    return clips


# ---------------------------------------------------------------------------------------------------------------------
def sporemaw(rig, x):
    H = home(rig); tail = x["tail"]; clips = {}; Z = (0, 0, 0)

    def soft(c, a=1.0):                                                                       # the sack and what hangs from it lag behind
        return dict(sack=(4*a*sin(c - .18), 0, 5*a*sin(c - .15)), drips=(9*a*sin(c - .30), 0, 9*a*sin(c - .27)), bulb=(4*a*sin(c - .2), 0, 0)) | whip(tail, 8*a, c)

    def idle(t):
        c = t/3.0; b = sin(c); tap = np.clip(sin(c*1 - .05), 0, 1)**10
        return dict(body=((.012*sin(c + .1), .03*sin(c), -.05 + .02*b), (1.5*b, 0, 1.5*sin(c))), fk=dict(chest=(1.5*b, 0, 0), neck_01=(-3 + 4*sin(c + .1), 7*sin(c + .15), 0), neck_02=(3 - 3*sin(c + .15), 6*sin(c + .2), 0), head=(2 - 3*sin(c + .1), 8*sin(c + .3), 6*sin(c + .35))) | soft(c, .8), feet=still(H, fore_l=(np.array([.03, 0, .10])*tap, 10*tap)))
    clips["Idle"] = (3.0, idle, True)
    W = Gait(.92, 1.7, .68, dict(hind_l=0.0, fore_l=.25, hind_r=.5, fore_r=.75), .20, 9)

    def walk(t):
        c = t/W.T
        return dict(body=((0, .045*sin(c + .10), -.07 + .018*cos(2*c)), (1.2*sin(2*c), 3*sin(c), 3.2*sin(c + .15))), fk=dict(chest=(0, -5*sin(c), 0), neck_01=(-4 + 3*sin(2*c + .15), 3*sin(c + .1), 0), neck_02=(3 - 4*sin(2*c + .1), 2*sin(c), 0), head=(3 + 2*sin(2*c), 0, -4*sin(c + .1))) | soft(c), feet=W.feet(c, H))
    clips["Walk"] = (W.T, walk, True)
    R = Gait(.56, 3.3, .46, dict(hind_l=0.0, fore_r=.04, hind_r=.5, fore_l=.54), .30, 14)

    def run(t):                                                                                # a skittering trot, head low
        c = t/R.T
        return dict(body=((0, .03*sin(c + .1), -.13 + .035*cos(2*c + .30)), (5 + 2.0*sin(2*c), 4*sin(c), 3*sin(c + .15))), fk=dict(chest=(2*sin(2*c), -6*sin(c), 0), neck_01=(9 + 4*sin(2*c + .15), 3*sin(c), 0), neck_02=(-6 - 5*sin(2*c + .1), 2*sin(c), 0), head=(-6 + 3*sin(2*c), 0, -4*sin(c))) | soft(2*c, 1.4), feet=R.feet(c, H))
    clips["Run"] = (R.T, run, True)
    base = lambda t: soft(t/1.1, .5)
    # The sack swells, the neck coils back, then the whole body throws the shot.
    clips["Spit"] = (1.30, Clip(1.30, H, [(0, (0,)*6), (.50, (-.16, 0, -.14, -9, 0, 0), "out"), (.60, (-.18, 0, -.15, -10, 0, 0)), (.69, (.14, 0, .02, 7, 0, 0), "in"), (.85, (.08, 0, -.03, 4, 0, 0)), (1.30, (0,)*6)],
        dict(chest=ready([(.5, (-7, 0, 0)), (.69, (7, 0, 0), "in")], 1.3), neck_01=ready([(.5, (-34, 0, 0)), (.60, (-37, 0, 0)), (.69, (22, 0, 0), "in"), (.85, (12, 0, 0))], 1.3), neck_02=ready([(.5, (22, 0, 0)), (.69, (12, 0, 0), "in")], 1.3), head=ready([(.5, (12, 0, 0)), (.62, (14, 0, 0)), (.69, (-24, 0, 0), "in"), (.85, (-10, 0, 0))], 1.3), sack=ready([(.5, (12, 0, 0)), (.72, (-16, 0, 0), "in"), (.95, (9, 0, 0))], 1.3)), None, base), False, {"sack": [(0, 1.0), (.55, 1.20), (.62, 1.23), (.72, .86, "in"), (.95, 1.05), (1.3, 1.0)], "bulb": [(0, 1.0), (.45, 1.1), (.62, 1.38), (.71, .8, "in"), (1.3, 1.0)]})
    clips["Bite"] = (.85, Clip(.85, H, [(0, (0,)*6), (.22, (-.14, 0, .06, -10, 0, 0), "out"), (.33, (.10, 0, -.10, 8, 0, 0), "in"), (.85, (0,)*6)], dict(neck_01=ready([(.22, (-14, 0, 0)), (.34, (14, 0, 0), "in")], .85), head=ready([(.22, (-10, 0, 0)), (.34, (8, 0, 0), "in")], .85)),   # stabs with both front legs
        dict(fore_l=[(0, (0,)*5), (.22, (.18, -.10, .75, -30, 0), "out"), (.33, (.50, -.28, 0, 10, 0), "in"), (.48, (.50, -.28, 0, 10, 0)), (.66, (.2, -.1, .2, 0, 0)), (.85, (0,)*5)], fore_r=[(0, (0,)*5), (.25, (.14, .10, .62, -30, 0), "out"), (.36, (.42, .26, 0, 10, 0), "in"), (.50, (.42, .26, 0, 10, 0)), (.70, (.2, .1, .2, 0, 0)), (.85, (0,)*5)]), base), False)
    clips["Stagger"] = (.70, Clip(.70, H, [(0, (0,)*6), (.10, (-.16, .06, .04, -10, 6, -9), "out"), (.30, (-.14, .06, -.24, 3, 3, -5)), (.70, (0,)*6)], dict(neck_01=ready([(.1, (-24, 14, 0), "out"), (.32, (16, 0, 0))], .7), head=ready([(.13, (-16, 10, 20), "out"), (.34, (8, -6, -8))], .7), sack=ready([(.16, (22, 0, 12), "out"), (.36, (-14, 0, -8))], .7), drips=ready([(.2, (30, 0, 16)), (.42, (-20, 0, -10))], .7)),
        dict(fore_l=[(0, (0,)*5), (.14, (-.08, .06, .28, 10, 0)), (.30, (-.22, .10, 0, 0, 0)), (.5, (-.1, .05, .1, 0, 0)), (.7, (0,)*5)], hind_r=[(0, (0,)*5), (.08, (0,)*5), (.18, (-.10, -.04, .20, -8, 0)), (.32, (-.18, -.08, 0, 0, 0)), (.6, (0,)*5)]), base), False)
    clips["Land"] = (.50, Clip(.50, H, [(0, (0,)*6), (.10, (0, 0, -.42, 3, 0, 0), "out"), (.20, (0, 0, -.38, 3, 0, 0)), (.50, (0,)*6)], dict(neck_01=ready([(.12, (14, 0, 0), "out")], .5), sack=ready([(.2, (8, 0, 0))], .5)), None, base), False)
    fold = lambda s, f: [(0, (0,)*5), (.25, (.10*f, s*.04, .10, 0, 0)), (.62, (.16*f, s*.30, 0, -18*f, 0), "in"), (.8, (.05*f, s*.22, .12, -34*f, 0)), (1.5, (-.10*f, s*.05, .06, -50*f, 0))]
    clips["Death"] = (1.5, Clip(1.5, H, [(0, (0,)*6), (.12, (-.12, 0, .06, -14, 5, 0), "out"), (.55, (0, .05, -.80, 4, 6, 10), "in"), (.66, (0, .05, -.74, 3, 6, 12)), (.80, (0, .06, -.80, 5, 6, 14)), (1.5, (0, .06, -.81, 5, 6, 15))], dict(neck_01=[(0, Z), (.12, (-30, 0, 0), "out"), (.62, (34, 10, 0), "in"), (1.5, (30, 14, 0))], neck_02=[(0, Z), (.62, (20, 8, 0)), (1.5, (22, 10, 0))], head=[(0, Z), (.14, (-24, 0, 10), "out"), (.66, (10, 0, 20)), (1.5, (6, 4, 26))]),
        dict(fore_l=fold(1, 1), fore_r=fold(-1, 1), hind_l=fold(1, -1), hind_r=fold(-1, -1)), base), False, {"sack": [(0, 1.0), (.12, 1.25, "out"), (.6, .72, "in"), (.8, .62), (1.5, .55)]})
    return clips


# ---------------------------------------------------------------------------------------------------------------------
def broodtyrant(rig, x):
    H = home(rig, 1.0, dict(fore=-.05)); tail = x["tail"]; clips = {}; Z = (0, 0, 0)

    def brood(c, a=1.0):                                                                       # the half-born writhe on their own time
        return {f"young_{i + 1}": (a*9*sin(c*k + o), a*14*sin(c*k + o + .3), a*12*sin(c*k + o + .6)) for i, (k, o) in enumerate(((2, 0), (3, .3), (2, .55), (3, .8)))}

    def idle(t):
        c = t/4.0; b = sin(c); fk = dict(spine_01=(-1.5*b, 0, 0), spine_02=(1.5 - 2.5*b, 2*sin(c), 0), neck=(2*sin(c + .12), 6*sin(c + .1), 0), head=(-2 - 2*sin(c + .1), 6*sin(c + .18), 4*sin(c + .2)), jaw_l=(4 + 4*sin(c + .1), 0, 0), jaw_r=(4 + 4*sin(c + .1), 0, 0), clavicle_l=(0, 0, 2*b), clavicle_r=(0, 0, -2*b), chain=(4*sin(c + .2), 0, 4*sin(c + .1))); fk |= whip(tail, 7, c) | brood(c)
        return dict(body=((.015*sin(c), .035*sin(c), -.05 + .018*b), (.8*b, 0, 1.2*sin(c))), fk=fk, feet=still(H, fore_l=(np.array([.16, 0, 0]),), fore_r=(np.array([-.12, 0, 0]),)))
    clips["Idle"] = (4.0, idle, True)
    W = Gait(1.30, 1.7, .66, dict(hind_l=0.0, fore_l=.22, hind_r=.5, fore_r=.72), dict(hind_l=.20, hind_r=.20, fore_l=.30, fore_r=.30), dict(hind_l=38, hind_r=38, fore_l=24, fore_r=24))

    def walk(t):
        c = t/W.T; q = c - .22; fk = dict(spine_01=(1.5*sin(2*c), 4*cos(c), 2.5*sin(c)), spine_02=(-2*cos(2*q - .15), -6*cos(q), -4*sin(q)), neck=(-3 + 4*cos(2*q - .25), 3*cos(q), 0), head=(3 - 3*cos(2*q - .32), 2*cos(q), 3*sin(q)), jaw_l=(5 + 3*cos(2*q), 0, 0), jaw_r=(5 + 3*cos(2*q), 0, 0), clavicle_l=(0, 9*cos(q), 5*max(0, sin(q + .5))), clavicle_r=(0, 9*cos(q), -5*max(0, sin(q))), chain=(12*cos(2*q - .3), 0, 10*sin(q - .1))); fk |= whip(tail, 9, c) | brood(c, .8)
        return dict(body=((0, -.055*sin(c + .08), -.08 - .028*cos(2*c - .16)), (1.4*cos(2*c + .1), -4*cos(c), 3.0*sin(c + .05))), fk=fk, feet=W.feet(c, H))
    clips["Walk"] = (W.T, walk, True)

    def bound(G, HH, amp, low, lean):                                                           # gorilla gallop: fists, gather, hind feet, launch
        def f(t):
            c = t/G.T; g = cos(c - .04); q = c - .5
            fk = dict(spine_01=(amp*g, 0, 0), spine_02=(amp*.9*g, 3*sin(c), 0), neck=(-lean - amp*.9*g, 0, 0), head=(-4 - amp*.5*cos(c - .1), 0, 2*sin(c)), jaw_l=(12 - 6*g, 0, 0), jaw_r=(12 - 6*g, 0, 0), clavicle_l=(-10*cos(q), 6*cos(q), 0), clavicle_r=(-10*cos(q), -6*cos(q), 0), chain=(26*sin(c - .2), 0, 8*sin(c)))
            fk |= {n: (7*sin(c - .15 - .12*i)*(1 + .3*i) - 4, 4*sin(c - .1*i), 0) for i, n in enumerate(tail)}; fk |= brood(c, .7)
            return dict(body=((0, 0, low + .09*sin(c - .10)), (-amp*.9*g + lean*.5 + 4*sin(c), 0, 2*sin(c + .2))), fk=fk, feet=G.feet(c, HH))
        return f
    HR = {k: h + (np.array([.18, 0, 0]) if "hind" in k else np.array([-.06, 0, 0])) for k, h in home(rig, .9).items()}
    L = dict(hind_l=.24, hind_r=.24, fore_l=.42, fore_r=.42); P = dict(hind_l=52, hind_r=52, fore_l=36, fore_r=36)
    R = Gait(.78, 3.6, .42, dict(hind_l=0.0, hind_r=.10, fore_r=.46, fore_l=.58), L, P); clips["Run"] = (R.T, bound(R, HR, 9, -.12, 8), True)
    C = Gait(.52, 10.5, .23, dict(hind_l=0.0, hind_r=.08, fore_r=.46, fore_l=.55), L, P); clips["Charge"] = (C.T, bound(C, HR, 13, -.20, 14), True)
    base = lambda t: whip(tail, 5, t/1.5) | brood(t/1.5, 1.2); arm = lambda *k: [(0, (0,)*5), *k]
    jaws = lambda T, *k: {j: ready([(t, (a*.8, 0, 0), *e) for t, a, b, *e in k], T) for j in ("jaw_l", "jaw_r")}                    # the halves meet at the chin, so they open together
    clips["ChargeWindup"] = (.80, Clip(.80, H, [(0, (0,)*6), (.40, (-.30, 0, -.20, -2, 0, 0), "out"), (.66, (-.36, 0, -.26, 0, 0, 0)), (.80, (.05, 0, -.14, 2, 0, 0), "in")], dict(spine_02=[(0, Z), (.4, (8, 0, 0)), (.8, (4, 0, 0))], neck=[(0, Z), (.2, (-24, 0, 0), "out"), (.5, (14, 0, 0)), (.8, (-10, 0, 0))], head=[(0, Z), (.2, (-14, 0, 0), "out"), (.34, (-10, 0, 10)), (.5, (8, 0, -8)), (.8, (-8, 0, 0))], jaw_l=[(0, Z), (.22, (26, 0, 0)), (.8, (12, 0, 0))], jaw_r=[(0, Z), (.22, (26, 0, 0)), (.8, (12, 0, 0))]),
        dict(fore_r=arm((.10, (0,)*5), (.22, (.20, 0, .34, -10, 0)), (.32, (-.25, 0, .04, 20, 0), "in"), (.44, (-.30, 0, 0, 10, 0)), (.54, (.10, 0, .30, -10, 0)), (.64, (-.20, 0, 0, 10, 0), "in"), (.8, (-.20, 0, 0, 24, 0)))), base), False)
    clips["Cleave"] = (1.40, Clip(1.40, H, [(0, (0,)*6), (.42, (-.20, .16, .03, -8, -14, 7), "out"), (.53, (-.22, .17, .04, -9, -15, 7)), (.64, (.26, .10, -.16, 9, 16, -5), "in"), (.82, (.24, .10, -.17, 9, 18, -5)), (1.40, (0,)*6)],   # a sweeping right claw
        dict(spine_02=ready([(.45, (-8, -10, 0)), (.64, (9, 14, 0), "in"), (.82, (9, 16, 0))], 1.4), neck=ready([(.45, (-4, 14, 0)), (.64, (-8, -14, 0), "in")], 1.4), head=ready([(.45, (-6, 10, 0)), (.64, (-6, -10, 0), "in")], 1.4), clavicle_r=ready([(.45, (0, -26, 16)), (.64, (0, 26, -6), "in"), (.82, (0, 28, -6))], 1.4), chain=ready([(.45, (20, 0, 20)), (.7, (-30, 0, -26)), (1.0, (14, 0, 14))], 1.4), **jaws(1.4, (.4, 14, 10), (.6, 34, 24), (.8, 12, 8))),
        dict(fore_r=arm((.14, (0, 0, .10, 10, 0)), (.44, (-.10, -.62, 1.35, -70, 0), "out"), (.54, (-.14, -.66, 1.42, -74, 0)), (.61, (.62, -.10, .70, -40, 0), "in"), (.68, (.72, .62, .16, -10, 0), "lin"), (.84, (.62, .74, .10, 0, 0)), (1.10, (.25, .30, .28, 10, 0)), (1.30, (0,)*5))), base), False)
    clips["Slam"] = (1.75, Clip(1.75, H, [(0, (0,)*6), (.24, (-.10, 0, -.16, 4, 0, 0)), (.60, (-.42, 0, .22, -34, 0, 0), "out"), (.68, (-.42, 0, .24, -36, 0, 0)), (.77, (.14, 0, -.26, 6, 0, 0), "in"), (1.0, (.12, 0, -.24, 6, 0, 0)), (1.75, (0,)*6)], dict(spine_02=ready([(.6, (-14, 0, 0)), (.77, (12, 0, 0), "in"), (1.0, (10, 0, 0))], 1.75), spine_01=ready([(.6, (-12, 0, 0)), (.77, (8, 0, 0), "in")], 1.75), neck=ready([(.6, (16, 0, 0)), (.77, (-10, 0, 0), "in")], 1.75), head=ready([(.6, (12, 0, 0)), (.77, (-14, 0, 0), "in")], 1.75), chain=ready([(.6, (30, 0, 0)), (.85, (-34, 0, 0)), (1.1, (18, 0, 0))], 1.75), **jaws(1.75, (.55, 34, 26), (.8, 16, 12))),
        {k: arm((.22, (0,)*5), (.58, (.10, s*-.12, 1.75, -60, 0), "out"), (.68, (.12, s*-.12, 1.85, -64, 0)), (.76, (.42, s*-.18, 0, 0, 0), "in"), (1.10, (.42, s*-.18, 0, 0, 0)), (1.35 + .1*(s > 0), (.2, s*-.08, .22, 16, 0)), (1.58 + .1*(s > 0), (0,)*5)) for k, s in (("fore_l", 1), ("fore_r", -1))}, base), False)
    clips["Spit"] = (1.65, Clip(1.65, H, [(0, (0,)*6), (.60, (-.26, 0, -.06, -10, 0, 0), "out"), (.74, (-.28, 0, -.06, -11, 0, 0)), (.84, (.16, 0, -.08, 5, 0, 0), "in"), (1.05, (.12, 0, -.08, 4, 0, 0)), (1.65, (0,)*6)], dict(spine_02=ready([(.6, (-10, 0, 0)), (.84, (8, 0, 0), "in")], 1.65), neck=ready([(.6, (-24, 0, 0)), (.84, (14, 0, 0), "in"), (1.05, (10, 6, 0))], 1.65), head=ready([(.6, (10, 0, 0)), (.84, (-14, 0, 0), "in"), (1.05, (-10, 0, 0))], 1.65), **jaws(1.65, (.5, 8, 4), (.80, 38, 32), (1.05, 38, 32), (1.25, 8, 6))), None, base), False)
    clips["Summon"] = (2.10, Clip(2.10, H, [(0, (0,)*6), (.35, (-.10, 0, -.24, 7, 0, 0)), (.90, (-.30, 0, .12, -22, 0, 0), "out"), (1.55, (-.32, 0, .13, -23, 0, 0)), (2.10, (0,)*6)], dict(spine_02=ready([(.35, (8, 0, 0)), (.9, (-12, 0, 0)), (1.55, (-12, 0, 0))], 2.1), neck=ready([(.35, (16, 0, 0)), (.85, (-20, 0, 0)), (1.0, (-22, 8, 0)), (1.2, (-22, -8, 0)), (1.4, (-22, 6, 0)), (1.6, (-18, 0, 0))], 2.1), head=ready([(.35, (12, 0, 0)), (.85, (-20, 0, 0)), (1.05, (-22, 0, 9)), (1.25, (-22, 0, -9)), (1.45, (-22, 0, 7)), (1.6, (-14, 0, 0))], 2.1), **jaws(2.1, (.35, 2, 0), (.85, 42, 36), (1.5, 44, 38), (1.75, 14, 10))),
        dict(fore_l=arm((.40, (0,)*5), (.85, (.16, .22, .42, -20, 0)), (1.5, (.18, .24, .46, -22, 0)), (1.72, (0, 0, 0, 0, 0), "in"), (2.1, (0,)*5)), fore_r=arm((.40, (0,)*5), (.90, (.10, -.24, .34, -20, 0)), (1.5, (.12, -.26, .38, -22, 0)), (1.76, (0, 0, 0, 0, 0), "in"), (2.1, (0,)*5))), lambda t: whip(tail, 9, t/1.05) | brood(t/1.05, 2.4)), False)
    clips["Stagger"] = (.70, Clip(.70, H, [(0, (0,)*6), (.12, (-.26, .06, .02, -8, 7, 5), "out"), (.34, (-.26, .06, -.18, 1, 4, 3)), (.70, (0,)*6)], dict(neck=ready([(.12, (-18, 14, 0), "out"), (.36, (10, -4, 0))], .7), head=ready([(.15, (-16, 12, 14), "out"), (.38, (8, -4, -6))], .7), spine_02=ready([(.12, (-8, 6, 0), "out")], .7), chain=ready([(.18, (34, 0, 20)), (.42, (-20, 0, -10))], .7), **jaws(.7, (.12, 34, 26, "out"))), dict(fore_l=arm((.12, (-.10, .08, .24, 14, 0)), (.30, (-.34, .12, 0, 0, 0)), (.50, (-.16, .05, .10, 8, 0)), (.70, (0,)*5))), base), False)
    clips["Death"] = (2.4, Clip(2.4, H, [(0, (0,)*6), (.25, (-.40, 0, .12, -20, 6, 4), "out"), (.70, (-.30, 0, -.10, -6, 4, 0)), (1.05, (.05, 0, -.52, 10, 0, -4), "in"), (1.25, (.05, 0, -.50, 10, 0, -5)), (1.70, (.15, .22, -.86, 9, 6, 24), "in"), (1.80, (.15, .22, -.82, 8, 6, 24)), (1.92, (.15, .22, -.86, 9, 6, 26)), (2.4, (.15, .22, -.87, 9, 6, 26))], dict(spine_02=[(0, Z), (.25, (-14, 0, 0), "out"), (1.05, (12, 0, 0)), (2.4, (8, 0, 0))], neck=[(0, Z), (.25, (-26, 10, 0), "out"), (.6, (-22, -10, 0)), (1.1, (20, 0, 0)), (1.7, (24, 14, 0), "in"), (2.4, (22, 16, 0))], head=[(0, Z), (.25, (-24, 0, 12), "out"), (.6, (-22, 0, -12)), (1.1, (14, 0, 0)), (1.72, (4, 6, 18), "in"), (2.4, (2, 6, 20))], **{j: [(0, Z), (.25, (34, 0, 0), "out"), (.8, (30, 0, 0)), (2.4, (20, 0, 0))] for j in ("jaw_l", "jaw_r")}),
        dict(fore_l=arm((.25, (.10, .16, .30, -10, 0)), (.60, (.20, .20, 0, 0, 0), "in"), (1.05, (.42, .34, 0, 10, 0)), (1.7, (.62, .40, .0, 20, 0)), (2.4, (.64, .40, 0, 20, 0))), fore_r=arm((.30, (.05, -.10, .10, 0, 0)), (.70, (0, -.10, 0, 0, 0)), (1.05, (.10, -.10, 0, 40, 0)), (1.7, (-.30, .10, .08, 60, 0)), (2.4, (-.32, .10, .08, 60, 0))), hind_l=arm((.8, (0,)*5), (1.7, (.18, .20, 0, 0, 0)), (2.4, (.18, .20, 0, 0, 0))), hind_r=arm((.8, (0,)*5), (1.7, (.05, -.05, 0, 30, -30)), (2.4, (.05, -.05, 0, 30, -30)))), lambda t: whip(tail, 6*max(0, 1 - t/2.2), t/1.2) | brood(t/1.2, 2.0*max(0, 1 - t/2.3))), False)
    return clips


ALL = {"Gnawling": gnawling, "Husk": husk, "Sporemaw": sporemaw, "BroodTyrant": broodtyrant}
SPEED = {"Gnawling": dict(Walk=2.2, Run=6.2), "Husk": dict(Walk=1.5, Run=3.0, Charge=10.5), "Sporemaw": dict(Walk=1.7, Run=3.3), "BroodTyrant": dict(Walk=1.7, Run=3.6, Charge=10.5)}      # m/s at play rate 1
