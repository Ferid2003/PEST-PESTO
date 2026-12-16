"""Shared Vesper-family parts (exec'd after kit_base). Units: cm, muzzle toward -X, Z up, both sides detailed."""
def P(poly, y, w, k, b=.12, e=None, s=1, decal=False):
    plate(poly, y*s, w, k, b, e, decal)

def vgrip(tint=hide):
    """The Vesper pistol grip, trigger housing and gold trigger, unchanged so every long gun is held the same way."""
    plate([(1,-3),(12,-4),(11,-8),(12.3,-13.7),(16,-20.3),(14.8,-23),(7,-23),(4,-18.3),(2.1,-11.2),(.2,-9)],0,5.9,steel,.48,iron)
    plate([(5.5,-21),(14.8,-20),(16.4,-21.3),(16,-23.9),(7.5,-24.3)],0,6.6,black,.28,iron)
    plate([(-9,-5),(-6.3,-6),(-6.4,-12.1),(-4,-14.55),(4,-13.76),(6,-15.36),(3,-16.25),(-4.2,-16.66),(-8.8,-13.35)],0,3.8,steel,.3,iron)
    plate([(-2,-5),(2,-5.7),(.1,-8.6),(-2.2,-9.8),(-1.1,-8)],0,2.1,gold,.12,bright)
    for s in [-1,1]:
        P([(2.3,-6.8),(9.5,-7.2),(10.2,-13),(14.25,-20),(7.6,-21),(5.5,-17.4)],3,.64,rubber,.23,black,s)
        P([(4.3,-8.7),(8.3,-8.6),(9.9,-14.5),(12.1,-19.3),(8.2,-19.9),(6.1,-15.6)],3.32,.34,tint,.14,steel,s)
        for i in range(6): stripe(6.78+.61*i,3.55*s,-10.45-i*1.52,4.7,.58,19,black)
        stud(5.5,3.35*s,-7.65,.42,gold)
        stripe(11.6,3.36*s,-22.3,5.8,.34,3,gold)

def serial(x, y, z, l, h, s):
    block(x, y*s, z, l, .16, h, serial_k, 0, decal=True)
serial_k = 12

def eye(cx, cz, y0, R, s, glow=fire, iris=meat, pupil=rubber):
    """Scaled Vesper eye: dark bezel, iron/gold/steel halos, ember ring, crest spikes and a slit-pupil orb."""
    q = R/8.36
    def face(y, r, d, k, n=32, b=.08, e=None): disk((cx, s*(y0+(y-6.6)*q), cz), Y, r*q, d*q, k, n, b*q, e)
    def halo(y, r, ri, d, k, n=32, b=0, e=None): ring((cx, s*(y0+(y-6.6)*q), cz), Y, r*q, ri*q, d*q, k, n, b*q, e)
    face(6.6, 8.36, 1.98, black, 16, .21, iron)
    halo(7.5, 8.26, 7.18, .74, iron, 16, .12, bright)
    halo(7.93, 7.59, 7.3, .12, gold)
    halo(7.75, 7.2, 6.75, .26, coal)
    halo(7.98, 6.76, 5.5, .87, steel, 28, .12, iron)
    halo(8.23, 5.62, 5.06, .67, copper, 32, .08, gold)
    halo(8.53, 5.15, 4.92, .1, glow)
    face(7.86, 5.1, .46, iris, 32, 0)
    for j in range(8):
        a = (j+.5)*tau/8
        stud(cx+7.61*q*cos(a), s*(y0+(7.94-6.6)*q), cz+7.61*q*sin(a), .31*max(q, .6), gold)
    for j in range(4):
        a = j*pi/2
        def crest(shape): return [(cx+(x*cos(a)-z*sin(a))*q, cz+(x*sin(a)+z*cos(a))*q) for x, z in shape]
        P(crest([(10.74,0),(7.7,1.54),(6.1,.93),(5.74,0),(6.1,-.93),(7.7,-1.54)]), y0+(8.05-6.6)*q, 1.2*q, steel, .14*q, bright, s)
        P(crest([(9.82,0),(7.47,.65),(6.68,0),(7.47,-.65)]), y0+(8.73-6.6)*q, .19*q, gold, .045*q, None, s)
    yy = lambda y: s*(y0+(y-6.6)*q)
    orb((cx, yy(8.01), cz), (4.86*q, 1.28*q, 4.86*q), iris, 28, 12, .06)
    orb((cx, yy(8.99), cz), (3.98*q, .86*q, 3.54*q), coal, 24, 12)
    orb((cx, yy(9.34), cz), (3.43*q, .93*q, 3.22*q), glow, 24, 12)
    orb((cx, yy(9.93), cz), (2.21*q, .66*q, 2.77*q), hot if glow == fire else glow, 24, 10)
    orb((cx, yy(10.48), cz), (.85*q, .27*q, 2.86*q), pupil, 14, 10)

