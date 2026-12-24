#!/usr/bin/env python3
"""Draw simulator runs as a top-down clip, old behaviour on the left and the squad brain on the right.

Usage: python tools/tactics_sim/render.py [layout] [kite|roam|hold|duo] [seconds] [seed] [start second]
Needs pillow and ffmpeg. Writes build/tactics_sim/<layout>_<policy>.mp4 and a still.
"""
import importlib
import json
import math
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

from run import OUT, build, run, write_map

W, H, PAD = 940, 900, 70
ROLE = ["Press", "Flank", "Cut off", "Ambush", "Shoot", "Escort", "Fall back"]
COLOR = [(226, 88, 62), (244, 178, 60), (240, 110, 200), (150, 110, 240), (110, 200, 90), (210, 140, 90), (130, 140, 150)]
SIZE = [38, 60, 72, 125]
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
font, big = (ImageFont.truetype(FONT, s) for s in (17, 24))


def background(layout, view):
    img = Image.new("RGB", (W, H), (16, 17, 20))
    d = ImageDraw.Draw(img)
    for b in sorted(layout.boxes, key=lambda b: b["max"][2]):
        top, bottom = b["max"][2], b["min"][2]
        if bottom >= 9:
            continue
        shade = (38, 40, 45) if top <= 0.01 else (66, 72, 84) if bottom > 2 and top < 9 else (88, 84, 78) if top < 1.5 else (112, 105, 96)
        (x0, y1), (x1, y0) = view(*b["min"][:2]), view(*b["max"][:2])
        d.rectangle((x0, y0, x1, y1), fill=shade)
    for r in layout.ramps:
        (x0, y0), (x1, y1), hw = r["low"][:2], r["high"][:2], r["width"] / 2
        n = 14
        for i in range(n):
            t = i / n
            c = int(46 + 26 * t)
            ax, ay, bx, by = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, x0 + (x1 - x0) * (t + 1 / n), y0 + (y1 - y0) * (t + 1 / n)
            p, q = (view(ax - hw, ay), view(bx + hw, by)) if x0 == x1 else (view(ax, ay - hw), view(bx, by + hw))
            d.rectangle((min(p[0], q[0]), min(p[1], q[1]), max(p[0], q[0]) - 1, max(p[1], q[1]) - 1), fill=(c, c + 4, c + 12))
    return img


def main():
    a = sys.argv[1:] + [None] * 5
    name, policy, seconds, seed, begin = a[0] or "arena_bastion_layout", a[1] or "kite", float(a[2] or 30), int(a[3] or 1), float(a[4] or 8)
    layout = importlib.import_module(name)
    xs = [c for b in layout.boxes for c in (b["min"][0], b["max"][0])]
    ys = [c for b in layout.boxes for c in (b["min"][1], b["max"][1])]
    k = min(W / (max(xs) - min(xs)), (H - PAD) / (max(ys) - min(ys)))
    mx, my = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    view = lambda x, y: (W / 2 + (x - mx) * k, PAD + (H - PAD) / 2 - (y - my) * k)
    back = background(layout, view)
    exe, map_file, logs = build(), write_map(name), {}
    for mode in ("old", "brain"):
        path = OUT / f"frames_{mode}.jsonl"
        run(exe, map_file, mode, policy, begin + seconds, seed, path)
        logs[mode] = [json.loads(l) for l in path.open()]
    out = OUT / f"{name}_{policy}.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W * 2}x{H}", "-r", "30", "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
    trail = {}
    first = next(i for i, f in enumerate(logs["old"]) if f["t"] >= begin)
    frames = range(first, min(map(len, logs.values())))
    for i in frames:
        sheet = Image.new("RGB", (W * 2, H))
        for side, mode in enumerate(("old", "brain")):
            f = logs[mode][i]
            img = back.copy()
            d = ImageDraw.Draw(img, "RGBA")
            for s in f["s"]:
                x, y = view(s[2] / 100, s[3] / 100); r = 1.6 * k
                d.ellipse((x - r, y - r, x + r, y + r), outline=(140, 230, 90, 110), width=2)
                x, y = view(s[0] / 100, s[1] / 100)
                d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=(170, 255, 110))
            for e in f["e"]:
                ident, kind, ex, ey, ez, role, act, act_t, tx, ty, token = e
                x, y = view(ex / 100, ey / 100); r = max(5, SIZE[kind] / 100 * k * 1.25)
                c = COLOR[role] if mode == "brain" else (226, 88, 62)
                if act == 9:
                    c = (235, 235, 235)
                if act in (2, 4) and mode == "brain":      # leap and charge: show the committed line
                    d.line((x, y, *view(tx / 100, ty / 100)), fill=(255, 230, 120, 150), width=3)
                old = trail.setdefault((mode, ident), []); old.append((x, y)); del old[:-14]
                if len(old) > 1:
                    d.line(old, fill=(*c, 90), width=2)
                shape = (x - r, y - r, x + r, y + r)
                if kind == 1: d.polygon([(x, y - r * 1.2), (x + r * 1.1, y + r), (x - r * 1.1, y + r)], fill=c)
                elif kind == 0: d.ellipse(shape, fill=c)
                else: d.rectangle(shape, fill=c)
                if ez > 150: d.ellipse((x - r - 3, y - r - 3, x + r + 3, y + r + 3), outline=(200, 215, 255), width=2)
                if act in (1, 2, 3, 4, 5, 6): d.ellipse((x - r - 5, y - r - 5, x + r + 5, y + r + 5), outline=(255, 240, 150), width=3)
            for p in f["p"]:
                x, y = view(p[0] / 100, p[1] / 100); aim = p[3]
                d.pieslice((x - 150, y - 150, x + 150, y + 150), -math.degrees(aim) - 35, -math.degrees(aim) + 35, fill=(120, 190, 255, 28))
                if mode == "brain":
                    gx, gy = view(p[4] / 100, p[5] / 100)
                    d.ellipse((gx - 9, gy - 9, gx + 9, gy + 9), outline=(120, 200, 255, 200), width=2)
                d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=(110, 195, 255), outline=(255, 255, 255), width=2)
            d.rectangle((0, 0, W, PAD), fill=(16, 17, 20))
            d.text((18, 8), "Today: everyone runs at the player" if mode == "old" else "New squad brain", font=big, fill=(240, 236, 226))
            if mode == "brain":
                x = 18
                for r, label in enumerate(ROLE):
                    d.ellipse((x, 45, x + 12, 57), fill=COLOR[r]); d.text((x + 17, 40), label, font=font, fill=(205, 200, 190)); x += 34 + int(font.getlength(label))
            else:
                d.text((18, 40), "circle: Gnawling   triangle: Sporemaw   square: Husk   blue: player", font=font, fill=(205, 200, 190))
            sheet.paste(img, (W * side, 0))
        if i == frames[len(frames) // 2]:
            sheet.save(OUT / f"{name}_{policy}.png")
        ff.stdin.write(sheet.tobytes())
    ff.stdin.close(); ff.wait()
    print(out)


if __name__ == "__main__":
    main()
