"""HERON 05 — coil railgun marksman rifle. Theme: arctic night — dusty bone-grey armour, graphite, copper coils, electric blue arcs.
Parts: Receiver, Rails, Scope, Battery (magazine), Charger (side handle), Bipod, Stock."""
from pathlib import Path
KIT = Path(__file__).resolve().parents[2]/"Kit"
exec(compile(open(KIT/"kit_base.py").read(), "kit_base.py", "exec"))
exec(compile(open(KIT/"kit_parts.py").read(), "kit_parts.py", "exec"))
OUTDIR = Path(__file__).resolve().parents[1]
NAME, NUMBER = 'Heron', '05'
THEME = dict(tiles={black:(13,14,17), steel:(36,39,46), iron:(66,71,80), bright:(112,118,128), red:(132,134,130), wine:(40,44,52),
                    gold:(120,124,132), hide:(58,62,68), bone:(170,170,164), meat:(24,40,82), copper:(150,80,36)},
             glow=[(.1,.38,1),(.55,.82,1),(.03,.12,.55),(.28,.66,1)], ink=(0x5C,0xA8,0xF0), wear=1.1, power=.9)
part('Receiver')
plate([(-20,-5),(-20,8.6),(-16,10),(12,10),(15,7.6),(15,-4),(8,-6),(-2,-5),(-7,-7),(-20,-7)],0,7.2,black,.45,iron)
for i in range(12): block(-14+i*2.1,0,10.35,1.1,3.0,.6,iron,.06,bright)                # top rail
vgrip(tint=hide)
for s in (-1,1):
    panel([(-19.4,9),(-15,9.6),(11,9.6),(13.8,7),(11,1.2),(-19,1.2)],3.7,.8,red,s,black,.32,iron,
          screws_at=[(-18.4,8.4),(10.6,8.8),(-18.4,2),(10.4,2)])
    panel([(-14,8),(-4,8),(-3,3),(-14,3)],4.15,.25,wine,s,iron,.1,iron,t=.08,d=.25)
    grille(-12.6,5.5,4.2,s,5,1.9,.9,3.6,rubber,fire)
    serial(5.4,4.15,5.6,5,4,s)
    stripe(4,4.15*s,2.1,13,.26,0,hot)
    seam([(-1,8.8),(-1,1.6)],4.13,s,rubber,.1); seam([(8,9.2),(8,1.6)],4.13,s,rubber,.1)
    block(1.6,4.2*s,6.6,4,.14,1.2,bars,0,decal=True)
    for x,z in [(-19,8.2),(12.6,8),(-19,-5.6),(13.6,-2.4)]: stud(x,4*s,z,.38,gold)
    disk((-6,3.9*s,-1.8),X,.9,11,meat,12,.05); disk((-6,3.9*s,-1.8),X,.6,11.2,fire,10,0)
    for x in (-11,-6,-1): ring((x,3.9*s,-1.8),X,1.0,.85,.4,iron,12)
    panel([(-19.6,-.4),(14,-.4),(14.5,-3.6),(8,-5.6),(-19.6,-5.6)],3.85,.55,steel,s,rubber,.16,iron,t=.08)
    cable([(-19.4,3.6*s,4),(-21.5,3.2*s,5.6),(-24,2.0*s,7.6),(-26,1.6*s,8.3)],.32,rubber,(1,))
    cable([(-19.4,3.6*s,2.2),(-21.5,3.2*s,.8),(-24,2.0*s,-.4),(-26,1.6*s,-.3)],.32,rubber,(1,))
part('Rails')
for z in (0,8): block(-45,0,z,50,2.4,1.7,steel,.25,iron)
for s in (-1,1):
    for z in (0,8):
        P([(-70,z-.6),(-20,z-.6),(-20,z+.6),(-68,z+.6)],1.4,.4,red,.12,iron,s)
        for i in range(10): screw(-67+i*5,1.62,z,s,.15)
        stripe(-45,1.62*s,z-.45,48,.08,0,rubber)
    seam([(-69,4),(-21,4)],1.2,s,rubber,.06)
for z,d in ((0,-1),(8,1)): plate([(-70,z-.85),(-75,z+d*.2),(-70,z+.85)],0,2.0,iron,.15,bright)
for i in range(9):
    x = -64 + i*5
    ring((x,0,4),X,5.0,4.2,1.1,copper,24,.06,gold); ring((x,0,4),X,5.25,4.95,1.4,black,24)
    for j in range(6): ring((x+(j-2.5)*.18,0,4),X,5.04,4.96,.06,iron,24)               # winding lines
    for a in (pi/4,3*pi/4,5*pi/4,7*pi/4): orb((x,5.3*cos(a),4+5.3*sin(a)),(.5,.3,.3),iron,8,4)
    strand([(x+2.5,0,1),(x+3.1,.4,2.6),(x+2.0,-.4,4),(x+3.1,.4,5.4),(x+2.5,0,7.1)],.12,fire,5,2)
