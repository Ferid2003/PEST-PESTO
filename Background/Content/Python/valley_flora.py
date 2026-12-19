"""Fab vegetation pass for L_Valley. Import source data first, see VALLEY.md."""
import unreal as u
import math, random, json
from collections import defaultdict
import valley as v
import valley_ridge as ridge
import valley_backdrop as b
import valley_fab as f
A,MEL,S=b.A,b.MEL,b.S
SRC=b.ROOT/'SourceArt'/'Valley'/'Flora'
DST='/Game/Valley/Flora'
FOLDER='Valley/Flora/'
SPECIES={'Elder':('elderberry_wfzobb2ia_high',['C1','D1','G0','B2']),
         'Xeric':('xeric_grass_xjfgdhaqx_high',['A0','B0','C0','E2','G2']),
         'Spindle':('european_spindle_wk1ncbxja_high',['A2','B2','D2','J2'])}


def material(name):
    path=DST+'/Materials'
    if A.does_asset_exist(path+'/'+name):
        return u.load_asset(path+'/'+name)
    return u.AssetToolsHelpers.get_asset_tools().create_asset(name,path,u.Material,u.MaterialFactoryNew())


def pine_mat(tag):
    name='M_Aleppo_'+tag
    if A.does_asset_exist(DST+'/Materials/'+name):
        return u.load_asset(DST+'/Materials/'+name)
    mat=material(name)
    v.prop(mat,used_with_instanced_static_meshes=True)
    g=b.G(mat)
    def plug(n,prop,output=''):
        assert MEL.connect_material_property(n,output,prop)
    P=u.MaterialProperty
    if tag=='Bark':
        c=g.col('Bark',(.123,.071,.036))
        plug(c,P.MP_BASE_COLOR)
    else:
        path=DST+'/Textures/T_Aleppo'+tag
        tex=g.tex(path,None)
        v.prop(mat,two_sided=True,blend_mode=u.BlendMode.BLEND_MASKED,
               shading_model=u.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE,
               opacity_mask_clip_value=.14 if tag=='Distant' else .21)
        tint=(.52,.70,.77) if tag=='Spray' else (.41,.53,.58)
        c=g.op(u.MaterialExpressionMultiply,tex,g.col('Tint',tint),'RGB')
        plug(c,P.MP_BASE_COLOR)
        plug(tex,P.MP_OPACITY_MASK,'A')
        plug(g.op(u.MaterialExpressionMultiply,c,g.k(.46)),P.MP_SUBSURFACE_COLOR)
        plug(g.op(u.MaterialExpressionMultiply,c,g.k(.18)),P.MP_EMISSIVE_COLOR)
    plug(g.k(.88),P.MP_ROUGHNESS)
    MEL.layout_material_expressions(mat)
    MEL.recompile_material(mat)
    A.save_loaded_asset(mat)
    return mat


def import_pines():
    v.guard()
    b._import([SRC/('T_Aleppo'+n+'.png') for n in ('Distant','Spray')],DST+'/Textures')
    bark,spray,far=[pine_mat(t) for t in ('Bark','Spray','Distant')]
    result=[]
    for n in ['B','C','D','Far']:
        paths=b._import([SRC/('SM_Aleppo_'+n+'.fbx')],DST+'/Aleppo')
        mesh=next(u.load_asset(p) for p in paths if isinstance(u.load_asset(p),u.StaticMesh))
        assert mesh.get_num_lods()>0,mesh.get_name()
        slots=mesh.get_editor_property('static_materials')
        names=[]
        for i,slot in enumerate(slots):
            label=str(slot.get_editor_property('material_slot_name'))
            names.append(label)
            mesh.set_material(i,far if n=='Far' else bark if 'Bark' in label else spray)
        A.save_loaded_asset(mesh)
        result.append((mesh.get_name(),names))
    return result


