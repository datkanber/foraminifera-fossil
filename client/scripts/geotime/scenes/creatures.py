# Animals from formulas: bodies are ellipses lofted along a spine, fused by a
# voxel remesh. Colours and soft tissue are artistic guesses; proportions follow
# published skeletal reconstructions only roughly (good enough at a distance).
from common import *  # noqa
from plants import kites, unit


def crom(points, n):
    """Catmull-Rom through every row of points."""
    P = np.asarray(points, float)
    P = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]])
    s = np.linspace(0, len(P) - 3 - 1e-6, n)
    i = np.floor(s).astype(int)
    t = (s - i)[:, None]
    a, b, c, d = P[i], P[i + 1], P[i + 2], P[i + 3]
    return 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)


def body(B, rows, n=150, sides=36, **kw):
    """rows: (x, y, z, half width, half height) from snout to tail tip."""
    Q = crom(rows, n)
    v, f, uv = tube(Q[:, :3], 1.0, sides, squash=np.maximum(Q[:, 3:5], 0.004))
    B.add(v, f, uv, **kw)
    return Q


def limb(B, rows, n=26, sides=18, **kw):
    """rows: (x, y, z, radius) from the body to the foot."""
    Q = crom(rows, n)
    v, f, uv = tube(Q[:, :3], np.maximum(Q[:, 3], 0.004), sides)
    B.add(v, f, uv, **kw)


def ball(B, center, r, sides=14, **kw):
    t = np.linspace(-1, 1, 9)
    p = np.asarray(center, float) + np.outer(t * r * 0.999, [0, 0, 1.0])
    v, f, uv = tube(p, r * np.sqrt(np.clip(1 - t ** 2, 0.0004, 1)), sides)
    B.add(v, f, uv, **kw)


def fuse(ob, voxel, smooth_steps=6, link=None):
    m = ob.modifiers.new("fuse", "REMESH")
    m.mode, m.voxel_size, m.use_smooth_shade = "VOXEL", voxel, True
    if smooth_steps:
        s = ob.modifiers.new("soft", "SMOOTH")
        s.factor, s.iterations = 0.5, smooth_steps
    return ob


def transform(ob, loc, yaw=0.0, scale=1.0, pitch=0.0, roll=0.0):
    ob.location, ob.scale = loc, (scale,) * 3
    ob.rotation_euler = (roll, pitch, yaw)
    return ob


def group(name, parts, loc, yaw=0.0, scale=1.0, pitch=0.0, roll=0.0):
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    for p in parts:
        p.parent = e
    return transform(e, loc, yaw, scale, pitch, roll)


def hide(name, top, belly, spots=None, scale=26.0, rough=0.72):
    def build(g):
        p = g.coord("Object")
        n = g.noise(p, 1.1, 8, 0.62)
        z = g.xyz(g.geo("Normal"))[2]
        c = g.mix(g.step(-0.55, 0.35, z + (n - 0.5) * 0.5), belly, top)
        if spots:
            c = g.mix(g.step(0.52, 0.62, g.noise(p, 1.7, 6, 0.6)) * 0.7, c, spots)
        c = g.mix(g.step(0.35, 0.75, g.noise(p, 9, 6, 0.7)) * 0.35, c, (0.05, 0.04, 0.03))
        sc = g.voronoi(p, scale)
        wr = g.noise(g.vm("MULTIPLY", p, (3, 3, 9)), 1.6, 6, 0.65)
        return g.bsdf(c, rough, g.bump(sc * 0.35 + wr * 0.55, 0.6, 0.03), Specular_IOR_Level=0.35)
    return material(name, build)


