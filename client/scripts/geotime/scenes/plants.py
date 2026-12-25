# Plant generators. Every plant is built from formulas (forking rules, whorls,
# fronds); materials 0 = bark, 1 = leaf, 2 = second bark / cones.
from common import *  # noqa


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


def kites(B, base, d, side, length, width, mat=1, tone=0.0):
    """One four-point leaf per row: base, left, tip, right."""
    base, d, side = (np.asarray(a, float).reshape(-1, 3) for a in (base, d, side))
    n = len(base)
    L = np.broadcast_to(np.asarray(length, float), (n,))[:, None]
    W = np.broadcast_to(np.asarray(width, float), (n,))[:, None]
    v = np.stack([base, base + d * L * 0.42 + side * W * 0.5, base + d * L, base + d * L * 0.42 - side * W * 0.5], 1).reshape(-1, 3)
    f = np.arange(n * 4).reshape(-1, 4)
    B.add(v, f, mat=mat, tone=np.repeat(np.broadcast_to(np.asarray(tone, float), (n,)), 4))


def blades(B, base, d, length, width, droop=0.5, segs=4, mat=1, tone=0.0, seed=0):
    """Long narrow leaves that bend under their weight."""
    base, d = np.asarray(base, float).reshape(-1, 3), unit(np.asarray(d, float).reshape(-1, 3))
    n = len(base)
    L = np.broadcast_to(np.asarray(length, float), (n,))[:, None, None]
    W = np.broadcast_to(np.asarray(width, float), (n,))[:, None, None]
    side = np.cross(d, [0, 0, 1.0])
    flat = np.linalg.norm(side, axis=1) < 0.05
    side[flat] = [1, 0, 0]
    side = unit(side)
    t = np.linspace(0, 1, segs + 1)[None, :, None]
    dr = np.broadcast_to(np.asarray(droop, float), (n,))[:, None, None]
    mid = base[:, None] + d[:, None] * L * t + np.array([0, 0, -1.0]) * L * dr * t ** 2
    w = side[:, None] * W * 0.5 * (1 - t ** 2.2) * (0.55 + 0.45 * np.minimum(1, t * 6))
    v = np.stack([mid - w, mid + w], 2).reshape(-1, 3)
    m = 2 * (segs + 1)
    s = np.arange(segs) * 2
    q = np.stack([s, s + 1, s + 3, s + 2], -1)
    f = (np.arange(n)[:, None, None] * m + q[None]).reshape(-1, 4)
    B.add(v, f, mat=mat, tone=np.repeat(np.broadcast_to(np.asarray(tone, float), (n,)), m))


def frond(B, origin, heading, length=2.4, pinna=0.5, pairs=26, pinnules=13, lift=1.0, droop=1.7, tone=0.0, rng=None, fat=0.5, roll=0.0, stalk=0.16):
    """A twice-divided fern frond arching out from its base."""
    rng = rng or np.random.default_rng(0)
    n = 24
    t = np.linspace(0, 1, n)
    ang = lift - droop * t ** 1.25
    step = length / (n - 1)
    out = np.concatenate([[0], np.cumsum(np.cos(ang[:-1]) * step)])
    up = np.concatenate([[0], np.cumsum(np.sin(ang[:-1]) * step)])
    h = np.array([math.cos(heading), math.sin(heading), 0])
    s = np.array([-math.sin(heading), math.cos(heading), 0])
    path = np.asarray(origin) + out[:, None] * h + up[:, None] * np.array([0, 0, 1.0]) + (s * roll)[None] * (t ** 2)[:, None] * length
    v, f, uv = tube(path, 0.012 * length / 2.4 * (1.25 - t), sides=5, cap=False)
    B.add(v, f, uv, mat=1, tone=tone - 0.35)
    tp = stalk + (1 - stalk) * (np.arange(pairs) + 0.5) / pairs
    pos = np.stack([np.interp(tp, t, path[:, k]) for k in range(3)], -1)
    tang = unit(np.stack([np.interp(tp, t, np.gradient(path[:, k])) for k in range(3)], -1))
    lat0 = unit(np.cross(tang, np.cross(s, tang)))
    q = (tp - stalk) / (1 - stalk)
    Lp = pinna * np.clip(np.sin(np.pi * np.clip(0.16 + 0.84 * q, 0, 1)) ** 0.75, 0.05, 1) * (length / 2.4)
    for sgn in (1, -1):
        d = unit(lat0 * sgn + tang * 0.42 + np.array([0, 0, -0.16]) + rng.normal(0, 0.05, (pairs, 3)))
        k = (np.arange(pinnules) + 0.6) / pinnules
        P = pos[:, None] + d[:, None] * (Lp[:, None] * k[None])[..., None]
        P[..., 2] -= (Lp[:, None] * k[None] ** 2) * 0.16
        size = (Lp[:, None] / pinnules) * 2.3 * (1.05 - 0.8 * k[None] ** 2)
        for sg2 in (1, -1):
            dd = unit(tang[:, None] * sg2 + d[:, None] * 0.55)
            sd = np.broadcast_to(d[:, None], P.shape)
            kites(B, P, np.broadcast_to(dd, P.shape), sd, size.ravel(), (size * fat).ravel(), tone=(tone + rng.normal(0, 0.12, P.shape[:2])).ravel())


