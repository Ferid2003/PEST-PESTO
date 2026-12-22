"""Rig, animate and export the monsters from their finished meshes.

  python build_rig.py [Name ...]                 skeletal mesh and clips as FBX, next to the static mesh
  python build_rig.py Husk --sheet Walk          contact sheet of one clip, into /tmp/prev
  python build_rig.py Husk --film Walk Run       rendered clip, into /tmp/prev
  python build_rig.py --stretch                  numbers only: where the skin stretches too far
Set MONSTERS to read the SM_Enemy_<Name>.blend files from another folder.
"""
import json, math, os, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix

HERE = Path(__file__).resolve().parent; ROOT = HERE.parent; CM = 100.0; SRC = Path(os.environ.get("MONSTERS", ROOT)); FPS = 30
sys.path[:0] = [str(HERE), str(ROOT/"Source")]
import motion, skeletons, solve


def load(name):
    bpy.ops.wm.read_factory_settings(use_empty=True); p = SRC/name/f"SM_Enemy_{name}.blend"
    with bpy.data.libraries.load(str(p)) as (src, dst):
        dst.objects = [f"SM_Enemy_{name}"]
    o = dst.objects[0]; bpy.context.collection.objects.link(o); o.name = o.data.name = f"SK_Enemy_{name}"; o.data.transform(o.matrix_world); o.matrix_world = Matrix(); return o


def skeleton(name, rig, mesh, F, apart=()):
    a = bpy.data.armatures.new(f"Skel_{name}"); o = bpy.data.objects.new("Armature", a); bpy.context.collection.objects.link(o); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode='EDIT')
    for n, (par, h, t) in rig.bones.items():
        b = a.edit_bones.new(n); b.head, b.tail = h, t; b.parent = a.edit_bones[par] if par else None
    bpy.ops.object.mode_set(mode='OBJECT')
    me = mesh.data; V = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3).astype(float); E = np.empty(len(me.edges)*2, np.int32); me.edges.foreach_get("vertices", E)
    names = list(rig.bones); W, torn = solve.weights(V, E.reshape(-1, 2), F, names, apart=apart)
    for i, n in enumerate(names):
        g = mesh.vertex_groups.new(name=n); idx = np.nonzero(W[:, i])[0]
        for w in np.unique(np.round(W[idx, i], 3)):
            g.add(idx[np.round(W[idx, i], 3) == w].tolist(), float(w), 'REPLACE')
    if torn.any():                                                                          # cut skin that fused two limbs in the bind pose
        import bmesh
        at = me.attributes.new("was", 'INT', 'POINT'); at.data.foreach_set("value", np.arange(len(V), dtype=np.int32)); bm = bmesh.new(); bm.from_mesh(me); bm.edges.ensure_lookup_table(); faces = {f for i in np.nonzero(torn)[0] for f in bm.edges[int(i)].link_faces}; print(name, "cut", len(faces), "faces between limbs")
        bmesh.ops.delete(bm, geom=list(faces), context='FACES'); bm.to_mesh(me); bm.free()
        was = np.empty(len(me.vertices), np.int32); me.attributes["was"].data.foreach_get("value", was); me.attributes.remove(me.attributes["was"]); V, W = V[was], W[was]
    m = mesh.modifiers.new("Armature", 'ARMATURE'); m.object = o; mesh.parent = o; return o, V, W