# ─── JURASSIC ───────────────────────────────────────────────────────────────
def sauropod(name, mat, eye, seed=0, neck_lift=0.0, sway=0.5, step=0.35, claw=None):
    """A long-necked plant eater of the Diplodocus / Camarasaurus kind, ~20 m."""
    rng = np.random.default_rng(seed)
    B = Batch()
    ph = rng.uniform(0, 6)
    rows = [(12.3, 5.15, .10, .08), (12.05, 5.28, .19, .15), (11.75, 5.38, .21, .21), (11.4, 5.38, .16, .20), (10.6, 5.2, .19, .24), (9.2, 4.85, .25, .33),
            (7.6, 4.45, .34, .47), (6.1, 4.05, .50, .70), (4.8, 3.75, .74, 1.0), (3.3, 3.5, 1.02, 1.28), (1.5, 3.4, 1.16, 1.36), (-0.3, 3.62, 1.0, 1.22),
            (-1.7, 3.75, .66, .86), (-3.3, 3.5, .43, .58), (-5.6, 3.0, .28, .36), (-8.2, 2.55, .16, .20), (-10.8, 2.3, .08, .09), (-13.6, 2.25, .03, .03)]
    R = []
    for x, z, w, h in rows:
        k = np.clip((x - 5) / 7, 0, 1)
        tl = np.clip((-x - 1.5) / 12, 0, 1)
        R.append((x - neck_lift * 0.22 * k * 7, sway * (k ** 1.5 * 2.0 * math.sin(ph) + tl ** 1.3 * 3.2 * math.cos(ph)), z + neck_lift * k ** 1.2 * 3.0, w, h))
    Q = body(B, R, 220, 40)
    s = step
    for sd in (-1, 1):
        a = s * sd
        limb(B, [(-0.55, .22 * sd, 3.75, .50), (-0.30 + a * .2, .60 * sd, 2.95, .62), (-0.12 + a * .45, .76 * sd, 2.35, .50), (0.05 + a * .9, .82 * sd, 1.65, .37), (-0.35 + a * 1.3, .82 * sd, .75, .29), (-0.28 + a * 1.4, .84 * sd, .22, .34), (-0.22 + a * 1.4, .84 * sd, -.05, .37)])
        a = -s * sd
        limb(B, [(4.25, .18 * sd, 3.65, .40), (4.35 + a * .2, .52 * sd, 2.95, .50), (4.32 + a * .45, .72 * sd, 2.3, .40), (4.1 + a * .8, .80 * sd, 1.6, .31), (4.3 + a * 1.2, .80 * sd, .7, .24), (4.38 + a * 1.3, .82 * sd, .2, .28), (4.42 + a * 1.3, .82 * sd, -.05, .30)])
    ob = fuse(B.build(name, mat), 0.07, 14)
    C = Batch()
    for sd in (-1, 1):
        # Three claws on the hind foot, one thumb claw on the inner side of the front foot.
        for x0, r, z, turns, L in ((-0.22 + s * sd * 1.4, .37, .10, (-0.30, 0.18, 0.66), 0.26), (4.42 - s * sd * 1.3, .30, .15, (-1.05,), 0.28)):
            for w in turns:
                d = np.array([math.cos(w), sd * math.sin(w), 0.0])
                t = np.linspace(0, 1, 9)[:, None]
                p = np.array([x0, .84 * sd, z]) + d * (r * 0.80 + t * L) + np.array([0, 0, 1.0]) * (0.05 * t - 0.13 * t ** 2)
                v, f, uv = tube(p, 0.062 * (1.03 - t[:, 0]) ** 0.7, 10)
                C.add(v, f, uv)
    if claw:
        claws = [C.build(name + "claws", claw)]
    E = Batch()
    hx, hy, hz = R[2][:3]
    for sd in (-1, 1):
        ball(E, (hx + 0.02, hy + sd * 0.185, hz + 0.07), 0.045)
    return [ob, E.build(name + "eye", eye)] + (claws if claw else [])