def spiral_dirs(n, axis, rng, open_angle=1.0):
    """n directions around an axis, golden-angle spaced."""
    axis = unit(axis)
    ref = np.array([0, 0, 1.0]) if abs(axis[2]) < 0.9 else np.array([1.0, 0, 0])
    u = unit(np.cross(axis, ref))
    w = np.cross(axis, u)
    a = np.arange(n) * 2.39996 + rng.uniform(0, 6.28)
    return unit(np.cos(a)[:, None] * u * math.sin(open_angle) + np.sin(a)[:, None] * w * math.sin(open_angle) + axis * math.cos(open_angle))


def leafy_axis(B, p, q, rng, per_m=60, length=0.3, width=0.012, angle=0.95, droop=0.35, tone=0.0):
    p, q = np.asarray(p, float), np.asarray(q, float)
    L = np.linalg.norm(q - p)
    n = max(3, int(L * per_m))
    t = rng.uniform(0, 1, n)[:, None]
    d = spiral_dirs(n, q - p, rng, angle)
    blades(B, p + (q - p) * t, d, length * rng.uniform(0.7, 1.15, n), width, droop, 3, tone=tone + rng.normal(0, 0.15, n))


def stigmaria(B, rng, r0, reach=5.0):
    """Shallow forking root axes of the scale trees."""
    a0 = rng.uniform(0, 6.28)
    for k in range(4):
        a = a0 + k * np.pi / 2 + rng.uniform(-0.25, 0.25)
        for sgn in (-1, 1):
            n = 16
            t = np.linspace(0, 1, n)
            aa = a + sgn * 0.42 * smooth(0.25, 1, t)
            L = reach * rng.uniform(0.7, 1.1)
            x = np.cumsum(np.cos(aa)) * L / n
            y = np.cumsum(np.sin(aa)) * L / n
            z = 0.24 * np.exp(-t * 3.4) - 0.05 - 0.26 * t + 0.03 * np.sin(t * 9 + k)
            v, f, uv = tube(np.stack([x, y, z], -1), r0 * (0.33 * (1 - t) ** 1.2 + 0.07), 12, (6, 3))
            B.add(v, f, uv, mat=2)


def lepidodendron(name, mats, seed, H=26.0, r0=0.5, forks=5):
    rng = np.random.default_rng(seed)
    B = Batch()
    z = np.concatenate([np.linspace(-0.7, 2, 22), np.linspace(2.4, H, 40)])
    wob = lambda s: np.sin(z / H * 4 + s) * 0.35 * (z / H)
    path = np.stack([wob(rng.uniform(0, 6)), wob(rng.uniform(0, 6)), z], -1)
    rad = r0 * (1 + 0.55 * np.exp(-(z + 0.1) / 0.5)) * (1 - 0.42 * np.clip(z / H, 0, 1))
    v, f, uv = tube(path, rad, 48, (70, 1 / 0.115))  # leaf cushions taller than wide, the mark of Lepidodendron
    B.add(v, f, uv, mat=0)
    stigmaria(B, rng, r0)

    def fork(p, d, L, r, depth, ax):
        q = p + d * L
        mid = (p + q) / 2 + rng.normal(0, 0.04 * L, 3)
        v, f, uv = tube([p, mid, q], [r, r * 0.88, r * 0.76], 10 if depth > 1 else 6, (26, 9), cap=False)
        B.add(v, f, uv, mat=0)
        if depth <= 2:
            leafy_axis(B, p, q, rng, 95, 0.52, 0.026, 1.0, 0.35, -0.05 * depth)
        if depth == 0:
            leafy_axis(B, q, q + d * 0.4, rng, 260, 0.55, 0.026, 0.7, 0.25, 0.1)
            if rng.uniform() < 0.45:
                c = np.linspace(0, 1, 7)
                v, f, uv = tube(q + np.outer(c, d * 0.35 + np.array([0, 0, -0.22])), 0.045 * np.sin(np.pi * np.clip(c + 0.08, 0, 1)) ** 0.6 + 0.004, 8, (6, 20))
                B.add(v, f, uv, mat=2)
            return
        ax = unit(np.cross(d, ax) + rng.normal(0, 0.35, 3))
        a = rng.uniform(0.28, 0.46)
        for sg, k in ((1, rng.uniform(0.9, 1.05)), (-1, rng.uniform(0.78, 0.98))):
            nd = unit(rot(ax, sg * a) @ d + np.array([0, 0, 0.06]))
            fork(q, nd, L * 0.80 * k, r * 0.74, depth - 1, ax)

    top, d = path[-1], unit(path[-1] - path[-3])
    fork(top, d, H * 0.085, rad[-1], forks, np.array([1.0, 0.2, 0]))
    return B.build(name, mats, link=False)


