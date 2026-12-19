"""Local material studies and baked placement data for the valley."""
import json, math
import unreal as u
import valley as v
import valley_ridge as r
import valley_backdrop as b
import valley_flora as p
A,MEL=b.A,b.MEL
DIR=b.ROOT/'SourceArt'/'Valley'/'Surface'
DST='/Game/Valley/Surface'
ROCKS={key for key,(_,kind) in p.f.ASSETS.items() if kind=='rock'}


def scans():
    for group in ('Backdrop/Scatter','Flora/Talus','Flora/Scree'):
        for a,c in p.old(group,('SC_','Flora_')):
            key=c.get_material(0).get_name().split('_')[-1]
            if key in ROCKS:yield a,c,key


def export():
    v.guard()
    assert not v.E.get_game_world()
    DIR.mkdir(exist_ok=True,parents=True)
    rocks,trees=[],[]
    for a,c,key in scans():
        if str(a.get_folder_path())=='Valley/Flora/Scree':continue
        bb=c.get_editor_property('static_mesh').get_bounding_box()
        for i in range(c.get_instance_count()):
            t=c.get_instance_transform(i,True)
            origin=t.translation
            if max(abs(origin.x),abs(origin.y))>32300:continue
            center=u.MathLibrary.transform_location(t,(bb.min+bb.max)*.5)
            size=bb.max-bb.min
            rocks.append([center.x/100,center.y/100,size.x*t.scale3d.x/200,size.y*t.scale3d.y/200,
                          math.radians(t.rotation.rotator().yaw)])
    for group in ('Flora/Aleppo','Flora/Ridgetop','Flora/Macchia','Flora/Copse','Country','Crops'):
        for a,c in p.old(group,('Flora_','V_Olive','V_Lemon')):
            bb=c.get_editor_property('static_mesh').get_bounding_box()
            for i in range(c.get_instance_count()):
                t=c.get_instance_transform(i,True)
                trees.append([t.translation.x/100,t.translation.y/100,(bb.max.z-bb.min.z)*t.scale3d.z/100])
    z=[[v.H(x,y) for x in r.XS] for y in r.YS]
    (DIR/'placements.json').write_text(json.dumps(dict(x=r.XS,y=r.YS,z=z,rocks=rocks,trees=trees)))
    return len(rocks),len(trees), min(map(min,z)),max(map(max,z))

def masks():
    v.guard()
    paths=b._import([DIR/'T_V_Footprint.png',DIR/'T_V_Watershed.png'],DST)
    for path in paths:
        t=u.load_asset(path)
        v.prop(t,srgb=False,compression_settings=u.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP if 'Footprint' in path else u.TextureCompressionSettings.TC_MASKS)
        A.save_loaded_asset(t)
    return paths


class Graph(b.G):
    def add(self,a,b):
        return self.op(u.MaterialExpressionAdd,a,self.k(b) if isinstance(b,(float,int)) else b)
    def sub(self,a,b):
        return self.op(u.MaterialExpressionSubtract,a,self.k(b) if isinstance(b,(float,int)) else b)
    def mul(self,a,b):
        return self.op(u.MaterialExpressionMultiply,a,self.k(b) if isinstance(b,(float,int)) else b)
    def sat(self,x):return b.self_sat(self,x)
    def rgb(self,x):return self.mask(x,'rgb','RGBA')
    def area(self,xy):
        uv=self.add(self.mul(xy,1/60800.),.5)
        mask=self.tex(DST+'/T_V_Footprint',uv,'linear')
        edge=self.e(u.MaterialExpressionAbs)
        self.c(xy,edge)
        inner=self.op(u.MaterialExpressionMax,self.mask(edge,'r'),self.mask(edge,'g'))
        inside=self.sat(self.mul(self.sub(self.k(30000.),inner),.0008))
        return mask,inside
    def sample(self,key,uv):
        return self.rgb(self.tex(b._find('/Game/Valley/Fab/'+key,'BaseColor'),uv))
    def color(self,name,val):
        return self.col(name,val,'Surface')

