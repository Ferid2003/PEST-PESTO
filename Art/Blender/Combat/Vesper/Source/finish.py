"""Generate the shared weathered metal, enamel, leather and organic surface atlas."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from scipy.ndimage import gaussian_filter
out=Path(__file__).resolve().parents[1]/'Textures'
out.mkdir(exist_ok=True)
rng=np.random.default_rng(7103)
n=512
def octave(s):
    z=rng.normal(size=(n,n))
    if s: z=gaussian_filter(z,s,mode='wrap')
    return z/z.std()
def rgb(h):return np.array(list(bytes.fromhex(h)))
# Columns across each scanline, in order from the top left
palette=[
('171A20',.54,.55),('323941',.42,.77),('535C65',.38,.83),('899197',.33,.79),
('9D2120',.41,.5),('531519',.5,.52),('B57B41',.36,.8),('DFCFA4',.51,.34),
('101116',.77,.03),('49362F',.64,.18),('57111D',.31,.1),('954938',.47,.66),
('292329',.5,.55),('211C24',.32,.68),('161618',.45,.42),('000000',.3,.24)]
color=np.zeros((2048,2048,3),dtype='uint8')
mask=np.zeros_like(color)
normal=np.zeros_like(color)
def cast(x):return np.uint8(np.clip(x,0,255))
def put(img,k,val):
    x,y=k%4*n,k//4*n
    img[y:y+n,x:x+n]=cast(val)
y,x=np.mgrid[:n,:n]
for k,(tone,r,m) in enumerate(palette):
    grain,small,mid,big,cloud=[octave(s) for s in (0,1.3,4,13,39)]
    patina=mid*.44+small*.35+big*.59+.65*cloud
    p=rgb(tone)*(1+.087*patina[:,:,None])+(grain*3.1+small*1.6)[:,:,None]
    scratches=Image.new('L',(n,n))
    d=ImageDraw.Draw(scratches)
    for i in range(310):
        u,v=rng.uniform(0,n,2)
        a=rng.uniform(-1.5,1.5) if i%4==0 else rng.normal(-.37,.17)
        l=min(144,3+rng.exponential(17))
        d.line((u,v,u+l*np.cos(a),v+l*np.sin(a)),fill=int(rng.integers(30,210)),width=2 if i%18==0 else 1)
    cuts=np.array(scratches)/255
    chips=np.clip((mid*.65+small*.6+big*.42+grain*.22-2.23)*2,0,1)
    wear=np.clip(chips+cuts*np.clip(.7+small*.2,0,1),0,1)
    strength=.72 if k in [4,5,6,7,11] else .38
    p=p+(rgb('979392')-p)*strength*wear[:,:,None]
    h=.062*grain+.23*small+.17*mid-1.6*wear
    if k==8:
        h+=.52*np.sin((x+y)*.98)*np.sin((x-y)*.98)
        p+=h[:,:,None]*11
    if k==9:
        h+=np.sin(y*.97+big*.45)*.26
    if k==10:
        veins=np.exp(-np.abs(mid+.51*big)*10)
        p+=veins[:,:,None]*[72,11,4]+np.maximum(0,cloud[:,:,None])*[25,6,3]
        h+=.65*veins
    rr=np.clip(r+patina*.037+grain*.018-wear*.097,.14,.91)
    put(color,k,p)
    put(mask,k,np.stack([x*0+255,rr*255,x*0+m*255],axis=2))
    dy,dx=np.gradient(h)
    vec=np.stack([-dx,dy,x*0+1.6],axis=2)
    put(normal,k,(vec/np.linalg.norm(vec,axis=2)[:,:,None]+1)*127.5)
# Paint directly into the material atlas so the emblems survive export.
def typeface(pt,mono=False):
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('Mono' if mono else 'Condensed')+'-Bold.ttf',pt)
for k in [12,13,14,15]:
    a=Image.new('L',(n,n)); d=ImageDraw.Draw(a)
    if k==12:
        d.text((245,220),'07',font=typeface(304),anchor='mm',fill=255,stroke_width=5)
        d.text((246,406),'V E S P E R',font=typeface(51,True),anchor='mm',fill=255)
        d.line((75,357,416,357),fill=255,width=9)
    elif k==13:
        # Fractured halo
        d.arc((113,101,399,387),-69,249,fill=255,width=21)
        d.polygon([(256,29),(277,160),(256,217),(235,160)],fill=255)
        d.polygon([(148,204),(256,259),(364,204),(278,301),(256,473),(234,301)],fill=255)
        for s in [-1,1]:
            for i in range(3):d.line((256+s*(153-i*3),200+37*i,256+s*(206-i*8),176+37*i),fill=255,width=15)
    elif k==14:
        for i in range(6):
            d.rectangle((34,45+i*78,478,69+i*78),fill=255 if i in (0,5) else 143)
            d.rectangle((80,45+i*78,103,69+i*78),fill=0)
        d.rectangle((236,89,276,404),fill=0)
    else:
        d.ellipse((26,26,486,486),fill=255)
    w=(np.array(a)/255)*np.clip(1.13-(octave(.8)+octave(6)*.5)*.24,0,1)
    tex=color[(k//4)*n:(k//4+1)*n,(k%4)*n:(k%4+1)*n].copy()
    put(color,k,tex+(rgb('E7D3A7')-tex)*w[:,:,None])
for data,key in [(color,'BaseColor'),(normal,'Normal'),(mask,'ORM')]:
    Image.fromarray(data).save(out/('T_Vesper_'+key+'.png'),compress_level=2)
