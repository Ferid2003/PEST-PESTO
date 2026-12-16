"""Place settings and kitchen tools. Heads point along +Y at rest."""
from math import sin
from model import Model

SETS = ['Osteria','Limone','Festa']
PIECES = ['Fork','Knife','Spoon','Teaspoon']
TOOLS = ['CookingSpoon','Spatula','Ladle']


def handle(m,style):
    if style=='Osteria':
        p = [(-97,0,0,4.7),(-96,12,6,4.7),(-93,17,9.4,4.7),(-85,18,9.6,4.9),
             (-54,15.2,9.4,5.6),(-16,14,9,7),(-4,15,9.5,7.8),(-2,14,9,8),(-1,0,0,8)]
        m.shaft('Olivewood',p,'wood',12,.52)
        for y,z in [(-83,9.57),(-44,10.45),(-12,11.86)]:
            m.oval('Brass pins','gold',(0,y,z),(1.72,1.72,.54),n=8,bands=3)
        m.shaft('Bolster',[(-4,0,0,8),(-3,15.6,10,8),(2,15.6,10,8),(5,11,6,8.5),(6,0,0,8.6)],'steel')
    elif style=='Limone':
        p = [(-98,0,0,6),(-97,9,7,6),(-94,17,11,6),(-89,20,12,6),(-85,20,12,6),
             (-83,19.5,12,6),(-77,18,11.7,6),(-51,14,9.6,6),(-21,11.5,8,7.4),
             (-13,13,9,7.7),(-10,14,10,8),(-8,14,10,8),(-6,13,9,8),(-3,14,10,8),
             (1,14,10,8),(4,9,5,8.5),(5,0,0,8.5)]
        m.shaft('Glazed handle',p,['gold','gold','ivory','ivory','gold','green','green','green','green',
                                   'green','gold','ivory','gold','gold','gold','gold'],10,.92)
        m.oval('Lemon inlay','gold',(0,-73,11.51),(2.65,4.2,.65),n=8,bands=3)
        for s in (-1,1):
            m.oval('Leaves','sage',(s*1.7,-67.6,11.2),(1.05,2.4,.53),(0,0,-s*.55),n=8,bands=3)
    else:
        p = [(-100,0,0,2.4),(-99,9,4,2.4),(-95,18,4.8,2.4),(-90,21,5,2.5),(-83,21,5,2.5),
             (-69,16,4.8,3),(-46,10,4,4.8),(-25,7.2,4,6.4),(-15,8,4,7.3),
             (-10,10,5,7.7),(-7,10,5,8),(-4,8,4.6,8),(3,7,4.5,8.5),(4,0,0,8.5)]
        m.shaft('Forged brass',p,['gold']*9+['walnut']+['gold']*3,12,.68)
        for s in (-1,0,1):
            m.oval('Fluted end','gold',(s*4,-83,4.88),(1.25,10,.78),(0,0,s*.14),n=8,bands=3)


def spoon(m,metal,wood=False):
    # Doubled section around the rim, concave inside and convex below.
    depth = 11 if wood else 8.8
    profile = [(0,0),(.38,.09*depth),(.71,.34*depth),(.93,.73*depth),(1,depth),
               (.988,depth+1),(.95 if not wood else .86,depth+1.3),(.77,depth*.69+1),
               (.5,depth*.33+1),(0,3.8 if wood else 1.65)]
    with m.at((0,66,0),(.035,0,0)):
        m.turn('Spoon bowl',profile,metal,24,(20,31),lambda a,r,z,k:(r*(1-.12*sin(a)),z))
    m.shaft('Neck',[(-2,0,0,8),(-1,10,4.6,8),(10,7,4.2,9),(24,6,3.7,10),
                    (31,7,3,10),(36,11,2.6,9.2),(40,12,2,7.1),(42,0,0,7)],metal,10)


