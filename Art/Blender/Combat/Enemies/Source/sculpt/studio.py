"""Blender side: load a finished sculpt as a mesh, light it like a night arena, and render previews (Cycles CPU)."""
import math
import bpy
import numpy as np
from mathutils import Vector


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def to_object(name, d):
    me = bpy.data.meshes.new(name); nv, nf = len(d["v"]), len(d["f"])
    me.vertices.add(nv); me.vertices.foreach_set("co", d["v"].astype(np.float32).ravel())
    me.loops.add(nf*3); me.loops.foreach_set("vertex_index", d["f"].astype(np.int32).ravel())
    me.polygons.add(nf); me.polygons.foreach_set("loop_start", np.arange(0, nf*3, 3, dtype=np.int32))
    me.update(calc_edges=True); me.shade_smooth()
    for key, val in (("col", d["color"]), ("orm", np.column_stack([d["ao"], d["rough"], d["metal"]])),
                     ("emi", d["emit"][:, None]*np.asarray(d["glow"], np.float32)[None])):
        a = me.attributes.new(key, 'FLOAT_COLOR', 'POINT'); a.data.foreach_set("color", np.column_stack([val, np.ones(nv)]).astype(np.float32).ravel())
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); return o


def vertex_material(o, name="M_Sculpt", emission=2.6):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    def attr(k):
        n = nt.nodes.new("ShaderNodeAttribute"); n.attribute_name = k; return n
    nt.links.new(attr("col").outputs["Color"], b.inputs["Base Color"])
    sp = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(attr("orm").outputs["Color"], sp.inputs[0])
    nt.links.new(sp.outputs[1], b.inputs["Roughness"]); nt.links.new(sp.outputs[2], b.inputs["Metallic"])
    nt.links.new(attr("emi").outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = emission
    o.data.materials.append(m); return m


def _light(kind, loc, target, energy, color, size):
    l = bpy.data.lights.new("L", kind); l.energy = energy; l.color = color; l.size = size
    o = bpy.data.objects.new("L", l); bpy.context.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o


def stage(h, fog=0.0):
    """Arena light for a creature of height h: warm key, cold fill, hot orange rims, over broken stone."""
    sc = bpy.context.scene; w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.030, 0.022, 0.022, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1.0
    t = (0, 0, h*0.55); e = h*h
    _light('AREA', (h*1.9, h*1.5, h*2.3), t, 135*e, (1.0, 0.91, 0.80), h*0.45)
    _light('AREA', (h*1.8, -h*2.2, h*0.9), t, 16*e, (0.55, 0.68, 1.0), h*1.6)
    _light('AREA', (-h*2.0, -h*1.5, h*1.9), t, 120*e, (1.0, 0.42, 0.18), h*0.7)
    _light('AREA', (-h*2.0, h*1.9, h*1.3), t, 75*e, (1.0, 0.50, 0.24), h*0.7)
    # a wall of lit smoke behind the monster, so its outline reads against haze as it does in the arena
    bpy.ops.mesh.primitive_uv_sphere_add(radius=h*9, segments=48, ring_count=24); d = bpy.context.object; d.name = "Haze"; m = bpy.data.materials.new("Haze"); m.use_nodes = True
    nt = m.node_tree; nt.nodes.remove(nt.nodes["Principled BSDF"]); em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs[0])
    ge = nt.nodes.new("ShaderNodeNewGeometry"); sx = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(ge.outputs["Position"], sx.inputs[0])
    ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 0.22/h*2; ns.inputs["Detail"].default_value = 6; nt.links.new(ge.outputs["Position"], ns.inputs["Vector"])
    mm = nt.nodes.new("ShaderNodeMath"); mm.operation = 'MULTIPLY_ADD'; mm.inputs[1].default_value = -0.13/h; nt.links.new(sx.outputs[2], mm.inputs[0]); nt.links.new(ns.outputs["Fac"], mm.inputs[2])
    rr = nt.nodes.new("ShaderNodeValToRGB"); rr.color_ramp.elements[0].position = 0.05; rr.color_ramp.elements[0].color = (0.012, 0.009, 0.011, 1)
    rr.color_ramp.elements[1].position = 0.72; rr.color_ramp.elements[1].color = (0.20, 0.062, 0.024, 1); nt.links.new(mm.outputs[0], rr.inputs[0]); nt.links.new(rr.outputs[0], em.inputs[0])
    em.inputs[1].default_value = 0.9; d.data.materials.append(m); d.visible_diffuse = d.visible_glossy = d.visible_shadow = False
    bpy.ops.mesh.primitive_plane_add(size=80); g = bpy.context.object; g.name = "Ground"; m = bpy.data.materials.new("Ground"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.75
    vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs["Scale"].default_value = 1.6
    no = nt.nodes.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 5; no.inputs["Detail"].default_value = 10
    r = nt.nodes.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].color = (0.012, 0.010, 0.010, 1); r.color_ramp.elements[1].color = (0.055, 0.046, 0.042, 1)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    for q in (vo, no):
        nt.links.new(tc.outputs["Object"], q.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMath"); mr.operation = 'MINIMUM'; mr.inputs[1].default_value = 0.05; nt.links.new(vo.outputs["Distance"], mr.inputs[0])
    ad = nt.nodes.new("ShaderNodeMath"); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = 9.0; nt.links.new(mr.outputs[0], ad.inputs[0]); nt.links.new(no.outputs["Fac"], ad.inputs[2])
    bu = nt.nodes.new("ShaderNodeBump"); bu.inputs["Distance"].default_value = 0.05; nt.links.new(ad.outputs[0], bu.inputs["Height"]); nt.links.new(bu.outputs[0], b.inputs["Normal"])
    nt.links.new(no.outputs["Fac"], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs["Base Color"]); g.data.materials.append(m)


def shoot(path, target, dist, az, el, res=(1100, 1100), samples=40, lens=60, scale=1.0):
    """Render from azimuth az (0 = straight ahead of the monster, +90 = its left) and elevation el, in degrees."""
    sc = bpy.context.scene; a, e = math.radians(az), math.radians(el); t = Vector(target)
    c = bpy.data.cameras.new("Cam"); c.lens = lens; o = bpy.data.objects.new("Cam", c); bpy.context.collection.objects.link(o)
    o.location = t + dist*Vector((math.cos(a)*math.cos(e), math.sin(a)*math.cos(e), math.sin(e)))
    o.rotation_euler = (t - o.location).to_track_quat('-Z', 'Y').to_euler(); sc.camera = o
    sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.samples = samples; cy.use_denoising = True; cy.max_bounces = 4
    cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.04; sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = int(100*scale)
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = 0.35
    sc.render.image_settings.file_format = 'JPEG' if str(path).endswith('jpg') else 'PNG'; sc.render.image_settings.quality = 92
    sc.render.filepath = str(path); bpy.ops.render.render(write_still=True); bpy.data.objects.remove(o)
