"""Pass 3, valley shoulders and alpine backdrop. In Unreal Python use
import valley_ridge as r. See VALLEY.md for the staged import order.
"""
import json
import math
import bisect
import unreal as u
import valley as v
import valley_backdrop as b

DEST = '/Game/Valley/Ridge'
SRC = b.GAEA.parent / 'Out3'
MAT = DEST + '/Materials/'
MEL = b.MEL
A = b.A
GROUND = 'A01  Limestone valley'


def instance(name, parent, **params):
    path = MAT + name
    if not A.does_asset_exist(path):
        mi = u.AssetToolsHelpers.get_asset_tools().create_asset(
            name, MAT.rstrip('/'), u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi, u.load_asset(MAT + parent))
    else:
        mi = u.load_asset(path)
    # Preserve the authored surface pass when changing seasons. A fresh
    # pass-3 map still uses its original parent and parameters.
    current=mi.get_editor_property('parent')
    if current and current.get_name() in ('M_V_Terraces','M_V_Watershed'):
        import valley_surface
        parent=current.get_name()
        params=valley_surface.parameters(name,params)
    if mi.get_editor_property('parent')!=u.load_asset(MAT+parent):
        MEL.set_material_instance_parent(mi,u.load_asset(MAT+parent))
    for key, value in params.items():
        if isinstance(value, tuple):
            ok = MEL.set_material_instance_vector_parameter_value(mi,key,u.LinearColor(*value,1))
        else:
            ok = MEL.set_material_instance_scalar_parameter_value(mi,key,float(value))
        if not ok:
            raise ValueError((name,key))
    MEL.update_material_instance(mi)
    A.save_loaded_asset(mi)
    return mi


SEASON = {
    # Meadow, moss, alpine snowline (cm), coverage and frost at the valley rim.
    'Spring': ((.83,1.09,.94),(.42,1.19,.87),79000.,.72,0.),
    'Summer': ((.99,1.,1.06),(.64,1.12,.83),124000.,.26,0.),
    'Autumn': ((1.28,.82,.77),(.95,.77,.56),93000.,.55,0.),
    'Winter': ((.76,.81,1.14),(.61,.85,1.04),29500.,.92,.52),
}


def masters():
    """Build the two pass 3 material graphs. Only needed for graph changes."""
    v.guard()
    b.material(DEST,'M_V_Alpine')
    b.hills_material(False,DEST,'M_V_Limone')
    return palette()


def palette(season='Summer'):
    v.guard()
    meadow,moss,line,cover,frost = SEASON[season]
    instance('MI_V_Bosco','M_V_Limone',
             MossTint=(moss[0]*.74,moss[1]*.82,moss[2]*.94),Frost=frost*1.13,
             GravelTint=(.52,.78,.84),RockTint=(.5,.71,.73),RockSlope=.46,
             VertexTieIn=.17,HillsLift=.25,MossTile=3600,RockTile=11900)
    instance('MI_V_Backdrop','M_V_Alpine',
             GroundTint=(.61,.81,.79), MossTint=moss, NormalStrength=.58,
             RockTint=(.65,.71,.78), HighRockTint=(.84,.98,1.1),
             ScreeTint=(.85,1.02,1.17), SnowColor=(.67,.80,.95),
             Snowline=line, SnowCover=cover,
             RockTile=9700, WetDarken=.76, FlowStrength=.52)
    return instance('MI_V_Slopes','M_V_Limone',
                    MeadowTint=meadow, Frost=frost,
                    MossTint=moss, GravelTint=(.65,.78,.69),
                    RockTint=(.66,.71,.74), RockSlope=.83, HillsLift=.27,
                    OuterZ=640, VertexTieIn=.28, MeadowLift=.34, MossTile=1350).get_path_name()


def study(season='Summer', time='Morning'):
    if time not in AIR:
        raise ValueError(time)
    palette(season)
    light(time)
    return season,time


def switch_tiles():
    v.guard()
    pairs = []
    for t in json.loads((SRC/'tiles.json').read_text()):
        name = t['name']
        mesh = u.load_asset(f'{DEST}/Tiles/{name}/StaticMeshes/{name}')
        actor = v.find(name)
        assert mesh and actor, name
        pairs.append((actor,mesh))
    assert len(pairs)==64
    for actor,mesh in pairs:
        c = actor.get_component_by_class(u.StaticMeshComponent)
        actor.modify()
        c.modify()
        # A narrow overlap closes hairline gaps in independently simplified meshes.
        actor.set_actor_scale3d(u.Vector(1.004,1.004,1.))
        c.set_static_mesh(mesh)
        c.set_material(0,mesh.get_material(0))
    return len(pairs)


