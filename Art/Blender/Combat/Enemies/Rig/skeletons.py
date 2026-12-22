"""Bones and flesh of each monster. Joint positions come from the sculpt scripts (../Source/<name>.py)."""
import numpy as np
from solve import Rig, rot, vec

S = {"l": 1, "r": -1}


def chainbones(prefix, parent, pts):
    out, names = {}, []
    for i in range(len(pts) - 1):
        n = f"{prefix}_{i + 1:02d}"; out[n] = (parent, pts[i], pts[i + 1]); parent = n; names.append(n)
    return out, names


def moved(p, pivot, yaw=0, pitch=0, roll=0, move=(0, 0, 0)):
    """The same placement the sculpts use for a posed group."""
    return rot(pitch, yaw, roll) @ (vec(p) - vec(pivot)) + vec(pivot) + vec(move)


def gnawling():
    B = {"root": (None, (0, 0, 0), (0.2, 0, 0)),
         "pelvis": ("root", (-0.24, 0, 0.49), (-0.40, 0, 0.445)),
         "spine_01": ("pelvis", (-0.24, 0, 0.49), (-0.06, 0, 0.50)), "spine_02": ("spine_01", (-0.06, 0, 0.50), (0.18, 0, 0.455)),
         "neck": ("spine_02", (0.18, 0, 0.455), (0.38, 0, 0.465)), "head": ("neck", (0.38, 0, 0.465), (0.68, 0, 0.42))}
    F = [("pelvis", (-0.24, 0, .49), (-0.42, 0, .44), .07, 0, 0), ("spine_01", (-0.22, 0, .48), (-0.06, 0, .47), .085, 0, 0), ("spine_02", (-0.05, 0, .46), (0.16, 0, .44), .115, 0, 0),
         ("neck", (0.20, 0, .45), (0.35, 0, .46), .075, 0, 0), ("head", (0.40, 0, .49), (0.68, 0, .44), .075, 0, 0)]
    legs = {}
    for k, s in S.items():
        B[f"jaw_{k}"] = ("head", (0.385, s*.075, .42), (0.66, s*.10, .285)); F += [(f"jaw_{k}", (0.385, s*.085, .38), (0.46, s*.118, .33), .04, s, 0), (f"jaw_{k}", (0.46, s*.118, .325), (0.68, s*.10, .29), .045, s, 0)]
        lift = 0.0 if s > 0 else 0.10; sho, elb, wri = vec(0.145, s*.12, .40), vec(0.005, s*.215, .285), vec(0.215 + lift, s*.235, .09 + lift*.6)
        tip = wri + (vec(0.095, 0, -0.075) if s > 0 else vec(0.10, 0, -0.05))
        B |= {f"arm_{k}": ("spine_02", sho, elb), f"fore_{k}": (f"arm_{k}", elb, wri), f"hand_{k}": (f"fore_{k}", wri, tip)}
        F += [(f"arm_{k}", sho, elb, .042, s, 0), (f"fore_{k}", elb, wri, .032, s, 0), (f"hand_{k}", wri, tip + vec(.05, 0, -.01), .05, s, 0)]
        back = 0.0 if s > 0 else 0.09; hip, knee, ank = vec(-0.34, s*.075, .42), vec(-0.18 - back*.6, s*.165, .265), vec(-0.40 - back, s*.165, .15); ball = vec(ank[0] + .115, s*.175, .04)
        B |= {f"thigh_{k}": ("pelvis", hip, knee), f"shin_{k}": (f"thigh_{k}", knee, ank), f"foot_{k}": (f"shin_{k}", ank, ball), f"toe_{k}": (f"foot_{k}", ball, ball + vec(.09, 0, -.02))}
        F += [(f"thigh_{k}", hip, knee, .05, s, 0), (f"shin_{k}", knee, ank, .032, s, 0), (f"foot_{k}", ank, ball, .035, s, 0), (f"toe_{k}", ball + vec(.02, 0, 0), ball + vec(.13, 0, -.02), .045, s, 0)]
        legs[f"fore_{k}"] = dict(chain=[f"arm_{k}", f"fore_{k}", f"hand_{k}"]); legs[f"hind_{k}"] = dict(chain=[f"thigh_{k}", f"shin_{k}", f"foot_{k}", f"toe_{k}"])
    T = [(-0.40, 0, .44), (-0.50, .02, .41), (-0.62, .07, .44), (-0.70, .12, .54), (-0.74, .14, .72)]
    t, names = chainbones("tail", "pelvis", T); B |= t; F += [(n, t[n][1], t[n][2], .035, 0, 0) for n in names]
    return Rig(B, legs), F, dict(tail=names, height=0.6)


