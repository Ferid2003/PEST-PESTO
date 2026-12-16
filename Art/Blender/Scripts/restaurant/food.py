"""Standalone portions for the house ceramics. All garnishes belong to the food."""
from math import sin,cos,pi,tau,sqrt
from random import Random
from model import Model


def basil(m,p,angle,size=1,tilt=.27):
    with m.at(p,(0,-tilt,angle),(size,)*3):
        rows = [[(0,0,0)]]
        for x,w,z in [(6,6,2),(14,8,2.5),(21,6,1.3),(25,3,0)]:
            rows.append([(x,-w,z),(x,-.55,z+2),(x,.55,z+2),(x,w,z),(x,0,z+.55)])
        rows.append([(30,0,-2)])
        m.shell('Basil',rows,'leaf')
        m.oval('Vein','tip',(12,0,4.14), (9,.43,.65),(0,-.03,0),6,3)


def mint(m,p,angle=0):
    with m.at(p,(0,0,angle)):
        for a,s,t in [(0,.86,.46),(1.58,.73,.6),(-1.26,.66,.28)]:
            basil(m,(0,0,0),a,s,t)


def tiramisu():
    m = Model()
    def block(a,r,z,k):
        # A soft square contour with small wobbles along the mascarpone layers.
        return r/((abs(cos(a))**7+abs(sin(a))**7)**(1/7)), z+min(1,z/5)*(.55*sin(a*5+k*.4)+.44*sin(3*a+k))
    m.turn('Coffee and mascarpone',[(0,0),(.93,0),(1,2),(1,10),(.98,12),(1.01,13),(1.015,21),
                               (.99,23),(.998,24),(1,33),(.99,35),(1,36),(1,41),(.97,43),(0,43)],
           ['coffee','coffee','cake','coffee','creamfood','creamfood','creamfood',
            'coffee','cake','coffee','creamfood','creamfood','cocoa','cocoa'],24,(52,35),block)
    for i in range(5):
        for j in range(3):
            with m.at(((i-2)*19.65,(j-1)*21,41)):
                m.turn('Dusted cream',[(0,0),(9,0),(10.2,5),(9.1,10),(6.1,13),(0,14.4)],
                       ['creamfood','creamfood','creamfood','cocoa','cocoa'],10,(1,1.08))
    for x,y,z,a in [(-23,-4,56,.48),(-5,9,57,1.2),(9,-8,56,-.52)]:
        with m.at((x,y,z),(0,0,a)):
            for s in (-1,1):
                m.oval('Espresso beans','choc',(s*2.35,0,0),(2.32,7.2,2.9),(0,s*.14,s*.04),8,4)
    mint(m,(16,6,54),.64)
    return m


def tart():
    m = Model()
    def flutes(a,r,z,k):
        return r+(1.54*cos(24*a) if k<6 else 0),z
    m.turn('Butter shell and lemon curd',[(0,0),(46,0),(50,3),(55,20),(54,22),(49,22),(47,20),
                                          (42,20.7),(0,21)],
           ['crust','crust','toast','toast','crumb','toast','curd','curd'],72,form=flutes)
    for i in range(7):
        a = i*tau/7+.24
        with m.at((36*cos(a),36*sin(a),19.9),(0,0,a)):
            m.turn('Meringue',[(0,0),(9,1),(11,4),(9,9),(5.5,13),(2.4,16),(0,18)],
                   ['frost','frost','frost','creamfood','creamfood','toast'],12,
                   form=lambda a,r,z,k:(r*(1+.18*cos(a*6)),z+.6*sin(3*a)))
    with m.at((-4,-5,24),(.08,.14,-.3)):
        m.turn('Candied lemon',[(0,-2),(18,-2),(19,0),(18.8,2),(16.5,2.4),(0,2.4)],
               ['zest','zest','zest','creamfood','lemon'],24)
        for i in range(9):
            with m.at((0,0,2.45),(0,0,i*tau/9)):
                m.oval('Pith','creamfood',(8,0,0),(8.6,.68,.38),n=6,bands=3)
    mint(m,(6,5,23),.69)
    for x,y,z in [(-9,12,29),(-19,4,30),(1,4,31)]:
        m.oval('Redcurrants','berry',(x,y,z),(6,6,6),n=8,bands=4)
    return m


def bruschetta():
    m = Model()
    rng = Random(122)
    for side in [-1,1]:
        with m.at((side*57,side*3,0),(0,0,-.87+side*.06)):
            def loaf(a,r,z,k):
                return r*(1+.04*sin(a*3+side)+.025*cos(6*a)), z+min(1,z/4)*sin(a*5)
            m.turn('Toasted ciabatta',[(0,0),(.86,0),(.97,3),(1,15),(.96,18),(.86,19),(0,19)],
                   ['toast','crust','crust','toast','crumb','crumb'],18,(58,34),loaf)
            for i in range(13):
                a = tau*i/13+.08
                x,y = 40*cos(a),20*sin(a)
                m.oval('Olive oil','oil',(x,y,19),(rng.uniform(3,8),2.6,.7),(0,0,a),6,2)
            for i in range(15):
                a = i*2.4
                d = sqrt(i/15)
                x,y = 43*d*cos(a),23*d*sin(a)
                with m.at((x,y,18+rng.uniform(-.7,1)),(rng.uniform(-.2,.2),rng.uniform(-.18,.18),a)):
                    h = rng.uniform(10,18)+4*(1-d)
                    m.shaft('Diced tomato',[(-7,0,0,h*.5),(-6,13,h*.87,h*.5),(4,16,h,h*.5),
                                          (7,14,.88*h,h*.49),(8,0,0,.49*h)],
                            ['pulp','red' if i%3 else 'pulp','red','pulp'],6,.45)
                    if i%3==0:
                        m.oval('Seeds','seed',(2,1,h),(1.4,2.4,.74),n=5,bands=2)
            for i in range(6):
                a = tau*i/6
                m.oval('Pesto','herb',(38*cos(a),19*sin(a),30),(6,2.5,2.7),(0,.3,a+.66),6,3)
            mint(m,(0,0,33),side*1.6)
            basil(m,(-24,-5,30),3,.62,.48)
    return m


