"""Finds surfaces that face the wrong way. Blender draws both sides of a face, Unreal hides the back, so an inside-out cloth or roof tile only shows up in the game.
For every part it shoots rays off both sides of sample faces: the side with free space is the one players see.
Usage: python facing.py <env|farm|crops2|livestock|restaurant|buildings> [part of a mesh name...]
Thin tiles seen from under an eave, twin-layer sheets and the compost heap are known false alarms."""
import collections, importlib, sys
import kit
from kit import np
from mathutils.bvhtree import BVHTree

DIRS = np.random.RandomState(1).normal(size=(14, 3)); DIRS /= np.linalg.norm(DIRS, axis=1, keepdims=True)


def triangles(L, tot):
    end = np.cumsum(tot); start = end - tot
    return np.concatenate([L[start[tot == n][:, None] + np.arange(n)][:, [0, k, k + 1]] for n in np.unique(tot) for k in range(1, n - 1)])


def test(b, reach=2.5):
    """[(part, material, area, free space in front, free space behind)] for every one-sided part of a Build. Space is 0 to 1."""
    V = np.concatenate([i[1] for i in b.items]); at = np.cumsum([0] + [len(i[1]) for i in b.items]); T = [triangles(i[2] + o, i[3]) for i, o in zip(b.items, at)]
    tree = BVHTree.FromPolygons(V.tolist(), np.concatenate(T).tolist(), all_triangles=True); rs = np.random.RandomState(2); reach = min(reach, 1.2 * np.linalg.norm(np.ptp(V, axis=0))); floor = V[:, 2].min() > -.05; out = []
    for j, (item, t) in enumerate(zip(b.items, T)):
        A, B, C = (V[t[:, k]] for k in range(3)); n = np.cross(B - A, C - A); a = np.linalg.norm(n, axis=1)
        if kit.MATS[item[0]].get("two") or a.sum() < 1e-7: continue
        free = [0, 0]; pick = rs.choice(len(t), 24, p=a / a.sum())
        for q in pick:
            w = rs.dirichlet((1, 1, 1)); p = w[0] * A[q] + w[1] * B[q] + w[2] * C[q]; nn = n[q] / a[q]
            for d in DIRS[rs.permutation(14)[:6]]:
                d = d if d @ nn > 0 else -d
                for side, e in enumerate((d, -d)):
                    if d @ nn < .15 or (floor and p[2] + e[2] * reach < -.02): continue
                    free[side] += tree.ray_cast((p + e * 4e-4).tolist(), e.tolist(), reach)[0] is None
        out.append((j, item[0], a.sum() / 2, free[0] / (len(pick) * 6), free[1] / (len(pick) * 6)))
    return out


if __name__ == "__main__":
    mod = importlib.import_module(sys.argv[1])
    for name in mod.REG:
        if sys.argv[2:] and not any(o.lower() in name.lower() for o in sys.argv[2:]): continue
        kit.reset()
        if hasattr(mod, "build"): b = mod.build(name)
        else: b = kit.Build(name, seed=sum(map(ord, name))); mod.REG[name](b)
        r = test(b); bad = collections.Counter()
        for _, mat, area, front, back in r: bad[mat] += area * (back > front + .08)
        total = sum(q[2] for q in r) or 1; print(name, "ok" if sum(bad.values()) < .01 * total else ", ".join(f"{m} {100 * v / total:.0f}%" for m, v in bad.most_common(4) if v > 0), flush=True)