def husk():
    waist, W = (-0.08, 0, 1.15), dict(yaw=-13, pitch=8, move=(0, 0, -0.07)); up = lambda *p: moved(p, waist, **W); hd = lambda *p: moved(p, (0.2, 0, 1.95), yaw=4, roll=-5, move=(0.10, -0.02, -0.10))
    dn = lambda *p: vec(p) + vec(0, 0, -0.07)*0
    B = {"root": (None, (0, 0, 0), (0.3, 0, 0)), "pelvis": ("root", (-0.09, 0, 1.00), (-0.08, 0, 0.86)),
         "spine_01": ("pelvis", (-0.09, 0, 1.02), up(-0.05, 0, 1.30)), "spine_02": ("spine_01", up(-0.05, 0, 1.30), up(-0.03, 0, 1.58)), "spine_03": ("spine_02", up(-0.03, 0, 1.58), up(0.02, 0, 1.88)),
         "neck": ("spine_03", up(0.02, 0, 1.88), hd(0.34, 0, 1.96)), "head": ("neck", hd(0.34, 0, 1.96), hd(0.76, 0, 1.82)), "jaw": ("head", hd(0.45, 0, 1.88), hd(0.66, 0, 1.63))}
    F = [("pelvis", (-0.08, 0, 1.0), (-0.07, 0, 0.88), .20, 0, 0), ("spine_01", (-0.08, 0, 1.08), up(-0.05, 0, 1.28), .19, 0, 0), ("spine_02", up(-0.02, 0, 1.36), up(0, 0, 1.55), .29, 0, 0),
         ("spine_03", up(0, .2, 1.72), up(0, -.2, 1.72), .28, 0, 0), ("spine_03", up(-0.1, 0, 1.6), up(-0.1, 0, 1.9), .26, 0, 0), ("neck", up(0.10, 0, 1.88), hd(0.30, 0, 1.95), .12, 0, 0),
         ("head", hd(0.36, 0, 2.0), hd(0.75, 0, 1.84), .11, 0, 1), ("jaw", hd(0.49, 0, 1.78), hd(0.66, 0, 1.64), .075, 0, 1)]
    F += [("jaw", hd(0.52, 0, 1.755), hd(0.62, .01, 1.70), .045, 0, 1), ("jaw", hd(0.62, .01, 1.70), hd(0.70, .03, 1.67), .04, 0, 1)]
    for s, turn, m in ((1, 400, 14), (-1, 230, 9)):                                                                 # horns, as in the sculpt
        t = np.linspace(0, 1, m); a = np.radians(62) + t*np.radians(turn); R = 0.165*(1 - 0.22*t) - 0.055*(1 - t)**6
        P = [hd(*(vec(0.33, 0, 1.98) + vec(np.cos(q)*r, s*(0.085 + 0.40*min(1, u*1.25)**0.75), np.sin(q)*r - 0.03*u))) for q, r, u in zip(a, R, t)]
        F += [("head", P[i], P[i + 1], .085, 0, 1) for i in range(m - 1)]
    legs = {}
    for k, s in S.items():
        st = 0.10*s; hip, knee, ank, ball = vec(-0.12, s*.19, .98), vec(0.23 + st, s*.39, .67), vec(-0.17 + st*1.6, s*.42, .33), vec(0.06 + st*1.6, s*.46, .07)
        B |= {f"thigh_{k}": ("pelvis", hip, knee), f"shin_{k}": (f"thigh_{k}", knee, ank), f"foot_{k}": (f"shin_{k}", ank, ball), f"toe_{k}": (f"foot_{k}", ball, ball + vec(.20, s*.03, -.03))}
        F += [(f"thigh_{k}", hip + vec(0, s*.03, -.03), knee, .125, s, 0), (f"shin_{k}", knee, ank, .085, s, 0), (f"foot_{k}", ank, ball, .075, s, 0), (f"toe_{k}", ball + vec(.05, 0, 0), ball + vec(.27, s*.04, -.02), .10, s, 0)]
        legs[f"leg_{k}"] = dict(chain=[f"thigh_{k}", f"shin_{k}", f"foot_{k}", f"toe_{k}"])
    sho, elb, wri = up(-0.02, .47, 1.83), up(-0.10, .80, 1.44), up(0.20, .80, 1.09); f = unit_(up(.65, .75, .19) - up(.20, .80, 1.09)); tip = wri + f*.30
    B |= {"clavicle_l": ("spine_03", up(-0.02, .16, 1.84), sho), "arm_l": ("clavicle_l", sho, elb), "fore_l": ("arm_l", elb, wri), "hand_l": ("fore_l", wri, wri + f*.22), "fingers_l": ("hand_l", wri + f*.22, tip + f*.25)}
    F += [("clavicle_l", up(-0.05, .28, 1.88), sho, .15, 1, 0), ("clavicle_l", up(-0.12, .62, 1.88), up(0.12, .62, 1.88), .115, 1, 1), ("arm_l", sho*.8 + elb*.2, elb, .115, 1, 0), ("fore_l", elb, wri, .095, 1, 0), ("hand_l", wri, wri + f*.2, .10, 1, 0), ("fingers_l", wri + f*.30, tip + f*.22, .14, 1, 0)]
    sho, elb, wri = up(-0.02, -.47, 1.83), up(-0.16, -.84, 1.47), up(0.21, -.96, 1.52); d = unit_(up(.70 + .21, .02 - .96, .71 + 1.52) - wri); c = lambda t, q=0: wri + d*t + unit_(up(-.71 + .21, -.96, .70 + 1.52) - wri)*q
    B |= {"clavicle_r": ("spine_03", up(-0.02, -.16, 1.84), sho), "arm_r": ("clavicle_r", sho, elb), "fore_r": ("arm_r", elb, wri), "hand_r": ("fore_r", wri, wri + d*.9)}
    F += [("clavicle_r", up(-0.05, -.28, 1.88), sho, .15, -1, 0), ("arm_r", sho*.8 + elb*.2, elb, .115, -1, 0), ("fore_r", elb, wri, .095, -1, 0), ("hand_r", c(.03), c(.24), .11, -1, 0), ("hand_r", c(.30, 0), c(.95, 0), .15, -1, 1), ("hand_r", c(.36, -.15), c(.93, -.15), .14, -1, 1)]
    for n, a, b, par, r in (("apron_f", (0.135, 0, 1.03), (0.17, 0, .52), "pelvis", .11), ("apron_b", (-0.31, 0, 1.11), (-0.36, 0, .58), "pelvis", .12)):
        B[n] = (par, a, b); F.append((n, vec(a) + vec(.02 if n[-1] == "f" else -.03, 0, -.10), b, r, 0, 0))
    a, b, c_, e = up(0.10, .60, 1.80), up(0.19, .52, 1.50), up(0.10, .40, 1.33), up(-0.15, .36, 1.12)                     # chain from the shoulder to the hook at the hip
    F += [("clavicle_l", a, (a + b)/2, .05, 1, 0), ("spine_02", (a + b)/2, b, .045, 1, 0), ("spine_02", b, c_, .045, 1, 0)]
    low = ["pelvis", "spine_01", "spine_02", "apron_f", "apron_b", "thigh_l", "shin_l"]
    return Rig(B, legs), F, dict(height=2.1, apart=[(["fore_l", "hand_l", "fingers_l"], low), (["head", "jaw"], ["clavicle_l", "arm_l", "clavicle_r", "arm_r"])])


