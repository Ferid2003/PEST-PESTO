"""Moves the older flat-coloured models onto Soft Ink materials: same shape, name, pivot and size, new surfaces.
Reads .glb files, maps every M_* material by name (table below, or its own colour on the right kind of surface), lays UVs out in metres and
adds soft edge wear and contact dirt. Usage: python restyle.py <out folder> <glb files or folders...>"""
import colorsys, sys
from kit import *

TABLE = {"Kitchen_CastIron": "Iron", "Kitchen_Brass": "Brass", "Kitchen_BottleGreen": "EnamelGreen", "Kitchen_Enamel": "Interior", "Kitchen_Steel": "Steel", "Kitchen_BrushedSteel": "Steel", "Kitchen_Sage": "EnamelSage", "Kitchen_Cream": "EnamelCream",
         "Kitchen_Ivory": "Ceramic", "Kitchen_DeepRed": "EnamelRed", "Kitchen_Terracotta": "Terracotta", "Kitchen_Chestnut": "Chestnut", "Kitchen_HoneyOak": "Oak", "Kitchen_Copper": "Copper", "Kitchen_Glass": "GlassPane", "Kitchen_Lemon": "Lemon",
         "Trattoria": "Trattoria", "Glass_Clear": "GlassClear", "Ceramic_Cream": "Ceramic", "Ceramic_BottleGreen": "EnamelGreen", "Ceramic_Sage": "EnamelSage", "Metal_EnamelSage": "EnamelSage", "Metal_AntiqueBrass": "Brass", "Metal_Wire": "Steel", "Fabric_Linen": "Linen",
         "Fabric_Twine": "Rope", "Fabric_Wicker": "Wicker", "Terracotta": "Terracotta", "Wood_Oak": "Oak", "Wood_Chestnut": "Chestnut", "Wood_PaintedBottleGreen": "PaintGreen", "Wood_PaintedCream": "PaintCream", "Wood_PaintedSage": "PaintSage", "Soil": "Soil",
         "Animal_SheepWool": "Wool", "Animal_DuckFeather": "Down0", "Food_Tomato": "Tomato", "Food_Lemon": "Lemon", "Food_Mozzarella": "CheeseWhite", "Food_Ricotta": "CheeseWhite", "Food_Pecorino": "Cheese", "Food_Parmesan": "Cheese", "Food_PastaPesto": "PastaPesto", "Food_BeeswaxCapped": "Honeywax", "Food_Honey": "Honey", "Food_EggBrown": "EggShell",
         "Food_Pesto": "SauceGreen", "Food_TomatoSauce": "SauceRed", "Food_TomatoSoup": "SauceRed", "Food_CrustBaked": "Bread", "Food_Crouton": "Bread", "Food_Dough": "Bread", "Food_SheepMilk": "Milk", "Food_Basil": "LeafSolid", "Plant_Straw": "Straw", "Paper_LabelIvory": "Paper"}
KIND = (("Leaf", "LeafSolid"), ("Rib", "Stem"), ("Stem", "Stem"), ("Stalk", "Stem"), ("Bark", "Bark"), ("Soil", "Soil"), ("Paper", "Paper"), ("Wood", "Oak"), ("Milk", "Cream"), ("Beeswax", "Honeywax"), ("Honey", "Honey"), ("Skin", "Pumpkin"), ("Meat", "Meat"), ("Beef", "Meat"), ("Breast", "Meat"), ("Fat", "Cheese"),
        ("Bone", "Horn"), ("Egg", "EggShell"), ("Herbs", "LeafSolid"), ("Rind", "Bread"), ("Butter", "Cream"), ("Flower", "LeafSolid"), ("Plant", "Stem"), ("Food", "Tomato"))


