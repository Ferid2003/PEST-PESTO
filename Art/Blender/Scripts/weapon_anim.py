"""Pest & Pesto - rifle viewmodel animations (weapon-only, no arms).
Run: python weapon_anim.py <outdir> [render]
 -> <outdir>/Rifle/Anim/SK_Weapon_Rifle.{blend,fbx,glb} with actions
    A_Rifle_Reload_Empty, A_Rifle_Reload_Tactical, A_Rifle_Inspect
    and, with 'render', preview frames in Anim/Frames/<action>/ (mp4 assembled with ffmpeg).
Bones: root > weapon (gun body, pivots near the grip hand) > magazine / charging_handle / bolt."""
import bpy, math, os, sys
from mathutils import Vector, Matrix, Euler
import weapons as W

FPS = 30
GRIP = Vector((-0.04, 0.0, 0.01))      # where the firing hand would hold it: body rotates about here
MAG_PIVOT = Vector((0.08, 0.0, 0.012))


def join(objs, name):
    objs = [o for o in objs if o.type == 'MESH']
    with bpy.context.temp_override(active_object=objs[0], selected_editable_objects=objs):
        bpy.ops.object.join()
    o = objs[0]; o.name = name; o.data.name = name; return o

# ---------- posing ----------
def about(p, rot):  # rotation about pivot p
    return Matrix.Translation(p) @ rot.to_matrix().to_4x4() @ Matrix.Translation(-p)

def gun(loc=(0, 0, 0), rot=(0, 0, 0)):
    """Body delta: rotate about the grip (degrees, XYZ = roll, pitch, yaw), then offset."""
    return Matrix.Translation(loc) @ about(GRIP, Euler([math.radians(a) for a in rot], 'XYZ'))

def mag(drop=0.0, tilt=0.0, side=0.0):
    return (Matrix.Translation((0.03*tilt, side, -drop)) @
            about(MAG_PIVOT, Euler((0, -tilt*0.5, 0), 'XYZ')))

def slide(back):
    return Matrix.Translation((-back, 0, 0))

def key(arm, f, g=None, m=None, h=0.0, b=None):
    """g: body delta, m: magazine delta (in gun space), h: charging-handle travel, b: bolt travel (defaults to h)."""
    g = g or Matrix.Identity(4); m = m or Matrix.Identity(4); b = h if b is None else b
    pb = arm.pose.bones; rest = {n: arm.data.bones[n].matrix_local for n in pb.keys()}
    pb["root"].matrix = rest["root"]
    pb["weapon"].matrix = g @ rest["weapon"]; bpy.context.view_layer.update()
    pb["magazine"].matrix = g @ m @ rest["magazine"]
    pb["charging_handle"].matrix = g @ slide(h) @ rest["charging_handle"]
    pb["bolt"].matrix = g @ slide(b) @ rest["bolt"]
    bpy.context.view_layer.update()
    for p in pb:
        p.keyframe_insert("location", frame=f); p.keyframe_insert("rotation_quaternion", frame=f)

def new_action(arm, name, end):
    act = bpy.data.actions.new(name); act.use_fake_user = True
    arm.animation_data_create(); arm.animation_data.action = act
    act.frame_range = (0, end); act.use_frame_range = True
    return act

def ease(act, mode='BEZIER', cut=()):
    """Auto-clamped beziers everywhere; frames in `cut` get CONSTANT so the mag can teleport off-screen."""
    for fc in W_fcurves(act):
        for k in fc.keyframe_points:
            k.interpolation = 'CONSTANT' if int(round(k.co.x)) in cut else mode
            k.handle_left_type = k.handle_right_type = 'AUTO_CLAMPED'
        fc.update()

def W_fcurves(act):
    try:
        return [fc for l in act.layers for s in l.strips for cb in s.channelbags for fc in cb.fcurves]
    except AttributeError:
        return list(act.fcurves)