def unit_(v):
    return v/np.linalg.norm(v)


def sporemaw():
    B = {"root": (None, (0, 0, 0), (0.3, 0, 0)), "pelvis": ("root", (-0.10, 0, 1.42), (-0.42, 0, 1.34)), "chest": ("pelvis", (-0.05, 0, 1.46), (0.26, 0, 1.45)),
         "sack": ("pelvis", (-0.13, 0, 1.36), (-0.16, 0, .80)), "drips": ("sack", (-0.16, 0, .80), (-0.16, 0, .55)),
         "neck_01": ("chest", (0.26, 0, 1.45), (0.46, 0, 1.60)), "neck_02": ("neck_01", (0.46, 0, 1.60), (0.70, 0, 1.70)), "head": ("neck_02", (0.70, 0, 1.70), (1.10, 0, 1.68)), "bulb": ("neck_01", (0.48, 0, 1.56), (0.68, 0, 1.48))}
    F = [("pelvis", (-0.60, 0, 1.25), (-0.12, 0, 1.45), .15, 0, 0), ("chest", (0.0, 0, 1.48), (0.24, 0, 1.43), .17, 0, 0), ("sack", (-0.13, 0, 1.12), (-0.13, 0, .92), .33, 0, 0), ("drips", (-0.36, 0, .66), (0.10, 0, .66), .11, 0, 0),
         ("neck_01", (0.30, 0, 1.47), (0.44, 0, 1.59), .12, 0, 0), ("neck_02", (0.48, 0, 1.62), (0.68, 0, 1.71), .11, 0, 0), ("bulb", (0.56, 0, 1.49), (0.66, 0, 1.50), .115, 0, 0),
         ("head", (0.80, 0, 1.72), (1.08, 0, 1.68), .20, 0, 1), ("head", (0.70, 0, 1.92), (0.40, 0, 2.05), .05, 0, 1), ("head", (0.98, .1, 1.6), (0.98, -.1, 1.6), .15, 0, 1)]
    for s in (1, -1):
        F += [("head", (0.84, s*.18, 1.50), (0.95, s*.30, 1.40), .05, s, 1), ("head", (0.95, s*.30, 1.40), (1.12, s*.275, 1.29), .05, s, 1), ("head", (1.12, s*.275, 1.29), (1.24, s*.13, 1.27), .05, s, 1), ("head", (0.88, s*.10, 1.80), (0.48, s*.235, 2.02), .06, s, 1), ("head", (0.48, s*.235, 2.02), (0.36, s*.26, 2.14), .05, s, 1)]
    for x, h in ((-0.30, 1.75), (-0.05, 1.85), (0.12, 1.8)):                                                            # bone vents
        F.append(("pelvis" if x < 0 else "chest", (x, 0, 1.55), (x - .08, 0, h), .12, 0, 0))
    t, names = chainbones("tail", "pelvis", [(-0.60, 0, 1.24), (-0.80, .015, 1.25), (-0.91, .05, 1.43)]); B |= t; F += [(n, t[n][1], t[n][2], .06, 0, 0) for n in names]
    legs = {}
    for k, s in S.items():
        for w, par, J in (("fore", "chest", ((0.24, s*.17, 1.42), (0.42 + .06*s, s*.66, 1.80), (0.80 + .12*s, s*.88, .70), (0.72 + .14*s, s*.80, .02))),
                          ("hind", "pelvis", ((-0.44, s*.14, 1.30), (-0.62 + .05*s, s*.64, 1.66), (-1.02 + .08*s, s*.84, .64), (-0.93 + .08*s, s*.77, .02)))):
            a, b, c, e = map(vec, J); n = [f"{w}_{j}_{k}" for j in ("thigh", "shin", "foot")]
            B |= {n[0]: (par, a, b), n[1]: (n[0], b, c), n[2]: (n[1], c, e)}
            F += [(n[0], a*.85 + b*.15, b, .075, s, 0), (n[0], b, b + unit_(b - (a + c)/2)*.10, .06, s, 0), (n[1], b*.93 + c*.07, c, .07, s, 0), (n[1], b, b + unit_(b - a*.4 - c*.6)*.25, .05, s, 1), (n[2], c, e, .055, s, 0), (n[2], e, e + vec(.08 if w == "fore" else -.08, 0, 0), .07, s, 0)]
            legs[f"{w}_{k}"] = dict(chain=n)
    return Rig(B, legs), F, dict(tail=names, height=1.9)


