"""Hillshade preview of a float heightmap .npy (0..1) -> PNG, for quick review."""
import numpy as np, OpenImageIO as oiio, sys
a=np.load(sys.argv[1]).astype(np.float32); out=sys.argv[2]; zr=float(sys.argv[3]) if len(sys.argv)>3 else 2000.; cell=8000./a.shape[0]
step=max(1,a.shape[0]//1024); a=a[::step,::step]; cell*=step
z=a*zr; gy,gx=np.gradient(z,cell)
n=np.dstack([-gx,gy,np.ones_like(z)]); n/=np.linalg.norm(n,axis=2,keepdims=True)
L=np.array([-.5,.6,.62]); L/=np.linalg.norm(L); sh=np.clip((n*L).sum(2),0,1)
zz=z-200
col=np.where(zz[...,None]<0, np.array([.15,.35,.5]), np.dstack([.45+.2*np.clip(zz/1200,0,1),.5+.1*np.clip(zz/1200,0,1),.38+.3*np.clip(zz/1200,0,1)]))
img=(col*(.25+.85*sh[...,None])).clip(0,1)
o=oiio.ImageOutput.create(out);o.open(out,oiio.ImageSpec(img.shape[1],img.shape[0],3,'uint8'));o.write_image((img*255).astype(np.uint8));o.close()
