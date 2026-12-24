"""Compare two runs of Unreal/Content/Python/perf_measure.py: did it get faster, and does it still look the same?

    python tools/perf_compare.py Saved/Perf/L_Valley_before Saved/Perf/L_Valley_after
Needs pillow and numpy. Writes compare.md and one <view>_compare.png (before, after, difference x8) into the second folder.
Leaves sway and clouds move, so two runs of the same game differ a little: compare "before" with a second "before" first and read the numbers against that.
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image


def picture(path):
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.int16)


def soften(p, n=8):
    """Average over n x n pixels, so moving leaves and film grain don't count but colour, light and missing things do."""
    h, w = p.shape[0] // n * n, p.shape[1] // n * n
    return p[:h, :w].reshape(h // n, n, w // n, n, 3).mean((1, 3))


def main(before, after):
    before, after = pathlib.Path(before), pathlib.Path(after)
    a, b = (json.loads((d / "result.json").read_text(encoding="utf-8")) for d in (before, after))
    changed = {k: (v, b["settings"].get(k)) for k, v in a["settings"].items() if v != b["settings"].get(k)}
    lines = [f"# {b.get('map')}: {a['name']} against {b['name']}", ""]
    if changed:
        lines += ["**Quality settings differ between the runs:** " + ", ".join(f"{k} {x} to {y}" for k, (x, y) in changed.items()), ""]
    lines += ["| View | FPS before | FPS after | Graphics card ms | 95% under ms | Picture: mean change | Picture: areas that changed |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for view, old in a["views"].items():
        new, mean, areas = b["views"].get(view), "-", "-"
        if not new:
            continue
        files = before / f"{view}.png", after / f"{view}.png"
        if all(f.is_file() for f in files):
            p, q = map(picture, files)
            if p.shape == q.shape:
                diff = np.abs(soften(p) - soften(q)).max(2)
                mean, areas = f"{diff.mean():.2f} of 255", f"{(diff > 10).mean():.1%}"
                loud = np.clip(np.abs(p - q) * 8, 0, 255)
                Image.fromarray(np.concatenate([p, q, loud], 1).astype(np.uint8)).save(after / f"{view}_compare.png")
            else:
                mean = "sizes differ"
        lines.append(f"| {view} | {old.get('fps')} | {new.get('fps')} | {old.get('gpu', '-')} to {new.get('gpu', '-')} | {old.get('p95')} to {new.get('p95')} | {mean} | {areas} |")
    text = "\n".join(lines) + "\n"
    (after / "compare.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
