"""Soft Ink preview: Cycles render with the style-guide light, then the ink line from depth and normals (the same rule as the Unreal post process)."""
import math, sys, tempfile
from pathlib import Path
import numpy as np, bpy
from scipy import ndimage as nd
from PIL import Image
from kit import *

INK = np.array([0x3A, 0x24, 0x18]) / 255


def light(elev=38, azim=-128, sun=4.6, sky=1.15, warm="#FFECD0", haze=True):
    sc = bpy.context.scene; w = bpy.data.worlds.new("Sky"); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); sx = nt.nodes.new("ShaderNodeSeparateXYZ"); rp = nt.nodes.new("ShaderNodeValToRGB"); nt.links.new(tc.outputs["Generated"], sx.inputs[0]); nt.links.new(sx.outputs[2], rp.inputs[0]); nt.links.new(rp.outputs[0], bg.inputs[0])
    e = rp.color_ramp.elements; e[0].position = 0; e[0].color = srgb("#F6E3C2"); e[1].position = .55; e[1].color = srgb("#6FA9DE"); k = e.new(.12); k.color = srgb("#BFD9EA"); bg.inputs[1].default_value = sky
    l = bpy.data.lights.new("Sun", "SUN"); l.energy = sun; l.angle = math.radians(2.2); l.color = srgb(warm)[:3]; o = bpy.data.objects.new("Sun", l); sc.collection.objects.link(o); o.rotation_euler = (math.radians(90 - elev), 0, math.radians(azim + 90))


def camera(eye, at, fov=50):
    from mathutils import Vector
    c = bpy.data.cameras.new("Cam"); c.angle = math.radians(fov); o = bpy.data.objects.new("Cam", c); o.location = eye; o.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat("-Z", "Y").to_euler(); bpy.context.scene.collection.objects.link(o); bpy.context.scene.camera = o; c.clip_end = 3000; return o


def ground(size=60, tint="#86A650", z=0):
    b = Build("Ground"); n = 60; g = np.linspace(-size / 2, size / 2, n); P = np.array([[(x, y, z) for x in g] for y in g]); MATS["_Grass"] = dict(MATS["SoilDry"], tint=tint, grime="#4E7034", detail="Plaster", amt=.22, uv=4, nrm=.4, drift=.22); b.add(grid(P), "_Grass", b=.7); return b.object()


def render(out, w=1280, h=720, spp=48, exposure=.55, ink=1.0, look="AgX - Punchy"):
    import OpenEXR
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = spp; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5; sc.cycles.transparent_max_bounces = 24; sc.cycles.diffuse_bounces = 3; sc.cycles.adaptive_threshold = .04
    sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.film_transparent = False; vl = sc.view_layers[0]; vl.use_pass_z = vl.use_pass_normal = vl.use_pass_material_index = True; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = look; sc.view_settings.exposure = exposure
    f = tempfile.mktemp(suffix=".exr"); im = sc.render.image_settings
    if hasattr(im, "media_type"): im.media_type = "MULTI_LAYER_IMAGE"
    im.file_format = "OPEN_EXR_MULTILAYER"; im.color_depth = "32"; im.exr_codec = "ZIP"; sc.render.filepath = f; bpy.ops.render.render(write_still=True)
    ch = {f"{p.name()}.{k}": v for p in OpenEXR.File(f, separate_channels=True).parts for k, v in p.channels.items()}; g = lambda e: next(np.asarray(v.pixels) for k, v in ch.items() if k.endswith(e))
    Z = next(np.asarray(v.pixels) for k, v in ch.items() if "Depth" in k); N = np.stack([g("Normal." + a) for a in "XYZ"], -1)
    K = next(np.asarray(v.pixels) for k, v in ch.items() if "ndex" in k)
    # beauty: let Blender apply AgX
    if hasattr(im, "media_type"): im.media_type = "IMAGE"
    im.file_format = "PNG"; im.color_depth = "8"; p = tempfile.mktemp(suffix=".png"); bpy.data.images["Render Result"].save_render(p); A = np.asarray(Image.open(p).convert("RGB")).astype(np.float32) / 255
    if ink:
        Z = np.minimum(Z, 5000); d1 = lambda a, ax: np.abs(np.roll(a, -1, ax) - np.roll(a, 1, ax)); s = w / 1920
        iz = 1 / np.maximum(Z, .05); lap = sum(np.abs(np.roll(iz, 1, ax) + np.roll(iz, -1, ax) - 2 * iz) for ax in (0, 1)) / iz      # curvature of 1/z: zero on any flat plane
        ed = np.clip((lap - .012) * 55, 0, 1); nn = sum(1 - np.clip((np.roll(N, -1, ax) * np.roll(N, 1, ax)).sum(-1), -1, 1) for ax in (0, 1)); en = np.clip((nn - .42) * 2.2, 0, 1) * (np.abs(N).sum(-1) > .1)
        soft = nd.maximum_filter((K > 2.5).astype(np.float32), 2); fol = nd.maximum_filter(((K > 1.5) & (K < 2.5)).astype(np.float32), 3); gap = (nd.maximum_filter(Z, 2) - nd.minimum_filter(Z, 2)); ed = np.where(fol > 0, np.clip((gap - .7) * 1.2, 0, .36), ed); en = en * (fol == 0) * (soft == 0); ed = np.where((soft > 0) & (fol == 0), np.clip((gap - .5) * .8, 0, .30), ed); e = np.maximum(ed, en * .8); near = nd.minimum_filter(Z, 3); fade = np.clip(1 - (near - 14) / 30, 0, 1) ** .8; e = nd.gaussian_filter(e * fade, .35 + .25 * s) * (.42 + .5 * min(1, s)); e *= 1 - .8 * np.clip((nd.gaussian_filter(e, 7 * w / 1280) - .16) * 5, 0, 1); e = np.clip(e, 0, .72)[..., None] * ink; A = A * (1 - e) + INK * (.35 + .65 * A) * e
    bl = nd.gaussian_filter(np.clip(A - .78, 0, 1)[::4, ::4], (6, 6, 0)); bl = np.asarray(Image.fromarray((np.clip(bl, 0, 1) * 255).astype(np.uint8)).resize((w, h), Image.BILINEAR)) / 255; A = 1 - (1 - A) * (1 - bl * .5)
    y, x = np.mgrid[-1:1:h * 1j, -1:1:w * 1j]; A *= (1 - .13 * np.clip(x * x + y * y - .45, 0, 2))[..., None]; Image.fromarray((np.clip(A, 0, 1) * 255 + .5).astype(np.uint8)).save(out, quality=92); return out
