"""Painted crop leaf atlas for Soft Ink: T_SI_Crops_C.png (RGBA, 2048, 4 x 4 cells), one real leaf type per cell.
Each leaf is shaded per pixel: outline, midrib, side veins with a soft quilted bulge between them, lighter rim, darker heart.

0 tomato leaf, 1 cabbage leaf, 2 carrot frond, 3 corn or wheat blade | 4 pumpkin leaf, 5 wheat ear, 6 basil sprig, 7 potato leaf
8 eggplant leaf, 9 pepper leaf, 10 cucumber leaf, 11 bean leaf | 12 lettuce leaf, 13 dandelion leaf, 14 yellow blossom, 15 white blossom
"""
import math, random, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as nd
N = 1024; R = random.Random(11)
hx = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)
Y, X = np.mgrid[0:N, 0:N]; X = (X + .5) / N - .5; Y = 1 - (Y + .5) / N                     # base of the leaf at (0, 0), tip at (0, 1)
sm = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))
_n = nd.zoom(np.random.RandomState(4).rand(20, 20), N / 20, order=3)[:N, :N]


def finish(al, k, vein, col, dark, light, vc, vs=.7):
    """k: 0 dark .. 1 light. vein: 0..1 mask."""
    k = np.clip(k + (_n - .5) * .22, 0, 1)[..., None]; c = np.where(k < .5, dark + (col - dark) * k * 2, col + (light - col) * (k * 2 - 1)); v = (np.clip(vein, 0, 1) * vs)[..., None]; c = c * (1 - v) + vc * v
    return np.concatenate([np.clip(c, 0, 255), np.clip(al, 0, 1)[..., None] * 255], -1)


def pinnate(hw, col, dark, light, vc, nv=7, slope=.75, rib=.012, edge=lambda u: 0 * u, stalk=.06, L=.96, vs=.7, ribend=.15, quilt=.30):
    """Leaf with one midrib. hw(u) is the half width as a share of the length."""
    y = Y / L; u = (y - stalk) / (1 - stalk); bend = .03 * np.sin(y * 3); v = X / L - bend * (y > 0); w = np.where((u > 0) & (u < 1), hw(np.clip(u, 1e-4, 1 - 1e-4)), 0) * (1 + edge(np.clip(u, 0, 1) * 1.0 + np.sign(v) * .013)); a = np.abs(v)
    d = w - a; al = sm(-.0012, .0012, d); st = sm(.0015, -.0015, a - rib * 1.1) * (y > 0) * (y < stalk + .05); s = (u - a * slope) * nv; f = np.abs((s % 1) - .5) * 2; r = a / np.maximum(w, 1e-4)
    vein = np.maximum(sm(rib * (1.15 - u) + .003, rib * (1.15 - u) * .4, a), sm(.86, .97, f) * sm(1.0, .5, r) * .75); k = .44 + quilt * (.5 - f) + .20 * r - .18 * (v > 0) + .12 * u + .22 * sm(.85, 1., r)
    return finish(np.maximum(al, st), np.where(st > al, .7, k), np.maximum(vein, st), col, dark, light, vc, vs)


def palmate(rad, angs, col, dark, light, vc, nv=6, cy=.36, L=.60, vs=.7, blotch=0):
    """Leaf with several main ribs fanning from the stalk. rad(a): outline radius by angle from the tip, in degrees."""
    x, y = X, Y - cy; r = np.hypot(x, y); a = np.degrees(np.arctan2(x, y)); w = rad(a) * L; al = sm(-.0015, .0015, w - r); best = np.full(X.shape, 9.); F = np.zeros(X.shape)
    for g in angs:
        q = math.radians(g); u = x * math.sin(q) + y * math.cos(q); v = np.abs(x * math.cos(q) - y * math.sin(q)); m = (np.abs((a - g + 180) % 360 - 180)); s = (u - v * .8) * nv / L; f = np.abs((s % 1) - .5) * 2; k = m < best; F = np.where(k, f, F); best = np.where(k, m, best); rib = sm(.010 * (1.1 - r / L) + .002, .003 * (1.1 - r / L), v) * (u > 0); F = np.where(rib > .5, 2, F)
    p = r / np.maximum(w, 1e-4); f = np.minimum(F, 1); vein = np.where(F > 1.5, 1, sm(.88, .98, f) * sm(1., .45, p) * .7) * al; k = .40 + .30 * (.5 - f) + .30 * p + .12 * (x < 0) + .2 * sm(.88, 1, p); vein = np.maximum(vein, blotch * sm(.62, .8, f) * sm(.9, .4, p) * sm(.45, .6, _n))
    return finish(al, k, vein, col, dark, light, vc, vs)


