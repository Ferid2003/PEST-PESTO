"""Game side: reduce the dense sculpt to a light mesh, unwrap it, and bake the sculpt's detail into textures."""
import os
import bpy
import numpy as np
import xatlas
from scipy import sparse
from scipy.sparse import csgraph  # noqa: F401 (loads sparse.csgraph)
from . import detail
from .studio import to_object


def _small_patches(d, mask, limit, radius=0.045):
    """Vertices of separate glowing patches no wider than `radius` (eyes), largest first until `limit` vertices are used."""
    f = d["f"][mask[d["f"]].all(1)]; n = len(mask); A = sparse.csr_matrix((np.ones(len(f)*2, np.int8), (f[:, :2].T.ravel(), f[:, 1:].T.ravel())), shape=(n, n))
    lab = sparse.csgraph.connected_components(A, directed=False)[1]; keep = np.zeros(n, bool); used = 0; at = np.flatnonzero(mask); size = np.bincount(lab[at], minlength=lab.max() + 1)
    for c in np.argsort(-size):
        if size[c] < 40 or used + size[c] > limit:
            if size[c] < 40:
                break
            continue
        i = at[lab[at] == c]
        if np.ptp(d["v"][i], axis=0).max() <= radius*2:
            keep[i] = True; used += len(i)
    print(f"  {used} vertices kept whole for the eyes"); return keep


def light_mesh(name, d, tris, size):
    """Quadric reduction to about `tris` triangles, then an automatic UV atlas."""
    me = bpy.data.meshes.new("Rough"); me.from_pydata(d["v"].tolist(), [], d["f"].tolist()); me.update()
    o = bpy.data.objects.new("Rough", me); bpy.context.collection.objects.link(o)
    glow = d["emit"] > 0.12*d["emit"].max(); eye = _small_patches(d, glow, tris//8); g = o.vertex_groups.new(name="Reduce")   # a low weight keeps detail
    for pick, weight in ((~glow, 1.0), (glow & ~eye, 0.93), (eye, 0.0)):                                          # small round eyes keep every triangle
        g.add(np.flatnonzero(pick).tolist(), weight, 'REPLACE')
    q = o.modifiers.new("Reduce", 'DECIMATE'); q.ratio = tris/len(me.polygons); q.use_collapse_triangulate = True; q.vertex_group = "Reduce"; q.vertex_group_factor = 1.0
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles()
    v = np.empty(len(e.vertices)*3, np.float32); e.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
    f = np.empty(len(e.loop_triangles)*3, np.int32); e.loop_triangles.foreach_get("vertices", f); f = f.reshape(-1, 3)
    bpy.data.objects.remove(o); keep = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2]); f = f[keep].astype(np.uint32)
    a = xatlas.Atlas(); a.add_mesh(v, f); c = xatlas.ChartOptions(); c.max_iterations = 3; c.max_cost = 9.0
    p = xatlas.PackOptions(); p.padding = 5; p.resolution = size; p.bruteForce = False; a.generate(c, p)
    vm, fi, uv = a[0]; used = a.utilization
    me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], f.tolist()); me.update()
    lay = me.uv_layers.new(name="UVMap"); lay.data.foreach_set("uv", uv[fi.ravel()].astype(np.float32).ravel())
    me.shade_smooth(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    print(f"  light mesh {len(f)} tris, {a.chart_count} UV charts, atlas use {used if np.isscalar(used) else used[0]:.2f}")
    return o


def bake(low, d, folder, size, reach):
    """Bake base colour, normal, occlusion/roughness/metal and glow from the sculpt onto `low`."""
    os.makedirs(folder, exist_ok=True); sc = bpy.context.scene; name = low.name.replace("SM_Enemy_", "T_Enemy_")
    high = to_object("High", d); hm = bpy.data.materials.new("HighBake"); hm.use_nodes = True; nt = hm.node_tree
    em = nt.nodes.new("ShaderNodeEmission"); at = nt.nodes.new("ShaderNodeAttribute"); nt.links.new(at.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs[0]); high.data.materials.append(hm)
    m = bpy.data.materials.new(low.name.replace("SM_", "M_")); m.use_nodes = True; low.data.materials.append(m); ln = m.node_tree
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 1; sc.render.use_persistent_data = True
    b = sc.render.bake; b.use_selected_to_active = True; b.cage_extrusion = reach; b.max_ray_distance = reach*2.2; b.margin = 8
    for o in bpy.data.objects:
        o.select_set(o in (high, low))
    bpy.context.view_layer.objects.active = low; imgs = {}
    for key, attr, srgb in (("BC", "col", True), ("ORM", "orm", False), ("E", "emi", True), ("N", None, False)):
        im = bpy.data.images.new(f"{name}_{key}", size, size, alpha=False, is_data=not srgb)
        t = ln.nodes.new("ShaderNodeTexImage"); t.image = im; ln.nodes.active = t; t.label = key
        if attr:
            at.attribute_name = attr
            if key in ("E", "ORM"):                                                          # keep hot spots inside 0..1
                a = high.data.attributes["emi"]; q = np.empty(len(d["v"])*4, np.float32); a.data.foreach_get("color", q); a.data.foreach_set("color", np.clip(q, 0, 1))
            bpy.ops.object.bake(type='EMIT')
        else:
            bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT')
        imgs[key] = t
    bpy.data.objects.remove(high); detail.add(low, d, {k: t.image for k, t in imgs.items()}, size)
    for key, t in imgs.items():
        if key in ("E", "ORM"):                                                             # glow and roughness are fine at half size
            t.image.scale(size//2, size//2)
        t.image.filepath_raw = os.path.join(folder, f"{name}_{key}.png"); t.image.file_format = 'PNG'; t.image.save()
    _wire(ln, imgs); return m


def _wire(nt, t):
    b = nt.nodes["Principled BSDF"]; nt.links.new(t["BC"].outputs[0], b.inputs["Base Color"])
    sp = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(t["ORM"].outputs[0], sp.inputs[0])
    nt.links.new(sp.outputs[1], b.inputs["Roughness"]); nt.links.new(sp.outputs[2], b.inputs["Metallic"])
    nm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(t["N"].outputs[0], nm.inputs["Color"]); nt.links.new(nm.outputs[0], b.inputs["Normal"])
    nt.links.new(t["E"].outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 2.6


def export(o, base):
    """Write .blend (textures by relative path), .fbx and .glb next to each other."""
    for q in bpy.data.objects:
        q.select_set(q == o)
    bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath=base + ".fbx", use_selection=True, object_types={'MESH'}, axis_forward='-Z', axis_up='Y', apply_unit_scale=True,
                             mesh_smooth_type='FACE', use_tspace=True, path_mode='RELATIVE')
    bpy.ops.export_scene.gltf(filepath=base + ".glb", export_format='GLB', use_selection=True, export_image_format='JPEG', export_jpeg_quality=88)
    bpy.ops.wm.save_as_mainfile(filepath=base + ".blend", compress=True, relative_remap=True)
