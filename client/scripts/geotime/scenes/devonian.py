# Early Devonian: low plants around hot springs, about 407 million years ago (Rhynie chert, Scotland).
# The visitor is ten times smaller: 1 unit = 10 cm. Plants: Asteroxylon, Aglaophyton, Rhynia, Horneophyton.
# a = thicket, b = hot pool, c = flooded plants turning to stone, d = cool pond.
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa

reset()
SUN_AZ, SUN_EL = 118, 27
SD = sun_dir(SUN_AZ, SUN_EL)
HAZE.update(color=(0.66, 0.70, 0.74), density=0.0011, sun=SD, glow=(1.25, 1.02, 0.74), strength=0.72)
from plants import collection, unit  # noqa
from creatures import ball, crom, limb  # noqa

rng = np.random.default_rng(41)
NODE_XY = {"a": (0.0, 0.0), "b": (7.0, 8.0), "c": (1.0, 15.0), "d": (-7.0, 8.5)}
LINKS = [("a", "b"), ("b", "c"), ("c", "d"), ("d", "a")]
HOT, HOT_R, HOT_Z = (15.2, 12.2), 4.8, 0.60
FLO, FLO_R, FLO_Z = (3.4, 19.4), 2.9, 0.03
COO, COO_R, COO_Z = (-12.7, 8.2), 4.1, -0.10
CHAN = [(11.8, 15.8), (9.4, 18.3), (7.2, 18.7), (5.4, 19.4)]


# ─── GROUND ─────────────────────────────────────────────────────────────────
def seg_dist(x, y, p, q):
    dx, dy = q[0] - p[0], q[1] - p[1]
    t = np.clip(((x - p[0]) * dx + (y - p[1]) * dy) / (dx * dx + dy * dy), 0, 1)
    return np.hypot(x - p[0] - t * dx, y - p[1] - t * dy)


def height(x, y, full=True):
    r = np.hypot(x, y - 8)
    near = 1 - smooth(25, 60, r)
    z = 0.10 + 0.34 * fbm(x / 9, y / 9, 3, seed=4) + near * 0.15 * fbm(x / 1.9, y / 1.9, 4, 0.55, seed=9)
    z += near * 0.030 * fbm(x / 0.28, y / 0.28, 3, 0.6, seed=22)
    # Far away: rolling plain, other spring mounds, uplands around the basin.
    far = smooth(40, 220, r)
    z = z + far * (5.0 * fbm(x / 160, y / 160, 4, seed=31) - 2.2) + smooth(230, 620, r) * 34 * np.clip(0.35 + 1.1 * fbm(x / 520, y / 520, 6, 0.50, seed=52), 0, 2) + smooth(1000, 2700, r) * 175 * np.clip(0.55 + 1.0 * fbm(x / 1700, y / 1700, 7, 0.50, seed=57), 0, 2)
    for mx, my, mh, mw in ((62, 40, 4.6, 11), (-48, 66, 3.6, 9), (24, 92, 5.2, 14), (-75, -30, 4.4, 12), (30, -62, 3.2, 9), (-20, -95, 4.6, 13), (110, -20, 6.5, 17)):
        md = np.hypot(x - mx, y - my) + 2.5 * fbm(x / 7, y / 7, 3, seed=61)
        z = z + mh * np.exp(-(md / mw) ** 2) * (1 + 0.10 * np.sin(md * 2.2)) - 0.5 * mh * np.exp(-(md / (mw * 0.22)) ** 2)
    w1 = fbm(x / 3.1, y / 3.1, 4, seed=71)
    w2 = fbm(x / 0.9, y / 0.9, 3, seed=77)
    # Hot pool with a terraced apron.
    s = np.hypot(x - HOT[0], y - HOT[1]) - HOT_R + 1.5 * w1 + 0.25 * w2
    t = np.maximum(s, 0) / 0.95 + 0.9 * w1 + 0.5
    k, f = np.floor(t), t - np.floor(t)
    ap = HOT_Z + 0.03 - 0.095 * np.maximum(k + smooth(0.80, 1.0, f) - 0.5, 0) + 0.035 * smooth(0.45, 0.78, f) * (1 - smooth(0.80, 0.95, f)) + 0.02 * w2
    ap = np.where(s < 0, HOT_Z + 0.03 - 0.17 * smooth(0, 0.5, -s) - 0.25 * smooth(0.8, 2.0, -s) - 2.6 * smooth(1.7, 3.8, -s), ap)
    m = 1 - smooth(4.2, 7.2, s)
    z = z * (1 - m) + np.maximum(ap, -4) * m
    # Shallow flood basin where plants are being coated.
    q = np.hypot(x - FLO[0], (y - FLO[1]) * 1.15) - FLO_R + 1.3 * w1 + 0.2 * w2
    mq = 1 - smooth(0.6, 2.4, q)
    z = z * (1 - mq) + (FLO_Z + 0.05 * smooth(-0.1, 0.5, q) - 0.16 * smooth(0, 1.4, -q) + 0.03 * w2) * mq
    c = np.minimum.reduce([seg_dist(x + 0.5 * w2, y + 0.7 * w1, CHAN[i], CHAN[i + 1]) for i in range(3)])
    z = z - 0.07 * (1 - smooth(0.25, 0.75, c))
    # Cool pond.
    o = np.hypot(x - COO[0], y - COO[1]) - COO_R + 1.5 * w1 + 0.2 * w2
    mo = 1 - smooth(0.2, 2.2, o)
    z = z * (1 - mo) + (COO_Z + 0.13 * smooth(-0.05, 0.9, o) - 0.85 * smooth(-0.1, 3.0, -o) + 0.05 * w2) * mo
    if not full:
        return z
    sint = np.maximum(1 - smooth(3.6, 6.4, s + 1.6 * w2), 1 - smooth(0.4, 1.9, q + 0.9 * w2))
    sint = np.maximum(sint, 0.8 * (1 - smooth(0.6, 1.5, c)))
    for mx, my, mh, mw in ((62, 40, 4.6, 11), (-48, 66, 3.6, 9), (24, 92, 5.2, 14), (-75, -30, 4.4, 12), (30, -62, 3.2, 9), (-20, -95, 4.6, 13), (110, -20, 6.5, 17)):
        sint = np.maximum(sint, 1 - smooth(1.1, 1.7, np.hypot(x - mx, y - my) / mw + 0.5 * w1))
    return z, {"hot": s, "sint": sint, "chan": c, "flood": q, "cool": o}


def h1(x, y, full=False):
    return height(np.asarray(x, float)[None], np.asarray(y, float)[None], full)


def hz(x, y):
    return float(h1([x], [y])[0, 0])