def fork(m,metal):
    m.shaft('Shoulder',[(-2,0,0,8),(-1,10,4.4,8),(20,6.5,3.6,10),(32,7.6,3.4,10.5),
                        (42,15,3.2,8.5),(50,22,3,6.2),(55,23,2.9,5),(56,22,2.6,5),(56.4,0,0,5)],metal,10)
    for i in [-1.5,-.5,.5,1.5]:
        p = [(52,0,0,5.7,i*5.7),(54,5.4,2.85,5.2,i*5.7),(57,4.2,2.5,4.8,i*5.94),
             (64,3.55,2.22,4.1,i*6),(77,3,1.9,4.3,i*6),(89,2.4,1.45,5.7,i*5.85),
             (96,1.35,1.1,7.5,i*5.67),(97,0,0,7.9,i*5.67)]
        m.shaft('Tines',p,metal,8,.52)


def knife(m,metal):
    p = [(-2,0,0,8),(-1,10,5,8),(8,11,4.5,8),(12,12,3,7.9),
         (14,19,2.7,7.8,-3.3),(19,20,2.6,7.6,-3.7),(62,19,2.4,6,-3.4),
         (94,17.5,2,4,-3.3),(108,15,1.8,2.3,-3),(115,11,1.7,1.2,-2.2),
         (118,6,1.5,1,-1.7),(119,0,0,1,-1.5)]
    m.shaft('Round tipped table knife',p,metal,16,.39)


def cutlery(style,piece):
    m = Model()
    scale = .716 if piece=='Teaspoon' else 1
    with m.at((0,-10 if piece=='Knife' else 0,0),scale=(scale,)*3):
        handle(m,style)
        metal = 'gold' if style=='Festa' else 'steel'
        {'Spoon':spoon,'Teaspoon':spoon,'Fork':fork,'Knife':knife}[piece](m,metal)
    m.floor()
    return m


def kitchen(key):
    m = Model()
    if key=='Ladle':
        with m.at((0,102,0)):
            m.turn('Copper ladle',[(0,0),(13,1.7),(25,7.4),(34,16),(39,27),(40,36),(41,38),
                                  (40,39),(38,39),(37,28),(32,17),(24,9.3),(12,3.8),(0,2.2)],
                   ['copper']*6+['gold']*2+['steel']*5,26)
        m.shaft('Stem',[(-47,0,0,26),(-43,14,6,26),(14,10,5,41),(46,10,4,44),
                        (57,12,4,42),(63,17,5,37),(65,16,4,29),(66,0,0,27)],'copper')
        m.shaft('Grip',[(-157,0,0,9),(-155,16,13,9),(-150,20,18,9),(-138,20,18,9),
                        (-124,19,17,9),(-72,15,14,18),(-47,17,16,25),(-44,18,17,25.6),
                        (-36,18,17,27.5),(-33,0,0,28)],['gold','walnut','walnut','walnut','walnut','walnut','gold','gold','gold'])
    else:
        spoonhead = key=='CookingSpoon'
        end = 66 if spoonhead else 54
        m.shaft('Dipped handle',[(-155,0,0,9),(-154,12,12,9),(-150,18,18,9),(-138,18,18,9),
                (-82,16,16,9),(-80,16,16,9),(-75,16,16,9),(-71,16,16,9),(-68,16,16,9),
                (5,12,12,8),(end,14,12,9),(end+7,0,0,9)],
                ['green']*4+['ivory','green','ivory','green','wood','wood','wood'],12,.91)
        if spoonhead:
            with m.at((0,109,0)):
                m.turn('Carved bowl',[(0,0),(.46,2),(.8,6),(1,14),(.97,16),(.87,16.3),(.7,11),(.4,7),(0,6)],
                       'wood',28,(29,46),lambda a,r,z,k:(r*(1+.10*sin(a)),z))
            m.shaft('Transition',[(55,0,0,9),(57,13,11,9),(69,22,10,9),(80,22,6,7),(82,0,0,6)],'wood')
        else:
            m.shaft('Paddle',[(46,0,0,9),(49,13,12,9),(65,21,12,9),(84,47,10,8),
                     (94,54,9,7),(143,62,4,2.6),(151,61,3,1.5),(154,55,2,1.4),(155,0,0,1.4)],'wood',16,.42)
    m.floor()
    return m
