"""Gnawling: swarm fodder. A skinless rat-hound, crouched to leap, with a jaw that splits in two, chisel incisors
made for gnawing bone, a ridge of spines and swollen Blight sacs erupting from its back."""
import numpy as np
from sculpt.volume import Sculpt, vec, unit, CUT
from sculpt.anatomy import *

VOXEL = 0.0024
LOOK = dict(hide="#3E2C22", hide2="#7A5B43", hide_dark="#17100D", muscle="#641410", muscle2="#98382A", bone="#A98F66", bone_dark="#4A2C1C", folds=0.55, veins=60, vein_col="#3B1626",
            wrinkle=0.9, fibre=1.35, blood=1.1)
VIEW = dict(target=(0.05, 0, 0.36), dist=2.5)
SHOTS = dict(Hero=(42, 9, 0.88, None), Front=(-10, 8, 0.8, None), Back=(140, 24, 0.9, None), Close=(28, 6, 0.42, (0.45, 0, 0.42)))


def body(S):
    # starved trunk: a deep keel of a chest, then almost nothing until the hips
    S.sweep([(-0.38, 0, 0.44), (-0.22, 0, 0.485), (-0.05, 0, 0.485), (0.10, 0, 0.445), (0.26, 0, 0.44)], [0.050, 0.042, 0.066, 0.090, 0.060], HIDE, 0.03, flay=0.1)
    S.ell((0.07, 0, 0.415), (0.135, 0.078, 0.115), HIDE, 0.03, (1, 0, -0.25), flay=0.25)
    S.sweep([(0.17, 0, 0.330), (0.06, 0, 0.300), (-0.05, 0, 0.345)], [0.014, 0.020, 0.008], BONE, 0.02)                         # keel
    for s in (1, -1):
        muscle(S, (0.37, s*0.045, 0.485), (0.04, s*0.085, 0.545), 0.046, (0, s*0.020, 0.022), 0.5, flay=0.42, k=0.010)            # one long strap: skull to shoulder blade
        muscle(S, (0.35, s*0.050, 0.440), (0.11, s*0.105, 0.400), 0.038, (0, s*0.018, -0.012), 0.5, flay=0.62, k=0.010)           # and one below it to the foreleg
        muscle(S, (0.0, s*0.035, 0.560), (-0.36, s*0.038, 0.480), 0.030, (0, s*0.006, 0.022), flay=0.1, k=0.010)
        for i in range(9):                                                                                             # rib cage under stretched skin
            x = 0.115 - i*0.038; h = 1 - abs(i - 2)*0.055
            S.sweep([(x - 0.015, s*0.026, 0.552 - i*0.005), (x - 0.028, s*0.098*h, 0.492), (x - 0.004, s*0.104*h, 0.405 + i*0.004), (x + 0.045, s*0.045*h, 0.325 + i*0.012)],
                    [0.007, 0.0115, 0.0105, 0.005], BONE if i in (3, 4, 6, 7) else HIDE, 0.007)
        for q in range(3):                                                                                             # loose skin sagging in the hollow flank
            S.sweep([(-0.17 - q*0.02, s*0.060, 0.49 - q*0.02), (-0.21 - q*0.012, s*0.066, 0.425 - q*0.012), (-0.30, s*0.062, 0.395 - q*0.008), (-0.36, s*0.050, 0.41)], [0.004, 0.0085, 0.0085, 0.004], HIDE, 0.012)
        S.sweep([(-0.27, s*0.030, 0.505), (-0.335, s*0.074, 0.500), (-0.405, s*0.055, 0.445), (-0.43, s*0.030, 0.405)], [0.012, 0.022, 0.018, 0.010], BONE, 0.012, (0, 1, 0), 0.6)  # pelvis
    # sacs that have burst up through the spine, sunk in crusted craters
    for x, y, r in ((-0.045, 0.026, 0.056), (-0.135, -0.022, 0.066), (-0.225, 0.022, 0.050), (-0.090, 0.062, 0.030), (-0.180, -0.064, 0.030), (-0.285, -0.014, 0.034)):
        z = 0.560 - 0.22*max(0, -x - 0.12) - abs(y)*0.45; n = unit(vec(-0.1, y*6, 1)); u = unit(np.cross(n, (1, 0, 0))); w = np.cross(n, u)
        S.ell((x, y, z), (r*1.05, r*1.0, r*0.8), HIDE, 0.022, flay=0.7); S.ell(vec(x, y, z) + n*r*0.42, (r*0.86, r*0.82, r*0.84), GLOW, 0.002)
        for a_ in np.linspace(0, 6.283, 9)[:-1]:                                                                       # ragged rim of dead skin
            o = u*np.cos(a_) + w*np.sin(a_); c = vec(x, y, z) + n*r*0.35; q = S.rng.uniform(0.7, 1.35)
            S.sweep([c + o*r*1.15 - n*r*0.5, c + o*r*1.06 + n*r*0.05, c + o*r*0.80 + n*r*0.55*q], [r*0.34, r*0.24, r*0.04], HIDE, 0.008, flay=S.rng.uniform(0.0, 0.6))
    for i in range(12):                                                                                                # spines
        t = i/11; x = 0.24 - 0.62*t; z = np.interp(t, [0, .3, .6, 1], [0.480, 0.575, 0.560, 0.475]); L = 0.06 + 0.12*np.sin(np.pi*min(1, t*1.1 + 0.08))
        spike(S, (x, S.rng.uniform(-0.012, 0.012), z), (-0.55, S.rng.uniform(-0.25, 0.25), 1), L, 0.0115, (-0.03, 0, -0.01), k=0.008)
    # tail of bare vertebrae, whipped up
    P = curve([(-0.38, 0, 0.44), (-0.50, 0.02, 0.41), (-0.62, 0.07, 0.44), (-0.70, 0.12, 0.54), (-0.72, 0.13, 0.66)], 6)
    S.sweep(P[::3], np.linspace(0.030, 0.007, len(P[::3])), MUSCLE, 0.012)
    for i, p in enumerate(P[:-1]):
        r = 0.026*(1 - i/len(P)) + 0.006; t = unit(P[i+1] - p); S.ell(p, (r*0.55, r*1.15, r), BONE, 0.004, t); n = unit(vec(-t[2], 0, abs(t[0]) + 0.2))
        spike(S, p, n, r*1.7, r*0.35, -t*r*0.6, k=0.004)
    spike(S, P[-1], P[-1] - P[-2], 0.10, 0.012, (0.05, 0.0, 0.0))


