"""Reusable body parts: muscles, clawed hands and feet, rows of teeth, ribs, horns, hooks and chains."""
import numpy as np
from .volume import vec, unit, curve, ADD, CUT

HIDE, MUSCLE, BONE, HORN, TEETH, GORE, GLOW, IRON, CHITIN, SAC, CLAW, LEATHER, DIM = range(13)


def lerp(a, b, t):
    return np.asarray(a, float)*(1 - t) + np.asarray(b, float)*t


def muscle(S, a, b, r, off=(0, 0, 0), belly=0.45, mat=HIDE, k=0.010, flat=None, ratio=1.0, ends=0.2, flay=0.0, heads=None, sym=False):
    """Lean muscle from a to b: a flattened sheet of uneven strands that tapers into tendons past both ends.

    `off` is the sideways bulge and `belly` where along it is thickest. It is always wider than it is thick and it
    melts into its neighbours at the ends, so nothing reads as a separate inflated ball."""
    a, b, off = vec(*a), vec(*b), vec(*off); ax = unit(b - a); n = np.linalg.norm(off)
    out = unit(off - ax*np.dot(off, ax)) if n > 1e-4 else unit(np.cross(ax, (0.3, 0.8, 0.5)))
    side = np.cross(ax, out); m = belly; off = off*0.80
    ts = np.array([-0.13, 0.0, m*0.5, m, m + (1 - m)*0.5, 1.0, 1.10]); w = np.array([-0.05, 0.12, 0.76, 1, 0.70, 0.10, -0.04])
    rr = np.array([0.10, 0.34, 0.84, 1, 0.74, 0.30, 0.09]); path = [lerp(a, b, t) + off*q for t, q in zip(ts, w)]
    if heads is None:
        heads = 1 if r < 0.030 else (2 if r < 0.050 else (3 if r < 0.085 else 5))
    S.sweep([p - out*r*0.12 for p in path], rr*r*(1.08 if heads == 1 else 1.0), mat, k*1.6, out, 0.62, flay=flay, sym=sym)
    if heads == 1:
        return
    hr = r*{2: 0.56, 3: 0.44, 5: 0.30}[heads]
    for i in range(heads):
        t = i/(heads - 1)*2 - 1 + S.rng.uniform(-0.12, 0.12); sh = S.rng.uniform(-0.12, 0.12); tw = S.rng.uniform(-0.45, 0.45)
        q = ts + np.array([0, 0, sh, sh, sh, 0, 0]); lift = r*(0.44 - 0.30*t*t)
        S.sweep([lerp(a, b, u) + off*z + side*(r*0.86*t*(0.25 + 0.75*max(z, 0)) + r*tw*(u - 0.5)) + out*lift*max(z, 0) for u, z in zip(q, w)],
                rr*hr*S.rng.uniform(0.75, 1.25), mat, 0.003 + 0.006*S.rng.random(), out, 0.70, flay=np.clip(flay + S.rng.uniform(-0.1, 0.1), 0, 1), sym=sym)


def claw(S, base, d, L, r, curl, mat=CLAW, sym=False, k=0.002):
    """Hooked claw: grows along d and bends towards curl."""
    base, d, c = vec(*base), unit(d), vec(*curl)
    S.sweep([base - d*r*0.8, base + d*L*0.35 + c*L*0.05, base + d*L*0.7 + c*L*0.22, base + d*L + c*L*0.55],
            [r*0.95, r, r*0.6, r*0.06], mat, k, np.cross(d, c), 0.72, sym=sym)


