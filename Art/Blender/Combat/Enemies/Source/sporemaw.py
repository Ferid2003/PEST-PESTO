"""Sporemaw: living artillery. A starved stalker on four stilt legs that carries a swollen spore sack under its
spine, a glowing throat, a ring-toothed maw under a hood of bone, and bone vents that lob acid spores."""
import numpy as np
from sculpt.volume import Sculpt, vec, unit, CUT
from sculpt.anatomy import *

VOXEL = 0.0042
LOOK = dict(hide="#54532F", hide2="#857C4C", hide_dark="#2B2A1E", muscle="#5C1914", muscle2="#8A4430", vein_col="#3E4A1E", veins=120,
            sac="#6B6034", wrinkle=1.35, pebble=1.2, blood=0.8, folds=1.3, bone="#A79C72", bone_dark="#4A4A2A", chitin="#1E2118", chitin2="#4C4A2C")
VIEW = dict(target=(0.05, 0, 1.0), dist=5.0)
SHOTS = dict(Hero=(38, 3, 0.98, None), Front=(6, 3, 0.95, None), Back=(148, 14, 1.0, None), Close=(20, 0, 0.42, (0.8, 0, 1.6)))


def body(S):
    S.sweep([(-0.62, 0, 1.22), (-0.42, 0, 1.36), (-0.10, 0, 1.52), (0.20, 0, 1.48), (0.36, 0, 1.40)], [0.075, 0.125, 0.14, 0.17, 0.12], HIDE, 0.04)
    S.ell((0.20, 0, 1.40), (0.21, 0.20, 0.20), HIDE, 0.05, flay=0.15); S.ell((-0.44, 0, 1.27), (0.17, 0.17, 0.14), HIDE, 0.05)
    for s in (1, -1):
        muscle(S, (0.22, s*0.16, 1.44), (-0.42, s*0.15, 1.30), 0.115, (0, s*0.10, -0.03), 0.45, flay=0.25)
    # spore sack slung under the spine
    S.ell((-0.13, 0, 1.08), (0.37, 0.26, 0.29), SAC, 0.03, (1, 0, 0.12)); S.ell((-0.33, 0.07, 0.86), (0.20, 0.18, 0.25), SAC, 0.05)
    S.ell((0.05, -0.09, 0.90), (0.16, 0.15, 0.20), SAC, 0.05)
    for i in range(34):                                                                                                # glowing ulcers on it
        d = unit(vec(S.rng.uniform(-1, 1), S.rng.uniform(-1, 1), S.rng.uniform(-1, 0.25))); r = 0.018 + 0.070*S.rng.random()**2.2
        p = vec(-0.13, 0, 1.06) + d*vec(0.40, 0.31, 0.34)*0.97
        S.sweep([p + (np.cross(d, unit(vec(d[1], -d[0], 0.01)))*np.sin(a) + unit(vec(d[1], -d[0], 0.01))*np.cos(a))*r for a in np.linspace(0, 6.283, 8)], r*0.32, HIDE, 0.014, n=3)
        S.ell(p + d*r*0.05, (r*0.90, r*S.rng.uniform(0.6, 0.95), r*S.rng.uniform(0.6, 0.95)), GLOW, 0.004, d)
        for a in S.rng.uniform(0, 6.283, 4):                                                                          # split, crusted rims
            u = unit(vec(d[1], -d[0], 0.01)); o = u*np.cos(a) + np.cross(d, u)*np.sin(a); S.sweep([p + o*r*1.5, p + o*r*1.0 + d*r*0.35, p + o*r*0.45 + d*r*0.95], [r*0.30, r*0.26, r*0.05], HIDE, 0.012, flay=0.6)
    for s in (1, -1):
        for i in range(7):                                                                                             # ribs gripping the sack
            x = 0.27 - i*0.105; w = 0.345 - 0.010*abs(i - 2)**2
            j = S.rng.uniform(-0.03, 0.03)
            S.sweep([(x, s*0.05, 1.56 - i*0.022), (x - 0.02, s*0.23, 1.44 - i*0.015), (x - 0.01, s*w, 1.20), (x + 0.03, s*(w + 0.005), 0.99 + j), (x + 0.07, s*(w - 0.08), 0.80 + j)],
                    [0.024, 0.026, 0.023, 0.017, 0.004], BONE, 0.012, (1, 0, 0), 1.35)
            muscle(S, (x - 0.045, s*0.12, 1.50 - i*0.02), (x - 0.03, s*(w - 0.015), 1.17), 0.034, (0, s*0.055, 0.015), flay=0.55, k=0.008)
        muscle(S, (0.32, s*0.06, 1.55), (-0.48, s*0.06, 1.38), 0.072, (0, s*0.01, 0.09), flay=0.15)
        muscle(S, (0.38, s*0.10, 1.34), (0.02, s*0.24, 1.32), 0.075, (0.03, s*0.06, -0.05), flay=0.4)
        for q in range(4):                                                                                             # loose folds of belly skin
            z = 0.93 - q*0.045; S.sweep([(0.16 - q*0.02, s*0.10, z), (0.0, s*(0.25 - q*0.03), z - 0.05), (-0.24, s*(0.25 - q*0.03), z - 0.06), (-0.42, s*0.10, z)], [0.008, 0.024, 0.024, 0.008], SAC, 0.022)
    for i in range(11):                                                                                                # torn flesh straps holding it up
        x = S.rng.uniform(-0.46, 0.22); sd = 1 if i % 2 else -1; dx = S.rng.uniform(-0.16, 0.16); w = S.rng.uniform(0.028, 0.055)
        S.sweep([(x, sd*0.14, 1.42), (x + dx*0.3, sd*0.285, 1.20), (x + dx*0.7, sd*0.27, 0.98), (x + dx, sd*0.13, 0.80), (x + dx*1.2, -sd*0.03, 0.735)],
                [w*1.5, w*1.1, w*0.8, w*0.6, w*0.3], HIDE, 0.022, flay=S.rng.uniform(0.2, 0.7), n=5)
    for i in range(5):                                                                                                 # drool of egg cords
        x, y = -0.36 + i*0.11, (-1)**i*0.07; L = 0.17 + 0.05*(i % 3); S.sweep([(x, y, 0.80), (x + 0.02, y*1.2, 0.76 - L*0.5), (x, y*1.1, 0.76 - L)], [0.022, 0.008, 0.012], MUSCLE, 0.02)
        S.ell((x, y*1.1, 0.735 - L), (0.030, 0.030, 0.042), DIM, 0.006)
    # mortar vents of bone along the back
    for x, y, h, r, lean in ((-0.02, 0.085, 0.30, 0.066, 0.15), (-0.20, -0.09, 0.36, 0.074, -0.1), (-0.37, 0.07, 0.27, 0.060, -0.3), (0.14, -0.08, 0.21, 0.050, 0.25)):
        b = vec(x, y, 1.54 - 0.45*max(0, -x - 0.05)); d = unit(vec(lean - 0.25, y*2.2, 1)); e = b + d*h
        S.sweep([b - d*0.07, b + d*h*0.3, b + d*h*0.75, e], [r*1.75, r*1.25, r*0.92, r*1.18], BONE, 0.03)
        S.sweep([b + d*h*0.35, e + d*0.05], [r*0.62, r*0.82], GORE, 0.008, op=CUT); S.ell(b + d*h*0.62, r*0.66, DIM, 0.003)
        for a in np.linspace(0, 6.283, 7)[:-1]:
            o = np.cross(d, (np.cos(a), np.sin(a), 0.01)); o = unit(o); spike(S, e + o*r*0.92 - d*0.02, d + o*0.5, 0.055 + 0.03*S.rng.random(), 0.014, k=0.008)
            S.sweep([b - d*0.03 + o*r*2.1, b + d*h*0.25 + o*r*1.2, b + d*h*0.6 + o*r*0.98], [0.030, 0.018, 0.006], HIDE, 0.018, flay=0.5)
    for i, x in enumerate(np.linspace(0.30, -0.60, 10)):
        z = np.interp(x, [-0.62, -0.42, -0.10, 0.20, 0.36], [1.29, 1.48, 1.66, 1.65, 1.55]); S.ell((x, 0, z), (0.034, 0.030, 0.045), BONE, 0.014)
        spike(S, (x, 0, z), (-0.5, 0, 1), 0.10, 0.018)
    S.sweep([(-0.58, 0, 1.25), (-0.74, 0, 1.22), (-0.86, 0.03, 1.30), (-0.90, 0.05, 1.42)], [0.065, 0.042, 0.026, 0.006], HIDE, 0.03)


