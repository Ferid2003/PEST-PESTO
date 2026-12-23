"""Fur, wool and feather atlas (T_SI_Fur_C.png, RGBA, 2048, 4 x 4 cells) and the short-coat detail map (T_SI_Fur_D/N.png).
The atlas is painted in light greys so one set serves every animal: the material tint gives the colour.
0 short tuft, 1 long strands, 2 curly lock, 3 body feather | 4 tail feather, 5 wing feather, 6 down tuft, 7 laced feather | 8 hackle feather"""
import math, random, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as nd
N = 768; R = random.Random(5); pi = math.pi
Y, X = np.mgrid[0:N, 0:N]; X = (X + .5) / N - .5; Y = 1 - (Y + .5) / N
sm = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))


def strands(n, spread, hmin, hmax, w, curl=0, wave=0, base=.10):
    V = np.zeros((N, N)); A = np.zeros((N, N))
    for i in range(n):
        k = R.random(); x0 = R.gauss(0, base); ln = R.gauss(0, spread); h = R.uniform(hmin, hmax); ph = R.uniform(0, 6); t = np.clip(Y / h, 0, 1); cx = x0 + ln * t ** 1.6 + wave * np.sin(t * 9 + ph) * t + curl * np.sin(t * 15 + ph) * (.3 + t); d = np.abs(X - cx); ww = w * (1 - t ** 2) ** .6 * (.7 + .6 * k); m = (d < ww) & (Y < h); V = np.where(m, .52 + .38 * k * (.4 + .6 * t) + .16 * (1 - d / np.maximum(ww, 1e-5)), V); A = np.where(m, 1, A)
    return V, A
def plumef(W, L=.96, tipr=.55, lace=0, dark=0, edge=.10):
    """Soft body feather: broad rounded tip, even tone, faint barbs, a hint of a shaft and a lighter rim."""
    y = np.clip(Y / L, 0, 1); w = W * np.minimum(1, (y / .42) ** .55) * np.sqrt(np.clip(1 - np.clip((y - (1 - tipr)) / tipr, 0, 1) ** 2.4, 0, 1)); a = np.abs(X); r = a / np.maximum(w, 1e-4); fr = .02 * np.sin((Y - a * .8) * 330); al = ((r < 1 + fr) & (Y > .01) & (Y < L)) | ((a < .012) & (Y >= 0) & (Y < .4)); out = np.maximum(r ** 2, y ** 3)
    v = .74 + .018 * np.sin((Y - a * .8) * 330) - .20 * sm(.5, .0, y) + .05 * sm(.012, .004, a) + edge * sm(.80, .98, out) - dark * sm(.45, .95, out); v = np.where(lace > 0, v - lace * sm(.74, .86, out), v); return np.clip(v, .08, 1), al.astype(float)
def feather(W, tip=2.2, barb=60, lace=0, dark=.0, slope=.9, down=.2, L=.97):
    y = Y / L; w = W * np.sin(pi * np.clip(y, 0, 1) ** .62) ** .55 * (1 - np.clip(y, 0, 1) ** (tip * 5)) * (y > 0) * (y < 1); a = np.abs(X); s = (y - a * slope) * barb; f = np.abs((s % 1) - .5) * 2; split = sm(.90, 1, f) * sm(.80, 1, a / np.maximum(w, 1e-4)); al = ((a < w * (1 - .16 * split)) & (y > .02)) | ((a < .010) & (y >= 0) & (y < .5)); r = a / np.maximum(w, 1e-4)
    v = .70 + .10 * (f - .5) - .16 * (X > 0) - .20 * sm(.35, .0, y) + .16 * sm(.02, .008, a) + dark * sm(.55, .95, np.maximum(r, sm(.72, 1, y))) * -1; v = np.where(lace > 0, v - lace * sm(.70, .82, np.maximum(r, y ** 2.2)), v); return np.clip(v, .08, 1), al.astype(float)


def main(out):
    S = 512; at = Image.new("RGBA", (S * 4, S * 4), (0, 0, 0, 0))
    C = [strands(150, .16, .45, .95, .011), strands(110, .10, .75, .99, .010, wave=.03, base=.07), strands(60, .10, .55, .92, .020, curl=.045), plumef(.36), plumef(.20, tipr=.30, dark=.16, edge=.04), plumef(.22, tipr=.34, dark=.10, edge=.08), strands(260, .22, .30, .80, .008, wave=.02, base=.14), plumef(.36, lace=.42), plumef(.17, tipr=.62, edge=.12)]
    for i, (v, a) in enumerate(C):
        a[:5] = 0; a[:, :5] = 0; a[:, -5:] = 0; idx = nd.distance_transform_edt(a < .5, return_distances=False, return_indices=True); v = v[tuple(idx)]; im = np.dstack([v, v * .985, v * .96, a]) * 255; at.paste(Image.fromarray(np.clip(im, 0, 255).astype(np.uint8), "RGBA").resize((S, S), Image.LANCZOS), (i % 4 * S, i // 4 * S))
    at.save(Path(out) / "T_SI_Fur_C.png")
    M = 1024; g = np.random.RandomState(3); h = np.zeros((M, M))                          # short coat: overlapping strokes, tileable
    for sx, sy, k in ((1.6, 22, 1.), (2.6, 34, .8), (7, 60, .7), (40, 90, .5)): q = nd.gaussian_filter(g.randn(M, M), (sy, sx), mode="wrap"); h += k * q / q.std()
    warp = nd.gaussian_filter(g.randn(M, M), 60, mode="wrap"); warp = warp / np.abs(warp).max() * 26; yy, xx = np.mgrid[0:M, 0:M]; h = nd.map_coordinates(h, [yy, (xx + warp) % M], order=1, mode="wrap"); h = np.clip(.5 + h / h.std() * .17, 0, 1); d = np.clip(.5 + (h - .5) * .9, 0, 1); gy, gx = np.gradient(np.pad(h, 1, mode="wrap")); gy, gx = gy[1:-1, 1:-1] * 5, gx[1:-1, 1:-1] * 5; n = np.dstack([-gx, -gy, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    Image.fromarray((np.dstack([d, .4 + .4 * (1 - h), h]) * 255).astype(np.uint8)).save(Path(out) / "T_SI_Fur_D.png"); Image.fromarray(((n * .5 + .5) * 255).astype(np.uint8)).save(Path(out) / "T_SI_Fur_N.png"); return at


if __name__ == "__main__": main(sys.argv[1])
