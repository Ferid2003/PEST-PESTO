"""Soft Ink building parts: plaster walls with openings, tiled roofs, windows, doors, paving, pergola, chimneys."""
from kit import *
from env import plank, nail, stone, tube, barrel, pot, geranium, leafy, limb, bucket


# ------------------------------------------------------------------ walls
def wall(b, a, c, z0, z1, t=.30, opens=(), mat="Plaster", inner=None, ends=(True, True), cap=True, top=None):
    """Plaster wall from a to c (plan points). The outside is on the right-hand side walking from a to c.
    opens: (u0, u1, v0, v1, arch) in metres along the wall and above z0. top(u) optionally shapes the upper edge (gables)."""
    a, c = np.array(a, float), np.array(c, float); L = np.linalg.norm(c - a); d = (c - a) / L; n = np.array([d[1], -d[0]]); H = z1 - z0; inner = inner or mat
    cut = lambda lo, hi, xs: sorted({round(x, 4) for x in [lo, hi, *xs] if lo <= x <= hi}); U = cut(0, L, [q for o in opens for q in o[:2]]); W = cut(0, H, [q for o in opens for q in o[2:4]])
    def fine(xs, s):
        r = [xs[0]]
        for p, q in zip(xs, xs[1:]): k = max(1, int(math.ceil((q - p) / s))); r += [p + (q - p) * (i + 1) / k for i in range(k)]
        return r
    U, W = fine(U, .62), fine(W, .62); hole = lambda u, v: any(o[0] < u < o[1] and o[2] < v < o[3] for o in opens); hi = lambda u, v: v if top is None or v < H - 1e-4 else top(u)
    def pt(u, v, s):
        q = a + d * u; return [q[0] + n[0] * s, q[1] + n[1] * s, z0 + v]
    for side, m in ((1, mat), (-1, inner)):
        V, F, UV, idx = [], [], [], {}
        def vid(i, j):
            if (i, j) not in idx:
                u, v = U[i], hi(U[i], W[j]); idx[i, j] = len(V); edge = any(abs(u - o[0]) < 1e-3 or abs(u - o[1]) < 1e-3 or abs(v - o[2]) < 1e-3 or abs(v - o[3]) < 1e-3 for o in opens) or i in (0, len(U) - 1)
                p = pt(u, v, side * t / 2); k = 0 if edge else (noise(np.array([p]) * 1.0, .9, 3)[0] - .5) * .030; V.append([p[0] + n[0] * side * k, p[1] + n[1] * side * k, p[2]])
            return idx[i, j]
        for i in range(len(U) - 1):
            for j in range(len(W) - 1):
                if hole((U[i] + U[i + 1]) / 2, (W[j] + W[j + 1]) / 2): continue
                q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; q = q if side > 0 else q[::-1]; F.append([vid(*k) for k in q]); UV += [(U[k[0]], W[k[1]]) for k in q]
        b.add(Prim(V, F, UV, angle=50), m, b=.8)
    def strip(p, q, mm=mat, flip=True):
        P = [pt(*p, t / 2), pt(*q, t / 2), pt(*q, -t / 2), pt(*p, -t / 2)]; l = math.dist(p, q); f = [0, 1, 2, 3]; uv = [(0, 0), (l, 0), (l, t), (0, t)]; b.add(Prim(P, [f[::-1] if flip else f], uv[::-1] if flip else uv), mm, b=.8)
    if cap:
        for i in range(len(U) - 1): strip((U[i], hi(U[i], H)), (U[i + 1], hi(U[i + 1], H)), flip=False)
    # set 4 mm in, so the end never shares a plane with the next wall's face
    if ends[0]: strip((.004, hi(0, H)), (.004, 0))
    if ends[1]: strip((L - .004, 0), (L - .004, hi(L, H)))
    for o in opens:
        u0, u1, v0, v1 = o[:4]; arch = len(o) > 4 and o[4]; strip((u0, v0), (u0, v1)); strip((u1, v1), (u1, v0)); strip((u1, v0), (u0, v0))
        if not arch: strip((u0, v1), (u1, v1))
        else:                                                        # fill the corners above the arch
            R = (u1 - u0) / 2; cu = (u0 + u1) / 2; sv = v1 - R; A = [(cu - R * math.cos(k), sv + R * math.sin(k)) for k in np.linspace(0, pi, 17)]
            for side in (1, -1):
                m = mat if side > 0 else inner
                for i in range(16):
                    (p0, q0), (p1, q1) = A[i], A[i + 1]; P = [(p0, q0), (p1, q1), (p1, v1), (p0, v1)]
                    if q0 >= v1 - 1e-6: P = [P[0], P[1], P[2]]
                    if q1 >= v1 - 1e-6: P = [P[0], P[1], P[3]] if len(P) == 4 else P
                    f = list(range(len(P))); b.add(Prim([pt(*k, side * t / 2) for k in P], [f if side > 0 else f[::-1]], [(k[0], k[1]) for k in (P if side > 0 else P[::-1])]), m, b=.8)
            for i in range(16): strip(A[i], A[i + 1])
    return dict(o=a, d=d, n=n, z=z0, t=t)