def import_set(key):
    v.guard()
    folder,selected=SPECIES[key]
    root=f.FAB/folder
    out=DST+'/'+key
    mid=out+'/MI_'+key
    if key=='Spindle':
        mi=u.load_asset(f.DST+'/Spindle/MI_Spindle')
    elif A.does_asset_exist(mid):
        mi=u.load_asset(mid)
    else:
        want={'BaseColor':'color','Normal':'normal','Opacity':'opacity','Roughness':'rough'}
        paths=b._import([p for p in root.glob('*.jpg') if 'Billboard' not in p.name and p.stem.split('_')[-1] in want],out+'/Textures')
        mi=u.AssetToolsHelpers.get_asset_tools().create_asset('MI_'+key,out,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi,u.load_asset(f.DST+'/Masters/M_V_ScanFoliage'))
        assert len(paths)==4,paths
        for path in paths:
            path=path.split('.')[0]
            prop=path.split('_')[-1]
            tex=f._tex(path,want[prop])
            v.prop(tex,max_texture_size=2048)
            A.save_loaded_asset(tex)
            MEL.set_material_instance_texture_parameter_value(mi,prop,tex)
        MEL.update_material_instance(mi)
        A.save_loaded_asset(mi)
    assert mi
    done=[]
    for variant in selected:
        file=next(root.glob(f'*Var{variant[0]}_LOD{variant[1]}.fbx'))
        paths=b._import([file],out+'/Meshes')
        mesh=next(u.load_asset(p) for p in paths if isinstance(u.load_asset(p),u.StaticMesh))
        for i in range(len(mesh.get_editor_property('static_materials'))):
            mesh.set_material(i,mi)
        A.save_loaded_asset(mesh)
        done.append(mesh.get_name())
    return done


def library():
    meshes={}
    for key in ['Aleppo','Spindle','Elder','Xeric','GrassClumps','TundraGrass']:
        root=(f.DST if key in ('GrassClumps','TundraGrass') else DST)+'/'+key
        if key!='Aleppo':root+='/Meshes'
        if not A.does_directory_exist(root):continue
        for path in A.list_assets(root,True,False):
            mesh=u.load_asset(path)
            if not isinstance(mesh,u.StaticMesh):continue
            name=mesh.get_name()
            letter=name.split('_Var')[-1][0] if key!='Aleppo' else name.split('Aleppo_')[-1]
            bb=mesh.get_bounding_box()
            w=max(bb.max.x-bb.min.x,bb.max.y-bb.min.y)/100
            h=(bb.max.z-bb.min.z)/100
            meshes[key+letter]=(mesh,w,h,bb.min.z/100)
    return meshes


def sizes():
    return {k:[round(x,2) for x in a[1:]] for k,a in library().items()}


def old(group,prefixes):
    for a in S.get_all_level_actors():
        if str(a.get_folder_path())=='Valley/'+group and a.get_actor_label().startswith(prefixes):
            yield a,a.get_component_by_class(u.InstancedStaticMeshComponent)


def points(group,prefixes):
    for a,c in old(group,prefixes):
        for i in range(c.get_instance_count()):
            t=c.get_instance_transform(i,True)
            x,y,z=t.translation.to_tuple()
            yield x/100,-y/100,z/100,a.get_actor_label()


def hide(group,prefixes,hidden):
    for a,c in old(group,prefixes):
        a.modify()
        c.modify()
        c.set_visibility(not hidden)
        a.set_actor_hidden_in_game(hidden)


class Planting:
    def __init__(self,layer,seed):
        v.guard()
        self.layer=layer
        self.r=random.Random(seed)
        self.meshes=library()
        self.pts=defaultdict(list)

    def add(self,key,x,y,size,z=None,sink=.015,wide=1.,az=None):
        mesh,w,h,low=self.meshes[key]
        if z is None:z=ridge.height(x,y)
        s=size/h
        t=u.Transform(v.v(x,y,z-low*s-sink),
            u.Rotator(roll=0,pitch=0,yaw=self.r.random()*360 if az is None else az),
            u.Vector(s*wide,s*wide,s))
        self.pts[key].append(t)

    def commit(self,cull,cast=False):
        folder=FOLDER+self.layer
        assert self.pts
        count=0
        actors={a.get_actor_label():a for a in S.get_all_level_actors() if str(a.get_folder_path())==folder and a.get_actor_label().startswith('Flora_')}
        for k,ts in sorted(self.pts.items()):
            label='Flora_'+self.layer+'_'+k
            a=actors.pop(label,None)
            if a:
                c=a.get_component_by_class(u.HierarchicalInstancedStaticMeshComponent)
                a.modify()
                c.modify()
                c.clear_instances()
            else:
                a=v.place(u.Actor,label,'Flora/'+self.layer)
                lib=u.SubobjectDataBlueprintFunctionLibrary
                sub=u.get_engine_subsystem(u.SubobjectDataSubsystem)
                parent=sub.k2_gather_subobject_data_for_instance(a)[0]
                handle,err=sub.add_new_subobject(u.AddNewSubobjectParams(parent_handle=parent,new_class=u.HierarchicalInstancedStaticMeshComponent))
                c=lib.get_object(lib.get_data(handle))
                if not c:raise RuntimeError(str(err))
            c.set_static_mesh(self.meshes[k][0])
            c.set_collision_profile_name('NoCollision')
            c.set_mobility(u.ComponentMobility.STATIC)
            c.set_cast_shadow(cast)
            c.set_cull_distances(int(75*cull),int(100*cull))
            c.add_instances(ts,False,True,False)
            count+=c.get_instance_count()
        for a in actors.values():
            a.modify()
            c=a.get_component_by_class(u.HierarchicalInstancedStaticMeshComponent)
            c.modify()
            c.clear_instances()
        return count