def hand(S, wrist, fwd, palm, size, spread=0.5, curl=0.6, fingers=3, claw_len=1.0, thumb=1, flay=0.1, mat=HIDE):
    """Heavy clawed hand. fwd: along the hand, palm: direction the palm faces, thumb: +1/-1 side."""
    w, f, p = vec(*wrist), unit(fwd), unit(palm); p = unit(p - f*np.dot(p, f)); s = np.cross(f, p)*thumb
    S.ell(w + f*size*0.42, (size*0.5, size*0.42, size*0.22), mat, 0.03, f, -p, flay=flay)
    S.ell(w + f*size*0.3 + s*size*0.3 + p*size*0.08, (size*0.34, size*0.17, size*0.17), mat, 0.02, f + s*0.5, -p, flay=flay)
    for i in range(fingers):
        t = i/(fingers - 1)*2 - 1
        root = w + f*size*(0.82 - 0.1*abs(t)) + s*t*size*0.34
        d = unit(f + s*t*spread*0.55); L = size*(0.88 - 0.16*abs(t - 0.1)); r = size*0.135
        j1 = root + (d*0.95 - p*0.15)*L*0.48; j2 = j1 + unit(d + p*curl*1.1)*L*0.36; j3 = j2 + unit(d*0.75 + p*curl*1.9)*L*0.24
        muscle(S, w + f*size*0.25 + s*t*size*0.22 - p*size*0.14, root - p*size*0.05, r*0.55, -p*size*0.05, mat=mat, k=0.012, flay=flay)
        S.sweep([root - d*size*0.12, root, lerp(root, j1, 0.5), j1], [r, r*1.12, r*0.88, r*1.0], mat, 0.014, flay=flay)
        S.sweep([j1, lerp(j1, j2, 0.5), j2], [r*1.0, r*0.8, r*0.88], mat, 0.010, flay=flay)
        S.sweep([j2, j3], [r*0.98, r*0.72], mat, 0.008, flay=flay)
        S.ell(j1 - p*r*0.62, r*0.58, BONE, 0.006)
        claw(S, j3, unit(d*0.6 + p*curl*1.6), L*0.55*claw_len, r*0.72, unit(p - d*0.4))
    a = w + f*size*0.32 + s*size*0.42; b = a + unit(f*0.6 + s*0.75 + p*0.35)*size*0.42; c = b + unit(f + p*0.7)*size*0.26
    r = size*0.13
    S.sweep([a, lerp(a, b, 0.5), b], [r*1.2, r, r*1.1], mat, 0.02, flay=flay)
    S.sweep([b, c], [r*1.05, r*0.7], mat, 0.008, flay=flay)
    claw(S, c, f*0.7 + p*0.8, size*0.5*claw_len, r*0.7, unit(p - f*0.3))


def foot(S, ankle, ball, size, toes=3, spread=0.5, claw_len=1.0, flay=0.0, mat=HIDE):
    """Splayed clawed foot; toes run forward from the ball and press on the ground (z=0)."""
    a, b = vec(*ankle), vec(*ball); f = unit((b - a)*vec(1, 1, 0) + vec(1e-3, 0, 0)); s = np.cross((0, 0, 1), f)
    for q in (-1, 0, 1):
        muscle(S, a + s*q*size*0.1, b + s*q*size*0.26 + vec(0, 0, size*0.08), size*0.12, vec(0, 0, size*0.05), mat=mat, k=0.016, flay=flay)
    S.ell(b, (size*0.36, size*0.42, size*0.24), mat, 0.03, f, flay=flay)
    for i in range(toes):
        t = i/(toes - 1)*2 - 1; d = unit(f + s*t*spread); r = size*0.15
        k0 = b + s*t*size*0.26 + f*size*0.1; k1 = k0 + d*size*0.3; k1[2] = size*0.27; k2 = k0 + d*size*0.58; k2[2] = r*0.95
        S.sweep([k0, k1, lerp(k1, k2, 0.55), k2], [r*1.15, r*1.15, r*0.85, r*1.0], mat, 0.012, flay=flay)
        S.ell(k1 + vec(0, 0, r*0.75), r*0.6, BONE, 0.006)
        claw(S, k2 + vec(0, 0, r*0.15), d + vec(0, 0, 0.12), size*0.42*claw_len, r*0.78, (0, 0, -0.75))
    h = a - f*size*0.05; claw(S, h + vec(0, 0, -size*0.12), -f*0.5 + vec(0, 0, -0.5), size*0.34*claw_len, size*0.09, f*0.6)


