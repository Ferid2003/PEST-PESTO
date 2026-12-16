"""WARDEN 02 — heavy six-shot revolver. Theme: reliquary — dark blued steel, aged ivory, smoked brass, ember-gold glow.
Parts: Frame, Cylinder (swings out on its crane for reload), Hammer."""
from pathlib import Path
KIT = Path(__file__).resolve().parents[2]/"Kit"
exec(compile(open(KIT/"kit_base.py").read(), "kit_base.py", "exec"))
exec(compile(open(KIT/"kit_parts.py").read(), "kit_parts.py", "exec"))
OUTDIR = Path(__file__).resolve().parents[1]
NAME, NUMBER = 'Warden', '02'
THEME = dict(tiles={black:(11,12,17), steel:(29,35,47), iron:(56,62,76), bright:(104,108,118), red:(146,130,100), wine:(42,27,20),
                    gold:(156,112,50), hide:(68,45,30), bone:(170,156,126), meat:(70,22,16)},
             glow=[(1,.5,.14),(1,.78,.42),(.8,.22,.03),(1,.7,.4)], ink=(0xC4,0x96,0x48), wear=1.05, power=.85)
part('Frame')
frame = [(-4.6,-1.2),(-4.6,6.9),(5.6,7.3),(9.2,6.4),(10.6,4),(10.6,-.2),(8,-1.6),(4,-1.6),(1,-1.4)]
plate(frame,0,2.5,steel,.3,iron)
block(.6,0,7.4,10.6,2.1,.8,black,.15,iron)                                             # top strap
for x in (-2.6,3.2): disk((x,0,7.82),Z,.28,.1,iron,8,.02)
disk((-14,0,4.2),X,1.15,20.4,steel,16,.06,iron)                                         # barrel
for x in (-6.2,-19.8): ring((x,0,4.2),X,1.3,1.1,.4,gold,16)
for x in (-6.9,-5.5,-20.5,-19.1): ring((x,0,4.2),X,1.22,1.1,.12,iron,16)
plate([(-24.4,5.1),(-4.6,5.5),(-4.6,6.9),(-24,6.4)],0,1.7,steel,.2,iron)               # vent rib
for i in range(9): block(-22.8+i*2.05,0,6.62,1.0,1.0,.35,rubber,.04)
lug = [(-24.4,3.3),(-11,3.1),(-11,.5),(-14,-.4),(-22,.5),(-24.4,1.4)]
plate(lug,0,2.3,black,.3,iron)                                                         # under-lug
for s in (-1,1):
    for x in (-21.4,-17.4,-13.6):                                                     # gothic arch reliquary windows
        P([(x-1.5,.5),(x+1.5,.35),(x+1.5,1.9),(x,3.0),(x-1.5,2.05)],1.2,.25,red,.08,gold,s)
        P([(x-.6,.8),(x+.6,.75),(x+.6,1.9),(x,2.5),(x-.6,1.95)],1.33,.12,wine,.03,None,s)
        stripe(x,1.4*s,1.5,.22,1.2,0,fire)
        seam([(x-1.3,.6),(x-1.3,1.95),(x,2.8),(x+1.3,1.85)],1.34,s,gold,.08)
    seam([(-24,.9),(-22.6,.55),(-21.2,.85),(-19.8,.55),(-18.4,.85),(-17,.55),(-15.6,.85),(-14.2,.2),(-12,.1)],1.17,s,gold,.07)
    seam([(-4.3,-.9),(-4.3,6.5),(5.4,6.9),(8.8,6.1)],1.27,s,black,.1)                 # frame edge line
    seam([(-3.4,-.6),(-3.4,5.8)],1.27,s,gold,.07)
    P([(4.2,-1),(9.8,-.8),(10,4.6),(8.6,6.2),(4.6,6.4)],1.28,.3,iron,.1,bright,s)       # recoil shield
    serial(7.2,1.45,2.6,2.6,2.6,s)
    for x,z in [(4.8,5.6),(9.4,.0),(5,-.4)]: screw(x,1.44,z,s,.17)
    for x,z in [(-3.8,6.2),(-3.8,-.4),(1.2,-1)]: screw(x,1.27,z,s,.19)
    stripe(-.3,1.3*s,7.1,8,.16,0,gold); stripe(-14,1.2*s,4.2,17,.12,0,gold)
    for j in range(6): stripe(-10+j*1.4,1.2*s,4.65,.1,.5,30*(-1)**j,gold)              # barrel engraving
P([(4.4,.8),(6.2,.8),(6.2,4.6),(4.6,4.6)],1.42,.25,iron,.06,bright,1)                 # loading gate (right side)
ring((-24.7,0,4.2),X,2.2,1.35,.4,gold,16)                                               # halo muzzle with rays
ring((-24.5,0,4.2),X,1.5,1.2,.4,iron,16)
for j in range(12):
    a = tau*j/12; L = 3.1 if j%2==0 else 2.5
    strand([(-24.7,1.6*cos(a),4.2+1.6*sin(a)),(-24.9,L*cos(a),4.2+L*sin(a))],.15,gold,6,1,.25)