def leg(S, hip, knee, ank, tip, f):
    """Crane-fly leg: thick thigh, sharp knee, plated shin, a second joint, then a bare bone stilt."""
    hip, knee, ank, tip = map(lambda q: vec(*q), (hip, knee, ank, tip)); s = np.sign(hip[1]); up = unit(knee - hip); dn = unit(ank - knee); o = vec(0, s, 0)
    S.sweep([hip, lerp(hip, knee, 0.5), knee], [0.085, 0.060, 0.040], HIDE, 0.03); S.sweep([knee, lerp(knee, ank, 0.4), ank], [0.044, 0.040, 0.026], HIDE, 0.02)
    a = unit(np.cross(up, o)); a = a if a[2] > 0 else -a; b = unit(np.cross(a, up))
    muscle(S, hip - up*0.05 + a*0.05, knee - up*0.07 + a*0.012, 0.115, a*0.060, 0.30, flay=0.1); muscle(S, hip - a*0.06, knee - up*0.10 - a*0.02, 0.105, -a*0.075, 0.30, flay=0.38)
    muscle(S, hip + b*0.05, knee - up*0.08 + b*0.02, 0.085, b*0.05, 0.34, flay=0.25); muscle(S, hip - b*0.05, knee - up*0.08 - b*0.02, 0.085, -b*0.05, 0.34, flay=0.05)
    e = vec(f, 0, 0); q = unit(e - dn*np.dot(e, dn)); w = np.cross(dn, q); L = np.linalg.norm(ank - knee)
    muscle(S, knee - q*0.015, lerp(knee, ank, 0.55) - q*0.012, 0.072, -q*0.055, 0.30, flay=0.42); muscle(S, knee + w*0.02, lerp(knee, ank, 0.5), 0.050, w*0.03, 0.35, flay=0.15)
    muscle(S, knee - w*0.02, lerp(knee, ank, 0.5), 0.050, -w*0.03, 0.35, flay=0.15)
    for t in (-0.6, 0.0, 0.6):                                                                                         # tendons bridging to the lower joint
        S.sweep([lerp(knee, ank, 0.45) - q*0.035 + w*t*0.03, lerp(knee, ank, 0.75) - q*0.040 + w*t*0.026, ank - q*0.030 + w*t*0.02], [0.013, 0.0085, 0.011], MUSCLE, 0.010)
    S.ell(knee, (0.062, 0.066, 0.066), HIDE, 0.02); S.ell(ank, (0.050, 0.052, 0.056), BONE, 0.016)
    S.plate(knee + unit(up - dn)*0.045 + o*0.01, unit(up - dn) + o*0.3, -dn, (0.066, 0.100), CHITIN, 0.8, 0.014, 0.5, 0.2, ridge=0.025); spike(S, knee + unit(up - dn)*0.05, unit(up - dn*0.8) + o*0.2, 0.25, 0.036, (0, 0, 0.03), HORN)
    for i in range(3):                                                                                                 # thigh plates, overlapping towards the knee
        p = lerp(hip, knee, 0.30 + 0.22*i); S.plate(p + a*(0.098 - 0.018*i) + o*0.015, a + o*0.45 - up*0.25, up, (0.086 - 0.010*i, 0.100), CHITIN, 0.65, 0.013, 0.35, 0.2, ridge=0.018)
    for i in range(4):                                                                                                 # shin plates, each with a thorn
        p = lerp(knee, ank, 0.13 + 0.22*i); d = unit(q + o*0.55 + dn*-0.3); r = 0.074 - 0.009*i
        S.plate(p + d*(0.052 - 0.004*i), d, -dn, (r, 0.24*L), CHITIN, 0.6, 0.012, 0.30, 0.22, ridge=0.020); spike(S, p + d*0.075 + dn*0.06, d - dn*0.7, 0.085 - 0.01*i, 0.016, mat=HORN)
    S.sweep([ank - dn*0.06, ank, lerp(ank, tip, 0.30) + q*0.035, lerp(ank, tip, 0.65) + q*0.025, tip], [0.024, 0.040, 0.026, 0.031, 0.006], BONE, 0.014, w, 0.70)
    for t in (0.10, 0.28, 0.46):
        p = lerp(ank, tip, t); spike(S, p, -q*0.9 - unit(tip - ank)*0.5, 0.11 - t*0.10, 0.018)
    for i in range(6):
        r = w*np.cos(i*1.047) + q*np.sin(i*1.047); S.sweep([ank - dn*0.13 + r*0.036, ank - dn*0.02 + r*0.047, ank + dn*(0.04 + 0.07*S.rng.random()) + r*0.032], [0.022, 0.016, 0.003], HIDE, 0.010, flay=0.5)
    for a_ in (-0.5, 0.5):                                                                                             # split toes gripping the ground
        d = unit(q + w*a_*1.6 + vec(0, 0, -0.35)); p = lerp(ank, tip, 0.86); S.sweep([p, p + d*0.08 + (0, 0, 0.02), vec(*(p + d*0.17)[:2], 0.004)], [0.018, 0.016, 0.004], CLAW, 0.012)