IDLE = gun()

def reload(arm, empty):
    """R-301-like rhythm: cant + lift, mag out, fresh mag up and slapped home; empty adds a sharp charge."""
    end = 96 if empty else 72
    act = new_action(arm, "A_Rifle_Reload_Empty" if empty else "A_Rifle_Reload_Tactical", end)
    K = lambda f, *a, **k: key(arm, f, *a, **k)
    cant = lambda s=1.0, z=0.0, x=0.0: gun((x, 0, 0.025*s + z), (-34*s, -6*s, 10*s))
    K(0, IDLE)
    K(7, cant(1.05))                                       # roll the mag well toward you
    K(10, cant(1.0), mag(0.004))                           # thumb the release
    K(13, cant(1.0, 0.004), mag(0.05, 0.15))               # mag slides free, gun bobs up as weight leaves
    K(19, cant(1.0), mag(0.35, 0.9))                       # falls away
    K(20, cant(1.0), mag(0.2, 0.4, -0.06))                 # (cut) fresh mag comes up from below, off-screen
    K(30, cant(1.02, -0.004), mag(0.05, 0.12))             # lined up under the well
    K(35, cant(1.0), mag(0.012, 0.03))                     # rocks in
    K(37, cant(0.96, 0.012, 0.004), mag(0.0))              # slap: gun kicks up
    K(41, cant(1.0, -0.003), mag(0.0))
    if not empty:
        K(52, gun((0, 0, 0.004), (-3, 1, -2)))
        K(60, gun((0, 0, -0.001), (1, 0, 0.5)))
        K(72, IDLE)
        ease(act, cut=(19,)); return act
    K(48, gun((0.0, 0, 0.02), (18, -4, 16)))              # roll the other way, handle to the hand
    K(52, gun((0.0, 0, 0.02), (19, -4, 17)), h=0.0)
    K(55, gun((0.004, 0, 0.022), (20, -5, 17)), h=0.1)    # rack it back hard
    K(58, gun((0.002, 0, 0.021), (19, -4, 17)), h=0.1)
    K(60, gun((-0.004, 0, 0.024), (17, -7, 16)), h=0.0)   # let it slam home, recoil jolt
    K(64, gun((0.0, 0, 0.018), (18, -3, 15)))
    K(78, gun((0, 0, -0.003), (3, 1, -2)))                 # back to aim with a small overshoot
    K(86, gun((0, 0, 0.001), (-1, 0, 0.5)))
    K(96, IDLE)
    ease(act, cut=(19,)); return act

def inspect(arm):
    act = new_action(arm, "A_Rifle_Inspect", 165)
    K = lambda f, *a, **k: key(arm, f, *a, **k)
    K(0, IDLE)
    K(18, gun((0.03, -0.01, 0.04), (12, -6, -30)))         # swing the detail side toward you
    K(45, gun((0.035, -0.012, 0.045), (15, -8, -34)))      # slow drift while you look
    K(62, gun((0.04, -0.005, 0.05), (42, -5, -16)))        # roll it over: optic and rail toward you
    K(76, gun((0.04, 0.0, 0.05), (50, -4, -10)))
    K(98, gun((0.04, 0.0, 0.048), (54, -6, -8)))
    K(112, gun((0.035, 0.0, 0.045), (8, -18, 8)))          # roll back, muzzle tipped up to check the coil
    K(122, gun((0.03, 0, 0.04), (-20, -10, 8)))            # turn the mag toward you
    K(127, gun((0.03, 0, 0.04), (-22, -10, 8)), mag(0.0))  # mag check
    K(131, gun((0.03, 0, 0.042), (-22, -10, 8)), mag(0.03, 0.05))
    K(138, gun((0.03, 0, 0.042), (-23, -10, 8)), mag(0.03, 0.05))
    K(141, gun((0.028, 0, 0.048), (-20, -11, 8)), mag(0.0))   # tap it home
    K(146, gun((0.02, 0, 0.03), (-10, -5, 4)))
    K(156, gun((0, 0, -0.003), (2, 1, -1)))
    K(165, IDLE)
    ease(act); return act