def pole_tree(name, mats, seed, H=7.0, r0=0.16, leaf=0.62):
    """A young scale tree: unbranched, bristling with long leaves."""
    rng = np.random.default_rng(seed)
    B = Batch()
    z = np.linspace(-0.4, H, 34)
    bend = rng.uniform(-0.5, 0.5, 2)
    path = np.stack([bend[0] * (z / H) ** 2, bend[1] * (z / H) ** 2, z], -1)
    v, f, uv = tube(path, r0 * (1 + 0.5 * np.exp(-(z + 0.1) / 0.3)) * (1 - 0.45 * np.clip(z / H, 0, 1)), 24, (35, 1 / 0.07))
    B.add(v, f, uv, mat=0)
    n = int(H * 95)
    t = 1 - rng.uniform(0, 1, n) ** 1.5 * 0.55
    d = spiral_dirs(n, [0, 0, 1], rng, 1.15)
    d[:, 2] += 0.75 * (t - 0.45)
    base = np.stack([np.interp(t * H, z, path[:, k]) for k in range(3)], -1)
    blades(B, base, d, leaf * rng.uniform(0.7, 1.15, n), 0.018, 0.45, 5, tone=(t - 0.75) * 0.8 + rng.normal(0, 0.12, n))
    return B.build(name, mats, link=False)


def sigillaria(name, mats, seed, H=16.0, r0=0.42, forked=True):
    rng = np.random.default_rng(seed)
    B = Batch()
    z = np.concatenate([np.linspace(-0.6, 1.5, 14), np.linspace(1.9, H, 30)])
    path = np.stack([np.sin(z / H * 3) * 0.2, np.cos(z / H * 2.4) * 0.2, z], -1)
    rad = r0 * (1 + 0.6 * np.exp(-(z + 0.1) / 0.45)) * (1 - 0.25 * np.clip(z / H, 0, 1))
    v, f, uv = tube(path, rad, 48, (60, 1 / 0.1))
    B.add(v, f, uv, mat=2)
    stigmaria(B, rng, r0, 4.0)
    tips = [(path[-1], np.array([0, 0, 1.0]), rad[-1])]
    if forked:
        tips = []
        for sg in (-1, 1):
            t = np.linspace(0, 1, 10)
            p = path[-1] + np.stack([sg * (0.9 * t ** 0.8), 0.2 * t, 2.6 * t], -1)
            v, f, uv = tube(p, rad[-1] * (0.82 - 0.12 * t), 28, (40, 1 / 0.1))
            B.add(v, f, uv, mat=2)
            tips.append((p[-1], unit(p[-1] - p[-3]), rad[-1] * 0.7))
    for p, d, r in tips:
        n = 620
        dd = spiral_dirs(n, d, rng, 0.95)
        t = rng.uniform(0, 1, n)
        dd = unit(dd + d * (t[:, None] * 1.4 - 0.35))
        blades(B, p + np.outer(t * 1.1 - 0.7, d) + dd * r * 0.8, dd, rng.uniform(0.8, 1.35, n), 0.024, 0.55, 6, tone=t * 0.5 - 0.25 + rng.normal(0, 0.1, n))
    return B.build(name, mats, link=False)


