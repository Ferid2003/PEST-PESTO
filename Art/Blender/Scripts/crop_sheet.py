"""Compose a crop's line-up and close-ups into one labelled sheet. Run: python crop_sheet.py <crop_dir>"""
import json, sys, os, glob
from PIL import Image, ImageDraw, ImageFont
d = sys.argv[1]; p = os.path.join(d, "Previews"); rep = json.load(open(os.path.join(d, "report.json")))
crop = [k for k in rep if k != "shared"][0]; items = rep[crop]
try:
    F = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 30)
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 19)
except OSError:
    F = f = ImageFont.load_default()
BG = "#F8F2E6"; T = 380; pad = 20; W = len(items)*T + (len(items)+1)*pad
line = Image.open(os.path.join(p, "0_lineup.png")); lh = int(line.height * (W - 2*pad) / line.width)
sheet = Image.new("RGB", (W, 70 + lh + T + 110 + pad), "#EFE6D3"); dr = ImageDraw.Draw(sheet)
dr.text((pad, 18), f"{crop.capitalize()} · growth stages (true scale, 1 × 1 m plots)", font=F, fill="#20504A")
bg = Image.new("RGBA", (W - 2*pad, lh), BG); bg.alpha_composite(line.resize((W - 2*pad, lh), Image.LANCZOS))
sheet.paste(bg.convert("RGB"), (pad, 70))
y = 70 + lh + pad
for i, r in enumerate(items):
    x = pad + i*(T + pad)
    im = Image.open(glob.glob(os.path.join(p, f"{i+1}_*.png"))[0]).resize((T, T), Image.LANCZOS)
    t = Image.new("RGBA", (T, T), BG); t.alpha_composite(im); sheet.paste(t.convert("RGB"), (x, y + 60))
    dr.text((x, y), r["label"], font=f, fill="#20504A")
    w, dp, h = r["dims_m"]
    dr.text((x, y + 28), f'{r["tris"]:,} tris · {h*100:.0f} cm tall', font=f, fill="#75412B")
sheet.save(os.path.join(p, "sheet.png"))