def talon(base, tip, curl, w, k=steel, e=bright, s=1, y=0):
    """Swept talon plate from a base edge (two points) to a curled tip, in the XZ plane at side y."""
    (x0, z0), (x1, z1) = base; tx, tz = tip; cx_, cz_ = curl
    P([(x0, z0), (cx_, cz_), (tx, tz), ((x1+tx)/2 + (cx_-x0)*.15, (z1+tz)/2), (x1, z1)], y, w, k, .2, e, s)

def ribs(x0, x1, n, ztop, zbot, y, s, k=steel, glow=fire, strand_k=(meat, copper, fire, meat)):
    """Vesper rib cage: twisted glowing strands behind a row of curved steel ribs."""
    span = x1 - x0
    for j in range(len(strand_k)):
        path = [(x0+i*span/10, s*(y-1.2+.5*sin(i*1.84+j*1.7)), (ztop+zbot)/2+(ztop-zbot)*.22*cos(i*1.76+j*1.61)) for i in range(11)]
        strand(path, .5 if j != 2 else .3, strand_k[j])
    for i in range(n):
        x = x0 + (i+.5)*span/n; hgt = ztop - zbot
        P([(x-.5, ztop), (x+.5, ztop-.1), (x+.9, zbot+hgt*.55), (x+.4, zbot), (x-.4, zbot), (x, zbot+hgt*.5)], y, .9, k, .14, iron, s)
        stripe(x+.5, (y+.5)*s, zbot+hgt*.6, .3, hgt*.35, 2, gold)

# ---- detail helpers (trims, screws, grilles, cables) ----
from math import hypot, atan2, degrees
def seam(pts, y, s, k=rubber, t=.12):
    """Thin line strips along a polyline on the side surface at y (unsigned)."""
    for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
        stripe((x0+x1)/2, y*s, (z0+z1)/2, hypot(x1-x0, z1-z0)+t*.5, t, degrees(atan2(z1-z0, x1-x0)), k)
def shrink(poly, d):
    cx = sum(p[0] for p in poly)/len(poly); cz = sum(p[1] for p in poly)/len(poly)
    return [(x-(x-cx)/(hypot(x-cx, z-cz) or 1)*d, z-(z-cz)/(hypot(x-cx, z-cz) or 1)*d) for x, z in poly]
def screw(x, y, z, s, r=.2, k=iron):
    disk((x, y*s, z), Y, r, .14, k, 8, .03)
    block(x, (y+.075)*s, z, r*1.5, .04, r*.32, black, 0, tilt=35)
def panel(poly, y, w, k, s, trim=iron, b=.2, e=None, screws_at=(), t=.12, d=.34):
    """Side plate with an inner trim line and optional screws: the basic unit of surface detail."""
    P(poly, y, w, k, b, e, s)
    surf = y + w/2 + .03
    if trim is not None:
        q = shrink(poly, d); seam(q+[q[0]], surf, s, trim, t)
    for x, z in screws_at: screw(x, surf-.02, z, s)
def grille(x0, z, y, s, n, pitch, l=.5, h=2, k=rubber, glow=None, tilt=0):
    for i in range(n):
        inset(x0+i*pitch, y*s, z, l, h, tilt, k)
        if glow is not None: stripe(x0+i*pitch, (y+.17)*s, z, l*.3, h*.62, tilt, glow)
def cable(points, r, k=rubber, collars=(), ck=iron):
    strand(points, r, k, 8, 4)
    for i in collars:
        a = V(points[min(i+1, len(points)-1)]) - V(points[max(i-1, 0)])
        disk(points[i], a, r*1.5, r*2, ck, 10, .04)
