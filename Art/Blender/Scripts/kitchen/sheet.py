"""Lay the kitchen previews out on one labelled sheet: python Scripts/kitchen/sheet.py <out>/Kitchen"""
import sys, json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

folder = Path(sys.argv[1])
report = json.loads((folder/'report.json').read_text())
paper, green, clay = '#fbf7eb', '#163f38', '#a4482b'
F = '/usr/share/fonts/truetype/dejavu/'
title, bold, small = (ImageFont.truetype(F+n, s) for n, s in
                      [('DejaVuSerif.ttf', 54), ('DejaVuSans-Bold.ttf', 22), ('DejaVuSans.ttf', 18)])
cols, cell = 5, 340
rows = (len(report)+cols-1)//cols
hero = Image.open(folder/'Previews'/'Hero.png').convert('RGB')
hero.thumbnail((cols*cell, 10000))
W = cols*cell+80
H = 150+hero.height+40+rows*(cell+80)+30
out = Image.new('RGB', (W, H), paper)
d = ImageDraw.Draw(out)
d.rectangle((0, 0, W, 120), fill=green)
d.text((40, 60), 'Pest & Pesto  ·  Kitchen props', font=title, fill=paper, anchor='lm')
d.text((W-40, 60), f'{len(report)} meshes  ·  real-world scale  ·  GLB / FBX / BLEND', font=small, fill='#fabf4a', anchor='rm')
out.paste(hero, (40, 150))
y0 = 150+hero.height+40
for i, r in enumerate(report):
    x, y = 40+(i % cols)*cell, y0+(i//cols)*(cell+80)
    im = Image.open(folder/r['name']/'preview.png').convert('RGB').resize((cell-16, cell-16), Image.Resampling.LANCZOS)
    out.paste(im, (x+8, y))
    dx, dy, dz = (v*100 for v in r['dims_m'])
    d.text((x+cell/2, y+cell+6), r['label'], font=bold, fill=green, anchor='mm')
    d.text((x+cell/2, y+cell+34), f'{dx:.0f} × {dy:.0f} × {dz:.0f} cm  ·  {r["tris"]:,} tris', font=small, fill=clay, anchor='mm')
out.save(folder/'Previews'/'Collection.png')
