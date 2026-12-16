"""Shared Vesper-family modeling kit: the Vesper atlas materials and plate/disk/ring/orb/strand helpers,
extracted from Vesper/Source/vesper.py so sibling weapons share one surface language."""
import bpy, bmesh, sys, os, math, random, json
from pathlib import Path
from mathutils import Vector, Matrix
from math import sin,cos,tau,pi,radians
OUT=KIT.parent/'Vesper'   # KIT is set by the weapon script before exec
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