def teeth(S, path, d, length, r, n, lean=(0, 0, 0), jitter=0.25, mat=TEETH, fangs=(), gum=0.0, sym=False):
    """Row of teeth on a path, pointing along d. fangs: indices made much longer. gum>0 lays a ridge of gum."""
    c = curve(path, 8); d = unit(d); idx = np.linspace(0, len(c) - 1, n)
    if gum:
        S.sweep(path, gum, GORE, 0.008, sym=sym)
    for i, q in enumerate(idx):
        p = np.array([np.interp(q, np.arange(len(c)), c[:, j]) for j in range(3)])
        L = length*(1 + S.rng.uniform(-jitter, jitter)*1.2)*(1.9 if i in fangs else 1); w = r*(1.45 if i in fangs else S.rng.uniform(0.85, 1.15))
        dd = unit(d + S.rng.normal(0, jitter*0.35, 3)); e = p + dd*L + np.asarray(lean, float)*L
        S.sweep([p - dd*w*0.8, lerp(p, e, 0.45) + S.rng.normal(0, 0.03, 3)*L, e], [w, w*0.72, w*0.08], mat, 0.002, n=3, sym=sym)


def spike(S, base, d, L, r, bend=(0, 0, 0), mat=BONE, k=0.012, sym=False):
    b, d, c = vec(*base), unit(d), vec(*bend)
    S.sweep([b - d*r, b + d*L*0.4 + c*0.25, b + d*L*0.75 + c*0.65, b + d*L + c], [r*1.25, r*0.78, r*0.42, r*0.05], mat, k, sym=sym)


def chain(S, pts, link, r, mat=IRON):
    """Hanging chain of real interlocked links along pts."""
    c = curve(pts, 24); seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; step = link*1.45
    for i in range(int(seg[-1]/step)):
        p = np.array([np.interp((i + 0.5)*step, seg, c[:, j]) for j in range(3)])
        q = np.array([np.interp((i + 0.5)*step + 0.01, seg, c[:, j]) for j in range(3)]); t = unit(q - p)
        a = unit(np.cross(t, (0.2, 1, 0.1))); b = np.cross(t, a); s = a if i % 2 else b
        A = np.linspace(0, 2*np.pi, 13); S.sweep([p + t*np.cos(x)*link + s*np.sin(x)*link*0.62 for x in A], r, mat, 0.0015, n=2)


def hook(S, top, d, L, r, side, mat=IRON):
    """Butcher's hook: shank along d, then a round bend towards side and a sharp tip."""
    p, d, s = vec(*top), unit(d), unit(side); R = L*0.3; c = p + d*(L - R) + s*R
    arc = [c + (-s*np.cos(x) + d*np.sin(x))*R for x in np.linspace(0, 3.7, 9)]
    S.sweep([p, p + d*L*0.35] + arc, [r]*3 + [r]*5 + [r*0.8, r*0.5, r*0.1], mat, 0.002, n=4)


def rag(S, top, down, out, width, length, tail=0.35, mat=LEATHER, waves=3, th=0.007):
    """Hanging strip of torn leather made of overlapping folds. top: middle of the upper edge."""
    t, d, o = vec(*top), unit(down), unit(out); s = np.cross(d, o)
    for i in range(waves + 2):
        u = (i/(waves + 1) - 0.5)*width; L = length*(1 - 0.45*S.rng.random()*abs(2*u/width) - tail*S.rng.random()*0.6)
        bend = o*S.rng.uniform(-0.01, 0.03); p = t + s*u; w = width/(waves + 1)*0.72
        S.sweep([p, p + d*L*0.35 + bend, p + d*L*0.7 + bend*0.4 + s*u*0.1, p + d*L + bend + s*u*0.18], [w, w*1.02, w*0.8, w*0.12], mat, 0.01, o, th/w*(1.4 if i % 2 else 1.0))
