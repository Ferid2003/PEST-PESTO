"""LANTERN 09 — long arc caster: a floating crystal held between two long fork prongs, fed by a slim capacitor drum.
Theme: void — near-black violet armour, tarnished silver filigree, violet glow. Parts: Receiver, Prongs, Crystal, Drum, Stock."""
from pathlib import Path
KIT = Path(__file__).resolve().parents[2]/"Kit"
exec(compile(open(KIT/"kit_base.py").read(), "kit_base.py", "exec"))
exec(compile(open(KIT/"kit_parts.py").read(), "kit_parts.py", "exec"))
OUTDIR = Path(__file__).resolve().parents[1]
NAME, NUMBER = 'Lantern', '09'
THEME = dict(tiles={black:(13,11,18), steel:(32,29,40), iron:(60,56,72), bright:(108,104,122), red:(50,22,66), wine:(24,14,32),
                    gold:(126,124,140), hide:(38,28,48), bone:(150,140,166), meat:(62,20,80), copper:(80,50,104)},
             glow=[(.55,.08,1),(.85,.3,1),(.3,.03,.6),(.45,.2,1)], ink=(0xB0,0x84,0xF0), wear=1.15, power=.22)
CZ = 4
part('Receiver')
plate([(-18,-4.6),(-18,6.4),(-14,8.6),(8,8.8),(13,7),(14,-4),(8,-6),(-2,-5),(-7,-6.6),(-18,-6.6)],0,6.4,black,.45,iron)
for i in range(9): block(-11+i*2,0,9.05,1,2.4,.5,iron,.05,bright)
vgrip(tint=hide)
for s in (-1,1):
    panel([(-17.4,5.6),(-13.6,7.9),(7,8.1),(11.6,6.4),(9,1.2),(-17,1.2)],3.4,.7,red,s,gold,.3,iron,
          screws_at=[(-16.4,5.2),(10,6.4),(-16.4,1.8),(8.6,1.8)],t=.08)
    P([(-13,6.2),(-10.4,7.4),(-2,7.5),(-3,3.2),(-12.6,3.2)],3.82,.24,wine,.1,gold,s)
    for j in range(4): stripe(-11.6+j*2.4,3.98*s,5.2,.14,3.2,22,gold)
    seam([(-12.4,3.6),(-10,6.9),(-3.2,7),(-3.8,3.6),(-12.4,3.6)],3.98,s,gold,.07)
    stripe(-8,3.98*s,2.4,8.6,.22,0,fire)
    serial(3.6,3.82,4.8,5.2,4.4,s)
    for x,z in [(-15,-5.4),(12.6,-2.4)]: stud(x,3.6*s,z,.4,gold)
    panel([(-17.6,-.4),(13,-.4),(13.5,-3.6),(8,-5.6),(-17.6,-5.6)],3.35,.6,steel,s,rubber,.16,iron,t=.07)
    grille(-15.6,-2.6,3.66,s,6,1.6,.5,1.8,rubber,coal)
    cable([(-17.4,3.2*s,7),(-19,2.6*s,8),(-22,1.6*s,8.4),(-26,1.4*s,8.6)],.24,copper,(1,))
    cable([(-17.4,3.2*s,.6),(-19,2.6*s,-.2),(-22,1.6*s,-.6),(-26,1.4*s,-.6)],.24,copper,(1,))
ring((-18.4,0,CZ),X,5.2,4.0,1.0,gold,8,.1,bright)                                       # octagon halo
ring((-18.9,0,CZ),X,4.0,3.7,.4,fire,8)
disk((-18.6,0,CZ),X,2.0,1.4,iron,8,.1,bright); disk((-19.4,0,CZ),X,1.2,.4,fire,8,0)
part('Prongs')
for d in (1,-1):
    zc = lambda z: CZ + d*z
    path = [(-18,0,zc(3.4)),(-30,0,zc(4.8)),(-44,0,zc(4.6)),(-55,0,zc(2.8)),(-61,0,zc(1.0))]
    strand(path,1.05,steel,8,4,.3)
    strand([(x+.3,0,CZ+(z-CZ)*.78) for x,_,z in path[:4]],.24,fire,6,3,.6)
    for s in (-1,1):
        P([(-19,zc(2.8)),(-30,zc(4.2)),(-42,zc(4.0)),(-42,zc(5.6)),(-30,zc(6.0)),(-19,zc(4.6))],.75,.35,red,.12,gold,s)
        seam([(-20,zc(3.7)),(-30,zc(5.1)),(-41,zc(4.8))],.95,s,gold,.07)
        for x in (-24,-36): screw(x,.93,zc(4.6 if x==-24 else 4.8),s,.14)
    for x,z in ((-30,4.8),(-44,4.6),(-52,3.6)): orb((x,0,zc(z)),(.6,1.25,.6),gold,10,6)
    for j in range(4): disk((-46-j*2.2,0,zc(4.2-j*.55)),X,1.25-j*.1,.35,iron,8,.04)        # emitter fins
    orb((-61.4,0,zc(.95)),(.55,.55,.55),hot,10,6)
strand([(-61,0,CZ-.8),(-61.4,.4,CZ-.3),(-60.8,-.4,CZ+.2),(-61.4,.4,CZ+.6),(-61,0,CZ+.9)],.09,hot,5,2)
part('Crystal')
cx = -40
orb((cx,0,CZ),(7.4,2.1,2.1),fire,6,4)
orb((cx,0,CZ),(4.6,1.1,1.1),hot,6,4)
for ax in ((1,0,0),(1,0,.5),(1,0,-.5)): ring((cx,0,CZ),ax,3.2,2.95,.22,gold,28)
for x in (cx-8.2,cx+8.2): orb((x,0,CZ),(.45,.45,.45),gold,8,4)
part('Drum')
plate([(-8,8.8),(4,8.8),(3,10.2),(-7,10.2)],0,2.0,iron,.15,bright)
disk((-2,0,11.9),X,1.9,15,steel,12,.15,iron)
for x in (-9.8,5.8): ring((x,0,11.9),X,2.1,.9,.6,gold,12,.05)
for x in (-5,-2,1): ring((x,0,11.9),X,1.98,1.88,.3,iron,12)
for k in range(4):
    a = pi/4 + tau*k/4
    orb((-2,1.8*cos(a),11.9+1.8*sin(a)),(6.4,.42,.42),fire,8,4)
disk((6.4,0,11.9),X,.5,.6,hot,8,0)
part('Stock')
plate([(13,7),(19,8.4),(36,7.6),(40.6,4.6),(40,-9.4),(35,-10.4),(28,-5.6),(18,-3.6),(13,-1)],0,5.4,steel,.4,iron)
for i in range(8): block(40.4+.12*i,0,3.4-1.7*i,1.3,5.8,1.1,rubber,.21,steel,5)
for s in (-1,1):
    panel([(14,6.2),(19,7.4),(34,6.8),(37,3),(29,-1.6),(15,-.4)],2.95,.6,red,s,gold,.25,iron,
          screws_at=[(15,5.4),(33.4,6),(16,.4)],t=.08)
    for j in range(4): stripe(20+j*3,3.28*s,3.2,.14,3.4,22,gold)
    stripe(37.6,3.1*s,-3.6,.36,5,8,fire)
    grille(31,-7.4,2.7,s,3,1.3,.6,2.2,black)
    for x,z in [(38.4,4.2),(38.6,-8.6)]: stud(x,2.75*s,z,.38,gold)
exec(compile(open(KIT/"kit_finish.py").read(), "kit_finish.py", "exec"))
