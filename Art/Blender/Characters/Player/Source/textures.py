"""Painted Soft Ink textures for the player: smooth colour fields with soft variation instead of photo detail."""
import os

import bpy
import numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import gaussian_filter, median_filter, zoom

import mhdata as mh


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


def read(name, size=None, mode="RGB"):
    im = Image.open(os.path.join(mh.TEXTURES, name)).convert(mode)
    if size:
        im = im.resize((size, size), Image.LANCZOS)
    return np.asarray(im, np.float32) / 255


def save(folder, name, a, quality=93):
    a = (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
    path = os.path.join(folder, name)
    Image.fromarray(a).save(path, **({"quality": quality} if name.endswith("jpg") else {}))
    return path


def drift(n, seed, *scales):
    """Soft tileable colour drift in -1..1."""
    r = np.random.default_rng(seed)
    out = np.zeros((n // 4, n // 4), np.float32)
    for s in scales:
        f = gaussian_filter(r.normal(size=(n // 4, n // 4)).astype(np.float32), s * n / 4, mode="wrap")
        out += f / f.std()
    out = zoom(out / len(scales), 4, order=1, mode="grid-wrap", grid_mode=True)
    return np.clip(out / 2.2, -1, 1)


def height_to_normal(h, strength):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength
    n = np.stack([-dx, dy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * 0.5 + 0.5


def weave(n, threads):
    """Linen: over-under threads."""
    y, x = np.mgrid[0:n, 0:n] / n * threads * np.pi
    return (np.abs(np.sin(x)) * (np.sin(y) > 0) + np.abs(np.sin(y)) * (np.sin(y) <= 0)).astype(np.float32)


def skin(c, folder, name):
    a = read(c["skin"] + ".jpg")
    # painterly: flatten pores and spots, keep the big warm and cool areas
    a = np.stack([median_filter(a[..., i], 7) for i in range(3)], -1)
    soft = np.stack([gaussian_filter(a[..., i], 7) for i in range(3)], -1)
    a = soft + (a - soft) * 0.45
    a = np.clip(a, 0, 1) ** 0.84
    g = a.mean(-1, keepdims=True)
    a = g + (a - g) * 1.12
    a *= np.array([1.03, 0.985, 0.95], np.float32)
    # the shaved scalp in the photo skins would show as a grey shadow under the hat
    return save(folder, f"T_Player_{name}_Skin_D.jpg", a)


def folds():
    f = read("outfit_male_casualsuit01_dye.jpg", 2048, "L")
    f = median_filter(f, 5)
    return f, gaussian_filter(f, 3), gaussian_filter(f, 40)


def cloth(folder, name, colour, part, seed, tag):
    raw, fine, wide = folds()
    d = drift(2048, seed, 0.05, 0.015)
    if part == "shirt":
        k = np.clip((fine - wide) * 1.7, -0.15, 0.07)
        base = rgb(colour) * (1 + k + 0.03 * d)[..., None]
        cool = np.array([-0.035, -0.012, 0.03], np.float32)
    else:
        k = np.clip((fine - wide) * 0.85 + (wide - np.median(wide[200:900, 800:1300])) * 0.22, -0.26, 0.16)
        base = rgb(colour) * (1 + k + 0.05 * d)[..., None]
        belt = gaussian_filter((raw < 0.36).astype(np.float32), 1.5)
        m = np.zeros_like(raw)
        m[:480, 960:1460] = m[1000:1300, 960:1460] = 1
        belt = np.clip(belt * m * 1.6, 0, 1)[..., None]
        base = base * (1 - belt) + rgb("4A2C1C") * (0.8 + 0.5 * raw[..., None]) * belt
        cool = np.array([-0.02, -0.01, 0.03], np.float32)
    base = base + np.clip(-k, 0, 1)[..., None] * 2 * cool
    return save(folder, f"T_Player_{name}_{tag}_D.jpg", base)


def cloth_normal(folder):
    n = read("outfit_male_casualsuit01_normal.jpg") * 2 - 1
    n = np.stack([gaussian_filter(n[..., i], 2.2) for i in range(3)], -1)
    n[..., :2] *= 0.9
    w = height_to_normal(weave(2048, 256), 0.10) * 2 - 1
    n[..., :2] += w[..., :2]
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return save(folder, "T_Player_Cloth_N.png", n * 0.5 + 0.5)


def leaf(n, cx, cy, size, ang):
    """Basil leaf mask with a centre vein, for the apron emblem."""
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    x, y = (x - cx) / size, (y - cy) / size
    u, v = x * np.cos(ang) + y * np.sin(ang), -x * np.sin(ang) + y * np.cos(ang)
    half = 0.42 * np.sin(np.clip(u, 0, 1) * np.pi) ** 0.75 * (1 - 0.25 * u)
    inside = (u > 0) & (u < 1) & (np.abs(v) < half)
    vein = (np.abs(v) < 0.022) & (u < 0.86)
    ribs = (np.abs((np.abs(v) * 1.1 - (u % 0.2 - 0.03))) < 0.014) & (np.abs(v) < half * 0.8)
    return (inside & ~vein & ~ribs).astype(np.float32)


def apron(folder, name, colour):
    """Unique layout: left 3/4 is the front sheet, the right strip holds pocket, tie and straps."""
    n = 2048
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n
    d = drift(n, 5, 0.06, 0.02)
    lum = 1 + 0.07 * d
    lum *= 1 - 0.10 * np.exp(-((y - 0.385) / 0.02) ** 2) * (x < 0.75)        # gathered under the waist tie
    lum *= 0.97 + 0.05 * weave(n, 170)
    lum *= 1 + 0.05 * np.sin(x / 0.75 * 38 + 0.8) * np.clip((y - 0.40) * 3, 0, 1) * (x < 0.75)
    stitch = np.zeros((n, n), np.float32)

    def seam(x0, y0, x1, y1, inset, dash=70):
        for a, lo, hi, along, l0, l1 in ((x, x0, x1, y, y0, y1), (y, y0, y1, x, x0, x1)):
            ok = (along > l0 + inset) & (along < l1 - inset)
            for line in (lo + inset, hi - inset):
                stitch[(np.abs(a - line) < 0.0011) & ok & (np.sin(along * n / 1.9) > -0.35)] = 1
                lum[(np.abs(a - line) < 0.004) & ok] *= 0.965

    seam(0.0, 0.0, 0.75, 1.0, 0.016)
    seam(0.77, 0.70, 0.99, 0.98, 0.010)
    cx, cy = 0.375 * n, 0.225 * n
    emblem = leaf(n, cx, cy, 0.125 * n, -1.571) + leaf(n, cx - 6, cy + 14, 0.10 * n, -2.75) + leaf(n, cx + 6, cy + 14, 0.10 * n, -0.39)
    emblem += (np.abs(x * n - cx) < 3.2) & (y * n > cy) & (y * n < cy + 0.045 * n)
    emblem = gaussian_filter(np.clip(emblem, 0, 1), 0.9)
    wear = np.clip(drift(n, 9, 0.012) - 0.35, 0, 1) * np.clip((y - 0.55) * 2, 0, 1) * 0.35   # flour and washed-out patches
    mask = np.clip(np.maximum(emblem, stitch * 0.75), 0, 1)
    detail = np.clip(lum * 0.80 + wear * 0.12, 0, 1)
    save(folder, "T_Player_Apron_Detail.jpg", detail)      # greyscale: Unreal multiplies it by the player's colour
    save(folder, "T_Player_Apron_Mask.png", mask)          # white: ivory stitching and emblem
    h = weave(n, 170) * 0.9 + stitch * 1.2 + emblem * 0.9
    save(folder, "T_Player_Apron_N.png", height_to_normal(gaussian_filter(h, 0.8), 0.35))
    col = rgb(colour) * (detail / 0.80)[..., None]
    col = col * (1 - mask[..., None]) + rgb("F3E4C2") * mask[..., None]
    return save(folder, f"T_Player_{name}_Apron_D.jpg", col)


def straw(folder):
    """Rows of plaited straw running round the hat."""
    n = 1024
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n
    rows = 22
    r = y * rows
    f = r % 1
    dirn = np.where(np.floor(r) % 2 == 0, 1, -1)
    strand = (x * 88 + dirn * f * 1.4) % 1
    h = np.sin(np.pi * strand) ** 0.6 * np.sin(np.pi * f) ** 0.35
    ids = np.floor(x * 88 + dirn * f * 1.4).astype(int) * 131 + np.floor(r).astype(int) * 17
    tone = np.random.default_rng(3).normal(size=4096).astype(np.float32)[ids % 4096]
    col = rgb("E2BC73") * (0.74 + 0.32 * h + 0.055 * tone + 0.03 * drift(n, 8, 0.08))[..., None]
    col += np.clip(0.45 - h, 0, 1)[..., None] * np.array([0.02, -0.02, -0.05], np.float32)
    save(folder, "T_Player_Straw_N.png", height_to_normal(gaussian_filter(h, 1.2), 2.4))
    return save(folder, "T_Player_Straw_D.jpg", col)


def scarf(folder, name, colour):
    """Tileable kerchief print: small ivory dots."""
    n = 512
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n
    k = 8
    gx, gy = x * k, y * k
    row = np.floor(gy)
    dx, dy = (gx + 0.5 * (row % 2)) % 1 - 0.5, gy % 1 - 0.5
    dots = np.clip((0.15 - np.hypot(dx, dy)) * 40, 0, 1)
    base = 1 + 0.06 * drift(n, 4, 0.1)
    save(folder, "T_Player_Scarf_Mask.png", dots)
    save(folder, "T_Player_Scarf_N.png", height_to_normal(weave(n, 64), 0.3))
    col = rgb(colour) * base[..., None] * (1 - dots[..., None]) + rgb("FFF1D0") * dots[..., None]
    return save(folder, f"T_Player_{name}_Scarf_D.jpg", col)


def leather(folder):
    a = read("outfit_shoes01.jpg")
    a = np.stack([median_filter(a[..., i], 5) for i in range(3)], -1)
    g = a.mean(-1, keepdims=True)
    a = (g + (a - g) * 0.85) * np.array([0.74, 0.70, 0.72], np.float32) + 0.02
    im = Image.open(os.path.join(mh.TEXTURES, "outfit_shoes01_normal.jpg")).convert("RGB").filter(ImageFilter.GaussianBlur(1.2))
    im.save(os.path.join(folder, "T_Player_Boots_N.png"))
    return save(folder, "T_Player_Boots_D.jpg", a)


def tinted_card(folder, src, out, colour, gain=1.0):
    """Hair, brows and lashes: keep the alpha and strand shading, repaint the colour."""
    a = read(src, None, "RGBA")
    lum = a[..., :3].mean(-1)
    solid = a[..., 3] > 0.5
    lum = lum / max(np.percentile(lum[solid], 70), 0.05)
    lum = 0.55 + 0.45 * np.clip(gaussian_filter(lum, 1.2), 0, 1.7) * gain
    return save(folder, out, np.concatenate([rgb(colour) * lum[..., None], a[..., 3:]], -1))


def eyes(folder, name, iris):
    """Painted eyes on MakeHuman's layout: soft white, dark ring, hazel iris lit from below, big pupil, catchlight."""
    n = 1024
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n
    a = np.ones((n, n, 3), np.float32) * rgb("F4ECE0")
    for cx, cy in ((0.7055, 0.2965), (0.2935, 0.7045)):
        r = np.hypot(x - cx, y - cy)
        k = lambda edge, soft: np.clip((edge - r) / soft + 0.5, 0, 1)[..., None]
        ang = np.arctan2(y - cy, x - cx)
        a = a * (1 - 0.16 * k(0.17, 0.10) * (y < cy - 0.05)[..., None])
        ray = 1 + 0.10 * np.sin(ang * 23 + 3 * np.sin(ang * 5)) + 0.06 * np.sin(ang * 41)
        glow = 0.80 + 0.55 * np.clip((y - cy) / 0.11 + 0.25, 0, 1)
        col = rgb(iris) * (ray * glow)[..., None]
        a = a * (1 - k(0.118, 0.010)) + rgb("2C190F") * k(0.118, 0.010)
        a = a * (1 - k(0.103, 0.012)) + col * k(0.103, 0.012)
        a = a * (1 - k(0.056, 0.010)) + rgb("120A07") * k(0.056, 0.010)
        for dx, dy, s, v in ((-0.040, -0.046, 0.022, 1.0), (0.040, 0.046, 0.012, 0.55)):
            h = np.clip((s - np.hypot(x - cx - dx, y - cy - dy)) / 0.006 + 0.5, 0, 1)[..., None] * v
            a = a * (1 - h) + h * np.array([1.0, 0.98, 0.94], np.float32)
    return save(folder, f"T_Player_{name}_Eyes_D.jpg", a)


def strands(folder, name, colour):
    """Combed hair running along V, for the moustache."""
    n = 256
    r = np.random.default_rng(2).normal(size=(n, n)).astype(np.float32)
    s = gaussian_filter(r, (14, 0.9), mode="wrap")
    s = np.clip(1.0 + 0.16 * s / s.std(), 0.6, 1.5)
    return save(folder, f"T_Player_{name}_Moustache_D.jpg", rgb(colour) * 1.25 * s[..., None])


def material(name, tex, rough, normal=None, alpha=False, sheen=0.0, sss=0.0, nscale=1.0, coat=0.0):
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(tex, check_existing=True)
    nt.links.new(t.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Sheen Weight"].default_value = sheen
    b.inputs["Coat Weight"].default_value = coat
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
        b.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
        b.inputs["Subsurface Scale"].default_value = 0.6
    if alpha:
        nt.links.new(t.outputs[1], b.inputs["Alpha"])
    if normal:
        q = nt.nodes.new("ShaderNodeTexImage")
        q.image = bpy.data.images.load(normal, check_existing=True)
        q.image.colorspace_settings.name = "Non-Color"
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = nscale
        nt.links.new(q.outputs[0], nm.inputs["Color"])
        nt.links.new(nm.outputs[0], b.inputs["Normal"])
    return m


def materials(name, c, folder):
    n = name.title()
    os.makedirs(folder, exist_ok=True)
    f = lambda x: os.path.join(folder, x)
    cn = f("T_Player_Cloth_N.png")
    if not os.path.exists(cn):
        cloth_normal(folder)
    out = {
        "Skin": material(f"M_Player_{n}_Skin", skin(c, folder, n), 0.55, sss=0.35),
        "Shirt": material(f"M_Player_{n}_Shirt", cloth(folder, n, c["shirt"], "shirt", 1, "Shirt"), 0.9, cn, sheen=0.3),
        "Trousers": material(f"M_Player_{n}_Trousers", cloth(folder, n, c["trousers"], "trousers", 2, "Trousers"), 0.88, cn, sheen=0.3),
        "Apron": material(f"M_Player_{n}_Apron", apron(folder, n, c["apron"]), 0.9, f("T_Player_Apron_N.png"), sheen=0.4),
        "Scarf": material(f"M_Player_{n}_Scarf", scarf(folder, n, c["scarf"]), 0.85, f("T_Player_Scarf_N.png"), sheen=0.4),
        "Straw": material("M_Player_Straw", straw(folder), 0.75, f("T_Player_Straw_N.png")),
        "Leather": material("M_Player_Boots", leather(folder), 0.5, f("T_Player_Boots_N.png"), coat=0.1),
        "Hair": material(f"M_Player_{n}_Hair", tinted_card(folder, c.get("hair_tex", c["hair"]) + ".png", f"T_Player_{n}_Hair_D.png", c["hair_rgb"]), 0.55, alpha=True),
        "Brows": material(f"M_Player_{n}_Brows", tinted_card(folder, c["brow"] + ".png", f"T_Player_{n}_Brows_D.png", c["hair_rgb"], 0.8), 0.8, alpha=True),
        "Lashes": material(f"M_Player_{n}_Lashes", tinted_card(folder, "eyelashes_eyelashes02.png", f"T_Player_{n}_Lashes_D.png", "2A1A12", 0.6), 0.8, alpha=True),
        "Eyes": material(f"M_Player_{n}_Eyes", eyes(folder, n, c["iris"]), 0.25, coat=0.3),
    }
    if c["moustache"]:
        out["Moustache"] = material(f"M_Player_{n}_Moustache", strands(folder, n, c["hair_rgb"]), 0.6)
    return out
