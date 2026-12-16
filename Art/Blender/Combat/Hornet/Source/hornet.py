"""HORNET 04 — side-fed SMG: horizontal magazine on the left, perforated shroud, venom canister.
Theme: industrial hazard — grimy mustard/black chevrons, oiled gunmetal, toxic green glow.
Parts: Receiver, Mag, Bolt, Stock."""
from pathlib import Path
KIT = Path(__file__).resolve().parents[2]/"Kit"
exec(compile(open(KIT/"kit_base.py").read(), "kit_base.py", "exec"))
exec(compile(open(KIT/"kit_parts.py").read(), "kit_parts.py", "exec"))
OUTDIR = Path(__file__).resolve().parents[1]
NAME, NUMBER = 'Hornet', '04'
THEME = dict(tiles={black:(14,15,14), steel:(34,36,34), iron:(62,64,58), bright:(104,104,96), red:(140,102,18), wine:(30,29,22),
                    gold:(112,94,54), hide:(44,42,32), bone:(160,152,132), meat:(40,64,18), copper:(90,78,46)},
             glow=[(.3,1,.05),(.66,1,.28),(.1,.45,.02),(.46,1,.18)], ink=(0xC8,0x9A,0x1E), wear=1.3, power=.8)
part('Receiver')
plate([(-20,-1.5),(-20,7.6),(10,7.6),(14,5.5),(14,-4),(8,-6),(-2,-5),(-7,-5.5),(-20,-4)],0,6.6,black,.4,iron)
plate([(-19.4,5.2),(-19.4,8.6),(7,8.6),(10.4,6.6),(9.6,5.2)],0,7.0,steel,.3,iron)
for i in range(12): block(-17+i*2,0,9.0,1.1,3.2,.6,iron,.06,bright)                   # rail
for x in (-18.6,6.4): disk((x,0,9.3),Z,.3,.2,iron,8,.02)
vgrip(tint=hide)
for s in (-1,1):
    hz = [(-18.6,.4),(3.6,.4),(5.2,4.8),(-18.6,4.8)]
    P(hz,3.35,.5,red,.12,iron,s)                                                      # hazard panel
    for j in range(9): stripe(-17.2+j*2.4,3.62*s,2.6,.85,5.2,35,black)
    q = shrink(hz,.0); seam(q+[q[0]],3.63,s,iron,.18)
    for x,z in [(-18,1),(-18,4.2),(4.4,1),(4.4,4.2)]: screw(x,3.64,z,s,.17)
    panel([(-18.6,5.4),(8,5.4),(9.4,6.8),(-18.6,7.8)],3.55,.3,wine,s,iron,.08,iron,t=.07,d=.2)
    serial(7.4,3.4,1.8,4.4,3.8,s)
    for x,z in [(-19,6.6),(9.4,6),(-19,-3),(12.6,-2)]: stud(x,3.4*s,z,.36,gold)
    grille(-6,-2.8,3.4,s,5,1.5,.7,2.2,rubber,coal)
    stripe(-3,3.62*s,5.1,14,.22,0,fire)
    panel([(-19.6,-.6),(-8,-.6),(-8,-3.6),(-19.6,-3.6)],3.35,.4,steel,s,rubber,.1,iron,screws_at=[(-19,-1.2),(-8.6,-3)],t=.07)
    block(11.6,3.45*s,2.8,2.2,.14,2.2,bars,0,decal=True)
block(1.6,3.45,6.2,5.4,.4,1.8,rubber,.1,iron); block(1.6,3.62,6.2,4.4,.1,1.1,black,0)   # ejection port (right)
disk((1.2,3.5,6.2),X,.45,2.4,gold,10,.03)
disk((6.6,3.5,-1.5),Y,.55,.4,iron,10,.04); block(6.6,3.8,-1.1,.3,.2,1.2,gold,0,30)      # selector
block(-10.5,-4.5,3.6,7.4,2.8,5.6,steel,.3,iron)                                        # side mag well (left)
block(-10.5,-5.95,3.6,6.2,.2,4.0,rubber,.05)
for x in (-14.3,-6.7):
    for z in (1.2,6): disk((x,-5.95,z),Y,.18,.14,iron,8,.03)
disk((-28,0,4),X,2.4,16,steel,16,.15,iron)                                              # perforated shroud
for x in (-35.8,-20.4): ring((x,0,4),X,2.6,2.0,.9,iron,16,.08,bright)
for x in (-31,-25): ring((x,0,4),X,2.5,2.3,.3,black,16)
for i in range(6):
    x = -33.6 + i*2.2
    for s in (-1,1):
        for dz in (-.95,.95): disk((x,2.25*s,4+dz),Y,.48,.35,rubber,8,0)
        disk((x+1.1,2.36*s,4),Y,.22,.2,fire,6,0)
    disk((x,0,6.3),Z,.48,.35,rubber,8,0)