def calamites(name, mats, seed, H=8.0, r0=0.11):
    rng = np.random.default_rng(seed)
    B = Batch()
    joint = 0.32
    z = np.linspace(-0.3, H, int(H / joint) * 4 + 1)
    t = np.clip(z / H, 0, 1)
    b = rng.uniform(-0.8, 0.8, 2)
    path = np.stack([b[0] * t ** 2, b[1] * t ** 2, z], -1)
    v, f, uv = tube(path, r0 * (1 - 0.75 * t) + 0.008, 20, (20, 1 / joint))
    B.add(v, f, uv, mat=3)
    for zn in np.arange(joint * 5, H, joint):
        k = zn / H
        m = rng.integers(7, 10)
        L = 1.15 * (1.06 - k) ** 0.65 * smooth(0.12, 0.4, k) + 0.12
        o = np.array([np.interp(zn, z, path[:, i]) for i in range(3)])
        a0 = rng.uniform(0, 6.28)
        for j in range(m):
            a = a0 + j * 2 * np.pi / m
            s = np.linspace(0, 1, 7)
            d = np.array([math.cos(a), math.sin(a), 0])
            P = o + np.outer(s * L, d) + np.outer(L * (0.55 * s - 0.35 * s ** 2), [0, 0, 1.0])
            v, f, uv = tube(P, 0.010 * (1.2 - s), 4, cap=False)
            B.add(v, f, uv, mat=1, tone=-0.2)
            nw = max(3, int(L / 0.085))
            for w in np.linspace(0.15, 1, nw):
                c = np.array([np.interp(w, s, P[:, i]) for i in range(3)])
                ld = spiral_dirs(9, P[-1] - P[0], rng, 1.0)
                sd = unit(np.cross(ld, unit(P[-1] - P[0])))
                kites(B, np.repeat(c[None], 9, 0), ld, sd, 0.075, 0.013, tone=rng.normal(0.05, 0.1, 9))
    return B.build(name, mats, link=False)


def tree_fern(name, mats, seed, H=5.0, r0=0.13, fronds=17, length=2.7):
    rng = np.random.default_rng(seed)
    B = Batch()
    z = np.linspace(-0.4, H, 30)
    t = np.clip(z / H, 0, 1)
    path = np.stack([0.35 * np.sin(t * 2.2 + seed), 0.3 * np.sin(t * 1.7), z], -1)
    v, f, uv = tube(path, r0 * (1 + 1.5 * (1 - t) ** 1.8), 28, (9, 3))
    B.add(v, f, uv, mat=2)
    top = path[-1]
    for i in range(fronds):
        k = i / fronds
        frond(B, top + [0, 0, 0.02], i * 2.39996 + rng.uniform(-0.2, 0.2), length * rng.uniform(0.85, 1.12), 0.62, 27, 13,
              1.35 - 1.05 * k, rng.uniform(1.5, 2.1), tone=0.12 - 0.35 * k, rng=rng, roll=rng.uniform(-0.15, 0.15))
    # Old fronds hanging against the stem.
    for i in range(6):
        frond(B, top - [0, 0, 0.12], rng.uniform(0, 6.28), length * 0.75, 0.42, 20, 9, -0.7, 0.9, tone=-0.9, rng=rng)
    return B.build(name, mats, link=False)