def foreleg(S, s, lift):
    top, sho, elb, wri = vec(0.03, s*0.060, 0.565), vec(0.145, s*0.120, 0.400), vec(0.005, s*0.215, 0.285), vec(0.215 + lift, s*0.235, 0.090 + lift*0.6); fa = unit(wri - elb)
    S.plate((0.085, s*0.112, 0.485), (0.15, s*1, 0.45), top - sho, (0.036, 0.085), BONE, 0.35, 0.007, -0.45, 0.12, ridge=0.012)   # bare shoulder blade
    S.sweep([sho, elb], [0.026, 0.017], HIDE, 0.014)
    muscle(S, top + (0.02, s*0.02, -0.02), sho + (-0.01, s*0.020, -0.045), 0.032, (-0.02, s*0.022, 0), flay=0.2, k=0.009)
    muscle(S, sho + (0.01, s*0.012, 0.01), elb + (0.03, 0, 0.0), 0.028, (0.022, s*0.008, -0.008), flay=0.45, k=0.008)
    muscle(S, sho + (-0.045, s*0.012, 0.015), elb + (-0.010, 0, 0.012), 0.034, (-0.026, s*0.006, 0.0), flay=0.1, k=0.008)
    side = unit(np.cross(fa, (0, 0, 1))); up = np.cross(side, fa)                                                       # two forearm bones with a gap, tendons on top
    S.sweep([elb - fa*0.055 + up*0.008, elb, lerp(elb, wri, 0.5) + side*0.013 - up*0.004, wri + side*0.008], [0.009, 0.0175, 0.0105, 0.0125], BONE, 0.007)
    S.sweep([elb + up*0.012, lerp(elb, wri, 0.5) - side*0.012 + up*0.008, wri - side*0.008], [0.015, 0.0100, 0.0120], HIDE, 0.007)
    muscle(S, elb + up*0.014, lerp(elb, wri, 0.62) + up*0.012, 0.027, up*0.018 + vec(0, s*0.012, 0), 0.35, flay=0.35, k=0.007); muscle(S, elb - up*0.010, lerp(elb, wri, 0.55) - up*0.012, 0.022, -up*0.014, 0.35, flay=0.6, k=0.007)
    for q in (-1, 0, 1):
        S.sweep([lerp(elb, wri, 0.5) + up*0.020 + side*q*0.007, wri + up*0.013 + side*q*0.009, wri + fa*0.045 + side*q*0.020], [0.0048, 0.0042, 0.0045], HIDE, 0.006)
    spike(S, elb - fa*0.045, (-1, s*0.3, 0.35), 0.075, 0.012, (0, 0, 0.02))
    if lift:
        hand(S, wri, (0.85, 0, -0.35), (0.1, 0, -1), 0.110, 1.0, 0.65, 4, 1.6, -s, 0.1)
    else:
        foot(S, wri, wri + (0.055, 0, -0.057), 0.115, 4, 0.8, 1.6, 0.1)


