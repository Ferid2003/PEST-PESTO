"""Hard-surface building blocks for the kitchen props. All inputs are in centimetres.

Every part is a bmesh with one material. Parts are converted to objects, joined per
asset and exported in metres with the pivot at the bottom centre (or at a named hinge).
"""
from math import tau, cos, sin, radians, copysign
import bpy, bmesh
from mathutils import Vector, Matrix, Euler

CM = .01


def srgb(code):
    """Hex sRGB to linear RGBA for Blender."""
    out = []
    for i in (0, 2, 4):
        c = int(code[i:i+2], 16)/255
        out.append(c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4)
    return (*out, 1)


# Palette from the master art direction, plus a few neutral metals the props need.
PALETTE = {
    'Cream':       ('F5DCAD', .42, 0),
    'BottleGreen': ('20504A', .30, 0),
    'Sage':        ('518476', .32, 0),
    'Terracotta':  ('C0633D', .55, 0),
    'HoneyOak':    ('B57140', .52, 0),
    'Chestnut':    ('75412B', .48, 0),
    'Brass':       ('E0A556', .30, 1),
    'Ivory':       ('FFF1D0', .34, 0),
    'DeepRed':     ('AA3931', .36, 0),
    'Lemon':       ('FBB320', .38, 0),
    'Steel':       ('C9CFD3', .27, 1),
    'BrushedSteel':('A7ACAF', .4, 1),
    'Copper':      ('D98457', .30, 1),
    'CastIron':    ('302C2B', .58, .55),
    'Enamel':      ('22201F', .40, 0),
    'Glass':       ('1D2624', .05, 0),
}
_mats = {}


def material(name):
    if name in _mats:
        return _mats[name]
    code, rough, metal = PALETTE[name]
    m = bpy.data.materials.new('M_Kitchen_'+name)
    m.use_nodes = True
    bs = m.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = srgb(code)
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Metallic'].default_value = metal
    m.diffuse_color = srgb(code)
    if name == 'Glass':
        bs.inputs['Alpha'].default_value = .6
        bs.inputs['Coat Weight'].default_value = 1
        m.surface_render_method = 'BLENDED'
    _mats[name] = m
    return m


class Part:
    """A bmesh with a material name, still in centimetres."""
    def __init__(self, bm, mat):
        self.bm, self.mat = bm, mat

    def move(self, loc=(0, 0, 0), rot=(0, 0, 0), scale=None):
        if scale:
            bmesh.ops.scale(self.bm, vec=Vector(scale), verts=self.bm.verts)
        bmesh.ops.rotate(self.bm, matrix=Euler(rot).to_matrix(), verts=self.bm.verts)
        bmesh.ops.translate(self.bm, vec=Vector(loc), verts=self.bm.verts)
        return self


def rbox(size, loc, radius, mat, segs=4, rot=(0, 0, 0), edges=None):
    """Rounded box. size/loc in cm; loc is the box centre. edges='vertical' bevels only Z edges."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if radius > 0:
        sel, cap = bm.edges[:], min(size)
        if edges == 'vertical':
            sel = [e for e in sel if abs((e.verts[0].co-e.verts[1].co).normalized().z) > .9]
            cap = min(size[:2])
        bmesh.ops.bevel(bm, geom=sel, offset=min(radius, cap*.49), segments=segs,
                        profile=.5, affect='EDGES', clamp_overlap=True)
    return Part(bm, mat).move(loc, rot)


def cyl(r, depth, loc, mat, rot=(0, 0, 0), n=24, bevel=0, r2=None, segs=2):
    """Cylinder (or cone with r2) along local Z, centred on loc, caps softened by bevel."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=n,
                          radius1=r, radius2=r if r2 is None else r2, depth=depth)
    if bevel:
        caps = [e for e in bm.edges if len(e.link_faces) == 2 and
                abs(e.link_faces[0].normal.dot(e.link_faces[1].normal)) < .5]
        bmesh.ops.bevel(bm, geom=caps, offset=bevel, segments=segs, profile=.5,
                        affect='EDGES', clamp_overlap=True)
    return Part(bm, mat).move(loc, rot)