block(-22,0,4,3,.9,.9,hot,.05)
disk((-71,0,4),X,.9,.2,hot,10,0); ring((-70.6,0,4),X,1.6,1.1,.3,fire,14)
part('Scope')
plate([(-10,12),(-10,16),(-6.4,17.8),(8,17.8),(10.4,16),(10.4,12)],0,4.4,black,.4,iron)
disk((-10.3,0,14.6),X,1.9,.6,iron,20,.08,bright); disk((-10.55,0,14.6),X,1.55,.12,ice,20,0)
ring((-10.7,0,14.6),X,2.05,1.7,.4,steel,20); ring((-10.9,0,14.6),X,1.3,1.1,.1,hot,20)
block(11,0,14.8,1.8,3.2,3.2,rubber,.4,black); disk((11.95,0,14.8),X,1.1,.1,meat,16,0)
for s in (-1,1):
    panel([(-7,13),(6,13),(7,16.6),(-6,16.6)],2.3,.3,red,s,black,.1,iron,t=.07,d=.22)
    for j in range(3): stripe(-4+j*3.2,2.48*s,15,2,.18,0,fire)
    disk((1,2.6*s,14.6),Y,.9,.9,steel,12,.1,iron); ring((1,3.1*s,14.6),Y,.95,.6,.15,copper,12)
for x in (-6,6): block(x,0,11,2.6,3.6,2.2,steel,.2,iron); block(x,0,11,2.8,3.8,.4,iron,.05)
part('Battery')
block(-15,0,-10.2,8.4,4.6,7.6,red,.4,iron)
block(-15,0,-6.8,8.8,5.0,1.0,black,.2,iron); block(-15,0,-14.2,8.8,5.0,1.0,black,.2,iron)
for s in (-1,1):
    block(-15,2.32*s,-10.2,5.4,.12,3.8,meat,0)
    for j in range(4): block(-17.2+j*1.45,2.36*s,-10.2,.9,.1,3.2,fire,0)
    for x in (-18.6,-11.4): screw(x,2.3,-8.2,s,.16); screw(x,2.3,-12.2,s,.16)
for x in (-17,-13): disk((x,0,-14.8),Z,.45,.4,copper,8,.03)
part('Charger')
block(6,-4.2,4.6,3.2,1.2,1.6,iron,.2,bright); disk((6,-5.4,4.6),Y,.9,1.4,copper,10,.1)
disk((6,-6.15,4.6),Y,.55,.1,fire,10,0)
part('Bipod')
for s in (-1,1):
    block(-50,1.4*s,-1.6,18,.7,1.0,steel,.15,iron)
    for x in (-56,-50,-44): disk((x,1.8*s,-1.6),Y,.25,.1,iron,6,.02)
    plate([(-59,-1),(-60.6,-2.6),(-57.6,-2.2)],1.4*s,.9,rubber,.1)
disk((-41,0,-1.4),Y,1.0,3.2,iron,12,.1,bright)
part('Stock')
plate([(15,7),(22,9),(42,9),(44.6,6),(44.6,-11),(41,-12.4),(36,-8),(28,-3.6),(18,-3.6),(15,-1)],0,5.8,steel,.4,iron)
plate([(22,9),(38,9),(38,11),(24,10.8)],0,4.4,red,.3,iron)
for x in (26,34): disk((x,0,11.05),Z,.3,.1,iron,8,.02)
for i in range(7): block(44.5+.1*i,0,4.4-2.1*i,1.3,6.2,1.25,rubber,.21,steel,5)
for s in (-1,1):
    panel([(17,6),(23,8),(39,8),(42,3),(35,-2.6),(22,-2.6),(16.6,-.2)],3.15,.7,red,s,black,.3,iron,
          screws_at=[(18.4,5.2),(38.4,7),(23,-1.8)])
    for j in range(3): inset(27+j*2.6,3.5*s,2.4,1.4,4,-24,black)
    stripe(41.6,3.5*s,-4,.3,5,5,fire)
    grille(36.4,-8.6,2.95,s,3,1.3,.6,2.4,black)
    for x,z in [(42,5),(42.6,-9.6)]: stud(x,3.1*s,z,.38,gold)
exec(compile(open(KIT/"kit_finish.py").read(), "kit_finish.py", "exec"))