def seed_fern(name, mats, seed, H=3.2, r0=0.11, fronds=11, length=3.1):
    """Medullosa-like seed fern: a stem wrapped in old leaf bases, few huge fronds."""
    rng = np.random.default_rng(seed)
    B = Batch()
    z = np.linspace(-0.4, H, 26)
    t = np.clip(z / H, 0, 1)
    lean = rng.uniform(-0.5, 0.5, 2)
    path = np.stack([lean[0] * t ** 2, lean[1] * t ** 2, z], -1)
    v, f, uv = tube(path, r0 * (1.5 - 0.35 * t), 24, (9, 3))
    B.add(v, f, uv, mat=2)
    for i in range(34):
        k = rng.uniform(0.12, 1.0)
        o = np.array([np.interp(k * H, z, path[:, j]) for j in range(3)])
        a = i * 2.39996
        d = np.array([math.cos(a), math.sin(a), 0])
        s = np.linspace(0, 1, 7)
        L = rng.uniform(0.25, 0.55)
        P = o + np.outer(r0 + s * L * 0.55, d) + np.outer(L * (0.9 * s - 0.5 * s ** 2), [0, 0, 1.0])
        v, f, uv = tube(P, 0.030 * (1.15 - s * 0.5), 7)
        B.add(v, f, uv, mat=2)
    for i in range(fronds):
        k = i / fronds
        h = i * 2.39996 + rng.uniform(-0.25, 0.25)
        L = length * rng.uniform(0.8, 1.12) * (0.72 + 0.35 * k)
        # The stalk forks near its base; each half is a leaf blade of its own.
        lift, o = 1.52 - 1.25 * k, path[-1] - [0, 0, 0.45 * k]
        d = np.array([math.cos(h) * math.cos(lift), math.sin(h) * math.cos(lift), math.sin(lift)])
        v, f, uv = tube(o + np.outer(np.linspace(0, 1, 5) * 0.20 * L, d), 0.026 * np.linspace(1.2, 0.85, 5), 7, cap=False)
        B.add(v, f, uv, mat=1, tone=-0.3)
        fork, droop = o + d * 0.20 * L, 0.75 + 1.05 * k + rng.uniform(-0.15, 0.25)
        for sg in (-1, 1):
            spread = 0.30 + 0.45 * math.sin(max(lift, 0)) ** 2  # upright stalks need a wider fork to look forked from the side
            frond(B, fork, h + sg * spread * rng.uniform(0.85, 1.15), 0.84 * L * rng.uniform(0.92, 1.06), 0.62, 15, 10, lift - 0.06, droop,
                  tone=0.10 - 0.30 * k, rng=rng, fat=0.72, roll=sg * rng.uniform(0.02, 0.18), stalk=0.05)
    # A skirt of dead leaves hangs against the stem.
    for i in range(8):
        k = rng.uniform(0.10, 0.34)
        o = path[-1] - [0, 0, k * H * 0.55 + 0.10]
        frond(B, o, i * 2.39996 + rng.uniform(-0.3, 0.3), min(length * 0.62, (H - k * H * 0.55) * 0.75) * rng.uniform(0.8, 1.1), 0.34, 14, 8, -0.55, 0.95, tone=-1.15, rng=rng, fat=0.6, stalk=0.12)
    return B.build(name, mats, link=False)


def fern_bush(name, mats, seed, fronds=9, length=1.25, pinna=0.62, fat=0.62):
    rng = np.random.default_rng(seed)
    B = Batch()
    for i in range(fronds):
        frond(B, [0, 0, -0.03], i * 2.39996 + rng.uniform(-0.3, 0.3), length * rng.uniform(0.6, 1.15), pinna, 20, 9,
              rng.uniform(0.75, 1.35), rng.uniform(1.2, 1.9), tone=rng.uniform(-0.25, 0.2), rng=rng, fat=fat, stalk=0.22, roll=rng.uniform(-0.2, 0.2))
    return B.build(name, mats, link=False)


def log_trunk(name, mats, seed, L=9.0, r=0.36):
    rng = np.random.default_rng(seed)
    B = Batch()
    x = np.linspace(-L / 2, L / 2, 40)
    path = np.stack([x, 0.12 * np.sin(x * 0.7), 0.05 * np.sin(x * 1.3)], -1)
    v, f, uv = tube(path, r * (1 - 0.18 * (x / L + 0.5)) * (1 + 0.03 * np.sin(x * 5)), 44, (50, 1 / 0.115))
    B.add(v, f, uv, mat=0)
    return B.build(name, mats, link=False)


def collection(name, objects):
    c = bpy.data.collections.new(name)
    for i, o in enumerate(objects):
        o.name = f"{name}{i:02d}"
        c.objects.link(o)
    return c


# ─── PLANT SHADERS ──────────────────────────────────────────────────────────
def leaf_mat(name, dark, light, dry=(0.20, 0.13, 0.05), glow=0.42):
    def build(g):
        tone = g.attr("tone") + (g.rand() - 0.5) * 0.35
        p = g.pos()
        tone = tone + (g.noise(p, 0.9, 3) - 0.5) * 0.6
        c = g.mix(g.step(-0.45, 0.45, tone), dark, light)
        c = g.mix(g.step(-0.5, -0.85, tone), c, dry)
        tr = g.node("ShaderNodeBsdfTranslucent")
        g.put(tr.inputs[0], g.vm("MULTIPLY", c, (1.25, 1.35, 0.75)))
        return g.mix_shader(glow, g.bsdf(c, 0.48, Specular_IOR_Level=0.35), tr.outputs[0])
    return material(name, build)