def place(parts):
    """Paste leaves: (image, base x, base y, angle from up, length)."""
    out = np.zeros((N, N, 4), float)
    for im, bx, by, ang, L in parts:
        q = math.radians(ang); dx, dy = X - bx, Y - by; u = (dx * math.sin(q) + dy * math.cos(q)) / L; v = (dx * math.cos(q) - dy * math.sin(q)) / L; m = (u > 0) & (u < 1) & (np.abs(v) < .5); jj = np.clip(((1 - u[m]) * N).astype(int), 0, N - 1); ii = np.clip(((v[m] + .5) * N).astype(int), 0, N - 1); s = im[jj, ii]; a = s[:, 3:] / 255; o = out[m]; sh = np.clip(1 - (1 - a) * 0, 0, 1); o[:, :3] = o[:, :3] * (1 - a) + s[:, :3] * a; o[:, 3:] = np.maximum(o[:, 3:], s[:, 3:]) * sh; out[m] = o
    return out
def stem(im, pts, w, c):
    pts = np.array(pts, float); d = np.full(X.shape, 9.)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]): e = np.array([x1 - x0, y1 - y0]); t = np.clip(((X - x0) * e[0] + (Y - y0) * e[1]) / (e @ e + 1e-9), 0, 1); d = np.minimum(d, np.hypot(X - x0 - t * e[0], Y - y0 - t * e[1]))
    a = sm(w, w - .002, d)[..., None]; out = im.copy(); out[..., :3] = im[..., :3] * (1 - a) + c * a; out[..., 3] = np.maximum(im[..., 3], a[..., 0] * 255); return out


oval = lambda W, p=.8, q=.85: (lambda u: W * np.sin(pi * u ** p) ** q)
pi = math.pi; G = [hx(h) for h in ("#5E9440", "#2F5F34", "#94BE5A", "#C6DC92")]


