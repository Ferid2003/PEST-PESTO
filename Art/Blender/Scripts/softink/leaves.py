"""Hand-drawn style leaf and flower atlas for Soft Ink plants. Output: T_SI_Leaves_C.png (RGBA), 2048, 4 x 4 cells.

Painted at 2x and downsampled. Colour is baked here (plants need two-tone leaves); tint stays available in the material.
Cells, row by row: olive spray, lemon spray, cypress tuft, bush spray | grass clump, dry grass, wheat ear leaf, fern weed |
geranium leaf, geranium flower head, lavender spike, daisy | poppy, bugloss (purple), bramble spray, vine leaf
"""
import sys, math, random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
C = 1024            # working cell size, saved at half
R = random.Random(7)


def hexc(h): return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
def mix(a, b, t): return tuple(int(x + (y - x) * t) for x, y in zip(a, b))
def vary(c, k=0.10):
    f = 1 + R.uniform(-k, k); g = R.uniform(-k, k) * 40
    return tuple(int(max(0, min(255, v * f + d))) for v, d in zip(c, (g, 0, -g)))


class Cell:
    def __init__(s): s.im = Image.new("RGBA", (C, C), (0, 0, 0, 0)); s.d = ImageDraw.Draw(s.im)

    def leaf(s, x, y, ang, L, W, col, dark, shape="oval", vein=True):
        """One leaf from its base (x, y): two-tone halves, midrib and side veins."""
        ca, sa = math.cos(ang), math.sin(ang)
        def P(u, v): return (x + (u * ca - v * sa) * L, y + (u * sa + v * ca) * L)
        n = 22
        def w(u):
            if shape == "oval": return math.sin(math.pi * min(1, u ** 0.8)) ** 0.85
            if shape == "lance": return math.sin(math.pi * u ** 0.7) ** 1.1
            if shape == "blade": return (1 - u) ** 0.7 * min(1, 0.35 + u * 4)
            if shape == "tooth": return math.sin(math.pi * min(1, u ** 0.75)) ** 0.8 * (1 + 0.13 * math.sin(u * 44))
        bend = R.uniform(-0.10, 0.10)
        us = [i / n for i in range(n + 1)]
        mid = [(u, bend * math.sin(u * math.pi)) for u in us]
        k = W / L / 2
        up = [P(u, m + w(u) * k) for u, m in mid]; lo = [P(u, m - w(u) * k) for u, m in mid]; ce = [P(*m) for m in mid]
        s.d.polygon(up + ce[::-1], fill=col + (255,)); s.d.polygon(lo + ce[::-1], fill=mix(col, dark, 0.42) + (255,))
        if vein:
            li = mix(col, (240, 246, 190), 0.38)
            s.d.line(ce[:-1], fill=li + (255,), width=max(2, int(W * 0.05)))
            if W > 60:
                for i in range(3, n - 3, 3):
                    for sg in (1, -1):
                        u, m = mid[i]; u2 = min(1, u + 0.13)
                        s.d.line([P(u, m), P(u2, bend * math.sin(u2 * math.pi) + sg * w(u2) * k * 0.82)], fill=mix(col, li, 0.55) + (255,), width=max(2, int(W * 0.022)))

    def stem(s, pts, w, col): s.d.line(pts, fill=col + (255,), width=w, joint="curve")