def risotto():
    m = Model()
    rng = Random(66)
    def mound(a,r,z,k):
        return r*(1+.018*cos(7*a)+.023*sin(5*a)),z+min(z,1)*(.67*cos(9*a+k)+.92*sin(4*a))
    m.turn('Arborio',[(0,0),(53,0),(65,8),(75,17),(76,24),(69,29),(47,35),(26,38),(0,39)],
           'rice',30,form=mound)
    for i in range(98):
        a = i*2.4
        d = sqrt((i+.5)/98)*74
        z = 39-.00215*d*d-max(d-65,0)*.24
        m.oval('Rice grains','grain' if i%5 else 'stem',(d*cos(a),d*sin(a),z),
               (rng.uniform(3.2,5.1),2.35,1.93),(0,.23,a+rng.uniform(-2,2)),5,2)
    for x,y,z,a,s in [(-35,-14,34,-1.1,.95),(8,35,34,2,1),(32,-19,34,.5,1.13),(-37,25,32,1.1,.76)]:
        with m.at((x,y,z),(.23,0,a),(s,)*3):
            # A mushroom slice with a broad cap and a pale cut face.
            m.shaft('Porcini stems',[(-17,0,0,3),(-16,11,7,3),(-13,10,8,3),(4,9,7,3),(6,0,0,3)],'stem',8)
            m.shaft('Porcini caps',[(-3,0,0,3),(-2,29,6,3),(1,33,8,3),(7,32,9,3),
                                     (14,22,8,3),(17,11,7,3),(18,0,0,3)],
                    ['gill','gill','porcini','porcini','porcini','porcini'],10)
            m.oval('Sliced faces','stem',(0,7,7.15),(12,7,1.26),n=8,bands=3)
    for i in range(14):
        a,d = i*2.4,rng.uniform(13,66)
        z = 39-.00215*d*d
        m.oval('Parsley','herb',(d*cos(a),d*sin(a),z+.9),(3.3,1.7,1.36),(0,.2,a+1),5,2)
    mint(m,(0,0,38),-.21)
    return m


def omelette():
    m = Model()
    rng = Random(485)
    # Folded omelette with scalloped edges and a narrow melted-cheese seam.
    def fold(a,r,z,k):
        return r*(1+.023*cos(7*a)+.017*sin(11*a+.6*k)), z+min(1,z*.2)*(.73*sin(5*a)+.57*cos(9*a+k))
    with m.at((0,8,0),(0,0,.39)):
        m.turn('Folded egg',[(0,0),(.86,0),(.97,4),(1,9),(.96,12),(.91,13),(.97,14),
                            (.99,17),(.97,21),(.8,29),(.51,34),(0,36)],
               ['egg','baked','egg','egg','cheese','cheese','baked','egg','egg','egg','egg'],
               32,(84,44),fold)
        for i in range(26):
            a,d = 2.4*i,rng.uniform(.15,.83)
            z = 36-8*d**2-6*d**4
            m.oval('Browning','baked',(82*d*cos(a),43*d*sin(a),z-.8),
                   (rng.uniform(3,9),rng.uniform(2,5),1.6),(0,.28,a),7,3)
        for i in range(19):
            x,y = rng.uniform(-57,57),rng.uniform(-18,18)
            d = (x/84)**2+(y/44)**2
            m.oval('Chives','herb' if i%2 else 'leaf',(x,y,36.5-8*d-6*d*d),
                   (4.6,1.35,1.35),(0,.15,rng.uniform(0,pi)),6,3)
    for i,(x,y) in enumerate([(6,-60),(36,-51),(60,-34)]):
        with m.at((x,y,.8),(.21,-.09,i*2)):
            m.turn('Cherry tomatoes',[(0,0),(7,1),(13,6),(15,13),(14,15),(12,15.2),(0,15)],
                   ['red']*4+['pulp','pulp'],14)
            for j in range(5):
                a = tau*j/5
                m.oval('Seeds','seed',(7*cos(a),7*sin(a),15.2),(2.3,1.33,.6),(0,0,a),6,2)
    mint(m,(-10,-52,.5),-2.59)
    return m


MENU = [('Bruschetta',bruschetta,'OvalPlatter'),('Mushroom Risotto',risotto,'PastaBowl'),
        ('Herb Omelette',omelette,'DinnerPlate'),('Tiramisu',tiramisu,'SidePlate'),
        ('Lemon Tart',tart,'SidePlate')]