# ---------- preview render ----------
def preview(arm, acts, out):
    W.studio()
    sc = bpy.context.scene; sc.render.fps = FPS
    sc.cycles.samples = 16; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 960, 540
    sc.render.film_transparent = False
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.012, 0.013, 0.015, 1)
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = 1.0
    cd = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cd); sc.collection.objects.link(cam)
    loc, tgt = Vector((-0.5, -1.05, 0.26)), Vector((0.12, 0, -0.02))
    cam.location = loc; cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler(); cd.lens = 38
    sc.camera = cam; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
    for act in acts:
        arm.animation_data.action = act
        a, b = map(int, act.frame_range); sc.frame_start, sc.frame_end = a, b
        d = os.path.join(out, "Frames", act.name); os.makedirs(d, exist_ok=True)
        sc.render.filepath = os.path.join(d, "f_")
        bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    out = os.path.join([a for a in sys.argv[1:] if a != "render"][-1], "Rifle", "Anim"); os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m = W.wmats(); P = W.rifle(m)
    moving = {"magazine": P['mag'], "charging_handle": P['handle'], "bolt": P['bolt']}
    ids = {id(o) for v in moving.values() for o in v}
    groups = {"weapon": [o for o in bpy.context.scene.objects if o.type == 'MESH' and id(o) not in ids], **moving}
    joined = {n: join(objs, n) for n, objs in groups.items()}
    for n, o in joined.items():
        vg = o.vertex_groups.new(name=n); vg.add(range(len(o.data.vertices)), 1.0, 'REPLACE')
    sk = join([joined["weapon"], joined["magazine"], joined["charging_handle"], joined["bolt"]], "SK_Weapon_Rifle")
    # armature
    ad = bpy.data.armatures.new("Armature"); arm = bpy.data.objects.new("Armature", ad)
    bpy.context.scene.collection.objects.link(arm); bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='EDIT')
    def bone(name, head, parent=None, length=0.05):
        b = ad.edit_bones.new(name); b.head = head; b.tail = Vector(head) + Vector((length, 0, 0)); b.roll = 0
        if parent: b.parent = ad.edit_bones[parent]
    bone("root", (0, 0, 0), None, 0.1); bone("weapon", GRIP, "root"); bone("magazine", MAG_PIVOT, "weapon")
    bone("charging_handle", (0.177, -0.03, 0.069), "weapon", 0.03); bone("bolt", (0.04, 0.0, 0.047), "weapon", 0.04)
    bpy.ops.object.mode_set(mode='OBJECT')
    sk.parent = arm; md = sk.modifiers.new("Armature", 'ARMATURE'); md.object = arm
    for p in arm.pose.bones: p.rotation_mode = 'QUATERNION'
    acts = [reload(arm, True), reload(arm, False), inspect(arm)]
    tris = sum(len(p.vertices) - 2 for p in sk.data.polygons)
    print("TRIS", tris, "ACTIONS", [(a.name, tuple(a.frame_range)) for a in acts])
    arm.animation_data.action = acts[0]
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, "SK_Weapon_Rifle.blend"))
    for o in bpy.context.scene.objects: o.select_set(o in (arm, sk))
    bpy.ops.export_scene.fbx(filepath=os.path.join(out, "SK_Weapon_Rifle.fbx"), use_selection=True,
                             apply_scale_options='FBX_SCALE_UNITS', add_leaf_bones=False,
                             bake_anim=True, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False,
                             bake_anim_force_startend_keying=True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, "SK_Weapon_Rifle.glb"), export_format='GLB', use_selection=True,
                              export_animation_mode='ACTIONS')
    if "render" in sys.argv: preview(arm, acts, out)