def spray(n, L, W, col, dark, stemc, shape="oval", spread=0.9, tip=True, w0=16, extra=None):
    c = Cell()
    pts = [(C / 2 + 40 * math.sin(t * 3), C - 10 - t * (C - 190)) for t in np.linspace(0, 1, 24)]
    c.stem(pts, w0, stemc)
    order = []
    for i in range(n):
        t = 0.08 + 0.9 * i / n; sg = 1 if i % 2 else -1
        x, y = C / 2 + 40 * math.sin(t * 3), C - 10 - t * (C - 190)
        order.append((x, y, -math.pi / 2 + sg * (spread - 0.35 * t + R.uniform(-.2, .2)), 1 - 0.35 * t, t))
    for x, y, a, k, t in sorted(order, key=lambda o: R.random()):
        cc = vary(mix(col, dark, 0.45 * (1 - t) + R.uniform(0, .2)))
        c.leaf(x, y, a, L * k * R.uniform(.85, 1.1), W * k * R.uniform(.85, 1.1), cc, dark, shape)
    if tip: c.leaf(pts[-1][0], pts[-1][1], -math.pi / 2, L * .7, W * .7, vary(mix(col, (190, 210, 110), .25)), dark, shape)
    if extra: extra(c)
    return c


def blades(n, col, dark, tipc, hmin, hmax, w, lean=0.5):
    c = Cell()
    for i in sorted(range(n), key=lambda _: R.random()):
        x = C / 2 + R.gauss(0, C * .10); h = R.uniform(hmin, hmax) * C; ln = R.gauss(0, lean) * h * .6
        cc = vary(mix(col, dark, R.random() * .7)); ww = w * R.uniform(.7, 1.2); m = 16; a, b = [], []
        for j in range(m + 1):
            t = j / m; px, py = x + ln * t * t, C - 4 - h * t * (1 - .10 * abs(ln) / h * t)
            hw = ww * (1 - t) ** .75 / 2; a.append((px - hw, py)); b.append((px + hw, py))
        for j in range(m):
            t = j / m
            c.d.polygon([a[j], a[j + 1], b[j + 1], b[j]], fill=mix(mix(dark, cc, min(1, t * 2.4)), tipc, max(0, t - .5) * .9) + (255,))
    return c


def cypress():
    c = Cell()
    for i in range(420):
        t = R.random() ** .8; y = C - 20 - t * (C - 120); half = (C * .40) * math.sin(math.pi * min(1, .12 + t * .86)) ** .7
        x = C / 2 + R.uniform(-1, 1) * half
        a = -math.pi / 2 + (x - C / 2) / half * .75 + R.uniform(-.2, .2)
        c.leaf(x, y, a, R.uniform(70, 130), R.uniform(16, 26), vary(mix((74, 116, 62), (34, 66, 46), R.random())), (26, 52, 40), "lance", False)
    return c


def disc_flower(petals, pc, pd, eye, r0, pw, stem, h=.62, layers=1):
    """Three to five small blooms on thin stems, so a card reads as a cluster and not one giant flower."""
    c = Cell(); r0 *= .46; pw *= .50
    for x, hh, k in ((-300, .56, .85), (290, .66, .9), (-120, .80, 1.), (130, .90, 1.05), (20, .44, .8)):
        cx, cy = C / 2 + x, C * (1 - hh) + r0 * .3
        c.stem([(C / 2 + x * .22, C), (C / 2 + x * .55, C * (1 - hh * .5)), (cx, cy)], 10, stem)
        for s in (-1, 1): c.leaf(C / 2 + x * .4, C * (1 - hh * .32), -math.pi / 2 + s * .7, 170, 34, vary((98, 142, 66)), (54, 92, 50), "lance")
        for l in range(layers):
            for i in range(petals):
                a = i * 2 * math.pi / petals + l * .3 + x + R.uniform(-.06, .06); L = r0 * k * (1 - .22 * l) * R.uniform(.92, 1.06)
                c.leaf(cx, cy, a, L, pw * k, vary(pc, .05), pd, "oval", False)
        e = r0 * k * .24; c.d.ellipse([cx - e, cy - e, cx + e, cy + e], fill=eye + (255,)); c.d.ellipse([cx - e * .6, cy - e * .7, cx + e * .4, cy + e * .1], fill=mix(eye, (255, 255, 230), .35) + (255,))
    return c