def retire():
    # Actor temporary editor visibility is lost when reopening World Partition.
    # Component visibility is serialized in the actor package.
    v.guard()
    old = [v.find(label) for label in ('A03  Serrated watershed','A04  The outer islands')]
    old += [a for a in v.S.get_all_level_actors() if a.get_actor_label().startswith('V_ulmiccava_')]
    for a in old:
        a.modify()
        c = a.get_component_by_class(u.PrimitiveComponent)
        c.modify()
        c.set_visibility(False)
        a.set_actor_hidden_in_game(True)
    return [a.get_actor_label() for a in old]


def surface():
    v.guard()
    a = v.find(GROUND)
    a.modify()
    a.get_dynamic_mesh_component().modify()
    tris = v.ground()
    a.get_dynamic_mesh_component().set_material(0,u.load_asset(MAT+'MI_V_Slopes'))
    return tris


# Sample the rendered triangles. The diagonal of each quad is SW to NE.
XS = [*range(-300,-148,4),*range(-148,149,2),*range(152,301,4)]
YS = [*range(-302,-118,4),*range(-118,129,2),*range(132,301,4)]


def height(x,y):
    i = bisect.bisect_right(XS,x)
    j = bisect.bisect_right(YS,y)
    if not (0<i<len(XS) and 0<j<len(YS)):
        return v.H(x,y)
    l,r = XS[i-1:i+1]
    b,t = YS[j-1:j+1]
    f,g = (x-l)/(r-l),(y-b)/(t-b)
    return ((1-max(f,g))*v.H(l,b)+min(f,g)*v.H(r,t)
            +abs(f-g)*(v.H(r,b) if f>g else v.H(l,t)))


def trees():
    """Reset only hill planting. Remove the pale egg-shaped placeholder rocks
    above the farms, retaining all of the interior small garden stones."""
    v.guard()
    count = 0
    for a in v.S.get_all_level_actors():
        name = a.get_actor_label()
        folder = str(a.get_folder_path())
        if folder not in ('Valley/Hills','Valley/Understory','Valley/Country'):
            continue
        if not name.startswith(('V_Olive','V_Lemon','V_Cypress','V_Bush','V_Bramble','V_Rock_C')):
            continue
        c = a.get_component_by_class(u.InstancedStaticMeshComponent)
        out = []
        touched = False
        for i in range(c.get_instance_count()):
            tr = c.get_instance_transform(i,True)
            x,y,z = tr.translation.to_tuple()
            x,y = x/100,-y/100
            if folder=='Valley/Hills' or abs(x)>134 or y>89 or (y<-42 and abs(x)>83):
                touched = True
                if name.startswith('V_Rock_C'):
                    continue
                sink = .28 if name.startswith(('V_Cypress','V_Olive','V_Lemon')) else .15
                tr.translation = v.v(x,y,height(x,y)-sink)
                count += 1
            out.append(tr)
        if touched:
            a.modify()
            c.modify()
            c.clear_instances()
            if out:
                c.add_instances(out,False,True,False)
    return count



def ledges(data):
    """Outcrop chains follow contours and finish in small fans of fallen stone."""
    import random
    rng = random.Random(174)
    sizes = json.loads((b.FAB/'sizes.json').read_text())
    sets = {s['set']:p for p,s in sizes.items() if p in data}
    for cx,cy,span in [(-162,-46,23),(-173,-35,32),(-187,10,34),
                       (-160,32,17),(-171,70,25),(-175,106,22),
                       (-110,162,36),(-84,156,23),(-36,174,24),(62,165,29),
                       (93,148,27),(138,141,20),(170,94,27),(170,43,22),
                       (183,-11,33),(164,-46,16)]:
        for j in range(22):
            a = (j-1)*.48*span if j<3 else rng.gauss(0,span*.49)
            d = rng.uniform(-3,3) if j<3 else rng.uniform(3,span*.87)
            x,y = (cx+a,cy-d) if cy>130 else (cx-math.copysign(d,cx),cy+a)
            if abs(x)<143 and y<122 or abs(x)<18:
                continue
            dx = (height(x+2,y)-height(x-2,y))/4
            dy = (height(x,y+2)-height(x,y-2))/4
            angle = math.degrees(math.atan2(-dy,dx))+90
            slope = math.degrees(math.atan(math.hypot(dx,dy)))
            large = j<3
            key = rng.choice(['GraniteCliff','MossyRockFormation','DoleriteCliff'] if large
                             else ['IcelandicBoulder','TundraMossyBoulder','MossyVolcanicRock05'])
            path = sets[key]
            lo,hi = sizes[path]['min'],sizes[path]['max']
            w = span*(.9 if j==1 else .55) if large else rng.uniform(1.5,6.8)
            scale = w/(hi[0]-lo[0])
            z = v.H(x,y)-(lo[2]+(.57 if large else .38)*(hi[2]-lo[2]))*scale
            data[path]['inst'].append([x,y,z,angle+rng.uniform(-13,13),rng.uniform(-7,7),
                                       min(slope,19 if large else 35),scale])


