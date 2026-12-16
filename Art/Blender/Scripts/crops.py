"""Pest & Pesto - crop growth stages. Run: python crops.py <crop> <outdir>   (crop: tomato)"""
import bpy, bmesh, math, random, sys, os, json
from mathutils import Vector, Euler, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_assets import M, MATS, leaf, place, prim, jitter, new_obj, lathe, TAU

def water_mat():
    w = M("M_Water_Paddy", "#5C6E52", 0.04)
    b = w.node_tree.nodes["Principled BSDF"]
    b.inputs["Transmission Weight"].default_value = 0.75; b.inputs["IOR"].default_value = 1.33
    return w

def cmats():
    MATS.clear()
    return dict(water=water_mat(),
        soil=M("M_Soil_Tilled", "#5A3B26", 0.95), soil_dark=M("M_Soil", "#4A3324", 0.95),
        oak=M("M_Wood_Oak", "#B57140", 0.55), twine=M("M_Fabric_Twine", "#D8C090", 0.9),
        stem=M("M_Plant_Stem", "#5E8A3A", 0.6), leaf=M("M_Plant_Leaf", "#2F6B3A", 0.55, sss=0.1),
        seedleaf=M("M_Plant_LeafYoung", "#6FA043", 0.5, sss=0.1),
        flower=M("M_Plant_FlowerYellow", "#F2C531", 0.5, sss=0.2),
        tomato=M("M_Food_Tomato", "#C9372A", 0.25, sss=0.1), tomato_o=M("M_Food_TomatoTurning", "#E0782F", 0.3),
        tomato_g=M("M_Food_TomatoUnripe", "#8FA83A", 0.3),
        cab=M("M_Plant_CabbageLeaf", "#4F8A63", 0.5, sss=0.1), cab_light=M("M_Plant_CabbageLeafLight", "#7FAF6A", 0.45, sss=0.1),
        head_out=M("M_Food_CabbageOuter", "#A6CC72", 0.4, sss=0.15), head_in=M("M_Food_CabbageInner", "#CBE292", 0.4, sss=0.15),
        rib=M("M_Plant_CabbageRib", "#D3E6B0", 0.45),
        beet_leaf=M("M_Plant_BeetLeaf", "#2E5E3A", 0.35, sss=0.1), beet_stem=M("M_Plant_BeetStem", "#A3273F", 0.4),
        beet_root=M("M_Food_BeetRoot", "#9B2348", 0.4),
        potato_leaf=M("M_Plant_PotatoLeaf", "#3F7436", 0.5, sss=0.1), potato_stem=M("M_Plant_PotatoStem", "#5C7A3A", 0.6),
        potato_leaf_y=M("M_Plant_LeafYellowing", "#B3A442", 0.6, sss=0.1), potato_leaf_dry=M("M_Plant_LeafDry", "#9A7A45", 0.75),
        potato_flower=M("M_Plant_FlowerLilac", "#E8DDF3", 0.5, sss=0.2),
        potato=M("M_Food_Potato", "#C9A06A", 0.7),
        onion_leaf=M("M_Plant_OnionLeaf", "#5E8F55", 0.45, sss=0.1), onion_leaf_dry=M("M_Plant_OnionLeafDry", "#A88452", 0.75),
        onion_neck=M("M_Plant_OnionNeck", "#DCE6B8", 0.45), onion_young=M("M_Food_OnionYoung", "#E8DFB0", 0.4, sss=0.1),
        onion_skin=M("M_Food_OnionSkin", "#C98A3A", 0.5),
        carrot_leaf=M("M_Plant_CarrotLeaf", "#4E8A3A", 0.5, sss=0.15), carrot_stalk=M("M_Plant_CarrotStalk", "#6E9A45", 0.55),
        carrot=M("M_Food_Carrot", "#E8792A", 0.45),
        mud=M("M_Soil_WetMud", "#5A3E2A", 0.75), rice_leaf=M("M_Plant_RiceLeaf", "#5E9A3E", 0.5, sss=0.15),
        rice_young=M("M_Plant_RiceLeafYoung", "#86B852", 0.5, sss=0.15), rice_ripe=M("M_Plant_RiceLeafRipe", "#C2A548", 0.6),
        rice_stem=M("M_Plant_RiceStem", "#9AAE55", 0.6), rice_grain_green=M("M_Food_RiceGrainGreen", "#A9BA5C", 0.5),
        rice_grain_gold=M("M_Food_RiceGrainGold", "#D9AE4A", 0.5),
        chestnut=M("M_Wood_Chestnut", "#75412B", 0.7), wire=M("M_Metal_Wire", "#9A9A96", 0.4, metal=1.0),
        vine_bark=M("M_Plant_VineBark", "#5A3B2A", 0.9), vine_cane=M("M_Plant_VineCane", "#7A6A3A", 0.7),
        vine_leaf=M("M_Plant_VineLeaf", "#4F8A3C", 0.5, sss=0.15), vine_leaf_dark=M("M_Plant_VineLeafDark", "#3E7432", 0.5, sss=0.1),
        vine_leaf_young=M("M_Plant_VineLeafYoung", "#86B04C", 0.5, sss=0.15), vine_leaf_autumn=M("M_Plant_VineLeafAutumn", "#C9A13E", 0.6, sss=0.1),
        grape_red=M("M_Food_GrapeRed", "#4B2440", 0.3, sss=0.1), grape_green=M("M_Food_GrapeUnripe", "#9BBF5A", 0.35, sss=0.1), basil=M("M_Food_Basil", "#3F7D2F", 0.4, sss=0.15), basil_young=M("M_Plant_BasilYoung", "#6FA64A", 0.4, sss=0.15),
        basil_stem=M("M_Plant_BasilStem", "#6B8F42", 0.55), cuc_leaf=M("M_Plant_CucumberLeaf", "#3D7A35", 0.6, sss=0.1), cuc_stem=M("M_Plant_CucumberStem", "#6E9A48", 0.6),
        cucumber=M("M_Food_Cucumber", "#2F5E2A", 0.45), cuc_young=M("M_Food_CucumberYoung", "#6E9E48", 0.45),
        garlic_leaf=M("M_Plant_GarlicLeaf", "#5B8A5E", 0.55, sss=0.1), garlic_scape=M("M_Plant_GarlicScape", "#7FA65A", 0.5),
        garlic_spathe=M("M_Plant_GarlicSpathe", "#D2DDB0", 0.5, sss=0.15), garlic_skin=M("M_Food_GarlicSkin", "#EFE6D6", 0.6, sss=0.1),
        garlic_streak=M("M_Food_GarlicStreak", "#C7A3B9", 0.6),
        pepper_leaf=M("M_Plant_PepperLeaf", "#2F6B35", 0.35, sss=0.1), pepper_stem=M("M_Plant_PepperStem", "#5D8A3A", 0.55),
        pepper_flower=M("M_Plant_FlowerWhite", "#F4F1E6", 0.5, sss=0.2), pepper_calyx=M("M_Plant_PepperCalyx", "#4F7F35", 0.5),
        bell_red=M("M_Food_BellPepperRed", "#C42F25", 0.2), bell_yellow=M("M_Food_BellPepperYellow", "#F2B425", 0.2),
        bell_green=M("M_Food_BellPepperGreen", "#3F7A2A", 0.2), chili_red=M("M_Food_PeperoncinoRed", "#B8231C", 0.25),
        chili_green=M("M_Food_PeperoncinoGreen", "#4E8A2E", 0.3), friggi=M("M_Food_Friggitello", "#A9BF55", 0.25),
        egg_leaf=M("M_Plant_EggplantLeaf", "#557A4E", 0.75, sss=0.1), egg_stem=M("M_Plant_EggplantStem", "#5E4A5A", 0.6),
        egg_flower=M("M_Plant_FlowerPurple", "#B9A0E6", 0.5, sss=0.2), egg_calyx=M("M_Plant_EggplantCalyx", "#5F7F45", 0.7),
        eggplant=M("M_Food_Eggplant", "#3A1E3C", 0.15), eggplant_young=M("M_Food_EggplantYoung", "#6E3F78", 0.2),
        melon_leaf=M("M_Plant_MelonLeaf", "#4E7D45", 0.6, sss=0.1), melon_stem=M("M_Plant_MelonStem", "#79A050", 0.6),
        wm_light=M("M_Food_WatermelonLight", "#79A84E", 0.35), wm_dark=M("M_Food_WatermelonDark", "#2E5A26", 0.35),
        wm_spot=M("M_Food_WatermelonFieldSpot", "#E3CF86", 0.5), wm_flesh=M("M_Food_WatermelonFlesh", "#E2443F", 0.45, sss=0.15),
        wm_rind=M("M_Food_WatermelonRind", "#E9F0C8", 0.5), wm_seed=M("M_Food_WatermelonSeed", "#241A14", 0.3),
        melon_skin=M("M_Food_MelonSkin", "#D2B97E", 0.75), melon_net=M("M_Food_MelonNet", "#E8DDB6", 0.8),
        melon_rib=M("M_Food_MelonRib", "#9DA562", 0.65), melon_young=M("M_Food_MelonYoung", "#7FA04E", 0.45),
        melon_flesh=M("M_Food_MelonFlesh", "#F0913A", 0.45, sss=0.15), melon_seedbed=M("M_Food_MelonSeedbed", "#E8B366", 0.6),
        melon_seed=M("M_Food_MelonSeed", "#F1E3BE", 0.5),
        rcab=M("M_Plant_RedCabbageLeaf", "#5E5A86", 0.5, sss=0.1), rcab_light=M("M_Plant_RedCabbageLeafLight", "#7A6E9E", 0.45, sss=0.1),
        rhead_out=M("M_Food_RedCabbageOuter", "#6A3E7E", 0.4, sss=0.1), rhead_in=M("M_Food_RedCabbageInner", "#823F86", 0.4, sss=0.1),
        rrib=M("M_Plant_RedCabbageRib", "#CDB9DA", 0.45), rcab_seed=M("M_Plant_RedCabbageSeedleaf", "#7E8E5A", 0.5, sss=0.1),
        rcab_white=M("M_Food_RedCabbageWhite", "#EEE6EE", 0.5),
        lettuce=M("M_Plant_LettuceLeaf", "#5FA03F", 0.5, sss=0.15), lettuce_light=M("M_Food_LettuceHeart", "#A6CF63", 0.45, sss=0.15),
        lettuce_rib=M("M_Plant_LettuceRib", "#E4F0C2", 0.45),
        scallion=M("M_Plant_SpringOnionLeaf", "#4E9A45", 0.45, sss=0.15), scallion_white=M("M_Food_SpringOnionWhite", "#EEF1DC", 0.45, sss=0.15), scallion_pale=M("M_Food_SpringOnionPale", "#B9D58A", 0.45, sss=0.15),
        radish=M("M_Food_Radish", "#D7304A", 0.35), radish_white=M("M_Food_RadishWhite", "#F3EEE6", 0.45, sss=0.1),
        radish_leaf=M("M_Plant_RadishLeaf", "#5E9A43", 0.6, sss=0.1), radish_stem=M("M_Plant_RadishStem", "#8DB565", 0.55),
        sp_leaf=M("M_Plant_SweetPotatoLeaf", "#4F8A3F", 0.55, sss=0.1), sp_stem=M("M_Plant_SweetPotatoStem", "#7A5A5A", 0.6),
        sweet_potato=M("M_Food_SweetPotato", "#93463F", 0.7), sp_flesh=M("M_Food_SweetPotatoFlesh", "#EE8A3A", 0.5),
        pumpkin=M("M_Food_Pumpkin", "#E07A26", 0.45), pumpkin_young=M("M_Food_PumpkinYoung", "#5E7A35", 0.4),
        pumpkin_young_stripe=M("M_Food_PumpkinYoungStripe", "#9DB46A", 0.4), pumpkin_stem=M("M_Plant_PumpkinStem", "#8A7E4E", 0.75),
        pumpkin_leaf=M("M_Plant_PumpkinLeaf", "#4A7F3E", 0.65, sss=0.1), pumpkin_flower=M("M_Plant_FlowerPumpkin", "#F4A72A", 0.5, sss=0.2),
        bean_leaf=M("M_Plant_BeanLeaf", "#3D7A3A", 0.55, sss=0.1), bean_stem=M("M_Plant_BeanStem", "#6E9A45", 0.6),
        bean_flower=M("M_Plant_FlowerBeanLilac", "#A673CF", 0.5, sss=0.2), bean_flower_w=M("M_Plant_FlowerBeanWhite", "#F6EEF7", 0.5, sss=0.2),
        bean_pod=M("M_Food_BeanPod", "#8CBF45", 0.4, sss=0.1), bean_seed=M("M_Plant_BeanSeedLeaf", "#9DB85A", 0.45),
        corn_leaf=M("M_Plant_CornLeaf", "#4E8A3F", 0.55, sss=0.1), corn_stalk=M("M_Plant_CornStalk", "#7FA04A", 0.55),
        corn_tassel=M("M_Plant_CornTassel", "#D2C27A", 0.7), corn_tassel_dry=M("M_Plant_CornTasselDry", "#A8875A", 0.8),
        corn_husk=M("M_Plant_CornHusk", "#8DB25A", 0.55, sss=0.1), corn_husk_ripe=M("M_Plant_CornHuskRipe", "#B5B867", 0.6),
        corn_husk_pale=M("M_Food_CornHusk", "#D6D39A", 0.7), corn_silk=M("M_Plant_CornSilk", "#E3B87F", 0.6, sss=0.2),
        corn_silk_dry=M("M_Plant_CornSilkDry", "#7A4B2A", 0.8), corn_kernel=M("M_Food_CornKernel", "#F2C14E", 0.35, sss=0.1),
        corn_kernel_gap=M("M_Food_CornKernelGap", "#B9852B", 0.6),
        log_bark=M("M_Wood_Bark", "#5C4030", 0.9), log_cut=M("M_Wood_LogCut", "#C9A06A", 0.75), moss=M("M_Plant_Moss", "#5E7F3A", 0.95),
        champ_cap=M("M_Food_ChampignonCap", "#EFE6D6", 0.55), champ_gill=M("M_Food_ChampignonGill", "#7B5148", 0.8),
        porcini_cap=M("M_Food_PorciniCap", "#7A4728", 0.5), porcini_pore=M("M_Food_PorciniPore", "#E3CC82", 0.8), porcini_stem=M("M_Food_PorciniStem", "#E9DCC0", 0.7),
        chant=M("M_Food_Chanterelle", "#F0A532", 0.55, sss=0.1), chant_under=M("M_Food_ChanterelleRidge", "#F7C467", 0.7),
        truffle=M("M_Food_TruffleBlack", "#2B211D", 0.8), forest_soil=M("M_Soil_Forest", "#4A3526", 0.95), soil_loose=M("M_Soil_Loose", "#5E4130", 0.95), soil_pit=M("M_Soil_Pit", "#2E2119", 0.95),
        oak_leaf=M("M_Plant_OakLeafDry", "#A0672F", 0.8), oak_leaf2=M("M_Plant_OakLeafDry2", "#7E5A2E", 0.85), oak_leaf_g=M("M_Plant_OakLeafGreen", "#6E7F3A", 0.75),
        acorn=M("M_Plant_Acorn", "#8A5A2B", 0.5), acorn_cap=M("M_Plant_AcornCap", "#6B5435", 0.9),
        van_leaf=M("M_Plant_VanillaLeaf", "#4C8A34", 0.3, sss=0.1), van_stem=M("M_Plant_VanillaStem", "#5F9A3C", 0.35),
        van_root=M("M_Plant_AerialRoot", "#9C8F72", 0.8), van_flower=M("M_Plant_FlowerVanilla", "#E6E39C", 0.45, sss=0.2),
        van_lip=M("M_Plant_FlowerVanillaLip", "#F2D86A", 0.45, sss=0.2), van_pod=M("M_Food_VanillaPodGreen", "#5E8A2E", 0.45),
        van_pod_y=M("M_Food_VanillaPodTurning", "#9DA63A", 0.5),
        cocoa_bark=M("M_Wood_CocoaBark", "#6E5A48", 0.85), cocoa_leaf=M("M_Plant_CocoaLeaf", "#3F6B33", 0.4, sss=0.1),
        cocoa_flush=M("M_Plant_CocoaLeafYoung", "#B0603F", 0.45, sss=0.15), cocoa_flower=M("M_Plant_FlowerCocoa", "#F3E2DC", 0.5, sss=0.2),
        pod_green=M("M_Food_CocoaPodUnripe", "#7A9A3A", 0.45), pod_yellow=M("M_Food_CocoaPodYellow", "#E0B43A", 0.4),
        pod_orange=M("M_Food_CocoaPodOrange", "#D9782E", 0.4), cocoa_pulp=M("M_Food_CocoaPulp", "#F1E9D8", 0.35, sss=0.2),
        cocoa_bean=M("M_Food_CocoaBeanRaw", "#B88A8A", 0.4), pod_inner=M("M_Food_CocoaPodInner", "#E7D8A8", 0.6),
        wheat_leaf=M("M_Plant_WheatLeaf", "#6A9A4C", 0.55, sss=0.1), wheat_young=M("M_Plant_WheatLeafYoung", "#8CBA5A", 0.5, sss=0.1),
        wheat_stem=M("M_Plant_WheatStem", "#8FAE5A", 0.55), wheat_ear=M("M_Plant_WheatEarGreen", "#A3B85E", 0.55),
        wheat_gold=M("M_Plant_WheatStraw", "#D2AE55", 0.6), wheat_ear_gold=M("M_Food_WheatEarGold", "#E2B85C", 0.55),
        wheat_dry=M("M_Plant_WheatLeafDry", "#BFA05A", 0.7),
        lemon_leaf=M("M_Plant_LemonLeaf", "#3E7A3A", 0.4, sss=0.1), lemon_fruit=M("M_Food_Lemon", "#FBB320", 0.35),
        lemon_green=M("M_Food_LemonUnripe", "#A2B83E", 0.4), lemon_bark=M("M_Wood_LemonBark", "#7A6450", 0.8),
        blossom=M("M_Plant_FlowerCitrus", "#FFF1D0", 0.5, sss=0.2),
        olive_leaf2=M("M_Plant_OliveLeafSilver", "#7E9466", 0.6), olive_under=M("M_Plant_OliveLeafUnder", "#A7B193", 0.65),
        olive_bark=M("M_Wood_OliveBark", "#8C8070", 0.9), olive_green=M("M_Food_OliveGreen", "#8E9B3C", 0.35),
        olive_black=M("M_Food_OliveBlack", "#3B2A3A", 0.3),
        onion_root=M("M_Plant_RootFine", "#D8C8A0", 0.8), potato_eye=M("M_Food_PotatoEye", "#8A6A45", 0.8),
    )