def valley(base,xy,col,moss,gravel,rock,steep,outer,nz):
    g=Graph(base.m)
    mask,inside=g.area(xy)
    shade=g.mul(g.mask(mask,'r'),inside)
    bed=g.mul(g.mask(mask,'g'),inside)
    grains=g.sample('IcelandicGroundGravel',g.mul(xy,1/316.))
    dirt=g.mul(grains,g.color('Earth',(.57,.65,.63)))
    patches=g.sample('IcelandicMoss',g.mul(xy,1/3180.))
    breakup=g.sat(g.mul(g.mask(patches,'g'),4.2))
    low=g.mul(col,g.color('Cool turf',(.66,.85,.93)))
    low=g.mul(low,g.add(g.mul(breakup,.48),.77))
    # Rocks expose shallow soil outward from the contact edge, even on flat valley ground.
    grit=g.sat(g.mul(g.add(g.add(bed,g.mul(g.mask(grains,'r'),.74)),g.mul(breakup,-.22)),1.24))
    litter=g.lerp(dirt,moss,g.mul(breakup,.65))
    low=g.lerp(low,litter,g.mul(grit,.79))
    slope=g.sat(g.mul(g.sub(g.k(.975),nz),4.3))
    low=g.lerp(low,g.lerp(gravel,rock,g.mul(slope,.47)),g.mul(g.mul(slope,g.sub(g.k(1.),outer)),g.mul(breakup,.82)))
    # Break up the previously uniform distant grass wall with actual exposed strata.
    high=g.lerp(moss,rock,g.sat(g.add(steep,g.mul(slope,breakup))))
    low=g.lerp(low,high,g.mul(outer,.26))
    return g.mul(low,g.sub(g.k(1.),g.mul(shade,g.p('Root shade',.72))))


def alpine(base,wp,uv,mB,col,snow,rk):
    g=Graph(base.m)
    t=g.tex(DST+'/T_V_Watershed',uv,'masks')
    ridges,basins,edges=[g.mask(t,k) for k in 'rgb']
    exposed=g.mask(t,'a','RGBA')
    wear=g.mask(mB,'g')
    # Oblique secondary projection. Break the horizontal repeats in the limestone.
    xy=g.mask(wp,'rg')
    alt=g.mask(wp,'b')
    diag=g.add(g.mul(xy,1/31700.),g.mul(alt,1/45500.))
    stone=g.sample('IcelandicGroundGravel',diag)
    stone=g.mul(stone,g.color('Pale veins',(.75,.83,.89)))
    face=g.sat(g.add(g.mul(rk,.88),g.mul(exposed,.45)))
    col=g.lerp(col,stone,g.mul(face,g.add(g.mul(edges,.38),.08)))
    shade=g.add(g.mul(ridges,1.14),.48)
    shade=g.mul(shade,g.sub(g.k(1.),g.mul(basins,.48)))
    shade=g.mul(shade,g.sub(g.k(1.),g.mul(wear,.16)))
    col=g.mul(col,shade)
    return col,g.sat(g.mul(snow,g.add(g.mul(edges,.37),.83)))


def parameters(key,params):
    if key=='MI_V_Backdrop':
        params.update(RockTile=29700.,NormalStrength=.47,RockTint=(.56,.70,.77),
                      HighRockTint=(.85,.95,1.08),WetDarken=.79,FlowStrength=.55)
    elif key=='MI_V_Bosco':
        params.update(RockSlope=.625,RockTile=22700.,MossTile=3940.,HillsLift=.31,
                      RockTint=(.55,.69,.79))
    else:
        params.update(RockSlope=.84,RockTile=4790.,MossTile=795.,HillsLift=.31,MeadowLift=.36,
                      RockTint=(.54,.69,.72),GravelTint=(.65,.72,.78))
        params['Root shade']=.28
        params['Earth']=(1.24,1.48,1.32)
        params['Cool turf']=(.76,.93,1.)
    return params


def build_ground():
    v.guard()
    import valley_surface as surface
    return b.hills_material(False,r.DEST,'M_V_Terraces',surface)


def build_peaks():
    v.guard()
    import valley_surface as surface
    return b.material(r.DEST,'M_V_Watershed',surface)


def ground():
    v.guard()
    assert A.does_asset_exist(r.MAT+'M_V_Terraces')
    for name,parent in [('MI_V_Bosco','M_V_Terraces'),('MI_V_Slopes','M_V_Terraces')]:
        mi=u.load_asset(r.MAT+name)
        MEL.set_material_instance_parent(mi,u.load_asset(r.MAT+parent))
        MEL.update_material_instance(mi)
        A.save_loaded_asset(mi)
    return r.palette()

