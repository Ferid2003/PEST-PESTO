"""Pest & Pesto valley study. Plan metres, north +y, UE north -Y."""
import unreal as u, pp_editor as pe, pp_mesh, math, random
from math import sin,cos,sqrt,pi,atan2,exp,radians
from pathlib import Path
from datetime import datetime
from collections import defaultdict
V=u.Vector
R=u.Rotator
A=u.EditorAssetLibrary
L=u.get_editor_subsystem(u.LevelEditorSubsystem)
E=u.get_editor_subsystem(u.UnrealEditorSubsystem)
S=u.get_editor_subsystem(u.EditorActorSubsystem)
MAP='/Game/Valley/Maps/L_Valley'
MAT='/Game/Valley/Art'
def v(x,y,z):return V(x*100,-y*100,z*100)
def guard():
    pe.project_guard()
    assert E.get_editor_world().get_path_name()==MAP+'.L_Valley'
def place(cls,label,group,pt=(0,0,0),rot=None):
    actor=pe.place(cls,label,'Valley/'+group,v(*pt).to_tuple() if hasattr(V,'to_tuple') else (100*pt[0],-100*pt[1],100*pt[2]),rot)
    return actor
def find(label):
    return next(a for a in S.get_all_level_actors() if a.get_actor_label()==label)
def prop(obj,**kwargs):
    for k,x in kwargs.items():obj.set_editor_property(k,x)
def cam(label,eye,at,fov):
    c=place(u.CameraActor,'CAM_V_'+label,'Cameras',eye,u.MathLibrary.find_look_at_rotation(v(*eye),v(*at)))
    lens=c.get_component_by_class(u.CameraComponent)
    prop(lens,field_of_view=fov,aspect_ratio=16/9,constrain_aspect_ratio=True)
    pp=lens.get_editor_property('post_process_settings')
    for key,value in [('auto_exposure_min_brightness',2.25),('auto_exposure_max_brightness',2.25),('auto_exposure_bias',0.),('vignette_intensity',.28),('bloom_intensity',.24)]:
        prop(pp,**{'override_'+key:True,key:value})
    prop(lens,post_process_settings=pp)
    return c
def capture(label):
    guard()
    pe.CAMERAS['Valley_'+label]='CAM_V_'+label
    return pe.capture('Valley_'+label)
def light():
    place(u.SkyAtmosphere,'Valley air','Sky')
    sun=place(u.DirectionalLight,'First light','Sky',(0,0,80),R(pitch=-29,yaw=-158))
    c=sun.get_component_by_class(u.DirectionalLightComponent)
    c.set_mobility(u.ComponentMobility.MOVABLE)
    prop(c,atmosphere_sun_light=True,dynamic_shadow_distance_movable_light=16000.,dynamic_shadow_cascades=3)
    c.set_intensity(11.)
    c.set_light_color(u.LinearColor(1.,.84,.65,1.))
    sky=place(u.SkyLight,'Sea bounce','Sky',(0,0,20)).get_component_by_class(u.SkyLightComponent)
    sky.set_mobility(u.ComponentMobility.MOVABLE)
    sky.set_intensity(1.35)
    fog=place(u.ExponentialHeightFog,'Coastal haze','Sky',(0,0,0)).get_component_by_class(u.ExponentialHeightFogComponent)
    fog.set_fog_density(.013)
    fog.set_fog_height_falloff(.105)
    prop(fog,start_distance=2200.)
    sky.recapture_sky()
def begin():
    pe.project_guard()
    assert not u.EditorLoadingAndSavingUtils.get_dirty_map_packages() and not A.does_asset_exist(MAP)
    assert L.new_level(MAP,True)
    guard()
    light()
    cam('Arrival',(54,-102,58),(-14,12,4),71)
    cam('Bay',(-20,1.4,4.35),(-54,-53,1.6),84)
    cam('Piazza',(8.2,4.8,2.2),(-12,14,3.6),72)
    cam('Estate',(-102,100,81),(0,-17,0),76)
    cam('Mill',(-25,-8,1.8),(-66,-27,5.6),72)
    cam('Plan',(0,-13,262),(0,-13.01,0),94)
    return E.get_editor_world().get_path_name()
def save():
    guard()
    return L.save_current_level()
def point(label):
    c=find('CAM_V_'+label)
    E.set_level_viewport_camera_info(c.get_actor_location(),c.get_actor_rotation())
def batch(name,pts,group='Planting',cast=True):
    if not pts:return
    lib=u.SubobjectDataBlueprintFunctionLibrary
    sys=u.get_engine_subsystem(u.SubobjectDataSubsystem)
    a=place(u.Actor,'V_'+name+'_'+str(len(pts)),group,pts[0][:3])
    parent=sys.k2_gather_subobject_data_for_instance(a)[0]
    handle,err=sys.add_new_subobject(u.AddNewSubobjectParams(parent_handle=parent,new_class=u.InstancedStaticMeshComponent))
    comp=lib.get_object(lib.get_data(handle))
    if not comp:raise RuntimeError(str(err))
    comp.set_static_mesh(asset(name))
    comp.set_cast_shadow(cast)
    transforms=[]
    for x,y,z,az,s in pts:
        scale=s if isinstance(s,tuple) else (s,)*3
        transforms.append(u.Transform(location=v(x,y,z),rotation=R(yaw=az),scale=V(*scale)))
    comp.add_instances(transforms,False,True,False)
    return (comp.get_instance_count(),comp.get_path_name())
cache={}
def asset(name):
    if name not in cache:
        if name.startswith('crop'):
            typ=name[4:]
            path=f'/Game/Farm/Crops/{typ}/SM_Farm_{typ}_Stage04'
        elif name.startswith('SM_Animal_'):
            path=next(p for p in A.list_assets('/Game/Animals') if p.endswith('.'+name))
        elif name.startswith(('SM_Valley','ulmic','grass_medium','M_Ground','M_Gravel')):
            path=next(p for p in A.list_assets('/Game/Valley/Sourced') if p.endswith('.'+name))
        else:path='/Game/Farm/Env/Meshes/SM_Env_'+name
        cache[name]=A.load_asset(path)
        assert cache[name],path
    return cache[name]
def entrance_trees():
    guard()
    return batch('Cypress_A',[(-8,10.4,0,16,.91),(-8,17.6,0,140,1.03)],'Piazzetta')

def tint(c,f):
    return sum(int(max(0,min(255,((c>>i)&255)*f)))<<i for i in [16,8,0])
def mix(a,b,f):
    t=min(1,max(0,f))
    return sum(int(((a>>i)&255)*(1-t)+((b>>i)&255)*t)<<i for i in [16,8,0])
def paint(key):
    if key.startswith('M_'):return asset(key)
    name='M_V_'+key
    if A.does_asset_exist(MAT+'/'+name):return A.load_asset(MAT+'/'+name)
    return pe.material(MAT,name,False,{'Stone':.49,'Wave':.98,'Leaf':.55,'Peak':.82}.get(key,.5),.32 if key=='Wave' else .87,0.)
class Geo:
    def __init__(self,name,section,key='Stone',collision=False,shadow=True):
        guard()
        matching=[a for a in S.get_all_level_actors() if a.get_actor_label()==name and isinstance(a,u.DynamicMeshActor) and str(a.get_folder_path()).startswith('Valley/')]
        self.actor=matching[0] if matching else place(u.DynamicMeshActor,name,section)
        if matching:self.actor.get_dynamic_mesh_component().get_dynamic_mesh().reset()
        self.c=self.actor.get_dynamic_mesh_component()
        self.mesh=self.c.get_dynamic_mesh()
        self.c.set_material(0,paint(key))
        self.c.set_cast_shadow(shadow)
        self.collision=collision
        self.clear()
    def clear(self):self.p=[];self.t=[];self.n=[];self.colors=[];self.uv=[]
    def vert(self,p,n,color,uv=None):
        self.p.append(v(*p));self.n.append(V(n[0],-n[1],n[2]))
        self.colors.append(u.LinearColor(*pp_mesh.color(color)))
        self.uv.append(u.Vector2D(*(uv or (p[0]/3,p[1]/3))))
    def face(self,ps,col):
        if len(self.p)>24000:self.flush()
        i=len(self.p);a,b,c=ps[:3]
        ax,ay,az=[b[j]-a[j] for j in range(3)]
        bx,by,bz=[c[j]-a[j] for j in range(3)]
        x,y,z=ay*bz-az*by,az*bx-ax*bz,ax*by-ay*bx
        r=sqrt(x*x+y*y+z*z)
        if r<.0000001:return
        for p in ps:self.vert(p,(x/r,y/r,z/r),col)
        for j in range(1,len(ps)-1):self.t.append(u.IntVector(i,i+j,i+j+1))
    def flush(self):
        if self.t:
            buf=u.GeometryScriptSimpleMeshBuffers(vertices=self.p,normals=self.n,uv0=self.uv,vertex_colors=self.colors,triangles=self.t)
            u.GeometryScript_MeshEdits.append_buffers_to_mesh(self.mesh,buf,material_id=0)
            self.clear()
    def done(self):
        self.flush()
        if self.collision:self.c.set_complex_as_simple_collision_enabled(True)
        return self.mesh.get_triangle_count()