def ground(g):
    p = g.pos()
    hot, sint, chan, flood, cool = (g.attr(k) for k in ("hot", "sint", "chan", "flood", "cool"))
    big, mid, fine = g.noise(p, 0.45, 5, 0.6), g.noise(p, 3.1, 6, 0.66), g.noise(p, 26, 4, 0.7)
    grain = g.voronoi(p, 42, out=0)
    # Soil: dark plant crumbs, paler sand, thin green crusts.
    soil = g.mix(g.step(0.34, 0.66, mid), (0.060, 0.040, 0.025), (0.185, 0.130, 0.080))
    sand = g.mix(fine, (0.25, 0.185, 0.115), (0.47, 0.375, 0.255))
    soil = g.mix(g.step(0.50, 0.63, big + (mid - 0.5) * 0.35) * 0.85, soil, sand)
    soil = g.mix(g.step(0.55, 0.72, fine) * 0.5, soil, (0.030, 0.020, 0.013))
    crust = g.step(0.54, 0.66, g.noise(p, 0.9, 5, 0.66, 0.4))
    soil = g.mix(crust * 0.55, soil, g.mix(fine, (0.055, 0.070, 0.022), (0.150, 0.165, 0.055)))
    # Sinter: cream silica crust, stained and cracked.
    cr = g.voronoi(g.vm("ADD", p, g.vm("SCALE", g.vec(mid, fine, 0.0), scale=0.25)), 1.7, "DISTANCE_TO_EDGE")
    crack = 1 - g.step(0.004, 0.030, cr)
    si = g.mix(g.step(0.30, 0.72, mid), (0.45, 0.375, 0.275), (0.76, 0.69, 0.57))
    si = g.mix(g.step(0.50, 0.72, g.noise(p, 1.1, 7, 0.7)) * 0.6, si, (0.47, 0.30, 0.145))
    si = g.mix(g.step(0.58, 0.75, fine) * 0.35, si, (0.30, 0.26, 0.21))
    si = g.mix(crack * 0.65, si, (0.14, 0.105, 0.075))
    dist = g.vm("LENGTH", p)
    wide = g.noise(p, 0.011, 6, 0.62)
    rock = g.mix(g.step(0.36, 0.64, wide), (0.115, 0.080, 0.052), (0.44, 0.335, 0.225))
    rock = g.mix(g.step(0.52, 0.66, g.noise(p, 0.035, 4, 0.65)) * 0.7, rock, (0.085, 0.082, 0.040))
    soil = g.mix(g.step(90, 330, dist) * 0.9, soil, rock)
    c = g.mix(g.step(0.35, 0.62, sint + (mid - 0.5) * 0.5), soil, si)
    # Bacterial mats in zones of falling temperature.
    e = hot - 0.75 + (mid - 0.5) * 0.9 + (big - 0.5) * 1.6
    mats = g.ramp(g.step(-4.0, 1.3, e), (0.0, (0.012, 0.075, 0.115)), (0.20, (0.030, 0.190, 0.215)), (0.36, (0.20, 0.36, 0.28)), (0.47, (0.56, 0.42, 0.10)),
                  (0.62, (0.56, 0.235, 0.040)), (0.80, (0.29, 0.115, 0.030)), (0.92, (0.150, 0.120, 0.035)), (1.0, (0.36, 0.30, 0.20)))
    mats = g.mix(g.step(0.45, 0.75, fine) * 0.35, mats, (0.10, 0.06, 0.02))
    c = g.mix(1 - g.step(0.35, 1.25, e), c, mats)
    streak = g.noise(g.vm("MULTIPLY", p, (3.0, 9.0, 1.0)), 1.0, 6, 0.6)
    inch = 1 - g.step(0.28, 0.80, chan + (mid - 0.5) * 0.5)
    c = g.mix(inch * 0.85, c, g.mix(streak, (0.13, 0.060, 0.016), (0.56, 0.27, 0.065)))
    inf = 1 - g.step(-0.35, 0.35, flood + (mid - 0.5) * 0.6)
    c = g.mix(inf * 0.75, c, g.mix(g.step(0.36, 0.64, g.noise(p, 1.4, 7, 0.65)), (0.56, 0.50, 0.40), (0.40, 0.255, 0.095)))
    # Cool pond: mud with green algae, darker with depth.
    inc = 1 - g.step(-0.25, 0.45, cool + (mid - 0.5) * 0.4)
    mud = g.mix(g.step(-0.2, -2.8, cool), g.mix(mid, (0.050, 0.046, 0.020), (0.150, 0.125, 0.060)), (0.014, 0.020, 0.010))
    c = g.mix(inc, c, mud)
    wet = g.m("MAXIMUM", g.m("MAXIMUM", inch, 1 - g.step(0.1, 0.9, e)), g.m("MAXIMUM", inf, inc))
    rough = 0.92 - wet * 0.55
    bh = mid * 0.5 + fine * 0.35 - crack * 0.45 * sint + grain * 0.22
    return g.bsdf(c, rough, g.bump(bh, 0.85, 0.035), Specular_IOR_Level=0.25 + wet * 0.2)


X0, X1, Y0, Y1, ST = -21.0, 24.0, -11.0, 28.0, arg("st", 0.034)
GM = material("ground", ground)
gx, gy = np.arange(X0, X1, ST), np.arange(Y0, Y1, ST)
GX, GY = np.meshgrid(gx, gy, indexing="ij")
Z, at = height(GX, GY)
ni, nj = GX.shape
i, j = np.meshgrid(np.arange(ni - 1), np.arange(nj - 1), indexing="ij")
Q = np.stack([i * nj + j, (i + 1) * nj + j, (i + 1) * nj + j + 1, i * nj + j + 1], -1).reshape(-1, 4)
mesh_object("near", np.stack([GX, GY, Z], -1).reshape(-1, 3), Q, GM, attrs=at)


def outer(x, y):
    z, a = height(x, y)
    inside = np.minimum.reduce([x - X0, X1 - x, y - Y0, Y1 - y])
    return z - 5.0 * smooth(0.1, 2.0, inside), a


polar_terrain("far", outer, GM, r0=14, r1=5200, nr=420, nt=1100, center=(1.5, 8.5))
log("ground")


def water(tint, ripple=0.06, scale=2.5):
    def build(g):
        p = g.pos()
        n = g.bump(g.noise(p, scale, 4, 0.55), ripple, 0.05)
        fr = g.node("ShaderNodeFresnel")
        fr.inputs["IOR"].default_value = 1.33
        g.put(fr.inputs["Normal"], n)
        tr = g.node("ShaderNodeBsdfTransparent")
        g.put(tr.inputs[0], tint)
        gl = g.node("ShaderNodeBsdfGlossy")
        g.put(gl.inputs["Roughness"], 0.03)
        g.put(gl.inputs["Normal"], n)
        return g.mix_shader(V(g, fr.outputs[0]), tr.outputs[0], gl.outputs[0])
    return build


def disc(name, c, r, z, mat):
    a = np.linspace(0, 2 * np.pi, 64, endpoint=False)
    v = np.concatenate([[[c[0], c[1], z]], np.stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a), np.full(64, z)], -1)])
    k = np.arange(64)
    return mesh_object(name, v, np.stack([np.zeros(64, int), 1 + k, 1 + (k + 1) % 64], -1), mat)


disc("hotwater", HOT, HOT_R + 1.6, HOT_Z - 0.03, material("hotwater", water((0.86, 0.97, 0.96), 0.10, 3.5)))
disc("floodwater", FLO, FLO_R + 1.35, FLO_Z, material("floodwater", water((0.95, 0.96, 0.92), 0.05)))
disc("coolwater", COO, COO_R + 1.5, COO_Z, material("coolwater", water((0.80, 0.84, 0.66), 0.04)))


# ─── PLANTS ─────────────────────────────────────────────────────────────────
def stem_mat(name, dark, light, base=(0.085, 0.060, 0.030), glow=0.18, bump=0.35):
    def build(g):
        tone = g.attr("tone") + (g.rand() - 0.5) * 0.7
        p, o = g.pos(), g.coord("Object")
        n = g.noise(o, 9, 6, 0.65)
        u, v, _ = g.xyz(g.coord("UV"))
        rib = g.noise(g.vec(u * 26.0, v * 2.0, 0.0), 1.0, 3, 0.6)
        c = g.mix(g.step(-0.5, 0.5, tone + (n - 0.5) * 1.4), dark, light)
        c = g.mix((rib - 0.35) * 0.55, c, g.vm("SCALE", c, scale=0.45))
        c = g.mix(g.step(0.55, 0.75, g.noise(o, 3.0, 5)) * 0.35, c, (0.22, 0.155, 0.050))
        c = g.mix(g.step(0.42, 0.0, g.xyz(o)[2] + (n - 0.5) * 0.3) * 0.7, c, base)
        tr = g.node("ShaderNodeBsdfTranslucent")
        g.put(tr.inputs[0], g.vm("MULTIPLY", c, (1.2, 1.3, 0.7)))
        return g.mix_shader(glow, g.bsdf(c, 0.46, g.bump(rib * 0.6 + n * 0.6, bump, 0.012), Specular_IOR_Level=0.38), tr.outputs[0])
    return material(name, build)


def path_from(p, d, L, n, rng, wob=0.10, up=0.05, bend_to=None):
    P, d = [np.array(p, float)], np.array(d, float)
    goal = None if bend_to is None else np.array(bend_to, float)
    for k in range(n):
        if goal is not None and k < 5:
            d = unit(d * 0.62 + goal * 0.38)
        d = unit(d + rng.normal(0, wob, 3) * np.array([1, 1, 0.4]) + np.array([0, 0, up]))
        P.append(P[-1] + d * L / n)
    return np.array(P), d