HILL=('V_Olive','V_Cypress','V_Lemon')
def canopy():
    tall=Planting('Aleppo',24)
    fringe=Planting('Ridgetop',507)
    far=Planting('Distant',874)
    rng=tall.r
    u01=rng.random
    uniform=rng.uniform
    # Retain the two landmark cypresses and the cultivated olive and lemon rows.
    def pine(x,y,s,wide=1.):
        tall.add(rng.choice(['AleppoB','AleppoC','AleppoD','AleppoD']),x,y,s,sink=.17,wide=wide)
    taken=set()
    for x,y,z,label in points('Hills',HILL):
        if y<0 and abs(x)<124 and y>-40:continue
        if abs(x)<10 or (x-68)**2+(y-66)**2<23**2:continue
        cell=(round(x/5),round(y/5))
        if cell in taken:continue
        taken.add(cell)
        size=uniform(6.8,14.4)
        if (x*x+y*y)<158**2 and u01()<.46:
            pine(x,y,size,uniform(.86,1.15))
        else:
            # Reserve billboards for the outer mountains. They show hard seams
            # when seen at eye height from the mill or from a rocky footpath.
            variant=('AleppoD','AleppoB','AleppoC')[(cell[0]*7+cell[1])%3]
            fringe.add(variant,x,y,size,sink=.24,wide=uniform(.78,1.24))
    for x,y,z,label in points('Backdrop/Bosco',HILL):
        far.add('AleppoFar',x,y,uniform(10.,21.),z=z-.55,wide=uniform(.75,1.24))
    for x,y,z,name in points('Country',('V_Cypress',)):
        if abs(x)<8:
            pine(x,y,uniform(5.4,8.8),.69)
        elif -84<x<-53 and -46<y<-19:
            if x<-69:pine(x,y,uniform(6.3,9.2),.9)
        elif abs(x)>35:
            pine(x,y,uniform(5.7,10.4),uniform(.82,1.23))
    for x,y,s in [(-77,-16,11),(-81,-14,8),(-83,-17,12),(-72,-38,8.4),
                   (-70,-42,7.6),(-62,-44,9.5),(-108,-14,13),(-104,-18,9),
                   (-93,13,11),(-113,10,9),(-125,18,14),(-48,-52,8),(-53,-58,8.8),
                   (51,76,10),(49,77,7.6),(84,59,8.4),(90,61,12.3),(94,58,10.6)]:
        pine(x,y,s)
    counts=[tall.commit(460,True),fringe.commit(970),far.commit(1900)]
    hide('Hills',HILL,True)
    hide('Backdrop/Bosco',HILL,True)
    hide('Understory',('V_Olive',),True)
    hide('Country',('V_Cypress',),True)
    return counts


def glades():
    """Low growth follows the woodland edge along the foot of the western and northern ledges."""
    mat=Planting('Glades',4319)
    rng=mat.r
    U=rng.uniform
    for x0,y0,axis in [(-140,-46,0),(-151,-31,0),(-148,32,0),(-74,129,1),(-93,140,1)]:
        for i in range(106):
            a,b=rng.gauss(0,6),rng.gauss(0,10)
            x,y=x0+(b if axis else a),y0+(a if axis else b)
            if abs(x)<129 and y<111:continue
            if not clear(x,y,3.):continue
            for j in range(rng.randrange(8,27)):
                xx,yy=x+rng.gauss(0,1.33),y+rng.gauss(0,.87)
                key=rng.choice(['TundraGrassE','TundraGrassH','GrassClumpsC','GrassClumpsB','XericE','XericG'])
                mat.add(key,xx,yy,U(.23,.61),sink=.057,wide=U(1.23,1.8))
    count=mat.commit(86)
    calibrate()
    return count