def on(w, u, v, out=0.):
    """Frame on the outside face of a wall: X along the wall, Y into the wall, Z up."""
    q = w["o"] + w["d"] * u + w["n"] * (w["t"] / 2 + out); return frame((q[0], q[1], w["z"] + v), (*w["d"], 0), (*-w["n"], 0), (0, 0, 1))


def plinth(b, a, c, z, h=.55, t=.12, mat="Limestone", skip=()):
    """Two or three courses of worn stone along the foot of a wall. Stands proud of the outside (right-hand) face."""
    a, c = np.array(a, float), np.array(c, float); L = np.linalg.norm(c - a); d = (c - a) / L; n = np.array([d[1], -d[0]]); r = b.r; k = max(1, round(h / .24)); M = frame((a[0], a[1], z), (*d, 0), (*-n, 0), (0, 0, 1))
    with b.push(M):
        for j in range(k):
            u = -r.uniform(0, .25)
            while u < L:
                l = r.uniform(.30, .62); u0, u1 = max(u, -.02), min(u + l, L + .02); u += l
                if u1 - u0 < .08 or any(s0 - .02 < (u0 + u1) / 2 < s1 + .02 for s0, s1 in skip): continue
                b.add(stone(u1 - u0 - .008, t + .10 + r.uniform(-.015, .02), h / k * 1.01, r.randint(0, 999), 3, .16, .05), mat, T((u0 + u1) / 2, .05 - t / 2, j * h / k))


def quoins(b, x, y, z0, z1, sx, sy, mat="Limestone", s=.42):
    """Corner stones, long and short by turns. sx, sy: outward signs of the corner."""
    z, i = z0, 0; b.add(box(.33, .33, z1 - z0, .01), "Mortar", T(x - sx * .172, y - sy * .172, z0))
    while z < z1 - .05:
        h = min(b.r.uniform(.27, .34), z1 - z); l0, l1 = (s, s * .62) if i % 2 else (s * .62, s); b.add(stone(l0, l1, h - .008, b.r.randint(0, 999), 4, .12, .035), mat, T(x - sx * (l0 / 2 - .035), y - sy * (l1 / 2 - .035), z)); z += h; i += 1


# ------------------------------------------------------------------ openings
def voussoirs(b, M, R, th=.24, depth=.14, n=11, mat="Limestone", legs=0.):
    """Stone arch ring around an opening of radius R; the frame origin is the arch centre. legs = jamb height below it."""
    with b.push(M):
        for i in range(n):
            a = (i + .5) * 180 / n; key = i == n // 2; q = stone((R + th / 2) * pi / n * 1.0, depth + (.04 if key else 0), th * (1.22 if key else 1), b.r.randint(0, 999), 4, .10, .03); b.add(q, mat, RY(-(a - 90)) @ T(0, -depth * .2 - (.015 if key else 0), R))
        if legs:
            k = max(1, round(legs / .34))
            for s in (-1, 1):
                for j in range(k): w = th * (1.25 if j % 2 else .95); b.add(stone(w, depth, legs / k - .006, b.r.randint(0, 999), 4, .10, .03), mat, T(s * (R + w / 2), -depth * .2, -legs + j * legs / k))


