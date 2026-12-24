"""Soft Ink: hand mill, hand olive press, flour sack and oil bottle, plus the inventory icons of the farm.

    python farm_goods.py models <folder>            # FBX and .json per model
    python farm_goods.py icons <folder> [names]     # T_Icon_<Item>.png, 256 px, see-through
    python farm_goods.py look <file.png>            # quick render of the two machines
"""
from kit import *
import crops2, farm
from farm import sack
from restaurant import bottle, plank
from PIL import Image
from scipy import ndimage as nd

REG = {}
def asset(name): return lambda f: REG.setdefault(name, f)


def disc(r0, r1, h, bev=.012):
    """A ring: the hole has radius r0."""
    return lathe([(r0, h), (r0, 0), (r1 - bev, 0), (r1, bev), (r1, h - bev), (r1 - bev, h), (r0, h)], 40, 40, cap=False)


def trestle(b, w, d, h):
    for sx in (-1, 1):
        for sy in (-1, 1): plank(b, .085, .085, h - .06, "Chestnut", T(sx * (w / 2 - .07), sy * (d / 2 - .06), 0), .008, .010)
        plank(b, .05, d - .16, .07, "Chestnut", T(sx * (w / 2 - .07), 0, .20), .004)
    plank(b, w - .16, .05, .07, "Chestnut", T(0, 0, .20), .004)
    n = 4
    for i in range(n): plank(b, w, d / n - .006, .06, "Oak", T(0, (i - (n - 1) / 2) * d / n, h - .06), .004, .006)


@asset("SM_Farm_HandMill")
def handmill(b):
    """Two millstones on an oak trestle. The crank stands on the runner stone, flour runs down the chute (+X) into a sack."""
    h = .66; trestle(b, .92, .78, h)
    b.add(disc(.02, .335, .12, .016), "Limestone", T(0, 0, h)); b.add(disc(.26, .37, .055, .010), "Oak", T(0, 0, h - .002))
    b.add(disc(.05, .30, .115, .022), "FieldStone", T(0, 0, h + .125) @ RX(.6))
    for i in range(3): b.add(tube([(.30 * math.cos(t), .30 * math.sin(t), h + .165 + .012 * i) for t in np.linspace(0, 2 * pi, 40)], .0045, 6, False), "Iron")
    b.add(lathe([(.045, 0), (.105, .13), (.112, .13), (.112, .118), (.055, -.005)], 26, 50, cap=False), "OakPale", T(0, 0, h + .235))     # hopper
    b.add(lathe([(.090, 0), (.05, .022), (.001, .030)], 22, 80, cap=False), "WheatEar", T(0, 0, h + .335))
    b.add(tube([(-.235, 0, h + .23), (-.235, 0, h + .27)], .020, 12), "Iron"); b.add(tube([(-.235, 0, h + .27), (-.235, 0, h + .30), (-.236, 0, h + .42), (-.235, 0, h + .435)], [.017, .023, .021, .012], 14), "Oak")
    for sy in (-1, 1): plank(b, .30, .016, .075, "Oak", T(.45, sy * .075, h - .035) @ RY(24), .003)
    plank(b, .32, .15, .014, "OakPale", T(.45, 0, h - .045) @ RY(24), .003); b.add(grid(np.array([[(x, y, .001 + .012 * (1 - (y / .06) ** 2)) for x in np.linspace(-.14, .14, 9)] for y in np.linspace(-.06, .06, 7)]), angle=80), "Flour", T(.45, 0, h - .029) @ RY(24))
    P = []
    for j, (r, z) in enumerate(((.10, 0), (.145, .03), (.155, .14), (.145, .25), (.135, .30), (.165, .335), (.160, .30), (.12, .285))): P.append([(r * (1 + .06 * math.sin(3 * a + j)) * math.cos(a), r * .9 * (1 + .05 * math.sin(5 * a + j)) * math.sin(a), z) for a in np.linspace(0, 2 * pi, 30, endpoint=False)])
    b.push(T(.655, 0, 0)); b.add(grid(np.array(P), closed_u=True, angle=80), "Burlap"); b.add(lathe([(.135, .27), (.08, .305), (.001, .325)], 24, 80, cap=False), "Flour"); b.pop()
    b.ground(.14, .5)