# ---------- plant parts ----------
def tube(name, pts, radii, mat, sides=6):
    bm = bmesh.new(); rings = []
    for i, p in enumerate(pts):
        t = (pts[min(i+1, len(pts)-1)] - pts[max(i-1, 0)]).normalized()
        a = Vector((1, 0, 0)) if abs(t.x) < 0.9 else Vector((0, 1, 0))
        u = t.cross(a).normalized(); v = t.cross(u)
        rings.append([bm.verts.new(p + (u*math.cos(TAU*k/sides) + v*math.sin(TAU*k/sides))*radii[i]) for k in range(sides)])
    for i in range(len(pts)-1):
        for k in range(sides):
            f = bm.faces.new((rings[i][k], rings[i][(k+1) % sides], rings[i+1][(k+1) % sides], rings[i+1][k])); f.smooth = True
    bm.faces.new(rings[-1][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_obj(name, bm, [mat])

def card(L, W, mat, pos, yaw, elev, roll=0.0, segs=4, curl=0.25, fold=0.25):
    return place(leaf("Leaf", L, W, mat, segs=segs, curl=curl, fold=fold), tuple(pos), (roll, -elev, yaw))

def compound_leaf(m, base, yaw, elev, L, rnd, droop=0.35, mat='leaf', wr=1.0):
    d = Vector((math.cos(elev)*math.cos(yaw), math.cos(elev)*math.sin(yaw), math.sin(elev)))
    P = lambda t: base + d*L*t + Vector((0, 0, -droop*L*t*t))
    tube("Rachis", [P(i/4) for i in range(5)], [0.0032*L/0.12]*4 + [0.0012], m['stem'], 4)
    for t, s in ((0.3, 0.3), (0.55, 0.38), (0.78, 0.4)):
        tang = (P(t+0.05) - P(t)).normalized(); e = math.asin(max(-1, min(1, tang.z)))
        for side in (-1, 1):
            card(s*L, s*L*0.62*wr, m[mat], P(t), yaw + side*rnd.uniform(0.9, 1.25), e - 0.15, side*0.35)
    tang = (P(1) - P(0.9)).normalized()
    card(0.5*L, 0.32*L*wr, m[mat], P(1), yaw, math.asin(tang.z) - 0.1)

def flower_cluster(m, node, yaw, n, rnd):
    tip = node + Vector((0.05*math.cos(yaw), 0.05*math.sin(yaw), 0.015))
    tube("Peduncle", [node, (node+tip)/2 + Vector((0, 0, 0.012)), tip], [0.0022, 0.0018, 0.0015], m['stem'], 4)
    for i in range(n):
        a = yaw + (i - n/2)*0.55
        c = tip + Vector((0.022*math.cos(a), 0.022*math.sin(a), -0.012 - 0.006*(i % 2)))
        tube("Pedicel", [tip, c], [0.0012, 0.001], m['stem'], 3)
        for k in range(5):
            card(0.019, 0.009, m['flower'], c, TAU*k/5 + i, -0.9, segs=2, curl=-0.4, fold=0)
        prim("cone", m['flower'], vertices=5, radius1=0.003, radius2=0.0005, depth=0.009, location=tuple(c - Vector((0, 0, 0.004))), rotation=(math.pi, 0, 0))

def fruit(m, c, r, mat, seg=12, rings=8):
    s = prim("uv_sphere", mat, radius=r, segments=seg, ring_count=rings); place(s, tuple(c), scale=(1, 1, 0.86))
    top = c + Vector((0, 0, r*0.83))
    for k in range(5):
        card(r*0.55, r*0.22, m['stem'], top, TAU*k/5, -0.15, segs=2, curl=0.3, fold=0)

def truss(m, node, yaw, rnd, colors, r=0.036):
    pts = [node, node + Vector((0.07*math.cos(yaw), 0.07*math.sin(yaw), 0.0)),
           node + Vector((0.11*math.cos(yaw), 0.11*math.sin(yaw), -0.05))]
    tube("Truss", pts, [0.003, 0.0025, 0.002], m['stem'], 4)
    for i, col in enumerate(colors):
        a = yaw + rnd.uniform(-1.2, 1.2); rr = r*rnd.uniform(0.85, 1.05) * (1 - 0.06*i)
        c = pts[min(i, 2)] + Vector((0.045*math.cos(a), 0.045*math.sin(a), -0.03 - rr - 0.015*i))
        tube("Pedicel", [pts[min(i, 2)], c + Vector((0, 0, rr*0.8))], [0.0018, 0.0015], m['stem'], 3)
        fruit(m, c, rr, m[col])

def vine_path(H, n, rnd, x0=0.04):
    return [Vector((x0*(0.3 if i == 0 else 1) + 0.012*math.sin(i*1.7), 0.015*math.sin(i*1.1), H*i/n)) for i in range(n+1)]

def ties(m, zs):
    for z in zs:
        t = prim("torus", m['twine'], major_radius=0.034, minor_radius=0.0028, major_segments=12, minor_segments=4)
        place(t, (0.05, 0, z), (0, 0.15, 0), (1.1, 0.65, 1))

# ---------- tomato ----------
def tomato_stage01(m, rnd):  # sprout
    pts = [Vector((0, 0, 0)), Vector((0.003, 0, 0.04)), Vector((0, 0.003, 0.08))]
    tube("Stem", pts, [0.004, 0.0035, 0.003], m['stem'], 5)
    for side in (0, math.pi):
        card(0.055, 0.016, m['seedleaf'], pts[-1], side + 0.3, 0.25, segs=4, curl=0.2, fold=0.2)
    compound_leaf(m, pts[-1], 1.9, 0.9, 0.06, rnd, droop=0.1)
    compound_leaf(m, pts[-1], 5.0, 1.0, 0.045, rnd, droop=0.05)

def tomato_stage02(m, rnd):  # young bush, no support
    n = 6; pts = [Vector((0.01*math.sin(i), 0.008*math.cos(i*1.3), 0.38*i/n)) for i in range(n+1)]
    tube("Stem", pts, [0.009 - 0.0011*i for i in range(n+1)], m['stem'], 6)
    for side in (0, math.pi):
        card(0.035, 0.01, m['seedleaf'], pts[0] + Vector((0, 0, 0.04)), side + 0.3, -0.1)
    for i in range(1, n+1):
        yaw = i*2.4; L = 0.27 - 0.022*i
        compound_leaf(m, pts[i], yaw, 0.4, L, rnd)
    compound_leaf(m, pts[-1], 1.0, 1.2, 0.1, rnd, droop=0.1)

def vine_plant(m, rnd, H, nodes, flowers, trusses, branch=True):
    pts = vine_path(H, nodes, rnd)
    tube("Stem", pts, [0.014 - 0.008*i/nodes for i in range(nodes+1)], m['stem'], 6)
    for i in range(1, nodes+1):
        yaw = i*2.4 + 0.6
        if abs(math.atan2(math.sin(yaw), math.cos(yaw))) < 0.5: yaw += 1.2  # keep leaves off the stake side
        compound_leaf(m, pts[i], yaw, 0.3, 0.34 - 0.14*i/nodes, rnd)
        if i in flowers: flower_cluster(m, pts[i], yaw + math.pi, flowers[i], rnd)
        if i in trusses: truss(m, pts[i], yaw + math.pi, rnd, trusses[i])
    compound_leaf(m, pts[-1], 2.0, 1.1, 0.13, rnd, droop=0.1)
    if branch:  # two side shoots for bushiness
        for j, (k, yaw) in enumerate(((2, 2.2), (3, 4.3), (nodes//2 + 1, 1.0))):
            b0 = pts[k]; d = Vector((math.cos(yaw), math.sin(yaw), 1.4)).normalized()
            bp = [b0 + d*0.11*s + Vector((0, 0, -0.012*s*s)) for s in range(4)]
            tube("Shoot", bp, [0.008, 0.006, 0.0045, 0.003], m['stem'], 5)
            compound_leaf(m, bp[1], yaw + 1.3, 0.25, 0.22, rnd)
            compound_leaf(m, bp[2], yaw - 0.6, 0.3, 0.24, rnd)
            compound_leaf(m, bp[3], yaw + 0.3, 0.45, 0.18, rnd)
    ties(m, [H*f for f in (0.3, 0.55, 0.8)])

def tomato_stage03(m, rnd):  # on stake, flowering, first green fruit
    vine_plant(m, rnd, 0.82, 7, flowers={3: 4, 5: 4, 7: 3}, trusses={2: ['tomato_g', 'tomato_g', 'tomato_g']})

def tomato_stage04(m, rnd):  # ripe, harvest-ready
    vine_plant(m, rnd, 1.08, 9,
               flowers={9: 3},
               trusses={2: ['tomato', 'tomato', 'tomato', 'tomato'], 4: ['tomato', 'tomato', 'tomato_o', 'tomato'],
                        6: ['tomato', 'tomato_o', 'tomato', 'tomato_g'], 8: ['tomato_o', 'tomato_g', 'tomato_g']})

def tomato_harvest(m, rnd):  # harvested item
    fruit(m, Vector((0, 0, 0.03)), 0.035, m['tomato'], seg=28, rings=16)
    tube("Stalk", [Vector((0, 0, 0.058)), Vector((0.002, 0, 0.068)), Vector((0.006, 0, 0.074))], [0.002, 0.0018, 0.0015], m['stem'], 4)

def stake(m, rnd):  # player-placed support, pivot at ground level
    s = prim("cube", m['oak'], smooth=False, size=1); place(s, (0.07, 0, 0.56), scale=(0.026, 0.026, 1.28))
    jitter(s, 0.0015, 7)
    tip = prim("cone", m['oak'], smooth=False, vertices=4, radius1=0.017, radius2=0.0, depth=0.05, location=(0.07, 0, -0.105), rotation=(math.pi, 0, math.pi/4))

def soil_plot(m, rnd):  # 1 x 1 m raised tilled bed with furrows, top centre at z = 0.10
    bm = bmesh.new(); N = 30
    def h(x, y):
        e = min(1.0, (0.5 - max(abs(x), abs(y))) / 0.09); e = max(0.0, e)
        e = e*e*(3 - 2*e)
        fur = 0.011*math.cos(x*TAU*3.5)
        mound = 0.004*math.exp(-(x*x + y*y)/0.01)
        return (0.085 + fur + mound)*e + rnd.uniform(-0.003, 0.003)*e
    vs = [[bm.verts.new((i/N - 0.5, j/N - 0.5, 0)) for j in range(N+1)] for i in range(N+1)]
    for i in range(N+1):
        for j in range(N+1):
            v = vs[i][j]; v.co.z = h(v.co.x, v.co.y)
    for i in range(N):
        for j in range(N):
            f = bm.faces.new((vs[i][j], vs[i+1][j], vs[i+1][j+1], vs[i][j+1])); f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    new_obj("Bed", bm, [m['soil']])
    for i in range(14):  # a few clods
        a = rnd.uniform(0, TAU); d = rnd.uniform(0.12, 0.4)
        x, y = d*math.cos(a), d*math.sin(a)
        c = prim("ico_sphere", m['soil'], subdivisions=1, radius=rnd.uniform(0.018, 0.03))
        place(c, (x, y, h(x, y)), (0, 0, rnd.uniform(0, TAU)), (1.2, 1, 0.7)); jitter(c, 0.004, i)

# ---------- cabbage ----------
def broad_leaf(name, L, W, mat, nl=6, nw=3, cup=0.3, curl=0.2, wave=0.0, seed=0):
    """Broad rounded leaf along +X: zero width at the petiole, rounded tip, edges cupped up, optional wavy edge."""
    bm = bmesh.new(); rows = []
    for s_ in range(nl+1):
        t = s_/nl; w = W*0.5*(math.sin(math.pi*t)**0.45)
        row = []
        for k in range(-nw, nw+1):
            u = k/nw
            z = -curl*L*t*t + cup*W*u*u + wave*W*math.sin(t*9 + u*3 + seed)*abs(u)**1.5
            row.append(bm.verts.new((t*L, u*w, z)))
        rows.append(row)
    for i in range(nl):
        for k in range(2*nw):
            f = bm.faces.new((rows[i][k], rows[i+1][k], rows[i+1][k+1], rows[i][k+1])); f.smooth = True
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_obj(name, bm, [mat])

def cabbage_leaf(m, pos, yaw, elev, L, W, mat, cup=0.3, curl=0.2, wave=0.0, rib=True, seed=0, rib_mat='rib', nl=6, nw=3):
    o = broad_leaf("CLeaf", L, W, mat, nl=nl, nw=nw, cup=cup, curl=curl, wave=wave, seed=seed)
    place(o, tuple(pos), (0, -elev, yaw))
    if rib:  # pale midrib along the leaf, follows the same bend
        R = Euler((0, -elev, yaw), 'XYZ').to_matrix()
        pts = [pos + R @ Vector((t*L*0.85, 0, -curl*L*(t*0.85)**2 + 0.002)) for t in (0, 0.3, 0.6, 1.0)]
        tube("Rib", pts, [0.0065*L/0.3, 0.005*L/0.3, 0.0035*L/0.3, 0.001], m[rib_mat], 4)

def shell(name, c, r, mat, th0, th1, ph0, span, n_th=6, n_ph=9, sz=0.9, wave=0.06):
    """Part of a sphere surface: one wrapped leaf of the head (theta from the top)."""
    bm = bmesh.new(); g = []
    for i in range(n_th+1):
        th = th0 + (th1-th0)*i/n_th; row = []
        for j in range(n_ph+1):
            ph = ph0 + span*j/n_ph
            rr = r*(1 + (wave*math.sin(j/n_ph*math.pi*3) if i == 0 else 0))
            row.append(bm.verts.new(c + Vector((rr*math.sin(th)*math.cos(ph), rr*math.sin(th)*math.sin(ph), rr*math.cos(th)*sz))))
        g.append(row)
    for i in range(n_th):
        for j in range(n_ph):
            f = bm.faces.new((g[i][j], g[i+1][j], g[i+1][j+1], g[i][j+1])); f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_obj(name, bm, [mat])

def cabbage_head(m, c, r, layers, rnd):
    s = prim("uv_sphere", m['head_in'], radius=r*0.97, segments=20, ring_count=12); place(s, tuple(c), scale=(1, 1, 0.9))
    for i in range(layers):
        rr = r*(0.97 + 0.035*i); a = i*2.4 + rnd.uniform(-.2, .2)
        th0 = math.pi*(0.05 + 0.07*i); span = math.radians(170 + 15*i)
        shell("HeadLeaf", c, rr, m['head_out'] if i >= layers - 2 else m['head_in'], th0, math.pi*0.9, a - span/2, span, wave=0.05)

def cabbage_rosette(m, rnd, n, L0, L1, e0, e1, z=0.02, cup=0.3, curl=0.2, wave=0.0, mat='cab'):
    for i in range(n):
        f = i/max(1, n-1)  # 0 = innermost (young, upright), 1 = outer (big, open)
        L = L0 + (L1-L0)*f; yaw = i*2.4 + rnd.uniform(-.15, .15)
        cabbage_leaf(m, Vector((0, 0, z + 0.01*(1-f))), yaw, e0 + (e1-e0)*f, L, L*0.85, m[mat],
                     cup=cup, curl=curl, wave=wave, seed=i)

def cabbage_stage01(m, rnd):  # seedling
    tube("Stem", [Vector((0, 0, 0)), Vector((0.002, 0, 0.03)), Vector((0, 0, 0.05))], [0.004, 0.0035, 0.003], m['rib'], 5)
    for side in (0, math.pi):
        cabbage_leaf(m, Vector((0, 0, 0.05)), side, 0.25, 0.04, 0.042, m['seedleaf'], cup=0.15, curl=0.1, rib=False)
    for side in (math.pi/2, 3*math.pi/2):
        cabbage_leaf(m, Vector((0, 0, 0.05)), side, 0.8, 0.065, 0.055, m['cab'], cup=0.25, curl=0.15)

def cabbage_stage02(m, rnd):  # young rosette
    cabbage_rosette(m, rnd, 8, 0.12, 0.22, 1.1, 0.45, cup=0.3, curl=0.25)

def cabbage_stage03(m, rnd):  # head forming
    cabbage_rosette(m, rnd, 11, 0.24, 0.32, 0.6, 0.2, cup=0.32, curl=0.35, wave=0.04)
    cabbage_head(m, Vector((0, 0, 0.09)), 0.075, 3, rnd)
    for i in range(3):
        cabbage_leaf(m, Vector((0, 0, 0.03)), i*2.1 + 0.5, 1.25, 0.13, 0.15, m['cab'], cup=0.6, curl=0.5, seed=i+20)

def cabbage_stage04(m, rnd):  # mature head, ready
    cabbage_rosette(m, rnd, 12, 0.3, 0.36, 0.45, 0.05, cup=0.3, curl=0.45, wave=0.06)
    cabbage_head(m, Vector((0, 0, 0.135)), 0.125, 5, rnd)
    for i in range(4):
        cabbage_leaf(m, Vector((0, 0, 0.03)), i*1.57 + 0.4, 1.2, 0.19, 0.22, m['cab_light'], cup=0.7, curl=0.55, wave=0.03, seed=i+30)

def cabbage_harvest(m, rnd):  # trimmed head with loose wrapper leaves hugging the lower half
    tube("Stalk", [Vector((0, 0, 0)), Vector((0, 0, 0.03))], [0.018, 0.02], m['rib'], 8)
    c = Vector((0, 0, 0.115)); cabbage_head(m, c, 0.11, 4, rnd)
    for i in range(3):
        span = math.radians(150); a = i*2.1 + 0.3
        shell("Wrapper", c, 0.11*(1.12 + 0.03*i), m['cab_light'], math.pi*(0.32 + 0.05*i), math.pi*0.86, a - span/2, span, wave=0.09)

# ---------- beet ----------
def beet_leaf(m, crown, yaw, elev, pet, L, seed=0):
    """Red petiole rising from the crown, then a glossy oval leaf with a red midrib."""
    d = Vector((math.cos(elev)*math.cos(yaw), math.cos(elev)*math.sin(yaw), math.sin(elev)))
    pts = [crown + d*pet*t + Vector((0, 0, -0.15*pet*t*t)) for t in (0, 0.35, 0.7, 1.0)]
    tube("Petiole", pts, [0.0055*pet/0.1 + 0.002, 0.005*pet/0.1 + 0.0015, 0.004*pet/0.1 + 0.001, 0.003], m['beet_stem'], 5)
    t = (pts[-1] - pts[-2]).normalized()
    cabbage_leaf(m, pts[-1], yaw, math.asin(max(-1, min(1, t.z))) - 0.15, L, L*0.6, m['beet_leaf'],
                 cup=0.18, curl=0.3, wave=0.07, seed=seed, rib_mat='beet_stem')

def beet_root(m, c, r):
    s = prim("uv_sphere", m['beet_root'], radius=r, segments=16, ring_count=10); place(s, tuple(c), scale=(1, 1, 0.9))
    tail = [c + Vector((0, 0, -r*0.6)), c + Vector((0.004, 0, -r*1.3)), c + Vector((0.01, 0.004, -r*2.0)), c + Vector((0.012, 0.006, -r*2.6))]
    tube("Taproot", tail, [r*0.55, r*0.25, r*0.08, r*0.02], m['beet_root'], 8)
    top = prim("uv_sphere", m['beet_root'], radius=r*0.42, segments=10, ring_count=6); place(top, tuple(c + Vector((0, 0, r*0.72))), scale=(1, 1, 0.45))

def beet_rosette(m, rnd, crown, n, pet0, pet1, L0, L1, e0, e1):
    for i in range(n):
        f = i/max(1, n-1)
        beet_leaf(m, crown, i*2.4 + rnd.uniform(-.15, .15), e0 + (e1-e0)*f, pet0 + (pet1-pet0)*f, L0 + (L1-L0)*f, seed=i)

def beet_stage01(m, rnd):  # sprout: two strap-shaped seed leaves on a red stem
    tube("Stem", [Vector((0, 0, 0)), Vector((0.002, 0, 0.03)), Vector((0, 0.002, 0.055))], [0.0035, 0.003, 0.0028], m['beet_stem'], 5)
    for side in (0.4, 0.4 + math.pi):
        cabbage_leaf(m, Vector((0, 0, 0.055)), side, 0.35, 0.05, 0.016, m['seedleaf'], cup=0.2, curl=0.15, rib=False)
    beet_leaf(m, Vector((0, 0, 0.055)), 2.0, 1.1, 0.02, 0.035)

def beet_stage02(m, rnd):  # young tuft, root still underground
    beet_root(m, Vector((0, 0, -0.03)), 0.016)
    beet_rosette(m, rnd, Vector((0, 0, -0.012)), 6, 0.05, 0.07, 0.09, 0.12, 1.25, 0.8)

def beet_stage03(m, rnd):  # full tuft, red shoulder just showing
    beet_root(m, Vector((0, 0, 0.008)), 0.04)
    beet_rosette(m, rnd, Vector((0, 0, 0.044)), 10, 0.07, 0.12, 0.13, 0.19, 1.25, 0.6)

def beet_stage04(m, rnd):  # mature: big red shoulder above the soil
    beet_root(m, Vector((0, 0, 0.04)), 0.062)
    beet_rosette(m, rnd, Vector((0, 0, 0.096)), 13, 0.09, 0.15, 0.16, 0.24, 1.25, 0.4)

def beet_harvest(m, rnd):  # pulled beet with trimmed tops
    r = 0.045; beet_root(m, Vector((0, 0, r*2.6 + 0.0)), r)
    crown = Vector((0, 0, r*2.6 + r*0.85))
    for i in range(5):
        beet_leaf(m, crown, i*2.4, 1.2 - 0.08*i, 0.06, 0.09 - 0.008*i, seed=i+50)

# ---------- potato ----------
def tuber(m, c, size, rnd, subdiv=1, eyes=3, flat=False):
    t = prim("ico_sphere", m['potato'], subdivisions=subdiv, radius=size)
    rot = (0, 0, rnd.uniform(0, TAU)) if flat else (rnd.uniform(0, .5), rnd.uniform(0, .5), rnd.uniform(0, TAU))
    place(t, tuple(c), rot, (1.3, 1.0, 0.8)); jitter(t, size*(0.07 if subdiv < 2 else 0.012), rnd.randint(0, 999))
    for k in range(eyes):  # small dark eyes on the skin
        a = rnd.uniform(0, TAU); b = rnd.uniform(-0.6, 0.8)
        d = Vector((math.cos(a)*math.cos(b)*1.3, math.sin(a)*math.cos(b), math.sin(b)*0.85))
        e = prim("uv_sphere", m['potato_eye'], radius=size*0.09, segments=6, ring_count=4)
        place(e, tuple(c + Euler(t.rotation_euler).to_matrix() @ (d*size*0.97)), scale=(1, 1, 0.5))

def potato_flowers(m, tip, n, rnd):
    for i in range(n):
        a = i*TAU/n + rnd.uniform(-.3, .3)
        c = tip + Vector((0.045*math.cos(a), 0.045*math.sin(a), 0.05 + rnd.uniform(0, 0.02)))
        tube("Pedicel", [tip, tip + Vector((0, 0, 0.03)), c], [0.002, 0.0018, 0.0014], m['stem'], 3)
        for k in range(5):
            card(0.026, 0.018, m['potato_flower'], c, TAU*k/5 + a, 0.2, segs=2, curl=0.1, fold=0)
        prim("cone", m['flower'], vertices=5, radius1=0.006, radius2=0.001, depth=0.015, location=tuple(c + Vector((0, 0, 0.006))))

def potato_stem(m, rnd, base, yaw, lean, H, nleaf, L0, L1, mat='potato_leaf', flowers=0, droop=0.35):
    d = Vector((math.sin(lean)*math.cos(yaw), math.sin(lean)*math.sin(yaw), math.cos(lean)))
    pts = [base + d*H*t + Vector((math.cos(yaw), math.sin(yaw), 0))*0.12*H*t*t + Vector((0, 0, -0.1*H*t*t)) for t in (0, 0.25, 0.5, 0.75, 1.0)]
    tube("Stem", pts, [0.008*H/0.4 + 0.002, 0.0065*H/0.4 + 0.002, 0.005*H/0.4 + 0.0015, 0.004*H/0.4 + 0.001, 0.002], m['potato_stem'], 5)
    for i in range(nleaf):
        t = 0.3 + 0.7*i/max(1, nleaf-1); k = min(3, int(t*4)); f = t*4 - k
        p = pts[k].lerp(pts[min(4, k+1)], f)
        compound_leaf(m, p, yaw + (i*2.4) % TAU - math.pi*0.4, 0.45, L0 + (L1-L0)*i/max(1, nleaf-1), rnd, droop=droop, mat=mat, wr=1.35)
    if flowers: potato_flowers(m, pts[-1], flowers, rnd)
    return pts[-1]

def potato_stage01(m, rnd):  # sprout: thick curled shoot unfolding
    pts = [Vector((0, 0, 0)), Vector((0.004, 0, 0.035)), Vector((0.01, 0.003, 0.065)), Vector((0.02, 0.004, 0.08))]
    tube("Shoot", pts, [0.007, 0.006, 0.005, 0.003], m['potato_stem'], 6)
    compound_leaf(m, pts[2], 2.2, 0.7, 0.06, rnd, droop=0.2, mat='potato_leaf', wr=1.35)
    compound_leaf(m, pts[3], 0.3, 0.4, 0.05, rnd, droop=0.3, mat='seedleaf', wr=1.35)
    compound_leaf(m, pts[1], 4.4, 0.5, 0.05, rnd, droop=0.2, mat='potato_leaf', wr=1.35)

def potato_stage02(m, rnd):  # young bush
    for i in range(3):
        potato_stem(m, rnd, Vector((0, 0, 0)), i*TAU/3 + 0.3, 0.3, 0.2, 3, 0.13, 0.09)

def potato_stage03(m, rnd):  # full bush in flower
    for i in range(6):
        H = rnd.uniform(0.42, 0.52) if i % 2 == 0 else rnd.uniform(0.32, 0.4)
        potato_stem(m, rnd, Vector((0, 0, 0)), i*TAU/6 + 0.2, 0.42 if i % 2 else 0.25, H, 5, 0.2, 0.12,
                    flowers=rnd.choice((4, 5)) if i % 2 == 0 else 3)

def potato_stage04(m, rnd):  # dying back: yellow flopped foliage, tubers showing
    for i in range(6):
        mat = 'potato_leaf_y' if i % 3 else 'potato_leaf_dry'
        potato_stem(m, rnd, Vector((0, 0, 0)), i*TAU/6 + 0.2, 0.9 + 0.1*(i % 2), rnd.uniform(0.3, 0.38), 4, 0.17, 0.11, mat=mat, droop=0.55)
    for i in range(3):  # tubers pushing out of the soil
        a = i*TAU/3 + 0.7; tuber(m, Vector((0.24*math.cos(a), 0.24*math.sin(a), 0.012)), 0.05, rnd, flat=True)
    for i in range(4):  # the rest of the crop underground (for the dig-up)
        a = i*TAU/4; tuber(m, Vector((0.09*math.cos(a), 0.09*math.sin(a), -0.06)), 0.04, rnd)

def potato_harvest(m, rnd):  # single potato
    tuber(m, Vector((0, 0, 0.036)), 0.045, rnd, subdiv=3, eyes=6, flat=True)

# ---------- several plants per plot ----------
GRID4 = [(-0.17, -0.17, 0.0, 1.0), (0.17, -0.17, 1.9, 0.92), (-0.17, 0.17, 3.7, 1.05), (0.17, 0.17, 5.1, 0.96)]

def multi(fn, layout=GRID4):
    """Build one plant with fn, then place copies of it at each (x, y, rotation, scale) of the layout."""
    def build(m, rnd):
        before = set(bpy.context.scene.objects); fn(m, rnd)
        new = [o for o in bpy.context.scene.objects if o not in before]
        bpy.context.view_layer.update()  # make matrix_world reflect location/rotation set after creation
        for x, y, rz, sc in layout[1:]:
            T = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Scale(sc, 4)
            for o in new:
                c = o.copy(); c.data = o.data.copy(); bpy.context.collection.objects.link(c); c.matrix_world = T @ o.matrix_world
        x, y, rz, sc = layout[0]
        T = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Scale(sc, 4)
        for o in new: o.matrix_world = T @ o.matrix_world
    return build

# ---------- onion ----------
def onion_leaf(m, base, yaw, H, lean, r0, mat='onion_leaf', flop=0.0):
    """Hollow tubular leaf: rises, leans out, and with flop > 0 bends over towards the ground."""
    d = Vector((math.cos(yaw), math.sin(yaw), 0)); pts = []
    for i in range(8):
        t = i/7
        if flop and t > 0.35:  # bend over past the knee
            k = (t - 0.35)/0.65
            up = 0.35*H + H*0.65*math.sin(k*math.pi*0.5)*(1 - flop) - flop*H*0.45*k*k
            out = lean*H*t + flop*H*0.75*k
        else:
            up = H*t; out = lean*H*t*t
        pts.append(base + d*out + Vector((0, 0, max(up, 0.008))))
    tube("OnionLeaf", pts, [r0*(1 - 0.85*i/7) + 0.0008 for i in range(8)], m[mat], 6)

def onion_bulb(m, c, R, mat, roots=6, hi=False):
    prof = [(0, 0), (0.25*R, 0.01*R), (0.45*R, 0.05*R), (0.68*R, 0.14*R), (0.85*R, 0.3*R), (0.96*R, 0.47*R), (R, 0.65*R),
            (0.98*R, 0.83*R), (0.92*R, 1.0*R), (0.79*R, 1.17*R), (0.62*R, 1.32*R), (0.44*R, 1.45*R),
            (0.28*R, 1.56*R), (0.19*R, 1.66*R), (0.14*R, 1.76*R), (0, 1.82*R)]
    if not hi: prof = prof[::2] + ([prof[-1]] if len(prof) % 2 == 0 else [])  # lighter bulb for the field
    lathe("Bulb", prof, 28 if hi else 16, [m[mat]], loc=tuple(c))
    for i in range(roots):  # wiry roots under the base
        a = i*TAU/roots
        tube("Root", [c + Vector((0.2*R*math.cos(a), 0.2*R*math.sin(a), 0.02*R)),
                      c + Vector((0.45*R*math.cos(a), 0.45*R*math.sin(a), -0.35*R)),
                      c + Vector((0.6*R*math.cos(a+0.3), 0.6*R*math.sin(a+0.3), -0.7*R))], [0.0016, 0.0012, 0.0006], m['onion_root'], 3)

def onion_fan(m, rnd, base, n, H0, H1, r0, lean, mats=('onion_leaf',), flop=0.0):
    for i in range(n):
        f = i/max(1, n-1)
        onion_leaf(m, base, i*2.4 + rnd.uniform(-.2, .2), H1 + (H0-H1)*f, lean*(0.5 + f), r0,
                   mat=mats[i % len(mats)], flop=flop*(0.6 + 0.4*rnd.random()) if flop else 0.0)

def onion_stage01(m, rnd):  # thin green shoots
    for i, (yaw, H) in enumerate(((0.4, 0.11), (2.6, 0.09), (4.6, 0.07))):
        onion_leaf(m, Vector((0, 0, 0)), yaw, H, 0.25, 0.0034)

def onion_stage02(m, rnd):  # taller fan
    onion_fan(m, rnd, Vector((0, 0, 0)), 5, 0.17, 0.27, 0.006, 0.3)
    tube("Neck", [Vector((0, 0, -0.01)), Vector((0, 0, 0.03))], [0.008, 0.007], m['onion_neck'], 8)

def onion_stage03(m, rnd):  # bulb swelling at the surface
    onion_bulb(m, Vector((0, 0, 0.0)), 0.032, 'onion_young', roots=0)
    onion_fan(m, rnd, Vector((0, 0, 0.03)), 7, 0.28, 0.42, 0.008, 0.35)

def onion_stage04(m, rnd):  # golden bulb on the soil, tops fallen over
    onion_bulb(m, Vector((0, 0, 0.0)), 0.05, 'onion_skin', roots=4)
    onion_fan(m, rnd, Vector((0, 0, 0.065)), 7, 0.3, 0.4, 0.008, 0.3,
              mats=('onion_leaf', 'potato_leaf_y', 'potato_leaf_y', 'onion_leaf_dry'), flop=0.9)

def onion_harvest(m, rnd):  # cured onion with papery tip
    R = 0.045; c = Vector((0, 0, 0.03)); onion_bulb(m, c, R, 'onion_skin', roots=8, hi=True)
    tip = c + Vector((0, 0, 1.78*R))
    tube("DryNeck", [tip, tip + Vector((0.003, 0, 0.02)), tip + Vector((0.01, 0.002, 0.035))], [0.006, 0.004, 0.0015], m['onion_leaf_dry'], 6)

# ---------- carrot ----------
def frond(m, base, yaw, elev, L, rnd, mat='carrot_leaf', pairs=5):
    """Feathery carrot leaf: a thin stalk with pairs of small narrow leaflets and a forked tip."""
    d = Vector((math.cos(elev)*math.cos(yaw), math.cos(elev)*math.sin(yaw), math.sin(elev)))
    P = lambda t: base + d*L*t + Vector((0, 0, -0.3*L*t*t))
    tube("Stalk", [P(i/4) for i in range(5)], [0.0022, 0.002, 0.0016, 0.0012, 0.0006], m['carrot_stalk'], 4)
    for i in range(pairs):
        t = 0.3 + 0.65*i/pairs; tang = (P(t + 0.05) - P(t)).normalized(); e = math.asin(max(-1, min(1, tang.z)))
        sz = L*(0.4 - 0.06*i)
        for side in (-1, 1):  # each leaflet is a small fan of 3 narrow lobes
            for lobe in (-0.4, 0.0, 0.4):
                card(sz*(1 - abs(lobe)*0.4), sz*0.42, m[mat], P(t), yaw + side*(0.8 + lobe), e*0.5 + 0.1, side*0.9, segs=2, curl=0.2, fold=0.2)
    for side in (-0.4, 0.0, 0.4):
        card(L*0.3, L*0.14, m[mat], P(1), yaw + side, -0.2, segs=2, curl=0.1, fold=0.2)

def carrot_root(m, top, length, r, rnd, sides=8):
    n = 7; pts = [top + Vector((0.003*math.sin(i*1.7), 0.003*math.cos(i*1.3), -length*i/n)) for i in range(n+1)]
    radii = [r*(0.78 if i == 0 else (1 - (i/n)**1.4)*(1 + 0.04*math.sin(i*2.3))) + 0.0008 for i in range(n+1)]
    tube("Carrot", pts, radii, m['carrot'], sides)
    cap = prim("uv_sphere", m['carrot'], radius=r*0.8, segments=sides, ring_count=5); place(cap, tuple(top), scale=(1, 1, 0.35))

def carrot_tuft(m, rnd, crown, n, L0, L1, e0, e1, pairs=3):
    for i in range(n):
        f = i/max(1, n-1)
        frond(m, crown, i*2.4 + rnd.uniform(-.2, .2), e0 + (e1-e0)*f, L0 + (L1-L0)*f, rnd, pairs=pairs)

def carrot_stage01(m, rnd):  # two grass-like seed leaves and a first tiny frond
    tube("Stem", [Vector((0, 0, 0)), Vector((0, 0, 0.025))], [0.0022, 0.002], m['carrot_stalk'], 4)
    for side in (0.3, 0.3 + math.pi):
        card(0.075, 0.01, m['seedleaf'], Vector((0, 0, 0.025)), side, 0.55, segs=4, curl=0.3, fold=0.2)
    frond(m, Vector((0, 0, 0.025)), 1.9, 1.2, 0.05, rnd, pairs=2)

def carrot_stage02(m, rnd):
    carrot_root(m, Vector((0, 0, -0.03)), 0.05, 0.006, rnd, sides=6)
    carrot_tuft(m, rnd, Vector((0, 0, 0)), 5, 0.14, 0.18, 1.3, 0.9)

def carrot_stage03(m, rnd):  # orange shoulder just showing
    carrot_root(m, Vector((0, 0, 0.008)), 0.12, 0.014, rnd)
    carrot_tuft(m, rnd, Vector((0, 0, 0.01)), 7, 0.22, 0.28, 1.35, 0.85)

def carrot_stage04(m, rnd):  # mature: wide orange shoulder above the soil
    carrot_root(m, Vector((0, 0, 0.022)), 0.17, 0.021, rnd)
    carrot_tuft(m, rnd, Vector((0, 0, 0.024)), 8, 0.27, 0.35, 1.35, 0.8)

def carrot_harvest(m, rnd):  # pulled carrot with trimmed tops, lying flat
    before = set(bpy.context.scene.objects)
    carrot_root(m, Vector((0, 0, 0)), 0.17, 0.022, rnd, sides=12)
    carrot_tuft(m, rnd, Vector((0, 0, 0.004)), 5, 0.08, 0.11, 1.35, 1.0, pairs=3)
    R = Matrix.Translation((0.06, 0, 0.022)) @ Matrix.Rotation(-math.pi/2, 4, 'Y')
    for o in bpy.context.scene.objects:
        if o not in before: o.matrix_world = R @ o.matrix_world

# ---------- rice ----------
GRID9 = [(x*0.27, y*0.27, (x*3 + y*7) % 6, 0.9 + 0.05*((x + 2*y) % 3)) for x in (-1, 0, 1) for y in (-1, 0, 1)]

def paddy_plot(m, rnd):  # 1 x 1 m flooded bed: mud floor at z = 0.10, raised mud rim, water at z = 0.13
    bm = bmesh.new(); N = 30
    def h(x, y):
        d = 0.5 - max(abs(x), abs(y))
        if d < 0.07:  # gentle outer slope
            e = max(0.0, d/0.07); return 0.16*math.sin(e*math.pi/2) + rnd.uniform(-0.004, 0.004)*e
        if d < 0.1: return 0.16 + 0.006*math.sin((d - 0.07)/0.03*math.pi) + rnd.uniform(-0.004, 0.004)
        if d < 0.14:
            k = (d - 0.1)/0.04; k = k*k*(3 - 2*k); return 0.16*(1 - k) + 0.1*k
        return 0.1 + rnd.uniform(-0.003, 0.003)
    vs = [[bm.verts.new((i/N - 0.5, j/N - 0.5, 0)) for j in range(N+1)] for i in range(N+1)]
    for row in vs:
        for v in row: v.co.z = h(v.co.x, v.co.y)
    for i in range(N):
        for j in range(N):
            f = bm.faces.new((vs[i][j], vs[i+1][j], vs[i+1][j+1], vs[i][j+1])); f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    new_obj("Bed", bm, [m['mud']])
    w = prim("grid", m['water'], smooth=False, x_subdivisions=4, y_subdivisions=4, size=0.8); place(w, (0, 0, 0.13))

def rice_hill(m, rnd, n, L0, L1, e0, e1, mats, W=0.013):
    for i in range(n):
        f = i/max(1, n-1); yaw = i*2.4 + rnd.uniform(-.3, .3)
        card(L0 + (L1-L0)*f, W, m[mats[i % len(mats)]], Vector((0.006*math.cos(yaw), 0.006*math.sin(yaw), 0)),
             yaw, e0 + (e1-e0)*f, rnd.uniform(-.3, .3), segs=4, curl=0.35, fold=0.3)

def panicle(m, rnd, yaw, H, droop, grain):
    d = Vector((math.cos(yaw), math.sin(yaw), 0))
    pts = [d*0.01, d*0.03 + Vector((0, 0, H*0.5)), d*(0.04 + 0.08*droop) + Vector((0, 0, H*(0.95 - 0.1*droop))),
           d*(0.06 + 0.16*droop) + Vector((0, 0, H*(1.0 - 0.35*droop)))]
    tube("Culm", pts, [0.003, 0.0026, 0.002, 0.0012], m['rice_stem'], 4)
    for k in range(5):  # grain branches hanging off the head
        t = 0.25 + 0.15*k
        a = pts[2].lerp(pts[3], min(1, t*1.2)) if k else pts[2]
        side = Vector((-d.y, d.x, 0))*(0.02 if k % 2 else -0.02)
        b = a + d*0.025 + side + Vector((0, 0, -0.03 - 0.05*droop))
        tube("Grains", [a, a.lerp(b, 0.5) + Vector((0, 0, 0.005)), b], [0.004, 0.0045, 0.0015], m[grain], 4)

def rice_stage01(m, rnd):  # seedlings standing in the water
    rice_hill(m, rnd, 5, 0.1, 0.14, 1.35, 1.1, ['rice_young'], W=0.008)

def rice_stage02(m, rnd):  # tillering: arching green clump
    rice_hill(m, rnd, 9, 0.3, 0.42, 1.4, 0.95, ['rice_leaf', 'rice_young'])

def rice_stage03(m, rnd):  # heading: green panicles
    rice_hill(m, rnd, 9, 0.45, 0.6, 1.45, 1.0, ['rice_leaf'])
    for k in range(3): panicle(m, rnd, k*2.1 + 0.4, 0.62, 0.2, 'rice_grain_green')

def rice_stage04(m, rnd):  # ripe: golden, heavy drooping heads
    rice_hill(m, rnd, 9, 0.42, 0.55, 1.4, 0.85, ['rice_ripe', 'rice_ripe', 'rice_leaf'])
    for k in range(3): panicle(m, rnd, k*2.1 + 0.4, 0.62, 1.0, 'rice_grain_gold')

def rice_harvest(m, rnd):  # tied sheaf lying flat, heads to one side
    for i in range(20):
        a = (i % 5 - 2)*0.01; b = (i // 5 - 1.5)*0.01
        y, z = a + rnd.uniform(-.003, .003), 0.02 + b + rnd.uniform(-.003, .003)
        fan = (i % 5 - 2)*0.01
        pts = [Vector((-0.22, y - fan, z)), Vector((0.0, y, z)), Vector((0.16, y + fan, z + 0.004)), Vector((0.22, y + fan*1.8, z - 0.01))]
        tube("Straw", pts, [0.0025, 0.0025, 0.0022, 0.0015], m['rice_ripe'], 3)
        if i % 2 == 0:  # drooping grain head
            g = prim("uv_sphere", m['rice_grain_gold'], radius=0.012, segments=6, ring_count=4)
            place(g, tuple(pts[3] + Vector((0.028, 0, -0.008))), (0, 0.3, fan*4), (3.0, 0.9, 0.8))
    t = prim("torus", m['twine'], major_radius=0.03, minor_radius=0.004, major_segments=14, minor_segments=4)
    place(t, (-0.03, 0, 0.02), (0, math.pi/2, 0), (1, 1, 1))

# ---------- grapevine ----------
def vine_leaf(m, pos, yaw, elev, R, mat, roll=0.0, depth=0.5, sharp=0.7, tip=0.0):
    """Palmate five-lobed grape leaf, tip along +X, cupped and slightly drooping."""
    bm = bmesh.new(); N = 20
    c = bm.verts.new((0.12*R, 0, 0.004)); rings = []
    for scale in (0.55, 1.0):
        ring = []
        for i in range(N):
            th = TAU*i/N
            r = R*((1 - depth) + depth*abs(math.cos(2.5*th))**sharp)*scale*(1 + tip*max(0.0, math.cos(th))**6)
            if abs(math.atan2(math.sin(th - math.pi), math.cos(th - math.pi))) < 0.25: r *= 0.6  # petiole sinus
            x, y = 0.12*R + r*math.cos(th), r*math.sin(th)
            ring.append(bm.verts.new((x, y, -0.25*(x*x + y*y)/R + 0.06*R*scale*abs(math.sin(th)))))
        rings.append(ring)
    for i in range(N):
        j = (i+1) % N
        f = bm.faces.new((c, rings[0][i], rings[0][j])); f.smooth = True
        f = bm.faces.new((rings[0][i], rings[1][i], rings[1][j], rings[0][j])); f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = new_obj("VineLeaf", bm, [m[mat]])
    # leaf hangs from its petiole: move base (sinus) to pos
    o.location = pos; o.rotation_euler = Euler((roll, -elev, yaw), 'XYZ')
    o.location = pos + Euler((roll, -elev, yaw), 'XYZ').to_matrix() @ Vector((0.42*R, 0, 0))
    return o

def bunch(m, top, L, berry_r, mat, rnd, levels=5, seg=6, rings=4, density=1.9, width=0.3, taper=0.85, wing=False):
    """Grape bunch hanging from top: a solid core with berries packed over its surface.
    width: shoulder radius as a fraction of length; taper: 0.85 conical, ~0.4 cylindrical; wing: extra side cluster."""
    tube("Peduncle", [top, top + Vector((0.004, 0, -0.03))], [0.0025, 0.002], m['vine_cane'], 4)
    R0 = L*width
    ring = lambda t: max(berry_r*0.4, R0*(1 - t*taper))
    core = [(0, -0.02)] + [(ring(t)*0.8, -0.035 - L*0.92*t) for t in (0, 0.33, 0.66, 0.9)] + [(0.0, -0.03 - L*0.98)]
    lathe("Core", core, 10, [mat], loc=tuple(top))
    for k in range(levels):
        t = k/max(1, levels-1); z = -0.035 - L*0.92*t
        rr = ring(t); n = max(1, int(round(TAU*rr/(berry_r*density))))
        for i in range(n):
            a = TAU*i/n + k*0.6 + rnd.uniform(-.15, .15)
            p = top + Vector((rr*math.cos(a), rr*math.sin(a), z + rnd.uniform(-.003, .003)))
            b = prim("uv_sphere", mat, radius=berry_r*rnd.uniform(0.92, 1.05), segments=seg, ring_count=rings)
            place(b, tuple(p), scale=(1, 1, 1.12))
    if wing:
        a = rnd.uniform(0, TAU)
        bunch(m, top + Vector((R0*1.2*math.cos(a), R0*1.2*math.sin(a), -0.02)), L*0.45, berry_r, mat, rnd,
              levels=max(2, levels//2), seg=seg, rings=rings, density=density, width=width, taper=taper)

def trellis(m, rnd):  # 1 m module: two posts, two wires; plants sit at x = 0
    for x in (-0.48, 0.48):
        p = prim("cube", m['chestnut'], smooth=False, size=1); place(p, (x, 0, 0.65), scale=(0.07, 0.07, 1.5)); jitter(p, 0.002, int(x*10))
        cap = prim("cube", m['chestnut'], smooth=False, size=1); place(cap, (x, 0, 1.41), (0, 0, math.pi/4), (0.06, 0.06, 0.02))
    for z in (0.9, 1.3):
        tube("Wire", [Vector((-0.48, 0, z)), Vector((0.48, 0, z))], [0.0025, 0.0025], m['wire'], 4)

def vine_trunk(m, H, rnd):
    pts = [Vector((0.01*math.sin(i*1.9), 0.012*math.cos(i*1.4), H*i/5)) for i in range(6)]
    tube("Trunk", pts, [0.032, 0.028, 0.026, 0.024, 0.022, 0.02], m['vine_bark'], 7)
    return pts[-1]

def cordon(m, top, side, length, rnd):
    pts = [top, top + Vector((side*0.06, 0, 0.03)), top + Vector((side*length*0.5, 0.01, 0.035)), top + Vector((side*length, 0, 0.03))]
    tube("Cordon", pts, [0.02, 0.018, 0.015, 0.01], m['vine_bark'], 6)
    return pts

def canes_and_leaves(m, rnd, arm, side, n_canes, H, leaf_R, leaf_mats, clusters=None):
    out = []
    for k in range(n_canes):
        base = arm[1].lerp(arm[3], (k + 0.5)/n_canes + rnd.uniform(-0.08, 0.08))
        top = base + Vector((side*rnd.uniform(-0.03, 0.08), rnd.uniform(-.06, .06), H*rnd.uniform(0.75, 1.05)))
        mid = base.lerp(top, 0.5) + Vector((side*0.03, rnd.uniform(-.05, .05), 0))
        tube("Cane", [base, mid, top], [0.007, 0.005, 0.003], m['vine_cane'], 5)
        for j in range(4):
            t = min(1.0, 0.15 + 0.24*j + rnd.uniform(-.06, .06)); p = base.lerp(mid, t*2) if t < 0.5 else mid.lerp(top, t*2 - 1)
            yaw = rnd.choice((math.pi/2, -math.pi/2)) + rnd.uniform(-.9, .9) + side*0.3
            vine_leaf(m, p, yaw, rnd.uniform(-0.7, 0.25), leaf_R*rnd.uniform(0.8, 1.15),
                      leaf_mats[rnd.randrange(len(leaf_mats))], roll=rnd.uniform(-.6, .6))
        out.append(base)
    return out

def grapevine_stage01(m, rnd):  # rooted cutting with first leaves
    pts = [Vector((0, 0, 0)), Vector((0.004, 0, 0.12)), Vector((0.002, 0.003, 0.24))]
    tube("Cutting", pts, [0.012, 0.011, 0.01], m['vine_bark'], 6)
    for j, (z, yaw) in enumerate(((0.2, 0.3), (0.24, 2.5), (0.22, 4.4))):
        sh = Vector((0.004, 0, z)); tip = sh + Vector((0.04*math.cos(yaw), 0.04*math.sin(yaw), 0.05))
        tube("Shoot", [sh, tip], [0.004, 0.0025], m['vine_cane'], 4)
        vine_leaf(m, tip, yaw, 0.1, 0.06 - 0.008*j, 'vine_leaf_young')

def grapevine_stage02(m, rnd):  # trunk up to the wire, arms starting
    top = vine_trunk(m, 0.88, rnd)
    for side in (-1, 1):
        arm = cordon(m, top, side, 0.22, rnd)
        canes_and_leaves(m, rnd, arm, side, 1, 0.22, 0.075, ['vine_leaf', 'vine_leaf_young'])
    for z, yaw in ((0.35, 0.5), (0.6, 3.6)):
        vine_leaf(m, Vector((0.01, 0, z)), yaw, -0.2, 0.06, 'vine_leaf')

VARIETIES = [  # name, label, berry colour, bunch length, width, taper, berry radius, spacing (loose > 2.4), wing
    ("Sangiovese", "Sangiovese · red · Tuscany", "#4B2440", 0.17, 0.30, 0.85, 0.013, 2.4, False),
    ("NeroDAvola", "Nero d'Avola · red · Sicily", "#2B2340", 0.19, 0.28, 0.80, 0.0135, 2.3, False),
    ("Primitivo", "Primitivo · red · Puglia", "#6B2742", 0.14, 0.36, 0.85, 0.0125, 2.2, True),
    ("Vermentino", "Vermentino · white · coast", "#C8C46A", 0.20, 0.30, 0.80, 0.014, 2.8, True),
    ("Trebbiano", "Trebbiano · white · classic", "#B4C25E", 0.23, 0.22, 0.45, 0.012, 2.3, False),
    ("Moscato", "Moscato · white · sweet", "#D8B04E", 0.16, 0.30, 0.85, 0.0145, 2.7, False),
]

def grape_mat(v):
    return M(f"M_Food_Grape_{v[0]}", v[2], 0.3, sss=0.1 if v[2] < "#8" else 0.25)

def grapevine_full(m, rnd, fruit, var=VARIETIES[0]):
    top = vine_trunk(m, 0.88, rnd)
    for side in (-1, 1):
        arm = cordon(m, top, side, 0.44, rnd)
        bases = canes_and_leaves(m, rnd, arm, side, 4, 0.48, 0.095,
                                 ['vine_leaf', 'vine_leaf', 'vine_leaf_dark'] + (['vine_leaf_autumn'] if fruit == 'ripe' else []))
        for b in bases[::2]:  # two bunches per arm, spaced out
            hang = b + Vector((side*0.01, 0.05 if rnd.random() < 0.5 else -0.05, -0.01))
            if fruit == 'flower':
                bunch(m, hang, 0.08, 0.008, m['grape_green'], rnd, levels=4, seg=5, rings=3)
            else:
                _, _, _, L, w, tp, br, dens, wing = var
                bunch(m, hang, L, br, grape_mat(var), rnd, levels=max(4, round(L/0.028)), seg=6, rings=4,
                      density=dens, width=w, taper=tp, wing=wing)

def grapevine_stage03(m, rnd): grapevine_full(m, rnd, 'flower')
def grapevine_ripe(var):  # same vine for every variety (fixed seed), only the bunches differ
    return lambda m, rnd: grapevine_full(m, random.Random(77), 'ripe', var)

def grape_harvest(var):  # one ripe bunch lying on its side, with a leaf
    def build(m, rnd):
        before = set(bpy.context.scene.objects)
        _, _, _, L, w, tp, br, dens, wing = var
        bunch(m, Vector((0, 0, 0)), L*0.9, br*0.85, grape_mat(var), rnd, levels=max(5, round(L/0.022)), seg=8, rings=5,
              density=dens*0.9, width=w, taper=tp, wing=wing)
        vine_leaf(m, Vector((0.0, 0, 0.0)), 0.0, 0.6, 0.06, 'vine_leaf')
        bpy.context.view_layer.update()
        objs = [o for o in bpy.context.scene.objects if o not in before]
        R = Matrix.Rotation(math.pi/2 - 0.25, 4, 'Y')
        for o in objs: o.matrix_world = R @ o.matrix_world
        bpy.context.view_layer.update()
        zmin = min((o.matrix_world @ Vector(c)).z for o in objs for c in o.bound_box)
        for o in objs: o.matrix_world = Matrix.Translation((0, 0, -zmin)) @ o.matrix_world
    return build


# ---------- basil ----------
def basil_leaf(m, node, yaw, elev, L, mat='basil'):
    """Glossy cupped basil leaf on a short petiole."""
    d = Vector((math.cos(yaw), math.sin(yaw), 0)); pet = L*0.22
    tip = node + d*pet*math.cos(elev*0.6) + Vector((0, 0, pet*math.sin(elev*0.6)))
    tube("Petiole", [node, tip], [0.0018*L/0.05 + 0.0006, 0.0012*L/0.05 + 0.0005], m['basil_stem'], 3)
    card(L, L*0.64, m[mat], tip, yaw, elev, segs=3, curl=0.3, fold=0.55)

def basil_shoot(m, rnd, base, lean, yaw, h, nodes, L0, phase=0.0, tip_mat='basil_young', r0=0.004):
    """Stem with opposite leaf pairs, each pair turned 90 degrees, ending in a tuft of young leaves."""
    d = Vector((math.sin(lean)*math.cos(yaw), math.sin(lean)*math.sin(yaw), math.cos(lean)))
    P = lambda t: base + d*h*t + Vector((0, 0, -0.08*h*t*t*math.sin(lean)))
    tube("Stem", [P(i/4) for i in range(5)], [r0, r0*0.85, r0*0.7, r0*0.55, r0*0.4], m['basil_stem'], 5)
    for k in range(nodes):
        t = 0.18 + 0.72*k/max(1, nodes-1) if nodes > 1 else 0.6
        size = L0*(1.0 - 0.35*(k/max(1, nodes-1))**1.5)*rnd.uniform(0.92, 1.08)
        a = phase + k*math.pi/2 + rnd.uniform(-.15, .15)
        for side in (0, math.pi):
            basil_leaf(m, P(t), a + side, 0.45 - 0.55*(1 - k/max(1, nodes)) + rnd.uniform(-.1, .1), size,
                       'basil' if k < nodes - 1 or tip_mat == 'basil' else tip_mat)
    top = P(1.0)
    for i in range(4):  # terminal tuft
        card(L0*0.5, L0*0.32, m[tip_mat], top, phase + i*math.pi/2 + 0.4, 0.75, segs=3, curl=0.25, fold=0.5)
    return P

def basil_bush(m, rnd, h, branches, nodes, L, r0):
    P = basil_shoot(m, rnd, Vector((0, 0, 0)), 0.0, 0, h, nodes, L, r0=r0)
    for i in range(branches):
        t = 0.12 + 0.45*(i/max(1, branches-1))
        yaw = i*2.4 + rnd.uniform(-.2, .2)
        basil_shoot(m, rnd, P(t), rnd.uniform(0.6, 0.95), yaw, h*(0.72 - 0.3*t)*rnd.uniform(0.9, 1.05),
                    max(2, nodes - 1), L*0.92, phase=yaw, r0=r0*0.7)

def basil_stage01(m, rnd):  # sprout: two round seed leaves and the first true pair
    tube("Stem", [Vector((0, 0, 0)), Vector((0.002, 0, 0.03)), Vector((0, 0, 0.055))], [0.003, 0.0027, 0.0024], m['basil_stem'], 5)
    for side in (0.3, 0.3 + math.pi):
        card(0.03, 0.026, m['seedleaf'], Vector((0, 0, 0.045)), side, 0.1, segs=3, curl=0.1, fold=0.25)
    for side in (0.3 + math.pi/2, 0.3 - math.pi/2):
        card(0.034, 0.022, m['basil_young'], Vector((0, 0, 0.055)), side, 0.55, segs=3, curl=0.2, fold=0.5)

def basil_stage02(m, rnd):  # young plant, one stem with three leaf pairs
    basil_shoot(m, rnd, Vector((0, 0, 0)), 0.0, 0, 0.11, 3, 0.06, r0=0.0035)

def basil_stage03(m, rnd):  # bushy, side shoots growing
    basil_bush(m, rnd, 0.17, 4, 4, 0.07, 0.0045)

def basil_stage04(m, rnd):  # full, dense, glossy bush ready to pick
    basil_bush(m, rnd, 0.32, 8, 4, 0.095, 0.006)

def basil_harvest(m, rnd):  # bunch of cut sprigs tied with twine, lying flat
    before = set(bpy.context.scene.objects)
    for i, (yaw, lean) in enumerate([(0, 0), (1.2, 0.12), (2.6, 0.1), (4.0, 0.14), (5.2, 0.11)]):
        basil_shoot(m, rnd, Vector((0.004*math.cos(yaw), 0.004*math.sin(yaw), 0)), lean, yaw, 0.16*rnd.uniform(0.9, 1.05), 4, 0.07, phase=yaw, r0=0.0028)
    tw = prim("torus", m['twine'], major_radius=0.009, minor_radius=0.0022, major_segments=12, minor_segments=4)
    place(tw, (0, 0, 0.02))
    R = Matrix.Translation((-0.08, 0, 0.032)) @ Matrix.Rotation(math.pi/2, 4, 'Y')
    for o in bpy.context.scene.objects:
        if o not in before: o.matrix_world = R @ o.matrix_world


# ---------- cucumber ----------
def cuc_body(m, top, d, L, R, mat, seed=0, seg=12, rings=9):
    """Cucumber fruit hanging from top along direction d: ribbed, bumpy, rounded at both ends."""
    rr = random.Random(seed); bm = bmesh.new(); vs = []
    for k in range(rings + 1):
        t = k/rings
        prof = (math.sin(math.pi*min(1, t*1.08 + 0.02))**0.45)*(0.82 + 0.18*t)
        ring = []
        for i in range(seg):
            th = TAU*i/seg
            r = R*prof*(1 + 0.05*math.cos(4*th))*(1 + (rr.uniform(-.06, .06) if 0 < k < rings else 0))
            ring.append(bm.verts.new((r*math.cos(th), r*math.sin(th), -L*t)))
        vs.append(ring)
    for k in range(rings):
        for i in range(seg):
            j = (i+1) % seg; f = bm.faces.new((vs[k][i], vs[k][j], vs[k+1][j], vs[k+1][i])); f.smooth = True
    for ring, z in ((vs[0], 0.0), (vs[-1], -L)):  # close the ends
        c = bm.verts.new((0, 0, z + (0.004 if z == 0 else -0.004)))
        for i in range(seg):
            f = bm.faces.new((ring[i], ring[(i+1) % seg], c)); f.smooth = True
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = new_obj("Cucumber", bm, [m[mat]])
    o.matrix_world = Matrix.Translation(top) @ d.normalized().to_track_quat('-Z', 'Y').to_matrix().to_4x4()
    return o

def cuc_flower(m, c, d, size=0.018):
    """Yellow five-petal flower facing along d."""
    R = Matrix.Translation(c) @ d.normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()
    for k in range(5):
        o = card(size, size*0.8, m['flower'], Vector((0, 0, 0)), TAU*k/5, 0.35, segs=2, curl=-0.25, fold=0.1)
        o.matrix_basis = R @ o.matrix_basis
    ctr = prim("ico_sphere", m['flower'], subdivisions=1, radius=size*0.18); ctr.matrix_basis = R @ ctr.matrix_basis

def tendril(m, node, yaw, rnd, L=0.07):
    pts = []; base = node
    for i in range(14):
        t = i/13
        if t < 0.45: p = base + Vector((math.cos(yaw)*L*t*1.6, math.sin(yaw)*L*t*1.6, L*t*0.5))
        else:
            a = (t - 0.45)*TAU*2.2; r = 0.012*(1.2 - t)
            q = pts[6] if len(pts) > 6 else base
            p = q + Vector((math.cos(yaw)*(0.01 + r*math.cos(a)), math.sin(yaw)*(0.01 + r*math.cos(a)), r*math.sin(a) - 0.01*(t - 0.45)))
        pts.append(p)
    tube("Tendril", pts, [0.0012]*13 + [0.0005], m['cuc_stem'], 3)

def cuc_leaf(m, node, yaw, R, rnd, pet=None, elev=0.85):
    """Big shallow-lobed cucumber leaf on a long petiole."""
    pet = pet or R*0.9
    d = Vector((math.cos(yaw), math.sin(yaw), 0.35)).normalized()
    end = node + d*pet
    tube("Petiole", [node, node + d*pet*0.5 + Vector((0, 0, 0.01)), end], [0.0035*R/0.08 + 0.001, 0.003*R/0.08 + 0.001, 0.0025*R/0.08 + 0.0008], m['cuc_stem'], 4)
    vine_leaf(m, end, yaw + rnd.uniform(-.2, .2), elev + rnd.uniform(-.15, .1), R, 'cuc_leaf', roll=rnd.uniform(-.2, .2), depth=0.2, sharp=4.0)

def cuc_climber(m, rnd, H, nodes, leafR, fruit=None, flowers=(), babies=(), extra=False):
    pts = vine_path(H, nodes, rnd, x0=0.035)
    tube("Vine", pts, [0.008 - 0.004*i/nodes for i in range(nodes+1)], m['cuc_stem'], 5)
    for i in range(1, nodes+1):
        yaw = i*2.3 + 0.9
        if abs(math.atan2(math.sin(yaw), math.cos(yaw))) < 0.6: yaw += 1.3  # keep leaves off the stake side
        cuc_leaf(m, pts[i], yaw, leafR*(1 - 0.3*i/nodes)*rnd.uniform(0.92, 1.08), rnd)
        if extra and i % 2 == 0 and i < nodes:  # second leaf from a side shoot, for a fuller vine
            cuc_leaf(m, pts[i], yaw + 2.2, leafR*0.85*(1 - 0.3*i/nodes), rnd)
        tendril(m, pts[i], 0.0 + rnd.uniform(-.4, .4), rnd)  # tendrils reach toward the stake
        side = math.pi + ((i % 3) - 1)*0.95 + rnd.uniform(-.2, .2)  # fruit and flowers hang away from the stake
        out = Vector((math.cos(side), math.sin(side), 0))
        if i in flowers:
            c = pts[i] + out*0.04 + Vector((0, 0, 0.01)); tube("Pedicel", [pts[i], c], [0.0018, 0.0015], m['cuc_stem'], 3)
            cuc_flower(m, c, out + Vector((0, 0, 0.5)), 0.026)
        if i in babies:  # female flower: baby cucumber with the flower at its tip
            c = pts[i] + out*0.045; d = out*0.5 + Vector((0, 0, -1))
            tube("Peduncle", [pts[i], c], [0.002, 0.0018], m['cuc_stem'], 3)
            b = cuc_body(m, c, d, 0.06, 0.009, 'cuc_young', seed=i, seg=8, rings=5)
            cuc_flower(m, c + d.normalized()*0.062, d.normalized(), 0.02)
        if fruit and i in fruit:
            L, R = fruit[i]; c = pts[i] + out*0.06 + Vector((0, 0, -0.01)); d = out*0.3 + Vector((0, 0, -1))
            tube("Peduncle", [pts[i], c], [0.0028, 0.0024], m['cuc_stem'], 4)
            cuc_body(m, c, d, L, R, 'cucumber', seed=i)
    cuc_leaf(m, pts[-1], 2.0, leafR*0.45, rnd, elev=0.6)
    return pts

def cucumber_stage01(m, rnd):  # sprout: two oblong seed leaves and the first rough true leaf
    pts = [Vector((0, 0, 0)), Vector((0.003, 0, 0.03)), Vector((0, 0.002, 0.05))]
    tube("Stem", pts, [0.004, 0.0035, 0.003], m['cuc_stem'], 5)
    for side in (0.3, 0.3 + math.pi):
        card(0.045, 0.022, m['seedleaf'], pts[-1], side, 0.2, segs=3, curl=0.15, fold=0.25)
    cuc_leaf(m, pts[-1], 1.9, 0.022, rnd, pet=0.015, elev=0.7)

def cucumber_stage02(m, rnd):  # young plant: a few big leaves and the first tendrils, not yet climbing
    pts = [Vector((0, 0, 0)), Vector((0.01, 0.004, 0.04)), Vector((0.025, 0, 0.07)), Vector((0.04, -0.004, 0.09))]
    tube("Vine", pts, [0.0065, 0.006, 0.005, 0.004], m['cuc_stem'], 5)
    for i, (k, yaw, R) in enumerate(((1, 2.0, 0.085), (1, 4.2, 0.08), (2, 1.0, 0.075), (2, 5.4, 0.07), (3, 3.1, 0.06))):
        cuc_leaf(m, pts[k], yaw, R, rnd)
    tendril(m, pts[3], 0.0, rnd, 0.06)
    tendril(m, pts[2], -0.5, rnd, 0.05)

def cucumber_stage03(m, rnd):  # climbing the stake, yellow flowers and baby cucumbers
    cuc_climber(m, rnd, 0.8, 7, 0.105, flowers=(3, 5, 7), babies=(2, 4, 6), extra=True)
    ties(m, (0.3, 0.62))

def cucumber_stage04(m, rnd):  # full vine with ripe cucumbers, ready to pick
    cuc_climber(m, rnd, 1.08, 9, 0.115, flowers=(8, 9), babies=(7,), extra=True,
                fruit={2: (0.19, 0.022), 3: (0.17, 0.021), 4: (0.2, 0.023), 5: (0.16, 0.02), 6: (0.15, 0.019)})
    ties(m, (0.35, 0.7, 0.98))

def cucumber_harvest(m, rnd):  # one cucumber lying on its side with a stalk stub
    o = cuc_body(m, Vector((0, 0, 0)), Vector((1, 0, 0)), 0.2, 0.023, 'cucumber', seed=5, seg=16, rings=14)
    tube("Stalk", [Vector((0.004, 0, 0)), Vector((-0.012, 0, 0.002)), Vector((-0.02, 0.002, 0.006))], [0.003, 0.0026, 0.0022], m['cuc_stem'], 5)
    bpy.context.view_layer.update()
    before = [ob for ob in bpy.context.scene.objects if ob.type == 'MESH']
    zmin = min((ob.matrix_world @ v.co).z for ob in before for v in ob.data.vertices)
    for ob in before: ob.location.z -= zmin


# ---------- garlic ----------
def strap(m, base, yaw, L, W, rise, mat, droop=0.5, n=6):
    """Flat strap leaf with a shallow V-fold, rising at angle rise and arching over by droop."""
    d = Vector((math.cos(yaw), math.sin(yaw), 0)); side = Vector((-math.sin(yaw), math.cos(yaw), 0))
    bm = bmesh.new(); rows = []
    for i in range(n + 1):
        t = i/n
        a = rise - droop*t*t*2.0  # angle above horizontal falls along the leaf
        if i == 0: p = base.copy()
        else: p = prev + (d*math.cos(a) + Vector((0, 0, math.sin(a))))*L/n
        prev = p
        w = W*0.5*(1 - t**3)*(0.75 + 0.25*min(1, t*5)); up = Vector((0, 0, 1))
        rows.append((bm.verts.new(p + side*w), bm.verts.new(p + up*w*0.35), bm.verts.new(p - side*w)))
    for i in range(n):
        for a, b in ((0, 1), (1, 2)):
            f = bm.faces.new((rows[i][a], rows[i+1][a], rows[i+1][b], rows[i][b])); f.smooth = True
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_obj("GarlicLeaf", bm, [m[mat]])

def garlic_plant(m, rnd, stemH, n, L0, L1, W, r0, mats=('garlic_leaf',), droop=0.5):
    tube("Stem", [Vector((0, 0, 0)), Vector((0, 0, stemH))], [r0, r0*0.8], m['garlic_leaf'], 6)
    a0 = rnd.uniform(0, TAU)
    for i in range(n):
        f = i/max(1, n-1)
        yaw = a0 + (i % 2)*math.pi + 0.25*i + rnd.uniform(-.15, .15)  # two-ranked fan, slowly twisting
        strap(m, Vector((0, 0, stemH*(0.35 + 0.65*f))), yaw, L0 + (L1-L0)*f, W*(1 - 0.25*f), 1.25 - 0.35*(1 - f),
              mats[min(len(mats)-1, int((1 - f)*len(mats)))], droop=droop*(0.6 + 0.6*(1 - f)))

def garlic_scape(m, top, yaw, H, rnd):
    """Curly flower stalk: rises, makes one loop, ends in a pointed papery spathe."""
    d = Vector((math.cos(yaw), math.sin(yaw), 0)); pts = [top, top + Vector((0, 0, H*0.6))]
    c = pts[-1] + d*0.035; R = 0.035
    for k in range(1, 9):
        a = math.pi + TAU*0.85*k/8
        pts.append(c + d*R*math.cos(a) + Vector((0, 0, R*math.sin(a) + 0.01*k/8)))
    end = pts[-1] + (d*0.4 + Vector((0, 0, 1))).normalized()*H*0.15; pts.append(end)
    tube("Scape", pts, [0.0035]*len(pts[:-1]) + [0.003], m['garlic_scape'], 5)
    tang = (pts[-1] - pts[-2]).normalized()
    sp = prim("cone", m['garlic_spathe'], vertices=8, radius1=0.006, radius2=0.0, depth=0.06)
    sp.matrix_basis = Matrix.Translation(end + tang*0.028) @ tang.to_track_quat('Z', 'Y').to_matrix().to_4x4()

def garlic_bulb(m, c, R, roots=10, seg=12, rings=7, neck=0.25):
    """Garlic head: cloves bulge as lobes, white papery skin with purple streaks, neck on top."""
    bm = bmesh.new(); vs = []; cl = 8
    for k in range(rings + 1):
        ph = math.pi*k/rings
        ring = []
        for i in range(seg):
            th = TAU*i/seg
            lobe = 1 + 0.2*abs(math.cos(cl*th/2))**0.6 - 0.1
            r = R*math.sin(ph)*lobe*(1 - 0.55*max(0, -math.cos(ph))**1.6)
            z = -R*(0.55 if math.cos(ph) > 0 else 0.95)*math.cos(ph)
            ring.append(bm.verts.new((r*math.cos(th), r*math.sin(th), z)))
        vs.append(ring)
    for k in range(rings):
        for i in range(seg):
            j = (i+1) % seg; f = bm.faces.new((vs[k][i], vs[k][j], vs[k+1][j], vs[k+1][i])); f.smooth = True
            f.material_index = 1 if (i % 4 == 2 and 0 < k < rings*0.55 and seg >= 24) else 0
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = new_obj("Bulb", bm, [m['garlic_skin'], m['garlic_streak']]); o.location = c + Vector((0, 0, R*0.55))
    top = c + Vector((0, 0, R*1.5))
    if neck: tube("Neck", [c + Vector((0, 0, R*1.3)), top + Vector((0, 0, R*neck*0.5)), top + Vector((R*0.04, 0, R*neck))], [R*0.17, R*0.1, R*0.07], m['onion_leaf_dry'], 6)
    for i in range(roots):
        a = i*TAU/roots
        rr = 0.12*R + 0.1*R*(i % 3)
        tube("Root", [c + Vector((rr*math.cos(a), rr*math.sin(a), 0.1*R)),
                      c + Vector(((rr + 0.12*R)*math.cos(a+0.3), (rr + 0.12*R)*math.sin(a+0.3), -0.02*R))], [0.0013, 0.0008], m['onion_root'], 3)

def garlic_stage01(m, rnd):  # sprout: two flat blades from the clove
    garlic_plant(m, rnd, 0.02, 2, 0.06, 0.08, 0.008, 0.0035, mats=('seedleaf',), droop=0.25)

def garlic_stage02(m, rnd):  # flat leaf fan
    garlic_plant(m, rnd, 0.06, 6, 0.14, 0.2, 0.022, 0.006)

def garlic_stage03(m, rnd):  # tall fan with curly scape, bulb swelling underground
    garlic_plant(m, rnd, 0.1, 8, 0.2, 0.28, 0.028, 0.008)
    garlic_scape(m, Vector((0, 0, 0.1)), rnd.uniform(0, TAU), 0.3, rnd)

def garlic_stage04(m, rnd):  # lower leaves dried, white bulb showing, ready to lift
    garlic_bulb(m, Vector((0, 0, -0.03)), 0.03, roots=0, seg=10, rings=5, neck=0)
    garlic_plant(m, rnd, 0.09, 7, 0.18, 0.25, 0.026, 0.008, mats=('garlic_leaf', 'potato_leaf_y', 'onion_leaf_dry', 'onion_leaf_dry'), droop=0.8)

def garlic_harvest(m, rnd):  # cured head with a short cut neck and root tuft
    garlic_bulb(m, Vector((0, 0, 0.003)), 0.032, roots=16, seg=32, rings=12, neck=0.7)


# ---------- peppers ----------
def pepper_body(m, top, d, L, R, mat, prof, lobes=0, lobe_amp=0.0, wrinkle=0.0, bend=0.0, seed=0, seg=12, rings=8, tip_lobes=0.0):
    """Pepper fruit from its shoulder at top along d. prof(t) gives the radius factor along the length."""
    rr = random.Random(seed); bm = bmesh.new(); vs = []
    for k in range(rings + 1):
        t = k/rings; ring = []
        for i in range(seg):
            th = TAU*i/seg
            lob = 1 + lobe_amp*math.cos(lobes*th) if lobes else 1
            r = R*prof(t)*lob*(1 + (rr.uniform(-wrinkle, wrinkle) if 0 < k < rings else 0))
            z = -L*t + (tip_lobes*L*max(0, math.cos(lobes*th)) if lobes and k == rings else 0)
            ring.append(bm.verts.new((r*math.cos(th) + bend*L*t*t, r*math.sin(th), z)))
        vs.append(ring)
    for k in range(rings):
        for i in range(seg):
            j = (i+1) % seg; f = bm.faces.new((vs[k][i], vs[k][j], vs[k+1][j], vs[k+1][i])); f.smooth = True
    for ring, z, dz in ((vs[0], 0.0, 0.003), (vs[-1], -L, -0.002)):
        cx = sum(v.co.x for v in ring)/seg
        c = bm.verts.new((cx, 0, z + dz))
        for i in range(seg):
            f = bm.faces.new((ring[i], ring[(i+1) % seg], c)); f.smooth = True
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = new_obj("Pepper", bm, [m[mat]])
    o.matrix_world = Matrix.Translation(top) @ d.normalized().to_track_quat('-Z', 'Y').to_matrix().to_4x4()
    return o

def pepper_fruit(m, node, kind, mat, rnd, d=None, seed=0, hi=False):
    """Hang (or for peperoncino, stand) a fruit from a branch node, with its stalk and calyx."""
    if kind == "bell":
        d = d or Vector((rnd.uniform(-.2, .2), rnd.uniform(-.2, .2), -1)); L, R, sl = 0.085, 0.04, 0.03
        prof = lambda t: (0.78 + 0.22*math.sin(min(1, t*3)*math.pi/2))*(1 - 0.12*t)*(1 - 0.5*max(0, t - 0.85)/0.15)
        kw = dict(lobes=4, lobe_amp=0.1, tip_lobes=0.06, seg=24 if hi else 12, rings=10 if hi else 6)
    elif kind == "chili":
        d = d or Vector((rnd.uniform(-.35, .35), rnd.uniform(-.35, .35), 1)); L, R, sl = 0.055, 0.007, 0.012
        prof = lambda t: (1 - t)**0.8*0.95 + 0.05
        kw = dict(bend=rnd.uniform(.12, .25)*rnd.choice((-1, 1)), seg=10 if hi else 6, rings=8 if hi else 4)
    else:  # friggitello: long, thin, wrinkled, blunt tip
        d = d or Vector((rnd.uniform(-.3, .3), rnd.uniform(-.3, .3), -1)); L, R, sl = 0.11, 0.013, 0.02
        prof = lambda t: (1 - 0.45*t)*(1 - 0.6*max(0, t - 0.88)/0.12)
        kw = dict(wrinkle=0.08, bend=rnd.uniform(.08, .2)*rnd.choice((-1, 1)), seg=12 if hi else 7, rings=10 if hi else 6)
    d = d.normalized(); up = Vector((0, 0, 1))
    c = node + (d*0.4 + up*(0.6 if d.z < 0 else -0.2)).normalized()*sl  # short arching stalk
    tube("Stalk", [node, (node + c)/2 + up*sl*0.25, c], [R*0.18 + 0.0012, R*0.16 + 0.001, R*0.15 + 0.001], m['pepper_stem'], 4)
    cal = prim("cone", m['pepper_calyx'], vertices=6 if not hi else 10, radius1=R*0.55, radius2=R*0.2, depth=R*0.3)
    cal.matrix_basis = Matrix.Translation(c) @ (-d).to_track_quat('Z', 'Y').to_matrix().to_4x4()
    return pepper_body(m, c + d*R*0.1, d, L, R, mat, prof, seed=seed, **kw)

def pepper_flower(m, node, rnd, size=0.012, mat='pepper_flower', center=None):
    d = Vector((rnd.uniform(-.3, .3), rnd.uniform(-.3, .3), -1)).normalized()  # nodding flower
    c = node + d*0.015 + Vector((0, 0, 0.012))
    tube("Pedicel", [node, node + Vector((0, 0, 0.014)), c], [0.0012, 0.0011, 0.001], m['pepper_stem'], 3)
    R = Matrix.Translation(c) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    for k in range(5):
        o = card(size, size*0.7, m[mat], Vector((0, 0, 0)), TAU*k/5, 0.45, segs=2, curl=-0.2, fold=0.1)
        o.matrix_basis = R @ o.matrix_basis
    if center:
        cc = prim("cone", m[center], vertices=5, radius1=size*0.22, radius2=0.0, depth=size*0.5); cc.matrix_basis = R @ Matrix.Translation((0, 0, size*0.2))

def pepper_branch(m, rnd, p, d, l, level, leafL, r, forks, tips, leaf_mat='pepper_leaf', stem_mat='pepper_stem', wr=0.5):
    end = p + d*l
    tube("Branch", [p, (p + end)/2 + Vector((0, 0, 0.004)), end], [r, r*0.9, r*0.8], m[stem_mat], 4)
    y0 = rnd.uniform(0, TAU)
    for k, t in enumerate((0.3, 0.6, 0.92)):  # alternate glossy leaves along the branch
        yaw = y0 + k*2.4
        card(leafL*rnd.uniform(0.9, 1.1), leafL*wr, m[leaf_mat], p + (end - p)*t, yaw, rnd.uniform(-0.25, 0.25), segs=2 if wr < 0.6 else 3, curl=0.3, fold=0.4)
    if level == 0:
        tips.append(end)
        for k in range(4):  # terminal tuft
            card(leafL*0.75, leafL*wr*0.76, m[leaf_mat], end, y0 + k*1.6, 0.45, segs=2, curl=0.25, fold=0.4)
        return
    forks.append(end)
    az = rnd.uniform(0, TAU)
    for sgn in (-1, 1):
        h = Vector((math.cos(az), math.sin(az), 0)); axis = d.cross(h)
        if axis.length < 1e-4: axis = Vector((1, 0, 0))
        nd = (Matrix.Rotation(sgn*rnd.uniform(0.6, 0.85), 3, axis.normalized()) @ d)
        nd = (nd + Vector((0, 0, 0.05))).normalized()
        pepper_branch(m, rnd, end, nd, l*0.78, level - 1, leafL, r*0.72, forks, tips, leaf_mat, stem_mat, wr)

def pepper_bush(m, rnd, H, levels, leafL, r0=0.007, leaf_mat='pepper_leaf', stem_mat='pepper_stem', wr=0.5):
    """Pepper plant: a short main stem that forks in two again and again (Y-shaped branching)."""
    stem = H*0.18
    tube("Stem", [Vector((0, 0, 0)), Vector((0.003, 0, stem*0.5)), Vector((0, 0, stem))], [r0, r0*0.92, r0*0.85], m[stem_mat], 5)
    card(leafL*0.9, leafL*wr*0.9, m[leaf_mat], Vector((0, 0, stem*0.55)), rnd.uniform(0, TAU), 0.0, segs=3, curl=0.3, fold=0.35)
    forks, tips = [Vector((0, 0, stem))], []
    if levels < 1: return forks, tips
    l = (H - stem)/(1 + 0.78 + 0.78**2)*1.25 if levels >= 3 else (H - stem)/(1 + 0.78)*1.15
    pepper_branch(m, rnd, Vector((0, 0, stem)), Vector((0.08, 0, 1)).normalized(), l, levels - 1, leafL, r0*0.8, forks, tips, leaf_mat, stem_mat, wr)
    return forks, tips

def pepper_stage01(m, rnd):  # sprout: two narrow seed leaves and the first pair of true leaves
    tube("Stem", [Vector((0, 0, 0)), Vector((0.002, 0, 0.03)), Vector((0, 0, 0.05))], [0.0028, 0.0025, 0.0022], m['pepper_stem'], 5)
    for side in (0.3, 0.3 + math.pi):
        card(0.04, 0.012, m['seedleaf'], Vector((0, 0, 0.05)), side, 0.25, segs=3, curl=0.2, fold=0.2)
    for side in (0.3 + math.pi/2, 0.3 - math.pi/2):
        card(0.03, 0.015, m['pepper_leaf'], Vector((0, 0, 0.052)), side, 0.7, segs=3, curl=0.2, fold=0.35)

def pepper_stage02(m, rnd):  # young bush, first fork
    pepper_bush(m, rnd, 0.2, 2, 0.065, r0=0.005)

def pepper_stage03(m, rnd):  # bushy, white nodding flowers at the forks
    forks, tips = pepper_bush(m, rnd, 0.36, 3, 0.085, r0=0.0065)
    for f in forks: pepper_flower(m, f, rnd)
    for t in tips[::2]: pepper_flower(m, t, rnd, 0.01)

PEPPERS = [  # key, label, plant height, fork levels, leaf length, fruit kind, fruit materials (cycled)
    ("Bell", "Bell pepper · large, sweet", 0.5, 3, 0.1, "bell", ['bell_red', 'bell_red', 'bell_green', 'bell_red']),
    ("Peperoncino", "Peperoncino · hot chili", 0.42, 4, 0.055, "chili", ['chili_red', 'chili_red', 'chili_red', 'chili_green']),
    ("Friggitello", "Friggitello · sweet frying pepper", 0.48, 3, 0.09, "friggi", ['friggi']),
]

def pepper_ripe(pv):
    key, label, H, levels, leafL, kind, mats = pv
    def build(m, rnd):
        forks, tips = pepper_bush(m, rnd, H, levels, leafL, r0=0.008)
        nodes = (tips if kind == "chili" else forks[1:] + tips[::3])
        for i, n in enumerate(nodes):
            pepper_fruit(m, n, kind, mats[i % len(mats)], rnd, seed=i)
        if kind != "chili": pepper_flower(m, tips[-1], rnd)
    return build

def pepper_harvest(kind, mat):
    def build(m, rnd):
        if kind == "bell": d = Vector((0, 0, -1)); node = Vector((0, 0, 0.11))
        elif kind == "chili": d = Vector((1, 0, -0.08)); node = Vector((-0.04, 0, 0.012))
        else: d = Vector((1, 0, -0.05)); node = Vector((-0.07, 0, 0.018))
        o = pepper_fruit(m, node, kind, mat, random.Random(3), d=d, seed=7, hi=True)
        bpy.context.view_layer.update()
        obs = [ob for ob in bpy.context.scene.objects if ob.type == 'MESH']
        zmin = min((ob.matrix_world @ v.co).z for ob in obs for v in ob.data.vertices)
        for ob in obs: ob.location.z -= zmin
    return build


# ---------- eggplant ----------
def egg_prof(t):  # teardrop: narrow shoulder, full rounded bottom
    r = 0.5 + 0.5*math.sin(min(1, t/0.72)*math.pi/2)
    if t > 0.72: r *= math.sqrt(max(0.0, 1 - ((t - 0.72)/0.28)**2))
    return max(r, 0.04)

def eggplant_fruit(m, node, L, R, mat, rnd, d=None, seed=0, hi=False):
    d = (d or Vector((rnd.uniform(-.25, .25), rnd.uniform(-.25, .25), -1))).normalized(); up = Vector((0, 0, 1))
    c = node + (d*0.5 + up*0.5).normalized()*0.03
    tube("Stalk", [node, (node + c)/2 + up*0.01, c], [0.005, 0.0048, 0.0045], m['egg_calyx'], 5)
    body = pepper_body(m, c + d*R*0.15, d, L, R, mat, egg_prof, seed=seed, wrinkle=0.0, seg=20 if hi else 10, rings=12 if hi else 7)
    Rm = Matrix.Translation(c) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    cap = prim("cone", m['egg_calyx'], vertices=10 if hi else 6, radius1=R*0.62, radius2=R*0.18, depth=R*0.5)
    cap.matrix_basis = Rm @ Matrix.Translation((0, 0, R*0.3)) @ Matrix.Rotation(math.pi, 4, 'X')
    for k in range(5):  # spiky sepals folding down over the shoulder
        o = card(R*1.15, R*0.42, m['egg_calyx'], Vector((0, 0, 0)), TAU*k/5 + seed, 0.55, segs=2, curl=0.45, fold=0.2)
        o.matrix_basis = Rm @ Matrix.Translation((0, 0, R*0.35)) @ Matrix.Rotation(math.pi, 4, 'X') @ o.matrix_basis
    return body

def eggplant_stage01(m, rnd):  # sprout: two oval seed leaves on a purple stem
    tube("Stem", [Vector((0, 0, 0)), Vector((0.002, 0, 0.03)), Vector((0, 0, 0.05))], [0.003, 0.0027, 0.0024], m['egg_stem'], 5)
    for side in (0.3, 0.3 + math.pi):
        card(0.035, 0.018, m['seedleaf'], Vector((0, 0, 0.05)), side, 0.2, segs=3, curl=0.2, fold=0.2)
    for side in (0.3 + math.pi/2, 0.3 - math.pi/2):
        card(0.035, 0.024, m['egg_leaf'], Vector((0, 0, 0.052)), side, 0.65, segs=3, curl=0.2, fold=0.35)

EGG = dict(leaf_mat='egg_leaf', stem_mat='egg_stem', wr=0.68)

def eggplant_stage02(m, rnd):  # young bush with broad leaves
    pepper_bush(m, rnd, 0.22, 2, 0.09, r0=0.006, **EGG)

def eggplant_stage03(m, rnd):  # purple star flowers and a first small fruit
    forks, tips = pepper_bush(m, rnd, 0.42, 3, 0.12, r0=0.008, **EGG)
    for f in forks[1:] + tips[::2]: pepper_flower(m, f, rnd, 0.042, 'egg_flower', 'flower')
    eggplant_fruit(m, forks[1], 0.06, 0.014, 'eggplant_young', rnd, seed=1)

def eggplant_stage04(m, rnd):  # glossy dark fruits hanging under the leaves, ready to pick
    forks, tips = pepper_bush(m, rnd, 0.6, 3, 0.14, r0=0.01, **EGG)
    for i, f in enumerate(forks[1:4]):
        eggplant_fruit(m, f, (0.17, 0.15, 0.14)[i], (0.034, 0.031, 0.03)[i], 'eggplant', rnd, seed=i)
    for t in tips[::3]: pepper_flower(m, t, rnd, 0.032, 'egg_flower', 'flower')

def eggplant_harvest(m, rnd):  # one eggplant lying on its side, cap and stalk on
    eggplant_fruit(m, Vector((-0.1, 0, 0.04)), 0.17, 0.036, 'eggplant', random.Random(2), d=Vector((1, 0, -0.08)), seed=4, hi=True)
    bpy.context.view_layer.update()
    obs = [ob for ob in bpy.context.scene.objects if ob.type == 'MESH']
    zmin = min((ob.matrix_world @ v.co).z for ob in obs for v in ob.data.vertices)
    for ob in obs: ob.location.z -= zmin


# ---------- watermelon ----------
def wm_body(m, c, yaw, L, R, seg=16, rings=10, spot=True):
    """Striped watermelon lying on its side (long axis along yaw), with a pale field spot underneath."""
    bm = bmesh.new(); vs = []
    for k in range(rings + 1):
        ph = math.pi*k/rings; ring = []
        for i in range(seg):
            th = TAU*i/seg
            ring.append(bm.verts.new((-L*0.5*math.cos(ph), R*math.sin(ph)*math.cos(th), R*0.94*math.sin(ph)*math.sin(th))))
        vs.append(ring)
    for k in range(rings):
        for i in range(seg):
            j = (i+1) % seg; f = bm.faces.new((vs[k][i], vs[k][j], vs[k+1][j], vs[k+1][i])); f.smooth = True
            th = TAU*(i + 0.5)/seg; x = (k + 0.5)/rings
            zc = math.sin(th)
            if spot and zc < -0.75 and 0.2 < x < 0.8: f.material_index = 2
            else: f.material_index = 1 if math.cos(9*th + (0.6 if rings >= 14 else 0.0)*math.sin(x*TAU*1.5)) > 0.1 else 0
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = new_obj("Watermelon", bm, [m['wm_light'], m['wm_dark'], m['wm_spot']])
    o.location = c + Vector((0, 0, R*0.9)); o.rotation_euler = (0, 0, yaw)
    return o

def runner(m, rnd, start, yaw, length, leafR, nodes, flowers=(), fruits=None, depth=0.5, sharp=0.9, kind='wm', leaf_mat='melon_leaf', stem_mat='melon_stem', tendrils=True, tip=0.0):
    """Vine creeping over the soil with lobed leaves on upright petioles, tendrils and flowers."""
    pts = []; p = start.copy(); a = yaw
    for i in range(nodes*2 + 1):
        pts.append(p.copy())
        a += rnd.uniform(-0.25, 0.25)
        p = p + Vector((math.cos(a), math.sin(a), 0))*length/(nodes*2); p.z = start.z + 0.006
    tube("Runner", pts, [0.0055 - 0.003*i/len(pts) for i in range(len(pts))], m[stem_mat], 4)
    for n in range(1, nodes + 1):
        q = pts[n*2]; side = 1 if n % 2 else -1
        f = 1 - 0.4*n/nodes
        d = (Vector((math.cos(a + side*1.2), math.sin(a + side*1.2), 0))*0.35 + Vector((0, 0, 1))).normalized()
        top = q + d*leafR*0.9
        tube("Petiole", [q, q + d*leafR*0.5 + Vector((0, 0, 0.005)), top], [w*(1.8 if kind == 'pumpkin' else 1) for w in (0.0028, 0.0025, 0.0022)], m[stem_mat], 3)
        vine_leaf(m, top, a + side*1.4 + rnd.uniform(-.3, .3), rnd.uniform(0.15, 0.45), leafR*f*rnd.uniform(0.9, 1.1), leaf_mat if isinstance(leaf_mat, str) else leaf_mat[n % len(leaf_mat)],
                  roll=rnd.uniform(-.25, .25), depth=depth, sharp=sharp, tip=tip)
        if tendrils and n % 2 == 0: tendril(m, q + Vector((0, 0, 0.005)), a - side*1.2, rnd, 0.04)
        if n in flowers:
            c = q + Vector((0, 0, 0.035)); tube("Pedicel", [q, c], [0.0015, 0.0013], m['melon_stem'], 3)
            cuc_flower(m, c, Vector((math.cos(a - side), math.sin(a - side), 1.2)), 0.045 if kind == 'pumpkin' else 0.024)
        if fruits and n in fruits:
            L, R = fruits[n]; off = Vector((math.cos(a - side*1.4), math.sin(a - side*1.4), 0))
            c = q + off*(R*1.1); c.z = start.z - 0.012
            tube("Peduncle", [q + Vector((0, 0, 0.004)), c + off*(-R*0.6) + Vector((0, 0, R*0.6))], [0.003, 0.0028], m['melon_stem'], 4)
            if kind == 'wm': wm_body(m, c, a + rnd.uniform(-.4, .4), L, R, seg=18 if L < 0.15 else 24, rings=8 if L < 0.15 else 10, spot=L > 0.2)
            elif kind == 'pumpkin': pumpkin_body(m, c, R, ripe=R > 0.07, seed=n, yaw=rnd.uniform(0, TAU))
            else: melon_body(m, c, a + rnd.uniform(-.4, .4), R, ripe=R > 0.05, seed=n)
    return pts

def watermelon_stage01(m, rnd):  # sprout: two oval seed leaves and a first lobed leaf
    tube("Stem", [Vector((0, 0, 0)), Vector((0.002, 0, 0.025)), Vector((0, 0, 0.04))], [0.003, 0.0027, 0.0024], m['melon_stem'], 5)
    for side in (0.3, 0.3 + math.pi):
        card(0.032, 0.018, m['seedleaf'], Vector((0, 0, 0.04)), side, 0.15, segs=3, curl=0.15, fold=0.2)
    vine_leaf(m, Vector((0, 0, 0.045)), 1.9, 0.55, 0.022, 'melon_leaf', depth=0.5, sharp=0.9)

def watermelon_stage02(m, rnd):  # short runners starting to creep
    for k, yaw in enumerate((0.3, 2.4, 4.4)):
        runner(m, rnd, Vector((0, 0, 0)), yaw, 0.22, 0.075, 3)

def watermelon_stage03(m, rnd):  # runners spread, yellow flowers and small striped fruit
    for k, yaw in enumerate((0.3, 1.9, 3.5, 5.0)):
        runner(m, rnd, Vector((0, 0, 0)), yaw, 0.38, 0.095, 6, flowers=(2, 4) if k % 2 == 0 else (3,),
               fruits={3: (0.09, 0.035)} if k in (1, 3) else None)

def watermelon_stage04(m, rnd):  # vines across the bed, two big ripe watermelons
    for k, yaw in enumerate((0.25, 1.5, 2.8, 4.0, 5.2)):
        runner(m, rnd, Vector((0, 0, 0)), yaw, 0.44, 0.11, 7, flowers=(5,) if k % 2 else (),
               fruits={3: (0.3, 0.12)} if k in (0, 3) else None)

def watermelon_harvest(m, rnd):  # whole ripe watermelon with a short stalk
    wm_body(m, Vector((0, 0, 0.012)), 0.0, 0.3, 0.12, seg=36, rings=16)
    tube("Stalk", [Vector((0.148, 0, 0.12)), Vector((0.165, 0.003, 0.128)), Vector((0.175, 0.01, 0.14))], [0.004, 0.0035, 0.003], m['melon_stem'], 5)
    bpy.context.view_layer.update()
    obs = [ob for ob in bpy.context.scene.objects if ob.type == 'MESH']
    zmin = min((ob.matrix_world @ v.co).z for ob in obs for v in ob.data.vertices)
    for ob in obs: ob.location.z -= zmin

def watermelon_slice(m, rnd):  # half-moon slice lying flat: green skin, pale rind, red flesh, black seeds
    R, T, N = 0.12, 0.028, 20
    bands = [(1.0, 'wm_dark'), (0.955, 'wm_rind'), (0.88, 'wm_flesh')]
    bm = bmesh.new(); mats = ['wm_dark', 'wm_rind', 'wm_flesh', 'wm_light']; idx = {k: i for i, k in enumerate(mats)}
    def arc(r, z): return [bm.verts.new((r*R*math.cos(math.pi*i/N), r*R*math.sin(math.pi*i/N), z)) for i in range(N + 1)]
    for z, flip in ((0.0, True), (T, False)):
        rings = [arc(b[0], z) for b in bands]; c = bm.verts.new((0, 0, z))
        for b in range(len(bands)):
            inner = rings[b+1] if b + 1 < len(bands) else None
            for i in range(N):
                vs = (rings[b][i], rings[b][i+1], inner[i+1], inner[i]) if inner else (rings[b][i], rings[b][i+1], c)
                f = bm.faces.new(vs[::-1] if flip else vs); f.material_index = idx[bands[b][1]]
        if z == 0.0: bottom = rings[0]
        else: top = rings[0]
    for i in range(N):  # outer skin
        f = bm.faces.new((bottom[i], bottom[i+1], top[i+1], top[i])); f.material_index = idx['wm_dark']; f.smooth = True
    # straight cut face along y = 0
    prof = [-1.0, -0.955, -0.88, 0.0, 0.88, 0.955, 1.0]; mat_of = ['wm_dark', 'wm_rind', 'wm_flesh', 'wm_flesh', 'wm_rind', 'wm_dark']
    lo = [bm.verts.new((x*R, 0, 0)) for x in prof]; hi = [bm.verts.new((x*R, 0, T)) for x in prof]
    for i in range(len(prof) - 1):
        f = bm.faces.new((lo[i], lo[i+1], hi[i+1], hi[i])); f.material_index = idx[mat_of[i]]
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    new_obj("Slice", bm, [m[k] for k in mats])
    rr = random.Random(9)
    for k in range(9):  # seeds on the top face, in a ring
        a = math.pi*(0.12 + 0.76*k/8); r = R*rr.uniform(0.5, 0.68)
        sd = prim("uv_sphere", m['wm_seed'], segments=6, ring_count=4, radius=0.004)
        place(sd, (r*math.cos(a), r*math.sin(a), T + 0.0005), (0, 0, a), (1.0, 0.6, 0.25))


# ---------- melon ----------
def melon_body(m, c, yaw, R, ripe=True, seg=20, rings=12, seed=0):
    """Round cantaloupe on its side: tan netted skin with green ribs when ripe, smooth green when young."""
    rr = random.Random(seed); bm = bmesh.new(); vs = []; ribs = 10
    for k in range(rings + 1):
        ph = math.pi*k/rings; ring = []
        for i in range(seg):
            th = TAU*i/seg
            groove = 1 - 0.04*max(0, math.cos(ribs*th))**4 if ripe else 1
            bump = 1 + (rr.uniform(-0.008, 0.008) if ripe and 0 < k < rings else 0)
            r = R*math.sin(ph)*groove*bump
            ring.append(bm.verts.new((-R*1.08*math.cos(ph), r*math.cos(th), R*0.95*math.sin(ph)*math.sin(th)*groove*bump)))
        vs.append(ring)
    for k in range(rings):
        for i in range(seg):
            j = (i+1) % seg; f = bm.faces.new((vs[k][i], vs[k][j], vs[k+1][j], vs[k+1][i])); f.smooth = True
            if ripe:
                th = TAU*(i + 0.5)/seg
                f.material_index = 2 if math.cos(ribs*th) > 0.72 and 0 < k < rings - 1 else 0
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mats = [m['melon_skin'], m['melon_net'], m['melon_rib']] if ripe else [m['melon_young']]
    o = new_obj("Melon", bm, mats); o.location = c + Vector((0, 0, R*0.9)); o.rotation_euler = (0, 0, yaw)
    return o

def melon_stage01(m, rnd):  # sprout: oval seed leaves and a first round leaf
    tube("Stem", [Vector((0, 0, 0)), Vector((0.002, 0, 0.025)), Vector((0, 0, 0.04))], [0.003, 0.0027, 0.0024], m['melon_stem'], 5)
    for side in (0.3, 0.3 + math.pi):
        card(0.03, 0.018, m['seedleaf'], Vector((0, 0, 0.04)), side, 0.15, segs=3, curl=0.15, fold=0.2)
    vine_leaf(m, Vector((0, 0, 0.045)), 1.9, 0.55, 0.024, 'melon_leaf', depth=0.22, sharp=1.5)

ML = dict(depth=0.22, sharp=1.5, kind='melon')

def melon_stage02(m, rnd):  # short runners creeping
    for yaw in (0.4, 2.5, 4.5):
        runner(m, rnd, Vector((0, 0, 0)), yaw, 0.22, 0.07, 3, **ML)

def melon_stage03(m, rnd):  # runners spread, yellow flowers and small smooth green melons
    for k, yaw in enumerate((0.4, 2.0, 3.6, 5.1)):
        runner(m, rnd, Vector((0, 0, 0)), yaw, 0.36, 0.09, 6, flowers=(2, 4) if k % 2 == 0 else (3,),
               fruits={3: (0, 0.035)} if k in (1, 3) else None, **ML)

def melon_stage04(m, rnd):  # three netted ripe melons among the leaves
    for k, yaw in enumerate((0.3, 1.55, 2.8, 4.05, 5.3)):
        runner(m, rnd, Vector((0, 0, 0)), yaw, 0.42, 0.1, 7, flowers=(6,) if k % 2 else (),
               fruits={3: (0, 0.075)} if k in (0, 2, 4) else None, **ML)

def melon_harvest(m, rnd):  # whole ripe melon with a short stalk
    melon_body(m, Vector((0, 0, 0.005)), 0.0, 0.075, ripe=True, seg=32, rings=18, seed=3)
    tube("Stalk", [Vector((0.08, 0, 0.072)), Vector((0.092, 0.002, 0.078)), Vector((0.1, 0.006, 0.088))], [0.004, 0.0035, 0.003], m['melon_stem'], 5)
    bpy.context.view_layer.update()
    obs = [ob for ob in bpy.context.scene.objects if ob.type == 'MESH']
    zmin = min((ob.matrix_world @ v.co).z for ob in obs for v in ob.data.vertices)
    for ob in obs: ob.location.z -= zmin

def melon_slice(m, rnd):  # crescent wedge lying on its rind: orange flesh, seed hollow on top
    R, w, N, K = 0.075, 0.9, 6, 14  # radius, wedge angle, steps across, steps along
    ri, rr_ = 0.42, 0.9  # seed hollow and rind boundary, as fractions of R
    bm = bmesh.new(); mats = ['melon_skin', 'melon_rib', 'melon_flesh', 'melon_seedbed']; ix = {k: i for i, k in enumerate(mats)}
    def P(ph, th, r):  # long axis along X; wedge centred on -Z so it rests on its skin
        return Vector((-R*1.08*math.cos(ph), r*R*math.sin(ph)*math.sin(th), -r*R*math.sin(ph)*math.cos(th)))
    phs = [math.pi*k/K for k in range(K + 1)]; ths = [-w/2 + w*i/N for i in range(N + 1)]
    grid = lambda r: [[bm.verts.new(P(ph, th, r)) for th in ths] for ph in phs]
    outer, inner = grid(1.0), grid(ri)
    for k in range(K):
        for i in range(N):
            f = bm.faces.new((outer[k][i], outer[k+1][i], outer[k+1][i+1], outer[k][i+1])); f.smooth = True; f.material_index = ix['melon_skin']
            f = bm.faces.new((inner[k][i], inner[k][i+1], inner[k+1][i+1], inner[k+1][i])); f.smooth = True; f.material_index = ix['melon_seedbed']
    for i, th in ((0, ths[0]), (N, ths[-1])):  # the two cut faces: rind band, then flesh
        band = [[bm.verts.new(P(ph, th, rr_)) for ph in phs]]
        for k in range(K):
            for a_, b_, mat in ((outer[k][i], band[0][k], 'melon_rib'), (band[0][k], inner[k][i], 'melon_flesh')):
                a2 = outer[k+1][i] if a_ is outer[k][i] else band[0][k+1]
                b2 = band[0][k+1] if b_ is band[0][k] else inner[k+1][i]
                f = bm.faces.new((a_, b_, b2, a2)); f.material_index = ix[mat]
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = new_obj("Slice", bm, [m[k] for k in mats])
    rs = random.Random(4)
    for k in range(10):  # seeds in the hollow
        ph = math.pi*rs.uniform(0.25, 0.75); th = rs.uniform(-w*0.3, w*0.3)
        sd = prim("uv_sphere", m['melon_seed'], segments=6, ring_count=4, radius=0.004)
        place(sd, tuple(P(ph, th, ri*0.97)), (0, rs.uniform(0, 1), rs.uniform(0, TAU)), (1.0, 0.55, 0.25))
    bpy.context.view_layer.update()
    obs = [ob for ob in bpy.context.scene.objects if ob.type == 'MESH']
    zmin = min((ob.matrix_world @ v.co).z for ob in obs for v in ob.data.vertices)
    for ob in obs: ob.location.z -= zmin


# ---------- red cabbage ----------
RED = {'cab': 'rcab', 'cab_light': 'rcab_light', 'head_out': 'rhead_out', 'head_in': 'rhead_in', 'rib': 'rrib', 'seedleaf': 'rcab_seed'}

def recolor(fn, swap=RED):
    """Build with the cabbage functions, but with every cabbage material swapped for its red-cabbage one."""
    def build(m, rnd):
        m2 = dict(m)
        for a, b in swap.items(): m2[a] = m[b]
        return fn(m2, rnd)
    return build

def red_cabbage_half(m, rnd):  # head cut in half, cut face up: thin wavy white veins on purple
    r, S = 0.11, 40
    bm = bmesh.new(); mats = ['rhead_out', 'rhead_in', 'rcab_white']
    c = bm.verts.new((0, 0, 0)); rim = [bm.verts.new((r*math.cos(TAU*i/S), r*math.sin(TAU*i/S)*0.95, 0)) for i in range(S)]
    for i in range(S):  # flat purple cut face
        f = bm.faces.new((c, rim[i], rim[(i+1) % S])); f.material_index = 1
    dome = [rim]
    for k in range(1, 7):  # rounded back, below the cut face
        ph = math.pi/2*k/6
        dome.append([bm.verts.new((r*math.cos(ph)*math.cos(TAU*i/S), r*math.cos(ph)*math.sin(TAU*i/S)*0.95, -r*0.85*math.sin(ph))) for i in range(S)])
    for k in range(6):
        for i in range(S):
            j = (i+1) % S; f = bm.faces.new((dome[k][j], dome[k][i], dome[k+1][i], dome[k+1][j])); f.smooth = True; f.material_index = 0
    rr = random.Random(11)
    for k in range(9):  # nested leaf layers: wavy white arcs, each with a gap
        base = 0.17 + 0.088*k; w = 0.02 + 0.002*k; gap = rr.uniform(0, TAU); span = TAU*rr.uniform(0.7, 0.92); n = 36
        ph1, ph2 = rr.uniform(0, TAU), rr.uniform(0, TAU)
        rows = []
        for i in range(n + 1):
            th = gap + span*i/n
            rad = r*base*(1 + 0.08*math.sin(3*th + ph1) + 0.04*math.sin(7*th + ph2))
            a = Vector((math.cos(th), math.sin(th)*0.95, 0))
            rows.append((bm.verts.new(a*rad + Vector((0, 0, 0.0006))), bm.verts.new(a*(rad + r*w) + Vector((0, 0, 0.0006)))))
        for i in range(n):
            f = bm.faces.new((rows[i][0], rows[i][1], rows[i+1][1], rows[i+1][0])); f.material_index = 2
    core = [Vector((-0.012, -0.004, 0)), Vector((0.03, -0.01, 0)), Vector((0.03, 0.01, 0)), Vector((-0.012, 0.004, 0))]
    f = bm.faces.new([bm.verts.new(v + Vector((0, 0, 0.0008))) for v in core]); f.material_index = 2
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:  # cut face and veins must face up
        if f.material_index in (1, 2) and f.normal.z < 0: f.normal_flip()
    o = new_obj("Half", bm, [m[k] for k in mats]); o.location = (0, 0, r*0.85 - 0.004)


# ---------- lettuce (romaine) ----------
def lettuce_leaf(m, base, yaw, elev, L, mat='lettuce', wr=0.5, cup=0.35, curl=0.15, wave=0.06, rib=True, seed=0):
    cabbage_leaf(m, base, yaw, elev, L, L*wr, m[mat], cup=cup, curl=curl, wave=wave, rib=rib, seed=seed, rib_mat='lettuce_rib')

def romaine(m, rnd, outer, L0, L1, e0, e1, heart=0, H=0.0, open_=0.0):
    """Romaine head: open outer leaves around an upright heart of cupped leaves."""
    for i in range(outer):
        f = i/max(1, outer-1); yaw = i*2.4 + rnd.uniform(-.15, .15)
        lettuce_leaf(m, Vector((0, 0, 0.01)), yaw, e0 + (e1 - e0)*f, L0 + (L1 - L0)*f, wave=0.08, seed=i)
    for i in range(heart):  # upright heart: leaves stand around the centre, edges cupped inward
        yaw = i*TAU/heart*1.0 + rnd.uniform(-.2, .2) + (0.4 if i % 2 else 0)
        r = 0.012 + 0.006*(i % 2)
        pos = Vector((r*math.cos(yaw), r*math.sin(yaw), 0.006))
        lettuce_leaf(m, pos, yaw, 1.48 - open_ - 0.06*(i % 2), H*rnd.uniform(0.92, 1.05), 'lettuce_light' if i % 2 == 0 else 'lettuce',
                     wr=0.55, cup=0.65, curl=-0.08 + open_*0.3, wave=0.05, rib=i % 2 == 1, seed=i + 10)

def lettuce_stage01(m, rnd):  # sprout: two round seed leaves and two small true leaves
    tube("Stem", [Vector((0, 0, 0)), Vector((0, 0, 0.02))], [0.0025, 0.0022], m['lettuce_rib'], 5)
    for side in (0.3, 0.3 + math.pi):
        cabbage_leaf(m, Vector((0, 0, 0.02)), side, 0.25, 0.025, 0.02, m['seedleaf'], cup=0.15, curl=0.1, rib=False)
    for side in (0.3 + math.pi/2, 0.3 - math.pi/2):
        lettuce_leaf(m, Vector((0, 0, 0.02)), side, 0.8, 0.04, wr=0.6, rib=False, wave=0.03)

def lettuce_stage02(m, rnd):  # small open rosette
    romaine(m, rnd, 6, 0.07, 0.1, 1.0, 0.5)

def lettuce_stage03(m, rnd):  # loose open head, heart starting to stand up
    romaine(m, rnd, 7, 0.12, 0.16, 0.8, 0.35, heart=4, H=0.12, open_=0.25)

def lettuce_stage04(m, rnd):  # full tall romaine head, ready to cut
    romaine(m, rnd, 6, 0.17, 0.21, 0.75, 0.3, heart=7, H=0.24)

def lettuce_harvest(m, rnd):  # cut romaine head with a pale stump
    tube("Stump", [Vector((0, 0, 0)), Vector((0, 0, 0.015))], [0.014, 0.015], m['lettuce_rib'], 8)
    for i in range(3):
        yaw = i*2.1 + 0.3
        lettuce_leaf(m, Vector((0.01*math.cos(yaw), 0.01*math.sin(yaw), 0.012)), yaw, 1.15, 0.2, wave=0.08, seed=i)
    for i in range(7):
        yaw = i*TAU/7 + (0.4 if i % 2 else 0); r = 0.01 + 0.005*(i % 2)
        lettuce_leaf(m, Vector((r*math.cos(yaw), r*math.sin(yaw), 0.012)), yaw, 1.48 - 0.06*(i % 2), 0.24, 'lettuce_light' if i % 2 == 0 else 'lettuce',
                     wr=0.55, cup=0.65, curl=-0.08, wave=0.05, rib=i % 2 == 1, seed=i + 10)


# ---------- spring onion ----------
def scallion(m, base, yaw, H, r, shank, nleaves=3, lean=0.06, rnd=None, sides=4):
    """One spring onion: straight white shank, then a few hollow green tubes fanning slightly."""
    top = base + Vector((0, 0, H*shank))
    mid = base + Vector((0, 0, H*shank*0.6))
    tube("Shank", [base, mid], [r*1.18, r*1.08], m['scallion_white'], 6)
    tube("Neck", [mid, top], [r*1.08, r], m['scallion_pale'], 6)
    for k in range(nleaves):
        a = yaw + k*TAU/nleaves + (rnd.uniform(-.3, .3) if rnd else 0)
        h = H*(1 - shank)*(1 - 0.15*k)
        d = Vector((math.cos(a), math.sin(a), 0))
        pts = [top + d*lean*h*(i/5)**1.8 + Vector((0, 0, h*i/5*(1 - 0.12*(i/5)**2))) for i in range(6)]
        tube("Leaf", pts, [r*0.85, r*0.8, r*0.72, r*0.6, r*0.4, r*0.12], m['scallion'], sides)

def scallion_clump(m, rnd, n, H, r, shank, nleaves=3, spread=0.012):
    for i in range(n):
        a = i*TAU/n + rnd.uniform(-.3, .3)
        b = Vector((spread*math.cos(a), spread*math.sin(a), 0)) if n > 1 else Vector((0, 0, 0))
        scallion(m, b, a + rnd.uniform(0, TAU), H*rnd.uniform(0.9, 1.05), r, shank, nleaves, lean=0.22, rnd=rnd)

def springonion_stage01(m, rnd):  # thin hooked shoots
    for i in range(2):
        a = i*math.pi + 0.4; b = Vector((0.008*math.cos(a), 0.008*math.sin(a), 0))
        pts = [b, b + Vector((0, 0, 0.03)), b + Vector((0.004*math.cos(a), 0.004*math.sin(a), 0.05)), b + Vector((0.012*math.cos(a), 0.012*math.sin(a), 0.055))]
        tube("Shoot", pts, [0.0018, 0.0016, 0.0013, 0.0005], m['scallion'], 4)

def springonion_stage02(m, rnd):  # thin green tubes
    scallion_clump(m, rnd, 2, 0.13, 0.0028, 0.12, nleaves=2)

def springonion_stage03(m, rnd):  # taller tubes, white shanks showing
    scallion_clump(m, rnd, 3, 0.25, 0.0042, 0.14, nleaves=3)

def springonion_stage04(m, rnd):  # tall dense clump ready to pull: long white shanks, dark green tops
    scallion_clump(m, rnd, 4, 0.38, 0.0058, 0.2, nleaves=3, spread=0.018)

def springonion_harvest(m, rnd):  # bunch of six pulled spring onions tied with twine, lying flat
    before = set(bpy.context.scene.objects)
    for i in range(6):
        a = i*TAU/6; b = Vector((0.009*math.cos(a), 0.009*math.sin(a), 0))
        scallion(m, b, a, 0.3*rnd.uniform(0.92, 1.05), 0.0058, 0.25, 3, lean=0.08, rnd=rnd, sides=6)
        for k in range(5):  # little root tuft
            ra = k*TAU/5 + i
            tube("Root", [b, b + Vector((0.005*math.cos(ra), 0.005*math.sin(ra), -0.012))], [0.0008, 0.0004], m['onion_root'], 3)
    tw = prim("torus", m['twine'], major_radius=0.017, minor_radius=0.0022, major_segments=14, minor_segments=4); place(tw, (0, 0, 0.06))
    R = Matrix.Translation((-0.12, 0, 0.022)) @ Matrix.Rotation(math.pi/2, 4, 'Y')
    for o in bpy.context.scene.objects:
        if o not in before: o.matrix_world = R @ o.matrix_world


# ---------- radish ----------
def radish_root(m, c, r, hi=False):
    """Round scarlet radish with a white tip and a thin white tail; c is the centre of the ball."""
    s = prim("uv_sphere", m['radish'], radius=r, segments=14 if hi else 10, ring_count=9 if hi else 7); place(s, tuple(c), scale=(1, 1, 0.92))
    tip = prim("uv_sphere", m['radish_white'], radius=r*0.55, segments=10 if hi else 8, ring_count=5 if hi else 4)
    place(tip, tuple(c + Vector((0, 0, -r*0.6))), scale=(1, 1, 0.8))
    tail = [c + Vector((0, 0, -r*0.95)), c + Vector((0.002, 0, -r*1.8)), c + Vector((0.004, 0.002, -r*2.8))]
    tube("Tail", tail, [r*0.18, r*0.07, r*0.02], m['radish_white'], 5 if hi else 4)

def radish_leaf(m, crown, yaw, elev, L, seed=0, nl=4, nw=2):
    """Rough lobed radish leaf: green stalk, two small side lobes, a big rounded end lobe."""
    d = Vector((math.cos(elev)*math.cos(yaw), math.cos(elev)*math.sin(yaw), math.sin(elev)))
    P = lambda t: crown + d*L*t + Vector((0, 0, -0.25*L*t*t))
    tube("Stalk", [P(0), P(0.25), P(0.5)], [0.0022*L/0.1 + 0.0006, 0.0018*L/0.1 + 0.0005, 0.0014*L/0.1 + 0.0004], m['radish_stem'], 4)
    tang = (P(0.5) - P(0.4)).normalized(); e = math.asin(max(-1, min(1, tang.z)))
    for side in (-1, 1):
        card(L*0.16, L*0.12, m['radish_leaf'], P(0.32), yaw + side*1.2, e, segs=2, curl=0.1, fold=0.2)
    cabbage_leaf(m, P(0.45), yaw, e - 0.1, L*0.6, L*0.42, m['radish_leaf'], cup=0.2, curl=0.25, wave=0.1, rib=False, seed=seed, nl=nl, nw=nw)

def radish_rosette(m, rnd, crown, n, L0, L1, e0, e1):
    for i in range(n):
        f = i/max(1, n-1)
        radish_leaf(m, crown, i*2.4 + rnd.uniform(-.2, .2), e0 + (e1-e0)*f, L0 + (L1-L0)*f, seed=i)

def radish_stage01(m, rnd):  # sprout: two heart-shaped seed leaves
    tube("Stem", [Vector((0, 0, 0)), Vector((0.001, 0, 0.018)), Vector((0, 0, 0.03))], [0.0018, 0.0016, 0.0015], m['radish_stem'], 4)
    for side in (0.4, 0.4 + math.pi):
        for lobe in (-0.35, 0.35):  # two rounded halves make the heart
            cabbage_leaf(m, Vector((0, 0, 0.03)), side + lobe, 0.25, 0.018, 0.016, m['seedleaf'], cup=0.15, curl=0.1, rib=False, nl=3, nw=1)

def radish_stage02(m, rnd):  # small rosette, root still hidden
    radish_rosette(m, rnd, Vector((0, 0, 0.005)), 4, 0.05, 0.065, 1.1, 0.7)

def radish_stage03(m, rnd):  # bigger rosette, red shoulder just showing
    radish_root(m, Vector((0, 0, -0.002)), 0.011)
    radish_rosette(m, rnd, Vector((0, 0, 0.009)), 6, 0.075, 0.095, 1.1, 0.6)

def radish_stage04(m, rnd):  # round scarlet radish half out of the soil, ready to pull
    radish_root(m, Vector((0, 0, 0.012)), 0.02)
    radish_rosette(m, rnd, Vector((0, 0, 0.03)), 7, 0.09, 0.12, 1.15, 0.55)

def radish_harvest(m, rnd):  # bunch of five radishes with their leaves, tied with twine, lying flat
    before = set(bpy.context.scene.objects)
    for i in range(5):
        a = i*TAU/5 + 0.3; off = Vector((0.016*math.cos(a), 0.016*math.sin(a), 0))
        radish_root(m, off + Vector((0, 0, -0.012)), 0.017, hi=True)
        top = off + Vector((0, 0, 0.004))
        fan = Vector((0.03*math.cos(a), 0.03*math.sin(a), 0.085))
        tube("Stalks", [top, Vector((0.006*math.cos(a), 0.006*math.sin(a), 0.05)), fan], [0.004, 0.0035, 0.003], m['radish_stem'], 5)
        for k in range(3):
            radish_leaf(m, fan, a + (k - 1)*0.6, 1.0 + 0.15*(k % 2), 0.11, seed=i*3 + k, nl=5, nw=2)
    tw = prim("torus", m['twine'], major_radius=0.008, minor_radius=0.0022, major_segments=12, minor_segments=4); place(tw, (0, 0, 0.05))
    R = Matrix.Translation((-0.06, 0, 0.03)) @ Matrix.Rotation(math.pi/2, 4, 'Y')
    for o in bpy.context.scene.objects:
        if o not in before: o.matrix_world = R @ o.matrix_world
    bpy.context.view_layer.update()
    obs = [ob for ob in bpy.context.scene.objects if ob.type == 'MESH']
    zmin = min((ob.matrix_world @ v.co).z for ob in obs for v in ob.data.vertices)
    for ob in obs: ob.location.z -= zmin


# ---------- sweet potato ----------
SP = dict(depth=0.12, sharp=6.0, tip=0.35, leaf_mat='sp_leaf', stem_mat='sp_stem', tendrils=False)

def sp_tuber(m, c, yaw, L, R, seed=0, hi=False, dip=0.0):
    """Spindle-shaped sweet potato lying along yaw, centre c, slightly lumpy, with thin root tails."""
    d = Vector((math.cos(yaw), math.sin(yaw), -dip)).normalized()
    start = c - d*L*0.5
    prof = lambda t: max(0.12, math.sin(math.pi*min(1, max(0, t)))**0.6)
    rr = random.Random(seed)
    o = pepper_body(m, start, d, L, R, 'sweet_potato', prof, wrinkle=0.06, bend=rr.uniform(-.12, .12), seed=seed,
                    seg=16 if hi else 8, rings=14 if hi else 6)
    for end, sgn in ((start, -1), (start + d*L, 1)):
        tube("Tail", [end, end + d*sgn*R*0.45 + Vector((0, 0, -R*0.35))], [R*0.1, R*0.03], m['sweet_potato'], 4)
    return o

def sweetpotato_stage01(m, rnd):  # rooted slip: short stem with a few heart-shaped leaves
    pts = [Vector((0, 0, 0)), Vector((0.004, 0, 0.03)), Vector((0.002, 0.003, 0.06))]
    tube("Slip", pts, [0.003, 0.0028, 0.0025], m['sp_stem'], 5)
    for k, (z, yaw) in enumerate(((0.025, 0.4), (0.042, 2.6), (0.06, 4.7))):
        p = Vector((0.003, 0.001, z))
        vine_leaf(m, p + Vector((0.01*math.cos(yaw), 0.01*math.sin(yaw), 0.005)), yaw, 0.5, 0.022 + 0.004*k, 'sp_leaf', depth=0.12, sharp=6.0, tip=0.35)

def sweetpotato_stage02(m, rnd):  # short trailing runners
    for yaw in (0.3, 2.4, 4.4):
        runner(m, rnd, Vector((0, 0, 0)), yaw, 0.2, 0.05, 3, **SP)

def sweetpotato_stage03(m, rnd):  # vines spreading over the bed
    for yaw in (0.2, 1.45, 2.7, 3.95, 5.2):
        runner(m, rnd, Vector((0, 0, 0)), yaw, 0.38, 0.065, 6, **SP)

def sweetpotato_stage04(m, rnd):  # dense vine, some leaves yellowing, tubers cracking out of the soil
    for k, yaw in enumerate((0.1, 1.15, 2.2, 3.25, 4.3, 5.35)):
        kw = dict(SP); kw['leaf_mat'] = ('sp_leaf', 'sp_leaf', 'potato_leaf_y') if k % 2 else ('sp_leaf',)
        runner(m, rnd, Vector((0, 0, 0)), yaw, 0.44, 0.07, 7, **kw)
    for i, (a, r_) in enumerate(((0.65, 0.22), (2.75, 0.2), (3.8, 0.24), (5.85, 0.21))):  # in the gaps between runners
        c = Vector((r_*math.cos(a), r_*math.sin(a), -0.002))
        sp_tuber(m, c, a + 1.3, 0.14, 0.03, seed=i, dip=0.05)

def sweetpotato_harvest(m, rnd):  # one sweet potato lying on its side
    sp_tuber(m, Vector((0, 0, 0)), 0.0, 0.17, 0.032, seed=7, hi=True)
    bpy.context.view_layer.update()
    obs = [ob for ob in bpy.context.scene.objects if ob.type == 'MESH']
    zmin = min((ob.matrix_world @ v.co).z for ob in obs for v in ob.data.vertices)
    for ob in obs: ob.location.z -= zmin


# ---------- pumpkin ----------
def pumpkin_body(m, c, R, ripe=True, seed=0, yaw=0.0, seg=24, rings=10, ribs=10):
    """Ribbed pumpkin sitting on the ground at c, with a woody curling stalk on top."""
    rr = random.Random(seed); bm = bmesh.new(); vs = []
    sq = 0.72 if ripe else 0.85
    for k in range(rings + 1):
        ph = math.pi*k/rings; ring = []
        for i in range(seg):
            th = TAU*i/seg
            groove = 1 - 0.14*abs(math.sin(ribs*th/2))**0.6 if ripe else 1 - 0.03*abs(math.sin(ribs*th/2))
            dimple = 1 - 0.35*max(0.0, math.cos(ph))**6  # sunken top and bottom
            r = R*math.sin(ph)*groove
            ring.append(bm.verts.new((r*math.cos(th), r*math.sin(th), R*sq*math.cos(ph)*dimple)))
        vs.append(ring)
    for k in range(rings):
        for i in range(seg):
            j = (i+1) % seg; f = bm.faces.new((vs[k][i], vs[k][j], vs[k+1][j], vs[k+1][i])); f.smooth = True
            if not ripe: f.material_index = 1 if (i*ribs//seg) % 2 and abs(math.sin(ribs*TAU*(i + 0.5)/seg/2)) < 0.5 else 0
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = new_obj("Pumpkin", bm, [m['pumpkin']] if ripe else [m['pumpkin_young'], m['pumpkin_young_stripe']])
    z0 = R*sq*(1 - 0.35)  # bottom is dimpled
    o.location = c + Vector((0, 0, R*sq*0.78)); o.rotation_euler = (0, 0, yaw)
    top = c + Vector((0, 0, R*sq*0.78 + R*sq*0.62))
    d = Vector((math.cos(yaw), math.sin(yaw), 0))
    sr = R*0.1 + 0.002
    tube("Stalk", [top - Vector((0, 0, R*0.05)), top + Vector((0, 0, R*0.18)), top + d*R*0.12 + Vector((0, 0, R*0.3))],
         [sr*1.25, sr, sr*0.85], m['pumpkin_stem'], 6 if R < 0.1 else 8)
    return o

PK = dict(depth=0.3, sharp=1.2, kind='pumpkin', leaf_mat='pumpkin_leaf')

def pk(fn):  # pumpkin flowers are orange-yellow
    def build(m, rnd):
        m2 = dict(m); m2['flower'] = m['pumpkin_flower']; return fn(m2, rnd)
    return build

def pumpkin_stage01(m, rnd):  # sprout: big oval seed leaves and a first lobed leaf
    tube("Stem", [Vector((0, 0, 0)), Vector((0.002, 0, 0.03)), Vector((0, 0, 0.05))], [0.0045, 0.004, 0.0036], m['melon_stem'], 5)
    for side in (0.3, 0.3 + math.pi):
        card(0.045, 0.028, m['seedleaf'], Vector((0, 0, 0.05)), side, 0.15, segs=3, curl=0.15, fold=0.2)
    vine_leaf(m, Vector((0, 0, 0.055)), 1.9, 0.55, 0.032, 'pumpkin_leaf', depth=0.3, sharp=1.2)

def pumpkin_stage02(m, rnd):  # short runners with big leaves
    for yaw in (0.4, 2.5, 4.5):
        runner(m, rnd, Vector((0, 0, 0)), yaw, 0.24, 0.11, 3, **PK)

def pumpkin_stage03(m, rnd):  # runners spread, big orange-yellow flowers, small green pumpkins
    for k, yaw in enumerate((0.4, 2.0, 3.6, 5.1)):
        runner(m, rnd, Vector((0, 0, 0)), yaw, 0.38, 0.15, 4, flowers=(2, 4) if k % 2 == 0 else (1,),
               fruits={4: (0, 0.065)} if k in (1, 3) else None, **PK)

def pumpkin_stage04(m, rnd):  # two big orange pumpkins among the leaves
    for k, yaw in enumerate((0.3, 1.55, 2.8, 4.05, 5.3)):
        kw = dict(PK)
        if k == 2: kw['leaf_mat'] = ('pumpkin_leaf', 'potato_leaf_y')
        runner(m, rnd, Vector((0, 0, 0)), yaw, 0.44, 0.17, 5, flowers=(4,) if k % 2 else (),
               fruits={3: (0, 0.14)} if k in (0, 3) else None, **kw)

def pumpkin_harvest(m, rnd):  # one ripe pumpkin with its stalk
    pumpkin_body(m, Vector((0, 0, 0)), 0.15, ripe=True, seed=2, yaw=0.6, seg=40, rings=16)
    bpy.context.view_layer.update()
    obs = [ob for ob in bpy.context.scene.objects if ob.type == 'MESH']
    zmin = min((ob.matrix_world @ v.co).z for ob in obs for v in ob.data.vertices)
    for ob in obs: ob.location.z -= zmin


# ---------- beans (pole beans twining up the stake) ----------
SX = 0.07  # stake axis x

def bean_helix(H, turns, rnd, r=0.022, start=0.1):
    """Stem from the plant base to the stake, then twining anticlockwise up it."""
    pts = [Vector((0, 0, 0)), Vector((0.02, 0.004, start*0.5))]
    n = max(4, int(turns*8))
    for i in range(n + 1):
        t = i/n; a = math.pi + t*turns*TAU
        pts.append(Vector((SX + r*math.cos(a), r*math.sin(a), start + (H - start)*t + rnd.uniform(-.005, .005))))
    return pts

def trifoliate(m, node, yaw, L, rnd, mat='bean_leaf', pet=None):
    """Bean leaf: three pointed-oval leaflets on a petiole, terminal one on a short stalk."""
    pet = pet or L*0.8
    d = Vector((math.cos(yaw), math.sin(yaw), 0.45)).normalized()
    j = node + d*pet; e = j + Vector((math.cos(yaw), math.sin(yaw), -0.1))*L*0.22
    tube("Petiole", [node, node + d*pet*0.5 + Vector((0, 0, 0.006)), j, e], [0.0024, 0.002, 0.0018, 0.0012], m['bean_stem'], 3)
    card(L, L*0.78, m[mat], e, yaw + rnd.uniform(-.2, .2), -0.15 + rnd.uniform(-.1, .1), roll=rnd.uniform(-.2, .2), segs=4, curl=0.2, fold=0.3)
    for side in (-1, 1):
        card(L*0.85, L*0.7, m[mat], j, yaw + side*1.25 + rnd.uniform(-.15, .15), -0.3 + rnd.uniform(-.1, .1), roll=side*0.3, segs=4, curl=0.2, fold=0.3)

def bean_flowers(m, node, yaw, rnd, n=5):
    """Short raceme of small pea-type flowers: lilac banner petal over a white keel."""
    out = Vector((math.cos(yaw), math.sin(yaw), 0))
    tip = node + out*0.08 + Vector((0, 0, 0.03))
    tube("Raceme", [node, node + out*0.04 + Vector((0, 0, 0.022)), tip], [0.0016, 0.0014, 0.0011], m['bean_stem'], 3)
    for i in range(n):
        t = 0.4 + 0.6*i/max(1, n - 1)
        c = node.lerp(tip, t) + Vector((0, 0, -0.006)); a = yaw + (1 if i % 2 else -1)*rnd.uniform(0.7, 1.2)
        card(0.026, 0.026, m['bean_flower'], c, a, 1.1, segs=2, curl=-0.3, fold=0.0)
        card(0.022, 0.014, m['bean_flower_w'], c, a, -0.35, segs=2, curl=0.2, fold=0.4)

def bean_pods(m, node, yaw, rnd, n, L, R, mat='bean_pod'):
    """Cluster of slim pods hanging from a short stalk."""
    out = Vector((math.cos(yaw), math.sin(yaw), 0))
    c = node + out*0.085 - Vector((0, 0, 0.012))
    tube("Pedicel", [node, node + out*0.05 + Vector((0, 0, 0.006)), c], [0.002, 0.0018, 0.0015], m['bean_stem'], 3)
    for i in range(n):
        a = yaw + (i - (n - 1)/2)*0.6
        d = Vector((math.cos(a), math.sin(a), 0))*0.3 + Vector((0, 0, -1))
        cuc_body(m, c, d, L*rnd.uniform(0.85, 1.05), R, mat, seed=i + int(node.z*100), seg=6, rings=7)

def bean_vine(m, rnd, H, turns, nodes, L, flowers=(), pods=None, young=(), extra=True):
    pts = bean_helix(H, turns, rnd)
    tube("Vine", pts, [0.0045 - 0.0025*i/len(pts) for i in range(len(pts))], m['bean_stem'], 4)
    k0 = 3  # first node on the stake
    for i in range(nodes):
        k = k0 + int(i*(len(pts) - k0 - 2)/max(1, nodes - 1)); q = pts[k]
        yaw = math.atan2(q.y, q.x - SX) + rnd.uniform(-.4, .4)
        if abs(math.atan2(math.sin(yaw), math.cos(yaw))) < 0.7: yaw += 1.4*(1 if i % 2 else -1)
        trifoliate(m, q, yaw, L*(1 - 0.35*i/nodes)*rnd.uniform(0.9, 1.1), rnd, mat=young[i % len(young)] if young else 'bean_leaf')
        if extra and i < nodes - 1:  # leaf from a side shoot for a fuller vine
            trifoliate(m, q + Vector((0, 0, 0.02)), yaw + 2.5*(1 if i % 2 else -1), L*0.8*(1 - 0.35*i/nodes), rnd)
        radial = math.atan2(q.y, q.x - SX)
        side = radial + (0.9 if i % 2 else -0.9)
        if i in flowers: bean_flowers(m, q, side, rnd)
        if pods and i in pods: bean_pods(m, q, side, rnd, *pods[i])
    tip = pts[-1]  # curling searching tip above the stake
    tendril(m, tip, 2.5, rnd, 0.05)
    return pts

def beans_stage01(m, rnd):  # sprout: two fleshy seed halves and the first pair of heart-shaped leaves
    pts = [Vector((0, 0, 0)), Vector((0.003, 0, 0.04)), Vector((0.0, 0.002, 0.075))]
    tube("Stem", pts, [0.0042, 0.0038, 0.003], m['bean_stem'], 5)
    for side in (0.2, 0.2 + math.pi):
        s = prim("uv_sphere", m['bean_seed'], radius=0.011, segments=8, ring_count=5)
        place(s, tuple(pts[1] + Vector((0.009*math.cos(side), 0.009*math.sin(side), 0))), (0, 0, side), (1.0, 0.6, 0.45))
    for side in (1.8, 1.8 + math.pi):
        card(0.05, 0.046, m['bean_leaf'], pts[-1], side, 0.25, segs=3, curl=0.15, fold=0.3)

def beans_stage02(m, rnd):  # young vine reaching the stake and making its first turns
    bean_vine(m, rnd, 0.42, 1.6, 5, 0.1, young=('bean_leaf', 'seedleaf'), extra=False)

def beans_stage03(m, rnd):  # up the stake, lilac and white flowers
    bean_vine(m, rnd, 0.95, 3.6, 10, 0.12, flowers=(2, 4, 5, 7, 8))

def beans_stage04(m, rnd):  # full vine hung with green pods (pick again after harvest)
    bean_vine(m, rnd, 1.1, 4.2, 11, 0.125, flowers=(9,),
              pods={1: (3, 0.17, 0.0078), 3: (3, 0.18, 0.008), 4: (2, 0.16, 0.0075), 6: (3, 0.17, 0.008), 7: (2, 0.15, 0.0075), 8: (3, 0.14, 0.007)})

def beans_harvest(m, rnd):  # handful of three pods lying flat, slightly fanned
    for i, a in enumerate((-0.18, 0.0, 0.16)):
        d = Vector((math.cos(a), math.sin(a), 0))
        top = Vector((0, 0.004*i, 0.006*i))
        cuc_body(m, top, d, (0.15, 0.16, 0.14)[i], 0.0058, 'bean_pod', seed=i + 3, seg=8, rings=12)
        tube("Stalk", [top + d*0.004, top - d*0.012 + Vector((0, 0, 0.002))], [0.0018, 0.0014], m['bean_stem'], 4)
    bpy.context.view_layer.update()
    obs = [ob for ob in bpy.context.scene.objects if ob.type == 'MESH']
    zmin = min((ob.matrix_world @ v.co).z for ob in obs for v in ob.data.vertices)
    for ob in obs: ob.location.z -= zmin


# ---------- corn ----------
def corn_cob(m, c, d, L, R, seg=12, rings=10):
    """Ear of corn along d from c: rows of raised kernels, blunt base, rounded tip."""
    bm = bmesh.new(); vs = []
    for k in range(rings + 1):
        t = k/rings; r = R*(1 - 0.38*t**2.5)*(0.85 + 0.15*math.sin(math.pi*min(1, t*4)/2))
        vs.append([bm.verts.new((r*math.cos(TAU*i/seg), r*math.sin(TAU*i/seg), L*t)) for i in range(seg)])
    body = []
    for k in range(rings):
        for i in range(seg):
            j = (i+1) % seg; f = bm.faces.new((vs[k][i], vs[k][j], vs[k+1][j], vs[k+1][i])); f.smooth = True; body.append(f)
    for ring, z in ((vs[0], -R*0.15), (vs[-1], L + R*0.5)):
        cc = bm.verts.new((0, 0, z))
        for i in range(seg): bm.faces.new((ring[i], ring[(i+1) % seg], cc)).material_index = 1 if z < 0 else 0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    res = bmesh.ops.inset_individual(bm, faces=body, thickness=R*0.07, depth=R*0.09)
    for f in res['faces']: f.material_index = 1; f.smooth = False
    o = new_obj("Cob", bm, [m['corn_kernel'], m['corn_kernel_gap']])
    o.matrix_world = Matrix.Translation(c) @ d.normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()
    return o

def corn_ear(m, node, yaw, L, R, ripe=False, rnd=None):
    """Ear in its husk on the stalk: leaning out, husk tips and a tuft of silk at the top."""
    d = Vector((math.cos(yaw)*0.45, math.sin(yaw)*0.45, 1)).normalized()
    base = node + Vector((math.cos(yaw), math.sin(yaw), 0))*R*0.6
    tube("Shank", [node, base], [R*0.35, R*0.4], m['corn_stalk'], 5)
    pts = [base + d*L*t for t in (0, 0.08, 0.35, 0.7, 0.92, 1.0)]
    tube("Husk", pts, [R*0.55, R*0.95, R, R*0.85, R*0.45, R*0.12], m['corn_husk_ripe' if ripe else 'corn_husk'], 7)
    tip = pts[-1]
    for k in range(3):  # loose husk tips
        card(L*0.22, R*0.9, m['corn_husk_ripe' if ripe else 'corn_husk'], pts[-2], yaw + TAU*k/3, 1.2, segs=2, curl=0.3, fold=0.2)
    silk = 'corn_silk_dry' if ripe else 'corn_silk'
    for k in range(6):
        a = TAU*k/6 + 0.3; out = Vector((math.cos(a), math.sin(a), 0))
        hang = -0.03 if ripe else 0.0
        tube("Silk", [tip, tip + d*0.02 + out*0.012, tip + d*0.03 + out*0.03 + Vector((0, 0, hang - 0.012))], [0.0016, 0.0012, 0.0006], m[silk], 3)

def corn_tassel(m, top, rnd, dry=False):
    mat = m['corn_tassel_dry' if dry else 'corn_tassel']
    tube("TasselSpike", [top, top + Vector((0.004, 0, 0.12)), top + Vector((0.01, 0.004, 0.2))], [0.0035, 0.0028, 0.0012], mat, 4)
    for k in range(6):
        a = TAU*k/6 + rnd.uniform(-.3, .3); out = Vector((math.cos(a), math.sin(a), 0)); b = top + Vector((0, 0, 0.02 + 0.012*k))
        tube("TasselBranch", [b, b + out*0.06 + Vector((0, 0, 0.04)), b + out*0.11 + Vector((0, 0, 0.02)), b + out*0.14 + Vector((0, 0, -0.025))],
             [0.0025, 0.0022, 0.0018, 0.001], mat, 3)

def corn_plant(m, rnd, H, n, L0, L1, W, r0, tassel=None, ears=(), mats=None):
    """Stalk with two-ranked arching strap leaves; optional tassel and ears (z fraction, L, R, ripe)."""
    nodes = [Vector((0.004*math.sin(i*1.3), 0.004*math.cos(i*0.9), H*(i/n)**1.15)) for i in range(n + 1)]
    tube("Stalk", nodes, [r0*(1 - 0.55*i/n) for i in range(n + 1)], m['corn_stalk'], 6)
    a0 = rnd.uniform(0, TAU)
    for i in range(n):
        f = i/max(1, n - 1); yaw = a0 + (i % 2)*math.pi + 0.3*i + rnd.uniform(-.2, .2)
        L = L0 + (L1 - L0)*math.sin(math.pi*(0.25 + 0.6*f)); mat = mats[i] if mats and i < len(mats) else 'corn_leaf'
        b = nodes[i] + Vector((math.cos(yaw), math.sin(yaw), 0))*r0*0.8 + Vector((0, 0, 0.01))
        strap(m, b, yaw, L, W*(1 - 0.3*f), 1.15 - 0.15*f, mat, droop=0.42 + 0.15*(1 - f), n=7)
    if tassel is not None: corn_tassel(m, nodes[-1], rnd, dry=tassel)
    for z, L, R, ripe in ears:
        k = int(z*n); corn_ear(m, nodes[k] + Vector((0, 0, 0.02)), a0 + (k % 2)*math.pi + 0.3*k + 1.7, L, R, ripe, rnd)

def corn_stage01(m, rnd):  # sprout: rolled spike and two narrow first leaves
    tube("Spike", [Vector((0, 0, 0)), Vector((0, 0, 0.1)), Vector((0.004, 0, 0.16))], [0.005, 0.0035, 0.001], m['corn_leaf'], 4)
    for yaw, L in ((0.3, 0.14), (0.3 + math.pi, 0.12), (1.9, 0.1)):
        strap(m, Vector((0, 0, 0.02)), yaw, L, 0.024, 1.2, 'seedleaf', droop=0.4, n=4)

def corn_stage02(m, rnd):  # knee-high leafy plant, stalk still short
    corn_plant(m, rnd, 0.18, 6, 0.3, 0.42, 0.05, 0.011)

def corn_stage03(m, rnd):  # tall stalk, pale tassel on top, young ear with blond silks
    corn_plant(m, rnd, 1.45, 10, 0.42, 0.62, 0.065, 0.016, tassel=False, ears=((0.5, 0.17, 0.022, False),))

def corn_stage04(m, rnd):  # dried tassel, plump ears with brown silks, lower leaves yellowing
    corn_plant(m, rnd, 1.55, 10, 0.42, 0.64, 0.066, 0.017, tassel=True, ears=((0.45, 0.22, 0.03, True), (0.62, 0.18, 0.026, True)),
               mats=('potato_leaf_dry', 'potato_leaf_y', 'potato_leaf_y'))

def corn_harvest(m, rnd):  # ear with its husk peeled back, lying on its side
    d = Vector((1, 0, 0)); c = Vector((0, 0, 0))
    corn_cob(m, c, d, 0.18, 0.025, seg=14, rings=9)
    tube("Stalk", [c + Vector((0.004, 0, 0)), c - Vector((0.025, 0, 0)), c - Vector((0.04, 0, -0.003))], [0.011, 0.009, 0.008], m['corn_husk_pale'], 6)
    for yaw, L, rise, off in ((math.pi - 0.45, 0.15, 0.05, Vector((0.012, 0.02, -0.012))), (math.pi + 0.45, 0.16, 0.05, Vector((0.012, -0.02, -0.012))),
                              (math.pi + 0.1, 0.14, 0.35, Vector((0.012, 0.0, 0.02)))):  # husk leaves peeled back past the base
        strap(m, c + off, yaw, L, 0.06, rise, 'corn_husk_ripe', droop=0.25, n=5)
    bpy.context.view_layer.update()
    obs = [ob for ob in bpy.context.scene.objects if ob.type == 'MESH']
    zmin = min((ob.matrix_world @ v.co).z for ob in obs for v in ob.data.vertices)
    for ob in obs: ob.location.z -= zmin


# ---------- mushrooms (grow on and around an oak log on the soil plot) ----------
LOG_R, LOG_Z, LOG_L, LOG_Y = 0.11, 0.075, 0.86, 0.24

def mushroom_log(m, rnd):  # shared support: mossy oak log lying along X; pivot at plot-top level like the stake
    bm = bmesh.new(); seg = 12; rings = []
    for k in range(5):
        x = -LOG_L/2 + LOG_L*k/4
        rings.append([bm.verts.new((x, LOG_Y + LOG_R*(1 + rnd.uniform(-.06, .06))*math.cos(TAU*i/seg), LOG_Z + LOG_R*(1 + rnd.uniform(-.06, .06))*math.sin(TAU*i/seg))) for i in range(seg)])
    for k in range(4):
        for i in range(seg):
            j = (i+1) % seg; f = bm.faces.new((rings[k][i], rings[k][j], rings[k+1][j], rings[k+1][i])); f.smooth = False
    for ring, x in ((rings[0], -LOG_L/2), (rings[-1], LOG_L/2)):  # cut ends with a lighter inset face
        f = bm.faces.new(ring if x > 0 else ring[::-1])
        r = bmesh.ops.inset_individual(bm, faces=[f], thickness=0.012, depth=-0.006)
        f.material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    new_obj("Log", bm, [m['log_bark'], m['log_cut']])
    for x, a, sx in ((-0.22, 1.75, 0.09), (0.12, 1.35, 0.12), (0.3, 1.9, 0.07)):  # moss patches on top
        mo = prim("ico_sphere", m['moss'], subdivisions=1, radius=1.0)
        place(mo, (x, LOG_Y + LOG_R*0.92*math.cos(a), LOG_Z + LOG_R*0.92*math.sin(a)), (a - math.pi/2, 0, 0), (sx, sx*0.6, 0.025)); jitter(mo, 0.004, int(x*100))
    tube("Branch", [Vector((0.05, LOG_Y + 0.06, LOG_Z + 0.08)), Vector((0.08, LOG_Y + 0.13, LOG_Z + 0.13))], [0.022, 0.018], m['log_bark'], 6)

def shroom_lathe(name, prof, mats, idx, seg, M4, wob=None):
    bm = bmesh.new(); rings = []
    for k, (r, z) in enumerate(prof):
        rings.append([bm.verts.new((r*(wob(k, TAU*i/seg) if wob else 1)*math.cos(TAU*i/seg), r*(wob(k, TAU*i/seg) if wob else 1)*math.sin(TAU*i/seg), z)) for i in range(seg)])
    for k in range(len(prof) - 1):
        for i in range(seg):
            j = (i+1) % seg; f = bm.faces.new((rings[k][i], rings[k][j], rings[k+1][j], rings[k+1][i])); f.smooth = True; f.material_index = idx[k]
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = new_obj(name, bm, mats); o.matrix_world = M4; return o

def mushroom(m, kind, base, up, R, stage, spin=0.0, seg=10, seed=0):
    """One mushroom of kind champignon / porcini / chanterelle; stage 0 pin, 1 button, 2 open; R = full-size cap radius."""
    M4 = Matrix.Translation(base) @ up.normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(spin, 4, 'Z')
    sz = (0.4, 0.68, 1.0)[stage]; c = R*sz
    if kind == 'champignon':
        H = c*(0.55, 0.7, 1.05)[stage]; rs = c*0.32
        shroom_lathe("Stem", [(rs*1.1, -0.01), (rs, H*0.5), (rs*0.95, H)], [m['champ_cap']], [0, 0], seg, M4)
        h = c*(0.85, 0.8, 0.55)[stage]
        cap = ([(0, H + h), (c*0.5, H + h*0.92), (c*0.85, H + h*0.62), (c, H + h*0.25), (c*0.93, H - h*0.06), (c*0.72, H - h*0.12), (rs*1.05, H)] if stage < 2 else
               [(0, H + h), (c*0.45, H + h*0.93), (c*0.78, H + h*0.7), (c*0.96, H + h*0.38), (c, H + h*0.1), (c*0.92, H), (c*0.5, H + h*0.12), (rs, H + h*0.15)])
        shroom_lathe("Cap", cap, [m['champ_cap'], m['champ_gill']], [0]*5 + [1]*2 if stage < 2 else [0]*5 + [1]*2, seg, M4)
    elif kind == 'porcini':
        H = c*(0.9, 1.15, 1.25)[stage]; rs = c*(0.7, 0.6, 0.45)[stage]
        shroom_lathe("Stem", [(rs*0.8, -0.012), (rs*1.12, H*0.3), (rs, H*0.65), (rs*0.75, H)], [m['porcini_stem']], [0]*3, seg, M4)
        h = c*(0.6, 0.62, 0.55)[stage]
        cap = [(0, H + h), (c*0.5, H + h*0.93), (c*0.82, H + h*0.68), (c, H + h*0.32), (c*0.98, H + h*0.02), (c*0.85, H - h*0.08), (c*0.4, H - h*0.02), (rs*0.72, H)]
        shroom_lathe("Cap", cap, [m['porcini_cap'], m['porcini_pore']], [0]*5 + [1]*2, seg, M4)
    else:  # chanterelle: one piece, stem flaring into a wavy funnel
        H = c*(1.1, 1.05, 1.0)[stage]; rr = random.Random(seed); ph = rr.uniform(0, TAU)
        prof = [(c*0.22, -0.008), (c*0.24, H*0.3), (c*0.32, H*0.58), (c*0.55, H*0.8), (c*0.82, H*0.94), (c, H*1.0), (c*0.92, H*1.06), (c*0.55, H*1.02), (c*0.2, H*0.95), (0, H*(0.9 if stage == 2 else 1.02))]
        flare = (0.2, 0.6, 1.0)[stage]
        prof = [(r if k < 2 else c*0.24 + (r - c*0.24)*flare, z) for k, (r, z) in enumerate(prof)]
        wob = lambda k, th: 1 + (0.09 if 4 <= k <= 7 else 0.03 if k == 3 else 0)*(math.sin(4*th + ph) + 0.5*math.sin(7*th + 2*ph))*flare
        shroom_lathe("Chanterelle", prof, [m['chant'], m['chant_under']], [1, 1, 1, 1, 1, 0, 0, 0, 0], seg, M4, wob)

def log_spot(x, a):  # point on the log surface at angle a from +Y around the X axis; mushrooms lean outward
    p = Vector((x, LOG_Y + LOG_R*math.cos(a)*0.97, LOG_Z + LOG_R*math.sin(a)*0.97)); n = Vector((0, math.cos(a), math.sin(a)))
    return p, (n + Vector((0, 0, 1.2))).normalized()

SPOTS = {  # (on_log, x, y or angle, size factor); log lies at the back, mushrooms cluster in front of it and on it
    'champignon': [(0, -0.3, -0.05, 1.0), (0, -0.22, -0.1, 0.8), (0, -0.36, -0.14, 0.7), (0, -0.27, -0.2, 0.9),
                   (0, 0.05, -0.2, 1.05), (0, 0.13, -0.15, 0.85), (0, 0.0, -0.3, 0.75), (0, 0.1, -0.33, 0.95),
                   (0, 0.33, -0.05, 0.9), (0, 0.27, -0.12, 0.75), (0, -0.15, -0.38, 0.8), (0, -0.08, -0.42, 0.65),
                   (1, -0.2, 1.5, 0.8), (1, -0.13, 1.25, 0.7), (1, 0.25, 1.4, 0.75)],
    'porcini': [(0, -0.25, -0.1, 1.0), (0, -0.16, -0.17, 0.6), (0, 0.12, -0.25, 1.05), (0, 0.24, -0.05, 0.75),
                (0, -0.05, -0.4, 0.8), (0, -0.33, -0.33, 0.65), (0, 0.32, -0.36, 0.7)],
    'chanterelle': [(0, -0.3, -0.05, 1.0), (0, -0.23, -0.1, 0.8), (0, -0.35, -0.13, 0.75), (0, -0.28, -0.18, 0.9),
                    (0, 0.05, -0.18, 1.0), (0, 0.12, -0.13, 0.8), (0, 0.08, -0.26, 0.85), (0, 0.0, -0.24, 0.7),
                    (0, 0.32, -0.06, 0.95), (0, 0.27, -0.13, 0.8), (0, -0.12, -0.37, 0.85), (0, -0.05, -0.41, 0.75), (0, -0.17, -0.42, 0.7),
                    (1, -0.25, 1.1, 0.75), (1, 0.2, 1.0, 0.7)],
}
SHROOM_R = {'champignon': 0.052, 'porcini': 0.08, 'chanterelle': 0.045}

def shroom_stage(kind, stage):
    def build(m, rnd):
        rr = random.Random(7)
        for i, (on_log, a, b, f) in enumerate(SPOTS[kind]):
            if on_log: p, up = log_spot(a, b)
            else: p, up = Vector((a, b, 0)), Vector((rr.uniform(-.15, .15), rr.uniform(-.15, .15), 1))
            st = max(0, stage - (1 if (i % 4 == 3 and stage > 0) else 0))  # a few lag one stage behind
            mushroom(m, kind, p, up, SHROOM_R[kind]*f*rr.uniform(0.9, 1.1), st, spin=rr.uniform(0, TAU), seg=10 if stage else 8, seed=i)
    return build

def shroom_harvest(kind):
    def build(m, rnd):
        R = SHROOM_R[kind]
        if kind == 'champignon':
            mushroom(m, kind, Vector((0, 0, 0)), Vector((0, 0, 1)), R, 2, seg=16)
            mushroom(m, kind, Vector((0.055, 0.02, 0)), Vector((0, 0, 1)), R, 1, seg=16)
        elif kind == 'porcini':
            mushroom(m, kind, Vector((0, 0, 0)), Vector((0, 0, 1)), R*1.1, 2, seg=18)
        else:
            for i, (x, y, f) in enumerate(((0, 0, 0.8), (0.045, 0.03, 0.62), (-0.02, 0.05, 0.55))):
                mushroom(m, kind, Vector((x, y, 0)), Vector((x*3, y*3, 1)), R*f, 2, seg=18, seed=i, spin=i*2.0)
        bpy.context.view_layer.update()
        obs = [ob for ob in bpy.context.scene.objects if ob.type == 'MESH']
        zmin = min((ob.matrix_world @ v.co).z for ob in obs for v in ob.data.vertices)
        for ob in obs: ob.matrix_world = Matrix.Translation((0, 0, -zmin)) @ ob.matrix_world
    return build

def shroom_rows(kind, label):
    K = kind.capitalize()
    return [(f"SM_Farm_{K}_Stage01", "Stage 1 · Pins", shroom_stage(kind, 0), "plot+log"),
            (f"SM_Farm_{K}_Stage02", "Stage 2 · Buttons", shroom_stage(kind, 1), "plot+log"),
            (f"SM_Farm_{K}_Stage03", "Stage 3 · Caps open, ready to pick", shroom_stage(kind, 2), "plot+log"),
            (f"SM_Farm_{K}_Harvest", label, shroom_harvest(kind), "")]


# ---------- truffle (not planted: dug up under oak trees) ----------
def truffle_body(m, c, R, seed=0, sub=3):
    """Black truffle: lumpy rounded tuber with small faceted warts (flat shaded)."""
    o = prim("ico_sphere", m['truffle'], smooth=False, subdivisions=sub, radius=R)
    rr = random.Random(seed); lumps = [Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(-1, 1))).normalized() for _ in range(4)]
    for v in o.data.vertices:
        n = v.co.normalized(); k = 1 + sum(0.12*max(0, n.dot(l))**3 for l in lumps)
        v.co = v.co*k*(1 + rr.uniform(-0.04, 0.06))
    o.scale = (1.0, 0.9, 0.82); o.location = c + Vector((0, 0, R*0.8))
    return o

def oak_leaf(m, pos, yaw, L, mat, roll=0.0, curl=0.12):
    """Flat lobed oak leaf lying on the ground, tip along yaw."""
    bm = bmesh.new(); n = 12; C, Lt, Rt = [], [], []
    for i in range(n + 1):
        t = i/n; w = L*0.32*(math.sin(math.pi*min(1, t*1.02))**0.7)*(0.55 + 0.45*abs(math.sin(4.5*math.pi*t)))
        z = curl*L*(t - 0.5)**2
        C.append(bm.verts.new((t*L, 0, z + 0.002))); Lt.append(bm.verts.new((t*L, w, z + w*0.15))); Rt.append(bm.verts.new((t*L, -w, z + w*0.15)))
    for i in range(n):
        for a, b in ((Lt, C), (C, Rt)): bm.faces.new((a[i], a[i+1], b[i+1], b[i])).smooth = True
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        if f.normal.z < 0: f.normal_flip()
    o = new_obj("OakLeaf", bm, [m[mat]]); o.location = pos; o.rotation_euler = (roll, 0, yaw)
    tube("LeafStalk", [pos, pos + Vector((-math.cos(yaw), -math.sin(yaw), 0.1))*L*0.12], [0.0012, 0.001], m[mat], 3)
    return o

def acorn(m, pos, yaw, lying=True):
    d = Vector((math.cos(yaw), math.sin(yaw), 0)) if lying else Vector((0, 0, 1))
    q = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    nut = prim("uv_sphere", m['acorn'], segments=8, ring_count=6, radius=0.008)
    nut.matrix_world = Matrix.Translation(pos + Vector((0, 0, 0.008 if lying else 0.011))) @ q @ Matrix.Diagonal((1, 1, 1.45, 1))
    cap = prim("uv_sphere", m['acorn_cap'], segments=8, ring_count=4, radius=0.0092, smooth=False)
    cap.matrix_world = Matrix.Translation(pos + Vector((0, 0, 0.008 if lying else 0.011)) + d*0.007) @ q @ Matrix.Diagonal((1, 1, 0.8, 1))

def ground_patch(m, R, mat, h, seed, sub=2, sx=1.0):
    """Flat irregular patch of forest soil lying on the ground: edge at z = 0, gently raised inside."""
    rr = random.Random(seed); bm = bmesh.new(); seg = 18; rings = []
    edge = [1 + rr.uniform(-0.12, 0.1) for _ in range(seg)]
    for k, f in enumerate((1.0, 0.75, 0.45)):
        rings.append([bm.verts.new((R*sx*f*edge[i]*math.cos(TAU*i/seg), R*f*edge[i]*math.sin(TAU*i/seg), (0.0, h*0.2, h*0.3)[k] + (rr.uniform(0, h*0.08) if k else 0))) for i in range(seg)])
    for k in range(2):
        for i in range(seg):
            j = (i+1) % seg; bm.faces.new((rings[k][i], rings[k][j], rings[k+1][j], rings[k+1][i])).smooth = True
    c = bm.verts.new((0, 0, h*0.32))
    for i in range(seg): bm.faces.new((rings[2][i], rings[2][(i+1) % seg], c)).smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        if f.normal.z < 0: f.normal_flip()
    return new_obj("Patch", bm, [m[mat]])

def leaf_litter(m, rnd, n, R, acorns=3, green=0):
    mats = ['oak_leaf', 'oak_leaf2'] + ['oak_leaf_g']*green
    for i in range(n):
        a = rnd.uniform(0, TAU); r = R*math.sqrt(rnd.uniform(0.15, 1))
        oak_leaf(m, Vector((r*math.cos(a), r*math.sin(a), 0.004 + 0.002*(i % 3))), rnd.uniform(0, TAU), rnd.uniform(0.07, 0.1), mats[i % len(mats)], roll=rnd.uniform(-.15, .15))
    for i in range(acorns):
        a = rnd.uniform(0, TAU); r = R*rnd.uniform(0.3, 0.9)
        acorn(m, Vector((r*math.cos(a), r*math.sin(a), 0)), rnd.uniform(0, TAU))

def truffle_spot(m, rnd):  # hint on the forest floor under an oak: cracked bump, scratched earth, fallen leaves and acorns
    ground_patch(m, 0.26, 'forest_soil', 0.03, 3, sx=1.15, sub=3)
    bump = prim("ico_sphere", m['soil_loose'], subdivisions=2, radius=1.0); jitter(bump, 0.1, 5); place(bump, (0, 0, -0.01), scale=(0.1, 0.09, 0.05))
    for a in (0.3, 1.5, 2.6, 4.0, 5.2):  # cracks radiating over the bump
        d = Vector((math.cos(a), math.sin(a), 0))
        tube("Crack", [d*0.01 + Vector((0, 0, 0.041)), d*0.045 + Vector((0, 0, 0.032)), d*0.08 + Vector((0.004, -0.004, 0.012))], [0.003, 0.0025, 0.0012], m['soil_pit'], 3)
    for k in range(5):  # loose crumbs
        a = k*1.3 + 0.4; prim("ico_sphere", m['soil_loose'], subdivisions=1, radius=0.008 + 0.003*(k % 2), location=(0.1*math.cos(a), 0.1*math.sin(a), 0.002))
    leaf_litter(m, random.Random(4), 9, 0.24, acorns=4, green=1)

def truffle_dug(m, rnd):  # dug pit with a ring of loose soil, black truffle showing in the hole
    ground_patch(m, 0.26, 'forest_soil', 0.03, 3, sx=1.15, sub=3)
    pit = prim("cylinder", m['soil_pit'], vertices=12, radius=0.075, depth=0.004, location=(0, 0, 0.003)); jitter(pit, 0.006, 2)
    rr = random.Random(9)
    for k in range(10):  # heap of dug-out soil around the pit, piled higher on one side
        a = TAU*k/10 + rr.uniform(-.1, .1); heap = max(0, math.cos(a - 0.9))
        r = 0.105 + 0.03*heap; s = 0.04 + 0.03*heap + rr.uniform(0, 0.01)
        c = prim("ico_sphere", m['soil_loose'], subdivisions=2, radius=1.0, location=(r*math.cos(a), r*math.sin(a), -s*0.25)); c.scale = (s*1.3, s*1.1, s*0.7)
        c.rotation_euler.z = a; jitter(c, 0.1, k)
    for k in range(7):  # crumbs
        a = rr.uniform(0, TAU); r = rr.uniform(0.16, 0.22)
        prim("ico_sphere", m['soil_loose'], subdivisions=1, radius=0.007 + 0.004*rr.random(), location=(r*math.cos(a), r*math.sin(a), 0.002))
    truffle_body(m, Vector((0.005, -0.01, -0.012)), 0.034, seed=3, sub=3)
    leaf_litter(m, random.Random(11), 6, 0.25, acorns=2)

def truffle_harvest(m, rnd):  # one black truffle with a few soil crumbs stuck on
    truffle_body(m, Vector((0, 0, 0)), 0.03, seed=7, sub=4)
    bpy.context.view_layer.update()
    obs = [ob for ob in bpy.context.scene.objects if ob.type == 'MESH']
    zmin = min((ob.matrix_world @ v.co).z for ob in obs for v in ob.data.vertices)
    for ob in obs: ob.location.z -= zmin


# ---------- vanilla (climbing orchid on the stake, looped back down over the top) ----------
def vanilla_path(H, n, loop=False):
    pts = [Vector((0, 0, -0.01)), Vector((0.022, 0.006, 0.05))]
    for i in range(n):
        z = 0.1 + (H - 0.1)*i/max(1, n - 1)
        pts.append(Vector((SX - 0.03 + 0.004*math.sin(i*1.7), 0.02*(1 if i % 2 else -1), z)))
    if loop:  # over the top of the stake and hanging back down
        for dx, dz in ((0.0, 0.07), (0.075, 0.045), (0.11, -0.06), (0.125, -0.2), (0.12, -0.34), (0.105, -0.44)):
            pts.append(Vector((SX + dx, 0.012, H + dz)))
    return pts

def van_leaf(m, node, yaw, L, rnd, elev=0.25):
    out = Vector((math.cos(yaw), math.sin(yaw), 0))
    b = node + out*0.012
    tube("Petiole", [node, b], [0.003, 0.0028], m['van_stem'], 4)
    card(L, L*0.46, m['van_leaf'], b, yaw + rnd.uniform(-.15, .15), elev + rnd.uniform(-.1, .1), roll=rnd.uniform(-.15, .15), segs=5, curl=0.18, fold=0.18)

def van_root(m, node, rnd):  # short aerial root gripping the stake
    t = Vector((SX + rnd.uniform(-.01, .01), node.y*0.3, node.z - 0.03))
    tube("AerialRoot", [node, node.lerp(t, 0.5) + Vector((0, 0, -0.008)), t], [0.0018, 0.0015, 0.001], m['van_root'], 3)

def van_flower(m, c, d, size=0.03):
    """Pale orchid flower: five narrow tepals in a star around a trumpet-shaped yellow lip, facing d."""
    R = Matrix.Translation(c) @ d.normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()
    for k in range(5):
        o = card(size, size*0.28, m['van_flower'], Vector((0, 0, 0)), TAU*k/5 + 0.3, 0.25, segs=2, curl=-0.2, fold=0.2)
        o.matrix_basis = R @ o.matrix_basis
    lip = prim("cone", m['van_lip'], vertices=8, radius1=size*0.3, radius2=size*0.1, depth=size*0.65)
    lip.matrix_basis = R @ Matrix.Translation((0, 0, size*0.22)) @ Matrix.Rotation(math.pi, 4, 'X')

def van_raceme(m, node, yaw, rnd, n=4):
    out = Vector((math.cos(yaw), math.sin(yaw), 0))
    tip = node + out*0.06 + Vector((0, 0, -0.02))
    tube("Raceme", [node, node + out*0.035 + Vector((0, 0, 0.005)), tip], [0.0028, 0.0024, 0.0018], m['van_stem'], 4)
    for i in range(n):
        p = node.lerp(tip, 0.45 + 0.55*i/max(1, n - 1)); a = yaw + (0.9 if i % 2 else -0.9)
        c = p + Vector((math.cos(a), math.sin(a), 0))*0.03 + Vector((0, 0, 0.006))
        tube("Ovary", [p, c], [0.0022, 0.002], m['van_stem'], 3)
        van_flower(m, c, Vector((math.cos(a), math.sin(a), 0.5)), 0.04 if i < n - 1 else 0.03)

def van_pods(m, node, yaw, rnd, n, L, R=0.0075):
    """Bunch of long slim pods hanging like fingers from a short stalk."""
    out = Vector((math.cos(yaw), math.sin(yaw), 0))
    c = node + out*0.05 - Vector((0, 0, 0.01))
    tube("Raceme", [node, node + out*0.03 + Vector((0, 0, 0.004)), c], [0.0028, 0.0025, 0.002], m['van_stem'], 4)
    for i in range(n):
        a = yaw + TAU*i/n + rnd.uniform(-.2, .2)
        d = Vector((math.cos(a), math.sin(a), 0))*0.06 + Vector((0, 0, -1))
        cuc_body(m, c + Vector((math.cos(a), math.sin(a), 0))*0.009, d, L*rnd.uniform(0.88, 1.05), R, 'van_pod_y' if i == n - 1 and n > 4 else 'van_pod',
                 seed=i + int(node.z*100), seg=6, rings=7)

def vanilla_vine(m, rnd, H, n, L, loop=False, flowers=(), pods=None, roots=True):
    pts = vanilla_path(H, n, loop)
    tube("Vine", pts, [0.0065 - 0.002*i/len(pts) for i in range(len(pts))], m['van_stem'], 6)
    for i in range(2, len(pts)):
        q = pts[i]; hanging = q.x > SX + 0.05
        side = 1 if i % 2 else -1
        yaw = (0.0 if hanging else math.pi) + side*rnd.uniform(0.7, 1.1)
        van_leaf(m, q, yaw, L*rnd.uniform(0.85, 1.1)*(0.8 if i == len(pts) - 1 else 1), rnd, elev=-0.1 if hanging else 0.25)
        if roots and not hanging and i % 2 == 0 and q.z < H - 0.05: van_root(m, q, rnd)
        out = (0.0 if hanging else math.pi) - side*1.3
        if i in flowers: van_raceme(m, q, out, rnd)
        if pods and i in pods: van_pods(m, q, out, rnd, *pods[i])
    return pts

def vanilla_stage01(m, rnd):  # rooted cutting tied to the stake
    pts = [Vector((0.01, 0, -0.02)), Vector((0.03, 0.004, 0.08)), Vector((SX - 0.028, 0.008, 0.18)), Vector((SX - 0.03, -0.004, 0.26))]
    tube("Cutting", pts, [0.006, 0.006, 0.0058, 0.005], m['van_stem'], 6)
    for i, yaw, L in ((1, math.pi + 0.8, 0.1), (2, math.pi - 0.9, 0.12), (3, math.pi + 0.6, 0.1)):
        van_leaf(m, pts[i], yaw, L, rnd)
    van_root(m, pts[2], rnd)
    ties(m, (0.16,))

def vanilla_stage02(m, rnd):  # vine climbing with thick fleshy leaves and aerial roots
    vanilla_vine(m, rnd, 0.58, 6, 0.14)
    ties(m, (0.22,))

def vanilla_stage03(m, rnd):  # trained over the top of the stake and looped down, pale orchid flowers
    vanilla_vine(m, rnd, 1.1, 10, 0.16, loop=True, flowers=(7, 9, 13, 15))
    ties(m, (0.3, 0.75))

def vanilla_stage04(m, rnd):  # bunches of long green pods hanging from the vine (pick again after harvest)
    vanilla_vine(m, rnd, 1.1, 10, 0.16, loop=True,
                 pods={6: (5, 0.16), 8: (4, 0.15), 10: (5, 0.17), 13: (6, 0.17), 15: (4, 0.15)})
    ties(m, (0.3, 0.75))

def vanilla_harvest(m, rnd):  # three green pods lying side by side
    for i, a in enumerate((-0.08, 0.0, 0.1)):
        d = Vector((math.cos(a), math.sin(a), 0)); top = Vector((0, 0.012*i, 0.006*(i == 1)))
        cuc_body(m, top, d, (0.17, 0.18, 0.16)[i], 0.0058, 'van_pod', seed=i + 11, seg=8, rings=12)
        tube("Stalk", [top + d*0.003, top - d*0.01 + Vector((0, 0, 0.001))], [0.0022, 0.0018], m['van_stem'], 4)
    bpy.context.view_layer.update()
    obs = [ob for ob in bpy.context.scene.objects if ob.type == 'MESH']
    zmin = min((ob.matrix_world @ v.co).z for ob in obs for v in ob.data.vertices)
    for ob in obs: ob.location.z -= zmin


# ---------- cocoa (small orchard tree; flowers and pods grow straight from trunk and branches) ----------
def cocoa_pod(m, c, d, L, R, mat, seg=10, rings=8, half=False):
    """Ridged cocoa pod along d from its stalk end c: ten ridges (five strong), blunt shoulder, pointed tip."""
    bm = bmesh.new(); vs = []
    th0, th1, n = (0, TAU, seg) if not half else (math.pi, TAU, seg//2)
    for k in range(rings + 1):
        t = k/rings; prof = math.sin(math.pi*(0.06 + t*0.86))**0.62*(1 - 0.18*t)
        ring = []
        for i in range(n + (1 if half else 0)):
            th = th0 + (th1 - th0)*i/n
            r = R*prof*(0.8 + 0.24*abs(math.cos(5*th))**0.6 + 0.04*abs(math.cos(10*th)))
            ring.append(bm.verts.new((r*math.cos(th), r*math.sin(th), -L*t)))
        vs.append(ring)
    m_ = len(vs[0])
    for k in range(rings):
        for i in range(m_ - (1 if half else 0)):
            j = (i+1) % m_; f = bm.faces.new((vs[k][i], vs[k][j], vs[k+1][j], vs[k+1][i])); f.smooth = True
    tipv = bm.verts.new((0, 0, -L*1.06)); basev = bm.verts.new((0, 0, R*0.05))
    for ring, cv in ((vs[-1], tipv), (vs[0], basev)):
        for i in range(m_ - (1 if half else 0)): bm.faces.new((ring[i], ring[(i+1) % m_], cv)).smooth = True
    if half:  # flat cut face along the pod, inner flesh colour
        outline = [vs[k][0] for k in range(rings + 1)] + [tipv] + [vs[k][-1] for k in range(rings, -1, -1)] + [basev]
        f = bm.faces.new(outline); f.material_index = 1
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = new_obj("CocoaPod", bm, [m[mat], m['pod_inner']])
    o.matrix_world = Matrix.Translation(c) @ d.normalized().to_track_quat('-Z', 'Y').to_matrix().to_4x4()
    return o

def cocoa_flowers(m, c, out, rnd, n=3):
    for i in range(n):
        p = c + out*0.016 + Vector((rnd.uniform(-.016, .016), rnd.uniform(-.016, .016), rnd.uniform(-.02, .02)))
        tube("Pedicel", [c, p], [0.0014, 0.0012], m['cocoa_bark'], 3)
        for k in range(5):
            card(0.022, 0.012, m['cocoa_flower'], p, TAU*k/5 + i, -0.2, segs=2, curl=0.0, fold=0.0)
        prim("ico_sphere", m['cocoa_flush'], subdivisions=1, radius=0.0045, location=tuple(p))

def cocoa_leaf(m, node, yaw, L, rnd, mat='cocoa_leaf', droop=-0.55):
    out = Vector((math.cos(yaw), math.sin(yaw), 0))
    b = node + out*0.02 + Vector((0, 0, -0.004))
    tube("Petiole", [node, b], [0.0022, 0.0018], m['cocoa_bark'], 3)
    card(L, L*0.36, m[mat], b, yaw + rnd.uniform(-.2, .2), droop + rnd.uniform(-.2, .15), roll=rnd.uniform(-.25, .25), segs=4, curl=0.15, fold=0.2)

def cocoa_tree(m, J, blen, leafL, nb=4, nleaf=7, flowers=False, pods=(), flush=True):
    """Trunk up to the jorquette at height J, then a fan of nb branches with drooping leaves."""
    rnd = random.Random(5)
    trunk = [Vector((0.004*math.sin(i), 0.003*math.cos(i*1.3), J*i/5)) for i in range(6)]
    tube("Trunk", trunk, [0.032*J + 0.008, 0.028*J + 0.007, 0.026*J + 0.006, 0.024*J + 0.006, 0.022*J + 0.005, 0.02*J + 0.005], m['cocoa_bark'], 7)
    top = trunk[-1]; tips = []
    for b in range(nb):
        yaw = TAU*b/nb + 0.4 + rnd.uniform(-.2, .2); out = Vector((math.cos(yaw), math.sin(yaw), 0))
        pts = [top + out*blen*t + Vector((0, 0, blen*(0.55*t - 0.35*t*t))) for t in (0, 0.25, 0.5, 0.75, 1.0)]
        tube("Branch", pts, [0.016*J + 0.004, 0.012*J + 0.003, 0.009*J + 0.003, 0.006*J + 0.002, 0.003], m['cocoa_bark'], 5)
        for i in range(nleaf):  # leaves along the outer two thirds, the newest at the tip flushing red
            t = 0.35 + 0.65*i/max(1, nleaf - 1); k = min(3, int(t*4)); p = pts[k].lerp(pts[k + 1], t*4 - k)
            side = 1 if i % 2 else -1
            mat = 'cocoa_flush' if flush and i >= nleaf - 2 and b % 2 == 0 else 'cocoa_leaf'
            cocoa_leaf(m, p, yaw + side*rnd.uniform(1.0, 1.5), leafL*(0.75 + 0.35*math.sin(math.pi*t)), rnd, mat, droop=-0.35 if mat == 'cocoa_flush' else -0.6)
        cocoa_leaf(m, pts[-1], yaw, leafL*0.7, rnd, 'cocoa_flush' if flush else 'cocoa_leaf', droop=-0.2)
        for k, side in ((2, 1), (3, -1)):  # side twigs filling out the crown
            ty = yaw + side*0.8; tout = Vector((math.cos(ty), math.sin(ty), 0))
            tw = [pts[k], pts[k] + tout*blen*0.22 + Vector((0, 0, blen*0.08)), pts[k] + tout*blen*0.42 + Vector((0, 0, blen*0.06))]
            tube("Twig", tw, [0.006*J + 0.002, 0.004*J + 0.0015, 0.002], m['cocoa_bark'], 4)
            for i in range(nleaf//2 + 1):
                p = tw[1].lerp(tw[2], i/(nleaf//2 + 0.01)) if i else tw[1]
                cocoa_leaf(m, p, ty + (1 if i % 2 else -1)*rnd.uniform(0.9, 1.4), leafL*0.85, rnd, droop=-0.55)
        tips.append(pts)
    if flowers:  # tiny pale flowers in cushions on the trunk and branch bases
        for i in range(12):
            z = J*(0.25 + 0.68*i/11); a = i*2.4
            cocoa_flowers(m, Vector((0, 0, z)) + Vector((math.cos(a), math.sin(a), 0))*(0.024*J + 0.005), Vector((math.cos(a), math.sin(a), 0)), rnd)
        for pts in tips: cocoa_flowers(m, pts[1], Vector((0, 0, -1)), rnd, 2)
    for z, a, L, mat in pods:  # pods hang on short stalks straight from the trunk
        out = Vector((math.cos(a), math.sin(a), 0)); c = Vector((0, 0, z)) + out*(0.024*J + 0.006)
        st = c + out*0.018 + Vector((0, 0, -0.006))
        tube("PodStalk", [c, st], [0.004, 0.0035], m['cocoa_bark'], 4)
        cocoa_pod(m, st, out*0.45 + Vector((0, 0, -1)), L, L*0.29, mat, seg=15, rings=7)
    return tips

def cocoa_stage01(m, rnd):  # sapling: one stem with a tuft of leaves, red new leaves at the top
    rr = random.Random(3)
    tube("Stem", [Vector((0, 0, 0)), Vector((0.004, 0, 0.2)), Vector((0, 0.003, 0.38))], [0.008, 0.006, 0.004], m['cocoa_bark'], 5)
    for i in range(7):
        z = 0.16 + 0.035*i; mat = 'cocoa_flush' if i >= 5 else 'cocoa_leaf'
        cocoa_leaf(m, Vector((0, 0, z)), i*2.4, 0.13 - 0.008*i, rr, mat, droop=-0.4 if mat == 'cocoa_leaf' else 0.1)

def cocoa_stage02(m, rnd):  # young tree: first fan of branches
    cocoa_tree(m, 0.75, 0.34, 0.18, nb=4, nleaf=5)

def cocoa_stage03(m, rnd):  # flowering: cushions of tiny pale flowers on the trunk
    cocoa_tree(m, 0.95, 0.5, 0.23, nb=5, nleaf=8, flowers=True)

def cocoa_stage04(m, rnd):  # pods on the trunk ripening green to yellow and orange (pick again after harvest)
    cocoa_tree(m, 0.95, 0.5, 0.23, nb=5, nleaf=8, flowers=False, flush=False,
               pods=((0.32, 0.4, 0.17, 'pod_orange'), (0.45, 2.6, 0.18, 'pod_yellow'), (0.58, 4.6, 0.15, 'pod_green'),
                     (0.7, 1.3, 0.17, 'pod_yellow'), (0.82, 3.5, 0.16, 'pod_orange'), (0.5, 5.6, 0.12, 'pod_green')))

def cocoa_harvest(m, rnd):  # whole ripe pod lying on its side
    cocoa_pod(m, Vector((0, 0, 0)), Vector((1, 0, 0)), 0.18, 0.05, 'pod_orange', seg=30, rings=12)
    tube("Stalk", [Vector((0.004, 0, 0)), Vector((-0.022, 0, 0.003))], [0.006, 0.005], m['cocoa_bark'], 6)
    bpy.context.view_layer.update()
    obs = [ob for ob in bpy.context.scene.objects if ob.type == 'MESH']
    zmin = min((ob.matrix_world @ v.co).z for ob in obs for v in ob.data.vertices)
    for ob in obs: ob.location.z -= zmin

def cocoa_opened(m, rnd):  # pod split lengthwise: half shell holding a row of pulp-covered beans
    o = cocoa_pod(m, Vector((0, 0, 0)), Vector((1, 0, 0)), 0.18, 0.05, 'pod_orange', seg=20, rings=12, half=True)
    o.matrix_world = Matrix.Rotation(math.pi/2, 4, 'X') @ o.matrix_world  # cut face up
    bpy.context.view_layer.update()
    rr = random.Random(4)
    for i in range(9):  # beans packed in a mound of slimy white pulp
        t = 0.14 + 0.72*i/8; x = 0.18*t; w = 0.05*math.sin(math.pi*min(1, 0.06 + t*0.94))**0.62*(1 - 0.18*t)
        rows = (-0.55, 0.0, 0.55) if 0.2 < t < 0.85 else (-0.3, 0.3)
        for j, y in enumerate(rows):
            b = prim("uv_sphere", m['cocoa_bean'] if (i*3 + j) % 5 == 0 else m['cocoa_pulp'], segments=7, ring_count=4, radius=1.0)
            b.scale = (0.016, 0.013, 0.01); b.location = (x + rr.uniform(-.003, .003), y*w*0.85, 0.004 + w*0.12*(1 - abs(y))); b.rotation_euler = (rr.uniform(-.3, .3), 0, rr.uniform(-.4, .4))
    bpy.context.view_layer.update()
    obs = [ob for ob in bpy.context.scene.objects if ob.type == 'MESH']
    zmin = min((ob.matrix_world @ v.co).z for ob in obs for v in ob.data.vertices)
    for ob in obs: ob.matrix_world = Matrix.Translation((0, 0, -zmin)) @ ob.matrix_world


# ---------- wheat ----------
def wheat_ear(m, base, d, L, R, mat, awns=True, seg=5, rings=6):
    """Wheat spike: flattened, stepped spikelets along the axis, bearded with awns at the top."""
    bm = bmesh.new(); vs = []
    for k in range(rings + 1):
        t = k/rings; r = R*(0.55 + 0.45*math.sin(math.pi*min(1, 0.15 + t*0.95)))*(1.15 if k % 2 else 0.9)
        vs.append([bm.verts.new((r*math.cos(TAU*i/seg), r*0.62*math.sin(TAU*i/seg), L*t)) for i in range(seg)])
    for k in range(rings):
        for i in range(seg):
            j = (i+1) % seg; bm.faces.new((vs[k][i], vs[k][j], vs[k+1][j], vs[k+1][i])).smooth = True
    tip = bm.verts.new((0, 0, L*1.08))
    for i in range(seg): bm.faces.new((vs[-1][i], vs[-1][(i+1) % seg], tip)).smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    M4 = Matrix.Translation(base) @ d.normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()
    o = new_obj("Ear", bm, [m[mat]]); o.matrix_world = M4
    if awns:
        for a, h in ((-0.35, 0.55), (0.35, 0.75), (0.0, 1.0)):
            p0 = Vector((R*0.6*math.sin(a)*2, 0, L*h)); p1 = p0 + Vector((math.sin(a)*0.35, 0, 1))*L*0.75
            t = tube("Awn", [p0, p1], [0.0009, 0.0003], m[mat], 3); t.matrix_world = M4 @ t.matrix_world

def wheat_stem(m, rnd, yaw, lean, H, ear=None, ear_mat='wheat_ear', stem_mat='wheat_stem', leaf_mat='wheat_leaf', nod=0.0, leaf=True):
    d = Vector((math.cos(yaw), math.sin(yaw), 0))
    top = d*H*lean + Vector((0, 0, H))
    pts = [d*0.004, d*H*lean*0.35 + Vector((0, 0, H*0.5)), top]
    tube("Stalk", pts, [0.0026, 0.0021, 0.0016], m[stem_mat], 4)
    if leaf: strap(m, pts[0].lerp(pts[1], 0.5), yaw + rnd.uniform(1.5, 2.5), H*0.4, 0.012, 0.95, leaf_mat, droop=0.45, n=3)
    if ear:
        L, R = ear; ed = (d*(lean + nod) + Vector((0, 0, 1)))
        wheat_ear(m, top - ed.normalized()*0.004, ed, L, R, ear_mat)

def wheat_clump(m, rnd, n, H, ear=None, ear_mat='wheat_ear', stem_mat='wheat_stem', leaf_mat='wheat_leaf', nod=0.0):
    a0 = rnd.uniform(0, TAU)
    for i in range(n):
        yaw = a0 + TAU*i/n + rnd.uniform(-.3, .3)
        wheat_stem(m, rnd, yaw, rnd.uniform(0.04, 0.12), H*rnd.uniform(0.9, 1.06), ear, ear_mat, stem_mat, leaf_mat if i % 2 == 0 else 'wheat_leaf' if leaf_mat == 'wheat_leaf' else leaf_mat, nod)

def wheat_stage01(m, rnd):  # sprout: a few thin blades
    rice_hill(m, rnd, 3, 0.1, 0.13, 1.3, 1.15, ['wheat_young'], W=0.007)

def wheat_stage02(m, rnd):  # green tillers, still all leaf
    rice_hill(m, rnd, 7, 0.24, 0.34, 1.35, 1.05, ['wheat_leaf', 'wheat_young'], W=0.011)

def wheat_stage03(m, rnd):  # heading: tall stems with green bearded ears
    rice_hill(m, rnd, 3, 0.22, 0.28, 1.2, 0.9, ['wheat_leaf'], W=0.011)
    wheat_clump(m, rnd, 4, 0.78, ear=(0.085, 0.009))

def wheat_stage04(m, rnd):  # golden, ears slightly nodding, ready to cut
    rice_hill(m, rnd, 3, 0.2, 0.26, 1.1, 0.8, ['wheat_dry'], W=0.011)
    wheat_clump(m, rnd, 4, 0.82, ear=(0.09, 0.0098), ear_mat='wheat_ear_gold', stem_mat='wheat_gold', leaf_mat='wheat_dry', nod=0.35)

def wheat_harvest(m, rnd):  # standing sheaf: straws tied at the waist, ears fanned out on top
    rr = random.Random(6); n = 14
    for i in range(n):
        a = TAU*i/n*3.1 + rr.uniform(-.2, .2); r = 0.012 + 0.014*((i*7) % 5)/4
        out = Vector((math.cos(a), math.sin(a), 0))
        pts = [out*(r*2.4) , out*r*0.45 + Vector((0, 0, 0.16)), out*(r*2.4 + 0.03) + Vector((0, 0, 0.35)), out*(r*3.2 + 0.06) + Vector((0, 0, 0.42))]
        tube("Straw", pts, [0.004, 0.0036, 0.0032, 0.0024], m['wheat_gold'], 3)
        ed = (pts[3] - pts[2]).normalized()
        wheat_ear(m, pts[3] - ed*0.004, ed + out*0.4, 0.085, 0.0105, 'wheat_ear_gold', seg=5, rings=5)
    t = prim("torus", m['twine'], major_radius=0.026, minor_radius=0.0045, major_segments=12, minor_segments=4)
    place(t, (0, 0, 0.16))
    t2 = prim("torus", m['wheat_gold'], major_radius=0.022, minor_radius=0.003, major_segments=10, minor_segments=3)
    place(t2, (0, 0, 0.18), (0.2, 0, 0))


# ---------- orchard trees: lemon and olive (blob canopies, like the potted restaurant trees) ----------
def blob_canopy(m, rnd, blobs, mats, sz=1.0, sub=2, jit=0.025, seed=0):
    out = []
    for i, (c, r) in enumerate(blobs):
        b = prim("ico_sphere", m[mats[i % len(mats)]], subdivisions=sub, radius=r)
        b.location = c; b.scale = (1, 1, sz); jitter(b, jit*r/0.25, seed + i); out.append((c, r))
    return out

def on_canopy(rnd, blobs, n, sz=1.0, zmin=-0.9, zmax=0.7, tries=6000, gap=0.05):
    """Points on the outer surface of the canopy blobs (not buried inside a neighbour)."""
    pts = []
    for _ in range(tries):
        if len(pts) >= n: break
        c, r = rnd.choice(blobs)
        dv = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(zmin, zmax))).normalized()
        p = c + Vector((dv.x*r, dv.y*r, dv.z*r*sz))*1.02
        if any(((p - c2)*Vector((1, 1, 1/sz))).length < r2*0.92 for c2, r2 in blobs if c2 != c): continue
        if any((p - q).length < gap for q, _ in pts): continue
        pts.append((p, dv))
    return pts

def tree_trunk(m, rnd, H, r0, mat, lean=0.0, wob=0.01, n=5, sides=8):
    pts = [Vector((wob*math.sin(i*1.9), wob*math.cos(i*1.3), H*i/n)) + Vector((lean*H*i/n, 0, 0)) for i in range(n + 1)]
    tube("Trunk", pts, [r0*(1.25 if i == 0 else 1 - 0.45*i/n) for i in range(n + 1)], m[mat], sides)
    return pts

def lemon_fruit(m, p, r, mat, rnd, seg=8, rings=6, tip=True):
    q = Vector((rnd.uniform(-.4, .4), rnd.uniform(-.4, .4), -1)).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()
    o = prim("uv_sphere", m[mat], segments=seg, ring_count=rings, radius=r); o.matrix_world = Matrix.Translation(p) @ q @ Matrix.Diagonal((1, 1, 1.28, 1))
    if tip:
        t = prim("cone", m[mat], vertices=6, radius1=r*0.28, radius2=r*0.05, depth=r*0.35)
        t.matrix_world = Matrix.Translation(p) @ q @ Matrix.Translation((0, 0, r*1.32))

def lemon_tree(m, rnd, H, cr, nb, fruit=0, green=0.25, flowers=0):
    rnd = random.Random(21)
    pts = tree_trunk(m, rnd, H, 0.012 + 0.03*H/0.75, 'lemon_bark')
    top = pts[-1]; blobs = []
    for i in range(nb):  # scaffold branches with leafy blobs
        a = TAU*i/nb + 0.5 + rnd.uniform(-.2, .2); d = Vector((math.cos(a), math.sin(a), 0))
        tip = top + d*cr*0.75 + Vector((0, 0, cr*0.55 + rnd.uniform(-.05, .08)))
        tube("Branch", [top - Vector((0, 0, 0.04)), top.lerp(tip, 0.5) + Vector((0, 0, 0.03)), tip], [0.012*H/0.75 + 0.005, 0.008*H/0.75 + 0.004, 0.004], m['lemon_bark'], 5)
        blobs.append((tip, cr*rnd.uniform(0.62, 0.75)))
    blobs.append((top + Vector((0, 0, cr*1.05)), cr*0.8))
    blob_canopy(m, rnd, blobs, ['lemon_leaf'], seed=3)
    for p, dv in on_canopy(rnd, blobs, fruit, zmin=-0.8, zmax=0.35, gap=0.1):
        lemon_fruit(m, p - Vector((0, 0, 0.01)), 0.036, 'lemon_green' if rnd.random() < green else 'lemon_fruit', rnd)
    for p, dv in on_canopy(rnd, blobs, flowers, zmin=-0.3, zmax=1.0, gap=0.1):
        for k in range(3):
            f = prim("ico_sphere", m['blossom'], subdivisions=1, radius=0.016); f.location = p + Vector((rnd.uniform(-.02, .02), rnd.uniform(-.02, .02), rnd.uniform(-.012, .012)))

def lemon_stage01(m, rnd):  # young tree: slim trunk, small rounded head
    lemon_tree(m, rnd, 0.5, 0.17, 3)

def lemon_stage02(m, rnd):  # mature tree in blossom
    lemon_tree(m, rnd, 0.72, 0.32, 5, flowers=34)

def lemon_stage03(m, rnd):  # fruiting: yellow lemons all over, a few still green (pick again after harvest)
    lemon_tree(m, rnd, 0.72, 0.32, 5, fruit=34, green=0.2)

def lemon_harvest(m, rnd):  # one lemon with a short stalk and a leaf
    rr = random.Random(2)
    o = prim("uv_sphere", m['lemon_fruit'], segments=16, ring_count=12, radius=0.035); place(o, (0, 0, 0.035), (0, math.pi/2, 0), (1, 1, 1.3))
    for x, s in ((0.045, 1), (-0.045, -1)):
        t = prim("cone", m['lemon_fruit'], vertices=8, radius1=0.01, radius2=0.002, depth=0.012); place(t, (x + s*0.004, 0, 0.035), (0, s*math.pi/2, 0))
    tube("Stalk", [Vector((-0.05, 0, 0.035)), Vector((-0.062, 0.004, 0.04))], [0.0025, 0.002], m['lemon_bark'], 5)
    card(0.075, 0.034, m['lemon_leaf'], Vector((-0.058, 0.004, 0.04)), 2.3, 0.05, segs=5, curl=0.15, fold=0.25)
    bpy.context.view_layer.update()
    obs = [ob for ob in bpy.context.scene.objects if ob.type == 'MESH']
    zmin = min((ob.matrix_world @ v.co).z for ob in obs for v in ob.data.vertices)
    for ob in obs: ob.location.z -= zmin

def olive_tree(m, rnd, H, cr, leaders, fruit=0, ripe=0.5, flowers=0, gnarl=1.0):
    """Twisted grey trunk splitting into leaning leaders, flat silvery canopy clumps."""
    rnd = random.Random(31)
    pts = [Vector((0.03*gnarl*math.sin(i*1.6), 0.025*gnarl*math.cos(i*1.4 + 0.5), H*0.5*i/4)) for i in range(5)]
    tube("Trunk", pts, [0.05*H*gnarl/1.1 + 0.012, 0.042*H*gnarl/1.1 + 0.01, 0.04*H*gnarl/1.1 + 0.01, 0.036*H*gnarl/1.1 + 0.009, 0.032*H*gnarl/1.1 + 0.008], m['olive_bark'], 8)
    base = pts[-1]; blobs = []
    for i in range(leaders):
        a = TAU*i/leaders + 0.3 + rnd.uniform(-.25, .25); d = Vector((math.cos(a), math.sin(a), 0))
        lp = [base - Vector((0, 0, H*0.08)), base + d*cr*0.22 + Vector((0, 0, H*0.17)), base + d*cr*0.55 + Vector((0.02*math.sin(i*3), 0.02*math.cos(i*2), H*0.38))]
        tube("Leader", lp, [0.03*H*gnarl/1.1 + 0.007, 0.017*H/1.1 + 0.005, 0.007], m['olive_bark'], 6)
        for k in range(2):
            c = lp[-1] + d*cr*0.2*k + Vector((rnd.uniform(-.06, .06), rnd.uniform(-.06, .06), 0.04 + 0.05*k))
            blobs.append((c, cr*rnd.uniform(0.42, 0.52)))
    blobs.append((base + Vector((0, 0, H*0.5)), cr*0.55))
    blob_canopy(m, rnd, blobs, ['olive_leaf2', 'olive_under', 'olive_leaf2'], sz=0.62, seed=8)
    for p, dv in on_canopy(rnd, blobs, fruit, sz=0.62, zmin=-1.0, zmax=0.2):
        for k in range(rnd.choice((1, 2, 2, 3))):  # small hanging bunches
            o = prim("uv_sphere", m['olive_black' if rnd.random() < ripe else 'olive_green'], segments=6, ring_count=5, radius=0.014)
            o.location = p + Vector((rnd.uniform(-.015, .015), rnd.uniform(-.015, .015), -0.02*k - 0.008)); o.scale = (1, 1, 1.35)
    for p, dv in on_canopy(rnd, blobs, flowers, sz=0.62, zmin=-0.4, zmax=1.0):
        for k in range(3):
            f = prim("ico_sphere", m['blossom'], subdivisions=1, radius=0.008); f.location = p + Vector((rnd.uniform(-.015, .015), rnd.uniform(-.015, .015), rnd.uniform(-.008, .008)))

def olive_stage01(m, rnd):  # young tree: slim trunk, a few small clumps
    olive_tree(m, rnd, 0.75, 0.26, 3, gnarl=0.5)

def olive_stage02(m, rnd):  # mature tree in tiny cream blossom
    olive_tree(m, rnd, 1.15, 0.42, 4, flowers=30)

def olive_stage03(m, rnd):  # fruiting: bunches of green and ripe dark olives (pick again after harvest)
    olive_tree(m, rnd, 1.15, 0.42, 4, fruit=30, ripe=0.55)

def olive_harvest(m, rnd):  # sprig: twig with narrow silver leaves and a few olives
    rr = random.Random(5)
    tw = [Vector((-0.1, 0, 0.012)), Vector((-0.02, 0.006, 0.014)), Vector((0.06, -0.004, 0.012)), Vector((0.11, 0.004, 0.01))]
    tube("Twig", tw, [0.0035, 0.003, 0.0025, 0.0015], m['olive_bark'], 5)
    for i, t in enumerate((0.1, 0.3, 0.5, 0.7, 0.9)):
        k = min(2, int(t*3)); p = tw[k].lerp(tw[k + 1], t*3 - k)
        for side in (1, -1):
            card(0.075, 0.017, m['olive_leaf2' if side > 0 else 'olive_under'], p, side*1.0 + rr.uniform(-.2, .2), 0.05, roll=side*0.3, segs=4, curl=0.1, fold=0.2)
    for i, (x, y, mat) in enumerate(((-0.05, 0.022, 'olive_black'), (-0.035, -0.024, 'olive_green'), (0.02, 0.026, 'olive_black'), (0.04, -0.02, 'olive_black'))):
        o = prim("uv_sphere", m[mat], segments=12, ring_count=8, radius=0.011); place(o, (x, y, 0.011), (0, math.pi/2, rr.uniform(-.5, .5)), (1, 1, 1.35))
        tube("Pedicel", [Vector((x*0.8, 0, 0.013)), Vector((x, y*0.6, 0.012))], [0.0012, 0.001], m['olive_bark'], 3)
    bpy.context.view_layer.update()
    obs = [ob for ob in bpy.context.scene.objects if ob.type == 'MESH']
    zmin = min((ob.matrix_world @ v.co).z for ob in obs for v in ob.data.vertices)
    for ob in obs: ob.location.z -= zmin

CROPS = {
    "tomato": [
        ("SM_Farm_Tomato_Stage01", "Stage 1 · Sprout", tomato_stage01, "plot"),
        ("SM_Farm_Tomato_Stage02", "Stage 2 · Young plant", tomato_stage02, "plot"),
        ("SM_Farm_Tomato_Stage03", "Stage 3 · Flowering, on stake", tomato_stage03, "plot+stake"),
        ("SM_Farm_Tomato_Stage04", "Stage 4 · Ripe, ready to pick", tomato_stage04, "plot+stake"),
        ("SM_Farm_Tomato_Harvest", "Harvested tomato", tomato_harvest, ""),
    ],
    "cabbage": [
        ("SM_Farm_Cabbage_Stage01", "Stage 1 · Seedling", cabbage_stage01, "plot"),
        ("SM_Farm_Cabbage_Stage02", "Stage 2 · Leafy rosette", cabbage_stage02, "plot"),
        ("SM_Farm_Cabbage_Stage03", "Stage 3 · Head forming", cabbage_stage03, "plot"),
        ("SM_Farm_Cabbage_Stage04", "Stage 4 · Mature, ready to cut", cabbage_stage04, "plot"),
        ("SM_Farm_Cabbage_Harvest", "Harvested cabbage", cabbage_harvest, ""),
    ],
    "beet": [
        ("SM_Farm_Beet_Stage01", "Stage 1 · Sprout", beet_stage01, "plot"),
        ("SM_Farm_Beet_Stage02", "Stage 2 · Young tuft", beet_stage02, "plot"),
        ("SM_Farm_Beet_Stage03", "Stage 3 · Root swelling", beet_stage03, "plot"),
        ("SM_Farm_Beet_Stage04", "Stage 4 · Mature, ready to pull", beet_stage04, "plot"),
        ("SM_Farm_Beet_Harvest", "Harvested beet", beet_harvest, ""),
    ],
    "potato": [
        ("SM_Farm_Potato_Stage01", "Stage 1 · Sprout", potato_stage01, "plot"),
        ("SM_Farm_Potato_Stage02", "Stage 2 · Young bush", potato_stage02, "plot"),
        ("SM_Farm_Potato_Stage03", "Stage 3 · Flowering", potato_stage03, "plot"),
        ("SM_Farm_Potato_Stage04", "Stage 4 · Dying back, ready to dig", potato_stage04, "plot"),
        ("SM_Farm_Potato_Harvest", "Harvested potato", potato_harvest, ""),
    ],
    "onion": [
        ("SM_Farm_Onion_Stage01", "Stage 1 · Green shoots", multi(onion_stage01), "plot"),
        ("SM_Farm_Onion_Stage02", "Stage 2 · Leafy fan", multi(onion_stage02), "plot"),
        ("SM_Farm_Onion_Stage03", "Stage 3 · Bulb swelling", multi(onion_stage03), "plot"),
        ("SM_Farm_Onion_Stage04", "Stage 4 · Tops fallen, ready to lift", multi(onion_stage04), "plot"),
        ("SM_Farm_Onion_Harvest", "Harvested onion", onion_harvest, ""),
    ],
    "carrot": [
        ("SM_Farm_Carrot_Stage01", "Stage 1 · Seedlings", multi(carrot_stage01), "plot"),
        ("SM_Farm_Carrot_Stage02", "Stage 2 · Feathery tops", multi(carrot_stage02), "plot"),
        ("SM_Farm_Carrot_Stage03", "Stage 3 · Root filling out", multi(carrot_stage03), "plot"),
        ("SM_Farm_Carrot_Stage04", "Stage 4 · Orange tops showing, ready", multi(carrot_stage04), "plot"),
        ("SM_Farm_Carrot_Harvest", "Harvested carrot", carrot_harvest, ""),
    ],
    "rice": [
        ("SM_Farm_Rice_Stage01", "Stage 1 · Seedlings in water", multi(rice_stage01, GRID9), "paddy"),
        ("SM_Farm_Rice_Stage02", "Stage 2 · Green clumps", multi(rice_stage02, GRID9), "paddy"),
        ("SM_Farm_Rice_Stage03", "Stage 3 · Heading, green grain", multi(rice_stage03, GRID9), "paddy"),
        ("SM_Farm_Rice_Stage04", "Stage 4 · Golden, ready to cut", multi(rice_stage04, GRID9), "paddy"),
        ("SM_Farm_Rice_Harvest", "Harvested rice sheaf", rice_harvest, ""),
    ],
    "basil": [
        ("SM_Farm_Basil_Stage01", "Stage 1 · Sprout", multi(basil_stage01), "plot"),
        ("SM_Farm_Basil_Stage02", "Stage 2 · Young plant", multi(basil_stage02), "plot"),
        ("SM_Farm_Basil_Stage03", "Stage 3 · Bushy, side shoots", multi(basil_stage03), "plot"),
        ("SM_Farm_Basil_Stage04", "Stage 4 · Full bush, ready to pick", multi(basil_stage04), "plot"),
        ("SM_Farm_Basil_Harvest", "Harvested basil bunch", basil_harvest, ""),
    ],
    "cucumber": [
        ("SM_Farm_Cucumber_Stage01", "Stage 1 · Sprout", cucumber_stage01, "plot"),
        ("SM_Farm_Cucumber_Stage02", "Stage 2 · Young plant", cucumber_stage02, "plot"),
        ("SM_Farm_Cucumber_Stage03", "Stage 3 · Flowers, baby cucumbers", cucumber_stage03, "plot+stake"),
        ("SM_Farm_Cucumber_Stage04", "Stage 4 · Ripe, ready to pick", cucumber_stage04, "plot+stake"),
        ("SM_Farm_Cucumber_Harvest", "Harvested cucumber", cucumber_harvest, ""),
    ],
    "garlic": [
        ("SM_Farm_Garlic_Stage01", "Stage 1 · Sprout", multi(garlic_stage01, GRID9), "plot"),
        ("SM_Farm_Garlic_Stage02", "Stage 2 · Flat leaf fan", multi(garlic_stage02, GRID9), "plot"),
        ("SM_Farm_Garlic_Stage03", "Stage 3 · Curly scapes", multi(garlic_stage03, GRID9), "plot"),
        ("SM_Farm_Garlic_Stage04", "Stage 4 · Leaves dry, ready to lift", multi(garlic_stage04, GRID9), "plot"),
        ("SM_Farm_Garlic_Harvest", "Harvested garlic head", garlic_harvest, ""),
    ],
    "pepper":
        [("SM_Farm_Pepper_Stage01", "Stage 1 · Sprout", multi(pepper_stage01), "plot"),
         ("SM_Farm_Pepper_Stage02", "Stage 2 · Young bush", multi(pepper_stage02), "plot"),
         ("SM_Farm_Pepper_Stage03", "Stage 3 · Flowering", multi(pepper_stage03), "plot")] +
        [(f"SM_Farm_Pepper_Stage04_{p[0]}", "Stage 4 · " + p[1].split(" · ")[0], multi(pepper_ripe(p)), "plot") for p in PEPPERS] +
        [("SM_Farm_Pepper_Bell_Red_Harvest", "Bell pepper · red", pepper_harvest("bell", "bell_red"), ""),
         ("SM_Farm_Pepper_Bell_Yellow_Harvest", "Bell pepper · yellow", pepper_harvest("bell", "bell_yellow"), ""),
         ("SM_Farm_Pepper_Bell_Green_Harvest", "Bell pepper · green", pepper_harvest("bell", "bell_green"), ""),
         ("SM_Farm_Pepper_Peperoncino_Harvest", "Peperoncino", pepper_harvest("chili", "chili_red"), ""),
         ("SM_Farm_Pepper_Friggitello_Harvest", "Friggitello", pepper_harvest("friggi", "friggi"), "")],
    "eggplant": [
        ("SM_Farm_Eggplant_Stage01", "Stage 1 · Sprout", multi(eggplant_stage01), "plot"),
        ("SM_Farm_Eggplant_Stage02", "Stage 2 · Young bush", multi(eggplant_stage02), "plot"),
        ("SM_Farm_Eggplant_Stage03", "Stage 3 · Purple flowers", multi(eggplant_stage03), "plot"),
        ("SM_Farm_Eggplant_Stage04", "Stage 4 · Ripe, ready to pick", multi(eggplant_stage04), "plot"),
        ("SM_Farm_Eggplant_Harvest", "Harvested eggplant", eggplant_harvest, ""),
    ],
    "watermelon": [
        ("SM_Farm_Watermelon_Stage01", "Stage 1 · Sprout", watermelon_stage01, "plot"),
        ("SM_Farm_Watermelon_Stage02", "Stage 2 · Runners creeping", watermelon_stage02, "plot"),
        ("SM_Farm_Watermelon_Stage03", "Stage 3 · Flowers, small fruit", watermelon_stage03, "plot"),
        ("SM_Farm_Watermelon_Stage04", "Stage 4 · Ripe, ready to cut", watermelon_stage04, "plot"),
        ("SM_Farm_Watermelon_Harvest", "Harvested watermelon", watermelon_harvest, ""),
        ("SM_Food_Watermelon_Slice", "Watermelon slice", watermelon_slice, ""),
    ],
    "melon": [
        ("SM_Farm_Melon_Stage01", "Stage 1 · Sprout", melon_stage01, "plot"),
        ("SM_Farm_Melon_Stage02", "Stage 2 · Runners creeping", melon_stage02, "plot"),
        ("SM_Farm_Melon_Stage03", "Stage 3 · Flowers, small fruit", melon_stage03, "plot"),
        ("SM_Farm_Melon_Stage04", "Stage 4 · Ripe, ready to pick", melon_stage04, "plot"),
        ("SM_Farm_Melon_Harvest", "Harvested melon", melon_harvest, ""),
        ("SM_Food_Melon_Slice", "Melon slice", melon_slice, ""),
    ],
    "redcabbage": [
        ("SM_Farm_RedCabbage_Stage01", "Stage 1 · Seedling", recolor(cabbage_stage01), "plot"),
        ("SM_Farm_RedCabbage_Stage02", "Stage 2 · Leafy rosette", recolor(cabbage_stage02), "plot"),
        ("SM_Farm_RedCabbage_Stage03", "Stage 3 · Head forming", recolor(cabbage_stage03), "plot"),
        ("SM_Farm_RedCabbage_Stage04", "Stage 4 · Mature, ready to cut", recolor(cabbage_stage04), "plot"),
        ("SM_Farm_RedCabbage_Harvest", "Harvested red cabbage", recolor(cabbage_harvest), ""),
        ("SM_Food_RedCabbage_Half", "Red cabbage, cut in half", red_cabbage_half, ""),
    ],
    "lettuce": [
        ("SM_Farm_Lettuce_Stage01", "Stage 1 · Sprout", multi(lettuce_stage01), "plot"),
        ("SM_Farm_Lettuce_Stage02", "Stage 2 · Small rosette", multi(lettuce_stage02), "plot"),
        ("SM_Farm_Lettuce_Stage03", "Stage 3 · Loose open head", multi(lettuce_stage03), "plot"),
        ("SM_Farm_Lettuce_Stage04", "Stage 4 · Full head, ready to cut", multi(lettuce_stage04), "plot"),
        ("SM_Farm_Lettuce_Harvest", "Harvested romaine", lettuce_harvest, ""),
    ],
    "springonion": [
        ("SM_Farm_SpringOnion_Stage01", "Stage 1 · Sprout", multi(springonion_stage01, GRID9), "plot"),
        ("SM_Farm_SpringOnion_Stage02", "Stage 2 · Thin tubes", multi(springonion_stage02, GRID9), "plot"),
        ("SM_Farm_SpringOnion_Stage03", "Stage 3 · White shanks showing", multi(springonion_stage03, GRID9), "plot"),
        ("SM_Farm_SpringOnion_Stage04", "Stage 4 · Tall bunch, ready to pull", multi(springonion_stage04, GRID9), "plot"),
        ("SM_Farm_SpringOnion_Harvest", "Harvested bunch", springonion_harvest, ""),
    ],
    "radish": [
        ("SM_Farm_Radish_Stage01", "Stage 1 · Sprout", multi(radish_stage01, GRID9), "plot"),
        ("SM_Farm_Radish_Stage02", "Stage 2 · Small rosette", multi(radish_stage02, GRID9), "plot"),
        ("SM_Farm_Radish_Stage03", "Stage 3 · Red shoulder showing", multi(radish_stage03, GRID9), "plot"),
        ("SM_Farm_Radish_Stage04", "Stage 4 · Ready to pull", multi(radish_stage04, GRID9), "plot"),
        ("SM_Farm_Radish_Harvest", "Harvested radish bunch", radish_harvest, ""),
    ],
    "sweetpotato": [
        ("SM_Farm_SweetPotato_Stage01", "Stage 1 · Rooted slip", sweetpotato_stage01, "plot"),
        ("SM_Farm_SweetPotato_Stage02", "Stage 2 · Trailing runners", sweetpotato_stage02, "plot"),
        ("SM_Farm_SweetPotato_Stage03", "Stage 3 · Vines spreading", sweetpotato_stage03, "plot"),
        ("SM_Farm_SweetPotato_Stage04", "Stage 4 · Tubers showing, ready to dig", sweetpotato_stage04, "plot"),
        ("SM_Farm_SweetPotato_Harvest", "Harvested sweet potato", sweetpotato_harvest, ""),
    ],
    "pumpkin": [
        ("SM_Farm_Pumpkin_Stage01", "Stage 1 · Sprout", pk(pumpkin_stage01), "plot"),
        ("SM_Farm_Pumpkin_Stage02", "Stage 2 · Spreading vine", pk(pumpkin_stage02), "plot"),
        ("SM_Farm_Pumpkin_Stage03", "Stage 3 · Flowers, small green fruit", pk(pumpkin_stage03), "plot"),
        ("SM_Farm_Pumpkin_Stage04", "Stage 4 · Orange, ready to cut", pk(pumpkin_stage04), "plot"),
        ("SM_Farm_Pumpkin_Harvest", "Harvested pumpkin", pumpkin_harvest, ""),
    ],
    "beans": [
        ("SM_Farm_Beans_Stage01", "Stage 1 · Sprout", beans_stage01, "plot"),
        ("SM_Farm_Beans_Stage02", "Stage 2 · Climbing the stake", beans_stage02, "plot+stake"),
        ("SM_Farm_Beans_Stage03", "Stage 3 · Flowering", beans_stage03, "plot+stake"),
        ("SM_Farm_Beans_Stage04", "Stage 4 · Pods, ready to pick", beans_stage04, "plot+stake"),
        ("SM_Farm_Beans_Harvest", "Harvested bean pods", beans_harvest, ""),
    ],
    "corn": [
        ("SM_Farm_Corn_Stage01", "Stage 1 · Sprout", multi(corn_stage01), "plot"),
        ("SM_Farm_Corn_Stage02", "Stage 2 · Leafy stalk", multi(corn_stage02), "plot"),
        ("SM_Farm_Corn_Stage03", "Stage 3 · Tassels and silks", multi(corn_stage03), "plot"),
        ("SM_Farm_Corn_Stage04", "Stage 4 · Ripe ears, ready to pick", multi(corn_stage04), "plot"),
        ("SM_Farm_Corn_Harvest", "Harvested corn ear", corn_harvest, ""),
    ],
    "champignon": shroom_rows('champignon', "Harvested champignons"),
    "porcini": shroom_rows('porcini', "Harvested porcini"),
    "chanterelle": shroom_rows('chanterelle', "Harvested chanterelles"),
    "truffle": [
        ("SM_Farm_Truffle_DigSpot", "Dig spot under an oak", truffle_spot, "ground"),
        ("SM_Farm_Truffle_Dug", "Dug up, truffle showing", truffle_dug, "ground"),
        ("SM_Food_Truffle_Black", "Black truffle", truffle_harvest, ""),
    ],
    "vanilla": [
        ("SM_Farm_Vanilla_Stage01", "Stage 1 · Rooted cutting", vanilla_stage01, "plot+stake"),
        ("SM_Farm_Vanilla_Stage02", "Stage 2 · Climbing vine", vanilla_stage02, "plot+stake"),
        ("SM_Farm_Vanilla_Stage03", "Stage 3 · Looped vine in flower", vanilla_stage03, "plot+stake"),
        ("SM_Farm_Vanilla_Stage04", "Stage 4 · Green pods, ready to pick", vanilla_stage04, "plot+stake"),
        ("SM_Farm_Vanilla_Harvest", "Harvested green vanilla pods", vanilla_harvest, ""),
    ],
    "cocoa": [
        ("SM_Farm_Cocoa_Stage01", "Stage 1 · Sapling", cocoa_stage01, "plot"),
        ("SM_Farm_Cocoa_Stage02", "Stage 2 · Young tree", cocoa_stage02, "plot"),
        ("SM_Farm_Cocoa_Stage03", "Stage 3 · Flowers on the trunk", cocoa_stage03, "plot"),
        ("SM_Farm_Cocoa_Stage04", "Stage 4 · Pods, ready to pick", cocoa_stage04, "plot"),
        ("SM_Farm_Cocoa_Harvest", "Harvested cocoa pod", cocoa_harvest, ""),
        ("SM_Food_Cocoa_PodOpened", "Opened pod with beans", cocoa_opened, ""),
    ],
    "wheat": [
        ("SM_Farm_Wheat_Stage01", "Stage 1 · Sprout", multi(wheat_stage01, GRID9), "plot"),
        ("SM_Farm_Wheat_Stage02", "Stage 2 · Green tillers", multi(wheat_stage02, GRID9), "plot"),
        ("SM_Farm_Wheat_Stage03", "Stage 3 · Heading, green ears", multi(wheat_stage03, GRID9), "plot"),
        ("SM_Farm_Wheat_Stage04", "Stage 4 · Golden, ready to cut", multi(wheat_stage04, GRID9), "plot"),
        ("SM_Farm_Wheat_Harvest", "Wheat sheaf", wheat_harvest, ""),
    ],
    "lemon": [
        ("SM_Farm_LemonTree_Stage01", "Stage 1 · Young tree", lemon_stage01, "plot"),
        ("SM_Farm_LemonTree_Stage02", "Stage 2 · Mature, in blossom", lemon_stage02, "plot"),
        ("SM_Farm_LemonTree_Stage03", "Stage 3 · Fruiting, ready to pick", lemon_stage03, "plot"),
        ("SM_Farm_Lemon_Harvest", "Harvested lemon", lemon_harvest, ""),
    ],
    "olive": [
        ("SM_Farm_OliveTree_Stage01", "Stage 1 · Young tree", olive_stage01, "plot"),
        ("SM_Farm_OliveTree_Stage02", "Stage 2 · Mature, in blossom", olive_stage02, "plot"),
        ("SM_Farm_OliveTree_Stage03", "Stage 3 · Fruiting, ready to pick", olive_stage03, "plot"),
        ("SM_Farm_Olive_Harvest", "Harvested olive sprig", olive_harvest, ""),
    ],
    "grapevine": [
        ("SM_Farm_Grapevine_Stage01", "Stage 1 · Rooted cutting", grapevine_stage01, "plot"),
        ("SM_Farm_Grapevine_Stage02", "Stage 2 · Trunk on the wire", grapevine_stage02, "plot+trellis"),
        ("SM_Farm_Grapevine_Stage03", "Stage 3 · Leafy, flowering", grapevine_stage03, "plot+trellis"),
    ],
    "grapevarieties":  # stage 4 and harvested bunch for each variety; stages 1-3 are shared
        [(f"SM_Farm_Grapevine_Stage04_{v[0]}", "Stage 4 · " + v[1], grapevine_ripe(v), "plot+trellis") for v in VARIETIES] +
        [(f"SM_Farm_Grape_{v[0]}_Harvest", v[1].split(" · ")[0] + " bunch", grape_harvest(v), "") for v in VARIETIES],
}
VIEW = {"tomato": (14, 12, False), "cabbage": (30, 24, True), "beet": (24, 20, True), "potato": (20, 16, True), "onion": (18, 14, True), "carrot": (20, 16, True), "rice": (18, 14, True), "basil": (22, 16, True), "cucumber": (14, 12, False), "garlic": (20, 14, True), "pepper": (20, 14, True), "eggplant": (20, 14, True), "watermelon": (24, 18, False), "melon": (24, 18, False), "redcabbage": (30, 24, True), "lettuce": (22, 16, True), "springonion": (18, 14, True), "radish": (22, 16, True), "sweetpotato": (24, 18, False), "pumpkin": (24, 18, False), "beans": (14, 12, False), "corn": (14, 12, False), "champignon": (30, 22, False), "porcini": (30, 22, False), "chanterelle": (30, 22, False), "truffle": (35, 30, False), "vanilla": (14, 12, False), "cocoa": (14, 12, False), "wheat": (18, 14, False), "lemon": (14, 12, False), "olive": (14, 12, False), "grapevine": (12, 10, False), "grapevarieties": (12, 8, False)}
DIRS = {"lemon": "Orchard/Lemon", "olive": "Orchard/Olive", "champignon": "Mushroom/Champignon", "porcini": "Mushroom/Porcini", "chanterelle": "Mushroom/Chanterelle", "grapevarieties": "Grapevine/Varieties", "redcabbage": "RedCabbage", "springonion": "SpringOnion", "sweetpotato": "SweetPotato"}  # close-up elev, line-up elev, frame close-ups on the plant only
SHARED = [("SM_Farm_SoilPlot", "Soil plot 1x1 m", soil_plot), ("SM_Farm_CropStake", "Crop stake", stake),
          ("SM_Farm_PaddyPlot", "Flooded paddy plot 1x1 m", None), ("SM_Farm_VineTrellis", "Vine trellis 1 m module", None),
          ("SM_Farm_MushroomLog", "Mushroom log 86 cm", None)]

def finish(name, d):
    objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    o = bpy.context.active_object; o.name = o.data.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.remove_doubles(threshold=1e-6)
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.02)
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.scene.cursor.location = (0, 0, 0); bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    os.makedirs(d, exist_ok=True)
    base = os.path.join(d, name)
    bpy.ops.wm.save_as_mainfile(filepath=base + ".blend")
    bpy.ops.export_scene.gltf(filepath=base + ".glb", use_selection=True)
    bpy.ops.export_scene.fbx(filepath=base + ".fbx", use_selection=True, mesh_smooth_type='FACE')
    return dict(name=name, tris=sum(len(p.vertices)-2 for p in o.data.polygons),
                dims_m=[round(x, 3) for x in o.dimensions])

def make(name, fn, d, seed):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m = cmats(); fn(m, random.Random(seed)); return finish(name, d)

def append(path, name, loc):
    with bpy.data.libraries.load(path, link=False) as (src, dst): dst.objects = [name]
    o = dst.objects[0]; bpy.context.collection.objects.link(o); o.location = loc; return o

def render(objs, path, elev=14, az=-28, res=(640, 640), scale=1.08):
    sc = bpy.context.scene; bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    ctr = (lo+hi)/2; rad = (hi-lo).length/2
    e, a = math.radians(elev), math.radians(az)
    dv = Vector((math.cos(e)*math.sin(-a), -math.cos(e)*math.cos(a), math.sin(e)))
    cam_d = bpy.data.cameras.new("C"); cam = bpy.data.objects.new("C", cam_d); sc.collection.objects.link(cam)
    cam.location = ctr + dv*max(rad*6, 5); cam.rotation_euler = (-dv).to_track_quat('-Z', 'Y').to_euler()
    cam_d.type = 'ORTHO'; cam_d.clip_start = 0.01; cam_d.clip_end = 1000; sc.camera = cam
    # fit ortho scale to the projected bounding box
    inv = cam.matrix_world.inverted(); bpy.context.view_layer.update(); inv = cam.matrix_world.inverted()
    pp = [inv @ p for p in pts]
    w = max(p.x for p in pp) - min(p.x for p in pp); h = max(p.y for p in pp) - min(p.y for p in pp)
    cx = (max(p.x for p in pp) + min(p.x for p in pp))/2; cy = (max(p.y for p in pp) + min(p.y for p in pp))/2
    cam.location = cam.matrix_world @ Vector((cx, cy, 0))
    aspect = res[0]/res[1]; cam_d.ortho_scale = max(w, h*aspect)*scale
    sun_d = bpy.data.lights.new("S", 'SUN'); sun = bpy.data.objects.new("S", sun_d); sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(45), math.radians(-10), math.radians(-40)); sun_d.energy = 3.5; sun_d.angle = math.radians(12)
    ground = min((o.matrix_world @ Vector(c)).z for o in sc.objects if o.type == 'MESH' for c in o.bound_box)
    ground = max(ground, 0.0)  # parts sunk below the ground (truffle pit, mounds) stay hidden under the catcher
    bpy.ops.mesh.primitive_plane_add(size=50, location=(ctr.x, ctr.y, ground - 0.001)); bpy.context.active_object.is_shadow_catcher = True
    wd = bpy.data.worlds.new("W"); sc.world = wd; wd.use_nodes = True
    wd.node_tree.nodes["Background"].inputs[0].default_value = (0.9, 0.92, 1.0, 1); wd.node_tree.nodes["Background"].inputs[1].default_value = 0.6
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 64
    sc.render.film_transparent = True; sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = 'Standard'; sc.render.image_settings.color_mode = 'RGBA'
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)

if __name__ == "__main__":
    crop, OUT = sys.argv[-2], sys.argv[-1]
    cdir = os.path.join(OUT, DIRS.get(crop, crop.capitalize())); sdir = os.path.join(OUT, "Shared"); pdir = os.path.join(cdir, "Previews")
    os.makedirs(pdir, exist_ok=True)
    later = {"SM_Farm_PaddyPlot": paddy_plot, "SM_Farm_VineTrellis": trellis, "SM_Farm_MushroomLog": mushroom_log}
    shared = [(n, l, fn or later[n]) for n, l, fn in SHARED]
    report = {"shared": [make(n, fn, sdir, 11) | {"label": l} for n, l, fn in shared], crop: []}
    for i, (n, l, fn, plot) in enumerate(CROPS[crop]):
        report[crop].append(make(n, fn, cdir, 100 + i) | {"label": l, "on_plot": plot})
    json.dump(report, open(os.path.join(cdir, "report.json"), "w"), indent=1)
    blend = lambda d, n: os.path.join(d, n + ".blend")
    stages = [r for r in report[crop] if r["on_plot"]]
    support_of = lambda r: "SM_Farm_VineTrellis" if "trellis" in r["on_plot"] else "SM_Farm_MushroomLog" if "log" in r["on_plot"] else "SM_Farm_CropStake"
    needs_stake = lambda r: any(k in r["on_plot"] for k in ("stake", "trellis", "log"))
    plot_of = lambda r: "SM_Farm_PaddyPlot" if "paddy" in r["on_plot"] else "SM_Farm_SoilPlot"
    # close-ups
    for k, r in enumerate(report[crop]):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        small = "Stage01" in r["name"] and r["on_plot"] == "plot"
        gnd = r["on_plot"] == "ground"
        objs = [append(blend(cdir, r["name"]), r["name"], (0, 0, 0.1 if r["on_plot"] and not small and not gnd else 0))]
        if r["on_plot"] and not small and not gnd:
            objs.append(append(blend(sdir, plot_of(r)), plot_of(r), (0, 0, 0)))
            if needs_stake(r): objs.append(append(blend(sdir, support_of(r)), support_of(r), (0, 0, 0.1)))
        frame = objs[:1] if VIEW.get(crop, (0, 0, False))[2] else objs
        render(frame, os.path.join(pdir, f"{k+1}_{r['name']}.png"), scale=1.08 if frame is objs else 1.4, elev=25 if small else VIEW.get(crop, (14, 12))[0])
    # growth line-up at true scale
    bpy.ops.wm.read_factory_settings(use_empty=True); objs = []
    for k, r in enumerate(stages):
        x = k*1.15
        if r["on_plot"] == "ground":
            objs.append(append(blend(cdir, r["name"]), r["name"], (k*0.7, 0, 0))); continue
        objs.append(append(blend(cdir, r["name"]), r["name"], (x, 0, 0.1)))
        objs.append(append(blend(sdir, plot_of(r)), plot_of(r), (x, 0, 0)))
        if needs_stake(r): objs.append(append(blend(sdir, support_of(r)), support_of(r), (x, 0, 0.1)))
    render(objs, os.path.join(pdir, "0_lineup.png"), elev=VIEW.get(crop, (14, 12))[1], az=-12, res=(1600, 640), scale=1.05)
    print(json.dumps(report, indent=1))