def hindleg(S, s, back):
    hip, knee, ank = vec(-0.34, s*0.075, 0.42), vec(-0.18 - back*0.6, s*0.165, 0.265), vec(-0.40 - back, s*0.165, 0.15)
    S.sweep([hip, knee], [0.040, 0.028], HIDE, 0.012); S.sweep([knee, ank], [0.026, 0.016], HIDE, 0.012)
    muscle(S, hip + (0.03, s*0.02, 0.04), knee + (0.01, 0, 0.02), 0.048, (0.040, s*0.022, 0.022), flay=0.15, k=0.006)
    muscle(S, hip + (-0.05, s*0.02, 0.0), knee + (-0.03, 0, -0.01), 0.046, (-0.036, s*0.018, -0.02), flay=0.4, k=0.006)
    muscle(S, hip + (0.0, s*0.035, 0.04), knee + (-0.01, s*0.02, 0.01), 0.036, (0.0, s*0.028, 0.0), flay=0.1, k=0.006)
    muscle(S, knee + (-0.01, s*0.012, 0), ank + (0.0, 0, 0.012), 0.034, (-0.012, s*0.014, 0.03), 0.3, flay=0.55, k=0.005)
    muscle(S, knee + (-0.02, 0, -0.015), ank + (0.01, 0, -0.008), 0.024, (0, 0, -0.018), 0.3, flay=0.3, k=0.005)
    spike(S, knee + (0.015, 0, 0.005), (0.9, s*0.2, 0.5), 0.055, 0.014)
    foot(S, ank, vec(ank[0] + 0.115, s*0.175, 0.045), 0.115, 3, 0.6, 1.3, 0.15)