def broodtyrant():
    hd = lambda *p: moved(p, (0.9, 0, 2.15), pitch=-5, move=(0.06, 0, 0.17))
    B = {"root": (None, (0, 0, 0), (0.5, 0, 0)), "pelvis": ("root", (-0.85, 0, 1.45), (-1.25, 0, 1.28)), "spine_01": ("pelvis", (-0.85, 0, 1.45), (-0.25, 0, 1.75)), "spine_02": ("spine_01", (-0.25, 0, 1.75), (0.42, 0, 2.00)),
         "neck": ("spine_02", (0.42, 0, 2.05), hd(0.92, 0, 2.18)), "head": ("neck", hd(0.92, 0, 2.18), hd(1.58, 0, 2.02))}
    F = [("pelvis", (-0.85, 0, 1.40), (-1.25, 0, 1.28), .36, 0, 0), ("spine_01", (-0.72, 0, 1.45), (-0.28, 0, 1.62), .47, 0, 0), ("spine_02", (-0.15, 0, 1.72), (0.45, 0, 1.75), .56, 0, 0),
         ("neck", (0.55, 0, 2.12), hd(0.86, 0, 2.18), .30, 0, 0), ("head", hd(1.05, 0, 2.25), hd(1.55, 0, 2.06), .21, 0, 1)]
    legs = {}
    for k, s in S.items():
        for pts, r in (([(1.10, .15, 2.38), (0.98, .42, 2.56), (1.10, .70, 2.72), (1.38, .78, 2.92)], .13), ([(1.00, .13, 2.38), (0.78, .32, 2.66), (0.70, .44, 2.92), (0.80, .46, 3.14)], .12), ([(1.05, .20, 2.26), (0.98, .48, 2.26), (1.10, .72, 2.20), (1.36, .80, 2.14)], .11), ([(1.20, .07, 2.40), (1.12, .10, 2.58), (1.14, .11, 2.76)], .09), ([(1.0, .17, 2.3), (.82, .19, 2.5)], .08)):
            F += [("head", hd(p[0], s*p[1], p[2]), hd(q[0], s*q[1], q[2]), r, s, 1) for p, q in zip(pts, pts[1:])]
        B[f"jaw_{k}"] = ("head", hd(1.12, s*.20, 2.02), hd(1.60, s*.08, 1.71)); J = [(1.11, .23, 1.90), (1.28, .225, 1.76), (1.50, .15, 1.69), (1.63, .05, 1.72)]
        F += [(f"jaw_{k}", hd(p[0], s*p[1], p[2]), hd(q[0], s*q[1], q[2]), .085, s, 1) for p, q in zip(J, J[1:])] + [(f"jaw_{k}", hd(p[0], s*p[1], p[2]), hd(q[0], s*q[1], q[2]), .08, s, 1) for p, q in zip([(1.16, .24, 1.93), (1.34, .40, 1.80), (1.62, .38, 1.70)], [(1.34, .40, 1.80), (1.62, .38, 1.70), (1.80, .20, 1.72)])]
        step = .05 if s > 0 else .42; sho, elb, wri = vec(0.32, s*.78, 2.05), vec(0.12 + step*.4, s*1.08, 1.22), vec(0.58 + step, s*1.02, .42); kn = wri + vec(.27, 0, -.34)
        B |= {f"clavicle_{k}": ("spine_02", (0.30, s*.30, 2.05), sho), f"arm_{k}": (f"clavicle_{k}", sho, elb), f"fore_{k}": (f"arm_{k}", elb, wri), f"hand_{k}": (f"fore_{k}", wri, kn)}
        F += [(f"clavicle_{k}", (0.30, s*.62, 2.08), sho, .30, s, 0), (f"clavicle_{k}", (0.12, s*.92, 2.30), (0.50, s*.92, 2.30), .24, s, 1), (f"arm_{k}", sho*.72 + elb*.28, elb, .24, s, 0), (f"fore_{k}", elb, wri, .22, s, 0), (f"hand_{k}", wri + vec(.05, 0, -.08), kn, .24, s, 0), (f"hand_{k}", kn, kn + vec(.22, 0, 0), .24, s, 0)]
        step = .10 if s > 0 else -.12; hip, knee, ank, ball = vec(-1.05, s*.40, 1.30), vec(-0.72 + step, s*.68, .82), vec(-1.18 + step, s*.66, .44), vec(-0.90 + step, s*.70, .11)
        B |= {f"thigh_{k}": ("pelvis", hip, knee), f"shin_{k}": (f"thigh_{k}", knee, ank), f"foot_{k}": (f"shin_{k}", ank, ball), f"toe_{k}": (f"foot_{k}", ball, ball + vec(.34, s*.02, -.04))}
        F += [(f"thigh_{k}", hip*.85 + knee*.15, knee, .23, s, 0), (f"shin_{k}", knee, ank, .15, s, 0), (f"foot_{k}", ank, ball, .13, s, 0), (f"toe_{k}", ball + vec(.08, 0, 0), ball + vec(.42, 0, -.03), .17, s, 0)]
        legs[f"fore_{k}"] = dict(chain=[f"arm_{k}", f"fore_{k}", f"hand_{k}"]); legs[f"hind_{k}"] = dict(chain=[f"thigh_{k}", f"shin_{k}", f"foot_{k}", f"toe_{k}"])
    F += [("jaw_l", hd(*p), hd(*q), .075, 0, 1) for p, q in (((1.32, 0, 1.87), (1.52, .03, 1.83)), ((1.52, .03, 1.83), (1.72, .09, 1.79)), ((1.72, .09, 1.79), (1.80, .12, 1.70)))]                     # tongue
    for i, (x, y, z, k, a) in enumerate(((-0.26, .60, 2.32, 1.0, 40), (-0.58, -.60, 2.16, 1.15, -50), (-0.56, .62, 2.04, .85, 70), (0.06, -.52, 2.50, .9, -25))):       # half-born Gnawlings
        f = rot(-22, a) @ vec(1, 0, 0); p = vec(x, y, z); n = f"young_{i + 1}"; B[n] = ("spine_01" if x < -.2 else "spine_02", p - f*.16*k - vec(0, 0, .12), p + f*.32*k); F.append((n, p - f*.05*k, p + f*.30*k, .13*k, 0, 0))
    B["chain"] = ("spine_02", (0.92, -.44, 1.66), (0.86, -.46, .75)); F += [("chain", (0.92, -.44, 1.55), (0.86, -.46, 1.25), .06, 0, 1), ("chain", (0.86, -.46, 1.25), (0.86, -.50, .65), .08, 0, 1)]
    t, names = chainbones("tail", "pelvis", [(-1.30, 0, 1.28), (-1.65, .05, 1.05), (-1.98, .16, .80), (-2.22, .30, .72), (-2.45, .46, .92)]); B |= t; F += [(n, t[n][1], t[n][2], r, 0, 0) for n, r in zip(names, (.25, .17, .13, .11))]
    return Rig(B, legs), F, dict(tail=names, height=2.6)