def stegosaurus(name, mat, plate, eye, step=0.18):
    B = Batch()
    rows = [(3.05, 0, .86, .05, .05), (2.88, 0, .93, .10, .10), (2.62, 0, 1.0, .125, .14), (2.35, 0, 1.08, .12, .15), (1.95, 0, 1.24, .17, .22), (1.35, 0, 1.48, .33, .47),
            (0.55, 0, 1.78, .48, .68), (-0.35, 0, 2.02, .55, .78), (-1.15, 0, 2.08, .47, .66), (-1.85, 0, 1.92, .28, .41), (-2.8, 0, 1.66, .17, .24), (-3.8, 0, 1.5, .09, .12), (-4.6, 0, 1.45, .035, .045)]
    Q = body(B, rows, 160, 36)
    for sd in (-1, 1):
        a = step * sd
        limb(B, [(-1.05, .12 * sd, 2.1, .30), (-0.98 + a * .2, .32 * sd, 1.75, .37), (-0.85 + a * .5, .43 * sd, 1.45, .30), (-0.8 + a, .45 * sd, 1.0, .20), (-1.05 + a * 1.4, .45 * sd, .45, .14), (-0.98 + a * 1.5, .46 * sd, .12, .17), (-0.92 + a * 1.5, .46 * sd, -.04, .19)])
        a = -step * sd
        limb(B, [(1.1, .10 * sd, 1.5, .22), (1.08 + a * .2, .30 * sd, 1.25, .25), (1.0 + a * .5, .42 * sd, 1.0, .20), (0.88 + a, .46 * sd, .66, .145), (1.02 + a * 1.3, .43 * sd, .28, .115), (1.08 + a * 1.4, .43 * sd, .08, .135), (1.1 + a * 1.4, .43 * sd, -.04, .15)])
    ob = fuse(B.build(name, mat), 0.033, 12)
    # Two alternating rows of plates, tallest over the hips, and four tail spikes.
    P = Batch()
    s = np.linspace(0.165, 0.80, 18)
    for i, t in enumerate(s):
        k = t * (len(Q) - 1)
        c = np.array([np.interp(k, np.arange(len(Q)), Q[:, j]) for j in range(5)])
        hgt = 0.10 + 0.78 * math.exp(-((t - 0.60) / 0.19) ** 2)
        wid = 0.12 + 0.55 * math.exp(-((t - 0.58) / 0.20) ** 2)
        sd = 1 if i % 2 else -1
        o = c[:3] + np.array([0, sd * (0.05 + 0.10 * c[3]), c[4] * 0.93])
        out = np.array([[-.5, 0], [-.62, .30], [-.36, .72], [-.06, 1.0], [.10, .98], [.42, .62], [.55, .25], [.42, 0]])
        tilt = sd * 0.20
        ring = np.stack([out[:, 0] * wid * -1 - out[:, 1] * hgt * 0.16, out[:, 1] * hgt * math.sin(tilt), out[:, 1] * hgt * math.cos(tilt) - 0.05], -1) + o
        ctr = ring.mean(0)
        th = 0.015
        m = len(ring)
        v = np.concatenate([ring, [ctr + [0, th, 0]], [ctr - [0, th, 0]]])
        j = np.arange(m)
        P.add(v, [np.stack([np.full(m, m), j, (j + 1) % m], -1), np.stack([np.full(m, m + 1), (j + 1) % m, j], -1)], tone=np.concatenate([out[:, 1], [0.45, 0.45]]))
    for x, sd in ((-3.75, 1), (-3.75, -1), (-4.2, 1), (-4.2, -1)):
        z = 1.53
        t = np.linspace(0, 1, 8)[:, None]
        path = np.array([x, sd * 0.05, z]) + t * np.array([-0.26, sd * 0.62, 0.26]) + t ** 2 * np.array([-0.05, 0, 0.08])
        v, f, uv = tube(path, 0.055 * (1.04 - t[:, 0]) ** 0.8, 10)
        P.add(v, f, uv, tone=0.9)
    E = Batch()
    for sd in (-1, 1):
        ball(E, (2.68, sd * 0.118, 1.05), 0.022)
    return [ob, P.build(name + "plates", plate, smooth_shade=False), E.build(name + "eye", eye)]


def theropod(name, mat, eye, step=0.4):
    """Allosaurus-like hunter, ~8 m, back held level."""
    B = Batch()
    rows = [(3.72, 0, 2.50, .07, .08), (3.5, 0, 2.58, .13, .19), (3.15, 0, 2.68, .17, .27), (2.78, 0, 2.74, .21, .31), (2.45, 0, 2.70, .17, .26), (2.0, 0, 2.52, .19, .28), (1.45, 0, 2.28, .28, .40),
            (0.75, 0, 2.12, .40, .58), (-0.1, 0, 2.10, .40, .58), (-0.8, 0, 2.18, .34, .47), (-1.7, 0, 2.2, .22, .32), (-3.0, 0, 2.15, .13, .19), (-4.4, 0, 2.1, .065, .09), (-5.4, 0, 2.12, .02, .03)]
    body(B, rows, 170, 34)
    for sd in (-1, 1):
        a = step * sd
        limb(B, [(-0.55, .20 * sd, 2.1, .38), (-0.1 + a * .6, .36 * sd, 1.65, .27), (0.12 + a, .36 * sd, 1.3, .18), (-0.35 + a * 1.2, .34 * sd, .75, .105), (-0.42 + a * 1.4, .33 * sd, .42, .085), (-0.12 + a * 1.5, .33 * sd, .08, .085)])
        for yaw in (-0.38, 0.0, 0.38):
            o = np.array([-0.14 + a * 1.5, .33 * sd, .06])
            e = o + np.array([math.cos(yaw) * .42, math.sin(yaw) * .42, -.03])
            limb(B, [(*o, .07), (*(o * .5 + e * .5), .055), (*e, .025)], 8, 8)
        limb(B, [(1.15, .24 * sd, 1.98, .13), (1.0, .34 * sd, 1.72, .085), (1.25, .34 * sd, 1.52, .06), (1.42, .30 * sd, 1.42, .04)], 14, 10)
    ob = fuse(B.build(name, mat), 0.032, 4)
    E = Batch()
    for sd in (-1, 1):
        ball(E, (2.92, sd * 0.195, 2.84), 0.032)
    return [ob, E.build(name + "eye", eye)]


