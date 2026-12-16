"""Run with Blender 4.3 in background mode. See Restaurant/README.md."""
import os, sys, json, math
from pathlib import Path
import bpy, bmesh
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
import atlas, model, utensils

OUT = Path(sys.argv[-1]).resolve()
OUT.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system = 'METRIC'
bpy.context.preferences.filepaths.save_version = 0


def material():
    atlas.create(OUT/'Textures')
    mat = bpy.data.materials.new('M_Trattoria')
    mat.use_nodes = True
    nodes,links = mat.node_tree.nodes,mat.node_tree.links
    bs = nodes.get('Principled BSDF')
    def image(suffix,x,y):
        tex = nodes.new('ShaderNodeTexImage')
        tex.image = bpy.data.images.load(str(OUT/'Textures'/f'T_Trattoria_{suffix}.png'))
        tex.location = x,y
        return tex
    base = image('BaseColor',-620,360)
    orm = image('ORM',-840,20)
    orm.image.colorspace_settings.name = 'Non-Color'
    split = nodes.new('ShaderNodeSeparateColor')
    split.location = -480,20
    links.new(base.outputs[0],bs.inputs['Base Color'])
    links.new(orm.outputs[0],split.inputs[0])
    links.new(split.outputs[1],bs.inputs['Roughness'])
    links.new(split.outputs[2],bs.inputs['Metallic'])
    return mat


def mesh(name, data):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(a*.001 for a in v) for v in data.verts],[],data.faces)
    assert not me.validate(verbose=True), name
    me.materials.append(MAT)
    uv = me.uv_layers.new(name='Atlas')
    for loop,value in zip(uv.data,(v for row in data.uvs for v in row)):
        loop.uv = value
    bm = bmesh.new()
    bm.from_mesh(me)
    assert all(e.is_manifold for e in bm.edges), name
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.normal_update()
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        e.smooth = e.calc_face_angle()<math.radians(56)
    bm.to_mesh(me)
    bm.free()
    me.update()
    obj = bpy.data.objects.new(name,me)
    sc.collection.objects.link(obj)
    for part,ids in data.groups.items():
        obj.vertex_groups.new(name=part).add(ids,1,'REPLACE')
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    me.uv_layers.new(name='Lightmap',do_init=False)
    me.uv_layers.active_index = 1
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=1.05,island_margin=.004,margin_method='FRACTION')
    bpy.ops.object.mode_set(mode='OBJECT')
    me.uv_layers.active_index = 0
    me.uv_layers[0].active_render = True
    bpy.context.view_layer.update()
    return obj


def frame(center,scale):
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            view = area.spaces.active
            view.shading.color_type = 'TEXTURE'
            view.shading.show_cavity = True
            view.overlay.show_overlays = False
            view.clip_start = .001
            view.region_3d.view_distance = scale*1.65
            view.region_3d.view_location = center
            view.region_3d.view_rotation = Vector((-.14,.6,-1)).to_track_quat('-Z','Y')


def export(category,name,data,label,**details):
    folder = OUT/category/name
    folder.mkdir(parents=True,exist_ok=True)
    obj = mesh(name,data)
    dim = [round(x,5) for x in obj.dimensions]
    tri = sum(len(f.vertices)-2 for f in obj.data.polygons)
    print(name,dim,tri,flush=True)
    report.append(dict(name=name,label=label,category=category,tris=tri,dims_m=dim,**details))
    if not draft and not os.getenv('RENDER_ONLY'):
        frame((0,0,dim[2]/2),max(dim))
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(folder/(name+'.blend')),copy=True,compress=True)
        bpy.ops.export_scene.gltf(filepath=str(folder/(name+'.glb')),use_selection=True,
                                  export_animations=False,export_tangents=True)
        bpy.ops.export_scene.fbx(filepath=str(folder/(name+'.fbx')),use_selection=True,
                                 mesh_smooth_type='EDGE',path_mode='RELATIVE',bake_anim=False)
    objects[name] = obj
    sc.collection.objects.unlink(obj)


def studio():
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 4 if draft else 6
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 2
    sc.cycles.use_denoising = bpy.app.version >= (5,0,0)
    sc.cycles.max_bounces = 3
    sc.view_settings.exposure = -.45
    sc.render.resolution_percentage = 100
    sc.render.use_persistent_data = True
    sc.render.image_settings.file_format = 'PNG'
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.world = bpy.data.worlds.new('Studio')
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes['Background']
    bg.inputs[0].default_value = (.72,.84,1,1)
    bg.inputs[1].default_value = .37
    for p,w,h,energy,color in [((-.48,-.4,.74),.56,.45,13,(1,.90,.76)),
                              ((.43,.34,.47),.24,.5,6,(1,.96,.91)),
                              ((-.16,.52,.33),.52,.12,3,(1,1,1))]:
        bpy.ops.object.light_add(type='AREA',location=p)
        light = bpy.context.object
        light.rotation_euler = (-Vector(p)).to_track_quat('-Z','Y').to_euler()
        light.data.shape = 'RECTANGLE'
        light.data.size,light.data.size_y,light.data.energy,light.data.color = w,h,energy,color
    bpy.ops.mesh.primitive_plane_add(size=10,location=(0,0,-.00004))
    paper = bpy.data.materials.new('Studio surface')
    paper.diffuse_color = (.54,.49,.39,1)
    bpy.context.object.data.materials.append(paper)
    bpy.ops.object.camera_add()
    sc.camera = bpy.context.object
    sc.camera.data.type = 'ORTHO'
    sc.camera.data.clip_start = .001