def fork(B, p, d, r, L, depth, rng, ang=0.6, ratio=0.78, shrink=0.80, wob=0.06, up=0.05, tips=None, segs=None, goal=None, taper=0.86, mat=0, sides=10):
    P, d2 = path_from(p, d, L * rng.uniform(0.8, 1.2), 10, rng, wob, up, goal)
    rad = r * np.linspace(1, taper, len(P))
    last = depth == 0
    if last:
        rad[-3:] *= np.array([0.93, 0.8, 0.5])
    v, f, uv = tube(P, rad, sides, (1, 1 / 0.1))
    B.add(v, f, uv, mat=mat, tone=rng.normal(0, 0.18))
    if segs is not None:
        segs.append((P, rad))
    if last:
        if tips is not None:
            tips.append((P[-1], d2, rad[-3]))
        return
    a = rng.uniform(0, 6.283)
    side = unit(np.cross(d2, [math.cos(a), math.sin(a), 0.15]))
    for s in (1, -1):
        g2 = unit(d2 * math.cos(ang) + side * s * math.sin(ang) * rng.uniform(0.75, 1.2))
        fork(B, P[-1] - d2 * r * 0.4, d2, rad[-1] * 0.94, L * ratio, depth - 1 if rng.uniform() > 0.12 or depth > 1 else 0, rng, ang, ratio, shrink, wob, up, tips, segs, g2, taper, mat, sides)


def spindle(B, p, d, L, w, mat=1, tone=0.0, sides=10, bend=0.1):
    t = np.linspace(0, 1, 11)
    side = unit(np.cross(d, [0.3, 0.8, 0.1]))
    P = np.asarray(p) + np.outer(t * L, d) + np.outer(np.sin(t * 3.14) * bend * L, side)
    v, f, uv = tube(P, np.maximum(w / 2 * np.sin(np.pi * np.clip(t * 0.94 + 0.04, 0, 1)) ** 0.75, 0.002), sides, (1, 8), twist=0.5)
    B.add(v, f, uv, mat=mat, tone=tone)


def scale_leaves(B, P, rad, rng, per=330, L=0.060, w=0.017, mat=1, tone=0.0):
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    n = max(6, int(s[-1] * per))
    q = np.linspace(0, s[-1] * 0.995, n)
    C = np.stack([np.interp(q, s, P[:, k]) for k in range(3)], -1)
    R = np.interp(q, s, rad)
    T = unit(np.stack([np.interp(q, s, np.gradient(P[:, k])) for k in range(3)], -1))
    ref = np.where(np.abs(T[:, 2:3]) > 0.9, np.array([[1.0, 0, 0]]), np.array([[0, 0, 1.0]]))
    U = unit(np.cross(T, ref))
    W = np.cross(T, U)
    a = np.arange(n) * 2.39996 + rng.normal(0, 0.12, n)
    N = np.cos(a)[:, None] * U + np.sin(a)[:, None] * W
    S = np.cross(T, N)
    op = rng.normal(0.72, 0.12, n)[:, None]
    ln = (L * rng.uniform(0.8, 1.15, n) * (1 - 0.35 * np.clip((q / s[-1] - 0.9) * 10, 0, 1)))[:, None]
    base = C + N * R[:, None] * 0.9
    D = T * np.cos(op) + N * np.sin(op)
    mid_ = base + D * ln * 0.55 + N * ln * 0.05
    tip = base + D * ln * 0.75 + T * ln * 0.35
    back = np.cross(S, D)
    V_ = np.stack([base - S * w / 2, base + S * w / 2, base + back * w * 0.4, mid_ - S * w * 0.42, mid_ + S * w * 0.42, mid_ + back * w * 0.4, tip], 1).reshape(-1, 3)
    o = np.arange(n)[:, None] * 7
    quads = np.concatenate([o + np.array([[0, 1, 4, 3]]), o + np.array([[1, 2, 5, 4]]), o + np.array([[2, 0, 3, 5]])])
    tris = np.concatenate([o + np.array([[3, 4, 6]]), o + np.array([[4, 5, 6]]), o + np.array([[5, 3, 6]])])
    B.add(V_, [quads, tris], mat=mat, tone=np.repeat(rng.normal(tone, 0.22, n), 7))


def asteroxylon(name, mats, seed, H=4.0, laterals=7):
    """Up to 40 cm: a stout axis with side branches that fork, all wrapped in small scale leaves; kidney-shaped capsules between them."""
    g, B = np.random.default_rng(seed), Batch()
    segs = []
    P, _ = path_from([0, 0, -0.05], unit(np.array([g.normal(0, 0.10), g.normal(0, 0.10), 1])), H, 26, g, 0.035, 0.03)
    rad = 0.042 * np.linspace(1, 0.55, len(P))
    rad[-3:] *= [0.9, 0.75, 0.4]
    v, f, uv = tube(P, rad, 10, (1, 10))
    B.add(v, f, uv, mat=0)
    segs.append((P, rad))
    a = g.uniform(0, 6.28)
    for k in range(laterals):
        i = int(3 + (k + g.uniform(-0.3, 0.3)) * 17 / laterals)
        a += 2.4 + g.normal(0, 0.4)
        d = unit(np.array([math.cos(a), math.sin(a), 0.55]))
        left = H * (1 - i / 26)
        fork(B, P[i], unit(d + [0, 0, 0.2]), 0.030, 0.30 * left + 0.32, 2 if left > 1.4 else 1, g, 0.42, 0.75, wob=0.05, up=0.13, segs=segs)
    for q, r in segs:
        scale_leaves(B, q, r, g)
    for i in range(9, 20):  # fertile zone
        for _ in range(3):
            b = g.uniform(0, 6.28)
            n = np.array([math.cos(b), math.sin(b), 0])
            c = P[i] + (P[i + 1] - P[i]) * g.uniform()
            s = np.array([-n[1], n[0], 0])
            v, f, uv = tube(c + n * 0.075 + np.outer(np.linspace(-0.034, 0.034, 7), s) + np.outer(0.012 * np.abs(np.linspace(-1, 1, 7)), [0, 0, -1]), 0.015 * np.array([0.35, 0.85, 1, 0.9, 1, 0.85, 0.35]), 8)
            B.add(v, f, uv, mat=2, tone=g.normal(0, 0.2))
    return B.build(name, mats, link=False)


def aglaophyton(name, mats, seed, stems=5, H=1.55, spread=0.35, fertile=0.6):
    """About 15 cm: smooth stems up to 6 mm thick from a creeping axis, wide forks, pairs of spindle-shaped capsules."""
    g, B = np.random.default_rng(seed), Batch()
    for _ in range(stems):
        a, q = g.uniform(0, 6.28), spread * math.sqrt(g.uniform())
        p = [q * math.cos(a), q * math.sin(a), -0.03]
        d = unit(np.array([math.cos(a) * 0.35 + g.normal(0, 0.15), math.sin(a) * 0.35 + g.normal(0, 0.15), 1]))
        h, tips = H * g.uniform(0.6, 1.05), []
        fork(B, p, d, 0.029 * g.uniform(0.85, 1.05), h * 0.46, 2, g, 0.55, 0.62, wob=0.045, up=0.10, tips=tips)
        for t, dt, r in tips:
            if g.uniform() < fertile:
                s = unit(np.cross(dt, [g.normal(), g.normal(), 0.2]))
                for e in (1, -1):
                    spindle(B, t - dt * 0.012, unit(dt + s * e * 0.36), 0.12, 0.042, tone=g.normal(0, 0.3), bend=0.08)
        if g.uniform() < 0.7:  # creeping, arching axis
            b = a + g.normal(0, 0.8)
            t = np.linspace(0, 1, 12)
            L = g.uniform(0.35, 0.7)
            P = np.stack([p[0] + math.cos(b) * L * t, p[1] + math.sin(b) * L * t + 0.05 * np.sin(t * 5), -0.02 + 0.10 * np.sin(t * 3.0)], -1)
            v, f, uv = tube(P, 0.027, 10, (1, 10))
            B.add(v, f, uv, mat=0, tone=-0.3)
    return B.build(name, mats, link=False)


def rhynia(name, mats, seed, stems=14, H=1.8, spread=0.45):
    """Up to 20 cm: slender stems up to 3 mm thick, narrow forks, single small capsules."""
    g, B = np.random.default_rng(seed), Batch()
    for _ in range(stems):
        a, q = g.uniform(0, 6.28), spread * math.sqrt(g.uniform())
        p = [q * math.cos(a), q * math.sin(a), -0.03]
        d = unit(np.array([math.cos(a) * 0.14 + g.normal(0, 0.10), math.sin(a) * 0.14 + g.normal(0, 0.10), 1]))
        tips = []
        fork(B, p, d, 0.0150 * g.uniform(0.8, 1.05), H * g.uniform(0.55, 1.05) * 0.42, 2, g, 0.24, 0.72, wob=0.045, up=0.06, tips=tips, taper=0.78, sides=8)
        for t, dt, r in tips:
            if g.uniform() < 0.45:
                spindle(B, t - dt * 0.006, dt, 0.040, 0.026, tone=g.normal(0, 0.3), sides=8)
    return B.build(name, mats, link=False)