def smooth(z):
    t=max(0,min(1,z));return t*t*(3-2*t)
def shore(x):
    return -110-min(170,max(abs(x)-25,0)**1.29*.35)+smooth((abs(x)-20)/28)*(8*sin(x/11)+4*cos(x/5))
def noise(x,y):
    i=math.floor(x);j=math.floor(y)
    a=smooth(x-i);b=smooth(y-j)
    def rand(p,q):
        n=sin(p*43.53+q*127.1)*43758.5453
        return n-math.floor(n)
    return ((1-a)*rand(i,j)+a*rand(i+1,j))*(1-b)+((1-a)*rand(i,j+1)+a*rand(i+1,j+1))*b
def H(x,y):
    d=y-shore(x)
    if d<-9:return -9
    # Keep the footprint flat. Begin both ramps outside the graded bench masks.
    west=smooth((abs(x)-136)/103)
    start=89+33*(1-smooth((abs(x)-12)/36))
    north=smooth((y-start)/(215-start))
    edge=west+north-west*north
    h=(1.25*sin(x*.077)+1.75*cos(y*.095)+.5*sin(.2*x+.19*y))*smooth(max((abs(x)-80)/49,(y-37)/57,(-y-32)/40))*smooth((abs(x)-4)/43)
    h+=7*smooth((x-22)/40)*smooth((y-26)/32)
    if edge>0:
        cliff=24+34*noise(x/83,y/106)+16*noise(x/38,y/35)+5*noise(x/16,y/13)+1.6*noise(x/6,y/7)
        gorge=(x-17*sin((y-110)/50))/(24+.16*max(0,y-100))
        h+=edge*cliff*(1-.72*math.exp(-gorge*gorge)*smooth((259-y)/96))
    # Blend to graded carry routes and two level vineyard benches.
    h*=1-smooth((x+136)/10)*smooth((127-x)/10)*smooth((y+40)/12)*smooth((32-y)/12)
    h*=1-smooth((-x-2)/10)*smooth((130+x)/10)*smooth((y-9)/11)*smooth((85-y)/10)
    h+=1.28*smooth((-y-8)/18)*smooth((-x-56)/8)*smooth((x+82)/10)*smooth((y+53)/13)
    h+=(1.48+1.2*smooth((y-47)/4))*smooth((-x-37)/34)*smooth((y-16)/12)*smooth((124+x)/14)*smooth((85-y)/12)
    # Break up the evenly spaced coastal washboard. Fade inside the
    # gameplay and tile borders to keep fields and offshore joins unchanged.
    headland=smooth((abs(x)-83)/35)*smooth((289-abs(x))/51)*smooth((281+y)/36)
    wave=.3*sin(.15*x+.19*y)
    rough=.48*(noise(x/53,y/42)-.5)+.22*(noise(x/19,y/21)-.5)
    h+=smooth(((-y)-42)/50)*min(26,max(0,abs(x)-48)*.27)*(1+wave*(1-headland)+rough*headland)
    h-=4.4*smooth((-y-42)/60)
    h*=smooth((d-1)/21)
    return max(h,-3.95)-4.4*(1-smooth((d-1)/21))-max(0,4-d)*.25 if d>25 else max(-4.4,h-4.4*(1-smooth((d-1)/21)))-max(0,4-d)*.25
def grid(g,xs,ys,h,col,seed=11,jit=0):
    rng=random.Random(seed)
    w=len(xs)
    rows=[[(x+rng.uniform(-jit,jit),y+rng.uniform(-jit,jit)) for x in xs] for y in ys]
    pts=[[(x,y,h(x,y)) for x,y in row] for row in rows]
    for j,row in enumerate(pts):
        for k,(x,y,z) in enumerate(row):
            l,r=row[max(k-1,0)],row[min(w-1,k+1)]
            b,t=pts[max(0,j-1)][k],pts[min(len(ys)-1,j+1)][k]
            nx=(l[2]-r[2])/(r[0]-l[0]);ny=(b[2]-t[2])/(t[1]-b[1])
            f=1/sqrt(nx*nx+ny*ny+1)
            g.vert((x,y,z),(nx*f,ny*f,f),col(x,y,z,f))
            if k and j:
                i=len(g.p)-1
                g.t.extend((u.IntVector(i-w-1,i-w,i),u.IntVector(i-w-1,i,i-1)))
    return g.done()

def grades():
    mesh=find('A05  Strada and tracks').get_dynamic_mesh_component().get_dynamic_mesh()
    i=0;summary={}
    for name,(a,b,width,dz) in zip(['Strada','Farm and stable','Service','Cantina footpath','Court gate','Vineyard link','Vineyard turn','Guest walk','Mill'],ROUTES):
        length=math.dist(a,b);n=math.ceil(length)
        pts=[mesh.get_vertex_position(i+j*5+2)[0] for j in range(n+1)]
        grade=max(abs(p.z-q.z)/math.hypot(p.x-q.x,p.y-q.y) for p,q in zip(pts,pts[1:]))
        summary[name]=[round(length,2),width,round(grade*100,2)]
        i+=5*(n+1)
    assert i==mesh.get_vertex_count()
    return summary
def sunset():
    evening_light(-7.8,-72.)
    sun=find('First light').get_component_by_class(u.DirectionalLightComponent)
    sun.set_light_color(u.LinearColor(1,.54,.25,1))
    prop(sun,light_source_angle=1.48)
    sky=find('Valley air').get_component_by_class(u.SkyAtmosphereComponent)
    prop(sky,sky_luminance_factor=u.LinearColor(6.35,2.55,2.2,1))
    f=find('Coastal haze').get_component_by_class(u.ExponentialHeightFogComponent)
    prop(f,fog_inscattering_luminance=u.LinearColor(.28,.141,.18,1))
    f.set_fog_density(.035)
    bias(2.97)
def morning():
    air()
    finish_air()
    evening_light(-26,-154)
    prop(find('First light').get_component_by_class(u.DirectionalLightComponent),light_source_angle=1.08)
    adjust_cam('Estate',(-110,101,74),(-4,-19,0),78)
    adjust_cam('Mill',(-25,-7.4,1.75),(-66,-27,7.3),74)
    adjust_cam('Bay',(-20.4,-.15,4),(-54,-55,1.37),86)
    find('CAM_V_Plan').set_actor_rotation(R(pitch=-89.5,yaw=-90,roll=0),True)
    bias(2.16)

def lamps():
    g=Geo('B05  Evening glass','Lighting','Stone',False,False)
    for y,z in [(10.1,.96),(17.9,.96),(10.1,4.41),(14,4.41),(17.9,4.41),(22.35,1.05),(26.5,1.05)]:
        for side in (-1,1):
            for h in [.49,1.18]:
                box(g,-9.805,y+side*.263,z+h-.32,.017,.441,.633,0xffc66c)
    for x in [-20.21,-17.61,-14.78,-12.17]:
        for s in (-1,1):box(g,x+s*.291,7.824,4.69,.536,.045,1.37,0xffc465)
    for y in [12.43,15.57]:box(g,-9.35,y,1.78,.306,.29,.41,0xffda92)
    for j in range(3):
        for i in range(0,16,3):
            tower(g,-8.37,10.5+j*3.47+i*.203,5.64-.66*sin(pi*i/16)-.184,.083,.11,.17,0xffc264,8)
    for x in (-31,-27,-23,-19,-15):
        for y in [1.4,6.7]:tower(g,x,y,2.75,.15,.09,.35,0xffb944,9)
    for i in range(0,82,16):
        for x in [-2,2]:tower(g,x,-108.1-.45*i,-3.57,.14,.118,.28,0xffc56b,7)
    for a in range(0,360,45):
        for dz,r in [(4.3,3.67),(8,3.28)]:
            box(g,-66+r*cos(radians(a)),-29+r*sin(radians(a)),H(-66,-29)+dz+.09,.215,.61,1.12,0xffb64d,a)
    for x,y,w,d,z in [(-16,24.5,12,9,.09),(-50,22,8,8,.09),(-40,23,8,6,.09),(-50,12,8,8,.09),(-49,34,10,8,.09),(47,1,14,12,.04),(59,-19,12,7.8,.04),(14,-101,8,6,-4.22),(-13,-101,8,6,-4.22)]:
        for s in [-1,1]:box(g,x+w*.29*s,y-d/2-.144,z+1.09,w*.112,.024,1.1,0xffbf62)
    n=g.done()
    g=Geo('K02  Cellar glow','Lighting','Stone',False,False)
    box(g,68,67.74,H(68,64)+.29,3.45,.11,4.25,0x9962ff)
    n+=g.done()
    for mat,gain in [('M_V_Gold',4.6),('M_V_Iris',2.9)]:
        if not A.does_asset_exist(MAT+'/'+mat):pe.material(MAT,mat,True,gain,0.,0.)
    for i,(x,y,z,power,radius) in enumerate([(-7.7,14,3,104,8),(-6,22,2.7,54,6),(-19,3,2.4,68,6),(-27,3,2.4,68,6),(-16,12,2.5,55,6),(-60.2,-29,4.2,120,9),(68,63.7,10,280,14),(5.7,16.7,2,75,6),(-41,11,3.5,80,7),(0,-108,-1,116,8)]):
        c=place(u.PointLight,'Lantern %02d'%i,'Lighting',(x,y,z)).get_component_by_class(u.PointLightComponent)
        c.set_mobility(u.ComponentMobility.MOVABLE)
        prop(c,intensity_units=u.LightUnits.CANDELAS,attenuation_radius=radius*100.,cast_shadows=False,source_radius=22.)
        c.set_light_color(u.LinearColor(.45,.17,1,1) if i==6 else u.LinearColor(1,.442,.142,1))
        c.set_intensity(power)
    return n