def bake(arm, rig, name, clip, length, loop, scale=None, unit=1.0):
    """Write one clip as an action of plain rotation, location and scale keys. unit: size of the armature against the rig, 100 on export."""
    n = max(2, int(round(length*FPS))); act = bpy.data.actions.new(f"A_{name}_{clip[0]}"); arm.animation_data_create(); arm.animation_data.action = act; rest = {b.name: b.matrix_local.copy() for b in arm.data.bones}; last = {}
    for f in range(n + 1):
        t = length*((f % n) if loop else f)/n; D = {b: Matrix.Translation(m.translation*(unit - 1)) @ m for b, m in ((b, Matrix(q.tolist())) for b, q in rig.solve(**clip[1](t)).items())}
        for bn, (par, _, _) in rig.bones.items():
            pb = arm.pose.bones[bn]; M = D[bn] @ rest[bn]; L = rest[bn].inverted() @ (rest[par] @ (D[par] @ rest[par]).inverted() @ M if par else M)
            loc, q, _ = L.decompose(); q = q if bn not in last or last[bn].dot(q) >= 0 else -q; last[bn] = q
            pb.rotation_mode = 'QUATERNION'; pb.location, pb.rotation_quaternion = loc, q; pb.keyframe_insert("location", frame=f); pb.keyframe_insert("rotation_quaternion", frame=f)
            if scale and bn in scale:
                s = float(motion.track(scale[bn], t)); pb.scale = (s, s, s); pb.keyframe_insert("scale", frame=f)
    act.use_fake_user = True; act.frame_range = (0, n); return act, n


def stretch(name, rig, V, W, E, clips):
    """How far skin edges stretch over all clips. Finds limbs that stick together and bad weights."""
    names = list(rig.bones); L0 = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1); H = np.c_[V, np.ones(len(V))]; dom = W.argmax(1); size = np.ptp(V, axis=0).max()
    for c, spec in clips.items():
        worst = np.zeros(len(E))
        for t in np.linspace(0, spec[0], 9):
            D = rig.solve(**spec[1](t)); P = np.einsum("vb,bij,vj->vi", W, np.array([D[n] for n in names]), H, optimize=True)[:, :3]; worst = np.maximum(worst, np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1) - L0)
        bad = np.nonzero(worst > .035*size)[0]; pairs = {}
        for e in bad:
            k = tuple(sorted((names[dom[E[e, 0]]], names[dom[E[e, 1]]]))); n, w = pairs.get(k, (0, 0)); pairs[k] = (n + 1, max(w, worst[e]))
        print(f"{name:12}{c:13} worst {worst.max()*100:5.1f} cm", {f"{a}/{b}": f"{n} edges, {w*100:.0f} cm" for (a, b), (n, w) in sorted(pairs.items(), key=lambda q: -q[1][1])[:5]})


def clear(arm):
    if arm.animation_data:
        arm.animation_data.action = None
    for b in arm.pose.bones:
        b.location, b.rotation_quaternion, b.scale = (0, 0, 0), (1, 0, 0, 0), (1, 1, 1)