def head(S):
    N = [(0.28, 0, 1.45), (0.46, 0, 1.60), (0.66, 0, 1.70), (0.86, 0, 1.66)]
    S.sweep(N, [0.13, 0.095, 0.090, 0.105], HIDE, 0.03, flay=0.2)
    for s in (1, -1):
        muscle(S, (0.22, s*0.13, 1.52), (0.80, s*0.07, 1.73), 0.066, (-0.03, s*0.05, 0.05), 0.4, flay=0.35); muscle(S, (0.30, s*0.14, 1.36), (0.80, s*0.085, 1.60), 0.052, (0.02, s*0.05, 0.02), 0.45, flay=0.65)
    # throat bulb, held by strands
    S.ell((0.60, 0, 1.515), (0.155, 0.125, 0.140), DIM, 0.012, (1, 0, 0.45))
    for i in range(6):
        t = i/5; c = lerp((0.44, 0, 1.44), (0.75, 0, 1.55), t); r = 0.095 + 0.045*np.sin(np.pi*t)
        S.sweep([c + vec(-0.02, np.cos(a)*r*0.98, np.sin(a)*r*1.08) for a in np.linspace(np.pi*0.98, np.pi*2.02, 7)], [0.016, 0.012, 0.009, 0.0075, 0.009, 0.012, 0.016], HIDE if i % 2 else MUSCLE, 0.014)
    # ring maw: ragged, overlapping lips around three rows of teeth
    c, d = vec(0.99, 0, 1.60), unit(vec(1, 0, -0.22)); u = vec(0, 1, 0); w = np.cross(d, u)*-1
    S.ell(c - d*0.11, (0.17, 0.190, 0.205), HIDE, 0.05, d, flay=0.3)
    def ring(R, z, a):
        a = np.asarray(a); return c + d*(z + 0.030*np.cos(2*a) - 0.018*np.sin(3*a + 0.6)) + (u*np.cos(a) + w*np.sin(a)*1.22)*R*(1 + 0.05*np.sin(3*a + 1.1))
    for i in range(13):
        a0 = 6.283*i/13 + S.rng.uniform(-0.1, 0.1); R = S.rng.uniform(0.165, 0.182); r = S.rng.uniform(0.018, 0.030)
        S.sweep([ring(R + 0.030, -0.075, a0 - 0.12), ring(R + 0.012, -0.01, a0), ring(R - 0.004, 0.040, a0 + 0.20), ring(R - 0.022, 0.012, a0 + 0.40)], [r*0.7, r*1.1, r, r*0.35], HIDE if i % 4 == 0 else MUSCLE, 0.010, flay=0.6)
    S.sweep([c - d*0.22, c - d*0.05, c + d*0.12], [0.070, 0.122, 0.158], GORE, 0.015, (0, 0, 1), 1.18, op=CUT)
    for R, z, m, L, r in ((0.160, 0.035, 15, 0.105, 0.0175), (0.130, -0.045, 12, 0.066, 0.0130)):
        for i in range(m):
            a = 6.283*(i + 0.6*S.rng.random())/m; p = ring(R, z, a); inn = unit(c + d*z - p); big = S.rng.random() < 0.3; L2 = L*S.rng.uniform(0.65, 1.0)*(1.65 if big else 1); r2 = r*(1.35 if big else 1)
            S.sweep([p - inn*0.016, p + inn*L2*0.35 + d*L2*0.45, p + inn*L2*0.80 + d*L2*0.30], [r2, r2*0.75, r2*0.08], TEETH, 0.004, n=3)
    # half a skull still clamped over it: brow, cheekbones, nose spur
    S.sweep([(0.70, 0, 1.80), (0.86, 0, 1.875), (1.00, 0, 1.860), (1.10, 0, 1.805)], [0.060, 0.072, 0.058, 0.022], BONE, 0.02, (0, 1, 0), 1.55)
    for x, z, L in ((0.98, 1.915, 0.085), (0.90, 1.935, 0.115), (0.81, 1.920, 0.10)):
        spike(S, (x, 0, z - 0.02), (-0.45, 0, 1), L, 0.026, (-0.03, 0, 0), k=0.02)
    spike(S, (1.04, 0, 1.860), (0.85, 0, 0.45), 0.13, 0.030, (0, 0, 0.05)); S.ell((1.070, 0, 1.825), (0.05, 0.016, 0.022), GORE, 0.006, (1, 0, -0.7), op=CUT)
    for s in (1, -1):
        S.sweep([(0.76, s*0.10, 1.80), (0.92, s*0.165, 1.825), (1.06, s*0.130, 1.815)], [0.040, 0.046, 0.016], BONE, 0.02)
        S.sweep([(0.74, s*0.13, 1.72), (0.85, s*0.235, 1.655), (0.98, s*0.250, 1.590), (1.08, s*0.215, 1.510)], [0.034, 0.034, 0.027, 0.006], BONE, 0.018, (0, 0, 1), 1.3)
    S.ell(c - d*0.13, (0.05, 0.060, 0.075), GLOW, 0.01, d)
    for a in np.linspace(0, 6.283, 6)[:-1]:
        S.sweep([ring(0.115, -0.08, a), ring(0.060, -0.075, a + 0.3), ring(0.015, -0.07, a + 0.6)], [0.024, 0.014, 0.008], MUSCLE, 0.012)
    for s in (1, -1):                                                                                                  # hooked mandibles
        S.sweep([(0.84, s*0.18, 1.50), (0.95, s*0.300, 1.40), (1.12, s*0.275, 1.29), (1.24, s*0.130, 1.27)], [0.040, 0.038, 0.024, 0.004], HORN, 0.016, (0, 0, 1), 1.2)
        muscle(S, (0.74, s*0.11, 1.60), (0.93, s*0.225, 1.47), 0.042, (0, s*0.03, 0.0), mat=MUSCLE)
        for x, y, z, r in ((0.955, 0.196, 1.745, 0.025), (0.880, 0.198, 1.745, 0.019), (1.020, 0.176, 1.735, 0.017)):
            S.ell((x, s*(y + 0.004), z), (r*1.5, r*1.2, r*1.15), GORE, 0.006, (1, s*0.8, 0), op=CUT); S.ell((x - 0.002, s*(y - 0.008), z), r, GLOW, 0.002)
        # torn hood of bone, swept back
        S.plate((0.76, s*0.115, 1.845), (0.25, s*0.55, 1), (-1, s*0.18, 0.42), (0.105, 0.215), BONE, 0.5, 0.014, 0.65, 0.25, ridge=0.02)
        S.sweep([(0.88, s*0.10, 1.80), (0.70, s*0.17, 1.90), (0.48, s*0.235, 2.02), (0.36, s*0.26, 2.14)], [0.036, 0.034, 0.022, 0.003], HORN, 0.014)
    S.plate((0.85, 0, 1.835), (0.45, 0, 1), (-1, 0, 0.4), (0.075, 0.135), BONE, 0.6, 0.014, 0.4, 0.2, ridge=0.025)


def build():
    S = Sculpt(21); body(S)
    for s in (1, -1):
        leg(S, (0.24, s*0.17, 1.42), (0.42 + 0.06*s, s*0.66, 1.80), (0.80 + 0.12*s, s*0.88, 0.70), (0.72 + 0.14*s, s*0.80, 0.0), 1)
        leg(S, (-0.44, s*0.14, 1.30), (-0.62 + 0.05*s, s*0.64, 1.66), (-1.02 + 0.08*s, s*0.84, 0.64), (-0.93 + 0.08*s, s*0.77, 0.0), -1)
    head(S); return S
