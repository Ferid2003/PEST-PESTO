"""Parametric sections in millimetres. Each shell is a named, editable vertex group."""
from math import sin, cos, pi, tau, copysign
from mathutils import Vector, Euler
from contextlib import contextmanager
import atlas


class Model:
    def __init__(self):
        self.verts, self.faces, self.uvs, self.groups = [], [], [], {}
        self.transforms = []

    @contextmanager
    def at(self, p, rot=(0,0,0), scale=(1,1,1)):
        self.transforms.append((Vector(p),Euler(rot).to_matrix(),Vector(scale)))
        yield
        self.transforms.pop()

    def point(self, v):
        v = Vector(v)
        for pos,mat,s in reversed(self.transforms):
            v = pos+mat@(v*s)
        return tuple(v)

    def shell(self, label, rows, tiles, ornament=None, grain=False):
        """Stitch a sequence of closed cross-sections, collapsing point ends."""
        n = max(map(len,rows))
        start = len(self.verts)
        bounds = [(min(a),max(a)) for a in zip(*(p for row in rows for p in row))]
        def norm(p,i):
            lo,hi = bounds[i]
            return (p[i]-lo)/max(.0001,hi-lo)
        ids = []
        for row in rows:
            ids.append(list(range(len(self.verts),len(self.verts)+len(row))))
            self.verts.extend(self.point(p) for p in row)
        self.groups.setdefault(label,[]).extend(range(start,len(self.verts)))
        for k in range(len(rows)-1):
            tile = tiles if isinstance(tiles,str) else tiles[k]
            for j in range(n):
                face,coords = [],[]
                for i,l in [(k,j),(k,j+1),(k+1,j+1),(k+1,j)]:
                    a = l%len(rows[i])
                    idx = ids[i][a]
                    if idx in face:
                        continue
                    face.append(idx)
                    p = rows[i][a]
                    if tile == 'ornament':
                        u,v = .5+p[0]/(2*ornament[0]),.5+p[1]/(2*ornament[1])
                        if ornament[1] < 95:
                            radius = ((u-.5)**2+(v-.5)**2)**.5*2
                            factor = (radius/.95)**1.92*.95 if radius < .95 else 1
                            u,v = .5+(u-.5)*factor,.5+(v-.5)*factor
                    elif grain:
                        u,v = norm(p,2), l/n if len(rows[i])>1 else (j+.5)/n
                    else:
                        u,v = l/n if len(rows[i])>1 else (j+.5)/n, i/(len(rows)-1)
                    coords.append(atlas.uv(tile,u,v))
                self.faces.append(face)
                self.uvs.append(coords)

    def turn(self, label, profile, tiles, n=16, xy=(1,1), form=None, ornament=None):
        rows = []
        for k,(r,z) in enumerate(profile):
            row = []
            for j in range(n if r else 1):
                a = tau*j/n
                rad,h = form(a,r,z,k) if form and r else (r,z)
                row.append((rad*cos(a)*xy[0],rad*sin(a)*xy[1],h))
            rows.append(row)
        self.shell(label,rows,tiles,ornament)

    def oval(self,label,tile,center,radii,rot=(0,0,0),n=10,bands=5,form=None):
        with self.at(center,rot,radii):
            prof = [(0,-1)]+[(sin(pi*j/bands),-cos(pi*j/bands)) for j in range(1,bands)]+[(0,1)]
            self.turn(label,prof,tile,n,form=form)

    def shaft(self,label,profile,tiles,n=12,power=.66):
        """A tapered oval or softened rectangular sweep along Y. Each section is y, width, thickness, height[, x]."""
        rows = []
        def sp(t):
            return copysign(abs(t)**power,t)
        for y,w,d,z,*shift in profile:
            x = shift[0] if shift else 0
            rows.append([(x+w*.5*sp(cos(tau*j/n)), -d*.5*sp(sin(tau*j/n)), y)
                         for j in range(n if w else 1)])
        # Keep grain longitudinal even on a curved handle.
        start = len(self.verts)
        with self.at((0,0,0),(-pi/2,0,0)):
            self.shell(label,rows,tiles,grain=True)
        for row,section in zip(rows,profile):
            dz = Vector(self.point((0,0,section[3])))-Vector(self.point((0,0,0)))
            for i in range(len(row)):
                self.verts[start] = tuple(Vector(self.verts[start])+dz)
                start += 1

    def append(self,other,offset):
        i = len(self.verts)
        self.verts.extend(tuple(Vector(v)+Vector(offset)) for v in other.verts)
        self.faces.extend([[i+j for j in f] for f in other.faces])
        self.uvs.extend(other.uvs)
        for name,ids in other.groups.items():
            self.groups.setdefault(name,[]).extend(i+j for j in ids)

    def floor(self):
        zmin = min(v[2] for v in self.verts)
        self.verts = [(x,y,z-zmin) for x,y,z in self.verts]


# Radius, height, interior floor, oval ratio, exterior glaze
VESSELS = {
    'DinnerPlate': (136,22,6,1,'green'),
    'SidePlate': (98,18,6,1,'sage'),
    'OvalPlatter': (108,25,7,1.56,'clay'),
    'PastaBowl': (116,48,8,1,'green'),
    'SoupBowl': (86,69,9,1,'sage'),
    'OliveBowl': (56,38,7,1,'clay'),
}


def pottery(key):
    m = Model()
    R,H,t,S,glaze = VESSELS[key]
    bowl = 'Bowl' in key
    foot = .44 if bowl else .62
    # A recessed underside, narrow foot, rolled lip and broad painted flange.
    profile = [(0,2),(foot-.06,2),(foot-.04,0),(foot,0),
               (foot+.025,3),(.72,t*.45+(.21*H if bowl else 0)),
               (.89,H*.54 if bowl else H*.46),(.985,H-5),(1,H-2),(.989,H),
               (.95,H-.35),(.78,H-3 if not bowl else H-7),
               (.69,H*.52 if bowl else t+1),(.48 if bowl else .59,t),(0,t)]
    if key=='SoupBowl' or key=='OliveBowl':
        profile[11:13] = [(.865,H*.6),(.68,H*.29)]
    tiles = ['cream','cream','clay','cream','cream',glaze,glaze,'green','green']+['ornament']*5
    m.turn('Wheel thrown body',[(a*R,b) for a,b in profile],tiles,36 if R>=95 else 32,(S,1),ornament=(R*S,R))
    return m
