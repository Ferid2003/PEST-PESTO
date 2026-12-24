"""Soft Ink detail textures.

Turns CC0 Poly Haven scans into neutral, softened detail maps. No colour is kept:
every tint comes from materials.json, so the palette stays in one place.

  T_SI_<Set>_D  R = tone detail (0.5 is neutral)  G = roughness detail  B = height
  T_SI_<Set>_N  softened tangent normal, DirectX green (Unreal)

Usage: python textures.py <cache-folder> <out-folder>
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as nd

# set: (Poly Haven asset, blur px, tone contrast, normal strength, rotate 90)
SETS = {
    "Grain":     ("oak_veneer_01",        1.6, 0.9, 0.8, False),
    "Weathered": ("rough_wood",           1.6, 0.75, 0.9, False),
    "Plaster":   ("painted_plaster_wall", 2.4, 0.8, 0.9, False),
    "Trowel":    ("patterned_clay_plaster", 2.0, 0.9, 0.5, False),
    "Stone":     ("worn_rock_natural_01", 2.2, 0.9, 0.8, False),
    "Bark":      ("bark_brown_02",        1.8, 0.8, 1.0, False),
    "Soil":      ("brown_mud_03",         1.6, 0.8, 1.0, False),
    "Straw":     ("thatch_roof_angled",   1.0, 1.0, 1.0, False),
    "Linen":     ("rough_linen",          0.6, 1.6, 1.0, False),
    "Clay":      ("clay_plaster",         2.2, 0.8, 0.8, False),
    "Gravel":    ("rocky_trail",          1.6, 0.8, 1.0, False),
}
SIZE = 1024
# Scans whose normal map is almost flat: build the normal from the tone or height instead.
FROM_TONE = {"Grain": 3.0, "Plaster": 2.2, "Trowel": 3.0, "Linen": 5.0, "Clay": 2.2}


def fetch(asset, cache):
    j = None
    out = {}
    for key, names in (("diff", ("Diffuse",)), ("nor", ("nor_dx",)), ("rough", ("Rough",)), ("disp", ("Displacement",))):
        f = cache / f"{asset}_{key}_1k.jpg"
        if not f.exists():
            j = j or json.loads(subprocess.check_output(["curl", "-sS", f"https://api.polyhaven.com/files/{asset}"]))
            hit = next((n for n in names if n in j), None)
            if hit is None:
                continue
            subprocess.run(["curl", "-sS", "-o", str(f), j[hit]["1k"]["jpg"]["url"]], check=True)
        out[key] = f
    return out


def grey(p):
    a = np.asarray(Image.open(p).convert("RGB").resize((SIZE, SIZE), Image.LANCZOS), np.float32) / 255
    return a @ np.array([0.3, 0.59, 0.11], np.float32)


def soften(a, blur):
    """Painterly softening: small median, then a light blur. Wraps so it still tiles."""
    a = nd.median_filter(a, size=int(blur * 2) | 1, mode="wrap")
    return nd.gaussian_filter(a, blur * 0.5, mode="wrap")


def norm(a, contrast, spread=0.16):
    a = a - nd.gaussian_filter(a, SIZE / 5, mode="wrap") * 0.75   # drop large blotches; the shader adds its own drift
    a = (a - a.mean()) / (a.std() + 1e-5)
    return np.clip(0.5 + np.tanh(a * 0.6) * spread * contrast * 1.6, 0, 1)


def main(cache, out):
    cache, out = Path(cache), Path(out)
    cache.mkdir(parents=True, exist_ok=True); out.mkdir(parents=True, exist_ok=True)
    for name, (asset, blur, con, nstr, rot) in SETS.items():
        f = fetch(asset, cache)
        tone = norm(soften(grey(f["diff"]), blur), con)
        rough = norm(soften(grey(f["rough"]), blur), 0.8) if "rough" in f else tone
        height = norm(soften(grey(f["disp"]), blur), 1.2) if "disp" in f else tone
        d = (np.stack([tone, rough, height], -1) * 255 + 0.5).astype(np.uint8)
        n = np.asarray(Image.open(f["nor"]).convert("RGB").resize((SIZE, SIZE), Image.LANCZOS), np.float32) / 127.5 - 1
        if name in FROM_TONE:
            h = nd.gaussian_filter(tone, 1.2, mode="wrap") * FROM_TONE[name]
            gx, gy = nd.sobel(h, 1, mode="wrap"), nd.sobel(h, 0, mode="wrap")
            n = np.stack([-gx, -gy, np.ones_like(h)], -1)      # image rows run down, so -gy is the DirectX green
            n /= np.linalg.norm(n, axis=-1, keepdims=True)
        n = nd.gaussian_filter(n, (blur * 0.6, blur * 0.6, 0), mode="wrap")
        n[..., :2] *= nstr
        n[..., 2] = np.sqrt(np.clip(1 - (n[..., :2] ** 2).sum(-1), 0.05, 1))
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        n = ((n * 0.5 + 0.5) * 255 + 0.5).astype(np.uint8)
        Image.fromarray(d).save(out / f"T_SI_{name}_D.png")
        Image.fromarray(n).save(out / f"T_SI_{name}_N.png")
        print(name, asset, sorted(f))


if __name__ == "__main__":
    main(*sys.argv[1:3])