@asset("SM_Farm_OlivePress")
def olivepress(b):
    """A screw press: oak frame, iron screw with a turning bar, woven mats, a stone tray and a jar for the oil (+X)."""
    for sy in (-1, 1): plank(b, .13, .13, 1.52, "Chestnut", T(0, sy * .43, 0), .012, .014); plank(b, .62, .12, .10, "Chestnut", T(0, sy * .43, 0), .006, .010)
    plank(b, .20, 1.10, .17, "Chestnut", T(0, 0, 1.40), .008, .014); plank(b, .30, .78, .12, "Oak", T(0, 0, .30), .006, .010)
    for sy in (-1, 1): [b.add(lathe([(.022, 0), (.022, .012), (.012, .020), (.001, .021)], 6, 20), "Iron", T(.066, sy * .43, z) @ RY(90)) for z in (.36, 1.46)]
    b.add(lathe([(.29, 0), (.33, .015), (.34, .075), (.325, .085), (.305, .080), (.295, .040), (.001, .034)], 40, 45, cap=False), "Limestone", T(0, 0, .42))
    b.add(tube([(.30, 0, .468), (.39, 0, .462), (.43, 0, .452)], [.030, .024, .021], 12), "Limestone"); b.add(tube([(.425, 0, .455), (.442, 0, .435), (.447, 0, .33), (.447, 0, .27)], [.006, .006, .004, .0035], 8), "OilGold")
    for i in range(7): b.add(lathe([(.03, 0), (.215, .001), (.232, .014), (.238, .026), (.225, .040), (.03, .042)], 34, 60), "Wicker", T(.004 * math.sin(i * 2), .004 * math.cos(i * 3), .458 + i * .047) @ RZ(i * 50))
    for i in range(16): a = i * 2.4; b.add(crops2.olive(.012), "OliveFruit" if i % 3 else "OliveGreen", T(.262 * math.cos(a), .262 * math.sin(a), .468) @ RZ(i * 50) @ RY(84))
    b.add(disc(.001, .215, .05, .010), "Oak", T(0, 0, .79)); b.add(disc(.001, .075, .06, .010), "Iron", T(0, 0, .84))
    b.add(tube([(0, 0, .88), (0, 0, 1.66)], .032, 16), "Steel"); b.add(tube([(.034 * math.cos(t), .034 * math.sin(t), .92 + .0052 * t) for t in np.linspace(0, 2 * pi * 21, 21 * 14)], .0062, 5), "Steel")
    b.add(disc(.030, .085, .06, .012), "Iron", T(0, 0, 1.57)); b.add(disc(.030, .062, .11, .012), "Iron", T(0, 0, 1.02))
    b.add(tube([(-.50 * math.cos(.5), -.50 * math.sin(.5), 1.075), (0, 0, 1.075), (.50 * math.cos(.5), .50 * math.sin(.5), 1.075)], [.017, .021, .017], 12, wob=.05), "Oak")
    b.add(lathe([(.075, 0), (.105, .02), (.125, .10), (.105, .19), (.070, .225), (.082, .245), (.074, .245), (.060, .225), (.001, .215)], 28, 60, cap=False), "Terracotta", T(.447, 0, 0)); b.ground(.16, .55)


@asset("SM_Food_Flour")
def flour(b):
    sack(b, .24, .19, .30, "Linen", 4); b.add(lathe([(.105, 0), (.06, .012), (.001, .016)], 24, 80, cap=False), "Flour", T(.10, -.05, 0))
    P = np.array([[(x, -.099 - .005 * math.cos(x * 14), z) for x in np.linspace(-.05, .05, 5)] for z in np.linspace(.075, .175, 5)]); b.add(grid(P, angle=80), "OakPale"); b.ground(.05, .3)


@asset("SM_Food_OliveOil")
def oliveoil(b):
    bottle(b, T(), .27, .040, "OilGold", fill=.72); twigs = [(0, -.044, .07), (.004, -.046, .11), (.0, -.044, .145)]; b.add(tube(twigs, .0022, 5), "BarkOlive")
    for i, z in enumerate((.085, .10, .118, .135)): b.add(crops2.leafcard(.03, .055, 0, .25, 2, .1), "Foliage", T(0, -.047, z) @ RZ(90 if i % 2 else -90) @ RX(-70), b=.6)
    b.add(crops2.olive(.008), "OliveFruit", T(.018, -.050, .085))


def build(name): b = Build(name, seed=sum(map(ord, name))); REG[name](b); return b


# ------------------------------------------------------------------ pictures

