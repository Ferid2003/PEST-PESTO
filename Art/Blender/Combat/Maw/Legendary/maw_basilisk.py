"""MAW 03 'BASILISK' — legendary skin for the Maw shotgun.
Same geometry, parts and pivots as Maw (so every Maw animation still fits), re-themed:
polished gilded gold over enamel-green steel, ivory inlays, and a basil-green glow.
Run: python Art/Blender/Combat/Maw/Legendary/maw_basilisk.py   -> Maw/Legendary/MawBasilisk.blend, glb, fbx, textures."""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1]/"Source"/"maw.py"
code = open(SRC).read()
code = code.replace("OUTDIR = Path(__file__).resolve().parents[1]", f"OUTDIR = Path({str(Path(__file__).resolve().parent)!r})")
code = code.replace("NAME, NUMBER = 'Maw', '03'", "NAME, NUMBER = 'MawBasilisk', '03'")
# swap the theme just before the kit finishes the model (THEME is only read by kit_finish.py)
fin = 'exec(compile(open(KIT/"kit_finish.py").read(), "kit_finish.py", "exec"))'
assert fin in code
code = code.replace(fin, '''THEME = dict(tiles={black:(14,26,22), steel:(22,58,46), iron:(46,74,62), bright:(150,170,150), red:(176,128,44), wine:(70,46,18),
                    gold:(214,160,62), hide:(58,40,24), bone:(226,214,186), meat:(30,72,40), copper:(196,132,58)},
             glow=[(.42,1,.22),(.78,1,.46),(.12,.6,.06),(.55,1,.3)], ink=(0xFB,0xD0,0x6A), wear=.75, power=1.15)
''' + fin)
exec(compile(code, str(SRC), "exec"), {"__file__": str(SRC), "__name__": "__main__"})