def fbx(path, objs, anim):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(filepath=str(path), use_selection=True, object_types={'ARMATURE', 'MESH'}, add_leaf_bones=False, bake_anim=anim, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False, bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0,
                             axis_forward='X', axis_up='Z', apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE', mesh_smooth_type='FACE', use_tspace=False, path_mode='STRIP')


def film(name, arm, rig, clips, wanted, sheet, res):
    from sculpt import studio
    h = float(max((arm.matrix_world @ v.co).z for v in arm.children[0].data.vertices)); studio.stage(h); sc = bpy.context.scene; out = Path("/tmp/prev"); out.mkdir(exist_ok=True)
    c = bpy.data.cameras.new("Cam"); c.lens = 55; cam = bpy.data.objects.new("Cam", c); sc.collection.objects.link(cam); sc.camera = cam; from mathutils import Vector
    az = math.radians(float(os.environ.get("AZ", 62))); L = max(h, .8*max(arm.children[0].dimensions[:2])); tgt = Vector((0, 0, h*.45)); cam.location = tgt + Vector((math.cos(az), math.sin(az), .22))*L*float(os.environ.get("DIST", 2.9)); cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.samples = 6 if sheet else int(os.environ.get("SPP", 8)); cy.use_denoising = True; cy.max_bounces = 2; sc.render.use_persistent_data = True; sc.render.resolution_x, sc.render.resolution_y = res; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .8
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 90; ground = bpy.data.objects["Ground"]
    for w in wanted:
        clear(arm); act, n = bake(arm, rig, name, (w, clips[w][1]), clips[w][0], clips[w][2], clips[w][3] if len(clips[w]) > 3 else None); speed = motion.SPEED[name].get(w, 0); reps = 1 if sheet or not clips[w][2] else max(1, round(1.7/clips[w][0])); frames = [round(n*i/8) for i in range(8)] if sheet and clips[w][2] else [round(n*i/7) for i in range(8)] if sheet else range(n*reps)
        for j, f in enumerate(frames):
            sc.frame_set(f % n if clips[w][2] else f); ground.location.x = -speed*f/FPS; sc.render.filepath = str(out/f"{name}_{w}_{j:03d}.jpg"); bpy.ops.render.render(write_still=True)
        if sheet:
            from PIL import Image
            im = [Image.open(out/f"{name}_{w}_{j:03d}.jpg") for j in range(8)]; S = Image.new("RGB", (res[0]*4, res[1]*2))
            for j, q in enumerate(im):
                S.paste(q, (res[0]*(j % 4), res[1]*(j//4)))
            S.save(out/f"sheet_{name}_{w}.jpg", quality=88)


def main():
    a = sys.argv[1:]; names = [n for n in a if n in skeletons.ALL] or list(skeletons.ALL); mode = next((m for m in ("--sheet", "--film") if m in a), None); report = {}
    for name in names:
        mesh = load(name); rig, F, extra = skeletons.ALL[name](); arm, V, W = skeleton(name, rig, mesh, F, extra.get("apart", ())); clips = motion.ALL[name](rig, extra)
        if "--stretch" in a:
            me = mesh.data; E = np.empty(len(me.edges)*2, np.int32); me.edges.foreach_get("vertices", E); stretch(name, rig, V, W, E.reshape(-1, 2), clips); continue
        if mode:
            film(name, arm, rig, clips, [c for c in a[a.index(mode) + 1:] if c in clips] or list(clips), mode == "--sheet", (360, 300) if mode == "--sheet" else (600, 460)); continue
        # Unreal wants centimetres. Scaling the data itself keeps every bone at scale 1.
        out = Path(os.environ.get("OUT", ROOT))/name; (out/"Anims").mkdir(parents=True, exist_ok=True); sc = bpy.context.scene; sc.render.fps = FPS; sc.unit_settings.scale_length = 1/CM; mesh.data.transform(Matrix.Scale(CM, 4)); arm.data.transform(Matrix.Scale(CM, 4))
        fbx(out/f"SK_Enemy_{name}.fbx", [arm, mesh], False)
        for c, spec in clips.items():
            clear(arm); act, n = bake(arm, rig, name, (c, spec[1]), spec[0], spec[2], spec[3] if len(spec) > 3 else None, CM); sc.frame_start, sc.frame_end = 0, n; fbx(out/"Anims"/f"A_{name}_{c}.fbx", [arm], True)
        clear(arm); bpy.ops.wm.save_as_mainfile(filepath=str(out/f"SK_Enemy_{name}.blend"), compress=True)
        f = skeletons.FACTS[name]; ue = lambda p: [round(p[0]*CM, 1), round(-p[1]*CM, 1), round(p[2]*CM, 1)]
        report[name] = dict(bones=len(rig.bones), clips={c: dict(seconds=s[0], loop=s[2], speed=round(motion.SPEED[name].get(c, 0)*CM)) for c, s in clips.items()}, legs=[leg["chain"][:3] for leg in rig.legs.values()], look=f["look"], tilt=f["tilt"], height=round(float(np.max([v.co.z for v in mesh.data.vertices]))),
                            muzzle=dict(bone=f["muzzle"][0], centre=ue(f["muzzle"][1])), weak=[dict(bone=b, centre=ue(p), radius=round(r*CM, 1)) for b, p, r in f["weak"]]); print(name, len(clips), "clips")
    if report:
        p = HERE/"rigs.json"; old = json.loads(p.read_text()) if p.exists() else {}; p.write_text(json.dumps(old | report, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