def lobed(col, dark, lobes=5, depth=.28, rot=0., teeth=.05):
    c = Cell(); cx, cy = C / 2, C * .56; R0 = C * .43; pts = []
    for i in range(361):
        a = math.radians(i) + math.pi / 2
        r = R0 * (1 - depth * (.5 - .5 * math.cos((a - math.pi / 2) * lobes + math.pi * (lobes % 2 == 0))) ** 1.4 + teeth * math.sin(a * 41))
        notch = math.exp(-(((i + 180) % 360 - 180) / 13) ** 2) * .72
        pts.append((cx + r * (1 - notch) * math.cos(a), cy + r * (1 - notch) * math.sin(a)))
    c.d.polygon(pts, fill=col + (255,))
    sh = Image.new("L", (C, C), 0); ImageDraw.Draw(sh).ellipse([cx - R0 * .7, cy - R0 * .55, cx + R0 * .7, cy + R0 * .85], fill=130)
    sh = sh.filter(ImageFilter.GaussianBlur(90)); base = Image.new("RGBA", (C, C), dark + (255,))
    al = c.im.split()[3]; c.im = Image.composite(base, c.im, sh); c.im.putalpha(al); c.d = ImageDraw.Draw(c.im)
    li = mix(col, (236, 244, 190), .45); base_pt = (cx, cy + R0 * .22)
    for k in range(lobes):
        a = -math.pi / 2 + (k - (lobes - 1) / 2) * 2 * math.pi / lobes * .92
        e = (cx + R0 * .86 * math.cos(a), cy + R0 * .86 * math.sin(a)); c.d.line([base_pt, e], fill=li + (255,), width=13)
        for j in (.35, .55, .75):
            p = (base_pt[0] + (e[0] - base_pt[0]) * j, base_pt[1] + (e[1] - base_pt[1]) * j)
            for s in (-1, 1): c.d.line([p, (p[0] + 95 * (1.1 - j) * math.cos(a + s * .7), p[1] + 95 * (1.1 - j) * math.sin(a + s * .7))], fill=mix(col, li, .7) + (255,), width=6)
    c.im.putalpha(al)
    return c


def head(col, dark, eye, n=34):
    c = Cell()
    c.stem([(C / 2, C), (C / 2, C * .55)], 18, (104, 140, 70))
    for i in range(n):
        a = R.uniform(0, 6.28); r = C * .30 * math.sqrt(R.random()); x, y = C / 2 + r * math.cos(a), C * .40 + r * .85 * math.sin(a)
        cc = vary(mix(col, dark, max(0, (y - C * .32) / (C * .4)) + R.uniform(0, .15)), .06); s = R.uniform(.8, 1.1)
        for k in range(5): c.leaf(x, y, k * 1.2566 + a, 92 * s, 74 * s, cc, dark, "oval", False)
        c.d.ellipse([x - 11, y - 11, x + 11, y + 11], fill=eye + (255,))
    return c


def lavender():
    c = Cell()
    for k in range(5):
        x0 = C / 2 + (k - 2) * 26; x1 = C / 2 + (k - 2) * 165 + R.uniform(-20, 20); top = C * R.uniform(.05, .20)
        c.stem([(x0, C), ((x0 + x1) / 2 - (k - 2) * 20, C * .6), (x1, top + 60)], 9, (118, 146, 98))
        for j in range(11):
            t = j / 10; y = top + t * C * .36; x = x1 + (((x0 + x1) / 2) - x1) * t * .36; w = 46 * math.sin(math.pi * (.2 + .75 * t)) ** .6
            for s in (-1, 0, 1):
                cc = vary(mix((150, 118, 206), (92, 70, 158), R.random()), .06)
                c.leaf(x + s * w * .3, y + 26, -math.pi / 2 + s * .85, 58, 36, cc, (72, 54, 128), "oval", False)
    return c