ring((-24.9,0,4.2),X,.95,.6,.25,fire,14); disk((-24.85,0,4.2),X,.62,.2,rubber,12,0)
block(-23.2,0,7.0,1.1,.5,1.1,black,.08,iron); orb((-23.2,0,7.65),(.22,.22,.22),gold,8,4)
disk((-23.2,0,7.35),Y,.2,.62,hot,8,0)
block(8.2,0,8.0,1.4,1.9,.7,black,.1,iron); block(8.2,0,8.4,.4,.5,.2,hot,.02)
for s in (-1,1): disk((8.2,1.0*s,8.0),Y,.2,.1,gold,6,.02)
ring((2.4,0,-3.3),Y,2.7,2.05,.9,steel,22,.06,iron)                                      # round trigger guard
ring((2.4,0,-3.3),Y,2.75,2.6,.95,gold,22)
plate([(1.4,-1.3),(3.2,-1.5),(2.6,-3.8),(1.5,-4.6),(2.0,-3.2)],0,1.0,gold,.1,bright)
for j in range(4): block(2.6-.25*j,0,-2.2-.55*j,.12,1.05,.3,black,0,-60)
grip = [(6.4,-1.2),(10.6,-.3),(12.7,-3.6),(13.9,-9.5),(12.9,-13.2),(9.2,-14),(7.2,-11.5),(6.8,-6)]
plate(grip,0,2.8,steel,.4,iron)
plate([(8.4,-13),(13.2,-12.5),(13.6,-14.2),(9,-14.8)],0,3.2,black,.25,iron)
for s in (-1,1): screw(11,1.65,-13.7,s,.18)
ring((11.2,0,-15.4),Y,.8,.48,.35,gold,14)
for s in (-1,1):
    ivory = [(7.4,-2.2),(10.3,-1.7),(12.1,-4.6),(13,-9.6),(12.1,-12.3),(9.4,-12.8),(8,-10.6),(7.6,-6)]
    panel(ivory,1.55,.5,red,s,gold,.2,gold,t=.09,d=.42)
    disk((10.3,1.86*s,-7.2),Y,1.25,.22,gold,20,.05,bright); ring((10.3,1.98*s,-7.2),Y,.95,.7,.1,iron,20)
    disk((10.3,2.0*s,-7.2),Y,.45,.12,fire,12,0)
    for j in range(8):
        a = tau*j/8; stripe(10.3+1.55*cos(a),1.84*s,-7.2+1.55*sin(a),.5,.09,degrees(a),gold)
    for i in range(4):                                                                 # checkering
        for j in range(4): block(8.9+i*.75+j*.18,1.82*s,-9.4-j*.72,.42,.06,.42,wine,0,tilt=45)
    for j in range(4): stripe(9.2+.6*j,1.82*s,-3.6-.2*j,.12,1.4,-20,wine)
    seam([(6.9,-1.6),(10.4,-.8),(12.3,-3.6)],1.42,s,gold,.08)
part('Cylinder')
disk((.9,0,2.3),X,3.0,6.2,steel,24,.3,iron)
ring((3.4,0,2.3),X,3.05,2.6,.6,gold,24); ring((-1.6,0,2.3),X,3.05,2.7,.25,iron,24)
ring((-2.05,0,2.3),X,2.95,2.4,.3,iron,24,.05,bright); ring((1.2,0,2.3),X,3.04,2.9,.12,gold,24)
for k in range(6):
    a = pi/2 + tau*k/6; b = a + tau/12
    orb((.6,2.95*cos(b),2.3+2.95*sin(b)),(2.0,.55,.55),rubber,10,6)
    orb((3.4,3.0*cos(b),2.3+3.0*sin(b)),(.35,.3,.3),black,8,4)                            # bolt notches
    c = (-2.3,1.85*cos(a),2.3+1.85*sin(a))
    ring(c,X,.82,.55,.2,gold,12); disk(c,X,.56,.18,meat,12,0); disk((-2.35,c[1],c[2]),X,.25,.1,fire,8,0)
disk((-6.4,0,2.3),X,.45,8.2,steel,10,.03,bright); disk((-10.6,0,2.3),X,.8,.9,iron,12,.1,bright)
disk((-2.5,0,2.3),X,.7,.2,gold,12,.03)
plate([(-3.6,1.8),(-2.3,1.8),(-2.3,-.9),(-3.6,-.9)],0,1.3,iron,.1,bright)                 # crane
part('Hammer')
plate([(9,5),(10.6,6.6),(12.4,7.8),(13.6,7.7),(13.4,6.9),(11.9,5.6),(10.5,3.6)],0,1.2,black,.14,iron)
for j in range(4): block(12.2+.38*j,0,7.78-.05*j,.15,1.3,.3,gold,.02)
for s in (-1,1): disk((10.6,.62*s,4.6),Y,.35,.08,gold,8,.02)
exec(compile(open(KIT/"kit_finish.py").read(), "kit_finish.py", "exec"))