# ─── CAMBRIAN ───────────────────────────────────────────────────────────────
def trilobite(name, mat, segments=15, seed=0, spine=0.55, bend=0.0):
    """Unit length, head toward +X, resting on z = 0. Three lobes, jointed thorax, crescent eyes that lie on the head shield."""
    nu, nv = 140, 300
    v = np.linspace(0, 1, nv)
    u = np.linspace(-1, 1, nu)
    U, Vv = np.meshgrid(u, v)
    head, tail = 0.27, 0.925

    def half(t):  # half width of the thorax, which narrows to a small tail plate
        return 0.325 - 0.205 * t ** 1.7

    W = np.where(Vv < head, 0.34 * np.sqrt(np.clip(1 - ((head - Vv) / head) ** 2, 0, 1)) ** 0.85, 0.0)
    th = np.clip((Vv - head) / (tail - head), 0, 1)
    W = np.where((Vv >= head) & (Vv <= tail), half(th), W)
    W = np.where(Vv > tail, half(1.0) * np.sqrt(np.clip(1 - ((Vv - tail) / (1 - tail)) ** 2, 0, 1)), W)
    seg = th * segments
    fr = seg - np.floor(seg)
    inth = ((Vv > head) & (Vv < tail)).astype(float)
    # Every pleura ends in a short spine that points backwards.
    edge = smooth(0.72, 1.0, np.abs(U))
    W = W * (1 + inth * edge * (0.16 * (1 - fr) ** 1.2 - 0.03))
    X = 0.5 - Vv - inth * edge * 0.022
    Y = U * W
    au = np.abs(U)
    ax = 0.30 + 0.05 * (Vv < head)
    Z = 0.105 * (1 - au ** 2.6) * np.where(Vv < head, 1.0, 1 - 0.35 * th)
    lobe = smooth(ax + 0.05, ax - 0.13, au)
    Z += 0.052 * lobe * np.where(Vv < head, smooth(0.02, 0.09, Vv), 1 - 0.45 * th)
    Z -= 0.016 * np.exp(-((au - ax) / 0.045) ** 2)
    Z += inth * 0.013 * np.sin(np.pi * fr) ** 0.7 * (1 - 0.4 * edge)
    pyg = np.clip((Vv - tail) / (1 - tail), 0, 1)
    Z += (Vv > tail) * 0.007 * np.sin(pyg * np.pi * 5) * (1 - au)
    for k in (0.10, 0.155, 0.21):
        Z -= 0.012 * np.exp(-((Vv - k) / 0.008) ** 2) * lobe * smooth(0.02, 0.16, au)
    Z -= 0.014 * np.exp(-((Vv - 0.25) / 0.007) ** 2) * (Vv < head + 0.02)
    # Eyes: a curved ridge on each cheek, from beside the front of the glabella round to its back.
    Z += 0.022 * np.exp(-(((np.abs(Y) - 0.150) / 0.040) ** 2 + ((Vv - 0.165) / 0.055) ** 2))
    ev, ey = Vv - 0.168, np.abs(Y) - 0.118
    er, ea = np.hypot(ev, ey), np.arctan2(ev, ey)
    ends = smooth(1.45, 1.05, np.abs(ea))
    ridge = np.exp(-(np.abs(er - 0.072) / 0.0135) ** 3) * ends
    Z += 0.040 * ridge
    lens = np.exp(-((er - 0.084) / 0.0075) ** 2) * ends
    Z *= np.minimum(1, (1 - au) * 14) ** 0.5
    Z += 0.012
    Y = Y + bend * (Vv - 0.35) ** 2
    verts = np.stack([X, Y, Z], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(nv - 1), np.arange(nu - 1), indexing="ij")
    q = np.stack([i * nu + j, i * nu + j + 1, (i + 1) * nu + j + 1, (i + 1) * nu + j], -1).reshape(-1, 4)
    B = Batch()
    B.add(verts, q, tone=(fr * inth).ravel(), lens=lens.ravel())
    rng = np.random.default_rng(seed)
    t = np.linspace(0, 1, 16)
    for sd in (-1, 1):
        # Genal spines, feelers and the tips of the walking legs.
        path = np.stack([0.5 - head + 0.03 - spine * t, sd * (0.315 + 0.05 * np.sin(t * 2.4)), 0.022 + 0.01 * t], -1)
        v2, f, uv = tube(path, 0.017 * (1.02 - t) ** 0.8, 8)
        B.add(v2, f, uv, tone=0.4)
        path = np.stack([0.48 + 0.42 * t, sd * (0.07 + 0.26 * t ** 1.5), 0.04 + 0.13 * np.sin(t * 2.2) - 0.03 * t], -1)
        v2, f, uv = tube(path, 0.0055 * (1.1 - t), 6)
        B.add(v2, f, uv, tone=0.8)
        for k in np.arange(1, segments, 1):
            vv = head + (tail - head) * k / segments
            w = half(k / segments)
            sw = 0.03 * math.sin(k * 1.3 + (sd > 0) * 1.5)
            path = np.stack([0.5 - vv + sw * t[:6] * 3, sd * (w * 0.75 + 0.42 * w * t[:6] * 3), 0.05 + 0.02 * np.sin(t[:6] * 9) - 0.13 * t[:6]], -1)
            v2, f, uv = tube(path, 0.0065, 5)
            B.add(v2, f, uv, tone=0.9)
    return [B.build(name, mat)]