def berries(c):
    for i in range(9):
        x, y = C / 2 + R.uniform(-260, 260), R.uniform(180, 620)
        for k in range(8):
            a = k * .8; q = 24 if k else 0; c.d.ellipse([x + q * math.cos(a) - 17, y + q * math.sin(a) - 17, x + q * math.cos(a) + 17, y + q * math.sin(a) + 17], fill=vary((86, 34, 74), .15) + (255,))
            c.d.ellipse([x + q * math.cos(a) - 9, y + q * math.sin(a) - 11, x + q * math.cos(a) - 1, y + q * math.sin(a) - 3], fill=(168, 104, 150, 255))


def main(out):
    global R
    G = lambda h: hexc(h)
    cells = [
        spray(26, 330, 66, G("#93A67C"), G("#55704F"), G("#7A6A4E"), "lance", 1.0),
        spray(22, 330, 118, G("#5E9A3E"), G("#2F6236"), G("#6B7B3E"), "lance", 1.0),
        cypress(),
        spray(24, 300, 130, G("#6FA048"), G("#33603A"), G("#6E5A3C"), "oval", 1.05),
        blades(34, G("#86AE4C"), G("#466F38"), G("#C2CC72"), .35, .93, 34),
        blades(36, G("#C9AE66"), G("#7C7A40"), G("#E8D59A"), .45, .96, 24, .4),
        blades(9, G("#8FB255"), G("#4E7A3C"), G("#C9CF78"), .6, .95, 70, .55),
        spray(18, 360, 120, G("#7BA24E"), G("#3F6B3C"), G("#7E9A54"), "tooth", 1.15),
        lobed(G("#5F9646"), G("#38693A"), 7, .13, teeth=.025),
        head(G("#DC4A40"), G("#92262E"), G("#FFD98A")),
        lavender(),
        disc_flower(17, G("#FFF6E2"), G("#D8CDBE"), G("#F2B02C"), 300, 88, G("#7C9C54"), .66),
        disc_flower(5, G("#DE4433"), G("#98261F"), G("#33241F"), 300, 330, G("#7C9C54"), .66),
        disc_flower(9, G("#8C78CC"), G("#5A4898"), G("#F0DDA8"), 270, 120, G("#7C9C54"), .62, 2),
        spray(16, 360, 180, G("#5F8A46"), G("#33573A"), G("#8A4E48"), "tooth", 1.1, extra=berries),
        lobed(G("#74A244"), G("#3F7038"), 5, .34, teeth=.05),
    ]
    S = C // 2; at = Image.new("RGBA", (S * 4, S * 4), (0, 0, 0, 0))
    for i, c in enumerate(cells):
        im = c.im
        # soft painted light: brighter at the top, cooler at the base
        a = np.asarray(im).astype(np.float32); g = np.linspace(1.10, .82, C)[:, None]
        a[..., 0] *= g; a[..., 1] *= g ** .9; a[..., 2] *= g ** .6
        l = a[..., :3].mean(-1, keepdims=True); a[..., :3] = (l + (a[..., :3] - l) * 1.16) * 1.06
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA").resize((S, S), Image.LANCZOS)
        at.paste(im, (i % 4 * S, i // 4 * S))
    # bleed colour under transparent pixels so mips have no dark halo
    a = np.asarray(at).astype(np.float32); al = a[..., 3:] / 255; rgb = a[..., :3] * al; w = al.copy()
    from scipy import ndimage as nd
    acc, wa = rgb.copy(), w.copy()
    for s in (2, 6, 18, 50):
        b = nd.gaussian_filter(rgb, (s, s, 0)); bw = nd.gaussian_filter(w, (s, s, 0)); acc += b * .02 ** (s / 25 + .3); wa += bw * .02 ** (s / 25 + .3)
    fill = acc / np.maximum(wa, 1e-6); a[..., :3] = np.where(al > .98, a[..., :3], fill)
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA").save(Path(out) / "T_SI_Leaves_C.png")


if __name__ == "__main__":
    main(sys.argv[1])