def shutter(b, w, h, M, mat="PaintGreen"):
    """Louvred leaf; the hinge edge is at the origin and the leaf runs along +X."""
    with b.push(M):
        s = .055; t = .036
        for x in (s / 2, w - s / 2): b.add(box(s, t, h, .006), mat, T(x, 0, 0))
        for z in (0, h * .5 - s / 2, h - s): b.add(box(w - 2 * s + .004, t * .94, s, .005), mat, T(w / 2, 0, z))
        for z0, z1 in ((s, h * .5 - s / 2), (h * .5 + s / 2, h - s)):
            n = max(3, int((z1 - z0) / .062))
            for i in range(n): b.add(box(w - 2 * s, .042, .009, .003), mat, T(w / 2, 0, z0 + (i + .5) * (z1 - z0) / n) @ RX(-38))
        for z in (.16, h - .16): b.add(box(w * .62, .008, .030, .003), "Iron", T(w * .30, -t / 2 - .003, z)); b.add(tube([(0, -.012, z - .03), (0, -.012, z + .06)], .011, 7), "Iron")


def window(b, w, u, v, W=1.0, H=1.4, shut=True, mat="PaintGreen", box_=False, frame_="Oak", lintel="stone", ang=None, back=.16):
    """Casement window for an opening centred at u with its sill at v."""
    with b.push(on(w, u, v)):
        f = .062
        for s in (-1, 1): b.add(box(f, .07, H, .006), frame_, T(s * (W / 2 - f / 2), back, 0))
        for z in (0, H - f): b.add(box(W, .07, f, .006), frame_, T(0, back, z))
        b.add(box(.07, .06, H - .02, .006), frame_, T(0, back - .012, .01))
        for s in (-1, 1):
            for z in (H * .36, H * .68): b.add(box(W / 2 - f, .034, .026, .004), frame_, T(s * W / 4, back, z))
        b.add(box(W - .04, .012, H - .04, .002), "GlassPane", T(0, back + .012, .02)); b.add(box(W - .04, .004, H - .04, .001), "GlassDay", T(0, back + .022, .02))
        for s in (-1, 1): b.add(box(.10, .03, H + .16, .006), frame_, T(s * (W / 2 + .03), .30, -.06)); b.add(box(.022, .012, H - .1, .002), frame_, T(0 if s < 0 else 0, back + .032, .05))
        for z in (H * .36, H * .68): b.add(box(W - .1, .012, .022, .002), frame_, T(0, back + .032, z))
        b.add(box(W + .22, .035, .10, .006), frame_, T(0, .30, H - .02)); b.add(box(W + .30, .13, .045, .008), frame_, T(0, .335, -.05)); b.add(stone(W + .34, .34, .11, b.r.randint(0, 99), 4, .10, .03), "Limestone", T(0, -.03, -.115))
        if lintel == "stone":
            k = 5
            for i in range(k): x = (i - (k - 1) / 2) * (W + .28) / k; b.add(stone((W + .28) / k - .005, .13, .22 + (.05 if i == k // 2 else 0), b.r.randint(0, 99), 4, .10, .03), "Limestone", T(x, -.022 - (.02 if i == k // 2 else 0), H + .005) @ RY((i - (k - 1) / 2) * 2.4))
        elif lintel == "wood": plank(b, W + .44, .16, .17, "Chestnut", T(0, .04, H), .006, .012)
        if shut:
            for s in (-1, 1): a = (ang if ang is not None else b.r.uniform(4, 13)); shutter(b, W / 2 + .02, H + .02, T(s * (W / 2 + .045), -.035, -.01) @ (RZ(-a) if s > 0 else RZ(180 + a)), mat)
        if box_:
            with b.push(T(0, -.27, -.07)): planter(b, W + .06)


def planter(b, L, mat="PaintGreen", w=.20, h=.19, flower=9, n=None):
    for s in (-1, 1): plank(b, L, .018, h, mat, T(0, s * w / 2, 0), .002, .005); b.add(box(.018, w, h, .005), mat, T(s * (L / 2 - .01), 0, 0))
    b.add(box(L - .03, w - .02, .02, .003), "Soil", T(0, 0, h - .05)); r = b.r; m = int(L * 26)
    for i in range(m):
        x = r.uniform(-L / 2 + .05, L / 2 - .05); s = r.uniform(.10, .15); q = r.uniform(-1, 1); leafy(b, leafcard(s, s, 8, .3, 2, .1), T(x, q * w * .7, h - .02 + r.uniform(0, .13)) @ RZ(r.uniform(-60, 60)) @ RX(35 * -np.sign(q) + r.uniform(-20, 20)), (x, 0, h - .15), .4, .7, r.uniform(.3, 1))
    for i in range(int(L * 11)):
        x = r.uniform(-L / 2 + .06, L / 2 - .06); y = r.uniform(-w * .75, w * .5)
        for k in range(2): leafy(b, leafcard(.15, .17, flower, .05, 2), T(x, y, h + .02 + r.uniform(0, .10)) @ RX(-y * 90) @ RZ(k * 90 + r.uniform(0, 40)), (x, 0, h - .1), .4, .6, r.uniform(.6, 1))


def door(b, w, u, W=1.2, H=2.2, arch=False, mat="PaintGreen", surround=True, v=0., back=.14, step=True, open_=0, lintel=True):
    """Boarded door with iron straps. H is the full opening height (arch included)."""
    R = W / 2; sp = H - R if arch else H; n = max(4, round(W / .16))
    with b.push(on(w, u, v)):
        with b.push(T(-W / 2, back, 0) @ RZ(open_) @ T(W / 2, 0, 0)):
            for i in range(n):
                x = -W / 2 + (i + .5) * W / n; h = sp + (math.sqrt(max(0, R * R - x * x)) if arch else 0) - .02; q = box(W / n - .006, .046, h, .006, 4)
                if arch:                                               # shear the board top to follow the curve
                    f = lambda V, x=x, h=h: np.stack([V[:, 0], V[:, 1], np.where(V[:, 2] > h - .03, np.minimum(V[:, 2], 9) + np.array([math.sqrt(max(0, R * R - min(R, abs(x + k)) ** 2)) for k in V[:, 0]]) - math.sqrt(max(0, R * R - x * x)), V[:, 2])], 1); q.warp(f)
                b.add(q, mat, T(x, 0, .012))
            for z in (.28, sp * .52, sp - .14 if arch else H - .34): b.add(box(W * .84, .010, .052, .004), "Iron", T(-W * .05, -.028, z)); [b.add(lathe([(.012, 0), (.009, .007), (.002, .009)], 7), "Iron", T(-W * .42 + k * W * .15, -.033, z + .026) @ RX(90)) for k in range(6)]
            b.add(lathe([(.030, 0), (.030, .008), (.012, .014), (.012, .040), (.026, .050), (.030, .066), (.020, .080), (.002, .084)], 14), "Brass", T(W * .36, -.024, 1.02) @ RX(90))
        if surround and arch: voussoirs(b, T(0, 0, sp), R, .25, .16, 11, legs=sp)
        elif surround:
            k = 6
            for s in (-1, 1):
                for j in range(k): x = .22 if j % 2 else .30; b.add(stone(x, .15, H / k - .006, b.r.randint(0, 99), 4, .10, .03), "Limestone", T(s * (W / 2 + x / 2), .0, j * H / k))
            if lintel: b.add(stone(W + .66, .19, .27, 5, 5, .08, .03), "Limestone", T(0, -.005, H + .002))
        if step: b.add(stone(W + .5, .52, .16, b.r.randint(0, 99), 5, .10, .03), "Limestone", T(0, -.24, -.10)); b.add(box(W, .30, .04, .006), "Limestone", T(0, .14, -.02))


# ------------------------------------------------------------------ roofs
def slope(b, A, B, C, D, w=.20, L=.42, dirt=0., fascia=True):
    """Tiled roof plane. A-B is the eave, D-C the ridge (above A and B). C and D may coincide (hip end)."""
    A, B, C, D = (np.array(p, float) for p in (A, B, C, D)); r = b.r; ex = (B - A) / np.linalg.norm(B - A); LE = np.linalg.norm(B - A); up = D - A; up = up - ex * (up @ ex); HS = np.linalg.norm(up); ey = up / HS; ez = np.cross(ex, ey); M = frame(A, ex, ey, ez)
    if ez[2] < 0: return slope(b, B, A, D, C, w, L, dirt, fascia)
    l1 = (D - A) @ ex; r1 = LE + (C - B) @ ex; lo = lambda s: l1 * s / HS; hi = lambda s: LE + (r1 - LE) * s / HS
    with b.push(M):
        P = [(0, 0, -.02), (LE, 0, -.02), (r1, HS, -.02), (l1, HS, -.02)]; P = P[:3] if abs(r1 - l1) < .01 else P; f = list(range(len(P))); uv = [(p[0], p[1]) for p in P]; b.add(Prim(P, [f], uv), "RoofTile", b=.05, dirt=.85)
        Q = [(p[0], p[1], -.075) for p in P]; b.add(Prim(Q, [f[::-1]], [(p[1], p[0]) for p in Q[::-1]]), "Chestnut", b=.4); b.add(box(LE, .03, .10, .006), "Chestnut", T(LE / 2, .012, -.11))
        step = L * .80; nr = max(1, round(HS / step)); step = HS / nr; ny = max(1, round(LE / (w * 1.12))); wy = LE / ny; cov = [barrel(step * 1.24, wy * .82, taper=k) for k in (.80, .84, .88)]; pan = barrel(step * 1.24, wy * .82, taper=.84, seg=4, lip_=False).flip()
        for j in range(nr):
            s = j * step; mid = s + step * .4
            for i in range(ny + 1):
                x = i * wy
                if lo(mid) + wy * .1 <= x <= hi(mid) - wy * .1 or (abs(l1) < .01 and i == 0) or (abs(r1 - LE) < .01 and i == ny): b.add(r.choice(cov), "RoofTile", T(x, s - .05 + r.uniform(-.013, .013), .030) @ RZ(-90) @ RY(2.6) @ RX(r.uniform(-3, 3)) @ RZ(r.uniform(-1.5, 1.5)), dirt=r.uniform(0, .30) + dirt)
                xm = x + wy / 2
                if i < ny and lo(mid) + wy * .3 <= xm <= hi(mid) - wy * .3: b.add(pan, "RoofTile", T(xm, s - .035, .042) @ RZ(-90) @ RX(180) @ RY(-2), dirt=.45)
        if fascia:                                                     # rafter tails under the eave
            for i in range(max(2, round(LE / .62)) + 1): x = min(max(i * LE / max(2, round(LE / .62)), max(.08, lo(.66) + .10)), min(LE - .08, hi(.66) - .10)); plank(b, .085, .62, .115, "Chestnut", T(x, .34, -.20), .002, .012)


def ridge(b, p, q, w=.25):
    p, q = np.array(p, float), np.array(q, float); L = np.linalg.norm(q - p)
    if L < .01: return                                              # a pointed roof has no ridge
    d = (q - p) / L
    if d[2] > 0: p, q, d = q, p, -d                                 # lay from the top down
    y = np.cross([0, 0, 1.], d); y /= np.linalg.norm(y); M = frame(p, d, y, np.cross(d, y)); n = max(1, round(L / .36)); t = barrel(L / n * 1.18, w)
    for i in range(n): b.add(t, "RoofTile", M @ T((i + 1) * L / n + .03, 0, .035) @ RY(2.4) @ RX(b.r.uniform(-3, 3)), dirt=b.r.uniform(0, .25))


def roof(b, x, y, z, w, d, h, hip=.58, over=.48, along=None):
    """Hip roof over a w x d plan (the ridge runs along X, or along Y when along='y'). hip = ridge length / eave length, 1 = gable."""
    if along == "y":
        with b.push(T(x, y, 0) @ RZ(90)): return roof(b, 0, 0, z, d, w, h, hip, over)
    W, D = w / 2 + over, d / 2 + over; e = z - over * h / (d / 2) * .55; a, b_, c, e0 = [(x + i * W, y + j * D, e) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; k = W * hip; l, r = (x - k, y, z + h), (x + k, y, z + h)
    slope(b, a, b_, r, l); slope(b, c, e0, l, r); ridge(b, l, r)
    if hip < .98:
        slope(b, b_, c, r, r); slope(b, e0, a, l, l)
        for p, q in ((a, l), (e0, l), (b_, r), (c, r)): ridge(b, q, p)


def chimney(b, x, y, z0, z1, s=.62, mat="Plaster"):
    r = b.r; b.add(box(s, s, z1 - z0, .035, 4), mat, T(x, y, z0), b=.8); b.add(stone(s + .20, s + .20, .12, 3, 5, .08, .03), "Limestone", T(x, y, z1 - .05))
    for i in (-1, 1):
        for j in (-1, 1): b.add(stone(.13, .13, .24, r.randint(0, 99), 3, .15, .05), "RoofTile", T(x + i * (s / 2 - .06), y + j * (s / 2 - .06), z1 + .06))
    with b.push(T(x, y, z1 + .50)):
        for sg in (0, 180): slope(b, *[(RZ(sg) @ np.array([*p, 1.]))[:3] for p in ((-s * .72, -s * .72, -.20), (s * .72, -s * .72, -.20), (s * .72, 0, .06), (-s * .72, 0, .06))], w=.16, L=.32, fascia=False)
        ridge(b, (-s * .72, 0, .06), (s * .72, 0, .06), .18)


# ------------------------------------------------------------------ ground, fittings
def paving(b, x, y, z, w, d, seed=3, s=(.42, .86), mat="Paving", hole=None, gap=.014):
    """Flagstones in broken courses, slightly uneven, on a mortar bed. z is the walking surface."""
    r = random.Random(seed); b.add(box(w, d, .10, .02), "Mortar", T(x, y, z - .125), dirt=.35); v = -d / 2
    while v < d / 2 - .02:
        h = min(r.uniform(*s) * .82, d / 2 - v); h = d / 2 - v if d / 2 - v - h < .22 else h; u = -w / 2
        while u < w / 2 - .02:
            l = min(r.uniform(*s) * 1.18, w / 2 - u); l = w / 2 - u if w / 2 - u - l < .25 else l
            if not (hole and hole(x + u + l / 2, y + v + h / 2)): b.add(box(l - gap, h - gap, .07, .013), mat, T(x + u + l / 2, y + v + h / 2, z - .07 + r.uniform(-.006, .004)) @ RX(r.uniform(-.35, .35)) @ RY(r.uniform(-.35, .35)), b=r.random(), dirt=r.uniform(0, .16), wear=.7)
            u += l
        v += h


def lantern(b, M, s=1.0):
    """Wall lantern: bracket, brass cage, warm glass. Origin on the wall, X sideways, -Y out."""
    with b.push(M @ S(s)):
        b.add(lathe([(.055, 0), (.055, .012), (.030, .022)], 14), "Iron", RX(90)); b.add(tube([(0, 0, 0), (0, -.13, .10), (0, -.24, .12), (0, -.28, .06), (0, -.28, .02)], .011, 7), "Iron")
        with b.push(T(0, -.28, -.36)):
            b.add(lathe([(.002, .36), (.02, .35), (.04, .32), (.115, .27), (.118, .255), (.09, .25)][::-1], 6, 20, cap=False), "Iron"); b.add(lathe([(.03, -.02), (.075, .0), (.078, .018), (.07, .02)], 6, 20), "Iron"); b.add(lathe([(.066, .02), (.092, .25)], 6, 20, cap=False), "LampGlow")
            for i in range(6): a = i * pi / 3; b.add(tube([(.071 * math.cos(a), .071 * math.sin(a), .015), (.098 * math.cos(a), .098 * math.sin(a), .255)], .0055, 5), "Brass")


def bulbs(b, p, q, sag=.45, n=9):
    p, q = np.array(p, float), np.array(q, float); P = [p + (q - p) * t - [0, 0, sag * 4 * t * (1 - t)] for t in np.linspace(0, 1, n * 2 + 1)]; b.add(tube(P, .0065, 5, False), "Cable")
    for i in range(1, n * 2, 2): b.add(lathe([(.012, 0), (.014, -.03)][::-1], 7), "Iron", T(*P[i])); b.add(lathe([(.004, -.115), (.026, -.095), (.032, -.070), (.022, -.040), (.012, -.03)], 9, 80, cap=False), "LampGlow", T(*P[i]))


def grapes(b, M, s=1., mat="Grape"):
    if mat not in MATS: MATS[mat] = dict(MATS["Tomato"], tint="#5B2E5E", wear="#8A5A8E", grime="#7E8A4A")
    p = lathe([(.001, -.012), (.0085, -.0085), (.012, 0), (.0085, .0085), (.001, .012)], 7, 90, cap=False); r = b.r
    with b.push(M @ S(s)):
        for i in range(34): t = i / 34; a = i * 2.4; q = .045 * (1 - t) ** .6 + .004; b.add(p, mat, T(q * math.cos(a), q * math.sin(a), -.02 - t * .17), dirt=r.choice([0, 0, .3]))


def vine(b, x0, x1, y0, y1, z, n, hang=.25):
    """Leaf canopy over a pergola."""
    r = b.r
    for i in range(n):
        x, y = r.uniform(x0, x1), r.uniform(y0, y1)
        if noise(np.array([[x, y, 0]]), .55, 7)[0] < r.uniform(.02, .40): continue
        s = r.uniform(.24, .40); low = r.random() < .22; leafy(b, leafcard(s, s, 15, r.uniform(-.1, .4), 2, .10), T(x, y, z + r.uniform(-.04, .20) - (r.uniform(0, hang) if low else 0)) @ RZ(r.uniform(0, 360)) @ RX(-r.uniform(35, 85)), (x, y, z - .9), .6, .75, r.uniform(.2, 1))
    for i in range(n // 55): grapes(b, T(r.uniform(x0, x1), r.uniform(y0, y1), z - .06), 1.25)


def chair(b, M, mat="PaintGreen", seat="Straw"):
    """Rush-seated trattoria chair, seat 46 cm, facing -Y."""
    with b.push(M):
        for s in (-1, 1):
            b.add(tube([(s * .185, .17, 0), (s * .185, .18, .45), (s * .180, .225, .90)], [.017, .019, .014], 9), mat); b.add(tube([(s * .19, -.18, 0), (s * .19, -.18, .455)], [.015, .019], 9), mat)
            for z in (.16, .30): b.add(tube([(s * .188, -.18, z), (s * .185, .172, z)], .010, 7), mat)
        for z in (.20, .34): b.add(tube([(-.19, -.18, z), (.19, -.18, z)], .010, 7), mat)
        for z, y, h in ((.80, .213, .085), (.665, .199, .055), (.545, .188, .055)): b.add(box(.36, .016, h, .006, 6).warp(lambda V: V + np.stack([V[:, 0] * 0, .035 * (1 - (V[:, 0] / .18) ** 2), V[:, 0] * 0], 1)), mat, T(0, y - .004, z))
        for k in range(4):                                             # woven seat in four triangles
            with b.push(T(0, -.004, .452) @ RZ(90 * k)):
                for i in range(6): t = i / 6; q = .195 * (1 - t); b.add(tube([(-q, -q, .004), (0, -q, .012 - .012 * t), (q, -q, .004)], .0165, 6), seat, b=b.r.uniform(.3, 1))


def table(b, M, r=.42, cloth=True, square=None, setting=True):
    """Bistro table 75 cm high with a draped check cloth."""
    with b.push(M):
        b.add(lathe([(.035, .06), (.030, .10), (.045, .20), (.030, .32), (.034, .55), (.060, .70)], 14), "Iron")
        for i in range(4): b.add(tube([(0, 0, .13), (.13, 0, .11), (.25, 0, .035), (.30, 0, .014)], [.022, .02, .018, .022], 8), "Iron", RZ(45 + i * 90))
        q = square / 2 if square else r; b.add(box(2 * q, 2 * q, .03, .01) if square else lathe([(r - .01, 0), (r, .008), (r, .024), (r - .008, .03)], 36), "Oak", T(0, 0, .715))
        if cloth:
            n = 72; R = []; UV = []
            for j, (k, dz) in enumerate(((.02, .752), (.5, .752), (.96, .752), (1.02, .744), (1.05, .70), (1.07, .63), (1.10, .52))):
                row = []
                for i in range(n):
                    a = i * 2 * pi / n; e = q * (1 / max(abs(math.cos(a)), abs(math.sin(a))) if square else 1); e = min(e, q * 1.34) if square else e; f = max(0, (j - 3) / 3); w = 1 + f * .055 * math.sin(a * 12 + 1.3 * math.sin(a * 3)); drop = .045 * f * (math.cos(a * 4) if square else math.sin(a * 5)); row.append((e * k * w * math.cos(a), e * k * w * math.sin(a), dz - drop))
                R.append(row)
            R = np.array(R); g = grid(R, closed_u=True, angle=180, flip=True); A = np.arange(n) * 2 * pi / n; ln = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(R, axis=0), axis=2).mean(1))]); uv = np.stack([np.cos(A)[None] * ln[:, None], np.sin(A)[None] * ln[:, None]], -1).reshape(-1, 2)
            if square: uv = np.stack([np.cos(A)[None] * ln[:, None] * np.minimum(1 / np.maximum(np.abs(np.cos(A)), np.abs(np.sin(A))), 1.34), np.sin(A)[None] * ln[:, None] * np.minimum(1 / np.maximum(np.abs(np.cos(A)), np.abs(np.sin(A))), 1.34)], -1).reshape(-1, 2)
            g.UV = uv[g.L]; b.add(g, "ClothCheck", uvrand=False)
        if setting:
            for i in range(2 if r < .5 else 4):
                with b.push(RZ(i * (180 if r < .5 else 90)) @ T(0, -q * .60, .754)): b.add(lathe([(.07, 0), (.085, .004), (.122, .016), (.124, .019), (.118, .018), (.082, .008), (.001, .007)], 26, cap=False), "Ceramic"); b.add(lathe([(.03, 0), (.032, .004), (.028, .1), (.030, .102), (.026, .10), (.028, .01)][:3], 12), "GlassPane", T(.15, .05, 0))
            pot(b.push(T(0, .02, .754)) or b, .055, .085); geranium_small(b, .075); b.pop()


def geranium_small(b, z):
    for i in range(12): a = i * 137; leafy(b, leafcard(.07, .08, 3, .4, 2, .1), RZ(a) @ T(0, .02, z) @ RX(-30 - 20 * (i % 3)), (0, 0, z - .02), .4, .7, b.r.uniform(.4, 1))


def wainscot(b, a, c, z, skip=(), h=1.02, mat="PaintSage"):
    """Painted boards with a cap rail along the inside of a wall. The room is on the left-hand side walking from a to c; skip = [(u0, u1)] openings."""
    a, c = np.array(a, float), np.array(c, float); L = np.linalg.norm(c - a); d = (c - a) / L; n = np.array([-d[1], d[0]]); u = 0.; runs = []
    for s0, s1 in sorted(skip): runs.append((u, s0)); u = s1
    runs.append((u, L))
    with b.push(frame((a[0], a[1], z), (*d, 0), (*n, 0), (0, 0, 1))):
        for u0, u1 in runs:
            if u1 - u0 < .12: continue
            k = max(1, round((u1 - u0) / .145)); w = (u1 - u0) / k; [b.add(box(w - .004, .018, h, .004, 1), mat, T(u0 + (i + .5) * w, .010, 0), b=b.r.random()) for i in range(k)]
            b.add(box(u1 - u0, .040, .13, .008), mat, T((u0 + u1) / 2, .018, 0)); b.add(box(u1 - u0, .060, .035, .008), "Oak", T((u0 + u1) / 2, .026, h)); b.add(box(u1 - u0, .030, .06, .006), mat, T((u0 + u1) / 2, .018, h - .06))