def lepido_bark(name="lepido", base=((0.10, 0.085, 0.07), (0.27, 0.235, 0.20)), moss=True):
    """Diamond leaf cushions in crossing spirals, the mark of Lepidodendron."""
    def build(g):
        u, v, _ = g.xyz(g.coord("UV"))
        a, b = u + v, u - v
        fa, fb = g.m("ABSOLUTE", g.m("FRACT", a) - 0.5), g.m("ABSOLUTE", g.m("FRACT", b) - 0.5)
        edge = g.m("MAXIMUM", fa, fb)
        cushion = 1 - g.step(0.28, 0.49, edge)
        scar = 1 - g.step(0.05, 0.11, g.m("SQRT", (fa * fa + fb * fb)))
        p = g.coord("Object")
        n = g.noise(p, 1.3, 8, 0.6)
        c = g.mix(g.step(0.3, 0.7, n), base[0], base[1])
        c = g.mix((1 - cushion) * 0.75, c, (0.035, 0.028, 0.022))
        c = g.mix(scar * 0.55, c, (0.42, 0.37, 0.30))
        if moss:
            z = g.xyz(p)[2]
            mm = g.step(0.48, 0.64, g.noise(p, 1.1, 7, 0.65) + g.step(3.5, 0.0, z) * 0.16)
            c = g.mix(mm * 0.55, c, g.mix(g.noise(p, 7, 3), (0.035, 0.050, 0.014), (0.095, 0.115, 0.035)))
        return g.bsdf(c, 0.72, g.bump(cushion * 0.9 + scar * 0.25 + n * 0.3, 0.9, 0.022))
    return material(name, build)


def ribbed_bark(name="sigillaria"):
    """Vertical ribs with rows of leaf scars, the mark of Sigillaria."""
    def build(g):
        u, v, _ = g.xyz(g.coord("UV"))
        rib = g.m("ABSOLUTE", g.m("FRACT", u) - 0.5) * 2
        r = 1 - g.step(0.62, 0.98, rib)
        fv = g.m("ABSOLUTE", g.m("FRACT", v) - 0.5)
        scar = (1 - g.step(0.10, 0.2, fv)) * (1 - g.step(0.25, 0.42, rib))
        p = g.coord("Object")
        n = g.noise(p, 1.6, 8, 0.6)
        c = g.mix(g.step(0.3, 0.7, n), (0.10, 0.08, 0.062), (0.24, 0.20, 0.165))
        c = g.mix((1 - r) * 0.7, c, (0.03, 0.024, 0.02))
        c = g.mix(scar * 0.6, c, (0.40, 0.35, 0.29))
        mm = g.step(0.52, 0.68, g.noise(p, 1.2, 7, 0.65))
        c = g.mix(mm * 0.55, c, (0.08, 0.105, 0.03))
        return g.bsdf(c, 0.75, g.bump(r * 0.9 + scar * 0.3 + n * 0.25, 0.9, 0.02))
    return material(name, build)


def jointed_stem(name="calamites"):
    """Fine ribs broken at every joint, as in horsetails."""
    def build(g):
        u, v, _ = g.xyz(g.coord("UV"))
        fv = g.m("ABSOLUTE", g.m("FRACT", v) - 0.5)
        joint = g.step(0.43, 0.49, fv)
        rib = g.m("ABSOLUTE", g.m("FRACT", u + g.m("FLOOR", v + 0.5) * 0.5) - 0.5) * 2
        n = g.noise(g.coord("Object"), 2.5, 6)
        c = g.mix(g.step(0.3, 0.7, n), (0.085, 0.12, 0.035), (0.21, 0.25, 0.09))
        z = g.xyz(g.coord("Object"))[2]
        old = g.step(3.6, 0.9, z + (n - 0.5) * 2.2)  # the lower stem had wood and bark
        c = g.mix(old * 0.92, c, g.mix(g.noise(g.vm("MULTIPLY", g.coord("Object"), (5, 5, 1)), 3.0, 7, 0.65), (0.085, 0.066, 0.048), (0.24, 0.200, 0.155)))
        c = g.mix(joint * 0.8, c, (0.05, 0.035, 0.02))
        return g.bsdf(c, 0.5 + old * 0.3, g.bump(rib * 0.4 - joint * 0.8, 0.7, 0.008))
    return material(name, build)