def horneophyton(name, mats, seed, stems=9, H=1.8, spread=0.42):
    """Up to 20 cm: thin leafless stems from a swollen base; the capsules at the tips are lobed."""
    g, B = np.random.default_rng(seed), Batch()
    for _ in range(stems):
        a, q = g.uniform(0, 6.28), spread * math.sqrt(g.uniform())
        p = np.array([q * math.cos(a), q * math.sin(a), 0.03])
        t = np.linspace(-1, 1, 9)
        v, f, uv = tube(p + np.outer(t * 0.042, [0, 0, 1.0]), 0.052 * g.uniform(0.8, 1.15) * np.sqrt(np.clip(1 - t ** 2, 0.02, 1)), 12, (1, 6))
        B.add(v, f, uv, mat=0, tone=-0.35)
        d = unit(np.array([g.normal(0, 0.16), g.normal(0, 0.16), 1]))
        tips = []
        fork(B, p, d, 0.0115, H * g.uniform(0.6, 1.05) * 0.36, 3, g, 0.34, 0.74, wob=0.05, up=0.09, tips=tips, taper=0.9, sides=8)
        for tp, dt, r in tips:
            if g.uniform() < 0.75:
                n = int(g.integers(2, 5))
                b0 = g.uniform(0, 6.28)
                u = unit(np.cross(dt, [0.2, 0.9, 0.3]))
                w = np.cross(dt, u)
                for e in range(n):
                    b = b0 + e * 6.283 / n
                    dd = unit(dt + 0.42 * (math.cos(b) * u + math.sin(b) * w))
                    s = np.linspace(0, 1, 7)
                    v, f, uv = tube(tp + np.outer(s * 0.075, dd), 0.0165 * np.array([0.55, 0.75, 0.9, 1, 1.05, 1.0, 0.55]), 8)
                    B.add(v, f, uv, mat=1, tone=g.normal(0, 0.25))
    return B.build(name, mats, link=False)


def coated(name, mats, seed, stems=6, H=1.3, spread=0.5, coat=0.6):
    """Dead stems standing in silica-rich water: the lower part wears a lumpy white sleeve."""
    g, B = np.random.default_rng(seed), Batch()
    for _ in range(stems):
        a, q = g.uniform(0, 6.28), spread * math.sqrt(g.uniform())
        p = [q * math.cos(a), q * math.sin(a), -0.12]
        d = unit(np.array([g.normal(0, 0.22), g.normal(0, 0.22), 1]))
        segs = []
        fork(B, p, d, 0.026 * g.uniform(0.75, 1.0), H * g.uniform(0.5, 1.05) * 0.55, int(g.integers(0, 3)), g, 0.45, 0.6, wob=0.07, up=0.0, segs=segs)
        for k, (P, r) in enumerate(segs):
            top = coat * g.uniform(0.7, 1.35)
            z = P[:, 2]
            if z.min() > top:
                continue
            t = np.linspace(0, len(P) - 1, 34)
            C = np.stack([np.interp(t, np.arange(len(P)), P[:, i]) for i in range(3)], -1)
            keep = C[:, 2] < top
            if keep.sum() < 4:
                continue
            C = C[keep]
            fade = np.clip((top - C[:, 2]) / top, 0, 1)
            lump = 1 + 0.22 * np.sin(C[:, 2] * 41 + seed) * np.sin(C[:, 2] * 17) + g.normal(0, 0.05, len(C))
            R = r[0] * 0.98 + (0.012 + 0.036 * fade ** 0.7) * lump
            R[-1] = r[0] * 0.9
            v, f, uv = tube(C, R, 14, (1, 10))
            cen = np.repeat(C, 15, 0)
            nn = v[:len(cen)] - cen
            wob = 0.24 * perlin(seed)(v[:len(cen), 0] * 34 + v[:len(cen), 2] * 9, v[:len(cen), 1] * 34 + v[:len(cen), 2] * 23)
            wob = wob.reshape(-1, 15)
            wob[:, -1] = wob[:, 0]
            v[:len(cen)] = cen + nn * (1 + wob.reshape(-1, 1))
            B.add(v, f, uv, mat=1, tone=0)
        # silica foot
        t = np.linspace(0, 1, 8)
        v, f, uv = tube(np.array([p[0], p[1], -0.02]) + np.outer(t * 0.12, [0, 0, 1.0]), 0.13 * (1 - t) ** 1.6 * g.uniform(0.7, 1.4) + 0.03, 16)
        B.add(v, f, uv, mat=1)
    return B.build(name, mats, link=False)


def silica(g):
    p = g.pos()
    n, f = g.noise(p, 7, 7, 0.65), g.noise(p, 45, 4, 0.7)
    c = g.mix(g.step(0.3, 0.7, n), (0.55, 0.49, 0.39), (0.84, 0.80, 0.72))
    c = g.mix(g.step(0.55, 0.75, g.noise(p, 3, 5)) * 0.4, c, (0.52, 0.34, 0.17))
    return g.bsdf(c, 0.62, g.bump(n * 0.5 + f * 0.5, 0.8, 0.02), Specular_IOR_Level=0.4)


GREEN = stem_mat("green", (0.055, 0.105, 0.022), (0.150, 0.225, 0.050))
GREEN2 = stem_mat("green2", (0.075, 0.115, 0.030), (0.215, 0.265, 0.075))
AST = stem_mat("ast", (0.055, 0.105, 0.026), (0.165, 0.235, 0.060), glow=0.25)
ASTL = stem_mat("astl", (0.070, 0.135, 0.030), (0.235, 0.320, 0.080), glow=0.5, bump=0.0)
CAPS = stem_mat("caps", (0.17, 0.100, 0.030), (0.42, 0.285, 0.085), base=(0.3, 0.2, 0.06), glow=0.12)
DEAD = stem_mat("dead", (0.095, 0.060, 0.032), (0.29, 0.200, 0.115), base=(0.16, 0.11, 0.065), glow=0.05)
SILICA = material("silica", silica)

AS = collection("as", [asteroxylon(f"s{i}", [AST, ASTL, CAPS], 100 + i, H, n) for i, (H, n) in enumerate([(4.0, 8), (3.4, 7), (2.7, 6), (3.8, 9), (1.8, 4)])])
AG = collection("ag", [aglaophyton(f"g{i}", [GREEN, CAPS], 200 + i, n, H, s) for i, (n, H, s) in enumerate([(5, 1.6, 0.35), (8, 1.5, 0.5), (3, 1.7, 0.25), (6, 1.2, 0.45), (10, 1.55, 0.65)])])
RH = collection("rh", [rhynia(f"r{i}", [GREEN2, CAPS], 300 + i, n, H, s) for i, (n, H, s) in enumerate([(14, 1.9, 0.45), (22, 1.7, 0.65), (9, 1.5, 0.35), (18, 1.95, 0.5)])])
HO = collection("ho", [horneophyton(f"h{i}", [GREEN2, CAPS], 400 + i, n, H, s) for i, (n, H, s) in enumerate([(9, 1.8, 0.45), (13, 1.9, 0.6), (6, 1.5, 0.3)])])
DE = collection("de", [coated(f"d{i}", [DEAD, SILICA], 500 + i, n, H, s, c) for i, (n, H, s, c) in enumerate([(6, 1.5, 0.5, 0.65), (4, 1.2, 0.35, 0.5), (8, 1.35, 0.6, 0.8), (3, 0.9, 0.3, 0.7)])])
log("plants")


def free_lane(x, y, lane, clear):
    ok = np.ones(len(x), bool)
    for nx, ny in NODE_XY.values():
        ok &= np.hypot(x - nx, y - ny) > clear
    for p, q in LINKS:
        ok &= seg_dist(x, y, NODE_XY[p], NODE_XY[q]) > lane
    return ok


