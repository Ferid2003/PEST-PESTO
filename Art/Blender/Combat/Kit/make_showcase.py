"""Assemble the first-person showcase: intro card, then for each weapon a title card, its reload and its inspect.
Run after kit_fp.py has rendered and encoded <Weapon>/FP/FP_<Weapon>_<anim>.mp4.
Usage: python make_showcase.py <out.mp4> [workdir]"""
import subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

COMBAT = Path(__file__).resolve().parents[1]
W, H, FPS = 960, 540, 30
F = '/usr/share/fonts/truetype/dejavu/DejaVuSans'
WEAPONS = [('Warden', '02', 'PISTOL', 'Six-shot revolver', 'Swing-out cylinder · speedloader', (224, 160, 80)),
           ('Hornet', '04', 'SMG', 'Side-fed submachine gun', 'Side magazine swap · bolt rack', (140, 230, 70)),
           ('Maw', '03', 'SHOTGUN', 'Over/under break-action', 'Break, extract, two shells, snap shut', (255, 110, 40)),
           ('Heron', '05', 'SNIPER', 'Coil railgun', 'Battery swap · charge and coil surge', (90, 160, 255)),
           ('Lantern', '09', 'SPECIAL', 'Fork arc-caster', 'Crystal pulled and swapped · re-ignition', (190, 120, 255))]

def font(pt, kind='-Bold'): return ImageFont.truetype(F + kind + '.ttf', pt)

def card(path, title, sub1, sub2, accent, hero=None):
    im = Image.new('RGB', (W, H), (11, 13, 18))
    if hero:
        h = Image.open(hero).convert('RGB').resize((W, H))
        h = ImageEnhance.Brightness(h.filter(ImageFilter.GaussianBlur(1))).enhance(0.55)
        im = Image.blend(im, h, 0.85)
    d = ImageDraw.Draw(im)
    d.rectangle((0, H - 170, W, H), fill=(8, 9, 13))
    d.rectangle((48, H - 140, 54, H - 50), fill=accent)
    d.text((72, H - 150), title, font=font(52), fill=(240, 232, 214))
    d.text((74, H - 88), sub1, font=font(22, ''), fill=(205, 200, 190))
    d.text((74, H - 58), sub2, font=font(18, ''), fill=accent)
    im.save(path)

def run(cmd): subprocess.run(cmd, check=True)

def main(out, work):
    work = Path(work); work.mkdir(parents=True, exist_ok=True); segs = []
    card(work/'intro.png', 'COMBAT ARSENAL', 'Pest & Pesto — five first-person reloads and inspects',
         'Warden · Hornet · Maw · Heron · Lantern', (220, 200, 160), COMBAT/'Warden'/'Hero.png')
    seq = [('intro', work/'intro.png', None)]
    for n, num, cls, kind, reload_txt, acc in WEAPONS:
        card(work/f'{n}.png', f'{n.upper()} {num}', f'{cls} — {kind}', reload_txt, acc, COMBAT/n/'Hero.png')
        seq += [(f'{n}_card', work/f'{n}.png', None), (f'{n}_reload', COMBAT/n/'FP'/f'FP_{n}_reload.mp4', f'{n.upper()} {num}  ·  RELOAD'),
                (f'{n}_inspect', COMBAT/n/'FP'/f'FP_{n}_inspect.mp4', f'{n.upper()} {num}  ·  INSPECT')]
    for name, src, label in seq:
        seg = work/f'{len(segs):02d}_{name}.mp4'
        if label is None:
            dur = 2.6 if name == 'intro' else 2.0; nf = int(dur*FPS)
            vf = f'fade=in:0:8,fade=out:{nf-8}:8,format=yuv420p'
            run(['ffmpeg', '-y', '-loglevel', 'error', '-loop', '1', '-t', str(dur), '-framerate', str(FPS), '-i', str(src),
                 '-vf', vf, '-c:v', 'libx264', '-crf', '20', '-r', str(FPS), str(seg)])
        else:
            dt = (f"drawbox=x=0:y=0:w={W}:h=44:color=black@0.45:t=fill,"
                  f"drawtext=fontfile={F}-Bold.ttf:text='{label}':x=20:y=12:fontsize=20:fontcolor=0xF0E8D6,"
                  f"scale={W}:{H},fade=in:0:5,format=yuv420p")
            run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(src), '-vf', dt, '-c:v', 'libx264', '-crf', '20', '-r', str(FPS), str(seg)])
        segs.append(seg)
    lst = work/'list.txt'; lst.write_text(''.join(f"file '{s.resolve()}'\n" for s in segs))
    run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', str(lst), '-c', 'copy', str(out)])
    print('wrote', out)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'showcase_work')