def scatter():
    """Reuse existing HISM actors, their LODs, cull distances and shadow settings."""
    v.guard()
    data = json.loads((SRC/'scatter.json').read_text())
    ledges(data)
    groups = {}
    for actor in v.S.get_all_level_actors():
        if str(actor.get_folder_path())!='Valley/Backdrop/Scatter':
            continue
        comp = actor.get_component_by_class(u.HierarchicalInstancedStaticMeshComponent)
        groups[comp.get_editor_property('static_mesh').get_path_name().split('.')[0]] = (actor,comp)
    assert set(data)==set(groups), set(data)^set(groups)
    total = 0
    for path,d in data.items():
        actor,c = groups[path]
        transforms = []
        for x,y,z,yaw,p,r,s in d['inst']:
            if y>710 and ('Cliff' in path or s>5):
                continue
            if 'Cliff' in path:
                # Oversized one-sided island scans expose their backs to the
                # mill and the dock. Leave these distant silhouettes to Gaea.
                if y < -300 and (x < -250 or x>1000 or 'MassiveNordic' in path):
                    continue
                if y>=-300 and math.hypot(x,y)>750:
                    continue
            if abs(x)<300 and -60<y<300:
                # Anchor each clump to the actual triangle. Keep extra embed for boulders.
                z += height(x,y)-v.H(x,y)
            transforms.append(u.Transform(v.v(x,y,z),u.Rotator(roll=r,pitch=p,yaw=yaw),u.Vector(s,s,s)))
        actor.modify()
        c.modify()
        c.clear_instances()
        c.add_instances(transforms,False,True,False)
        total += c.get_instance_count()
    return total


AIR = {
    'Morning': (.0105, (.22,.31,.37), (.39,.34,.28), 8.8, (1.,.855,.684), 1.78),
    'Sunset': (.011, (.19,.16,.24), (.53,.35,.26), 7.5, (1.,.77,.61), 1.68),
    'BlueHour': (.014, (.10,.139,.23), (.12,.15,.23), 4.2, (.64,.74,1.), 1.28)
}


def light(name='Morning'):
    v.guard()
    dens, rgb, warm, power, sun, fill = AIR[name]
    for a in v.S.get_all_level_actors():
        if a.get_actor_label().startswith(('CAM_V_','Lantern ','First light','Sea bounce',
                                           'Valley air','Coastal haze','B05 ','K02 ','Peak clouds','Pale moon')):
            a.modify()
    b.preset(name)
    if name=='Morning':
        b.clouds(.125,.009)
    elif name=='Sunset':
        v.find('First light').set_actor_rotation(v.R(pitch=-15.5,yaw=-56.),True)
        v.prop(v.find('Valley air').get_component_by_class(u.SkyAtmosphereComponent),
               sky_luminance_factor=u.LinearColor(3.6,3.2,4.35,1))
        v.bias(2.23)
    elif name=='BlueHour':
        v.prop(v.find('Valley air').get_component_by_class(u.SkyAtmosphereComponent),
               sky_luminance_factor=u.LinearColor(4.4,4.8,5.35,1))
        v.bias(2.58)
    fog = v.find('Coastal haze').get_component_by_class(u.ExponentialHeightFogComponent)
    fog.set_fog_density(dens)
    fog.set_fog_height_falloff(.024)
    v.prop(fog, fog_inscattering_luminance=u.LinearColor(*rgb,1),start_distance=6200.,
           directional_inscattering_luminance=u.LinearColor(*warm,1),
           directional_inscattering_start_distance=13000.,fog_max_opacity=.76)
    key = v.find('First light').get_component_by_class(u.DirectionalLightComponent)
    key.set_light_color(u.LinearColor(*sun,1))
    key.set_intensity(power)
    sky = v.find('Sea bounce').get_component_by_class(u.SkyLightComponent)
    sky.set_intensity(fill)
    sky.recapture_sky()
    return name