# Sight lines that must stay open: (from, to, half width, share of the way that is kept free).
SIGHT = [((0, 0), (0.35, 5.3), 1.05), ((7, 8), (12.5, 11), 1.6), ((1, 15), (3.2, 19), 1.5), ((1, 15), (0.0, 18.0), 1.75), ((-7, 8.5), (-10.5, 8.2), 1.0), ((-7, 8.5), (-7.6, 10.4), 1.0)]


def spread(n, mask, gap, lane=0.95, clear=1.5, rmax=26.0, taken=None):
    """Clustered placing: candidates are kept by mask probability and a minimum distance (hash grid)."""
    out = []
    taken = [] if taken is None else taken
    x, y = rng.uniform(-rmax, rmax, n * 12), 8 + rng.uniform(-rmax, rmax, n * 12)
    z, a = h1(x, y, True)
    a = {k: v[0] for k, v in a.items()}
    ok = free_lane(x, y, lane, clear) & (rng.uniform(size=len(x)) < mask(x, y, a, z[0]))
    for p, q, w in SIGHT:
        ok &= seg_dist(x, y, p, q) > w
    for k in np.flatnonzero(ok):
        if len(out) >= n:
            break
        if taken and np.min(np.hypot(np.array([t[0] for t in taken]) - x[k], np.array([t[1] for t in taken]) - y[k]) - np.array([t[2] for t in taken])) < gap / 2:
            continue
        taken.append((x[k], y[k], gap / 2))
        out.append((x[k], y[k], z[0, k]))
    return np.array(out)


def put(name, col, P, kinds, smin=0.75, smax=1.05, tilt=0.07, sink=0.0):
    n = len(P)
    log(name, n)
    P = P - np.array([0, 0, sink])
    scatter(name, col, P, np.stack([rng.normal(0, tilt, n), rng.normal(0, tilt, n), rng.uniform(0, 6.28, n)], -1), rng.uniform(smin, smax, n), rng.integers(0, kinds, n))


def nz(x, y, s, seed):
    return fbm(x / s, y / s, 3, seed=seed)


def dry(a):
    return (a["hot"] > 4.6) & (a["flood"] > 0.9) & (a["chan"] > 1.0) & (a["cool"] > 0.3) & (a["sint"] < 0.4)


taken = [(0.35, 5.0, 0.75), (-1.6, 16.8, 0.6)]
hero = np.array([[0.35, 5.0], [-3.3, 8.6], [2.3, 11.2], [-3.9, 3.0], [3.6, -2.6], [-2.9, -3.4], [0.6, 9.6], [-1.6, 11.2], [-10.2, 13.6], [-4.4, 12.9], [4.2, 1.2]])
taken += [(x, y, 0.35) for x, y in hero]
hh = np.array([[x, y, hz(x, y)] for x, y in hero])
scatter("heroes", AS, hh, [[0.02, 0.02, 0.6 + 1.1 * k] for k in range(len(hero))], [1.0, 0.85, 0.85, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.95, 0.9], [1, 1, 3, 3, 0, 1, 1, 0, 3, 1, 2])
put("ast", AS, spread(60, lambda x, y, a, z: dry(a) * smooth(0.00, 0.30, nz(x, y, 6, 201)), 1.3, 1.5, 2.6, 26, taken), 5, 0.7, 1.0, 0.05)
put("ag", AG, spread(520, lambda x, y, a, z: dry(a) * smooth(-0.12, 0.16, nz(x, y, 4, 211)), 0.62, 1.05, 1.75, 26, taken), 5, 0.8, 1.08, 0.08)
P = np.concatenate([[[x, y, hz(x, y)] for x, y in ((-1.7, 16.7), (-2.3, 17.6), (-1.2, 17.6), (-2.7, 16.7))], spread(230, lambda x, y, a, z: dry(a) * smooth(0.02, 0.22, nz(x, y, 5, 223)), 0.75, 1.05, 1.75, 26, taken)])
put("rh", RH, P, 4, 0.8, 1.02, 0.06)
ed = [(-9.15, 9.6), (-9.5, 6.4), (-9.0, 10.6), (-10.2, 5.2), (-8.7, 5.6), (-10.4, 11.6)]
P = np.concatenate([[[x, y, hz(x, y)] for x, y in ed], spread(120, lambda x, y, a, z: ((a["cool"] > -0.35) & (a["cool"] < 1.6)).astype(float), 0.62, 1.0, 1.7, 26, taken)])
put("ho", HO, P, 3, 0.8, 1.05, 0.06)
P = np.concatenate([[[x, y, hz(x, y)] for x, y in ((2.5, 18.2), (3.5, 19.3), (1.9, 19.4), (4.4, 18.2), (2.9, 20.6))], spread(34, lambda x, y, a, z: ((a["flood"] < 0.5) & (y < 23)) * 0.8 + ((a["chan"] < 1.0) & (x > 6)) * 0.25, 0.85, 1.2, 2.2, 26, [(2.5, 18.2, 0.4), (3.5, 19.3, 0.4), (1.9, 19.4, 0.4), (4.4, 18.2, 0.4), (2.9, 20.6, 0.4)])])
put("dead", DE, P, 4, 0.8, 1.15, 0.08)

# Patches of low plants on the plain.
n = 5200
r, a = 24 + 170 * rng.uniform(0, 1, n) ** 1.3, rng.uniform(0, 6.283, n)
x, y = 1.5 + r * np.cos(a), 8.5 + r * np.sin(a)
z, at = h1(x, y, True)
ok = (nz(x, y, 14, 241) > 0.02) & (at["sint"][0] < 0.4) & ((x < X0) | (x > X1) | (y < Y0) | (y > Y1))
P = np.stack([x, y, z[0]], -1)[ok]
k = rng.uniform(size=len(P))
put("farag", AG, P[k < 0.6], 5, 0.9, 1.3)
put("farrh", RH, P[(k >= 0.6) & (k < 0.9)], 4, 0.9, 1.3)
put("faras", AS, P[k >= 0.9], 5, 0.7, 1.0)


# Pond weed (Palaeonitella): thin axes with whorls of short branches, under water.
def weed(name, mats, seed):
    g, B = np.random.default_rng(seed), Batch()
    for _ in range(9):
        p = [g.normal(0, 0.16), g.normal(0, 0.16), 0]
        P, _ = path_from(p, unit(np.array([g.normal(0, 0.3), g.normal(0, 0.3), 1])), g.uniform(0.25, 0.5), 9, g, 0.10, 0.02)
        v, f, uv = tube(P, 0.006, 6)
        B.add(v, f, uv, mat=0, tone=0.2)
        for q in P[2:]:
            for e in range(7):
                b = e * 0.898 + g.uniform(0, 0.3)
                d = np.array([math.cos(b), math.sin(b), 0.6])
                v, f, uv = tube(q + np.outer(np.linspace(0, 0.065, 4), d) + np.outer(np.linspace(0, 1, 4) ** 2 * 0.02, [0, 0, 1.0]), 0.0042, 5)
                B.add(v, f, uv, mat=0, tone=g.normal(0.2, 0.2))
    return B.build(name, mats, link=False)


WE = collection("we", [weed(f"w{i}", [stem_mat("weed", (0.07, 0.16, 0.03), (0.22, 0.38, 0.09), base=(0.08, 0.13, 0.04), glow=0.4)], 600 + i) for i in range(3)])
ar = np.array([(rng.uniform(0, 6.283), 3.9 * math.sqrt(rng.uniform())) for _ in range(900)])
x, y = COO[0] + ar[:, 1] * np.cos(ar[:, 0]), COO[1] + ar[:, 1] * np.sin(ar[:, 0])
z = h1(x, y)[0]
ok = (z > -0.85) & (z < COO_Z - 0.30) & (nz(x, y, 1.6, 251) > -0.05)
pts = np.stack([x, y, z], -1)[ok]
put("weed", WE, np.array(pts), 3, 0.6, 1.0, 0.1)


# Fallen stems, crumbs and loose silica.
def bit(name, mat, seed, L, r):
    g, B = np.random.default_rng(seed), Batch()
    t = np.linspace(-0.5, 0.5, 9)
    P = np.stack([t * L, 0.10 * L * np.sin(t * g.uniform(2, 6)), 0.012 * np.sin(t * 7) + r * 0.7], -1)
    v, f, uv = tube(P, r * (1 + 0.12 * np.sin(t * 19)), 8, (1, 10))
    B.add(v, f, uv, tone=g.normal(0, 0.4))
    if L > 0.4:
        P2, _ = path_from(P[6], unit(np.array([1, g.choice([-0.7, 0.7]), 0.02])), L * 0.4, 6, g, 0.06, 0)
        P2[:, 2] = r * 0.7
        v, f, uv = tube(P2, r * 0.8, 8, (1, 10))
        B.add(v, f, uv)
    return B.build(name, [mat], link=False)


