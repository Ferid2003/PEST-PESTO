"""Generate a shared 1K restaurant palette. Coordinates are in pixels, from the top left."""
from math import pi
import numpy as np
from PIL import Image

# Name, sRGB, roughness, metallic, colour variation
swatches = [
    ('cream','FFF1D0',.26,0,2), ('green','20504A',.28,0,2), ('sage','518476',.28,0,3),
    ('clay','BF5934',.33,0,3), ('steel','D1D8DE',.23,.95,2), ('gold','E9AD58',.27,.91,3),
    ('copper','DE8458',.29,.88,3), ('iron','626677',.33,.87,3), ('ivory','FFE2AE',.37,0,5),
    ('leaf','4F942C',.38,0,14), ('herb','28652A',.4,0,13), ('tip','8BB234',.42,0,10),
    ('red','DF2C14',.29,0,17), ('pulp','FF582C',.34,0,17), ('seed','FFA339',.37,0,10),
    ('berry','A51E27',.35,0,17), ('berrylit','DA3242',.32,0,18), ('jam','8A1521',.27,0,11),
    ('toast','DA893B',.65,0,28), ('crust','A94C1E',.57,0,28), ('crumb','F6C170',.72,0,22),
    ('coffee','834328',.73,0,30), ('cake','B56B3D',.69,0,26), ('cocoa','74351F',.83,0,34),
    ('creamfood','FFF0C9',.44,0,8), ('frost','FFF8E6',.4,0,5), ('choc','50221D',.39,0,13),
    ('curd','FFB314',.29,0,13), ('zest','FF9203',.42,0,12), ('lemon','FFDA44',.28,0,16),
    ('egg','FFC236',.43,0,17), ('baked','F39713',.47,0,22), ('cheese','FFE795',.41,0,9),
    ('rice','D5A361',.4,0,24), ('grain','FCE2A6',.35,0,11), ('porcini','954724',.33,0,19),
    ('stem','F2CAA1',.49,0,14), ('gill','632E25',.55,0,13), ('oil','D8A528',.22,0,6),
    ('pepper','442922',.55,0,6), ('wood','B66A35',.47,0,16), ('walnut','713823',.5,0,13)
]
RECT = {'ornament': (0,0,512,512)}
for i,(name,*_) in enumerate(swatches):
    if i < 16:
        RECT[name] = (512 + 128*(i%4),128*(i//4),128,128)
    elif i < 40:
        RECT[name] = (128*(i%8),512 + 128*((i-16)//8),128,128)
    else:
        RECT[name] = (512*(i-40),896,512,128)


def uv(tile, u, v):
    x,y,w,h = RECT[tile]
    return (x+5+u*(w-10))/1024, 1-(y+5+v*(h-10))/1024


def rgb(code):
    return np.array(list(bytes.fromhex(code)),dtype=float)


def pigment(size, rng, code, strength, name):
    w,h = size
    y,x = np.mgrid[:h,:w]
    noise = rng.normal(0,.35,(h,w))
    for scale, weight in [(5,.36),(21,.53),(55,.35)]:
        src = Image.fromarray(rng.normal(size=(h//scale+2,w//scale+2)).astype('f'))
        noise += weight*np.asarray(src.resize((w,h),Image.Resampling.BICUBIC))
    if name in ('wood','walnut'):
        flow = 1.6*np.sin(x*.038+y*.08)+3*np.sin(x*.02-y*.04)
        for cx,cy in [(94,68),(317,39),(419,98)]:
            flow += 14*np.exp(-((x-cx)/37)**2-((y-cy)/16)**2)
        noise = noise*.44 + np.sin((y+flow)*.6)*.44 - np.maximum(0,np.cos((y+flow)*1.24))**7
    if name in ('cake','coffee','cocoa','toast','crust','crumb','rice','egg'):
        noise -= (rng.random((h,w))<.055)*rng.uniform(.4,1.8,(h,w))
    if name in ('steel','gold','copper'):
        noise *= .35
    if name in ('cream','green','sage','ornament','clay'):
        noise = noise*.38 - (rng.random((h,w))<.008)*rng.uniform(4,23,(h,w))
    return rgb(code)+np.round(noise*strength)[:,:,None]*[1,.89,.73]


def maiolica(rng):
    # A hand-painted lemon with paired lanceolate leaves, repeated around a double pinstripe.
    y,x = (np.mgrid[:512,:512]-255.5)/250.8
    a = np.arctan2(y,x)
    r = np.hypot(x,y) + .0013*np.sin(9*a)+.001*np.cos(17*a)
    t = (a+pi/12)%(pi/6)-pi/12
    u,v = t*.90, r-.879
    base = pigment((512,512),rng,'FFF1D0',2,'ornament')
    def ink(mask, code):
        base[mask] = rgb(code)+rng.normal(0,1.3,(int(mask.sum()),1))
    ink((r>.954)|((r>.781)&(r<.794)), '20504A')
    ink((r>.929)&(r<.94), 'C78035')
    ink((r>.806)&(r<.812), '518476')
    ink((r>.98)&(r<.988), '66998A')
    for s in [-1,1]:
        p = u*s
        for cx,cy,slope,L,W,color in [(.109,-.022,-.32,.058,.018,'225349'),(.076,.013,.47,.045,.016,'599077'),(.17,.001,.55,.033,.012,'397364')]:
            dx = (p-cx)/L
            dy = (v-cy-(p-cx)*slope)/W
            ink((abs(dx)**1.4+dy**2)<1,color)
    ink(((u/.052)**2+(v/.036)**2<1)|((abs(u)<.06)&(abs(v)<.008)), 'E79016')
    ink(((u+.003)/.048)**2+((v+.005)/.033)**2<1,'FFBC22')
    ink(((u+.012)/.023)**2+((v+.021)/.006)**2<1,'FFF1A3')
    ink((abs(u)-.222)**2+v**2<.012**2,'BE542D')
    return base


def create(folder):
    folder.mkdir(exist_ok=True,parents=True)
    base = np.zeros((1024,1024,3))
    orm = np.full_like(base,[255,68,0])
    rng = np.random.default_rng(128)
    base[:512,:512] = maiolica(rng)
    for name,color,rough,metal,variation in swatches:
        x,y,w,h = RECT[name]
        base[y:y+h,x:x+w] = pigment((w,h),rng,color,variation,name)
        orm[y:y+h,x:x+w] = [255,round(rough*255),round(metal*255)]
    for suffix,data in [('BaseColor',base),('ORM',orm)]:
        Image.fromarray(np.uint8(np.clip(data,0,255))).save(folder/f'T_Trattoria_{suffix}.png', optimize=True)