def spine(x,y):
    # The first crest dips behind the road. The second sits further east.
    cut = math.exp(-((x+23)/167)**2)
    a = (135+68*v.noise(x/235,7)-78*cut)*math.exp(-((y-573-64*math.sin(x/183))/189)**2)
    b = (205+91*v.noise(x/301,3)+35*math.sin(x/240))*math.exp(-((y-826+90*math.sin(x/201))/245)**2)
    ridge = max(a,b) + 43*v.noise(x/108,y/115)+17*v.noise(x/43,y/36)+5*v.noise(x/19,y/16)
    fade = v.smooth((1060-abs(x))/340)*v.smooth((y-318)/121)*v.smooth((1290-y)/175)
    return (ridge+48)*fade-48


def foothills():
    """A pair of interlocking wooded spurs beyond the terrain boundary."""
    import random
    v.guard()
    rng = random.Random(715)

    a = v.Geo('A06  Bosco alto','Backdrop','Leaf',False,False)
    a.actor.modify()
    a.c.modify()
    n = v.grid(a,range(-1060,1061,10),range(310,1291,10),spine,
               lambda x,y,z,f:v.mix(0x385641,0x84975d,v.noise(x/133,y/101)))
    a.c.set_material(0,u.load_asset(MAT+'MI_V_Bosco'))
    for old in v.S.get_all_level_actors():
        if str(old.get_folder_path())=='Valley/Backdrop/Bosco' and old.get_actor_label().startswith(('V_OliveTree','V_Cypress')):
            v.S.destroy_actor(old)
    groups = {'OliveTree_B':[], 'Cypress_B':[]}
    for i in range(145):
        x0,y0 = rng.uniform(-825,825),rng.uniform(462,806)
        for j in range(rng.randrange(8,28)):
            x,y = x0+rng.gauss(0,26),y0+rng.gauss(0,17)
            z = spine(x,y)
            if z<65 or spine(x,y+5)<z-1 or abs(z-spine(x,y-5))>6:
                continue
            tree = 'Cypress_B' if rng.random()<.33 else 'OliveTree_B'
            s = rng.uniform(1.2,2.65)
            groups[tree].append((x,y,z-1.35,rng.randrange(360),(s,s,.85*s)))
    return n,sum(v.batch(k,ps,'Backdrop/Bosco',False)[0] for k,ps in groups.items())


def backing():
    """Continuous low-resolution rock behind gaps in the tiled fallback meshes."""
    import struct
    v.guard()
    buf=(SRC/'PP_Backdrop_Height.npy').read_bytes()
    assert buf[:8]==b'\x93NUMPY\x01\x00'
    offset=10+struct.unpack_from('<H',buf,8)[0]
    assert len(buf)-offset==2049*2049*4
    def low(x,y):
        i,j=round((5200-y)/3.90625),round((x+4000)/3.90625)
        return min(struct.unpack_from('<f',buf,offset+4*(i*2049+j))[0]-45, -55 if max(abs(x),abs(y))<325 else 1750)
    g = v.Geo('A07  Bedrock','Backdrop','Peak',False,False)
    g.actor.modify()
    g.c.modify()
    n = v.grid(g,[i*31.25 for i in range(-127,128)],
               [5200-i*31.25 for i in range(202,0,-1)],low,lambda *args:0x465860)
    g.c.set_material(0,u.load_asset(MAT+'MI_V_Backdrop'))
    return n


def overview():
    v.guard()
    args = ('Belvedere',(27,-187,42),(0,365,97),81)
    if not any(a.get_actor_label()=='CAM_V_Belvedere' for a in v.S.get_all_level_actors()):
        v.cam(*args)
    else:
        v.adjust_cam(*args)
    cam = v.find('CAM_V_Belvedere')
    lens = cam.get_component_by_class(u.CameraComponent)
    cam.modify()
    lens.modify()
    source = v.find('CAM_V_WideNorth').get_component_by_class(u.CameraComponent)
    v.prop(lens,post_process_settings=source.get_editor_property('post_process_settings'))