def woodfloor():
    """Feather the rock fans with grasses following the local contour."""
    grass=Planting('Woodland',1438)
    scrub=Planting('Copse',782)
    rng=grass.r
    U=rng.uniform
    for x,y,z,name in points('Hills',HILL):
        if abs(x)<20 or y<v.shore(x)+9:continue
        if abs(x)<132 and y<121:continue
        if abs(x)>210 or y>199:continue
        if rng.random()>.53:continue
        dx=ridge.height(x+.5,y)-ridge.height(x-.5,y)
        dy=ridge.height(x,y+.5)-ridge.height(x,y-.5)
        if math.hypot(dx,dy)>.77:continue
        theta=math.atan2(dy,dx)+math.pi*.5
        length=U(2.,6.)
        for i in range(rng.randrange(19,44)):
            a,b=U(-length,length),rng.gauss(0,1.1)
            xx=x+a*math.cos(theta)-b*math.sin(theta)
            yy=y+a*math.sin(theta)+b*math.cos(theta)
            if not clear(xx,yy,.71):continue
            if i==0 or (i<4 and rng.random()<.28):
                scrub.add(rng.choice(['SpindleJ','ElderD','ElderC','SpindleA']),xx,yy,U(.73,2.25),sink=.15)
            else:
                key=rng.choice(['TundraGrassE','TundraGrassD','GrassClumpsC','GrassClumpsB','XericE','XericG'])
                grass.add(key,xx,yy,U(.25,.73),sink=.063,wide=U(1.2,1.75))
    counts=grass.commit(118),scrub.commit(318)
    calibrate()
    return counts