block(-34.6,0,6.9,.8,.5,1.4,black,.08,iron); disk((-34.6,0,7.4),Y,.18,.6,hot,8,0)       # front post
for j in range(4):                                                                     # flash cage prongs
    a = pi/4 + tau*j/4
    strand([(-36.5,1.6*cos(a),4+1.6*sin(a)),(-39,1.9*cos(a),4+1.9*sin(a)),(-41,1.3*cos(a),4+1.3*sin(a))],.35,steel,6,3,.5)
ring((-37,0,4),X,1.3,.8,.3,fire,14); disk((-36.9,0,4),X,.8,.2,rubber,12,0)
disk((-27,0,-.2),X,1.25,10,bone,14,.05)                                                 # venom canister
disk((-27,0,-.2),X,1.05,9.2,fire,14,0)
for x in (-32.4,-21.6): disk((x,0,-.2),X,1.5,1.0,iron,14,.08,bright)
for x in (-30,-27,-24): ring((x,0,-.2),X,1.4,1.2,.3,black,14)
for a in (0,pi/2,pi,3*pi/2): strand([(-31.8,1.45*cos(a),-.2+1.45*sin(a)),(-22.2,1.45*cos(a),-.2+1.45*sin(a))],.12,iron,5,1)
cable([(-21,0,-.2),(-19.4,1.2,-1.4),(-17.6,2.4,-.6),(-15,3.5,1)],.36,rubber,(1,2))
cable([(-21,.6,.6),(-20,2.2,2.2),(-19.6,3.3,3)],.25,copper,(1,))
plate([(-20,-4),(-15,-4),(-15.8,-11),(-19.4,-11)],0,3.6,steel,.3,iron)                 # foregrip
for i in range(5): block(-17.6,0,-5.6-i*1.2,4.4,3.9,.55,rubber,.15,black,-5)
block(-17.6,0,-11.3,4.6,4.0,.6,iron,.15,bright)
plate([(-8,8.8),(-4,8.8),(-4.4,10.4),(-7.6,10.4)],0,1.4,black,.15,iron)                # ring sight
ring((-6,0,11.6),X,1.9,1.5,.5,black,16,.05,iron); ring((-6,0,11.6),X,1.55,1.45,.55,fire,16)
disk((-6,0,11.6),X,.22,.2,hot,8,0)
for s in (-1,1): ring((12.6,2.0*s,-1),Y,.7,.42,.4,iron,10)                              # sling loops
part('Mag')
block(-10.5,-13,3.6,4.4,14,2.6,red,.3,iron)
for j in range(5): block(-10.5,-7.8-j*2.4,3.6,4.6,.8,2.8,black,.08)
for j in range(5):
    for s in (-1,1): disk((-10.5+2.24*s,-8.9-j*2.4,3.6),X,.22,.12,fire,6,0)            # witness holes
block(-10.5,-20.4,3.6,5.2,.9,3.4,black,.25,iron)
block(-10.5,-13.2,4.95,1.2,10.4,.12,fire,0)                                             # round counter window
for x in (-12.6,-8.4): disk((x,-20.9,3.6),Y,.4,.2,gold,6,.03)
block(-10.5,-7,3.6,4.3,1,2.5,gold,.08)
part('Bolt')
block(-2,-4.1,5.4,2.4,1.6,1.4,gold,.2,bright); block(-2,-4.95,5.4,1.2,.5,1.6,black,.1)
for j in range(3): block(-2.8+j*.8,-4.92,5.4,.15,.1,1.5,rubber,0)
part('Stock')
for s in (-1,1):
    strand([(14,2.4*s,4),(22,2.6*s,4.6),(33,2.6*s,4.2),(34.4,2.6*s,1),(34.4,2.6*s,-6),(33,2.6*s,-8.4),(22,2.6*s,-4.6),(14,2.4*s,-2.6)],.55,steel,8,3)
    disk((14.4,2.6*s,0),Y,1.4,.8,iron,14,.1,bright); disk((14.4,3.05*s,0),Y,.6,.2,gold,8,.03)
    block(24,2.6*s,.0,.8,.9,9.4,iron,.1,bright)
block(35,0,-2,1.8,6.4,11.6,rubber,.4,black)
for i in range(5): block(35.95,0,2.6-i*2.2,.3,5.4,1.0,black,.05)
block(28,0,4.5,6,4.6,1.2,hide,.3,black)
exec(compile(open(KIT/"kit_finish.py").read(), "kit_finish.py", "exec"))
