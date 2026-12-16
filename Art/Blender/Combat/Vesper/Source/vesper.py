"""VESPER — original fantasy arena prop. Blender 4.3 background generator."""
import bpy, bmesh, sys, os, math, random, json
from pathlib import Path
from mathutils import Vector, Matrix
from math import sin,cos,tau,pi,radians
OUT=Path(__file__).resolve().parents[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.unit_settings.system='METRIC'
bpy.context.preferences.filepaths.save_version=0
rng=random.Random(3017)
V=Vector
X,Y,Z=[V(p) for p in [(1,0,0),(0,1,0),(0,0,1)]]
black,steel,iron,bright,red,wine,gold,bone,rubber,hide,meat,copper,serial,sigil,bars,void=range(16)
fire,hot,coal,ice=range(16,20)
mat=bpy.data.materials.new('M_Vesper_Patina')
mat.use_nodes=True
nodes,links=mat.node_tree.nodes,mat.node_tree.links
bs=nodes.get('Principled BSDF')
def texture(key,y):
    t=nodes.new('ShaderNodeTexImage')
    t.image=bpy.data.images.load(str(OUT/'Textures'/('T_Vesper_'+key+'.png')))
    if key!='BaseColor':t.image.colorspace_settings.name='Non-Color'
    t.location=(-870,y)
    return t.outputs[0]
links.new(texture('BaseColor',370),bs.inputs['Base Color'])
sep=nodes.new('ShaderNodeSeparateColor');sep.location=(-430,5)
links.new(texture('ORM',55),sep.inputs[0])
links.new(sep.outputs[1],bs.inputs['Roughness'])
links.new(sep.outputs[2],bs.inputs['Metallic'])
nm=nodes.new('ShaderNodeNormalMap');nm.location=(-440,-260)
links.new(texture('Normal',-270),nm.inputs['Color'])
links.new(nm.outputs[0],bs.inputs['Normal'])
materials=[mat]
for label,color,power in [('Cinder',(1,.083,.005,1),4.5),('Solar',(1,.32,.035,1),5.4),('Blood',(.85,.007,.002,1),1.85),('Frost',(.16,.88,1,1),4)]:
    m=bpy.data.materials.new('M_Vesper_'+label)
    m.use_nodes=True
    shader=m.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=color
    shader.inputs['Emission Color'].default_value=color
    shader.inputs['Emission Strength'].default_value=power
    m.diffuse_color=color
    materials.append(m)
groups={}
def part(name):
    global group
    group=name
    groups[name]=bmesh.new()

def geom(pts,faces,tile,bevel=0,edge=None,smooth=False,decal=False):
    """Build a closed decorative shell, bake its edge treatment, and project the atlas."""
    bm=bmesh.new()
    vs=[bm.verts.new(p) for p in pts]
    for row in faces:
        f=bm.faces.new([vs[i] for i in row])
        f.material_index=tile
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.normal_update()
    if bevel>0:
        es=[e for e in bm.edges if e.is_manifold and e.calc_face_angle()>.38]
        if es:
            bmesh.ops.bevel(bm,geom=es,offset=bevel,segments=2 if bevel>=.18 else 1,
                  affect='EDGES',clamp_overlap=True,profile=.5,material=tile if edge==None else edge)
    bm.normal_update()
    target=groups[group]
    uv=target.loops.layers.uv.get('Surface') or target.loops.layers.uv.new('Surface')
    mapping={v:target.verts.new(v.co*.01) for v in bm.verts}
    lo,hi=[V([fn(p[i] for p in pts) for i in range(3)]) for fn in (min,max)]
    origin=(lo+hi)/2
    rand=rng.random()*.38-.19,rng.random()*.34-.17
    for f in bm.faces:
        k=f.material_index
        nf=target.faces.new([mapping[v] for v in f.verts])
        nf.material_index=max(k-15,0)
        nf.smooth=smooth or bool(bevel)
        axis=max(range(3),key=lambda j:abs(f.normal[j]))
        a,b=[(1,2),(0,2),(0,1)][axis]
        size=max(hi[a]-lo[a],hi[b]-lo[b],13.)
        for l,vert in zip(nf.loops,f.verts):
            p=vert.co
            if decal and axis==1:
                u=(p.x-lo.x)/(hi.x-lo.x)
                if f.normal.y>0:u=1-u
                w=(p.z-lo.z)/(hi.z-lo.z)
                u,w=u*.99+.005,w*.99+.005
            else:
                u=.5+(p[a]-origin[a])*.82/size+rand[0]*min(1,1-(hi[a]-lo[a])/size)
                w=.5+(p[b]-origin[b])*.82/size+rand[1]*min(1,1-(hi[b]-lo[b])/size)
            idx=k if k<16 else 0
            l[uv].uv=((idx%4+u)/4,(3-idx//4+w)/4)
    bm.free()

def link(n,count,loop=False):
    f=[]
    for i in range(count if loop else count-1):
        for j in range(n):
            jj=(j+1)%n; ii=(i+1)%count
            f.append([i*n+j,i*n+jj,ii*n+jj,ii*n+j])
    if not loop:f.extend([list(range(n)),list(range(n*(count-1),n*count))])
    return f

def plate(poly,y,depth,k,b=.15,e=None,decal=False):
    pts=[(x,y+d*depth/2,z) for d in (-1,1) for x,z in poly]
    geom(pts,link(len(poly),2),k,b,e,decal=decal)
def block(x,y,z,l,w,h,k,b=.14,e=None,tilt=0,decal=False):
    c=cos(radians(tilt));s=sin(radians(tilt))
    plate([(x+c*i-s*j,z+c*j+s*i) for i,j in [(-l/2,-h/2),(l/2,-h/2),(l/2,h/2),(-l/2,h/2)]],y,w,k,b,e,decal)
def basis(axis):
    w=V(axis).normalized()
    u=(Y if abs(w.y)<.8 else X)
    u=(u-w*u.dot(w)).normalized()
    return u,w.cross(u),w
def disk(p,axis,r,d,k,n=12,b=.055,e=None,r2=None):
    u,v,w=basis(axis)
    pts=[V(p)+w*t*d/2+(u*cos(a)+v*sin(a))*(r if t<0 or r2 is None else r2)
         for t in [-1,1] for a in ((j+.5)*tau/n for j in range(n))]
    geom(pts,link(n,2),k,b,e)
def ring(p,axis,r,inner,d,k,n=24,b=0,e=None):
    u,v,w=basis(axis)
    pts=[V(p)+w*t*d/2+(u*cos(a)+v*sin(a))*rad for t,rad in [(-1,r),(1,r),(1,inner),(-1,inner)]
        for a in ((j+.5)*tau/n for j in range(n))]
    geom(pts,link(n,4,True),k,b,e)
def orb(p,scale,k,n=16,bands=10,rough=0):
    pts=[]
    for i in range(1,bands):
        t=pi*i/bands
        for j in range(n):
            a=tau*j/n
            pts.append(V(p)+V((sin(t)*cos(a),sin(t)*sin(a),cos(t)))*V(scale)*(1+rough*sin(a*5+t)*sin(t*3)))
    pts.extend([V(p)+Z*scale[2],V(p)-Z*scale[2]])
    f=link(n,bands-1)[:-2]
    for j in range(n):
        q=(j+1)%n; base=n*(bands-2)
        f.extend([[j,q,len(pts)-2],[base+j,base+q,len(pts)-1]])
    geom(pts,f,k,smooth=True)
def strand(points,r,k,n=7,steps=3,taper=1):
    p=[V(x) for x in points]; path=[]
    for i in range(len(p)-1):
        a,b,c,d=p[max(0,i-1)],p[i],p[i+1],p[min(i+2,len(p)-1)]
        for j in range(steps):
            t=j/steps
            path.append(b+((c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*(b-c)+d-a)*t*t*t)*.5)
    path.append(p[-1]); pts=[]; u=None
    for i,pos in enumerate(path):
        w=(path[min(i+1,len(path)-1)]-path[max(0,i-1)]).normalized()
        if u is None:u=basis(w)[0]
        u=(u-w*u.dot(w)).normalized();v=w.cross(u)
        radius=r*(1+(taper-1)*i/(len(path)-1))
        pts.extend([pos+(u*cos(tau*j/n)+v*sin(tau*j/n))*radius for j in range(n)])
    geom(pts,link(n,len(path)),k,smooth=True)
def stud(x,y,z,r=.36,k=bright):
    s=1 if y>0 else -1
    disk((x,y,z),Y,r*1.35,.115,black,10,0)
    disk((x,y+.082*s,z),Y,r,.15,k,6,.035)
    disk((x,y+.165*s,z),Y,r*.48,.023,rubber,6,0)
def stripe(x,y,z,l,h,a,k):
    block(x,y,z,l,.065,h,k,0,tilt=a)
def inset(x,y,z,l,h,a,k=black):
    s=1 if y>0 else -1
    block(x,y,z,l,.19,h,iron,.06,tilt=a)
    block(x,y+.092*s,z,l-.21,.126,h-.21,k,.04,tilt=a)

part('01  •  Spine')
plate([(-34,3),(-29,7),(-10,7),(-5,9),(10,9),(16,7),(27,6),(26,-1),(15,-5),(8,-6),
       (-1,-5),(-7,-8),(-15,-8),(-18,-5),(-30,-5),(-34,-2)],0,9,black,.53,iron)
plate([(-10,6),(-6,9),(7,9),(14,5),(16,-3),(8,-7),(-6,-8),(-11,-3)],0,11.3,steel,.48,iron)
# The rear silhouette is an open, swept arch with a serrated heel.
part('02  •  Broken arch')
plate([(11,6),(18,8),(31,7.9),(36,6),(43,6),(44,3),(43,1),(36,1),(29,2.4),(17,1),(13,-1)],0,8.2,steel,.42,iron)
plate([(11,-1),(14,-2),(24,-3.6),(32,-6.8),(40,-7),(42,-4),(44,-7),(43,-10),
       (35,-10.4),(29,-9.6),(21,-6),(15,-5)],0,5.6,black,.31,iron)
plate([(32,2),(36,3),(43,3),(43,-7),(39,-9),(35,-7),(37,-2)],0,6.6,steel,.36,iron)
plate([(41,6.5),(44,6.6),(46,4.7),(47,-8.6),(45,-11.2),(41.3,-10.7),(40,-8.6),(41,1)],0,8.3,black,.42,steel)
for i in range(8):
    block(45.75+.13*i,0,4-1.73*i,1.35,8.55,1.15,rubber,.21,steel,5)
plate([(14,7),(18,9.3),(30,9.3),(34,8.4),(39,5.8),(36,4.8),(19,5.7)],0,8.75,red,.29,copper)
for s in [-1,1]:
    def panel(poly,y,w,k,b=.12,e=None):plate(poly,y*s,w,k,b,e)
    panel([(11,6),(16,7.45),(30,7.4),(35,5.1),(32,2.65),(25,1.7),(22,-.4),(16,-1.7),(11,.3)],4.36,1,red,.23,iron)
    panel([(14,5.8),(16,6.5),(27,6.5),(23,1),(16,-.35),(13,1.1)],4.95,.28,wine,.1,copper)
    block(19.2,s*5.15,3.04,7.4,.16,6.32,serial,0,decal=True)
    for i in range(3):
        inset(26.75+1.91*i,4.91*s,4.55,1.16,3.82- i*.53,-31)
    stripe(31.95,4.94*s,5.91,2.73,.27,-26,bone)
    for x,z in [(14.2,3.7),(23.7,5.6),(32.4,4.4)]:stud(x,5*s,z,.26)
    panel([(17,-3),(22,-4),(32,-8),(38,-8),(40,-6),(40,-9),(33,-9.4),(30,-9),(21,-5.7)],2.86,.68,iron,.11,bright)
    strand([(16,s*3,-1),(22,s*3.1,-2),(30,s*2.7,-4.8),(36,s*2.9,-4.7),(39,s*2.6,-2)],.35,copper)
    panel([(36.3,4.9),(40.8,5.4),(40.1,-5.8),(38,-6.9),(37,-6),(38,-2),(34.5,.9)],3.66,1.13,steel,.16,iron)
    for x,z in [(38.84,3.4),(39,-5.2),(42.5,-8.25),(42.7,4.7)]:stud(x,4.26*s,z,.45)
    panel([(41.3,3),(44,3.5),(44.8,-6.7),(41.3,-7.2)],4.19,.4,wine,.12,iron)
    for j in range(4):stripe(43,4.42*s,1.9-j*1.12,2,.49,17,rubber)
    stripe(38,4.5*s,1.2,2,.35,8,fire)

part('03  •  Lower silhouette')
plate([(1,-3),(12,-4),(11,-8),(12.3,-13.7),(16,-20.3),(14.8,-23),(7,-23),(4,-18.3),
       (2.1,-11.2),(.2,-9)],0,5.9,steel,.48,iron)
plate([(5.5,-21),(14.8,-20),(16.4,-21.3),(16,-23.9),(7.5,-24.3)],0,6.6,black,.28,iron)
plate([(-9,-5),(-6.3,-6),(-6.4,-12.1),(-4,-14.55),(4,-13.76),(6,-15.36),(3,-16.25),
       (-4.2,-16.66),(-8.8,-13.35)],0,3.8,steel,.3,iron)
plate([(-2,-5),(2,-5.7),(.1,-8.6),(-2.2,-9.8),(-1.1,-8)],0,2.1,gold,.12,bright)
plate([(-18,-5),(-9,-4),(-7,-8),(-8.2,-11),(-10.2,-17.4),(-17.7,-17.8),(-19,-16.2),(-17,-9)],0,7.9,black,.4,iron)
plate([(-19.1,-15),(-9.1,-15),(-9.6,-18.5),(-18.9,-18.35),(-20,-17.6)],0,8.5,iron,.25,bright)
for s in [-1,1]:
    panel([(2.3,-6.8),(9.5,-7.2),(10.2,-13),(14.25,-20),(7.6,-21),(5.5,-17.4)],3,.64,rubber,.23,black)
    panel([(4.3,-8.7),(8.3,-8.6),(9.9,-14.5),(12.1,-19.3),(8.2,-19.9),(6.1,-15.6)],3.32,.34,hide,.14,steel)
    for i in range(6):
        stripe(6.78+.61*i,3.55*s,-10.45-i*1.52,4.7,.58,19,black)
    stud(5.5,3.35*s,-7.65,.42,gold)
    stripe(11.6,3.36*s,-22.3,5.8,.34,3,gold)
    panel([(-17,-8),(-9,-7.6),(-8.8,-10),(-10.6,-15.6),(-18,-15.6)],4,.56,wine,.14,iron)
    for i in range(3):
        x=-16.25+2.18*i
        block(x,4.45*s,-11.78,1.52,.62,6.6,steel,.2,iron,-11)
        stripe(x,4.79*s,-11.6,.59,4.3,-11,black)
        stripe(x+.11,4.85*s,-11.08,.29,2.99,-11,fire)
    stripe(-14.3,4.31*s,-16.85,7,.28,0,rubber)
    for x in (-18.1,-10.6):stud(x,4.27*s,-16.85,.29,gold)

part('04  •  Furnace')
disk((-38,0,1.2),X,6.05,10.5,steel,16,.22,iron)
for x,r,w,k in [(-42.25,6.54,1.47,iron),(-41.13,6.21,.51,gold),(-40.4,6.29,.57,fire),
                (-39.2,6.33,1.36,black),(-37.1,6.69,1.55,iron),(-35.3,6.9,1.15,wine),(-34,6.8,.7,gold)]:
    disk((x,0,1.2),X,r,w,k,16,.09,bright if k==iron else None)
for x,r,ri,d,k in [(-43.32,6.01,4.92,1.63,black),(-44.15,5.76,5.08,.42,iron),(-44.21,5.01,4.78,.27,gold),
                    (-43.8,4.75,4.29,.28,fire),(-43.65,4.3,3.37,.7,black),(-43.96,3.87,3.52,.32,copper),
                    (-43.89,3.38,3.15,.06,hot),(-43.52,3.15,2.67,.6,wine)]:
    ring((x,0,1.2),X,r,ri,d,k,24,.04 if d>.4 else 0)
orb((-43.25,0,1.2),(1.2,2.84,2.84),fire,20,10)
orb((-44.22,0,1.2),(.44,1.18,2.53),hot,16,8)
orb((-44.65,0,1.2),(.11,.35,1.95),rubber,12,6)
for i in range(12):
    a=tau*i/12
    disk((-44.4,5.45*cos(a),1.2+5.45*sin(a)),X,.195,.11,black,8,0)
    if i%2==0:disk((-44.47,5.45*cos(a),1.2+5.45*sin(a)),X,.11,.08,gold,6,0)
for s in [-1,1]:
    # Two unequal talons and their inlaid edges on each cheek.
    panel([(-51,6.7),(-44.5,10.6),(-36,10.4),(-32,8.7),(-31.5,4.1),(-36,1.9),
           (-41.3,2.6),(-46,5.6)],4.85,3.65,steel,.31,bright)
    panel([(-51,6.7),(-44.3,9.95),(-38.3,9.9),(-42.3,7.8),(-47.5,6.46)],5.4,2.91,iron,.15,bright)
    panel([(-45.55,6.58),(-40.5,8.86),(-34,8.37),(-33.8,5.8),(-37.5,3.5),(-40.3,3.8)],6.69,.67,red,.2,copper)
    panel([(-47.5,-5.95),(-42,-4.18),(-39.25,-.78),(-33.2,-1.23),(-31,-5.96),
           (-34.5,-8.5),(-41.8,-8.1)],4.6,3.8,steel,.31,bright)
    panel([(-45.9,-6),(-40.5,-5.9),(-37.3,-2.16),(-34,-2.54),(-35,-5.7),(-39,-7.2)],6.46,.63,wine,.13,iron)
    stripe(-39.7,7.08*s,5.67,4.6,.4,-25,fire)
    stripe(-39,6.84*s,-5.3,3.35,.35,44,fire)
    for x,z in [(-36.36,6.2),(-36,-4.15)]:stud(x,7.05*s if z>0 else 6.84*s,z,.54,gold)
    block(-36.1,s*6.37,1.1,4.3,1.7,5.2,black,.28,iron,14)
    disk((-36.1,7.37*s,1.18),Y,1.92,.56,iron,10,.12,bright)
    ring((-36.1,7.7*s,1.18),Y,1.47,1.06,.22,gold,12)
    disk((-36.1,7.78*s,1.18),Y,.95,.15,rubber,8,0)
    stripe(-36.1,7.9*s,1.18,1.2,.3,49,fire)

part('05  •  Mantle')
# Overlapping enamel cowl with sloping gills.
plate([(-35,5),(-31,9.8),(-14,9.8),(-8,7.5),(-11,3.8),(-30,4)],0,11.8,black,.37,steel)
plate([(-35,7),(-31,10.5),(-23.3,10.5),(-21.8,9.35),(-14,9.35),(-11,8),(-12,5),(-32,5)],0,10.4,red,.29,copper)
for i in range(5):block(-21+i*1.78,0,9.57,1.14,8.27,.64,iron,.11,bright)
plate([(-35,-3),(-33,-7.8),(-25,-9.9),(-19,-9.45),(-15,-6),(-15,-3)],0,10,black,.46,iron)
for i in range(7):
    block(-31.45+1.94*i,0,-6.8-.22*min(i,4),1.46,10.62,3.7,rubber,.22,steel,22)
for s in [-1,1]:
    panel([(-35.6,7.36),(-31,10.08),(-24.6,10.25),(-22,9.1),(-10,9.1),(-9,6.35),
           (-12.9,3.82),(-25,3.07),(-29,4.32),(-34.2,4.52)],5.9,1.6,red,.27,iron)
    panel([(-33,7.25),(-30.8,9.33),(-25.3,9.39),(-27.9,4.7),(-31.75,5.22)],6.7,.33,steel,.11,iron)
    for i in range(3):
        stripe(-31+i*1.39,6.96*s,7.2, .75,3.34,-27,bone)
    for i in range(5):
        x=-24.41+i*2.52
        inset(x,6.81*s,6.24+i*.1,1.54,4.02-i*.19,-27,rubber)
        stripe(x-.19,7.01*s,5.8+i*.1,.59,1.85,-27,coal)
    # Twisted veins behind the rib cage
    for j in range(4):
        path=[(-35+i*2.52,s*(4.88+.67*sin(i*1.84+j*1.7)),.35+1.54*cos(i*1.76+j*1.61)) for i in range(11)]
        strand(path,.91 if j!=2 else .52,[meat,copper,fire,meat][j])
    for i in range(6):
        x=-32.7+i*3.43
        panel([(x-1,4.72),(x+.88,4.48),(x+1.78,1.4),(x+.94,-2.25),(x-.35,-4.4),
               (x-1.6,-4.5),(x-.54,-1.43),(x+.26,1.22)],6.31,1.48,steel,.16,iron)
        stripe(x+.99,7.11*s,.91,.35,1.8,2,gold)
        stud(x,7.08*s,-3.39,.27)
    panel([(-35,-3.3),(-30.5,-2.7),(-12,-2.95),(-14,-6),(-30,-6.42),(-34,-5.6)],5.89,1.5,steel,.24,iron)
    stripe(-24.2,6.79*s,-4.26,13.8,.86,-1,black)
    for j in range(7):stripe(-29.9+j*1.78,s*6.86,-4.22,1.02,.36,-1,copper if j>1 else fire)
    for x,z in [(-32,-4.5),(-15.3,-4.4),(-11.19,6.4),(-33.12,6.36)]:stud(x,6.78*s,z,.37,gold)

part('06  •  Halo')
# An elevated crest interrupted by three separate flutes.
plate([(-12,7),(-10,10),(-6,11.2),(6,11.2),(10,9.9),(15,8.6),(13,6.2),(-10,6)],0,10.7,steel,.32,iron)
block(0,0,10.8,16,7.3,1.9,rubber,.29,iron)
for j in range(5):
    block(-6.65+j*3.19,0,11.8,2.3,8.32,1.05,red,.23,iron)
    block(-6.65+j*3.19,0,12.38,.74,5.62,.24,copper,.06)
for s in (-1,1):
    panel([(-14,7),(-10.5,11.22),(-7.3,14),(-3.3,14.4),(-6,11.4),(-8,7.5)],4.36,2.4,steel,.24,bright)
    panel([(2.8,14),(7.9,13.42),(15.7,7.4),(11,6.9),(6,10.1)],4.42,2.25,steel,.2,bright)
    stripe(-9.22,5.61*s,11.5,3.9,.45,41,fire)
    stripe(9.87,5.59*s,10.32,4,.43,-38,fire)
    panel([(-14.4,5.7),(-8.7,8.9),(-4,7.5),(-5.3,4.7),(-10,-2.8),(-15.5,-1.3)],5.6,1.81,wine,.25,iron)
    panel([(5,6),(8.1,8.46),(13.7,6.61),(16.36,1.42),(12.5,-5.4),(5.6,-5.86),(2.63,-3)],5.94,1.36,steel,.22,iron)
    panel([(8.62,6.03),(12,5.19),(14.92,1.49),(12.35,-3.76),(7.4,-3.8),(6.65,2.04)],6.72,.44,red,.13,copper)
    block(10.43,7.02*s,1.26,5.27,.22,6.1,sigil,0,decal=True)
    for x,z in [(-11.52,5.92),(11,-2.92),(8.74,5.13)]:stud(x,7.06*s if x>0 else 6.55*s,z,.32,gold)
    panel([(-12.4,-3),(-8,-6.18),(-2,-8),(5,-7.6),(8,-5.32),(10,-5.85),
           (7.12,-8.8),(-4.3,-9.71),(-11.62,-7.14)],5.21,1.9,red,.22,iron)
    for j in range(3):
        path=[(11.5,-3.6),(7.7,-6.9-j*.42),(.45,-7.93-j*.74),(-6,-7.55-j*.87),(-12,-4.3-j*.9),(-16.2,-1)]
        strand([(x,s*(5.74+.39*sin(i*2+j)),z) for i,(x,z) in enumerate(path)],.57 if j!=1 else .27,[black,fire,copper][j],8)
part('07  •  Parasite')
for s in (-1,1):
    for x,z,w in [(-8.1,-3,.92),(-5,5.3,.81),(4,-4.42,.66),(5.4,5.4,.74)]:
        strand([(x*1.63,s*5.25,z*.85),(1.4*x,s*6.92,z*1.15),(x,s*7.26,z),(.68*x,s*7.16,z*.6)],w,meat,9)
    for j in range(10):
        a=tau*j/10+.18
        def radial(r,h,phase=0):
            return (-1+r*cos(a+phase),s*h,1+r*sin(a+phase))
        p=[radial(4,6.1),radial(6,7.3,.13),radial(8,7.21,-.03),radial(9.42,5,.06)]
        strand(p,.49,meat,6,taper=.32)
    def face(y,r,d,k,n=32,b=.08,e=None):
        disk((-1,s*y,1),Y,r,d,k,n,b,e)
    def halo(y,r,ri,d,k,n=32,b=0,e=None):
        ring((-1,s*y,1),Y,r,ri,d,k,n,b,e)
    face(6.6,8.36,1.98,black,16,.21,iron)
    halo(7.5,8.26,7.18,.74,iron,16,.12,bright)
    halo(7.93,7.59,7.3,.12,gold)
    halo(7.75,7.2,6.75,.26,coal)
    halo(7.98,6.76,5.5,.87,steel,28,.12,iron)
    halo(8.43,6.62,6.31,.1,gold)
    halo(8.23,5.62,5.06,.67,copper,32,.08,gold)
    halo(8.53,5.15,4.92,.1,fire)
    face(7.86,5.1,.46,meat,32,0)
    for j in range(24):
        a=j*tau/24
        x=-1+5.967*cos(a);z=1+5.967*sin(a)
        stripe(x,8.49*s,z,.48,.21,j*15,fire if j%3==0 else rubber)
    for j in range(8):
        a=(j+.5)*tau/8
        stud(-1+7.61*cos(a),s*7.94,1+7.61*sin(a),.31,gold)
    for j in range(4):
        a=j*pi/2
        def crest(shape):return [(-1+x*cos(a)-z*sin(a),1+x*sin(a)+z*cos(a)) for x,z in shape]
        panel(crest([(10.74,0),(7.7,1.54),(6.1,.93),(5.74,0),(6.1,-.93),(7.7,-1.54)]),8.05,1.2,steel,.14,bright)
        panel(crest([(9.82,0),(7.47,.65),(6.68,0),(7.47,-.65)]),8.73,.19,gold,.045)
    orb((-1,s*8.01,1),(4.86,1.28,4.86),meat,28,12,.06)
    for j in range(17):
        a=j*tau/17
        strand([radial(4.85,8.38,.13),radial(4.16,8.8,.24),radial(3.47,9.01,.22),radial(2.93,9.26,.15)],
               rng.uniform(.11,.29),coal if j%4==0 else copper,5,2,.25)
    orb((-1,s*8.99,1),(3.98,.86,3.54),coal,24,12)
    orb((-1,s*9.34,1),(3.43,.93,3.22),fire,24,12)
    orb((-1,s*9.93,1),(2.21,.66,2.77),hot,24,10)
    orb((-1,s*10.48,1),(.85,.27,2.86),rubber,14,10)
    orb((-1.58,s*10.7,2.36),(.31,.09,.43),hot,10,6)
    for q in (-1,1):
        panel([(-5.74,1),(-4.84,1+q*3.13),(-2.28,1+q*4.25),(.44,1+q*4.44),
              (3.15,1+q*2.85),(3.69,1),(.34,1+q*2.58),(-1.3,1+q*2.88),(-3.6,1+q*2.05)],9.45,.78,black,.15,iron)
        strand([(-5.56,9.9*s,1.1),(-3.7,9.9*s,1+q*2.43),(-1.1,9.9*s,1+q*3.29),(1.56,9.9*s,1+q*2.37),(3.3,9.9*s,1)],.135,gold,6)
# The player-facing crest and a second, smaller slit in the same casting
part('08  •  Crown')
plate([(13,6.67),(17,9.11),(22,9.11),(24,7.43),(24,6.12)],0,7.35,black,.21,iron)
for s in [-1,1]:
    panel([(13.6,7.32),(16.8,12.81),(20,13.07),(22.6,9.38),(22.5,7.37)],3.43,1.3,steel,.21,bright)
    stripe(18.9,s*4.14,10.06,2.81,.48,-57,gold)
    block(20.64,3.37*s,11.06,1.51,1.32,.56,fire,.09,tilt=-55)
    block(25,2.75*s,8.62,5.71,.91,1.99,iron,.22,bright)
for i in range(4):
    block(25.44+i*.88,0,9.51,.49,4.06,.5,fire if i==0 else wine,.075)
block(18.3,0,9.23,5.72,6.27,1.39,steel,.17,iron)
block(21,0,9.3,.68,4.72,.72,black,.075)
for j in range(3):
    block(21.42,1.34*(j-1),9.33,.23,.7,.42,ice if j==1 else fire,.02)

# Raised ridges and miniature enamel details visible from the back and above.
part('09  •  Reliquary inlays')
block(-27.46,0,10.43,7.91,8.27,.55,wine,.14,iron)
block(-27.46,0,10.69,7.27,6.51,.21,black,.07)
for side in [-1,1]:
    block(-27.44,side*3.86,10.82,7.08,.24,.21,gold,.04)
    for i in range(3):
        block(-29.51+2.06*i,side*1.41,10.92,1.21,2.4,.22,iron,.065)
        block(-29.51+2.06*i,side*1.41,11.06,.53,1.71,.12,black,.03)
        block(-29.51+2.06*i,side*1.41,11.13,.21,1.27,.06,coal,0)
    for x in [-30.7,-24.3]:
        disk((x,side*3.29,10.8),Z,.28,.16,gold,8,.03)
    block(-17.51,side*4.87,9.52,9.3,.52,.65,black,.12,iron)
    block(-16.41,side*4.9,9.87,5.75,.28,.13,gold,.04)
    for j in range(5):
        x=-6.65+j*3.19
        disk((x,side*3.38,12.41),Z,.344,.25,steel,8,.034,bright)
        disk((x,side*3.38,12.55),Z,.163,.08,gold,6,0)
    # Striated upper vanes
    block(18.22,side*3.5,12.83,2.71,1.09,.61,iron,.105,bright,5)
    block(18.22,side*3.5,13.2,1.74,.51,.19,gold,.04,tilt=5)
    block(21.69,side*3.44,10.43,.68,1.28,1.81,black,.14,iron,32)
    block(22,side*3.42,10.64,.18,.4,1.07,fire,.02,tilt=32)
    for j in range(3):
        block(12.32+j*.67,side*4.42,9.93-j*.517,.16,2.04,.26,gold,.02,tilt=-37)
block(17.91,0,10.02,5.4,6.71,.46,steel,.14,iron)
block(18.02,0,10.26,4.4,5.68,.22,rubber,.07)
# Small illuminated sundial
disk((18.04,0,10.41),Z,1.92,.17,iron,16,.06,bright)
ring((18.04,0,10.51),Z,1.57,1.28,.13,gold,20)
disk((18.04,0,10.58),Z,1.19,.13,black,20,0)
ring((18.04,0,10.66),Z,.94,.79,.07,fire,20)
block(18.04,0,10.76,1.39,.31,.16,hot,.03)
block(29.83,0,9.38,3.54,6.51,.43,steel,.14,iron,tilt=-6)
for i in [-2,-1,0,1,2]:
    block(29.84,i*1.07,9.64,2.46,.65,.19,rubber,.04,tilt=-6)
    block(29.84,i*1.07,9.76,1.88,.16,.08,copper,.02,tilt=-6)
for s in (-1,1):
    for i in range(3):
        block(6.7+i*.86,3.54*s,-12.15-i*.57,.32,.38,.88,gold,.024,tilt=15)
    for i in range(2):
        x=14.44+1.39*i
        stripe(x,4.9*s,6.25,.41,1.35,-28,bone)
    for j in range(3):
        x=-29.11+j*1.97
        stripe(x,5.42*s,-7.51,.51,1.25,22,iron)
    # Curled bronze tongues at the junctions between the enamel and the eye.
    for q in (-1,1):
        for direction in [-1,1]:
            pts=[(-1+direction*x,s*y,1+q*z) for x,y,z in [(7.68,6.96,2.56),(7.81,7.42,3.55),(6.28,7.68,5.81),(5.49,7.67,6.67),(4.34,6.73,6.77)]]
            strand(pts,.27,gold,6,taper=.32)

# Edit as independent decorative groups, export a single static mesh.
objs=[]
for label,bm in groups.items():
    bm.normal_update()
    for ed in bm.edges:
        if ed.is_manifold and ed.calc_face_angle()>radians(61):
            ed.smooth=False
    me=bpy.data.meshes.new(label)
    bm.to_mesh(me);bm.free()
    me.update()
    assert not me.validate(verbose=True),label
    for m in materials:me.materials.append(m)
    obj=bpy.data.objects.new(label,me)
    sc.collection.objects.link(obj)
    objs.append(obj)
    obj.vertex_groups.new(name=label).add(list(range(len(me.vertices))),1,'REPLACE')
    bpy.context.view_layer.objects.active=obj
    obj.select_set(True)
    mod=obj.modifiers.new('Face weighting','WEIGHTED_NORMAL')
    mod.keep_sharp=True
    mod.weight=65
    bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.select_set(False)
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        v=a.spaces.active
        v.overlay.show_overlays=False
        v.shading.color_type='TEXTURE'
        v.shading.show_cavity=True
        v.region_3d.view_distance=1.12
        v.region_3d.view_location=(0,0,-.038)
        v.region_3d.view_rotation=V((.47,1,-.34)).to_track_quat('-Z','Y')
tris=sum(len(f.vertices)-2 for o in objs for f in o.data.polygons)
print('MODEL',tris,'triangles',flush=True)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Vesper.blend'),compress=True)
if not os.getenv('PREVIEW'):
    bpy.ops.object.select_all(action='SELECT')
    bpy.context.view_layer.objects.active=objs[0]
    bpy.ops.object.join()
    prop=bpy.context.object
    prop.name=prop.data.name='SM_Combat_Vesper_Draft'
    tri=prop.modifiers.new('Game topology','TRIANGULATE')
    tri.keep_custom_normals=True
    bpy.ops.object.modifier_apply(modifier=tri.name)
    bpy.ops.export_scene.gltf(filepath=str(OUT/(prop.name+'.glb')),export_tangents=True,export_animations=False,use_selection=True)
    bpy.ops.export_scene.fbx(filepath=str(OUT/(prop.name+'.fbx')),use_selection=True,mesh_smooth_type='EDGE',path_mode='RELATIVE',bake_anim=False)