def cells():
    tooth = lambda n, k: (lambda u: k * (np.abs((u * n) % 1 - .5) * 2 - .5) * 2)
    lob = lambda n, k, t=23, j=.05: (lambda u: k * np.sin(u * n * 2 * pi) + j * np.sin(u * t * 2 * pi))
    c = [None] * 16
    tl = [pinnate(oval(.27, .72), *[hx(h) for h in (a, "#2C5A30", "#8FB852", "#B9D584")], nv=6, edge=lob(4.3, .17, 13, .07), quilt=.34) for a in ("#55893A", "#4C8038")]
    P = [(tl[0], 0, .60, 0, .40)]
    for y, L, a in ((.60, .34, 58), (.42, .38, 68), (.27, .30, 74)): P = [(tl[1], 0, y, -a, L), (tl[0], 0, y - .02, a, L * .96)] + P
    for y, L in ((.52, .11), (.35, .12)): P = [(tl[0], 0, y, -70, L), (tl[1], 0, y, 70, L)] + P
    c[0] = stem(place(P), [(0, 0), (.006, .35), (0, .62)], .008, hx("#8CA85A"))
    c[1] = pinnate(lambda u: .47 * np.sin(pi * np.clip(u, 0, 1) ** .74) ** .52, *[hx(h) for h in ("#7FB07A", "#437F5C", "#BCD9A0", "#EAF3CF")], nv=5.5, slope=.95, rib=.040, edge=lambda u: .035 * np.sin(u * 55) + .03 * np.sin(u * 23), stalk=.03, vs=.85, quilt=.30)
    out = np.zeros((N, N, 4)); segs = []                                               # carrot frond: three orders of fine leaflets
    def fr(x, y, a, L, o):
        q = math.radians(a); ex, ey = x + math.sin(q) * L, y + math.cos(q) * L; segs.append((x, y, ex, ey, .0075 if o == 0 else .0050 if o == 1 else .0125, o)); n = (6, 5)[o] if o < 2 else 0
        for i in range(n):
            t = .30 + .70 * (i / n) ** .85 if o == 0 else .22 + .78 * i / n
            for s in (-1, 1): fr(x + (ex - x) * t, y + (ey - y) * t, a + s * (58 - 20 * t), L * (.50 * (1.22 - t) if o == 0 else .34 * (1.15 - .75 * t)), o + 1)
    fr(0, 0, 0, .93, 0); D = np.full(X.shape, 9.); K = np.zeros(X.shape)
    for x0, y0, x1, y1, w, o in segs:
        i0, i1 = sorted((int((x0 + .5) * N), int((x1 + .5) * N))); j0, j1 = sorted((int((1 - y0) * N), int((1 - y1) * N))); sl = (slice(max(0, j0 - 14), min(N, j1 + 15)), slice(max(0, i0 - 14), min(N, i1 + 15))); xs, ys = X[sl], Y[sl]; ex, ey = x1 - x0, y1 - y0; t = np.clip(((xs - x0) * ex + (ys - y0) * ey) / (ex * ex + ey * ey + 1e-12), 0, 1); d = np.hypot(xs - x0 - t * ex, ys - y0 - t * ey) - w * (1 - .55 * t); m = d < D[sl]; D[sl] = np.where(m, d, D[sl]); K[sl] = np.where(m, .3 + .5 * t + R.uniform(-.2, .2), K[sl])
    c[2] = finish(sm(.001, -.001, D), K, 0 * X, *[hx(h) for h in ("#6BA53E", "#35702F", "#A4CB5C")], G[3])
    y = Y; v = np.abs(X); w = .40 * (1 - y ** 5) ** .5 * (.85 + .15 * np.minimum(1, y * 4)); par = np.abs((v * 34) % 1 - .5) * 2; c[3] = finish(sm(-.0015, .0015, w - v), .42 + .22 * (par - .5) + .30 * sm(.2, .4, v) + .15 * y - .14 * (X > 0), np.maximum(sm(.05, .015, v), sm(.9, 1, par) * .25), *[hx(h) for h in ("#6CA341", "#3A7234", "#A2C65C", "#D5E3A0")])
    rad = lambda dep, lobes, teeth, notch=.62, nw=16: (lambda a: (1 - dep * (.5 - .5 * np.cos(np.radians(a) * lobes)) ** 1.3 + teeth * np.sin(np.radians(a) * 37) + teeth * .6 * np.sin(np.radians(a) * 61)) * (1 - notch * np.exp(-(((a + 360) % 360 - 180) / nw) ** 2)) * (.80 + .20 * np.cos(np.radians(a) * .5) ** 2))
    c[4] = palmate(rad(.13, 5, .012), (0, 72, -72, 140, -140), *[hx(h) for h in ("#5E9444", "#2F6236", "#8FB95A", "#CFE0A4")], nv=6, cy=.42, L=.52, blotch=.40)
    ear = np.zeros((N, N, 4)); segw = [hx(h) for h in ("#DDAE52", "#A06C2A", "#F4D78C", "#FFF0BE")]; gr = pinnate(oval(.21, .7), *segw, nv=0.01, quilt=0, rib=.03, stalk=.0); P = []
    for i in range(9):
        y = .16 + i * .062
        for s in (-1, 1): P.append((gr, s * .012, y, s * 27, .20 * (1 - .035 * i)))
        P.append((gr, 0, y + .02, 0, .19 * (1 - .03 * i)))
    ear = place(P)
    for i in range(9):
        for s in (-1, 1): x0, y0 = s * .085, .32 + i * .055; ear = stem(ear, [(x0, y0), (s * (.12 + .012 * i), min(.99, y0 + .26 + .03 * R.random()))], .0040, hx("#EBCB7C"))
    c[5] = stem(ear, [(0, 0), (0, .2)], .013, hx("#D3AC58"))
    bl = [pinnate(oval(w, .85, .75), *[hx(h) for h in (a, "#2C6A30", "#97CC58", "#C4E38C")], nv=5, slope=1.1, quilt=.46, edge=lambda u: 0 * u, stalk=.05) for a, w in (("#5DA63A", .30), ("#4E9636", .31))]
    c[6] = stem(place([(bl[1], 0, .16, -82, .36), (bl[0], 0, .16, 80, .37), (bl[0], 0, .40, -62, .38), (bl[1], 0, .40, 64, .37), (bl[1], 0, .60, -36, .34), (bl[0], 0, .60, 38, .33), (bl[0], 0, .70, -8, .27), (bl[1], 0, .72, 12, .22)]), [(0, 0), (0, .66)], .010, hx("#86AE58"))
    pl = [pinnate(oval(.29, .8, .75), *[hx(h) for h in (a, "#31603A", "#83AC58", "#B4CC8C")], nv=6, quilt=.40, edge=lambda u: .03 * np.sin(u * 20)) for a in ("#548344", "#4A783E")]; P = [(pl[0], 0, .60, 0, .40)]
    for y, L, a in ((.56, .34, 62), (.38, .33, 70), (.22, .27, 76)): P = [(pl[1], 0, y, -a, L), (pl[0], 0, y - .02, a, L * .96)] + P
    c[7] = stem(place(P), [(0, 0), (.006, .35), (0, .62)], .008, hx("#86A060"))
    c[8] = pinnate(lambda u: .36 * np.sin(pi * u ** .68) ** .7, *[hx(h) for h in ("#648C50", "#345E42", "#9AB676", "#A08AA8")], nv=5, slope=.9, rib=.016, edge=lob(3.2, .09, 9, .02), stalk=.12, quilt=.34)
    c[9] = pinnate(lambda u: .235 * np.sin(pi * u ** .66) ** .95, *[hx(h) for h in ("#4F9338", "#28602C", "#8CC052", "#B8D888")], nv=6, slope=.7, rib=.012, stalk=.14, quilt=.34)
    c[10] = palmate(rad(.26, 5, .022, .55), (0, 72, -72, 140, -140), *[hx(h) for h in ("#659C46", "#356A36", "#9CC262", "#D0E2A2")], nv=5, cy=.42, L=.54)
    be = [pinnate(lambda u: .37 * np.sin(pi * u ** .56) ** .85, *[hx(h) for h in (a, "#35702F", "#9CCA5A", "#C8E094")], nv=5, slope=.9, quilt=.34, stalk=.08) for a in ("#64A03E", "#5A9438")]
    c[11] = stem(place([(be[1], 0, .30, -76, .44), (be[0], 0, .30, 76, .44), (be[0], 0, .40, 0, .58)]), [(0, 0), (0, .46)], .010, hx("#8CB05A"))
    c[12] = pinnate(lambda u: .42 * np.sin(pi * np.clip(u, 0, 1) ** .92) ** .5 * (.62 + .38 * u), *[hx(h) for h in ("#93C850", "#5A9A3C", "#CBE67E", "#F0F6CC")], nv=6, slope=1.1, rib=.034, edge=lambda u: .045 * np.sin(u * 95) + .05 * np.sin(u * 41), stalk=.0, quilt=.42)
    c[13] = pinnate(lambda u: .030 + .20 * u ** .6 * (1 - u) ** .40 * (.22 + .78 * (1 - (u * 4.6 + .25 * np.sin(u * 9)) % 1) ** .9), *[hx(h) for h in ("#6D9A44", "#3C6A36", "#A4C25E", "#D8D0A0")], nv=4.6, slope=-.25, rib=.016, stalk=.02, quilt=.2)
    def bloom(n, W, col, dark, light, eye, L=.46):
        pt = pinnate(oval(W, .8, .7), hx(col), hx(dark), hx(light), hx(light), nv=.01, quilt=0, rib=.02, stalk=0); im = place([(pt, 0, .5, i * 360 / n + R.uniform(-5, 5), L * R.uniform(.92, 1.04)) for i in range(n)]); r = np.hypot(X, Y - .5); a = sm(.075, .068, r)[..., None]; im[..., :3] = im[..., :3] * (1 - a) + hx(eye) * (1.1 - r[..., None] * 4) * a; return im
    c[14] = bloom(6, .27, "#F6C63A", "#D8902A", "#FFE88A", "#D98A24"); c[15] = bloom(5, .36, "#FBF6E8", "#D9CFC2", "#FFFFFF", "#E9C04A")
    return c


def main(out):
    S = N // 2; at = Image.new("RGBA", (S * 4, S * 4), (0, 0, 0, 0))
    for i, im in enumerate(cells()):
        a = im.copy(); l = a[..., :3].mean(-1, keepdims=True); a[..., :3] = (l + (a[..., :3] - l) * 1.12) * 1.03; e = max(2, N // 170); a[:e, :, 3] = 0; a[:, :e, 3] = 0; a[:, -e:, 3] = 0
        # bleed colour under the cut so mips have no halo
        idx = nd.distance_transform_edt(a[..., 3] < 250, return_distances=False, return_indices=True); a[..., :3] = a[..., :3][tuple(idx)]; at.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA").resize((S, S), Image.LANCZOS), (i % 4 * S, i // 4 * S))
    at.save(Path(out) / "T_SI_Crops_C.png"); return at


if __name__ == "__main__":
    main(sys.argv[1])