def glow(on):
    guard()
    for i in range(10):find('Lantern %02d'%i).get_component_by_class(u.PointLightComponent).set_visibility(on)
    for label,key in [('B05  Evening glass','M_V_Gold'),('K02  Cellar glow','M_V_Iris')]:
        c=find(label).get_dynamic_mesh_component()
        c.set_visibility(on)
        c.set_material(0,A.load_asset(MAT+'/'+key))
def blue_hour():
    evening_light(-27,-148)
    c=find('First light').get_component_by_class(u.DirectionalLightComponent)
    c.set_intensity(2.94)
    c.set_light_color(u.LinearColor(.4,.58,1,1))
    prop(c,light_source_angle=1.93)
    prop(find('Valley air').get_component_by_class(u.SkyAtmosphereComponent),sky_luminance_factor=u.LinearColor(4.5,3.75,5.7,1))
    f=find('Coastal haze').get_component_by_class(u.ExponentialHeightFogComponent)
    f.set_fog_density(.032)
    prop(f,fog_inscattering_luminance=u.LinearColor(.014,.025,.068,1))
    find('Sea bounce').get_component_by_class(u.SkyLightComponent).set_intensity(.52)
    bias(2.16)
    glow(True)
def lighting_preset(preset):
    if preset=='Morning':
        morning();glow(False)
    elif preset=='Sunset':
        sunset();glow(True)
    elif preset=='BlueHour':blue_hour()
    else:raise ValueError(preset)

def meadow_mat(name='M_V_Field'):
    guard()
    M=u.MaterialEditingLibrary
    mat=A.load_asset(MAT+'/'+name) if A.does_asset_exist(MAT+'/'+name) else u.AssetToolsHelpers.get_asset_tools().create_asset(name,MAT,u.Material,u.MaterialFactoryNew())
    if mat is None:raise RuntimeError(name)
    M.delete_all_material_expressions(mat)
    prop(mat,two_sided=True)
    def node(cls,x,y,**kw):
        n=M.create_material_expression(mat,getattr(u,'MaterialExpression'+cls),x,y);prop(n,**kw)
        return n
    def wire(a,b,key,output=''):
        assert M.connect_material_expressions(a,output,b,key),key
    def out(a,key):
        assert M.connect_material_property(a,'',getattr(u.MaterialProperty,'MP_'+key))
    def op(kind,a,b,x,y):
        n=node(kind,x,y)
        wire(a,n,'A')
        if isinstance(b,(float,int)):prop(n,const_b=b)
        else:wire(b,n,'B')
        return n
    def tex(path,tiling,y,normal=False):
        uv=node('TextureCoordinate',-1600,y,u_tiling=tiling,v_tiling=tiling)
        obj=A.load_asset(path)
        assert obj,path
        t=node('TextureSample',-1350,y,texture=obj,sampler_type=u.MaterialSamplerType.SAMPLERTYPE_NORMAL if normal else u.MaterialSamplerType.SAMPLERTYPE_COLOR)
        wire(uv,t,'UVs')
        return t
    folder='/Game/Valley/Sourced/PolyHaven/AerialGrassRock/T_ValleyGrass_'
    color=tex(folder+'Diffuse',.225,-480)
    detail=tex(folder+'Diffuse',1.37,-125)
    normal=tex(folder+'nor_dx',.225,370,True)
    vc=node('VertexColor',-660,256)
    avg=op('Add',color,op('Multiply',detail,.49,-1030,-10),-855,-420)
    lush=op('Add',op('Multiply',avg,2.3,-636,-426),.38,-448,-426)
    soil=op('Multiply',lush,vc,-246,-378)
    out(soil,'BASE_COLOR')
    out(op('Multiply',soil,.36,-224,-65),'EMISSIVE_COLOR')
    out(node('Constant',-347,136,r=.92),'ROUGHNESS')
    neutral=node('Constant3Vector',-1050,666,constant=u.LinearColor(0,0,1,1))
    out(op('Add',op('Multiply',normal,.49,-911,356),neutral,-605,446),'NORMAL')
    errors=list(M.recompile_material(mat))
    if errors:return errors
    assert A.save_loaded_asset(mat,False)
    find('A01  Limestone valley').get_dynamic_mesh_component().set_material(0,mat)
    return save()
def evening_light(pitch=-23,yaw=-152):
    guard()
    sun=find('First light')
    sun.set_actor_rotation(R(pitch=pitch,yaw=yaw),True)
    c=sun.get_component_by_class(u.DirectionalLightComponent)
    c.set_light_color(u.LinearColor(1,.767,.554,1))
    c.set_intensity(10.7)
    prop(c,dynamic_shadow_distance_movable_light=27000.,shadow_bias=.34,shadow_slope_bias=.31)
    sky=find('Sea bounce').get_component_by_class(u.SkyLightComponent)
    sky.set_intensity(1.52)
    sky.recapture_sky()
    adjust_cam('Mill',(-25,-7.4,1.75),(-66,-27,8.95),74)
    bias(2.23)

def reground():
    guard()
    total=0
    for a in S.get_all_level_actors():
        if str(a.get_folder_path()) not in ['Valley/Country','Valley/Crops','Valley/Understory','Valley/Hills']:continue
        label=a.get_actor_label()
        if not label.startswith(('V_Olive','V_Lemon','V_Cypress','V_Bush','V_Rock','V_Bramble','V_StoneWall','V_Tall','V_Grass','V_Wild','V_Weed','V_grass','V_SM_Animal')):continue
        c=a.get_component_by_class(u.InstancedStaticMeshComponent)
        transforms=[]
        changed=False
        for i in range(c.get_instance_count()):
            t=c.get_instance_transform(i,True)
            x,y,z=t.translation.to_tuple()
            x/=100;y/=-100;z/=100
            if -135<x<126 and -54<y<84 and not (-34<x<0 and -6<y<33):
                if (abs(x)<3.85 and y>33) or (-70<x<-33 and abs(y-28)<1.45) or (-77<x<0 and abs(y-69.5)<1.45):
                    changed=True
                    continue
                off=-.025
                if label.startswith('V_Bush_A_448'):off=.36
                if label.startswith('V_StoneWall_9'):off=-.56
                if label.startswith('V_SM_Animal'):off=.027
                t.translation=v(x,y,H(x,y)+off)
                changed=True
            transforms.append(t)
        if changed:
            c.clear_instances()
            c.add_instances(transforms,False,True,False)
            total+=len(transforms)
    return total
def road_check():
    mesh=find('A05  Strada and tracks').get_dynamic_mesh_component().get_dynamic_mesh()
    return mesh.get_triangle_count(),[n for n in dir(mesh) if 'vertex' in n]
def trim():
    g=Geo('F02  Mill steps and stone coping','Farm','Stone',True)
    z=H(-66,-29)
    for i in range(4):
        box(g,-61.51+.28*i,-29,z-.61,.33,2.06-i*.05,.74-i*.153,stone)
    for x in [-63.2,-61.5,-60.25]:
        for y in [-25,-33]:tower(g,x,y,H(x,y)-.11,.51,.54,.55,stone,8)
    for i in range(6):
        box(g,-61.83,-29.62+i*.253,z+.11,.16,.048,2.28,0x54301e)
    for s in [-1,1]:box(g,-61.85,-29+s*.87,z,.32,.26,2.7,stone)
    box(g,-61.85,-29,z+2.6,.33,2.13,.26,stone)
    for y in [-19,-17,-15,-13,-11,-9,-7,-5,-3,-1,1]:
        x=-79
        box(g,x,y,H(x,y)-.06,.13,.13,1.31,oak)
    for x in (-8.0,):
        for y in (10.4,17.6):
            tower(g,x,y,.09,.72,.8,.43,clay,12)
            tower(g,x,y,.49,.84,.84,.12,0xe39561,12)
            tower(g,x,y,.615,.71,.71,.02,0x58351e,12)
    return g.done()