def clear(x,y,radius):
    for (ax,ay),(bx,by),width,dz in v.ROUTES:
        dx,dy=bx-ax,by-ay
        t=max(0.,min(1.,((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy)))
        if math.hypot(x-ax-dx*t,y-ay-dy*t)<width/2+radius:
            return False
    return True


def groundcover():
    hedge=Planting('Macchia',642)
    edge=Planting('Verge',894)
    field=Planting('Meadow',23)
    rng=hedge.r
    U=rng.uniform
    def bush(x,y,h,sunny=False):
        if not clear(x,y,h*.58+.14):return
        if h>1.28:
            key=rng.choice(['SpindleA','SpindleB','SpindleD','SpindleJ'])
        else:
            key=rng.choice(['ElderC','ElderD','ElderB','SpindleJ'] if not sunny else ['SpindleA','ElderD','ElderC'])
        hedge.add(key,x,y,h,sink=h*.1,wide=U(.86,1.24))

    def grass(batch,x,y,h,dry=False):
        if not clear(x,y,.06+h*.56):return
        if dry:
            k=rng.choice(['XericA','XericB','XericC','XericE','XericG'])
        else:
            k=rng.choice(['GrassClumpsA','GrassClumpsB','GrassClumpsC','TundraGrassE','TundraGrassA'])
        batch.add(k,x,y,h,sink=h*.057,wide=U(.9,1.38))
    # Shrub drift along rock ledges and at the feet of pines.
    for x,y,z,name in points('Understory',('V_Bush','V_Bramble')):
        if abs(x)<129 and y<90 and not (y<-45 and abs(x)>48):continue
        if abs(x)<12 or y<v.shore(x)+7:continue
        if 45<x<84 and 50<y<80:continue
        bush(x,y,U(.68,2.35))
    for x,y,z,name in points('Hills',HILL):
        if rng.random()>.32 or abs(x)<14 or y<v.shore(x)+8:continue
        for i in range(rng.randrange(2,6)):
            bush(x+U(-3,3),y+U(-3,3),U(.61,1.98))
    data={}
    for key in json.loads((ridge.SRC/'scatter.json').read_text()):
        data[key]={'inst':[]}
    ridge.ledges(data)
    for d in data.values():
        for x,y,*_ in d['inst']:
            for i in range(2):
                bush(x+U(-3.6,3.6),y+U(-3.6,3.6),U(.6,1.85),True)
            for i in range(4):
                grass(field,x+U(-2.9,2.9),y+U(-2.9,2.9),U(.22,.79),True)
    # Mill, track banks and orchard margin. Leave the crop parcels intact.
    for cx,cy,h in [(-74,-24,2.3),(-69,-37,1.3),(-72,-41,1.6),(-78,-13,2.25),
                    (-61,-38,1.35),(-55,-41,1.2),(-87,-12,1.7),(-94,-12,1.1),
                    (-109,-5,1.55),(-77,15,1.3),(-54,21,1.6),(-44,-51,1.4),
                    (83,57,2.1),(90,62,2.15),(45,76,1.55),(-81,-44,1.1)]:
        for i in range(11):
            bush(cx+rng.gauss(0,2.3),cy+rng.gauss(0,1.1),U(.38,1.1)*h)
    for side in (-1,1):
        for i in range(580):
            x=U(-123,-7)
            y=-8+side*U(2.15,3.08)
            if -43<x<-37 or -63<x<-57:continue
            grass(edge,x,y,U(.13,.42),i%3==1)
        for i in range(600):
            y=U(-95,112)
            if -20<y<38:continue
            x=side*U(2.68,4.1)
            grass(edge,x,y,U(.14,.48),i%3==0)
        for y in (-84,-66,-46,-30,49,58,73,87,102):
            for i in range(6):
                bush(side*U(4.9,6.9),y+U(-2.6,2.6),U(.45,1.4))
    for i in range(245):
        x=U(-115,-10)
        y=U(-84,-37)
        if (x+66)**2+(y+29)**2<82:continue
        for j in range(rng.randrange(5,17)):
            grass(field,x+rng.gauss(0,1.2),y+rng.gauss(0,.77),U(.17,.58),j%2==0)
    for x in (-9.25,-7.9,-6.7,-5.6,-4.3,-3.5):
        for y in (5.5,24.75):
            bush(x,y,U(.48,.8))
    for i in range(350):
        x=U(-29,-9.6)
        y=U(-5.6,-1.35)
        if x<-24 and y>-2.2:continue
        grass(edge,x,y,U(.13,.39),i%4==0)
    counts=[hedge.commit(420,True),edge.commit(155),field.commit(235)]
    hide('Understory',('V_Bush','V_Bramble','V_WeedTuft','V_TallGrass','V_GrassTuft','V_grass_medium'),True)
    return counts


def tint():
    # Local material instances keep source scans reusable.
    for key,rgb in [('Spray',(.59,.53,.61)),('Distant',(.42,.44,.49))]:
        name='MI_Aleppo_'+key
        d=DST+'/Materials'
        path=d+'/'+name
        mi=u.load_asset(path) if A.does_asset_exist(path) else u.AssetToolsHelpers.get_asset_tools().create_asset(name,d,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi,pine_mat(key))
        MEL.set_material_instance_vector_parameter_value(mi,'Tint',u.LinearColor(*rgb,1))
        MEL.update_material_instance(mi)
        A.save_loaded_asset(mi)
        for k,(mesh,*_) in library().items():
            if not k.startswith('Aleppo'):continue
            if (key=='Distant')!=(k=='AleppoFar'):continue
            mesh.set_material(0 if key=='Distant' else 1,mi)
            A.save_loaded_asset(mesh)


def foliage_shader(key,rebuild=False):
    name='M_Flora_'+key
    path=DST+'/Materials/'+name
    mat=material(name)
    if not rebuild and MEL.get_num_material_expressions(mat)>14:
        return mat
    MEL.delete_all_material_expressions(mat)
    v.prop(mat,used_with_instanced_static_meshes=True,used_with_nanite=True,two_sided=True,
           blend_mode=u.BlendMode.BLEND_MASKED,shading_model=u.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE,
           opacity_mask_clip_value=.19)
    g=b.G(mat)
    P=u.MaterialProperty
    root=(DST if key in ('Elder','Xeric') else f.DST)+'/'+key+'/Textures'
    def tex(prop,sampler):
        asset=u.load_asset(b._find(root,prop))
        return g.e(u.MaterialExpressionTextureSample,-950,texture=asset,sampler_type=sampler)
    color=tex('BaseColor',u.MaterialSamplerType.SAMPLERTYPE_COLOR)
    opacity=tex('Opacity',u.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)
    normal=tex('Normal',u.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    rough=tex('Roughness',u.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)
    bush=key in ('Spindle','Elder')
    # Soft fill on leaf undersides preserves colour in the project's non-Lumen lighting.
    light=g.e(u.MaterialExpressionPower,-500)
    g.c(color,light,'Base','RGB')
    g.c(g.p('Gamma',.68 if bush else .76),light,'Exponent')
    variation=g.e(u.MaterialExpressionPerInstanceRandom,-600)
    tint=g.lerp(g.col('Shade',(.61,.83,.63)),g.col('Sun',(1.15,1.24,.79)),variation)
    tinted=g.op(u.MaterialExpressionMultiply,light,tint)
    def plug(n,prop,slot=''):
        assert MEL.connect_material_property(n,slot,prop)
    plug(tinted,P.MP_BASE_COLOR)
    plug(normal,P.MP_NORMAL,'RGB')
    plug(opacity,P.MP_OPACITY_MASK,'R')
    plug(rough,P.MP_ROUGHNESS,'R')
    plug(g.op(u.MaterialExpressionMultiply,tinted,g.p('Glow',.54 if bush else .46)),P.MP_EMISSIVE_COLOR)
    plug(g.op(u.MaterialExpressionMultiply,tinted,g.p('Backlight',.65)),P.MP_SUBSURFACE_COLOR)
    MEL.layout_material_expressions(mat)
    MEL.recompile_material(mat)
    A.save_loaded_asset(mat)
    return mat


def shade():
    v.guard()
    count=0
    for key in ['Elder','Spindle','Xeric','TundraGrass','GrassClumps']:
        mat=foliage_shader(key)
        for a in S.get_all_level_actors():
            if str(a.get_folder_path()).startswith(FOLDER) and ('_'+key) in a.get_actor_label():
                c=a.get_component_by_class(u.HierarchicalInstancedStaticMeshComponent)
                a.modify()
                c.modify()
                c.set_material(0,mat)
                count+=1

    return count


def orchard_slots(reset=False):
    v.guard()
    mat=material('M_Orchard_Prune')
    if not reset and not MEL.get_num_material_expressions(mat):
        v.prop(mat,used_with_instanced_static_meshes=True,blend_mode=u.BlendMode.BLEND_MASKED)
        g=b.G(mat)
        assert MEL.connect_material_property(g.k(0.),'',u.MaterialProperty.MP_OPACITY_MASK)
        MEL.recompile_material(mat)
        A.save_loaded_asset(mat)
    for group in ('Crops','Country'):
        for a,c in old(group,('V_Olive','V_Lemon')):
            a.modify()
            c.modify()
            c.set_material(1,None if reset else mat)


def orchard():
    """Keep fruit and wood in the original batches. Dress the scaffold with scanned leaves."""
    orchard_slots()
    olive=Planting('Olive',1329)
    lemon=Planting('Lemon',253)
    for group in ('Crops','Country'):
        for a,c in old(group,('V_Olive','V_Lemon')):
            citrus='Lemon' in a.get_actor_label()
            batch=lemon if citrus else olive
            U=batch.r.uniform
            for i in range(c.get_instance_count()):
                t=c.get_instance_transform(i,True)
                x,y,z=t.translation.to_tuple()
                x,y,z=x/100,-y/100,z/100
                s=t.scale3d.z
                phase=U(0,math.tau)
                batch.add('SpindleD',x,y,s*(2.58 if citrus else 3.48),
                          z=z+s*(1.19 if citrus else 1.56),wide=1.14 if citrus else 1.26)
                for j in range(3):
                    angle=phase+j*math.tau/3+U(-.3,.3)
                    rad=s*(.51 if citrus else .85)
                    batch.add('SpindleJ' if j==0 else 'SpindleB',
                              x+rad*math.cos(angle),y+rad*math.sin(angle),
                              s*U(1.67,2.28)*(.82 if citrus else 1.),
                              z=z+s*(1.6 if citrus else 2.12),wide=1.26)
    result=olive.commit(520,True),lemon.commit(520,True)
    orchard_tint()
    return result


def orchard_tint():
    for layer,shade,sun in [('Olive',(.46,.59,.47),(.93,1.09,.88)),
                             ('Lemon',(.43,.76,.32),(.92,1.17,.48))]:
        path=DST+'/Materials'
        name='MI_Orchard_'+layer
        mi=u.load_asset(path+'/'+name) if A.does_asset_exist(path+'/'+name) else u.AssetToolsHelpers.get_asset_tools().create_asset(name,path,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi,u.load_asset(path+'/M_Flora_Spindle'))
        for label,val in [('Gamma',.47),('Glow',.44)]:
            assert MEL.set_material_instance_scalar_parameter_value(mi,label,val)
        for label,rgb in [('Shade',shade),('Sun',sun)]:
            assert MEL.set_material_instance_vector_parameter_value(mi,label,u.LinearColor(*rgb,1))
        MEL.update_material_instance(mi)
        A.save_loaded_asset(mi)
        for a,c in old('Flora/'+layer,'Flora_'):
            a.modify()
            c.modify()
            c.set_material(0,mi)


def talus():
    stone=Planting('Talus',680)
    grass=Planting('Fringe',902)
    U=stone.r.uniform
    choice=stone.r.choice
    keys=['IcelandicBoulder','TundraMossyBoulder','VolcanicBoulderSmall58','MossyVolcanicRock05']
    for path,d in json.loads((b.FAB/'sizes.json').read_text()).items():
        if d['set'] in keys:
            dims=[hi-lo for hi,lo in zip(d['max'],d['min'])]
            stone.meshes[d['set']]=(u.load_asset(path),max(dims[:2]),dims[2],d['min'][2])
    for x,y,z,name in points('Understory',('V_Rock_C',)):
        if not clear(x,y,1.5) or y<v.shore(x)+1:continue
        key=choice(keys[:2])
        h=U(.61,1.37)
        stone.add(key,x,y,h,sink=h*.31)
        phase=U(0,math.tau)
        for i in range(stone.r.randrange(2,6)):
            angle=phase+U(-1.42,1.42)
            rad=h*U(.68,1.64)
            xx,yy=x+rad*math.cos(angle),y+rad*math.sin(angle)
            if not clear(xx,yy,.58):continue
            size=h*U(.13,.56)
            stone.add(choice(keys),xx,yy,size,sink=size*.32)
            for _ in range(2):
                gx,gy=xx+U(-.35,.35),yy+U(-.35,.35)
                if clear(gx,gy,.34):
                    grass.add(choice(['TundraGrassE','GrassClumpsB','XericC']),gx,gy,U(.19,.47),wide=1.3)
    counts=stone.commit(425,True),grass.commit(154)
    hide('Understory',('V_Rock_C',),True)
    calibrate()
    return counts


def finish():
    """Material instance calibration per source, with low grass on the sunny banks."""
    v.guard()
    meadow=Planting('GrassBank',478)
    rng=meadow.r
    U=rng.uniform
    for i in range(8700):
        x,y=U(-97,-34),U(-69,-33.5)
        if math.hypot(x+66,y+29)<6.1 or not clear(x,y,.45):continue
        noise=v.noise(x/8,y/9)
        if noise<.26 and rng.random()<.86:continue
        key=rng.choice(['TundraGrassE','GrassClumpsA','GrassClumpsC','TundraGrassD','TundraGrassH'])
        if rng.random()<.13:key=rng.choice(['XericA','XericE','XericG'])
        meadow.add(key,x,y,U(.16,.43)*(.52+noise),wide=U(1.,1.49),sink=.025)
    for i in range(1700):
        x=U(-82,-18)
        y=-8+rng.choice([-1,1])*U(2.21,3.11)
        if not clear(x,y,.31):continue
        meadow.add(rng.choice(['TundraGrassH','GrassClumpsB','TundraGrassE']),x,y,U(.22,.42),wide=1.32,sink=.012)
    for i in range(430):
        t=U(0,6.283)
        rad=U(7.3,13.4)
        x,y=-66+math.cos(t)*rad,-29+math.sin(t)*rad
        if y<-27 and clear(x,y,.35):
            meadow.add(rng.choice(['TundraGrassD','TundraGrassE','XericB']),x,y,U(.19,.53),wide=1.1,sink=.01)
    count=meadow.commit(139)
    return count,calibrate()


# Per-species palettes are absolute values so successive study changes don't drift.
# Pine, olive and citrus stay evergreen. Shade and Sun vary within each batch.
PALETTES={
    'Spring': (((.66,.99,.51),(1.29,1.46,.66)), ((.59,.93,.53),(1.14,1.34,.71))),
    'Summer': (((.61,.83,.63),(1.15,1.24,.79)), ((.61,.83,.63),(1.15,1.24,.79))),
    'Autumn': (((.79,.68,.39),(2.18,1.03,.39)), ((.87,.78,.53),(1.53,1.11,.57))),
    'Winter': (((.79,.61,.58),(1.55,1.18,1.13)), ((.94,.79,.84),(1.58,1.33,1.42))),
}


def coverage():
    v.guard()
    tex=u.load_asset(DST+'/Textures/T_AleppoSpray')
    v.prop(tex,alpha_coverage_thresholds=u.Vector4(0.,0.,0.,.21),do_scale_mips_for_alpha_coverage=True)
    A.save_loaded_asset(tex)


def audit():
    v.guard()
    actors=S.get_all_level_actors()
    counts=defaultdict(int)
    issues=[]
    batches=0
    for a in actors:
        folder=str(a.get_folder_path())
        if not folder.startswith(FOLDER):continue
        c=a.get_component_by_class(u.HierarchicalInstancedStaticMeshComponent)
        if not c:
            issues.append(a.get_actor_label())
            continue
        n=c.get_instance_count()
        if not n:continue
        batches+=1
        layer=folder.split('/')[-1]
        counts[layer]+=n
        mesh=c.get_editor_property('static_mesh')
        if not mesh or not mesh.get_num_lods() or not c.is_visible() or not c.get_num_materials() or any(
                c.get_material(i) is None for i in range(c.get_num_materials())):
            issues.append(a.get_actor_label())
    for group,prefix in [('Hills',HILL),('Backdrop/Bosco',HILL),('Understory',('V_Rock_C','V_Bush','V_Bramble')),('Country',('V_Cypress',))]:
        for a,c in old(group,prefix):
            if c.is_visible():issues.append(a.get_actor_label())
    for group in ('Country','Crops'):
        for a,c in old(group,('V_Olive','V_Lemon')):
            if c.get_material(1).get_name()!='M_Orchard_Prune':issues.append(a.get_actor_label())
    return dict(level=v.E.get_editor_world().get_path_name(),actors=len(actors),batches=batches,
                layers=dict(counts),instances=sum(counts.values()),issues=issues)


def study(season='Summer',time='Morning'):
    """Editor preview only. As with ridge.study, material changes persist on disk."""
    v.guard()
    if time not in ridge.AIR:raise ValueError(time)
    scrub,grass=PALETTES[season]
    for key in ('Elder','Spindle','GrassClumps','TundraGrass','Xeric'):
        mi=u.load_asset(DST+'/Materials/MI_Valley_'+key)
        values=scrub if key in ('Elder','Spindle') else grass
        for label,rgb in zip(('Shade','Sun'),values):
            assert MEL.set_material_instance_vector_parameter_value(mi,label,u.LinearColor(*rgb,1))
        MEL.update_material_instance(mi)
        A.save_loaded_asset(mi)
    return ridge.study(season,time)


def calibrate():
    v.guard()
    count=0
    for key,gamma,fill in [('Spindle',.49,.65),('Elder',.49,.65),('GrassClumps',.57,.68),
                           ('TundraGrass',.78,.51),('Xeric',.98,.34)]:
        path=DST+'/Materials'
        name='MI_Valley_'+key
        mi=u.load_asset(path+'/'+name) if A.does_asset_exist(path+'/'+name) else u.AssetToolsHelpers.get_asset_tools().create_asset(name,path,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi,u.load_asset(path+'/M_Flora_'+key))
        for label,val in [('Gamma',gamma),('Glow',fill)]:
            assert MEL.set_material_instance_scalar_parameter_value(mi,label,val)
        MEL.update_material_instance(mi)
        A.save_loaded_asset(mi)
        for a in S.get_all_level_actors():
            if str(a.get_folder_path()) in (FOLDER+'Olive',FOLDER+'Lemon'):continue
            if str(a.get_folder_path()).startswith(FOLDER) and ('_'+key) in a.get_actor_label():
                c=a.get_component_by_class(u.HierarchicalInstancedStaticMeshComponent)
                c.modify()
                a.modify()
                c.set_material(0,mi)
                count+=1
    return count
