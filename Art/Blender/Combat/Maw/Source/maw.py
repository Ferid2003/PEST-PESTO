"""MAW 03 — over/under break-action shotgun. Theme: hellforge — blackened iron, forge-scale armour, smouldering seams.
Parts: Receiver, Barrels (hinge at x -2.5 z -0.4), Latch (top lever), Shells, Stock."""
from pathlib import Path
KIT = Path(__file__).resolve().parents[2]/"Kit"
exec(compile(open(KIT/"kit_base.py").read(), "kit_base.py", "exec"))
exec(compile(open(KIT/"kit_parts.py").read(), "kit_parts.py", "exec"))
OUTDIR = Path(__file__).resolve().parents[1]
NAME, NUMBER = 'Maw', '03'
THEME = dict(tiles={black:(13,12,12), steel:(34,32,32), iron:(62,56,52), bright:(104,96,88), red:(76,32,20), wine:(34,18,14),
                    gold:(110,72,38), hide:(40,28,22), bone:(124,112,96), meat:(60,16,10), copper:(96,54,32)},
             glow=[(1,.24,.02),(1,.5,.08),(.6,.06,.01),(1,.36,.03)], ink=(0xE0,0x62,0x1C), wear=1.35, power=.9)
BZ = (5.6, 2.0)                                                                       # bore heights, top/bottom
def scales(x0,x1,z0,z1,y,s,k=red,glow=coal):
    """Overlapping forged scales in staggered rows, with smoulder lines in the gaps."""
    row = 0; z = z1
    while z > z0 + .6:
        off = .7 if row % 2 else 0; x = x0 + off
        while x < x1 - .9:
            P([(x,z),(x+1.5,z),(x+1.4,z-1.1),(x+.75,z-1.6),(x+.1,z-1.1)],y,.3,k,.1,iron,s)
            x += 1.5
        stripe((x0+x1)/2,(y-.05)*s,z-1.2,x1-x0-.6,.1,0,glow)
        z -= 1.2; row += 1
part('Receiver')
plate([(-2.5,-2.4),(-2.5,7.4),(1,8.4),(10,8.4),(13,6),(13,-4),(8,-6),(1,-5.6),(-2,-4)],0,5.4,steel,.45,iron)
vgrip(tint=hide)
disk((-2.5,0,-.4),Y,1.7,5.8,iron,16,.12,bright)                                        # hinge knuckle
for s in (-1,1):
    disk((-2.5,2.95*s,-.4),Y,1.15,.3,gold,8,.05); disk((-2.5,3.15*s,-.4),Y,.45,.1,fire,8,0)
    side = [(-1.6,-1.6),(-1.6,7),(1.4,7.8),(9,7.8),(11.8,5.4),(10,-2.8),(2,-3)]
    panel(side,2.75,.4,steel,s,black,.2,iron,screws_at=[(-.9,6.6),(10.4,5.2),(-.9,-1.2),(9.2,-2.2)])
    scales(-.4,9.6,-1.6,6.8,3.0,s)
    inset(4.6,3.05*s,7.3,8,.6,0,black)
for i in range(5): block(2+i*1.6,0,8.7,.9,4.6,.6,iron,.06,bright)                      # top heat sink
part('Barrels')
for z in BZ:
    disk((-21.4,0,z),X,1.72,37.8,steel,18,.08,iron)
    disk((-2.65,0,z),X,1.78,.4,iron,18,.06,bright)
    for x in [-13.8+1.35*i for i in range(7)]: ring((x,0,z),X,2.15,1.6,.5,black,16,.05,iron)   # heat fins
    for x in (-15,-4.6): ring((x,0,z),X,2.3,2.1,.5,gold,16)
    ring((-42.6,0,z),X,1.5,1.0,.25,fire,14); disk((-42.55,0,z),X,1.02,.2,rubber,12,0)