CROPS = ("Tomato", "Wheat", "Carrot", "Cabbage", "Corn", "Pumpkin", "Basil", "Onion", "Garlic", "Lettuce", "Potato", "Cucumber", "Eggplant", "Lemon", "Olive")
OLD = {"Rice": "Rice/SM_Farm_Rice_Harvest", "RiceSeeds": "Rice/SM_Farm_Rice_Stage02", "Watermelon": "Watermelon/SM_Farm_Watermelon_Harvest", "WatermelonSeeds": "Watermelon/SM_Farm_Watermelon_Stage02",
       "Cocoa": "Cocoa/SM_Farm_Cocoa_Harvest", "Grape": "Grapevine/Varieties/SM_Farm_Grape_Sangiovese_Harvest", "Mushroom": "Mushroom/Porcini/SM_Farm_Porcini_Harvest", "Truffle": "Truffle/SM_Food_Truffle_Black"}     # not remade in Soft Ink yet
ICONS = {**{c: f"SM_Farm_{c}_Harvest" for c in CROPS}, **{f"{c}Seeds": f"SM_Farm_{c}_Stage02" for c in CROPS[:13]},
         "Pepper": "SM_Farm_Pepper_Bell_Red_Harvest", "PepperSeeds": "SM_Farm_Pepper_Stage02", **OLD,
         "Greens": "SM_Farm_Weed_A", "Compost": "SM_Farm_CompostSack", "Flour": "SM_Food_Flour", "OliveOil": "SM_Food_OliveOil"}


class Old:
    """A finished model of Art/Blender/Crops, for the pictures of crops that have no Soft Ink model yet."""
    def __init__(self, path): self.path = Path(__file__).resolve().parents[2] / "Crops" / f"{path}.glb"

    def object(self):
        bpy.ops.import_scene.gltf(filepath=str(self.path)); obs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
        bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in obs]; bpy.context.view_layer.objects.active = obs[0]
        if len(obs) > 1: bpy.ops.object.join()
        bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM"); bpy.ops.object.transform_apply(); return obs[0]


def shot(b, out, size=256, view=(-.42, -.80, .46), spp=40):
    """The model alone, sun from the upper left, with the ink line around its outline."""
    from mathutils import Vector
    from stage import light
    ob = b.object(); light(haze=False); sc = bpy.context.scene; cam = bpy.data.cameras.new("Cam"); cam.type = "ORTHO"; c = bpy.data.objects.new("Cam", cam); sc.collection.objects.link(c); sc.camera = c
    d = Vector(view).normalized(); c.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); R = np.array(c.rotation_euler.to_matrix())
    V = np.empty(len(ob.data.vertices) * 3); ob.data.vertices.foreach_get("co", V); q = V.reshape(-1, 3) @ R; lo, hi = q.min(0), q.max(0); mid = (lo + hi) / 2; cam.ortho_scale = float((hi - lo)[:2].max() * 1.12); c.location = R @ np.array([mid[0], mid[1], hi[2] + 2])
    sc.render.engine = "CYCLES"; sc.cycles.samples = spp; sc.cycles.use_denoising = True; sc.cycles.transparent_max_bounces = 24; sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = size * 2
    sc.view_settings.view_transform = "Standard"; sc.view_settings.exposure = -1.0; im = sc.render.image_settings; im.file_format = "PNG"; im.color_mode = "RGBA"; sc.render.filepath = str(out); bpy.ops.render.render(write_still=True)
    A = np.asarray(Image.open(out)).astype(np.float32) / 255; a = A[..., 3]; rim = np.clip(nd.gaussian_filter(nd.maximum_filter(a, size=max(3, size // 42)), .8), 0, 1); rgb = A[..., :3] * a[..., None] + np.array([.227, .141, .094]) * (1 - a[..., None])
    Image.fromarray((np.dstack([rgb, np.maximum(a, rim * .92)]) * 255 + .5).astype(np.uint8)).resize((size, size), Image.LANCZOS).save(out)


if __name__ == "__main__":
    job, out, only = sys.argv[1], Path(sys.argv[2]), sys.argv[3:]
    if job == "models":
        for name in REG: reset(); st = export(build(name), out); (out / f"{name}.json").write_text(json.dumps(st)); print(name, st["tris"], st["min"], st["max"], flush=True)
    elif job == "icons":
        out.mkdir(parents=True, exist_ok=True)
        for item, name in ICONS.items():
            if only and item not in only: continue
            reset(); shot(Old(name) if item in OLD else next(m for m in (sys.modules[__name__], crops2, farm) if name in m.REG).build(name), out / f"T_Icon_{item}.png"); print(item, flush=True)
    else:
        for i, name in enumerate(("SM_Farm_HandMill", "SM_Farm_OlivePress")): reset(); shot(build(name), out.with_name(f"{out.stem}_{i}.png"), 640, (.75, -.62, .42), 48)