def radiodont(name, mat, flap, eye, seed=0, curl=0.35, phase=0.0):
    """Swimming hunter with side flaps and two grasping arms; unit length, head at +X."""
    B = Batch()
    rows = [(0.44, 0, .0, .045, .035), (0.40, 0, .01, .085, .058), (0.32, 0, .012, .105, .066), (0.20, 0, .01, .125, .062), (0.02, 0, .006, .118, .056), (-0.18, 0, .0, .088, .043), (-0.34, 0, -.002, .052, .028), (-0.46, 0, 0, .018, .012)]
    body(B, rows, 90, 30)
    t = np.linspace(0, 1, 26)
    for sd in (-1, 1):
        # Frontal appendages: jointed, curling under, spines on the inside.
        a = 0.25 - (2.5 + curl) * t ** 1.15
        st = 0.27 / 25
        x = 0.40 + np.concatenate([[0], np.cumsum(np.cos(a[:-1]) * st)])
        z = -0.02 + np.concatenate([[0], np.cumsum(np.sin(a[:-1]) * st)])
        y = sd * (0.042 + 0.018 * np.sin(t * 3))
        r = 0.021 * (1.05 - t * 0.85) * (1 + 0.16 * np.abs(np.sin(t * np.pi * 13)))
        path = np.stack([x, y, z], -1)
        v, f, uv = tube(path, r, 12)
        B.add(v, f, uv, tone=0.4)
        for k in range(2, 25, 2):
            nrm = np.array([math.sin(a[k]), 0, -math.cos(a[k])])
            v, f, uv = tube(path[k] + np.outer(np.linspace(0, 1, 5), nrm * (0.115 if k == 6 else 0.034 * (1.1 - t[k])) + [0, -sd * 0.01, 0]), 0.0042 * (1.05 - np.linspace(0, 1, 5)), 5)
            B.add(v, f, uv, tone=0.9)
        path = np.array([0.36, sd * 0.07, 0.035]) + np.outer(np.linspace(0, 1, 6), [0.0, sd * 0.055, 0.03])
        v, f, uv = tube(path, 0.016, 10)
        B.add(v, f, uv, tone=0.4)
    ob = B.build(name, mat)
    F = Batch()
    n = 11
    for sd in (-1, 1):
        for k in range(n):
            c = k / (n - 1)
            x0 = 0.27 - 0.66 * c
            L = 0.215 * math.sin(math.pi * (0.20 + 0.72 * (1 - c))) ** 0.8 * (1 - 0.25 * c)
            w0 = 0.085 * (1 - 0.35 * c)
            hw = np.interp(x0, [-0.46, -0.34, -0.18, 0.02, 0.2, 0.32], [.018, .052, .088, .118, .125, .105])
            s, m = np.meshgrid(np.linspace(0, 1, 9), np.linspace(-1, 1, 7), indexing="ij")
            wave = 0.34 * math.sin(phase + c * 6.0)
            px = x0 - 0.42 * L * s ** 1.4 + m * w0 * np.sqrt(np.clip(1 - s ** 2.6, 0, 1)) * 0.62
            py = sd * (hw * 0.86 + L * s)
            pz = L * s * wave + 0.02 * np.sin(m * 1.5 + s * 2) - 0.012 * m
            i, j = np.meshgrid(np.arange(8), np.arange(6), indexing="ij")
            q = np.stack([i * 7 + j, i * 7 + j + 1, (i + 1) * 7 + j + 1, (i + 1) * 7 + j], -1).reshape(-1, 4)
            F.add(np.stack([px, py, pz], -1).reshape(-1, 3), q, tone=s.ravel())
        # The pair of long tail streamers known from Amplectobelua.
        s = np.linspace(0, 1, 22)
        path = np.stack([-0.42 - 0.62 * s, sd * (0.022 + 0.10 * s ** 1.3), 0.012 + 0.07 * np.sin(s * 3.4 + phase) * s], -1)
        v, f, uv = tube(path, 0.0085 * (1.08 - s), 7)
        F.add(v, f, uv, tone=0.5)
    fl = F.build(name + "flaps", flap)
    E = Batch()
    for sd in (-1, 1):
        ball(E, (0.365, sd * 0.138, 0.07), 0.026)
    return [ob, fl, E.build(name + "eye", eye)]