def head(S):
    S.sweep([(0.18, 0, 0.44), (0.36, 0, 0.45)], [0.062, 0.048], HIDE, 0.02, flay=0.3)
    # long rodent skull, hide only left on the crown and cheeks
    S.ell((0.41, 0, 0.485), (0.095, 0.066, 0.058), HIDE, 0.015, (1, 0, -0.15), flay=0.15)
    S.sweep([(0.42, 0, 0.485), (0.52, 0, 0.475), (0.62, 0, 0.445), (0.668, 0, 0.425)], [0.056, 0.044, 0.032, 0.026], BONE, 0.02, (0, 1, 0), 0.95)
    for s in (1, -1):
        S.sweep([(0.40, s*0.055, 0.525), (0.47, s*0.056, 0.520), (0.53, s*0.036, 0.492)], [0.015, 0.018, 0.008], BONE, 0.010)
        S.sweep([(0.38, s*0.066, 0.455), (0.46, s*0.076, 0.440), (0.55, s*0.040, 0.432)], [0.014, 0.014, 0.010], BONE, 0.008)
        S.ell((0.478, s*0.054, 0.484), (0.030, 0.026, 0.022), GORE, 0.005, (1, s*0.6, -0.3), op=CUT)
        S.ell((0.468, s*0.041, 0.484), 0.0155, GLOW, 0.002)
        S.ell((0.650, s*0.0125, 0.452), (0.034, 0.0090, 0.026), GORE, 0.003, (0.8, s*0.15, -0.6), op=CUT)
        # ears: torn to ragged strips, swept back
        for e, w, L in (((0.300, 0.094, 0.590), 0.022, 1.0), ((0.285, 0.108, 0.562), 0.015, 0.8), ((0.325, 0.080, 0.600), 0.013, 0.7)):
            S.sweep([(0.375, s*0.050, 0.515), (0.345, s*0.072, 0.545), lerp((0.345, s*0.072, 0.545), (e[0], s*e[1], e[2]), L)], [0.017, w, 0.002], HIDE, 0.006, (0.55, s*0.45, 0.6), 0.3, flay=0.3)
        # upper gnawing incisors and back teeth
        S.sweep([(0.655, s*0.0115, 0.425), (0.688, s*0.012, 0.385), (0.684, s*0.011, 0.330), (0.655, s*0.010, 0.292)], [0.0125, 0.0130, 0.0115, 0.004], TEETH, 0.002, (1, 0, 0), 0.65)
        teeth(S, [(0.635, s*0.024, 0.418), (0.56, s*0.036, 0.424), (0.46, s*0.050, 0.435)], (0, s*0.25, -1), 0.030, 0.0058, 9, fangs=(1, 4), gum=0.0085)
        # each half of the split lower jaw swings out on its own
        J = [(0.395, s*0.060, 0.445), (0.375, s*0.088, 0.372), (0.455, s*0.118, 0.330), (0.590, s*0.132, 0.283), (0.668, s*0.106, 0.283)]
        S.sweep(J, [0.020, 0.036, 0.030, 0.019, 0.011], BONE, 0.008, (0, 1, 0), 0.5)
        spike(S, (0.372, s*0.092, 0.362), (-0.8, s*0.35, -0.5), 0.050, 0.013); spike(S, (0.47, s*0.125, 0.315), (-0.1, s*0.5, -1), 0.036, 0.010)
        muscle(S, (0.41, s*0.062, 0.475), (0.43, s*0.105, 0.36), 0.026, (-0.005, s*0.022, 0), mat=MUSCLE, k=0.004)
        teeth(S, [(0.655, s*0.107, 0.297), (0.60, s*0.128, 0.303), (0.49, s*0.115, 0.338)], (0.05, -s*0.75, 1), 0.036, 0.0062, 9, fangs=(2, 5), gum=0.009)
        S.sweep([(0.660, s*0.108, 0.290), (0.705, s*0.085, 0.320), (0.715, s*0.060, 0.365)], [0.0125, 0.0105, 0.003], TEETH, 0.004)
        for u in (0.25, 0.5, 0.75):                                                                                    # skin webs stretched in the split
            a = lerp((0.43, s*0.05, 0.42), (0.55, s*0.035, 0.42), u); b = lerp((0.44, s*0.10, 0.345), (0.58, s*0.125, 0.31), u)
            S.sweep([a, lerp(a, b, 0.5) + (0, -s*0.006, 0.004), b], [0.009, 0.0032, 0.008], MUSCLE, 0.008)
    S.ell((0.45, 0, 0.405), (0.075, 0.045, 0.030), GORE, 0.012)
    S.sweep([(0.42, 0, 0.385), (0.52, 0.004, 0.350), (0.62, 0.02, 0.315), (0.72, 0.045, 0.325), (0.765, 0.055, 0.365)], [0.024, 0.022, 0.017, 0.010, 0.003], GORE, 0.01, (0, 0, 1), 0.6)
    for i in range(14):
        a = S.rng.uniform(-1, 1); spike(S, (0.33 + S.rng.uniform(-0.05, 0.05), a*0.045, 0.53 - abs(a)*0.02), (-0.8, a*0.5, 0.7), S.rng.uniform(0.03, 0.065), 0.0042, (-0.02, 0, -0.01), HORN, 0.003)


def build():
    S = Sculpt(9); body(S); foreleg(S, 1, 0.0); foreleg(S, -1, 0.10); hindleg(S, 1, 0.0); hindleg(S, -1, 0.09); head(S); return S