def shot(items,path,elevation,azimuth,width,height,fill=.84):
    pts = []
    for key,x,y,angle in items:
        obj = objects[key]
        sc.collection.objects.link(obj)
        obj.location = x,y,0
        obj.rotation_euler.z = math.radians(angle)
    bpy.context.view_layer.update()
    for key,*_ in items:
        obj = objects[key]
        pts.extend(obj.matrix_world@v.co for v in obj.data.vertices)
    el,az = map(math.radians,(elevation,azimuth))
    dv = Vector((math.cos(el)*math.sin(az),-math.cos(el)*math.cos(az),math.sin(el)))
    cam = sc.camera
    q = (-dv).to_track_quat('-Z','Y')
    cam.rotation_euler = q.to_euler()
    px,py,pz = zip(*(q.inverted()@v for v in pts))
    cam.location = q@Vector(((max(px)+min(px))/2,(max(py)+min(py))/2,1.5))
    cam.data.ortho_scale = max((max(px)-min(px))/width,(max(py)-min(py))/height)*max(width,height)/fill
    sc.render.resolution_x,sc.render.resolution_y = (width//2,height//2) if draft else (width,height)
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    for key,*_ in items:
        obj = objects[key]
        sc.collection.objects.unlink(obj)
        obj.location = obj.rotation_euler = (0,0,0)


def library():
    """Board arranged at 1:1, independent of the origin-centred exports."""
    collections = {}
    counts = {}
    for item in report:
        cat = item['category']
        if cat not in collections:
            collections[cat] = bpy.data.collections.new(cat)
            sc.collection.children.link(collections[cat])
            counts[cat] = 0
        obj = objects[item['name']]
        collections[cat].objects.link(obj)
        i = counts[cat]
        counts[cat] += 1
        if cat == 'Cutlery':
            xy = (-.59+i//4*.30+(i%4)*.06,-.445)
        elif cat == 'Kitchen':
            xy = (.355+i*.116,-.445)
        elif cat == 'Ceramics':
            xy = ([-.54,-.27,.03,.35,.59,.78][i]-.09,.46)
        else:
            xy = (-.57+i*.30,.16 if cat=='Plated' else -.108)
        obj.location = *xy,0
        obj.select_set(False)
    frame((0,0,.01),1.2)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Trattoria.blend'),compress=True)
    for obj in objects.values():
        for col in list(obj.users_collection):
            col.objects.unlink(obj)
        obj.location = 0,0,0


MAT = material()
report,objects = [],{}
draft = bool(os.getenv('DRAFT'))
for key in model.VESSELS:
    export('Ceramics','SM_Restaurant_'+key,model.pottery(key), key, surface_mm=model.VESSELS[key][2])
for style in utensils.SETS:
    for piece in utensils.PIECES:
        export('Cutlery',f'SM_Restaurant_{piece}_{style}',utensils.cutlery(style,piece),style+' '+piece)
for key in utensils.TOOLS:
    export('Kitchen','SM_Kitchen_'+key,utensils.kitchen(key),key)

if not os.getenv('NOFOOD'):
    import food
    for label,fn,key in food.MENU:
        portion = fn()
        portion.floor()
        service = model.pottery(key)
        z = model.VESSELS[key][2]
        service.append(portion,(0,0,z))
        name = 'SM_Food_'+label.replace(' ','')
        export('Food',name,portion,label,vessel='SM_Restaurant_'+key,offset_mm=z)
        export('Plated',name+'_Plated',service,label)

(OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n')
if not draft and not os.getenv('RENDER_ONLY'):
    library()
if os.getenv('EXPORT_ONLY'):
    sys.exit(0)
studio()
for i,style in enumerate([] if os.getenv('FOODONLY') else utensils.SETS+['Cucina']):
    keys = ['SM_Kitchen_'+tool for tool in utensils.TOOLS] if i==3 else [
        f'SM_Restaurant_{item}_{style}' for item in utensils.PIECES]
    spacing = .096 if i==3 else .048
    items = [(k,(j-(len(keys)-1)/2)*spacing,0,-13) for j,k in enumerate(keys)]
    shot(items, OUT/'Previews'/(style+'.png'),63,0,560,600)
for r in sorted(report,key=lambda r: ['Plated','Ceramics','Food','Cutlery','Kitchen'].index(r['category'])):
    key,cat = r['name'],r['category']
    if os.getenv('FOODONLY') and cat!='Plated': continue
    if draft and cat in ['Food','Cutlery','Kitchen']:
        continue
    tool = cat in ['Cutlery','Kitchen']
    shot([(key,0,0,-31 if tool else 0)],OUT/cat/key/'preview.png',66 if tool else 39,
         0 if tool else 22,320 if tool else 560,320 if tool else 434)
