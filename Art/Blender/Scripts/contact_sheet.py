import json, sys, os
from PIL import Image, ImageDraw, ImageFont
out = sys.argv[1]; rep = json.load(open(os.path.join(out, "report.json")))
T = 560; pad = 24; head = 70
try:
    F = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 26)
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 19)
except OSError:
    F = f = ImageFont.load_default()
budget = {"D": (1000, 4000), "P": (None, None)}
sheet = Image.new("RGB", (4*T + 5*pad, 2*(T+head) + 3*pad), "#EFE6D3")
d = ImageDraw.Draw(sheet)
for i, r in enumerate(rep):
    x = pad + (i % 4)*(T+pad); y = pad + (i//4)*(T+head+pad)
    tile = Image.new("RGBA", (640, 640), "#F8F2E6")
    im = Image.open(os.path.join(out, "renders", r["code"] + ".png"))
    tile.alpha_composite(im); tile = tile.convert("RGB").resize((T, T), Image.LANCZOS)
    sheet.paste(tile, (x, y+head))
    d.text((x, y+4), f'{r["code"]}  {r["label"]}', font=F, fill="#20504A")
    w, dp, h = r["dims_m"]
    d.text((x, y+38), f'{r["tris"]:,} tris · {w*100:.0f}×{dp*100:.0f}×{h*100:.0f} cm', font=f, fill="#75412B")
sheet.save(os.path.join(out, "design_sheet.png"))
