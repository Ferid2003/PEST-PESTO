import sys, os
from PIL import Image, ImageDraw, ImageFont
d = sys.argv[1]; pv = os.path.join(d, "Previews")
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"; FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
ft, fl, fs = ImageFont.truetype(FB, 40), ImageFont.truetype(FB, 26), ImageFont.truetype(F, 22)
W = 2400
def grad(w, h, a=(44, 47, 53), b=(22, 24, 27)):
    im = Image.new("RGB", (w, h)); dr = ImageDraw.Draw(im)
    for y in range(h):
        t = y/max(1, h-1); dr.line([(0, y), (w, y)], fill=tuple(int(a[i]*(1-t) + b[i]*t) for i in range(3)))
    return im
side = Image.open(os.path.join(pv, "1_side.png")); hero = Image.open(os.path.join(pv, "2_hero.png"))
rel = [Image.open(os.path.join(pv, f"3_reload{k}.png")) for k in range(4)]
tris = open(os.path.join(d, "report.txt")).read().split()[-1]
H = 90 + 760 + 60 + 1000 + 70 + 560 + 40
sheet = grad(W, H, (36, 38, 43), (16, 17, 19)); dr = ImageDraw.Draw(sheet)
cream, brass, red = (245, 220, 173), (224, 165, 86), (200, 70, 60)
dr.text((40, 28), "Rifle concept · draft B  (original design)", font=ft, fill=cream)
dr.text((W - 40, 40), f"{int(tris):,} tris · 1:1 scale, ~1.16 m long", font=fs, fill=brass, anchor="ra")
y = 90; sheet.paste(side, ((W - side.width)//2, y), side); y += 760
dr.text((40, y + 10), "Hero view", font=fl, fill=cream); y += 60
hs = hero.resize((1600, 1000)); sheet.paste(hs, ((W - 1600)//2, y), hs); y += 1000
dr.text((40, y + 20), "Reload: mag swap + charging handle", font=fl, fill=cream); y += 70
labels = ["1 · Ready", "2 · Mag released, drops out", "3 · Fresh mag rocked in", "4 · Charging handle racked, bolt back"]
cw = (W - 40*5)//4
for k, im in enumerate(rel):
    x = 40 + k*(cw + 40); t = im.resize((cw, int(im.height*cw/im.width)))
    box = grad(cw, t.height, (52, 55, 61), (26, 28, 31)); sheet.paste(box, (x, y)); sheet.paste(t, (x, y), t)
    dr.text((x + 14, y + 12), labels[k], font=fs, fill=cream)
sheet.save(os.path.join(pv, "sheet.png")); print(sheet.size)