def lin(c): return tuple(round(255 * (12.92 * v if v < .0031308 else 1.055 * v ** (1 / 2.4) - .055)) for v in c)
def hexof(c, k=1., s=1.): h, l, q = colorsys.rgb_to_hls(*(v / 255 for v in c)); r = colorsys.hls_to_rgb(h, min(.97, l * k), min(1, q * s)); return "#%02X%02X%02X" % tuple(round(255 * v) for v in r)
def surface(name, rgb):
    """Soft Ink surface for an old material: a table entry, or the old colour on the surface type its name suggests."""
    n = name.removeprefix("M_")
    if TABLE.get(n) in MATS: return TABLE[n]
    base = next((b for k, b in KIND if k in n and b in MATS), "Tomato"); new = "Re_" + n
    if new not in MATS: c = lin(rgb); MATS[new] = dict(MATS[base], tint=hexof(c, 1.12, .92), wear=hexof(c, 1.45, .9), grime=hexof(c, .55, .9))
    return new
def metres(p):
    """Box-projected UVs in metres, so every detail map keeps its real size."""
    V = p.V[p.L]; n = np.abs(np.repeat(p.fnormals(), p.tot, 0)); a = n.argmax(1); p.UV = np.where((a == 0)[:, None], V[:, [1, 2]], np.where((a == 1)[:, None], V[:, [0, 2]], V[:, [0, 1]])); return p
def edges(p):
    """Wear on convex creases: how far each smoothed vertex normal leans away from the faces around it."""
    F = p.fnormals(); F /= np.maximum(np.linalg.norm(F, axis=1, keepdims=True), 1e-12); _, inv = np.unique(np.round(p.V, 5), axis=0, return_inverse=True); inv = inv.ravel(); k = inv[p.L]; A = np.zeros((inv.max() + 1, 3)); np.add.at(A, k, F[p.fl]); A /= np.maximum(np.linalg.norm(A, axis=1, keepdims=True), 1e-12); cs = 1 - (A[k] * F[p.fl]).sum(1)
    C = np.zeros((inv.max() + 1, 3)); m = np.bincount(k, minlength=len(C)); fc = np.stack([np.bincount(p.fl, p.V[p.L][:, i]) for i in range(3)], 1) / p.tot[:, None]; np.add.at(C, k, fc[p.fl]); C /= np.maximum(m, 1)[:, None]; out = ((p.V[p.L] - C[k]) * A[k]).sum(1) > 0; sz = np.linalg.norm(p.V[p.L] - fc[p.fl], axis=1); p.W = np.clip(cs * 3.2, 0, 1) * out * np.clip((sz - .003) / .006, 0, 1); p.G = 1 - np.clip(cs * 2.2, 0, 1) * ~out * .8; return p
def build(path):
    path = Path(path); import struct; raw = path.read_bytes(); j = json.loads(raw[20:20 + struct.unpack("<I", raw[12:16])[0]]); col = {m["name"]: m.get("pbrMetallicRoughness", {}).get("baseColorFactor", [1, 1, 1, 1])[:3] for m in j["materials"]}
    b = Build(path.stem, seed=sum(map(ord, path.stem)))
    for name, p in glb(path):
        mt = surface(name, col.get(name, (1, 1, 1)))
        if not MATS[mt].get("tex"): metres(edges(p))
        b.add(p, mt)
    return b


if __name__ == "__main__":
    out = Path(sys.argv[1]); files = [g for a in sys.argv[2:] for g in (sorted(Path(a).rglob("*.glb")) if Path(a).is_dir() else [Path(a)])]
    for f in files: reset(); st = export(build(f), out); (out / (f.stem + ".json")).write_text(json.dumps(st)); print(f.stem, st["tris"], st["min"], st["max"], flush=True)
    keep = out / "restyled_materials.json"; new = json.loads(keep.read_text()) if keep.exists() else {}; new.update({k: v for k, v in MATS.items() if k.startswith("Re_")}); keep.write_text(json.dumps(new, indent=1))   # colours carried over from old models, for the Unreal import