BI = collection("bi", [bit(f"b{i}", DEAD, 700 + i, L, r) for i, (L, r) in enumerate([(0.9, 0.024), (0.6, 0.02), (0.35, 0.022), (0.2, 0.014), (0.13, 0.012), (0.28, 0.012), (0.7, 0.013)])])
n = 24000
x, y = rng.uniform(-19, 16, n), rng.uniform(-9, 25, n)
z, at = h1(x, y, True)
at = {k: v[0] for k, v in at.items()}
p_ = np.where(dry(at), 0.35 + 0.65 * smooth(-0.1, 0.2, nz(x, y, 4, 211)), 0.05) * ((at["cool"] > 0) & (at["hot"] > 1.0) & (at["flood"] > 0.1))
ok = rng.uniform(size=n) < p_
big_ok = np.minimum.reduce([np.hypot(x - q[0], y - q[1]) for q in NODE_XY.values()]) > 0.5
ok &= big_ok
P = np.stack([x, y, z[0]], -1)[ok]
n = len(P)
scatter("bits", BI, P, np.stack([rng.normal(0, 0.06, n), rng.normal(0, 0.06, n), rng.uniform(0, 6.28, n)], -1), rng.uniform(0.6, 1.1, n), rng.choice(7, n, p=[0.07, 0.10, 0.17, 0.2, 0.2, 0.16, 0.10]))
log("bits", n)
SR = rock_variants(6, SILICA, 5, 3, 0.8, "srock")
DR = rock_variants(5, material("drock", lambda g: g.bsdf(g.mix(g.noise(g.pos(), 9, 7, 0.65), (0.10, 0.075, 0.055), (0.36, 0.28, 0.20)), 0.85, g.bump(g.noise(g.pos(), 20, 6), 0.7, 0.02))), 8, 3, 0.4, "drock")
for nm, col, kinds, n, want in (("chips", SR, 6, 16000, True), ("grit", DR, 5, 16000, False)):
    x, y = rng.uniform(-19, 20, n), rng.uniform(-9, 26, n)
    z, at = h1(x, y, True)
    s, hot, fl, co = (at[k][0] for k in ("sint", "hot", "flood", "cool"))
    ok = (rng.uniform(size=n) < (np.clip(s, 0.04, 1) if want else 1 - s) * smooth(-0.25, 0.25, nz(x, y, 1.7, 261))) & (hot > 0.6) & (co > -0.2) & (fl > -0.4)
    P = np.stack([x, y, z[0]], -1)[ok]
    n = len(P)
    sc = 0.006 + 0.05 * rng.uniform(size=n) ** 6 + 0.012 * rng.uniform(size=n)
    scatter(nm, col, P, rng.uniform(0, 6.28, (n, 3)), sc, rng.integers(0, kinds, n))
log("litter")


# ─── THE BROKEN BLOCK: stems locked inside layered silica ───────────────────
def block_mat(g):
    o = g.coord("Object")
    x, y, z = g.xyz(o)
    w = g.noise(o, 2.2, 5, 0.6)
    v = z + (w - 0.5) * 0.10
    lam = g.noise(g.vec(x * 0.5, y * 0.5, v * 34.0), 1.0, 5, 0.65)
    bands = g.noise(g.vec(x * 0.2, y * 0.2, v * 9.0), 1.0, 2, 0.5)
    c = g.mix(g.step(0.36, 0.62, lam), (0.19, 0.175, 0.160), (0.54, 0.495, 0.43))
    c = g.mix(g.step(0.50, 0.60, bands) * 0.72, c, (0.105, 0.080, 0.062))
    c = g.mix(g.step(0.56, 0.66, g.noise(o, 1.7, 6)) * 0.35, c, (0.46, 0.285, 0.13))
    front = g.attr("front")
    outc = g.mix(g.step(0.3, 0.7, g.noise(o, 6, 7, 0.65)), (0.50, 0.44, 0.35), (0.80, 0.755, 0.67))
    c = g.mix(front, outc, c)
    f = g.noise(o, 30, 5, 0.7)
    return g.bsdf(c, 0.66 - front * 0.30, g.bump(lam * 0.45 * front + f * 0.4, 0.55, 0.018), Specular_IOR_Level=0.45)


def cut_mat(g):
    """Cross-section of a stem: skin, pale tissue, dark ring, small water strand."""
    r = g.attr("rad")
    n = g.noise(g.coord("Object"), 60, 4, 0.6)
    cells = g.voronoi(g.coord("Object"), 95, "DISTANCE_TO_EDGE")
    c = g.ramp(r + (n - 0.5) * 0.16, (0.0, (0.050, 0.030, 0.018)), (0.13, (0.060, 0.036, 0.021)), (0.20, (0.300, 0.225, 0.140)), (0.46, (0.390, 0.315, 0.215)), (0.56, (0.170, 0.110, 0.062)),
               (0.64, (0.320, 0.245, 0.155)), (0.88, (0.375, 0.300, 0.205)), (0.955, (0.085, 0.052, 0.031)))
    c = g.mix((1 - g.step(0.0, 0.12, cells)) * 0.40, c, (0.13, 0.082, 0.046))
    c = g.mix(g.step(0.42, 0.62, g.noise(g.coord("Object"), 7, 5, 0.6)) * 0.45, c, (0.46, 0.415, 0.345))  # silica clouds part of the tissue
    return g.bsdf(c, 0.36, Specular_IOR_Level=0.45)