block(-21.4,0,7.55,38,1.2,.5,black,.1,iron)                                            # vent rib
for i in range(12): block(-38+i*3,0,7.88,.6,1.3,.3,iron,.04,bright)
orb((-39.6,0,8.05),(.25,.25,.25),hot,8,4)
for s in (-1,1):
    block(-21.4,1.25*s,3.8,37.6,.5,1.2,black,.1,iron)                                  # side ribs between barrels
    for x in range(-36,-16,3): stripe(x,1.52*s,3.8,1.6,.12,0,coal)
    for x in (-36,-28,-20): screw(x,1.52,3.8,s,.16)
muz = [(-43.2,.0),(-38.4,-.3),(-38.4,7.9),(-43.2,7.6),(-44,6.3),(-44,1.2)]
plate(muz,0,4.6,black,.35,iron)                                                        # muzzle collar
for s in (-1,1):
    for j in range(3):
        for z in BZ: block(-42.2+j*1.2,2.32*s,z,.5,.2,1.6,fire,0)
    seam([(-38.6,0),(-38.6,7.7)],2.32,s,gold,.12)
fore = [(-30,1.0),(-7,1.0),(-5.4,.2),(-6.6,-2.2),(-28,-2.2),(-31.4,-.6)]
plate(fore,0,4.6,hide,.45,steel)                                                       # forend
for s in (-1,1):
    for i in range(6):
        for j in range(2): block(-25+i*2.2+j*1.1,2.32*s,-.3-j*.9,.7,.06,.7,black,0,tilt=45)   # checkering
    for x in (-28.4,-9.2): screw(x,2.3,-.6,s,.18)
    stripe(-18.4,2.33*s,.65,20,.12,0,coal)
for x in (-29.2,-8.4): block(x,0,-.6,.9,4.9,3.4,iron,.12,bright)
part('Latch')
plate([(9,8.2),(11.6,8.9),(14.2,8.6),(14.4,7.8),(10,7.7)],0,1.5,iron,.12,bright)
disk((10,0,8.2),Z,1.0,.6,gold,10,.05)
for j in range(3): block(12.6+.5*j,0,8.85,.15,1.6,.2,black,0)
part('Shells')
for z in BZ:
    disk((-2.15,0,z),X,1.6,.3,gold,16,.05,bright)
    disk((-4.6,0,z),X,1.45,4.8,meat,14,0)
    disk((-2.0,0,z),X,.42,.05,copper,8,0)
part('Stock')
stock = [(13,6),(19,7.6),(36,6.4),(42,5),(42.6,-9.6),(39.4,-11),(31,-6.4),(20,-4.6),(13,-3)]
plate(stock,0,5.2,steel,.45,iron)
plate([(19,7.6),(33,6.7),(32,8.6),(21,9.2)],0,3.6,black,.3,iron)                        # cheek riser
for x in (23,30): disk((x,0,8.9),Z,.3,.1,iron,8,.02)
for i in range(9): block(43.2+.08*i,0,4.2-1.6*i,1.6,5.8,1.0,rubber,.21,steel,5)
block(42.4,0,-2.6,.6,5.6,15.4,iron,.15,bright,3)
for s in (-1,1):
    panel([(14,5.4),(19,6.8),(34,5.8),(37.4,2.6),(31,-3.4),(20,-3.4),(14,-1.6)],2.6,.4,steel,s,black,.25,iron,
          screws_at=[(15,4.6),(33.4,5.2),(20.4,-2.6),(30.6,-2.6)])
    scales(17,32,-1.8,5,2.9,s)
    sleeve = [(20.8,-3.4),(33.4,-3.4),(35.6,-8.2),(23.2,-7.2)]
    P(sleeve,2.7,.6,hide,.2,black,s)                                                   # shell sleeve
    for j in range(4):
        x = 23.4 + j*2.6
        disk((x,3.25*s,-4.4),Z,.95,4.6,meat,12,.04); disk((x,3.25*s,-2.0),Z,1.0,.35,gold,12,.03)
    for x,z in [(39.6,4),(40.6,-9)]: stud(x,2.7*s,z,.4,gold)
    serial(38.6,2.65,-2.6,3.0,2.8,s)
exec(compile(open(KIT/"kit_finish.py").read(), "kit_finish.py", "exec"))
