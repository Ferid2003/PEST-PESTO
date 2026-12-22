#!/usr/bin/env python3
"""Draw every restaurant screen to PNG with the game's own layout code. Needs g++, Node and Playwright.

Usage: python tools/restaurant_tests/hud_preview.py OUT_DIR [kitchen background image] [dining background image]
"""
import base64
import pathlib
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CORE = ROOT / "Unreal/Source/PestPesto/Restaurant"
FONTS = ROOT / "Unreal/Content/Data/Fonts"

PAGE = """<!DOCTYPE html><meta charset=utf-8><style>%s body{margin:0}canvas{display:block}</style><canvas id=c width=1920 height=1080></canvas><script>
const SCREENS=[],BACK={%s};const c=document.getElementById('c').getContext('2d');
const F=['Title','Body','Bold'];
function B(x,y,w,h,r,f,e,s){c.beginPath();c.roundRect(x,y,w,h,Math.min(r,w/2,h/2));c.fillStyle=f;c.fill();if(s>0){c.strokeStyle=e;c.lineWidth=s;c.stroke()}}
function L(p,s,w){c.beginPath();for(let i=0;i<p.length;i+=2)i?c.lineTo(p[i],p[i+1]):c.moveTo(p[i],p[i+1]);c.strokeStyle=s;c.lineWidth=w;c.lineCap=c.lineJoin='round';c.stroke()}
function T(x,y,t,z,f,k,a,w){c.font=z+'px '+F[f];let m=c.measureText(t).width;if(w>0&&m>w){z*=w/m;c.font=z+'px '+F[f]}
c.fillStyle=k;c.textAlign=['left','center','right'][a];c.textBaseline='alphabetic';c.fillText(t,x,y+z*.95)}
%s
async function show(i){const s=SCREENS[i];await document.fonts.ready;await Promise.all(F.map(f=>document.fonts.load('20px '+f)));c.fillStyle='#8b7a62';c.fillRect(0,0,1920,1080);
if(BACK[s.back]){const im=new Image();im.src=BACK[s.back];await im.decode();const k=Math.max(1920/im.width,1080/im.height);c.drawImage(im,(1920-im.width*k)/2,(1080-im.height*k)/2,im.width*k,im.height*k)}s.draw();return s.name}
</script>"""


def data_url(path, kind):
    return f"data:{kind};base64," + base64.b64encode(pathlib.Path(path).read_bytes()).decode()


def main():
    out = pathlib.Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        folder = pathlib.Path(folder)
        program = folder / "preview"
        subprocess.run(["g++", "-std=c++17", "-Wall", "-Wextra", "-Wshadow", f"-I{CORE}", str(HERE / "hud_preview.cpp"),
                        *map(str, sorted(CORE.glob("Pr*.cpp"))), "-o", str(program)], check=True)
        calls = subprocess.run([str(program), str(ROOT / "Unreal/Content/Data/restaurant_data.json")], check=True,
                               capture_output=True, text=True).stdout
        faces = "".join(f"@font-face{{font-family:{name};src:url({data_url(FONTS / file, 'font/ttf')})}}" for name, file in
                        [("Title", "YoungSerif-Regular.ttf"), ("Body", "AlegreyaSans-Medium.ttf"), ("Bold", "AlegreyaSans-ExtraBold.ttf")])
        backs = ",".join(f"{key}:'{data_url(path, 'image/png')}'" for key, path in zip(("kitchen", "dining"), sys.argv[2:4]))
        page = folder / "page.html"
        page.write_text(PAGE % (faces, backs, calls), encoding="utf-8")
        script = folder / "shoot.js"
        script.write_text("""const{chromium}=require('playwright');(async()=>{const[,,page,out]=process.argv;const b=await chromium.launch();
const p=await b.newPage({viewport:{width:1920,height:1080}});await p.goto('file://'+page);const n=await p.evaluate('SCREENS.length');
for(let i=0;i<n;i++){const name=await p.evaluate(`show(${i})`);await p.screenshot({path:`${out}/${name}.png`})}await b.close()})()""")
        subprocess.run(["node", str(script), str(page), str(out)], check=True)


if __name__ == "__main__":
    main()
