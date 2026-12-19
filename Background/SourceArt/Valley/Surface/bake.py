"""Bake two world-aligned data textures from valley_surface.export() and the Gaea height field."""
from pathlib import Path
import json,math
import numpy as np
import OpenImageIO as oiio
root=Path(__file__).resolve().parent
N=2048

def write(name,*channels):
    a=(np.clip(np.stack(channels,axis=-1),0,1)*255+.5).astype(np.uint8)
    spec=oiio.ImageSpec(N,N,len(channels),'uint8')
    spec.attribute('oiio:UnassociatedAlpha',1)
    out=oiio.ImageOutput.create(str(root/(name+'.png')))
    assert out.open(str(root/(name+'.png')),spec)
    assert out.write_image(a)
    out.close()
    print(name,a.shape,a.mean(axis=(0,1)))

def contact():
    d=json.loads((root/'placements.json').read_text())
    z=np.array(d['z'],np.float32)
    q=(np.arange(N,dtype=np.float32)+.5)*(608/N)-304
    def index(axis,x):
        a=np.array(axis,np.float32)
        i=(a.searchsorted(x)-1).clip(0,len(a)-2)
        return i,((x-a[i])/(a[i+1]-a[i])).clip(0,1)
    i,f=index(d['x'],q)
    j,g=index(d['y'],-q[:,None])
    h=(1-np.maximum(f,g))*z[j,i]+np.minimum(f,g)*z[j+1,i+1]+np.maximum(f-g,0)*z[j,i+1]+np.maximum(g-f,0)*z[j+1,i]
    ao=np.zeros_like(h)
    foot=np.zeros_like(h)
    for k in ('rocks','trees'):
        for x,y,*vals in d[k]:
            if k=='rocks':
                rx,ry,angle=vals
                rx=min(24,rx)*.9+.43
                ry=min(24,ry)*.9+.43
            else:
                height=vals[0]
                rx=ry=height*.31+.36
                angle=0
            radius=max(rx,ry)*2.8
            l,r=q.searchsorted([x-radius,x+radius])
            t,b=q.searchsorted([y-radius,y+radius])
            if l==r or t==b:continue
            X=q[l:r]-x
            Y=q[t:b,None]-y
            c,s=math.cos(angle),math.sin(angle)
            dist=((X*c+Y*s)/rx)**2+((Y*c-X*s)/ry)**2
            a=ao[t:b,l:r]
            if k=='rocks':
                m=foot[t:b,l:r]
                np.maximum(m,np.exp(-dist*.49),out=m)
                a[:]=1-(1-a)*(1-.79*np.exp(-dist*.95))
            else:
                a[:]=1-(1-a)*(1-.46*np.exp(-dist*1.03)-.35*np.exp(-dist*13))
    encoded=np.rint((h+16)*512)
    write('T_V_Footprint',ao,foot,np.floor(encoded/256)/255,(encoded%256)/255)

def alpine():
    z=np.load(root.parent/'Gaea/Out3/PP_Backdrop_Height.npy')[:N,:N]
    def smooth(a,k):
        # Separable box average, with edge padding.
        for axis in (0,1):
            a=np.pad(a,((k+1,k),(0,0)),mode='edge')
            a=np.cumsum(a,axis=0,dtype=np.float64)
            a=((a[2*k+1:]-a[:-2*k-1])/(2*k+1)).T
        return a.astype(np.float32)
    gy,gx=np.gradient(z,8000/N)
    slope=np.hypot(gx,gy)
    low=smooth(z,16)
    mid=smooth(z,5)
    micro=smooth(z,2)
    relief=.5+(z-micro)*.16+(z-mid)*.038+(z-low)*.009
    pockets=(mid-z)*.076+(low-z)*.019
    ledges=(micro-mid)*.115+(mid-low)*.025+.5
    write('T_V_Watershed',relief, pockets,ledges, (slope-.34)*1.3)

if __name__=='__main__':
    contact()
    alpine()