async def meadow():
    p=Grove('Understory');r=p.r
    U=r.uniform;pick=r.choice
    for k,x,y,w,d,n in [('Chicken_Stage03_Hen',14,-2.9,2.6,1.05,8),('Cow_Stage03_Adult',60.2,.5,4.9,4.5,4),('Sheep_Stage03_Adult',20.5,-15.7,4.5,3.35,9),('Cow_Stage03_Adult',89,-12,13,15,7),('Sheep_Stage03_Adult',91,9,13,6,12)]:
        for j in range(n):
            xx=x+U(-w,w);yy=y+U(-d,d)
            p.add('SM_Animal_'+k,xx,yy,H(xx,yy)+.033,U(.88,1.04))
    for i in range(110):
        x=U(-130,124);y=U(-79,86)
        if abs(x)<10 or (-75<x<73 and -41<y<42) or (x<-66 and -27<y<74) or (.72*x+9<y<.72*x+18):continue
        for j in range(7):
            xx=x+U(-4,4);yy=y+U(-4,4)
            p.add(pick(['Bush_A','Bush_B','Bramble','Rock_C']),xx,yy,s=U(.52,1.42))
    for i in range(570):
        x=U(-204,204);y=U(-110,186)
        if abs(x)<130 and y<93 or abs(x)<10 or y<shore(x)+10:continue
        z=H(x,y)
        if z>42:continue
        for j in range(4):
            xx=x+U(-5,5);yy=y+U(-5,5)
            p.add(pick(['Bush_A','Bush_B','Bramble','Rock_C','OliveTree_B']),xx,yy,H(xx,yy)-.23,s=U(1.2,2.2))
    for i in range(185):
        x=U(-79,-10);y=U(-75,-24)
        if (x+66)**2+(y+29)**2<35:continue
        if i%6==0 and y<-38:
            p.add('Bush_B',x,y,s=U(.56,1.26))
        for j in range(7):
            xx=x+r.gauss(0,1.48);yy=y+r.gauss(0,1.45)
            p.add(pick(['GrassTuft','Wildflowers','TallGrassDry','WeedTuft','TallGrassDry']),xx,yy,s=U(.58,1.29))
    for j in range(83):
        x=U(26,52);y=U(18,32)
        p.add('Wildflowers',x,y,s=U(1.1,1.6))
    for i in range(410):
        x=U(-79,-6);y=-8+pick([-1,1])*U(2.22,2.92)
        p.add(pick(['GrassTuft','Wildflowers','WeedTuft','grass_medium_02_b','grass_medium_02_b']),x,y,s=U(.64,1.43))
    for i in range(340):
        x=U(-28,-10);y=U(-5.5,-.43)
        if x<-23 and y>-2.2:continue
        p.add(pick(['GrassTuft','Wildflowers','TallGrassDry','grass_medium_02_b','grass_medium_02_b']),x,y,s=U(.55,1.28))
    for j in range(39):
        x=-28+j*.43
        if x<-17 or x>-15:
            p.add('Lavender',x,U(-1.25,-.51),s=U(.8,1.19))
    for x in [-9.1,-8.1,-7.2,-6.4,-5.6,-4.8,-4,-3.2]:
        for y in [5.5,24.75]:
            p.add('Lavender',x,y,s=1.16)
            p.add('Bush_A',x,y-.9,s=.76)
    for i in range(720):
        y=U(-99,113)
        if 5<y<25 or -11<y<-5:continue
        x=pick([-1,1])*U(2.82,3.49)
        p.add(pick(['GrassTuft','WeedTuft','TallGrassDry','Wildflowers']),x,y,s=U(.5,1.12))
    for x,y in [(-43,3),(-45,-3.4),(-31,-12),(-47,-12),(-42,15),(7.2,15.3),(6.76,15),(7,18.8),(6,19),(8,18.5),(-9,-105),(-8,-105)]:
        p.add('Crate',x,y,H(x,y)+.13,s=1.1)
    return await p.finish(),save()