def make_block(loc, yaw, W=1.7, D=0.95, H=0.92):
    g = np.random.default_rng(77)
    import bmesh
    n = 120
    B = Batch()
    # Top and sides are rough crust, the front (towards -y) is a clean break.
    us = np.linspace(0, 1, n)

    def shape(u, v, q):  # u across, v up, q depth 0..1
        wdt = 0.5 * W * (1 - 0.10 * v + 0.05 * np.sin(v * 7))
        x = (u * 2 - 1) * wdt
        top = H * (1 - 0.10 * (u * 2 - 1) ** 2 + 0.10 * fbm(u * 3.0 + 2, q * 2.0, 3, seed=301) - 0.18 * smooth(0.75, 1.0, u))
        yb = -0.5 * D + q * D
        return x, yb, v * top

    def sheet(U, Vv, Qq, front):
        x, y, z = shape(U, Vv, Qq)
        a = 0.03 if front else (0.03 + 0.07 * np.clip(Qq * 3, 0, 1))[..., None][..., 0]
        d1, d2 = fbm(x * 3 + 9 * y, z * 3 - 5 * y, 4, seed=311), fbm(x * 4 - 7 * y, z * 4 + 6 * y, 4, seed=317)
        edge = np.clip(np.minimum.reduce([U, 1 - U, 1 - Vv + 1e-9]) * 14, 0, 1) if front else 1.0
        P = np.stack([x + d2 * a, y + d1 * a * (1 if front else 1), z + d2 * a * 0.6 - (0.0 if front else 0)], -1)
        P[..., 1] += 0
        i, j = np.meshgrid(np.arange(U.shape[0] - 1), np.arange(U.shape[1] - 1), indexing="ij")
        m = U.shape[1]
        q = np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1], -1).reshape(-1, 4)
        B.add(P.reshape(-1, 3), q, mat=0, front=1.0 if front else 0.0)

    A, C = np.meshgrid(us, us, indexing="ij")
    sheet(A, C, np.zeros_like(A), True)
    sheet(A, np.ones_like(A), C, False)
    sheet(np.zeros_like(A), C, A, False)
    sheet(np.ones_like(A), C, A, False)
    sheet(A, C, np.ones_like(A), False)

    def face_y(x, z):  # the broken face, for arrays
        return -0.5 * D + 0.03 * fbm(np.asarray(x) * 3 - 9 * 0.5 * D, np.asarray(z) * 3 + 5 * 0.5 * D, 4, seed=311)

    spots = []
    for _ in range(400):  # stems lying across the layers, cut by the break
        if len(spots) >= 20:
            break
        x, z = g.uniform(-0.68, 0.62), g.choice([0.20, 0.27, 0.50, 0.57, 0.63]) + g.normal(0, 0.03)
        r = g.choice([0.026, 0.030, 0.055, 0.062, 0.048])
        if any(math.hypot(x - a, z - b) < r + c + 0.012 for a, b, c in spots) or any(abs(x - u) < r + 0.045 for u in (-0.33, 0.13, 0.42)):
            continue
        spots.append((x, z, r))
        el, sl = g.uniform(0.55, 1.0), g.uniform(-0.3, 0.3)
        t = np.linspace(0, 6.283, 41)[:-1]
        k = np.linspace(0, 1, 9)
        wob = 1 + 0.05 * np.sin(3 * t + x * 40) + 0.03 * np.sin(5 * t + z * 60)

        def ring(q):  # flush with the stone
            X, Z = x + q * r * wob * np.cos(t), z + q * r * wob * el * np.sin(t) + sl * q * r * 0.4 * np.cos(t)
            return np.stack([X, face_y(X, Z) - 0.0030, Z], -1)

        Vv = np.concatenate([ring(q) for q in k] + [ring(1.0) + [0, 0.02, 0]])
        i, j = np.meshgrid(np.arange(9), np.arange(40), indexing="ij")
        q = np.stack([i * 40 + j, i * 40 + (j + 1) % 40, (i + 1) * 40 + (j + 1) % 40, (i + 1) * 40 + j], -1).reshape(-1, 4)
        B.add(Vv, q, mat=1, rad=np.concatenate([np.repeat(k, 40), np.ones(40)]))
    for x0, r in ((-0.33, 0.034), (0.13, 0.030), (0.42, 0.022)):  # upright stems that run through the layers and out of the top
        z = np.linspace(0.02, H * 1.0 + g.uniform(0.25, 0.55), 40)
        xs = x0 + 0.03 * np.sin(z * 4 + x0 * 9)
        ys = face_y(xs, np.minimum(z, H)) + r * 1.15 + np.clip(z - H * 0.78, 0, 0.22) * 0.9
        v, f, uv = tube(np.stack([xs, ys, z], -1), r * np.linspace(1, 0.8, 40), 14, (1, 10))
        B.add(v, f, uv, mat=2, tone=0.2)
        zc, across = np.linspace(0.03, H * 0.90, 60), np.linspace(-1, 1, 17)  # cut lengthwise by the break: a flat band in the stone
        Z, Q = np.meshgrid(zc, across, indexing="ij")
        X = x0 + 0.03 * np.sin(Z * 4 + x0 * 9) + Q * r * (1 + 0.10 * np.sin(Z * 23 + x0 * 7) + 0.05 * np.sin(Z * 61))
        i, j = np.meshgrid(np.arange(59), np.arange(16), indexing="ij")
        B.add(np.stack([X, face_y(X, Z) - 0.0030, Z], -1).reshape(-1, 3), np.stack([i * 17 + j, i * 17 + j + 1, (i + 1) * 17 + j + 1, (i + 1) * 17 + j], -1).reshape(-1, 4), mat=1, rad=np.abs(Q).ravel())
        m = (z > H * 0.88) & (z < H + 0.72 * (z[-1] - H))  # above the stone a lumpy silica coat, open at the top, with the stem inside
        lift = np.clip((z[m] - H) / 0.35, 0, 1)
        zz = np.linspace(z[m][0], z[m][-1], 48)
        coat = r + 0.010 + 0.034 * (1 - np.interp(zz, z[m], lift)) + 0.030 * fbm(zz * 13 + x0 * 31, zz * 0 + x0 * 17, 3, seed=333)
        coat[-3:] = np.minimum(coat[-3:], [r + 0.016, r + 0.010, r + 0.003])  # the coat thins out at its upper end
        v, f, uv = tube(np.stack([np.interp(zz, z[m], xs[m]), np.interp(zz, z[m], ys[m]), zz], -1), coat, 22, (1, 10))
        out = v - np.stack([np.interp(v[:, 2], z[m], xs[m]), np.interp(v[:, 2], z[m], ys[m]), v[:, 2]], -1)
        out /= np.linalg.norm(out, axis=1, keepdims=True) + 1e-6
        v = v + (fbm(v[:, 0] * 14 + v[:, 1] * 6, v[:, 2] * 12 - v[:, 1] * 9, 4, seed=331) * 0.034)[:, None] * out
        B.add(v, f, uv, mat=3)
    ob = B.build("block", [material("block", block_mat), material("cut", cut_mat), DEAD, SILICA])
    ob.location, ob.rotation_euler = loc, (math.radians(-9), 0.05, yaw)
    return ob


BLK = (0.05, 17.35)
# The break faces standpoint c.
make_block((BLK[0], BLK[1], hz(*BLK) - 0.07), math.atan2(BLK[1] - 15.0, BLK[0] - 1.0) - math.pi / 2)
k = 26
a, r = rng.uniform(0, 6.283, k), rng.uniform(0.7, 1.5, k)
x, y = BLK[0] + r * np.cos(a), BLK[1] + r * np.sin(a)
ok = np.hypot(x - 1, y - 15) > 1.3
scatter("rubble", SR, np.stack([x, y, h1(x, y)[0] + 0.01], -1)[ok], rng.uniform(0, 6.28, (ok.sum(), 3)), (0.03 + 0.10 * rng.uniform(size=k) ** 2)[ok], rng.integers(0, 6, ok.sum()))


# ─── THE ARACHNID ───────────────────────────────────────────────────────────
def chitin(g):
    o = g.coord("Object")
    n = g.noise(o, 60, 5, 0.65)
    c = g.mix(g.step(0.3, 0.7, n), (0.060, 0.028, 0.013), (0.205, 0.105, 0.045))
    c = g.mix(g.attr("seam") * 0.8, c, (0.40, 0.26, 0.135))
    return g.bsdf(c, 0.36, g.bump(g.voronoi(o, 210) + n * 0.4, 0.35, 0.003), Specular_IOR_Level=0.5)


def trigonotarbid(name, mats, seed=3):
    """Head towards +X, stem below along X. Body 0.20 long (2 cm): domed front shield with eyes, waistless segmented rear in three rows of plates."""
    g, B = np.random.default_rng(seed), Batch()

    def dome(x0, x1, w, h, groove, segs, z0):
        nu, nv = 110, 90
        u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 2 * np.pi, nv), indexing="ij")
        hw = w * np.sqrt(np.clip(1 - np.abs(2 * u - 1) ** 2.4, 0.0005, 1))
        y, z = hw * np.cos(v), np.sin(v)
        up = z > 0
        zz = z0 + np.where(up, h, h * 0.45) * z * (hw / w) ** 0.9
        s = np.zeros_like(u)
        if segs:
            f = u * segs - np.floor(u * segs)
            s = np.exp(-((f - 0.5) / 0.10) ** 2) * up
            lat = np.exp(-((np.abs(np.cos(v)) - 0.55) / 0.055) ** 2) * up
            s = np.maximum(s, lat * 0.9)
        zz = zz - groove * s
        i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing="ij")
        q = np.stack([i * nv + j, i * nv + j + 1, (i + 1) * nv + j + 1, (i + 1) * nv + j], -1).reshape(-1, 4)
        B.add(np.stack([x0 + (x1 - x0) * u, y, zz], -1).reshape(-1, 3), q, mat=0, seam=s.ravel())

    dome(-0.108, 0.026, 0.050, 0.034, 0.0045, 8, 0.050)
    dome(0.012, 0.094, 0.037, 0.030, 0.0, 0, 0.050)
    for s in (1, -1):  # one middle pair of eyes and a group on each side
        ball(B, [0.070, 0.006 * s, 0.078], 0.0062, 10, mat=1)
        ball(B, [0.062, 0.026 * s, 0.070], 0.0050, 10, mat=1)
        ball(B, [0.071, 0.024 * s, 0.067], 0.0038, 10, mat=1)
        limb(B, [(0.086, 0.010 * s, 0.050, 0.010), (0.102, 0.011 * s, 0.046, 0.0105), (0.107, 0.010 * s, 0.032, 0.007), (0.100, 0.006 * s, 0.022, 0.0018)], 14, 10, mat=0)
        limb(B, [(0.074, 0.022 * s, 0.044, 0.007), (0.105, 0.042 * s, 0.056, 0.006), (0.130, 0.036 * s, 0.044, 0.005), (0.142, 0.024 * s, 0.020, 0.003)], 16, 10, mat=0)
        for k, (bx, fx, out, kn) in enumerate(((0.066, 0.205, 0.090, 0.105), (0.052, 0.105, 0.125, 0.120), (0.038, -0.045, 0.130, 0.120), (0.026, -0.150, 0.115, 0.112))):
            e = 0.045 * s
            j = g.normal(0, 0.006, 3)
            rows = [(bx, 0.024 * s, 0.044, 0.0095), (bx * 0.75 + fx * 0.25, (out * 0.72) * s, kn + j[0], 0.0092), (bx * 0.5 + fx * 0.5, out * s, kn * 0.88 + j[1], 0.0080),
                    (bx * 0.15 + fx * 0.85, out * 0.80 * s, 0.040, 0.0056), (fx, e * 1.15, 0.004, 0.0042), (fx * 1.04 + 0.006 * np.sign(fx - 0.03), e * 0.95, -0.006, 0.0022)]
            limb(B, rows, 34, 10, mat=0)
            Q = crom(rows, 26)
            for q in Q[8:]:  # stiff hairs
                for _ in range(3):
                    d = unit(np.array([g.normal(), g.normal(), g.normal() + 0.3]))
                    v, f, uv = tube(q[:3] + np.outer([0, 0.5, 1], d) * 0.019, [0.0011, 0.0008, 0.0003], 4)
                    B.add(v, f, uv, mat=0)
    return B.build(name, mats)