def rock_master():
    v.guard()
    name='M_V_WeatheredStone'
    if A.does_asset_exist(DST+'/'+name):
        mat=u.load_asset(DST+'/'+name)
        MEL.delete_all_material_expressions(mat)
    else:
        mat=u.AssetToolsHelpers.get_asset_tools().create_asset(name,DST,u.Material,u.MaterialFactoryNew())
    v.prop(mat,used_with_instanced_static_meshes=True,used_with_nanite=True)
    g=Graph(mat)
    src=u.load_asset('/Game/Valley/Fab/IcelandicBoulder/MI_IcelandicBoulder')
    def param(name,kind):
        return g.e(u.MaterialExpressionTextureSampleParameter2D,-900,parameter_name=name,
                   sampler_type=kind,texture=MEL.get_material_instance_texture_parameter_value(src,name))
    base=param('BaseColor',u.MaterialSamplerType.SAMPLERTYPE_COLOR)
    n=param('Normal',u.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    rough=param('Roughness',u.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)
    wp=g.e(u.MaterialExpressionWorldPosition)
    xy=g.mask(wp,'rg')
    z=g.mask(wp,'b')
    t,inside=g.area(xy)
    # Ground elevation, in centimetres. The split channels interpolate linearly.
    height=g.add(g.mul(g.mask(t,'b'),12750.),g.mul(g.mask(t,'a','RGBA'),25500/512))
    above=g.sub(g.add(z,1600.),height)
    wet=g.mul(inside,g.sat(g.sub(g.k(1.),g.mul(above,.008))))
    cap=g.mask(g.e(u.MaterialExpressionVertexNormalWS),'b')
    uv=g.add(g.mul(xy,1/485.),g.mul(z,1/720.))
    moss=g.sample('IcelandicMoss',uv)
    noise=g.sat(g.mul(g.mask(moss,'g'),4.8))
    face=g.sat(g.mul(g.sub(cap,.42),1.82))
    overgrowth=g.sat(g.mul(g.sub(g.add(g.mul(face,.76),g.add(g.mul(wet,.66),noise)),.85),1.31))
    col=g.mul(g.rgb(base),g.color('Stone',(.65,.81,.98)))
    broken=g.sample('IcelandicBlackGravel',g.mul(uv,1.84))
    col=g.mul(col,g.add(g.mul(g.mask(broken,'r'),2.8),.89))
    col=g.lerp(col,g.mul(moss,g.color('Lichen',(.64,.78,.62))),g.mul(overgrowth,g.p('Moss',.59)))
    col=g.mul(col,g.sub(g.k(1.),g.mul(wet,g.p('Damp base',.36))))
    P=u.MaterialProperty
    for node,slot,out in [(col,P.MP_BASE_COLOR,''),(n,P.MP_NORMAL,'RGB'),
                          (g.lerp(g.mask(rough,'r'),g.k(.69),wet),P.MP_ROUGHNESS,'')]:
        assert MEL.connect_material_property(node,out,slot)
    MEL.layout_material_expressions(mat)
    MEL.recompile_material(mat)
    A.save_loaded_asset(mat)
    return mat


def rock_instances():
    v.guard()
    mat=u.load_asset(DST+'/M_V_WeatheredStone')
    assert mat
    changes={}
    for a,c,key in scans():
        if key not in changes:
            name='MI_Stone_'+key
            path=DST+'/'+name
            mi=u.load_asset(path) if A.does_asset_exist(path) else u.AssetToolsHelpers.get_asset_tools().create_asset(name,DST,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
            MEL.set_material_instance_parent(mi,mat)
            src=u.load_asset('/Game/Valley/Fab/'+key+'/MI_'+key)
            for k in ('BaseColor','Normal','Roughness'):
                t=MEL.get_material_instance_texture_parameter_value(src,k)
                assert t and MEL.set_material_instance_texture_parameter_value(mi,k,t), (key,k)
            MEL.update_material_instance(mi)
            A.save_loaded_asset(mi)
            changes[key]=mi
        a.modify()
        c.modify()
        c.set_material(0,changes[key])
    return len(changes)

def seat():
    """Fit inner ledge boulders into the uphill side and add downhill fans of chips."""
    v.guard()
    batch=p.Planting('Scree',175)
    U=batch.r.uniform
    sizes=json.loads((b.FAB/'sizes.json').read_text())
    use=('IcelandicBoulder','MossyVolcanicRock05','VolcanicCluster03','VolcanicBoulderSmall58')
    for path,meta in sizes.items():
        key=meta['set']
        if key in use:
            dims=[hi-lo for hi,lo in zip(meta['max'],meta['min'])]
            batch.meshes[key]=(u.load_asset(path),max(dims[:2]),dims[2],meta['min'][2])
    moved=0
    for a,c,key in scans():
        if str(a.get_folder_path())!='Valley/Backdrop/Scatter':continue
        if key not in ('IcelandicBoulder','TundraMossyBoulder','MossyVolcanicRock05','MossyRockFormation','GraniteCliff','DoleriteCliff'):continue
        bb=c.get_editor_property('static_mesh').get_bounding_box()
        transforms=[]
        for i in range(c.get_instance_count()):
            t=c.get_instance_transform(i,True)
            transforms.append(t)
            x,y,z=t.translation.to_tuple()
            x,y,z=x/100,-y/100,z/100
            if abs(x)>210 or y>210 or y<-70 or (abs(x)<136 and y<119):continue
            if not p.clear(x,y,3):continue
            dx=(r.height(x+1,y)-r.height(x-1,y))*.5
            dy=(r.height(x,y+1)-r.height(x,y-1))*.5
            slope=math.hypot(dx,dy)
            s=t.scale3d.x
            height=(bb.max.z-bb.min.z)*s/100
            rad=(bb.max.x-bb.min.x)*s/200
            if height<.33 or rad<.65:continue
            if key in ('IcelandicBoulder','TundraMossyBoulder','MossyVolcanicRock05'):
                target=r.height(x,y)-bb.min.z*s/100-height*min(.63,.39+.36*slope)
                if z>target+.001:
                    t.translation=v.v(x,y,target)
                    moved+=1
            # Pebble sizes fall off away from the foot of each outcrop.
            theta=math.atan2(-dy,-dx)
            for j in range(5 if rad<4 else 13):
                angle=theta+U(-1.54,1.54)
                dist=U(.72,1.85)
                run=min(rad,5.)*dist
                xx,yy=x+run*math.cos(angle),y+run*math.sin(angle)
                if not p.clear(xx,yy,1.):continue
                k=batch.r.choice(use)
                h=min(.58,height*.31)*U(.28,1.25)/(dist+.2)
                if k=='VolcanicCluster03':h*=.42
                batch.add(k,xx,yy,h,sink=h*min(.59,.26+.42*slope),wide=U(.7,1.04))
        a.modify()
        c.modify()
        c.clear_instances()
        c.add_instances(transforms,False,True,False)
    count=batch.commit(305)
    for a,c,key in scans():
        if str(a.get_folder_path())=='Valley/Flora/Scree':
            c.modify()
            c.set_material(0,u.load_asset(DST+'/MI_Stone_'+key))
    return moved,count

def pockets():
    """Small groves on the spur's shelves, keeping bare chutes on steep sections."""
    from functools import lru_cache
    h=lru_cache(maxsize=None)(r.spine)
    trees=p.Planting('Spurs',1182)
    rng=trees.r
    U=rng.uniform
    used=set()
    for i in range(140):
        cx,cy=U(-720,710),U(398,601)
        if -102<cx<85 and cy<480:continue
        radius=U(8,33)
        for _ in range(rng.randrange(10,45)):
            x,y=rng.gauss(cx,radius),rng.gauss(cy,radius*.56)
            l,d=math.floor(x/10)*10,math.floor(y/10)*10
            cell=round(x/6),round(y/6)
            if cell in used or y<373:continue
            a,b,c,e=h(l,d),h(l+10,d),h(l,d+10),h(l+10,d+10)
            if math.hypot(a-e,b-c)>11.4:continue
            f,g=x/10-l/10,y/10-d/10
            z=(1-max(f,g))*a+min(f,g)*e+abs(f-g)*(b if f>g else c)
            if z<39 or z>210:continue
            used.add(cell)
            trees.add('AleppoFar',x,y,U(6.3,16.2),z=z,sink=.65,wide=U(.81,1.22))
    young=p.Planting('Saplings',460)
    for x,y,z,label in p.points('Flora/Ridgetop','Flora_'):
        if abs(x)<137 and y<110 or rng.random()>.21:continue
        for i in range(rng.randrange(1,4)):
            xx,yy=x+U(-5,5),y+U(-4,4)
            if abs(xx)<20 or not p.clear(xx,yy,2.) or yy<v.shore(xx)+11:continue
            if abs(r.height(xx,yy+1)-r.height(xx,yy-1))>1.4:continue
            young.add(rng.choice(['AleppoB','AleppoC','AleppoD']),xx,yy,U(3.6,7.7),sink=.14)
    return trees.commit(1650),young.commit(590)


def bark():
    v.guard()
    name='MI_V_PineBark'
    path=DST+'/'+name
    mi=u.load_asset(path) if A.does_asset_exist(path) else u.AssetToolsHelpers.get_asset_tools().create_asset(name,DST,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi,u.load_asset(p.DST+'/Materials/M_Aleppo_Bark'))
    assert MEL.set_material_instance_vector_parameter_value(mi,'Bark',u.LinearColor(.076,.066,.056,1))
    MEL.update_material_instance(mi)
    A.save_loaded_asset(mi)
    for group in ('Aleppo','Ridgetop','Saplings'):
        for a,c in p.old('Flora/'+group,'Flora_'):
            if c.get_instance_count() and c.get_material(0).get_name() in ('M_Aleppo_Bark',name):
                a.modify()
                c.modify()
                c.set_material(0,mi)
    return name