def kstations():
    g=Geo('B03  Kitchen and serving pass','Trattoria','Stone',True)
    slots=[(-23.26,15.23,0),(-25.66,12.44,0),(-26.6,8.77,0),(-22.21,11.5,0),(-25,15.23,0),(-31.1,12.25,0),(-27.44,12.44,0),(-28.66,8.77,0),(-22.21,11.5,2),(-24.55,8.77,0),(-31.1,14.52,0),(-25.01,15.76,2),(-26.56,10.74,0),(-22.21,11.5,0),(-24.28,12.44,0),(-27.19,15.23,0),(-30.73,8.87,0)]
    for idx,(x,y,z) in enumerate(slots,1):
        if idx in (9,12):box(g,x,y,z,.48 if idx==9 else 2.67,2.8 if idx==9 else .23,.18,brass)
        elif idx in (13,14,15):pass  # NPC positions and the shared upgrade at the pass have no new counter.
        elif idx in (6,11):
            tower(g,x,y,.12,.78,.78,1.04,stone)
            tower(g,x,y,1.16,.78,.23,.77,clay,18)
        elif idx==4:box(g,x,y,.94,1.01,3,.11,oak)
        else:
            box(g,x,y,.11,1.49,1,.69,green)
            box(g,x,y,.8,1.59,1.06,.1,slate if idx in (1,5,16) else oak)
        label='KIT_K%02d'%idx
        if not any(a.get_actor_label()==label for a in S.get_all_level_actors()):
            place(u.TargetPoint,label,'Trattoria/Slots',(x,y,z+.12))
    for i in range(6):
        dining(g,-19.57+3.62*(i%3),22.33+4.11*(i//3),.14)
    return g.done()
def detail():
    g=Geo('B04  Shopfront, steps and railings','Trattoria','Stone',True)
    for y in [22.35,26.5]:
        frame(g,y,1.05)
    for x in [-20.21,-17.61,-14.78,-12.17]:
        for z in [4.63]:
            box(g,x,7.93,z,1.18,.18,1.51,glass)
            for k in [-1,1]:box(g,x+.865*k,7.88,z,.46,.16,1.52,green)
            box(g,x,7.86,z-.13,1.43,.33,.14,stone)
    for j in range(2):
        yy=16.72+1.74*j
        for x in [-6.22,-5.69]:box(g,x,yy,0,.125,.1,1.08,oak)
        box(g,-6,yy,.34,.78,.14,.16,oak)
    box(g,-5.92,17.56,.5,.8,2.26,.13,oak)
    for z in [.78,1.02]:box(g,-6.26,17.56,z,.12,2.26,.19,oak)
    for x in (-6.82,-6.32):
        for y in (11.44,12.27):box(g,x,y,.1,.085,.11,1.34,oak)
    box(g,-6.42,11.86,.33,.09,1,1.08,ink)
    for i in range(6):box(g,-6.36,11.88,.48+i*.131,.025,.57 if i%2 else .42,.025,cream)
    for j in range(4):
        yr=20.4+j*2.13
        box(g,-9.77,yr,.12,.28,.33,.5,stone)
    for i in range(3):
        y0=10.5+i*3.47
        for j in range(17):
            y=y0+j*.203
            x=-8.37
            z=5.64-.66*sin(pi*j/16)
            box(g,x,y,z,.037,.223,.038,ink)
            if j%3==0:tower(g,x,y,z-.18,.069,.096,.16,brass,8)
    for y in (10.5,20.69):box(g,-8.37,y,.09,.088,.089,5.57,oak)
    for x,y in [(6.5,15.8),(6.5,18.62)]:box(g,x,y,0,.1,.1,2.6,oak)
    for i in range(12):
        y=15.71+i*.256;col=red if i%2==0 else cream
        g.face([(5.2,y,2.19),(7.77,y,2.79),(7.77,y+.26,2.79),(5.2,y+.26,2.19)],col)
        box(g,5.23,y,1.95,.056,.26,.25,col)
    return g.done()

def adjust_cam(key,eye,at,fov):
    c=find('CAM_V_'+key)
    c.set_actor_location_and_rotation(v(*eye),u.MathLibrary.find_look_at_rotation(v(*eye),v(*at)),False,True)
    prop(c.get_component_by_class(u.CameraComponent),field_of_view=fov)
def finish_air():
    guard()
    c=find('First light').get_component_by_class(u.DirectionalLightComponent)
    prop(c,dynamic_shadow_distance_movable_light=36000.)
    f=find('Coastal haze').get_component_by_class(u.ExponentialHeightFogComponent)
    f.set_fog_density(.029)
    prop(f,fog_inscattering_luminance=u.LinearColor(.113,.202,.29,1),start_distance=3650.)
    adjust_cam('Bay',(-21.4,-.3,4.08),(-54,-55,1.44),86)
    adjust_cam('Piazza',(7.8,6.8,1.76),(-10.35,14.18,3.64),76)
    adjust_cam('Arrival',(58,-98,62),(-7,8,3),79)
    adjust_cam('Estate',(-126,107,91),(-6,-15,0),81)
    bias(2.06)
def sign():
    guard()
    a=place(u.TextRenderActor,'Pest and Pesto  |  fascia','Trattoria',(-9.505,14,3.202))
    c=a.get_component_by_class(u.TextRenderComponent)
    c.set_text('PEST & PESTO')
    c.set_world_size(44.)
    c.set_horizontal_alignment(u.HorizTextAligment.EHTA_CENTER)
    c.set_text_render_color(u.Color(255,211,118,255))
def embed():
    guard()
    r=random.Random(351)
    a=next(a for a in S.get_all_level_actors() if a.get_actor_label().startswith('V_ulmiccava_'))
    c=a.get_component_by_class(u.InstancedStaticMeshComponent)
    new=[]
    for i in range(c.get_instance_count()):
        t=c.get_instance_transform(i,True)
        x,y,z=t.translation.to_tuple()
        x/=100;y/=-100
        if y<-400:continue
        if abs(x)<14 or H(x,y)<10:continue
        slope=[H(x+2,y)-H(x-2,y),H(x,y+2)-H(x,y-2)]
        if math.hypot(*slope)<1.9:continue
        height=r.uniform(1.7,4.6)
        pos=v(x,y,H(x,y)-height*3.4)
        yaw=math.degrees(atan2(-slope[1],slope[0]))+90+r.uniform(-27,27)
        new.append(u.Transform(location=pos,rotation=R(yaw=yaw,pitch=r.uniform(-14,14),roll=r.uniform(-17,17)),scale=V(r.uniform(3,8),3.2,height)))
    assert len(new)>15
    c.clear_instances();c.add_instances(new,False,True,False)
    return len(new)
def ruins():
    g=Geo('K01  Santuario  |  chapel shell and gate','Night quarter','Stone',True)
    rng=random.Random(92)
    x,y=68,64;z=H(x,y)+.23
    box(g,x,y,z-2,13,17,2,0x847569)
    for i in [-1,1]:
        for j in range(9):
            xx=x+i*5.7;yy=y-7+j*1.77
            h=2.2+1.2*sin(j*1.4+i)+rng.uniform(0,1.1)+(3.5 if j>6 else 0)
            box(g,xx,yy,z,.9,1.82,h,0x928375)
            if j%2==0:box(g,xx,yy,z,1.34,1.1,h+.82,0xb59f82)
        box(g,x+3.89*i,y-7,z,4,.98,5.7,0x9e8c7b)
        box(g,x+3.89*i,y+7,z,4,.98,7.3,0x9e8c7b)
    for j in range(17):
        a,b=j*pi/17,(j+1)*pi/17
        ps=[(68+r*cos(t),56.44,z+3.6+r*sin(t)) for t,r in [(a,1.86),(b,1.86),(b,2.72),(a,2.72)]]
        g.face(ps[::-1],tint(stone,1-.12*(j%2)))
    box(g,71.8,70,z,4.12,4.14,10.72,0xb6a487)
    for i in (-1,1):
        box(g,71.8+1.54*i,70,z+10.72,.93,3.85,3.3,stone)
    box(g,71.8,70,z+14,4.24,4.2,.54,0xa59378)
    roof(g,71.8,70,z+14.46,4.15,4.15,2.1,slate,.07)
    box(g,68,68,z,3.7,.44,4.67,0x3d324a)
    for x in [-3.18,3.18]:
        box(g,x,115,H(x,115)-.53,1.05,1.3,5.03,stone)
        roof(g,x,115,4.46,1.16,1.44,1,clay,.16)
    box(g,0,115,4.14,6.13,.45,.44,oak)
    for x in (4.4,7.6):
        for y in [40.5,43.5]:box(g,x,y,0,.17,.17,2.75,oak)
    roof(g,6,42,2.76,3.5,3.24,1,clay)
    box(g,7,42,.42,.61,2.6,.14,oak)
    for i in (-1,1):box(g,7,42+i,.05,.43,.18,.4,oak)
    return g.done()

class Grove:
    def __init__(self,folder):
        self.folder=folder;self.types=defaultdict(list);self.r=random.Random(521+len(folder))
    def add(self,name,x,y,z=None,s=1,yaw=None):
        if z is None:z=H(x,y)-.025
        self.types[name].append((x,y,z,self.r.uniform(0,360) if yaw is None else yaw,s))
    async def finish(self):
        import asyncio
        count=0
        for name,pts in self.types.items():
            count+=batch(name,pts,self.folder,name not in ['GrassTuft','Wildflowers','TallGrassDry','Lavender','grass_medium_02_b'])[0]
            await asyncio.sleep(0)
        return count
async def wild():
    p=Grove('Hills');r=p.r
    for i in range(168):
        x=r.uniform(-224,224);y=r.uniform(-166,210)
        if -133<x<125 and y<88:continue
        for j in range(27):
            xx=x+r.gauss(0,10);yy=y+r.gauss(0,11)
            if -130<xx<122 and yy<88 or abs(xx)<6 or yy<shore(xx)+11:continue
            h=H(xx,yy)
            if h>50:continue
            typ=r.choice(['OliveTree_A','OliveTree_B','LemonTree','Cypress_A','Cypress_B'])
            sz=r.uniform(.55,1.5)
            p.add(typ,xx,yy,h-.42,(sz,sz,sz*r.uniform(.82,1.36)))
    for i in range(360):
        x=r.uniform(-207,207);y=r.uniform(-193,171)
        if abs(x)<133 and y<100 or abs(x)<12 or y<shore(x)+5:continue
        h=H(x,y)
        if h<7:continue
        p.add('ulmiccava_tier_2',x,y,h-6,(r.uniform(4,9),r.uniform(5,9),r.uniform(2,5.7)),r.uniform(-25,25)+(90 if abs(x)>130 else 0))
    for i in range(85):
        side=r.choice([-1,1]);x=r.uniform(41,140)*side;y=shore(x)
        if i<14:
            p.add('SM_Valley_coastal_cliff_02',x,y+4,-6.7,(.9,1.22,r.uniform(.78,1.5)),r.uniform(-22,22)-side*48)
        p.add('SM_Valley_boulder_01',x,y-4,-5.55,r.uniform(.86,4.6))
    for x in [-36,32]:p.add('SM_Valley_coast_rocks_02',x,shore(x)-3,-5.54,.47,0)
    for i in range(190):
        x=r.uniform(-300,300);y=r.uniform(-820,-450);z=-5.55
        if abs(x+290)<125 and abs(y+620)<70:p.add('ulmiccava_tier_2',x,y,z,r.uniform(3,8))
    return await p.finish(),save()

def mill():
    g=Geo('F01  Mulino  |  canvas and chestnut','Farm','Stone',True)
    x,y=-66,-29;z=H(x,y)
    tower(g,x,y,z-1.55,4.35,2.78,13.5,0xffe9c4,24)
    tower(g,x,y,z-1.65,4.45,4.1,2.68,stone,24)
    tower(g,x,y,z+11.7,3.1,3.1,.48,oak,24)
    tower(g,x,y,z+12.1,3.48,.24,3.44,0x8b4531,24)
    tower(g,x,y,z+15.5,.08,.08,1.23,ink,8)
    tower(g,x,y,z+16.7,.22,.06,.36,brass,10)
    for a in range(0,360,45):
        for dz,r in [(4.3,3.67),(8,3.28)]:
            box(g,x+r*cos(radians(a)),y+r*sin(radians(a)),z+dz,.18,.8,1.32,green,a)
    box(g,x+4,y,z,.31,1.62,2.53,oak)
    def xyz(t,d,r,o):
        k=cos(t)*r-sin(t)*o
        return (x+.94*d-.342*k,y+.342*d+.94*k,z+11+sin(t)*r+cos(t)*o)
    for i in range(4):
        a=i*pi*.5+.47
        def blade(r,s,w,b,col,off):
            g.face([xyz(a,off,r,w),xyz(a,off,s,w),xyz(a,off,s,b),xyz(a,off,r,b)],col)
        blade(0,9.65,-.17,.17,oak,4.54)
        blade(1.9,9.37,.13,1.78,cream,4.53)
        blade(1.9,9.48,1.74,1.84,oak,4.55)
        blade(8.54,9.25,.14,1.76,red,4.58)
        for j in range(10):blade(1.92+j*.824,1.99+j*.824,-.33,1.97,oak,4.6)
    for j in range(12):
        a=j*pi/6;b=a+pi/6
        g.face([xyz(0,4.7,0,0),xyz(a,4.7,.61,0),xyz(b,4.7,.61,0)],brass)
    return g.done()
def fence(g,x0,y0,x1,y1,gate='N',height=1.08):
    for a,b,c,d,k in [(x0,y0,x0,y1,'W'),(x1,y0,x1,y1,'E'),(x0,y0,x1,y0,'S'),(x0,y1,x1,y1,'N')]:
        n=math.ceil((c-a+d-b)/2.36)
        if k==gate and n%2==0:n+=1
        for j in range(n+1):
            x=a+(c-a)*j/n;y=b+(d-b)*j/n;z=H(x,y)
            box(g,x,y,z-.09,.143,.143,height+.1,oak)
            if j==n or (k==gate and j==n//2):continue
            dx=(c-a)/n;dy=(d-b)/n
            for zz in [.38,.87]:box(g,x+dx/2,y+dy/2,H(x+dx/2,y+dy/2)+zz,dx+.08,dy+.08,.125,0xa57448)
async def farms():
    g=Geo('E01  Orto and parcels','Farm','Stone',True);p=Grove('Crops');r=p.r
    for x,y,n,m,types in [(-49,-1.5,3,2,['Tomato','Cabbage','Carrot']),(-36,-16.5,4,3,['Cabbage','Tomato','Carrot']),(-52,-16.5,4,3,['Wheat','Corn','Pumpkin']),(-64,-1.5,4,2,['Tomato','Carrot'])]:
        for a in range(n):
            for b in range(m):
                xx=x+(a-(n-1)/2)*2.82;yy=y+(b-(m-1)/2)*3.04
                box(g,xx,yy,.03,2.13,2.21,.21,0x643820)
                for s in [-1,1]:
                    box(g,xx+1.055*s,yy,.02,.099,2.29,.29,oak)
                    box(g,xx,yy+s*1.1,.02,2.11,.098,.29,oak)
                for i in [-1,0,1]:
                    for j in [-1,0,1]:
                        p.add('crop'+types[b%len(types)],xx+i*.64,yy+j*.64,.25,r.uniform(.76,1.04))
        if n==4 and m==3:fence(g,x-6,-22,x+6,-11)
    for y in (-4.8,1.76):
        for z in (.18,2.58):box(g,-64,y,z,12,.15,.136,green)
    for i in range(9):
        xx=-70+i*1.49
        for s in (-1,1):
            box(g,xx,-1.5+s*3.3,.1,.12,.13,2.6,green)
            g.face([(xx-.07,-1.5+s*3.3,2.7),(xx+.07,-1.5+s*3.3,2.7),(xx+.07,-1.5,4.22),(xx-.07,-1.5,4.22)],green)
    box(g,-64,-1.5,4.22,12,.15,.16,green)
    for y in [31,33.5,36,38.5,41,43.5,46,52,54.5,57,59.5,62,64.5,67]:
        for x in [-100,-82]:
            z=H(x,y)
            for dx in range(-8,9,4):box(g,x+dx,y,H(x+dx,y)-.18,.14,.14,1.94,oak)
            for i in range(16):
                xx=x-7.5+i
                p.add('Bush_A',xx,y,H(xx,y)+.36,(.88,.48,.74),0)
        if y==46:
            for i in range(-106,-71,4):p.add('StoneWall',i,49.2,H(i,49.2)-.55,(1,1,1.94),90)
    n=g.done()
    g=Geo('I01  Pens pasture and market','Homestead','Stone',True)
    p.add('Farmhouse',17,18,0,(1,1,.95),90)
    p.add('SellStand',6.24,17,.07,1.24,0)
    for x0,x1,y0,y1,k in [(10,18,-5,3,'S'),(22,34,-5,5,'S'),(40,68,-5,7,'S'),(12,26,-24,-11,'N'),(30,46,-28,-11,'N'),(52,66,-23,-11,'N'),(50,66,-40,-29.5,'N'),(72,116,-40,20,'W')]:
        fence(g,x0,y0,x1,y1,k)
    for x,y,w,d,h in [(14,.83,3,2.7,2),(25,2,3.5,3.5,2.22),(47,1,14,12,4),(16,-21,6,4,2.6),(59,-19,12,7.8,3.9),(42.5,-25,3,2.5,1.9),(54,-37,5,3.4,2.1)]:
        cottage(g,x,y,.04,w,d,h,0xd7ad77)
    for i in range(6):
        x=29+3.4*i
        for j in range(3):box(g,x,23,.21+.32*j,1,.79,.31,[cream,brass,0xbc773a][j])
        box(g,x,23,1.18,1.14,.98,.14,green)
    for i in range(14):p.add('HayBale',r.uniform(56,66),r.uniform(2,5),s=r.uniform(.64,1))
    for x,y in [(77,-33),(80,13),(108,8),(91,-21),(102,-18),(71,-6)]:
        p.add('OliveTree_B',x,y,s=1.34)
    tower(g,37.5,-18.6,.04,5.25,5,.13,0x36aab1,30)
    for i in range(26):p.add('Rock_B',37.5+5.06*cos(i*pi/13),-18.6+5.06*sin(i*pi/13),s=r.uniform(.71,1.7))
    return n,g.done(),await p.finish(),save()
def quay():
    g=Geo('M01  Molo and turning square','Waterfront','Stone',True)
    paving(g,0,-104,-4.26,18,8)
    for i in range(82):
        box(g,0,-108.1-.45*i,-4.54,4.22,.442,.29,tint(0xa06b44,.91+.1*sin(3.64*i)))
        if i%8==0:
            for x in (-2,2):tower(g,x,-108.1-.45*i,-9.5,.19,.158,5.94,oak,9)
    box(g,0,-144.5,-4.55,20,3.6,.3,0x99532f)
    for x in [-13,14]:cottage(g,x,-101,-4.22,8,6,3.35,cream,clay if x<0 else green)
    for x,y,s in [(-65,-189,1.2),(42,-241,1.4),(19,-213,.88),(-165,-303,2),(-23,-139,.66)]:
        tower(g,x,y,-5,.105,.086,12*s,oak,7)
        g.face([(x+.24,y,-4+s*1.3),(x+s*4.6,y-.48,-4+s*1.7),(x+.24,y,-5+s*11.72)],cream)
        g.face([(x-.23,y,-4+s*2.2),(x-.26,y,-5+s*10.32),(x-s*3.1,y,-4+s*1.65)],0xf6a449)
        box(g,x,y,-5.2,s*9,s*2,1.17*s,green)
        box(g,x,y,-5+1*s,s*9.5,s*2.06,.28,cream)
    return g.done()
async def planted():
    p=Grove('Country');r=p.r
    for x in [-120,-113,-106,-99,-92,-85]:
        for y in [-26,-19,-13,-2,4,9]:
            p.add(r.choice(['OliveTree_A','OliveTree_B','LemonTree']),x+r.uniform(-.9,.9),y+r.uniform(-.8,.8),s=r.uniform(.87,1.26))
    for i in range(90):
        x=r.uniform(-120,115);y=r.uniform(-98,77)
        if (abs(x)<10 or y>0 or y> -44 and abs(x)<75 or abs(x)>71 and y> -45 or y< -89):continue
        for j in range(r.randint(2,5)):
            xx,yy=x+r.gauss(0,3),y+r.gauss(0,3)
            if abs(xx)<9 or (xx<0 and xx>-55 and yy<-36):continue
            p.add(r.choice(['OliveTree_A','OliveTree_B','Cypress_B','LemonTree']),xx,yy,s=r.uniform(.7,1.3))
    for side in [-1,1]:
        for y in range(48,116,8):p.add('Cypress_B',side*r.uniform(4.6,6.4),y,s=r.uniform(.69,1.18))
        for y in [-89,-77,-65,-53,-41,-29]:p.add('Cypress_A',side*r.uniform(4.6,5.5),y,s=r.uniform(.67,1))
        for y in [35,48,62,75,82,90]:
            for x in range(14,124,9):
                xx=x*side
                if side<0 and ((x>64 and y<76) or x<57 and y<40 or abs(y-69)<4):continue
                if side>0 and abs(.76*(xx-18)+26-y)<8 or 50<xx<82 and 51<y<77:continue
                p.add(r.choice(['OliveTree_B','OliveTree_A','Cypress_A','LemonTree']),xx,y+r.uniform(-3,3),s=r.uniform(.73,1.36))
    for x,y in [(-70,-25),(-73,-24),(-64,-37),(-73,-36),(-80,-40),(-82,-43),(-56,22),(-74,19),(72,12),(89,-32),(110,-8),(69,21)]:
        p.add('Cypress_A',x,y,s=r.uniform(.68,1.2))
    for x,y in [(-43.2,13)] :p.add('Well',x,y,.09,1,0)
    for x,y in [(-36,6),(-44,16),(-45.8,5),(-57,15),(-56,31),(-29,34),(9,32),(21,27),(11,8),(-10,34),(-5,-2),(-7,-1)]:
        p.add(r.choice(['OliveTree_A','LemonTree']),x,y,s=r.uniform(.9,1.32))
    for x,y in [(-9.25,12.63),(-9.25,15.38),(-9.31,19.25),(-9.34,8.61),(-9.25,13.2),(-9.25,14.75),(-9.25,14),(-15,.5),(-27,.45),(-23,.45),(-19,.45)]:
        p.add('PotGeranium',x,y,4.37 if 12.9<y<15 else .09,1.16)
    for i in range(44):
        x=r.uniform(-31.4,-14.55);y=r.choice([.49,7.52]) if i<27 else r.uniform(.8,7)
        p.add('Bush_B',x,y,3.36,(1.08,.78,.47))
    for x in [-31,-27,-23,-19,-15]:
        for i in range(5):p.add('Bush_A',x,.44,.42+i*.65,(.32,.28,.8))
    for x in [-4.2,4.2]:
        for y in range(-92,-12,4):
            if r.random()<.76:p.add('StoneWall',x,y,s=.98,yaw=0)
    for x in range(-120,-31,4):
        if x>-61:continue
        p.add('StoneWall',x,-10.6,s=.98,yaw=90)
    return await p.finish(),save()
def ground():
    def green(x,y,z,f):
        m=.56*noise(x/22,y/17)+.28*noise(x/5,y/6)+.16*noise(x/1.5,y/1.5)
        c=mix(0x436440,0xb3b85e,m)
        if -65<y<15 and x<-19:c=mix(c,0xc6a54e,.6*noise(x/14,y/16))
        c=mix(c,0x426c48,smooth((z-3)/26)*.86)
        c=mix(c,0x7c7570,(.85-f)*2.1)
        c=mix(c,0xe5c38b,(14-y+shore(x))/8)
        return tint(c,.95+.07*noise(x,y))
    xs=[*range(-300,-148,4),*range(-148,149,2),*range(152,301,4)]
    ys=[*range(-302,-118,4),*range(-118,129,2),*range(132,301,4)]
    n=grid(Geo('A01  Limestone valley','Land','Leaf',True),xs,ys,H,green)
    if A.does_asset_exist(MAT+'/M_V_Field'):
        find('A01  Limestone valley').get_dynamic_mesh_component().set_material(0,A.load_asset(MAT+'/M_V_Field'))
    return n
def sea():
    def water(x,y,z,f):
        d=shore(x)-y
        c=mix(0x51ced0,0x0e859e,(d-1)/42)
        c=mix(c,0x215989,(d-50)/180)
        return tint(c,1+.045*sin(1.8*y+.24*x)+.03*sin(4*y-.86*x))
    xs=[-14000,-3100,-1200,-720,-510,*range(-360,361,4),510,720,1200,3100,14000]
    ys=[-14000,-4000,-1500,-950,-740,-550,-470,-410,-375,*range(-360,-74,2)]
    return grid(Geo('A02  Gulf of limone','Land','Wave',False,False),xs,ys,lambda x,y:-5+.043*sin(x*.18+1.2*y)+.018*sin(y*2.8-.28*x),water)
def peaks():
    rng=random.Random(21)
    def high(x,y):
        d=max(abs(x)-216,y-190)
        h=min(1,smooth(d/205))
        n=sin(.012*x+.014*y)+.66*cos(.035*x-.016*y)+.29*sin(.052*x+.067*y)+.14*cos(.17*x-.08*y)
        return (20+h*(109+56*n+40*cos(.027*x+.006*y)+rng.uniform(-8,8)))*smooth((y+380)/235)-12
    def rock(x,y,z,f):
        c=mix(0x657e74,0x697181,.9-f+.18*sin(.086*y))
        return mix(c,0xd5d3c6,(z-172)/52+f-.68)
    land=grid(Geo('A03  Serrated watershed','Land','Peak',False,False),range(-940,941,10),range(-395,906,10),lambda x,y:high(x,y) if max(abs(x)-193,y-156)>0 else -19,rock,14,2.8)
    def archipelago(x,y):
        def island(cx,cy,w,d,height):
            return height*(1-((x-cx)/w)**2-((y-cy)/d)**2)*(.78+.15*sin(.03*x+.05*y)+.115*sin(.106*x+.03*y)+rng.uniform(-.075,.075))
        return max(-20,island(-291,-635,145,89,94),island(228,-549,85,48,58),island(-602,-796,158,86,155),island(536,-825,236,123,160),island(-93,-476,36,21,28))
    return land,grid(Geo('A04  The outer islands','Land','Peak',False,False),range(-840,841,8),range(-980,-390,6),archipelago,rock,36,1.8)
def strip(g,a,b,w,dh=.063):
    x,y=a;dx,dy=b[0]-x,b[1]-y;d=math.hypot(dx,dy)
    n=math.ceil(d)
    for i in range(n+1):
        for j in range(5):
            u0=x+dx*i/n-dy*(j/4-.5)*w/d;v0=y+dy*i/n+dx*(j/4-.5)*w/d
            g.vert((u0,v0,H(u0,v0)+dh),(0,0,1),0xffffff,(i*d/n/3,j*w/12))
            if i and j:
                k=len(g.p)-1
                g.t.extend((u.IntVector(k-6,k-1,k),u.IntVector(k-6,k,k-5)))
ROUTES=[((0,-103),(0,115),5,.055),((-125,-8),(72,-8),4,.075),((-40,-6),(-40,3),4,.09),((18,26),(68,64),2.5,.14),((-45,16.5),(-45,28.9),1.92,.105),((-45,28),(-69,28),2.25,.11),((-68,27),(-68,45),2,.117),((0,69.5),(-75,69.5),2,.115),((-60,-8),(-66,-29),2.6,.105)]
def roads():
    g=Geo('A05  Strada and tracks','Routes','M_Ground091',True,False)
    for a,b,w,z in ROUTES:
        strip(g,a,b,w,z)
    return g.done()
async def landscape():
    guard()
    stats=[]
    for func in (ground,sea,peaks,roads):
        stats.append(func())
        await __import__('asyncio').sleep(0)
    point('Arrival')
    return stats,save()

async def render(label,w=1920):
    import asyncio
    guard()
    camera=find('CAM_V_'+label)
    lens=camera.get_component_by_class(u.CameraComponent)
    world=E.get_editor_world()
    dest=pe.ROOT/'Saved'/'Shots'/('Valley_'+label+datetime.now().strftime('_%Y%m%d_%H%M%S_%f.png'))
    dest.parent.mkdir(exist_ok=True,parents=True)
    rt=u.RenderingLibrary.create_render_target2d(world,w,w*9//16,u.TextureRenderTargetFormat.RTF_RGBA8,u.LinearColor(0,0,0,1))
    a=S.spawn_actor_from_class(u.SceneCapture2D,camera.get_actor_location(),camera.get_actor_rotation(),True)
    try:
        c=a.get_component_by_class(u.SceneCaptureComponent2D)
        prop(c,capture_every_frame=False,capture_on_movement=False,always_persist_rendering_state=True,
          fov_angle=lens.get_editor_property('field_of_view'),post_process_settings=lens.get_editor_property('post_process_settings'),
          capture_source=u.SceneCaptureSource.SCS_FINAL_COLOR_LDR,texture_target=rt)
        for i in range(6):
            c.capture_scene()
            await asyncio.sleep(0)
        u.RenderingLibrary.export_render_target(world,rt,dest.parent.as_posix(),dest.name)
        # Some UE exports include unused buffer capacity after the PNG datastream.
        # Keep only the original PNG chunks through the IEND checksum.
        with dest.open('r+b') as stream:
            if stream.read(8) != b'\x89PNG\r\n\x1a\n':
                raise ValueError('Unexpected render format')
            while True:
                header=stream.read(8)
                if len(header)!=8:raise ValueError('Incomplete frame')
                size=int.from_bytes(header[:4],'big')
                stream.seek(size+4,1)
                if header[4:]==b'IEND':
                    if stream.tell()>dest.stat().st_size:raise ValueError('Truncated frame')
                    stream.truncate()
                    break
    finally:S.destroy_actor(a)
    return str(dest)

def bias(b):
    for a in S.get_all_level_actors():
        if a.get_actor_label().startswith('CAM_V_'):
            c=a.get_component_by_class(u.CameraComponent)
            p=c.get_editor_property('post_process_settings')
            prop(p,auto_exposure_bias=b)
            prop(c,post_process_settings=p)

def air():
    guard()
    bias(2.34)
    c=find('Valley air').get_component_by_class(u.SkyAtmosphereComponent)
    prop(c,sky_luminance_factor=u.LinearColor(3.3,4.1,4.5,1))
    f=find('Coastal haze').get_component_by_class(u.ExponentialHeightFogComponent)
    f.set_fog_density(.0175)
    f.set_fog_height_falloff(.028)
    prop(f,fog_inscattering_luminance=u.LinearColor(.132,.245,.37,1),start_distance=4500.)
    find('Sea bounce').get_component_by_class(u.SkyLightComponent).recapture_sky()

# Dimensions in metres. The box helper takes a base elevation and plan centre.
wall=0xf3d6a6; clay=0xc0633d; oak=0x77412b; ink=0x402823; green=0x1f5e58; brass=0xe1a548
cream=0xffedc4; red=0xb5332d; stone=0xb99b7d; slate=0x536067; glass=0x273a43
def box(g,x,y,z,w,d,h,col,ang=0):
    t=radians(ang);s=sin(t);c=cos(t)
    p=[(x+i*c-j*s,y+j*c+i*s,z+k) for k in (0,h) for i,j in [(-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2)]]
    for face in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):g.face([p[i] for i in face],col)
def tower(g,x,y,z,r,top,h,col,n=16):
    def layer(z,r):return [(x+r*cos(i*2*pi/n),y+r*sin(i*2*pi/n),z) for i in range(n)]
    p=layer(z,r);q=layer(z+h,top)
    for i in range(n):g.face([p[i-1],p[i],q[i],q[i-1]],col)
    g.face(q,col)
def roof(g,x,y,z,w,d,h,colour=clay,hip=.58):
    w+=.96;d+=.96
    a,b,c,d0=[(x+i*w/2,y+j*d/2,z) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
    l=(x-w*hip/2,y,z+h);r=(x+w*hip/2,y,z+h)
    for ids,f in [([a,b,r,l],1),([b,c,r],.88),([c,d0,l,r],.91),([d0,a,l],1.06)]:g.face(ids,tint(colour,f))
    box(g,x,y,z-.2,w,d,.18,oak)
    box(g,x,y,z-.055,w+.07,d+.07,.09,tint(colour,.78))
    box(g,x,y,z+h-.06,w*hip+.16,.24,.2,tint(colour,.78))
    n=int(w/.31)
    for i in range(n):
        t=(i+.5)/n-.5
        for side in (-1,1):
            xx=x+t*w;zz=z+.038
            k=min(1,(.5-abs(t))*2/(1.001-hip))
            yy=y+side*d/2
            g.face([(xx-.052,yy,zz),(xx+.052,yy,zz),(xx+.052,yy-side*k*d/2,zz+k*h),(xx-.052,yy-side*k*d/2,zz+k*h)],tint(colour,.82+.13*sin(i)))
def cottage(g,x,y,z,w,d,h,col=wall,tile=clay):
    box(g,x,y,z-.24,w,d,h+.24,col);box(g,x,y,z-.25,w+.14,d+.14,.68,stone)
    roof(g,x,y,z+h,w,d,min(d*.23,2.4),tile)
    box(g,x,y-d/2-.04,z,1.45,.12,2.46,green)
    for i in [-1,1]:
        if w>5:
            box(g,x+w*.29*i,y-d/2-.06,z+1,w*.13,.15,1.25,glass)
            box(g,x+w*.29*i,y-d/2-.09,z+.93,w*.16,.26,.11,cream)
        box(g,x+i*(w/2+.04),y,z+.92,.14,1.25,1.34,green)
    if d>5:
        box(g,x-.27*w,y+.23*d,z+h-.6,.65,.68,2.64,wall)
        box(g,x-.27*w,y+.23*d,z+h+1.9,.85,.84,.24,tile)
def paving(g,x,y,z,w,d):
    box(g,x,y,z-.15,w,d,.15,0x987f6a)
    rng=random.Random(198)
    nx,ny=round(w/.85),round(d/.56)
    for j in range(ny):
        for i in range(nx):
            x0=x-w/2+i*w/nx;y0=y-d/2+j*d/ny
            g.face([(x0+.01,y0+.012,z+.006),(x0+w/nx-.01,y0+.012,z+.006),(x0+w/nx-.01,y0+d/ny-.012,z+.006),(x0+.01,y0+d/ny-.012,z+.006)],tint(0xd5bc99,rng.uniform(.87,1.06)))
def frame(g,y,z):
    box(g,-9.955,y,z, .14,1.26,1.67,cream)
    box(g,-9.86,y,z+.1,.09,1.02,1.46,glass)
    box(g,-9.8,y,z+.11,.06,.055,1.46,oak)
    box(g,-9.8,y,z+.8,.06,1.03,.055,oak)
    for i in (-1,1):
        box(g,-9.88,y+.84*i,z+.1,.135,.49,1.46,green)
        for j in range(10):box(g,-9.79,y+.84*i,z+.22+j*.13,.04,.39,.05,0x34736b)
    box(g,-9.82,y,z-.06,.48,1.5,.16,stone)
    box(g,-9.82,y,z+1.64,.34,1.46,.135,stone)
def arch(g,x,y,z,r,thick,depth,col):
    for i in range(15):
        a,b=pi*i/15,pi*(i+1)/15
        def arc(dx):
            return [(x+dx,y+rr*cos(t),z+rr*sin(t)) for t,rr in ((a,r),(a,r+thick),(b,r+thick),(b,r))]
        p,q=arc(depth/2),arc(-depth/2)
        g.face(p,tint(col,1-.04*(i%2)));g.face(q[::-1],col)
        for k in range(4):g.face([p[k-1],q[k-1],q[k],p[k]],col)
def dining(g,x,y,z):
    tower(g,x,y,z,.14,.105,.72,oak,8);tower(g,x,y,z+.69,.68,.68,.07,cream)
    tower(g,x,y,z+.76,.09,.12,.19,0x569790,7)
    for i in range(4):
        a=i*pi/2
        dx,dy=cos(a),sin(a)
        box(g,x+dx*.92,y+dy*.92,z+.4,.45,.45,.08,oak)
        box(g,x+dx*1.13,y+dy*1.13,z,.07,.43,.93,green,90*i)
        box(g,x+dx*.73,y+dy*.73,z,.055,.42,.42,oak,90*i)
def villa():
    g=Geo('B01  Trattoria  |  Sala and pantry','Trattoria','Stone',True)
    box(g,-21,14,-.2,22,12,.29,0xd7aa82)
    def wx(x,y0,y1,h=4,z=.09):box(g,x,(y0+y1)/2,z,.24,y1-y0,h-z,wall)
    def wy(y,x0,x1,h=4):box(g,(x0+x1)/2,y,.09,x1-x0,.24,h-.09,wall)
    wx(-10.12,8,13.2,7);wx(-10.12,14.8,20,7);wx(-10.12,13.2,14.8,7,2.5)
    for a,b in [(8,9.35),(10.95,17.2),(18.8,20)]:wx(-31.88,a,b)
    for a,b in [(8,10),(13,13.8),(15.4,20)]:wx(-22,a,b)
    wx(-22,10,13,1.05);wx(-22,10,13,4,2.36);wx(-22,13.8,15.4,4,2.49)
    wy(16,-32,-31.3);wy(16,-29.7,-22)
    wy(8.12,-32,-17);wy(8.12,-15.4,-10)
    wy(19.88,-32,-17.2);wy(19.88,-14.8,-10)
    box(g,-16,14,3.88,12,12,3.12,wall)
    box(g,-27,14,3.83,10,12,.17,stone)
    for x in [-31.88,-22.12]:wx(x,8,20,5.1,4)
    for y in [8.12,19.88]:box(g,-27,y,4,9.96,.23,1.1,wall)
    box(g,-30.5,14.5,4,1.05,1.1,3.05,wall)
    box(g,-30.5,14.5,6.95,1.32,1.34,.24,clay)
    roof(g,-16,14,7,12,12,2.4,hip=.19)
    for y in [10.1,17.9,14]:
        frame(g,y,4.41)
        if y!=14:frame(g,y,.96)
    for y in [8.17,19.83]:
        for i in range(17):box(g,-10.04,y,.12+i*.395,.31,.67 if i%2==0 else .46,.373,stone)
    for y in [13.03,14.97]:box(g,-9.97,y,.08,.52,.3,1.69,stone)
    arch(g,-9.97,14,1.72,.8,.32,.52,stone)
    for y in [10.57,17.43]:box(g,-9.965,y,.06,.24,5.14,.43,stone)
    for y in [12.43,15.57]:
        box(g,-9.63,y,2.22,.72,.07,.09,ink)
        box(g,-9.35,y,1.78,.28,.26,.41,brass)
        box(g,-9.35,y,2.16,.39,.38,.125,ink)
    box(g,-9.79,14,2.99,.35,4.42,.85,ink)
    box(g,-9.58,14,3.03,.08,4.23,.76,green)
    for z in [3.055,3.735]:box(g,-9.53,14,z,.05,4.16,.045,brass)
    box(g,-9.56,14,4.15,1.14,4.5,.22,stone)
    for i in range(17):box(g,-9.04,12+i*.25,4.36,.047,.047,.84,ink)
    box(g,-9.04,14,5.18,.085,4.15,.08,ink)
    for i in range(11):
        for y in [10.14,17.86]:
            yy=y-1.11+i*.22
            col=red if i%2==0 else cream
            g.face([(-10,yy,3.09),(-8.98,yy,2.7),(-8.98,yy+.22,2.7),(-10,yy+.22,3.09)],col)
            box(g,-8.99,yy+.11,2.49,.045,.22,.215,col)
    for i in range(6):dining(g,-19.5+3.65*(i%3),10.5+6.7*(i//3),.105)
    n=g.done()
    g=Geo('B02  Piazzetta and vine pergola','Trattoria','Stone',True)
    paving(g,-6.25,15,.082,7.5,18);paving(g,-23,4,.09,18,8)
    for x in (-31,-27,-23,-19,-15):
        for y in (.43,7.61):
            box(g,x,y,0,.24,.24,3.34,oak);box(g,x,y,0,.45,.45,.53,stone)
        box(g,x,4,3.19,.24,8,.18,oak)
    for y in [.43,7.61]:box(g,-23,y,3.01,17.7,.23,.25,oak)
    for i in range(33):box(g,-31.7+i*.54,4,3.38,.095,7.98,.112,oak)
    for i in range(6):dining(g,-27.6+5.6*(i%3),2.08+3.8*(i//3),.105)
    for i in range(20):box(g,-31,1+.34*i,.09,1.52,.345,.196*(i+1),stone)
    for j in range(4):
        box(g,-29.5+1.95*j,12.9,4,.92,5.3,.44,clay)
        dining(g,-28.7+1.7*j,17.7,4)
    return n,g.done()
def service():
    g=Geo('C01  Cortile and workrooms','Courtyard','Stone',True)
    paving(g,-43,14,.077,22,24)
    for x,y,w,d in [(-54,14,.31,24),(-43,26,22,.3),(-48,2,12,.3),(-35,2,6,.3),(-32,5,.3,6),(-32,23,.3,6)]:
        if y==26:
            for a,b in [(-54,-46),(-44,-32)]:box(g,(a+b)/2,26,0,b-a,.3,2.2,wall)
            continue
        box(g,x,y,0,w,d,2.2,wall);box(g,x,y,2.2,w+.15,d+.14,.125,clay)
    for x,y,w,d,h in [(-50,22,8,8,3.6),(-50,12,8,8,3.6),(-40,23,8,6,3.3),(-49,34,10,8,3.7),(-16,24.5,12,9,4)]:
        cottage(g,x,y,.09,w,d,h)
    return g.done()
