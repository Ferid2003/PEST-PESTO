"""Stylized articulated gauntlets. Local art units are cm before conversion."""
import bpy
import math
from math import cos,sin,pi,tau
from mathutils import Vector as V, Matrix


# Surface swatches in the shared atlas, then emissive accents.
JET,SLATE,STEEL,EDGE,RED,WINE,BRASS,IVORY,WEAVE,HIDE,SKIN,BRONZE=range(12)
EMBER,SUN,BLOOD,FROST=range(16,20)
O=V((0,0,0))
X,Y,Z=[V(v) for v in [(1,0,0),(0,1,0),(0,0,1)]]
def vec(v):return V(v)
def R(axis,angle):return Matrix.Rotation(math.radians(angle),3,axis)
def mix(a,b,w):return V(a).lerp(V(b),w)
def axis(d,up):
    w=V(d).normalized()
    a=w.cross(up).normalized()
    return a,w.cross(a),w

class Build:
    def __init__(self):
        self.p=[];self.faces=[];self.uvs=[];self.mat=[];self.smooth=[]
    def rowmesh(self,rows,k,smooth=True,closed=False):
        a=len(self.p)
        n=len(rows[0]);m=len(rows)
        for row in rows:self.p.extend(row)
        def face(ids,coords,shade):
            self.faces.append(ids)
            self.mat.append(max(0,k-15))
            self.smooth.append(shade)
            tile=k if k<16 else 0
            self.uvs.extend([((tile%4+.082+.83*u)/4,(3-tile//4+.071+.84*v)/4) for u,v in coords])
        for j in range(m if closed else m-1):
            b=a+j*n;c=a+((j+1)%m)*n
            for i in range(n):
                t=(i+1)%n
                face([b+i,b+t,c+t,c+i],[(u/n,v/(m if closed else m-1)) for u,v in [(i,j),(i+1,j),(i+1,j+1),(i,j+1)]],smooth)
        if not closed:
            for j in (0,m-1):
                ids=list(range(n))
                if not j:ids.reverse()
                face([a+j*n+i for i in ids],[(.5+.45*cos(i*tau/n),.5+.45*sin(i*tau/n)) for i in ids],False)
    def tube(self,path,r,k,up=X,n=10,power=1,aspect=1):
        ps=[V(q) for q in path]
        rows=[]
        for i,p in enumerate(ps):
            a,b,w=axis(ps[min(i+1,len(ps)-1)]-ps[max(i-1,0)],up)
            f=r if isinstance(r,(int,float)) else r[i]
            rows.append([p+a*x*f+b*y*f*aspect for x,y in section(n,power)])
        self.rowmesh(rows,k)
    def capsule(self,p,a,b,c,k,power=.74,n=12):
        # Vector half axes for an oriented padded shell.
        if a.cross(b).dot(c)<0:b=-b
        profile=[(-1,.35),(-.86,.77),(-.56,.949),(.52,.98),(.88,.74),(1,.33)]
        self.rowmesh([[p+c*z+(a*u+b*v)*r for u,v in section(n,power)] for z,r in profile],k)
    def pad(self,p,a,b,c,k,cut=.28):
        if a.cross(b).dot(c)<0:b=-b
        border=[(-1,-1+cut),(-1+cut,-1),(1-cut,-1),(1,-1+cut),(1,1-cut),(1-cut,1),(-1+cut,1),(-1,1-cut)]
        self.rowmesh([[p+c*z+(a*x+b*y)*r for x,y in border] for z,r in [(-1,.81),(-.54,1),(.41,1),(1,.83)]],k,False)
    def ring(self,p,r,t,k,n=32,arc=tau,start=0):
        self.rowmesh([[p+V((cos(a)*(r+t*cos(v)),sin(a)*(r+t*cos(v)),-t*sin(v))) for v in (i*tau/6 for i in range(6))]
                     for a in (start+j*arc/n for j in range(n+int(arc<tau)))],k,closed=arc==tau)
    def object(self,name,materials,parent=None):
        me=bpy.data.meshes.new(name)
        me.from_pydata([q*.01 for q in self.p],[],self.faces)
        for m in materials:me.materials.append(m)
        uv=me.uv_layers.new(name='Surface')
        uv.data.foreach_set('uv',[x for p in self.uvs for x in p])
        me.polygons.foreach_set('material_index',self.mat)
        me.polygons.foreach_set('use_smooth',self.smooth)
        me.update()
        assert not me.validate(verbose=True),name
        obj=bpy.data.objects.new(name,me)
        bpy.context.scene.collection.objects.link(obj)
        if parent:obj.parent=parent
        return obj

def section(n,power):
    def sp(x):return math.copysign(abs(x)**power,x)
    return [(sp(cos(tau*(i+.5)/n)),sp(sin(tau*(i+.5)/n))) for i in range(n)]

def digit(g,path,r,side,thumb=False):
    # Four articulated phalange landmarks, padding, segmented lacquer and seams.
    path=[V(v) for v in path]
    points=[];radii=[]
    for j in range(3):
        q,p=path[j:j+2]
        for t,rr in [(.0,.94),(.17,1),(.78,.97),(.91,.92)]:
            points.append(q.lerp(p,t));radii.append(r*rr*(1-.058*(j+t)))
    d=(path[-1]-path[-2]).normalized()
    points.extend([path[-1],path[-1]+d*r*.42,path[-1]+d*r*.65]);radii.extend([r*.8,r*.59,r*.27])
    g.tube(points,radii,WEAVE,side,n=10,power=.77,aspect=1.03)
    for i,(p,q) in enumerate(zip(path,path[1:])):
        out,across,along=axis(q-p,side)
        r0=r*(1-.069*i)
        length=(q-p).length
        g.pad((p+q)*.5+out*r0*.78,across*r0*.8,along*length*.402,out*r0*.24,SLATE if i!=1 else JET)
        if i==0:
            g.pad(p.lerp(q,.49)+out*r0*1.022,across*r0*.54,along*length*.28,out*r0*.076,RED if not thumb else STEEL)
        if i==1 or thumb:
            g.pad(p.lerp(q,.69)+out*r0*1.046,across*r0*.49,along*.084,out*.04,BRASS)
        if i<2:g.capsule(q,out*r0*.87,across*r0*.96,along*r0*.61,JET,.72,8)

def right():
    g=Build()
    # Padded palm around the swept rear silhouette.
    g.tube([(16.9,3.8,-19.2),(15.5,3.2,-17.1),(13.7,3.35,-15.1),(11,3.7,-14.5),(9.9,3.7,-14.3)],
           [3.62,4.27,5.32,5.13,4.76],WEAVE,Z,16,.68,.49)
    g.capsule(V((14.7,.26,-15.16)),Y*3.97,V((-1.4,0,4.73)),V((2.46,0,.92)),WEAVE)
    for i in range(4):
        z=-11.02-i*2.39
        x=4.32+i*.79
        path=[(x+6.6,4.22,z+.51),(x+.34,3.73,z),(x-.62,-2.16,z-.21),(x+4.22,-4.91,z+.05)]
        digit(g,path,[1.34,1.38,1.3,1.17][i],Z)
    g.capsule(V((13.26,-3.35,-13.74)),Y*1.95,V((2.35,0,2.1)),V((-2.63,0,3.13)),WEAVE)
    digit(g,[(14.8,-3.82,-14.3),(12,-4.95,-11.16),(9.2,-5.11,-9.6),(5.59,-4.86,-9.72)],1.48,-Y,True)
    g.pad(V((13.39,5.45,-14.1)),V((3.21,0,1.12)),V((-1.28,0,4.4)),Y*.68,RED)
    return g

def left(pose=0):
    # The palm is the local frame. Both open poses retain the same topology.
    g=Build()
    g.tube([(6.14,-3.31,-1.3),(4.1,-2.61,-.58),(2.21,-.94,.04),(-.38,-.55,.47),(-3.48,.21,.53),(-4.3,.81,.41)],
           [3.38,4.11,4.92,5.55,5.41,4.36],WEAVE,Z,16,.65,.49)
    g.capsule(V((.15,-3.26,1.16)),X*4.66,Y*2.99,Z*2.49,WEAVE)
    g.capsule(V((-2.7,.31,1.08)),X*2.34,Y*4.63,Z*1.58,HIDE)
    g.pad(V((-.08,-.57,-1.86)),X*4.37,Y*4.31,-Z*.84,JET)
    g.pad(V((-.3,-.67,-2.56)),X*3.43,Y*3.79,-Z*.46,RED)
    for j in range(3):
        g.pad(V((.98-j*1.27,-1.04,-3.05)),X*.24,Y*2.55,-Z*.094,BRASS)
    # Index is farthest toward the front of the prop, thumb on the near side.
    for j in range(4):
        x=-4.05+j*2.42
        r=[1.31,1.34,1.25,1.14][j]
        l=[1,1.055,.974,.84][j]
        p0=V((x,3.1-.27*j,.36))
        path=[p0,(x-.12,6.51,2.29),(x+.08,7.03,2.3+3.29*l),(x+.28,7.2,2.3+5.88*l)]
        if pose:
            if pose==1:
                path=[p0,(x,5.53,2.63),(x+.31,5.81,5.97),(x+.81,5.45,8.48)]
            else:
                tilt=(j-1.42)*.53
                path=[p0]+[p0+V((tilt*(i+1),y*l,z*l)) for i,(y,z) in
                        enumerate([(3.92,.74),(6.92,2.63),(8.44,4.87)])]
        digit(g,path,r,X)
    thumb=[(3.21,-4.62,1.13),(.91,-6.29,4.26),(-2.01,-7.16,6.96),(-5.73,-7.17,8.35)]
    if pose==1:thumb=[(3.21,-4.62,1.13),(1.83,-5.7,4.4),(-.83,-6.02,6.49),(-4.18,-5.91,7.36)]
    if pose==2:thumb=[(3.21,-4.62,1.13),(.23,-7.38,2.55),(-3.33,-8.51,3.54),(-6.86,-9,4.07)]
    digit(g,thumb,1.59,-Y,True)
    return g

def arm():
    g=Build()
    def band(z0,z1,r,r1,k,bev=.26):
        g.tube([(0,0,z0),(0,0,z0+bev),(0,0,z1-bev),(0,0,z1)],
               [r-.18,r,r1,r1-.19],k,X,16,.83,.915)
    band(-2.2,9,3.52,4.45,WEAVE)
    for i in range(4):band(.2+i*.91,.98+i*.91,3.77+i*.12,3.91+i*.12,JET,.16)
    band(3.65,7.65,4.73,5.21,STEEL)
    band(4.05,7.1,4.99,5.4,WINE)
    band(4.44,5.19,5.17,5.3,BRASS,.14)
    band(7.5,31,5.01,6.81,WEAVE)
    band(8.13,9.45,5.43,5.44,SLATE)
    band(10.03,25.89,5.49,6.77,JET)
    for i in range(6):
        a=tau*i/6
        n=V((cos(a),sin(a),0));t=Z.cross(n)
        pos=n*5.61+Z*17
        g.pad(pos,t*2.45,(Z+n*.071)*6.71,n*.76,SLATE)
        g.pad(pos+n*.72,t*1.89,(Z+n*.071)*5.83,n*.28,RED if i%2==0 else STEEL)
        for j in range(2):
            g.pad(pos+n*1.04+Z*(-4.31+1.01*j),t*1.29,Z*.21,n*.13,EMBER if i%2==0 else BRASS)
        g.pad(n*5.01+Z*6.21,t*1.62,Z*.6,n*.39,JET)
        g.pad(n*5.42+Z*6.21,t*1.02,Z*.16,n*.16,EMBER)
    band(24.28,26.24,6.81,6.89,STEEL)
    band(26,41,6.72,7.44,HIDE)
    band(29.48,31,7.16,7.41,JET)
    # Continuation below frame.
    band(40,84,7.44,8.05,WEAVE)
    return g