ALL = {"Gnawling": gnawling, "Husk": husk, "Sporemaw": sporemaw, "BroodTyrant": broodtyrant}

# What the game needs to know about each skeleton. Positions in metres like the sculpts: X forward, Y left, Z up.
# look: bones that turn to the player, chest to head. tilt: the body follows slopes. weak: (bone, centre, radius).
FACTS = {
    "Gnawling": dict(look=["neck", "head"], tilt=True, muzzle=("head", (0.62, 0, .40)),
                     weak=[("spine_01", (-0.12, 0, .58), .13), ("spine_01", (-0.25, 0, .55), .08), ("head", (0.47, 0, .485), .06)]),
    "Husk": dict(look=["spine_03", "neck", "head"], tilt=False, muzzle=("head", (0.80, 0, 1.75)), weak=[("spine_02", (0.19, -.07, 1.37), .16), ("head", (0.60, 0, 1.87), .10)]),
    "Sporemaw": dict(look=["neck_01", "neck_02", "head"], tilt=True, muzzle=("head", (1.15, 0, 1.56)),
                     weak=[("sack", (-0.18, 0, 1.00), .36), ("head", (0.95, .19, 1.745), .07), ("head", (0.95, -.19, 1.745), .07), ("head", (1.05, 0, 1.60), .13)]),
    "BroodTyrant": dict(look=["neck", "head"], tilt=True, muzzle=("head", (1.75, 0, 1.95)),
                        weak=[("spine_02", (0.80, 0, 1.60), .34), ("spine_02", (-0.18, .55, 2.22), .15), ("spine_02", (-0.15, -.58, 2.18), .15), ("spine_01", (-0.54, .53, 1.96), .15), ("spine_01", (-0.56, -.53, 2.05), .17),
                              ("pelvis", (-0.87, .45, 1.78), .14), ("pelvis", (-0.90, -.45, 1.77), .13), ("head", (1.35, .20, 2.40), .13), ("head", (1.35, -.20, 2.40), .13)]),
}