def sponge(B, base, H, r, rng, flare=0.35, lean=0.15, tone=0.0, sides=22, wall=0.12):
    """A thin-walled vase: outside up, over the rim, inside down."""
    t = np.linspace(0, 1, 18)
    d = np.array([rng.normal(0, lean), rng.normal(0, lean), 1.0])
    prof = r * (0.35 + 0.65 * smooth(0, 0.45, t) + flare * t ** 2) * (1 + 0.05 * np.sin(t * 22 + rng.uniform(0, 6)))
    out = np.asarray(base) + np.outer(t * H, d) + np.outer(np.sin(t * 2.5) * 0.06 * H, [rng.normal(), rng.normal(), 0])
    path = np.concatenate([out, out[::-1][:10]])
    rad = np.concatenate([prof, prof[::-1][:10] * (1 - wall)])
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    ring = path[:, None] + rad[:, None, None] * np.stack([np.cos(a), np.sin(a), 0 * a], -1)[None]
    n = len(path)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(sides), indexing="ij")
    k = (j + 1) % sides
    q = np.stack([i * sides + j, i * sides + k, (i + 1) * sides + k, (i + 1) * sides + j], -1).reshape(-1, 4)
    uv = np.stack([np.tile(np.arange(sides) / sides, n), np.repeat(np.concatenate([t, t[::-1][:10]]), sides)], -1)
    B.add(ring.reshape(-1, 3), q, uv, tone=tone + np.repeat(np.concatenate([t * 0.4, np.full(10, -0.8)]), sides))


def branching_sponge(B, p, d, r, L, depth, rng, tone=0.0):
    q = p + d * L
    t = np.linspace(0, 1, 8)
    path = p + np.outer(t, q - p) + np.outer(np.sin(t * np.pi), rng.normal(0, 0.05 * L, 3))
    v, f, uv = tube(path, r * (1 - 0.18 * t) * (1 + 0.06 * np.sin(t * 25)), 14)
    B.add(v, f, uv, tone=tone + 0.25 * (3 - depth) / 3)
    if depth == 0:
        return
    for sg in (-1, 1) if rng.uniform() < 0.8 else (1,):
        ax = unit(np.cross(d, rng.normal(size=3)))
        branching_sponge(B, path[-1], unit(rot(ax, sg * rng.uniform(0.25, 0.55)) @ d + [0, 0, 0.25]), r * 0.84, L * rng.uniform(0.7, 0.95), depth - 1, rng, tone)