def lathe(profile, mat, n=32, loc=(0, 0, 0), rot=(0, 0, 0), phase=0):
    """Surface of revolution around Z. profile is a list of (radius, z); r=0 collapses to a pole."""
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        if r <= 1e-6:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([bm.verts.new((r*cos(tau*j/n+phase), r*sin(tau*j/n+phase), z)) for j in range(n)])
    for a, b in zip(rings, rings[1:]):
        for j in range(n):
            quad = [a[j % len(a)], a[(j+1) % len(a)], b[(j+1) % len(b)], b[j % len(b)]]
            face = []
            for v in quad:
                if v not in face:
                    face.append(v)
            if len(face) >= 3:
                bm.faces.new(face)
    for ring in (rings[0], rings[-1]):
        if len(ring) > 1:
            bm.faces.new(ring)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return Part(bm, mat).move(loc, rot)


def loft(sections, mat, n=16, power=.6, loc=(0, 0, 0), rot=(0, 0, 0)):
    """Superellipse sections swept along Y. Each section: (y, width_x, height_z[, cx, cz]).
    A zero width collapses the end to a point, which rounds the end off."""
    bm = bmesh.new()
    sp = lambda t: copysign(abs(t)**power, t)
    rings = []
    for y, w, h, *c in sections:
        cx, cz = (c+[0, 0])[:2]
        if w <= 0:
            rings.append([bm.verts.new((cx, y, cz))])
        else:
            rings.append([bm.verts.new((cx+w/2*sp(cos(tau*j/n)), y, cz+h/2*sp(sin(tau*j/n))))
                          for j in range(n)])
    for a, b in zip(rings, rings[1:]):
        for j in range(n):
            face = []
            for v in [a[j % len(a)], b[j % len(b)], b[(j+1) % len(b)], a[(j+1) % len(a)]]:
                if v not in face:
                    face.append(v)
            if len(face) >= 3:
                bm.faces.new(face)
    for ring in (rings[0], rings[-1]):
        if len(ring) > 1:
            bm.faces.new(ring)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return Part(bm, mat).move(loc, rot)


def torus(R, r, loc, mat, rot=(0, 0, 0), n=32, m=10):
    prof = [(R+r*cos(tau*k/m), r*sin(tau*k/m)) for k in range(m)]
    bm = bmesh.new()
    rings = [[bm.verts.new((rr*cos(tau*j/n), rr*sin(tau*j/n), z)) for j in range(n)] for rr, z in prof]
    for k in range(m):
        a, b = rings[k], rings[(k+1) % m]
        for j in range(n):
            bm.faces.new([a[j], a[(j+1) % n], b[(j+1) % n], b[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return Part(bm, mat).move(loc, rot)


def rod(p0, p1, r, mat, n=10):
    """Round bar between two points with domed ends."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1-p0
    part = loft([(0, 0, 0), (r*.35, r*1.6, r*1.6), (r, r*2, r*2), (d.length-r, r*2, r*2),
                 (d.length-r*.35, r*1.6, r*1.6), (d.length, 0, 0)], mat, n, 1)
    q = d.normalized().to_track_quat('Y', 'Z')
    bmesh.ops.rotate(part.bm, matrix=q.to_matrix(), verts=part.bm.verts)
    bmesh.ops.translate(part.bm, vec=p0, verts=part.bm.verts)
    return part


def to_object(name, part, collection):
    me = bpy.data.meshes.new(name)
    bmesh.ops.scale(part.bm, vec=(CM, CM, CM), verts=part.bm.verts)
    part.bm.to_mesh(me)
    part.bm.free()
    me.materials.append(material(part.mat))
    ob = bpy.data.objects.new(name, me)
    collection.objects.link(ob)
    return ob


def boolean(target, cutters, op='DIFFERENCE'):
    """Apply an exact boolean. Cutter materials carry over onto the cut faces."""
    for c in cutters:
        mod = target.modifiers.new('cut', 'BOOLEAN')
        mod.operation, mod.solver, mod.object = op, 'EXACT', c
        mod.material_mode = 'TRANSFER'
        c.hide_render = c.hide_viewport = True
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(target.evaluated_get(dg))
    old = target.data
    target.modifiers.clear()
    target.data = me
    bpy.data.meshes.remove(old)
    for c in cutters:
        bpy.data.objects.remove(c)