# It clings to a leaning dead stem, about eye level at standpoint d.
S0, S1 = np.array([-8.15, 10.10, 0.0]), np.array([-7.20, 9.62, 1.95])
S0[2] = hz(S0[0], S0[1]) - 0.1
t = np.linspace(0, 1, 40)[:, None]
SP = S0 + (S1 - S0) * t + np.sin(t * 3.14) * np.array([[0.04, 0.05, 0.10]])
B = Batch()
v, f, uv = tube(SP, np.linspace(0.066, 0.040, 40) * np.concatenate([np.ones(37), [0.97, 0.90, 0.80]]) * (1 + 0.05 * np.sin(np.linspace(0, 40, 40))), 18, (2, 10))
B.add(v, f, uv, tone=0.1)
fork(B, SP[17], unit(np.array([-0.6, 0.3, 0.8])), 0.032, 0.5, 1, np.random.default_rng(6), 0.5, 0.8, up=0.0)
tip, along = SP[-1], unit(SP[-1] - SP[-3])
e1 = unit(np.cross(along, [0, 0, 1.0]))
e2 = np.cross(along, e1)
torn = np.random.default_rng(41)
for a in np.linspace(0, 6.283, 23)[:-1] + torn.uniform(-0.12, 0.12, 22):  # broken off: one side of the wall tore out longer than the other
    d = e1 * math.cos(a) + e2 * math.sin(a)
    L = 0.012 + (0.030 + 0.075 * max(0.0, math.cos(a - 2.2)) ** 2) * torn.uniform(0.25, 1.0)
    k = np.linspace(0, 1, 5)
    v, f, uv = tube(tip + d * 0.025 - along * 0.03 + np.outer(k * (L + 0.03), along) + np.outer(k ** 2 * L * torn.uniform(-0.15, 0.2), d), 0.0095 * np.array([1, 1, 0.9, 0.7, 0.3]) * torn.uniform(0.8, 1.2), 6)
    B.add(v, f, uv, tone=torn.normal(0, 0.3))
B.build("perch", [DEAD])
EYE_D = np.array([-7.0, 8.5, hz(-7.0, 8.5) + 1.65])
mi = 24
ax = unit(SP[mi - 2] - SP[mi + 2])  # head down
side_to_eye = unit((EYE_D - SP[mi]) + np.array([0.55, 0, 0.75]))
up_ = unit(side_to_eye - ax * np.dot(side_to_eye, ax))
from mathutils import Matrix  # noqa
bug = trigonotarbid("bug", [material("chitin", chitin), material("eye", lambda g: g.bsdf((0.008, 0.006, 0.006), 0.08, Specular_IOR_Level=0.8))])
yy = np.cross(up_, ax)
M = np.eye(4)
M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = ax, yy, up_, SP[mi] + up_ * 0.046
BS = 0.70
def cling(mi, turn, s):
    ax = unit(SP[mi - 2] - SP[mi + 2]) * turn
    u = unit(side_to_eye - ax * np.dot(side_to_eye, ax))
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = ax * s, np.cross(u, ax) * s, u * s, SP[mi] + u * 0.048
    return Matrix(m.tolist())
bug.matrix_world = cling(24, 1, BS)
small = bug.copy()
bpy.context.scene.collection.objects.link(small)
small.matrix_world = cling(32, 1, 0.27)
log("bug at", np.round(M[:3, 3], 2))


# ─── STEAM ──────────────────────────────────────────────────────────────────
def steam(g):
    geo = g.node("ShaderNodeNewGeometry")
    lw = g.node("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    face = 1 - V(g, lw.outputs["Facing"])
    p = V(g, geo.outputs["Position"])
    n = g.noise(g.vm("MULTIPLY", p, (1.0, 1.0, 0.65)), g.attr("freq"), 6, 0.6, 0.6)
    a = (face * face) ** 2.2 * g.step(0.30, 0.72, n) * g.attr("dens") * (1 - V(g, geo.outputs["Backfacing"]))
    tr = g.node("ShaderNodeBsdfTransparent")
    glow = g.m("MAXIMUM", g.vm("DOT_PRODUCT", g.vm("SCALE", V(g, geo.outputs["Incoming"]), scale=-1.0), SD), 0.0) ** 4
    return g.mix_shader(a, tr.outputs[0], g.emission(g.mix(glow, (0.98, 0.99, 1.0), (1.35, 1.20, 1.0)), 2.1))


def plume(B, x, y, z, R, H, n, dens, lean=(-0.35, 0.25)):
    for k in range(n):
        t = (k + rng.uniform(0, 0.8)) / n
        c = np.array([x + lean[0] * H * t ** 1.4 + rng.normal(0, R * 0.40), y + lean[1] * H * t ** 1.4 + rng.normal(0, R * 0.40), z + H * t])
        s = R * (0.55 + 1.15 * t) * rng.uniform(0.75, 1.2)
        u, w = np.meshgrid(np.linspace(0.001, np.pi - 0.001, 17), np.linspace(0, 2 * np.pi, 28, endpoint=False), indexing="ij")
        q = np.stack([np.sin(u) * np.cos(w), np.sin(u) * np.sin(w), np.cos(u) * 0.85], -1).reshape(-1, 3) * s + c
        i, j = np.meshgrid(np.arange(16), np.arange(28), indexing="ij")
        B.add(q, np.stack([i * 28 + j, (i + 1) * 28 + j, (i + 1) * 28 + (j + 1) % 28, i * 28 + (j + 1) % 28], -1).reshape(-1, 4), dens=dens * (1 - 0.75 * t) * min(1, 0.4 + t * 6), freq=1.1 / R)


B = Batch()
plume(B, HOT[0] + 0.6, HOT[1] + 0.8, HOT_Z + 0.15, 1.5, 10, 11, 0.50)
st_ob = B.build("steam", [material("steam", steam)])
st_ob.visible_shadow = False
for p_ in st_ob.data.polygons:
    p_.use_smooth = True
bpy.app.handlers.render_pre.append(lambda *a: setattr(bpy.context.scene.cycles, "transparent_max_bounces", 28))

HAZE["color"] = (0.70, 0.72, 0.74)
sky_world(SUN_AZ, SUN_EL, strength=0.115, clouds=0.42, cloud_scale=0.42, seed=3.4, cloud_col=(1.10, 1.03, 0.94), shade_col=(0.58, 0.60, 0.64), dust=2.2, horizon_haze=0.75)
add_sun(SUN_AZ, SUN_EL, 4.8, (1, 0.90, 0.74), 0.7)

NODES = {k: (x, y, round(hz(x, y) + 1.65, 3), 0) for k, (x, y) in NODE_XY.items()}
log(NODES)
render(NODES, "devonian", exposure=arg("ev", 0.0), look="AgX - Medium High Contrast", bounces=4)
