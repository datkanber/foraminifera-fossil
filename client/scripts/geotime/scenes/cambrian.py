# Early Cambrian: a shallow muddy shelf sea (Chengjiang, today Yunnan, China), about 518 million years ago.
# SCALE: 1 unit = 10 cm. The visitor is shrunk ten times, so an 8 cm trilobite is 0.8 units long.
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa

reset()
SUN_AZ, SUN_EL = 24, 64
SD = sun_dir(SUN_AZ, SUN_EL)


def water(g, view):
    z = g.xyz(view)[2]
    return g.ramp(z * 0.5 + 0.5, (0.0, (0.020, 0.075, 0.080)), (0.44, (0.035, 0.165, 0.190)), (0.56, (0.060, 0.260, 0.290)), (0.80, (0.17, 0.52, 0.53)), (1.0, (0.34, 0.76, 0.74)))


HAZE.update(color=water, density=1 / 29.0, sun=SD, glow=(0.42, 0.86, 0.80), strength=1.0)
from plants import *  # noqa
from creatures import *  # noqa

rng = np.random.default_rng(11)
NODE_XY = {"a": (0.0, 0.0), "b": (7.5, 8.0), "c": (2.2, 8.8), "d": (9.0, -1.0)}
LINKS = ["ac", "cb", "bd", "da"]  # the walk is a loop
HERO = (1.80, 3.10)
HUMP = (11.10, 0.25)  # low swell of mud that carries the lobopodian


def trail(x):
    return 2.75 + 0.42 * np.sin(x * 0.75 - 0.95) - 0.02 * (x - 1.4)


def ground(x, y):
    r = np.hypot(x, y)
    warp = fbm(x / 5, y / 5, 3, seed=31)
    ph = (x * 0.35 + y * 0.94) / 0.92 + warp * 2.2
    rip = (1 - np.abs(np.sin(ph * np.pi))) ** 1.4 - 0.4
    where = smooth(-0.12, 0.22, fbm(x / 7 + 3, y / 7, 3, seed=35))
    z = 1.15 * fbm(x / 26, y / 26, 4, seed=30) * smooth(2, 16, r) + 0.060 * rip * where + 0.05 * fbm(x / 1.1, y / 1.1, 5, 0.6, seed=37)
    z += 0.48 * np.exp(-1.1 * (((x - HUMP[0]) / 1.25) ** 2 + ((y - HUMP[1]) / 0.85) ** 2) ** 1.3)
    z += smooth(22, 120, r) * fbm(x / 60, y / 60, 4, seed=39) * 9
    fine = 1 - smooth(5, 16, r)
    z += fine * 0.010 * fbm(x / 0.10, y / 0.10, 4, 0.6, seed=41)
    # Furrow ploughed by the crawling trilobite: two lobes with slanting scratches.
    s = (y - trail(x)) / np.sqrt(1 + (0.315 * np.cos(x * 0.75 - 0.95)) ** 2)
    a = np.abs(s)
    on = smooth(-8.5, -7.2, x) * (1 - smooth(HERO[0] - 0.35, HERO[0] - 0.05, x)) * (a < 0.8)
    z = z * (1 - on * smooth(0.42, 0.2, a) * 0.65)
    z += on * (-0.075 * np.exp(-((a - 0.145) / 0.085) ** 2) + 0.034 * np.exp(-((a - 0.335) / 0.05) ** 2) + 0.012 * np.exp(-(a / 0.03) ** 2))
    z += on * 0.014 * np.sin(2 * np.pi * (x / 0.085 - a * 9)) * np.exp(-((a - 0.15) / 0.10) ** 2)
    return z


# Burrow mounds with a hole on top: x, y, size. Each gets its own fine mesh, because the floor mesh is too coarse for a 1 cm hole.
BURROWS = [(-1.7, 3.6, 0.32), (-2.4, 3.95, 0.24), (2.9, -2.4, 0.34), (-3.2, -2.2, 0.28), (5.0, 1.6, 0.3), (-5.5, 1.0, 0.36), (3.6, 5.4, 0.26),
           (8.95, 6.35, 0.36), (9.65, 6.25, 0.27), (8.75, 5.65, 0.25), (9.45, 5.6, 0.32), (10.1, 6.75, 0.24)]
WORMS = [(11.15, -1.55, 0.30), (11.85, -1.15, 0.24), (10.75, -2.35, 0.26)]  # these holes are inhabited
BURROWS += WORMS


def mounds(x, y):
    return sum(s * 0.42 * np.exp(-1.6 * ((x - bx) ** 2 + (y - by) ** 2) / s ** 2) for bx, by, s in BURROWS)


def height(x, y):
    z = ground(x, y) + mounds(x, y)
    for bx, by, s in BURROWS:  # make room under the fine mesh
        z = z - 0.45 * s * smooth(1.15, 0.8, np.hypot(x - bx, y - by) / s)
    return z


def h1(x, y):
    return height(np.asarray(x, float)[None], np.asarray(y, float)[None])[0]


def mudfloor(g, cap=False):
    p = g.pos()
    n, f = g.noise(p, 0.6, 10, 0.66), g.noise(p, 14, 6, 0.75)
    c = g.ramp(n, (0.30, (0.112, 0.098, 0.078)), (0.5, (0.195, 0.175, 0.142)), (0.72, (0.300, 0.272, 0.225)))
    c = g.mix(g.step(0.52, 0.72, f) * 0.42, c, (0.50, 0.465, 0.40))
    c = g.mix(g.step(0.47, 0.35, f) * 0.45, c, (0.09, 0.075, 0.055))
    mat = g.step(0.52, 0.62, g.noise(p, 0.26, 10, 0.68))
    c = g.mix(mat * 0.78, c, g.mix(g.noise(p, 3.0, 8, 0.7), (0.060, 0.080, 0.028), (0.17, 0.185, 0.070)))
    if cap:  # fresh mud around the hole, darkness inside it
        c = g.mix(g.attr("fresh") * 0.72, c, g.mix(f, (0.20, 0.145, 0.085), (0.46, 0.36, 0.23)))
        c = g.mix(g.attr("hole"), c, (0.006, 0.005, 0.004))
    wrk = g.noise(g.vm("ADD", p, g.vm("SCALE", g.vec(n, f, n), scale=0.6)), 5.0, 5, 0.6, 1.4)
    return g.bsdf(c, 0.95, g.bump(f * 0.35 + wrk * mat * 0.7 + n * 0.2, 0.6, 0.035), Specular_IOR_Level=0.2)


FLOOR = dict(r0=0.15, r1=420, nr=arg("nr", 900), nt=arg("nt", 1700))
polar_terrain("floor", height, material("floor", mudfloor), **FLOOR)


def as_floor(x, y):
    """The mud as the coarse floor mesh shows it: smooth interpolation between the vertices of that mesh."""
    q = math.log(FLOOR["r1"] / FLOOR["r0"]) / (FLOOR["nr"] - 1)
    u, v = np.log(np.hypot(x, y) / FLOOR["r0"]) / q, np.arctan2(y, x) / (2 * np.pi) * FLOOR["nt"]
    i, j = np.floor(u), np.floor(v)

    def w(f):  # Catmull-Rom weights of four neighbours
        return [(-f + 2 * f ** 2 - f ** 3) / 2, (2 - 5 * f ** 2 + 3 * f ** 3) / 2, (f + 4 * f ** 2 - 3 * f ** 3) / 2, (f ** 3 - f ** 2) / 2]

    i0, j0 = i.min() - 1, j.min() - 1  # every vertex of the floor mesh is computed once
    r, t = np.meshgrid(FLOOR["r0"] * np.exp((i0 + np.arange(i.max() - i0 + 3)) * q), (j0 + np.arange(j.max() - j0 + 3)) * 2 * np.pi / FLOOR["nt"], indexing="ij")
    X, Y = r * np.cos(t), r * np.sin(t)
    Z = ground(X, Y) + mounds(X, Y)
    i, j, wu, wv = (i - i0).astype(int), (j - j0).astype(int), w(u - i), w(v - j)
    return sum(wu[a] * wv[b] * Z[i + a - 1, j + b - 1] for a in range(4) for b in range(4))


caps = Batch()
for bx, by, s in BURROWS:
    d, t = np.meshgrid(np.concatenate([np.linspace(0, 0.34, 26), np.linspace(0.36, 1.8, 48)]), np.linspace(0, 2 * np.pi, 72, endpoint=False), indexing="ij")
    wob = 1 + 0.12 * np.sin(t * 2 + bx) + 0.07 * np.sin(t * 3 + by * 5)  # nothing perfectly round
    X, Y = bx + d * s * np.cos(t), by + d * s * np.sin(t)
    hole = np.exp(-(d / (0.155 * wob)) ** 4)
    Z = ground(X, Y) + mounds(X, Y) + s * (0.07 * np.exp(-((d - 0.26 * wob) / 0.07) ** 2) - 0.85 * hole) + s * 0.05 * fbm(X * 9, Y * 9, 4, 0.6, seed=77) * smooth(0.2, 0.4, d) * smooth(1.0, 0.8, d)
    Z = Z + smooth(0.75, 1.1, d) * (as_floor(X, Y) - ground(X, Y) - mounds(X, Y)) + 0.004 - 0.011 * smooth(1.25, 1.8, d)  # runs out flat into the floor mesh
    n, m = d.shape
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m), indexing="ij")
    k = (j + 1) % m
    caps.add(np.stack([X, Y, Z], -1).reshape(-1, 3), np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + k, i * m + k], -1).reshape(-1, 4), hole=np.exp(-(d / 0.2) ** 4).ravel(), fresh=smooth(1.0, 0.3, d + 0.10 * np.sin(t * 3 + bx * 4)).ravel())
caps.build("burrows", material("burrow", lambda g: mudfloor(g, True)))
log("floor")

# ── Animals and sponges ──
EYE = material("eye", lambda g: g.bsdf((0.015, 0.010, 0.008), 0.12, Coat_Weight=0.6))


def shell(name, a, b, c):
    def build(g):
        p = g.coord("Object")
        x, y, z = g.xyz(p)
        t = g.attr("tone")
        n = g.noise(p, 9, 8, 0.65)
        col = g.mix(g.step(0.35, 0.68, n), a, b)
        col = g.mix(g.step(0.10, 0.03, g.m("ABSOLUTE", y)) * 0.35, col, c)
        col = g.mix(g.step(0.72, 0.98, t) * 0.45, col, (0.045, 0.028, 0.018))
        lens = g.attr("lens")
        col = g.mix(g.step(0.25, 0.65, lens), col, (0.016, 0.012, 0.010))
        return g.bsdf(col, 0.42 - lens * 0.25, g.bump(g.noise(p, 60, 4, 0.7) * 0.4 + n * 0.3, 0.35, 0.006), Coat_Weight=0.25, Coat_Roughness=0.3)
    return material(name, build)


TRI = shell("tri", (0.24, 0.105, 0.045), (0.46, 0.225, 0.095), (0.62, 0.36, 0.16))
TRI2 = shell("tri2", (0.115, 0.095, 0.060), (0.27, 0.215, 0.125), (0.42, 0.34, 0.20))
SKIN = material("radio", lambda g: g.bsdf(
    g.mix(g.step(-0.35, 0.45, g.xyz(g.geo("Normal"))[2]), (0.62, 0.45, 0.33),
          g.mix(g.step(0.42, 0.60, g.noise(g.coord("Object"), 13, 6, 0.6)), (0.33, 0.085, 0.050), (0.56, 0.20, 0.095))), 0.38,
    g.bump(g.noise(g.vm("MULTIPLY", g.coord("Object"), (26, 5, 5)), 1.5, 5), 0.35, 0.006), Coat_Weight=0.3))


def flapmat(g):
    t = g.attr("tone")
    c = g.mix(g.step(0.1, 1.0, t), (0.40, 0.115, 0.060), (0.72, 0.42, 0.25))
    tr = g.node("ShaderNodeBsdfTranslucent")
    g.put(tr.inputs[0], c)
    return g.mix_shader(0.45, g.bsdf(c, 0.35), tr.outputs[0])


FLAP = material("flap", flapmat)


def floor_at(x, y):
    return float(h1([x], [y])[0])


D = math.radians
slope = math.atan2(trail(HERO[0]) - trail(HERO[0] - 0.4), 0.4)
group("hero", trilobite("tri0", TRI, 15, 0, 0.42), (HERO[0], trail(HERO[0]), floor_at(HERO[0] + 0.5, trail(HERO[0])) + 0.015), slope, 0.95, 0.02)
for i, (x, y, yaw, s) in enumerate([(-2.5, 1.35, 200, 0.62), (3.4, 3.6, 70, 0.80), (-1.5, -2.6, -40, 0.85), (2.2, -1.9, 160, 0.50), (-4.6, 4.8, 15, 0.9), (4.75, 6.75, 215, 0.85),
                                    (9.4, 9.3, 120, 0.85), (6.4, 10.4, -65, 0.6), (-7.2, -1.2, 100, 0.8), (4.8, -5.2, 30, 0.9), (0.4, 7.6, -120, 0.85), (10.6, 5.2, 180, 0.7)]):
    group(f"t{i}", trilobite(f"tri{i + 1}", TRI if i % 3 else TRI2, 15, i + 1, 0.42, 0.25 * math.sin(i * 2.1)), (x, y, floor_at(x, y) + 0.02), D(yaw), s,
          rng.normal(0, 0.05), rng.normal(0, 0.05))
for i, (x, y, z, yaw, s, p, r) in enumerate([(-2.75, 6.93, 2.75, -14, 5.2, -0.08, 0.20), (15, 17, 6.5, 160, 4.2, 0.05, -0.15), (-15, -10, 5.5, 60, 4.8, 0.0, 0.1)]):
    group(f"r{i}", radiodont(f"rad{i}", SKIN, FLAP, EYE, i, 0.25 + 0.35 * i, 1.0 + i * 1.7), (x, y, z), D(yaw), s, p, r)


# ── Four more animals of the Chengjiang biota ──
def grid(n, m, closed=False):
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m if closed else m - 1), indexing="ij")
    k = (j + 1) % m
    return np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + k, i * m + k], -1).reshape(-1, 4)


def soft(name, a, b, c, rough=0.4, through=0.25, spots=9, coat=0.25):
    """Thin living cuticle: a mottled tone, dark where "tone" is 1, a little light shines through."""
    def build(g):
        p = g.coord("Object")
        n = g.noise(p, spots, 7, 0.65)
        col = g.mix(g.step(0.36, 0.66, n), a, b)
        col = g.mix(g.attr("tone"), col, c)
        tr = g.node("ShaderNodeBsdfTranslucent")
        g.put(tr.inputs[0], col)
        return g.mix_shader(through, g.bsdf(col, rough, g.bump(g.noise(p, 70, 4, 0.7) * 0.4 + n * 0.3, 0.3, 0.005), Coat_Weight=coat, Coat_Roughness=0.3), tr.outputs[0])
    return material(name, build)


def vetulicola(name, mat, bend=0.0):
    """Unit length, front at +X: a stiff boxy front part with an open mouth and five gill openings along a side groove, then a tail of seven rings set high on the back."""
    B = Batch()
    n, m = 150, 96
    s = np.linspace(0, 1, n)[:, None]
    t = np.linspace(0, 2 * np.pi, m, endpoint=False)[None]
    top = np.interp(s, [0, .05, .25, .55, .80, .93, 1], [.085, .110, .150, .172, .165, .135, .07])
    bot = np.interp(s, [0, .05, .25, .55, .80, .93, 1], [-.070, -.105, -.150, -.165, -.145, -.095, .0])
    top, bot = (np.convolve(np.pad(q[:, 0], 6, mode="edge"), np.ones(13) / 13, "valid")[:, None] for q in (top, bot))
    wid = 0.022 + 0.064 * np.sin(np.pi * np.clip(s * 0.93 + 0.05, 0, 1)) ** 0.6
    cs, sn = np.cos(t), np.sin(t)
    y = wid * np.sign(cs) * np.abs(cs) ** 0.75
    z = (top + bot) / 2 + (top - bot) / 2 * np.sign(sn) * np.abs(sn) ** 0.9
    groove = np.exp(-((z - 0.022 - 0.03 * s) / 0.013) ** 2) * smooth(0.10, 0.16, s) * smooth(0.98, 0.9, s)
    gill = sum(np.exp(-((s - q) / 0.022) ** 2) for q in (0.24, 0.39, 0.54, 0.69, 0.84)) * np.exp(-((z - 0.022 - 0.03 * s) / 0.020) ** 2)
    y = y * (1 - 0.13 * groove - 0.16 * gill)
    keel = np.exp(-((np.abs(sn) - 1) / 0.02) ** 2)
    x = 0.5 - 0.55 * s + 0 * t
    rim = np.exp(-(s / 0.025) ** 2)
    v = np.stack([x, y * (1 + 0.10 * rim), z], -1).reshape(-1, 3)
    B.add(v, grid(n, m, True), tone=np.clip(0.30 * groove + 0.85 * gill + 0.25 * keel + 0.22 * smooth(-0.02, 0.16, z), 0, 1).ravel())
    k = 14  # the inside of the mouth
    d = np.linspace(0, 1, k)[:, None]
    f = v.reshape(n, m, 3)[0][None] * [[[1, 1, 1]]]
    c = f.mean(1, keepdims=True)
    ins = c + (f - c) * (0.97 - 0.35 * d[..., None]) - np.array([0.13, 0, 0]) * d[..., None]
    B.add(ins.reshape(-1, 3), grid(k, m, True)[:, ::-1], tone=np.repeat(0.55 + 0.45 * smooth(0, 0.4, d[:, 0]), m))
    s = np.linspace(0, 1, 160)[:, None]  # tail
    fr = (s * 7) % 1.0
    hh = np.interp(s, [0, .10, .35, .65, .88, 1], [.036, .042, .070, .078, .052, .006]) * (1 + 0.07 * np.sin(np.pi * fr) ** 0.6)
    ww = np.interp(s, [0, .3, .8, 1], [.030, .026, .014, .003]) * (1 + 0.12 * np.sin(np.pi * fr) ** 0.6)
    x = 0.015 - 0.52 * s + 0 * t
    z = 0.075 + 0.035 * s - 0.02 * s ** 2 + hh * sn
    y = ww * cs + bend * s ** 2
    B.add(np.stack([x, y, z], -1).reshape(-1, 3), grid(160, m, True), tone=np.clip(0.75 * np.exp(-(np.minimum(fr, 1 - fr) / 0.07) ** 2) + 0.15 + 0 * t, 0, 1).ravel())
    return [B.build(name, mat)]


def misszhouia(name, mat, bend=0.0):
    """Unit length, head at +X. Two thin shields and nothing between them: a rounded head shield without eyes and one long undivided trunk shield."""
    B = Batch()
    nu = 90
    u = np.linspace(-1, 1, nu)[None]
    au = np.abs(u)
    for part in (1, 0):  # trunk, then the head shield that overlaps it
        v = np.linspace(0, 1, 170 if part else 100)[:, None]
        if part:
            X = 0.5 - 0.31 - 0.69 * v
            W = np.where(v > 0.86, 0.155 * np.sqrt(np.clip(1 - ((v - 0.86) / 0.14) ** 2, 0, 1)), np.interp(v, [0, .12, .35, .6, .86], [.168, .192, .206, .200, .155]))
            H = 0.074 * smooth(1.06, 0.55, v) + 0.012
        else:
            X = 0.5 - 0.35 * v
            W = 0.212 * np.clip(1 - (1 - np.clip(v / 0.72, 0, 1)) ** 2.1, 0, 1) ** 0.5 * (1 - 0.10 * smooth(0.72, 1, v))
            H = 0.108 * smooth(-0.05, 0.6, v) + 0.010
        Z = H * (1 - au ** 2.4) + 0.012 * np.exp(-(u / 0.16) ** 2) * (smooth(0, 0.3, v) if not part else smooth(1.0, 0.8, v)) + 0.012
        if not part:
            X = X - 0.035 * (1 - au ** 2) * smooth(0.75, 1, v) + 0.035 * au ** 4 * smooth(0.75, 1, v) * 0.4
        gut = np.exp(-(u / 0.095) ** 2) * (smooth(1.0, 0.93, v) if part else smooth(0.35, 0.45, v))
        if not part:
            for q in (0.50, 0.63, 0.76, 0.89):
                gut = np.maximum(gut, 0.8 * np.exp(-((v - q + 0.10 * au) / 0.022) ** 2) * smooth(0.42, 0.25, au))
        rim = 0.30 * smooth(0.90, 0.99, au) + (0.8 * np.exp(-((v - 0.075) / 0.028) ** 2) if part else 0)
        B.add(np.stack([X + 0 * u, u * W * 1.14 + bend * (0.4 - X) ** 2 * (X < 0.4), Z + 0 * u], -1).reshape(-1, 3), grid(len(v), nu)[:, ::-1], tone=np.clip(0.72 * gut + rim, 0, 1).ravel())
    t = np.linspace(0, 1, 26)
    for sd in (-1, 1):
        path = np.stack([0.46 + 0.20 * t - 0.12 * t ** 2, sd * (0.08 + 0.30 * t), 0.03 + 0.07 * np.sin(t * 2.6)], -1)
        v2, f, uv = tube(path, 0.0065 * (1.1 - t), 7)
        B.add(v2, f, uv, tone=0.5)
        for k in range(16):  # tips of the walking legs
            x0 = 0.34 - 0.70 * k / 15
            w = 0.165 if k > 13 else 0.185
            path = np.stack([x0 - 0.05 * t[:7] * 4, sd * (w * 0.8 + 0.075 * t[:7] * 4), 0.035 - 0.11 * t[:7]], -1)
            v2, f, uv = tube(path, 0.0055, 5)
            B.add(v2, f, uv, tone=0.35)
    return [B.build(name, mat)]


def microdictyon(centre, yaw, L=0.78):
    """Built in place, foot by foot: a soft trunk, ten pairs of thin legs, nine pairs of net-like plates above the first nine."""
    B, S = Batch(), Batch()
    ca, sa = math.cos(yaw), math.sin(yaw)

    def world(a, b):
        a, b = np.asarray(a, float), np.asarray(b, float)
        return centre[0] + ca * a - sa * b, centre[1] + sa * a + ca * b

    def mid(q):  # along the body, 0 = front
        q = np.asarray(q, float)
        a = L * (0.5 - q)
        return a, 0.045 * np.sin(q * 7.5 + 0.4)

    q = np.linspace(0, 1, 200)
    a, b = mid(q)
    X, Y = world(a, b)
    legs = 0.24 + 0.72 * np.linspace(0, 1, 10)
    lift = 0.115 + 0.012 * np.sin(q * 15) + 0.085 * smooth(0.22, 0.0, q) - 0.03 * smooth(0.9, 1, q)
    Z = h1(X, Y)
    Z = np.convolve(np.pad(Z, 12, mode="edge"), np.ones(25) / 25, "valid") + lift
    P = np.stack([X, Y, Z], -1)
    rad = 0.036 * np.interp(q, [0, .02, .10, .22, .5, .93, .985, 1], [.35, .55, .62, .85, 1, .92, .6, .15]) * (1 + 0.045 * np.sin(q * 2 * np.pi * 46))
    v, f, uv = tube(P, rad, 22)
    B.add(v, f, uv, tone=0.12)
    for k, ql in enumerate(legs):
        i = int(ql * 199)
        T = unit(P[min(i + 2, 199)] - P[i - 2])
        side = unit(np.cross(T, [0, 0, 1.0]))
        for sd in (-1, 1):
            root = P[i] + side * sd * 0.020 - [0, 0, 0.012]
            swing = 0.035 * math.sin(k * 2.1 + (sd > 0) * 2.4)
            fx, fy = P[i][:2] + side[:2] * sd * 0.115 - T[:2] * swing
            foot = np.array([fx, fy, floor_at(fx, fy) + 0.004])
            t = np.linspace(0, 1, 16)[:, None]
            path = root + (foot - root) * t + side * sd * 0.035 * np.sin(t * np.pi) + [0, 0, 0.022] * np.sin(t * np.pi)
            v, f, uv = tube(path, 0.0115 * (1 - 0.45 * t[:, 0]) * (1 + 0.08 * np.sin(t[:, 0] * 60)), 9)
            B.add(v, f, uv, tone=0.05)
            for c in (-1, 1):  # two small claws
                w = np.linspace(0, 1, 5)[:, None]
                v, f, uv = tube(foot + (side * sd * 0.020 + T * c * 0.007) * w - [0, 0, 0.006] * w ** 2, 0.0032 * (1.1 - w[:, 0]), 5)
                B.add(v, f, uv, tone=1.0)
            if k < 9:  # oval plate, slightly domed, on the flank above the leg
                e, r = np.meshgrid(np.linspace(0, 2 * np.pi, 40, endpoint=False), np.linspace(0, 1, 9))
                nrm = unit(side * sd * 0.88 + np.array([0, 0, 0.47]))
                upv = unit(np.cross(nrm, T))
                c0 = P[i] + nrm * (rad[i] * 0.86)
                a1, a2 = 0.034 * r * np.cos(e), 0.027 * r * np.sin(e)
                pts = c0 + a1[..., None] * T + a2[..., None] * upv + (0.016 * (1 - r ** 2) + 0.002)[..., None] * nrm
                S.add(pts.reshape(-1, 3), grid(9, 40, True) if sd > 0 else grid(9, 40, True)[:, ::-1], uv=np.stack([a1, a2], -1).reshape(-1, 2), tone=r.ravel())
    B.build("lobo", LOBO)
    S.build("plates", PLATE)
    return P


def plate(g):
    uv = g.coord("UV")
    e = g.voronoi(uv, 95.0, "DISTANCE_TO_EDGE", 0, 0.25)
    net = g.step(0.05, 0.16, e)  # 1 inside a mesh
    c = g.mix(net, (0.58, 0.50, 0.34), (0.045, 0.030, 0.022))
    c = g.mix(g.step(0.86, 0.96, g.attr("tone")), c, (0.50, 0.42, 0.28))
    return g.bsdf(c, 0.4, g.bump(1.0 - net, 0.6, 0.004), Coat_Weight=0.3)


VET = soft("vet", (0.42, 0.24, 0.13), (0.74, 0.52, 0.31), (0.085, 0.035, 0.025), 0.36, 0.22, 7)
MIS = soft("mis", (0.20, 0.110, 0.045), (0.38, 0.235, 0.105), (0.045, 0.022, 0.014), 0.72, 0.10, 11, 0.03)
LOBO = soft("lobo", (0.42, 0.20, 0.155), (0.68, 0.40, 0.30), (0.13, 0.05, 0.04), 0.42, 0.25, 14)
WORM = soft("worm", (0.42, 0.22, 0.14), (0.66, 0.40, 0.27), (0.09, 0.04, 0.03), 0.42, 0.18, 16)
PLATE = material("plate", plate)
for i, (x, y, z, yaw, s, p, r) in enumerate([(2.28, 10.17, 1.86, 206, 0.66, 0.06, 0.08), (3.40, 12.1, 2.40, 165, 0.60, 0.02, -0.05), (0.8, 12.3, 2.00, 200, 0.62, -0.05, 0.04)]):
    group(f"v{i}", vetulicola(f"vet{i}", VET, (0.07, -0.05, 0.05)[i]), (x, y, z), D(yaw), s, p, r)
for i, (x, y, yaw, s) in enumerate([(1.38, 11.35, 222, 0.62), (0.15, 9.75, 250, 0.52), (13.0, 7.4, 20, 0.6)]):
    group(f"m{i}", misszhouia(f"mis{i}", MIS, (0.10, -0.14, 0.05)[i]), (x, y, floor_at(x, y) + 0.018), D(yaw), s, 0, rng.normal(0, 0.04))
LOBO_P = microdictyon(HUMP, D(152))
W = Batch()
for i, (bx, by, s) in enumerate(WORMS):  # Cricocosmia: ringed, a pair of small plates on every ring, thorny snout
    q = np.linspace(0, 1, 260)
    out, az = (0.36, 0.27, 0.22)[i], (2.6, 0.7, 4.0)[i]
    zb = floor_at(bx, by)
    rise = out + 0.42
    lean = np.clip(q * rise - 0.42, 0, None)
    bow = lean ** 1.7 * (0.75, 0.6, 0.9)[i]
    P = np.stack([bx + np.cos(az) * bow + 0.012 * np.sin(lean * 22), by + np.sin(az) * bow + 0.012 * np.cos(lean * 19) - 0.012, zb + 0.13 - 0.42 + q * rise - 0.35 * bow], -1)
    rad = 0.0225 * np.interp(q, [0, .85, .90, .925, .965, 1], [1, .95, .78, .95, .85, .25])
    rings = 0.5 + 0.5 * np.sin(q * rise / 0.0135 * 2 * np.pi)
    v, f, uv = tube(P, rad * (0.95 + 0.08 * rings), 20)
    W.add(v, f, uv, tone=np.concatenate([np.repeat(0.42 * (1 - rings) + 0.25 * (q > 0.92), 21), [0, 0]]))
    T = unit(np.gradient(P, axis=0))
    N1 = unit(np.cross(T, [math.cos(az), math.sin(az), 0.0]))
    N2 = np.cross(T, N1)
    for j in range(105, 232, 5):
        for sd in (-1, 1):
            w = np.linspace(0, 1, 4)[:, None]
            v, f, uv = tube(P[j] + N1[j] * sd * (rad[j] * 0.92 + 0.009 * w) - T[j] * 0.004 * w, 0.0062 * (1.08 - w[:, 0]), 7)
            W.add(v, f, uv, tone=1.0)
    for j in (240, 244, 248, 252, 256):
        for a in np.linspace(0, 2 * np.pi, 10, endpoint=False) + j:
            d = N1[j] * math.cos(a) + N2[j] * math.sin(a)
            w = np.linspace(0, 1, 4)[:, None]
            v, f, uv = tube(P[j] + d * (rad[j] * 0.9 + 0.011 * w) - T[j] * 0.006 * w, 0.0026 * (1.1 - w[:, 0]), 5)
            W.add(v, f, uv, tone=0.9)
W.build("worms", WORM)
log("miss", round(floor_at(1.38, 11.35), 2), "worm0", bx, floor_at(11.15, -1.55), "tube", floor_at(13.6, -0.9), "lobopod", LOBO_P[60].round(2), "worm tip", P[-1].round(2))


def spongy(name, a, b, turns, rows):
    """Skeleton net of fine needles: uneven, broken, fading towards the pale rim; silt lies in the folds."""
    def build(g):
        u, v, _ = g.xyz(g.coord("UV"))
        p = g.pos()
        n, f = g.noise(p, 1.7, 5, 0.6), g.noise(p, 11, 5, 0.7)
        w1, w2 = (n - 0.5) * 5.0 + (f - 0.5) * 0.9, (n - 0.5) * 3.0 - (f - 0.5) * 0.9
        lines = [g.step(0.27, 0.50, g.m("ABSOLUTE", g.m("FRACT", q) - 0.5)) for q in (u * turns + v * rows + w1, u * turns - v * rows + w2)]
        net = g.m("MAXIMUM", lines[0], lines[1] * 0.7) * g.step(0.36, 0.62, g.noise(p, 3.1, 4, 0.6)) * (1.0 - g.step(0.45, 0.95, v) * 0.8)
        c = g.mix(g.step(-0.5, 0.7, g.attr("tone") + (n - 0.5) * 2.2 + (f - 0.5) * 0.7), a, b)
        c = g.mix(net * 0.30, c, (0.80, 0.73, 0.58))
        c = g.mix(g.step(0.80, 1.0, v + (f - 0.5) * 0.12) * 0.55, c, (0.84, 0.78, 0.62))
        c = g.mix(g.step(0.35, 0.95, g.attr("fold") + (f - 0.5) * 1.1) * 0.62, c, (0.30, 0.27, 0.215))
        tr = g.node("ShaderNodeBsdfTranslucent")
        g.put(tr.inputs[0], c)
        return g.mix_shader(0.30, g.bsdf(c, 0.85, g.bump(net * 0.4 + f * 0.6, 0.6, 0.025)), tr.outputs[0])
    return material(name, build)


SP1, SP2 = spongy("sp1", (0.27, 0.150, 0.105), (0.70, 0.45, 0.30), 34, 26), spongy("sp2", (0.27, 0.215, 0.085), (0.68, 0.56, 0.27), 58, 17)
SP3 = material("sp3", lambda g: g.bsdf(g.mix(g.step(-0.2, 0.4, g.attr("tone")), (0.26, 0.095, 0.120), (0.62, 0.30, 0.30)), 0.8,
                                       g.bump(g.voronoi(g.pos(), 7.5), 0.8, 0.05)))
clusters = [(-4.6, -0.1), (4.7, 3.4), (-3.6, -4.4), (6.2, -2.6), (-1.0, 10.5), (9.8, 11.8), (4.4, 11.2), (-8.4, 6.6), (12.5, 2.0), (-10, -5), (1.5, -8.5)]
THICKET = [(13.6, -0.9, 0), (12.9, -3.2, 1), (11.2, -4.6, 0), (7.6, -4.3, 0), (15.8, 2.8, 1), (9.4, -5.4, 2)]  # tube sponges around standpoint d


def path_gap(x, y):
    """Distance to the nearest line between linked standpoints."""
    out = []
    for l in LINKS:
        p, q = np.array(NODE_XY[l[0]]), np.array(NODE_XY[l[1]])
        t = np.clip(np.dot(np.array([x, y]) - p, q - p) / np.dot(q - p, q - p), 0, 1)
        out.append(np.linalg.norm(p + t * (q - p) - [x, y]))
    return min(out)


def stand(B, x, y, H, r, R, wide, tone):
    """One thin-walled sponge on a broad, lobed foot that is sunk in the mud. wide: vase, else tube."""
    near = min(math.hypot(x - a, y - b) for a, b in NODE_XY.values()) < 9
    n, m, k = (34, 48, 16) if near else (18, 24, 9)
    t = np.linspace(0, 1, n)
    if wide:
        prof = 0.42 + 0.62 * smooth(0, 0.5, t) + 0.80 * t ** 2
    else:
        prof = 0.86 + 0.16 * np.sin(np.pi * t * 0.9) + 0.20 * t ** 2
    h = t * (H + 0.14)
    prof = r * (prof + (0.30 if wide else 0.42) * np.exp(-(h / 0.20) ** 2)) * (1 + 0.025 * np.sin(t * R.uniform(9, 16) + R.uniform(0, 6)))
    a = np.linspace(0, 2 * np.pi, m + 1)  # first and last column share a place, so the net closes
    ph, k1 = R.uniform(0, 6.28, 4), R.integers(5, 8)
    folds = np.sin(k1 * a[None] + ph[0] + 0.9 * t[:, None])
    wob = 1 + 0.05 * np.sin(2 * a[None] + ph[1]) + 0.035 * np.sin(3 * a[None] + ph[2] + t[:, None] * 2) + (0.045 if wide else 0.03) * folds + 0.10 * np.sin(4 * a[None] + ph[3]) * np.exp(-(h[:, None] / 0.17) ** 2)
    rad = prof[:, None] * wob
    d, bow = R.normal(0, 0.055, 2), R.normal(0, 0.035, 2)
    cen = np.stack([x + d[0] * h + bow[0] * H * t ** 2, y + d[1] * h + bow[1] * H * t ** 2, floor_at(x, y) - 0.14 + h], -1)
    lip = (t[:, None] ** 6) * r * (1.0 if wide else 0.45) * (0.16 * np.sin(2 * a[None] + ph[2]) + 0.08 * np.sin(5 * a[None] + ph[1]))

    def ring(q):
        return cen[:, None] + np.stack([q * np.cos(a), q * np.sin(a), lip], -1)

    out, ins = ring(rad), ring(rad - 0.13 * r)[::-1][:-k // 3]
    v = np.concatenate([out, ins])
    T = np.concatenate([t, t[::-1][:len(ins)]])
    uv = np.stack([np.broadcast_to(a / (2 * np.pi), v.shape[:2]), np.broadcast_to(T[:, None], v.shape[:2])], -1)
    fold = np.concatenate([np.clip(-folds, 0, 1) * (0.75 - 0.45 * t[:, None]) + 0.75 * np.exp(-((h[:, None] - 0.14) / 0.13) ** 2), np.full(ins.shape[:2], 0.25)])
    shade = np.concatenate([0.4 * t, 0.2 - 1.3 * smooth(0, 0.5, 1 - T[n:])])
    B.add(v.reshape(-1, 3), grid(len(v), m + 1)[:, ::-1], uv=uv.reshape(-1, 2), tone=tone + np.repeat(shade, m + 1), fold=fold.ravel())


KEEP = [(bx, by, 0.32) for bx, by, _ in BURROWS] + [(a, b, 1.5) for a, b in NODE_XY.values()] + [(1.38, 11.35, 0.4), (HUMP[0], HUMP[1], 0.5)]
KEEP += [(x, y, 0.45) for x, y in ((3.4, 3.6), (-4.6, 4.8), (4.75, 6.75), (9.4, 9.3), (6.4, 10.4), (-7.2, -1.2), (4.8, -5.2), (0.4, 7.6), (10.6, 5.2), (0.15, 9.75), (13.0, 7.4), HERO)]  # animals on the floor


def apart(P, gap):
    """Push the members of a cluster away from each other until their feet are free."""
    P = np.array(P, float)
    keep = [k for k in KEEP if np.hypot(P[:, 0] - k[0], P[:, 1] - k[1]).min() < 3.5]
    for _ in range(60):
        D2 = P[:, None] - P[None]
        L = np.linalg.norm(D2, axis=-1) + np.eye(len(P)) * 99
        need = np.clip((gap[:, None] + gap[None]) - L, 0, None)
        P += (D2 / L[..., None] * need[..., None] * 0.3).sum(1)
        for bx, by, free in keep:
            D1 = P - [bx, by]
            L1 = np.linalg.norm(D1, axis=1)
            P += D1 / L1[:, None] * np.clip(free + gap - L1, 0, None)[:, None]
    return P


# The tube sponges that carry the point "sponges", seen from standpoint d: x, y, height, radius.
GROUP = [(13.42, -0.90, 1.85, 0.170), (14.05, -1.75, 2.55, 0.195), (13.85, -0.10, 1.25, 0.135), (14.75, -0.75, 2.20, 0.170), (14.60, 0.65, 1.65, 0.150), (13.35, -1.62, 0.70, 0.120)]
tubes, vases, twigs = Batch(), Batch(), Batch()
near_trail, free = [], []
for i, (cx, cy) in enumerate(clusters + [tuple(rng.uniform(-34, 34, 2)) for _ in range(46)] + [c[:2] for c in THICKET]):
    if min(math.hypot(cx - a, cy - b) for a, b in NODE_XY.values()) < 2.6 or path_gap(cx, cy) < 1.9:
        continue
    kind = i % 3 if i < 57 else THICKET[i - 57][2]
    members = []
    for _ in range(rng.integers(4, 10) if kind < 2 else rng.integers(2, 4)):
        x, y = cx + rng.normal(0, 0.55), cy + rng.normal(0, 0.55)
        if kind < 2:
            H, r = (rng.uniform(0.9, 2.7), rng.uniform(0.10, 0.20)) if kind == 0 else (rng.uniform(0.5, 1.3), rng.uniform(0.22, 0.42))
            members.append((x, y, H, r, rng.uniform(-0.2, 0.3)))
            rng.normal(size=2), rng.uniform(), rng.normal(size=2)  # keeps the rest of the scene where it was
        else:
            branching_sponge(twigs, np.array((x, y, floor_at(x, y) - 0.05)), unit([rng.normal(0, 0.2), rng.normal(0, 0.2), 1]), rng.uniform(0.09, 0.14), rng.uniform(0.5, 0.8), 3, rng, rng.uniform(-0.2, 0.2))
        near_trail.append((abs(y - trail(x)) if -9 < x < 2.2 else 99, round(x, 1), round(y, 1), kind))
    if kind < 2:
        R = np.random.default_rng(500 + i)
        M = np.array(members)
        if i == 57:
            M = np.array([(*q, R.uniform(-0.1, 0.25)) for q in GROUP])
        else:
            M[:, :2] = apart(M[:, :2], M[:, 3] * (1.95 if kind else 1.5) + (0.03 if kind else 0.13))
        for x, y, H, r, tone in M:
            free.append((round(path_gap(x, y) - r * (1.9 if kind else 1.2), 2), round(x, 1), round(y, 1), kind))
            stand(tubes if kind == 0 else vases, x, y, H, r, R, kind == 1, tone)
log("closest to the trail", sorted(near_trail)[:2], "closest to a path", sorted(free)[:4])
tubes.build("tubes", SP1)
vases.build("vases", SP2)
twigs.build("twigs", SP3)

# A shoal of small early fish relatives (2 to 3 cm).
F = Batch()
body(F, [(0.5, 0, 0, .02, .03), (0.40, 0, 0.005, .055, .075), (0.15, 0, 0.01, .072, .115), (-0.15, 0, 0.005, .05, .10), (-0.4, 0, 0, .018, .055), (-0.52, 0, 0, .006, .03)], 40, 16)
kites(F, [[0.30, 0, 0.09]], [[-1, 0, 0.12]], [[0, 0, 1]], 0.62, 0.10, mat=0, tone=0.5)
fish = collection("fish", [F.build("fish", [material("fish", lambda g: g.bsdf(g.mix(g.step(-0.3, 0.5, g.xyz(g.geo("Normal"))[2]), (0.66, 0.60, 0.50), (0.24, 0.21, 0.13)), 0.25, Coat_Weight=0.5))], link=False)])
n = 13
c = np.array([4.45, 9.75, 2.15]) + rng.normal(0, 1, (n, 3)) * [0.45, 0.62, 0.24]
scatter("shoal", fish, c, np.stack([rng.normal(0, 0.1, n), rng.normal(0, 0.12, n), D(252) + rng.normal(0, 0.16, n)], -1), rng.uniform(0.20, 0.30, n), np.zeros(n, int))

# Shell debris on the floor and drifting particles in the water.
SH = material("bits", lambda g: g.bsdf(g.mix(g.rand(), (0.22, 0.17, 0.12), (0.68, 0.62, 0.52)), 0.7))
bits = rock_variants(4, SH, seed=5, detail=2, angular=0.9)
n = 9000
r, a = 0.35 + 24 * rng.uniform(0, 1, n) ** 0.7, rng.uniform(0, 6.283, n)
x, y = r * np.cos(a), r * np.sin(a)
for k in "bcd":  # small debris close to the other standpoints too
    r, a = 0.35 + 6 * rng.uniform(0, 1, 700) ** 0.7, rng.uniform(0, 6.283, 700)
    x, y = np.append(x, NODE_XY[k][0] + r * np.cos(a)), np.append(y, NODE_XY[k][1] + r * np.sin(a))
keep = np.abs(y - trail(x)) > 0.4
x, y = x[keep], y[keep]
scatter("debris", bits, np.stack([x, y, h1(x, y)], -1), rng.uniform(-1, 1, (len(x), 3)) * [0.4, 0.4, 3.14], rng.uniform(0.005, 0.032, len(x)) * np.where(np.arange(len(x)) < len(x) - 2050, 1, 0.55), rng.integers(0, 4, len(x)))
snow = rock_variants(2, material("snow", lambda g: g.emission((0.55, 0.85, 0.80), 0.75)), seed=6, detail=1, prefix="snow")
n = 2600
r, a, e = 0.9 + 15 * rng.uniform(0, 1, n) ** 0.55, rng.uniform(0, 6.283, n), rng.uniform(-0.1, 1, n)
P = np.stack([r * np.cos(a) * np.sqrt(1 - e ** 2), r * np.sin(a) * np.sqrt(1 - e ** 2), 1.4 + r * e], -1)
P = np.concatenate([P, P + [2.2, 8.8, 0], P + [9.0, -1.0, 0], P + [7.5, 8.0, 0]])  # around every standpoint
P = P[np.min([np.linalg.norm(P - [a, b, 1.6], axis=1) for a, b in NODE_XY.values()], 0) > 0.9]
n = len(P)
scatter("snow", snow, P, rng.uniform(0, 6, (n, 3)), rng.uniform(0.0025, 0.0065, n), rng.integers(0, 2, n))
log("placed")


# ── Light: sun rippled by the surface. A sheet high above only tints the shadow rays. ──
def gobo(g):
    p = g.pos()
    q = g.vm("ADD", p, g.vm("SCALE", g.vec(g.noise(p, 0.35, 3), g.noise(g.vm("ADD", p, (7, 2, 5)), 0.35, 3), 0), scale=2.4))
    e = g.voronoi(q, 0.42, "DISTANCE_TO_EDGE")
    e2 = g.voronoi(g.vm("ADD", q, (3.3, 1.7, 0)), 0.75, "DISTANCE_TO_EDGE")
    line = g.step(0.17, 0.0, e) ** 2.2 + (g.step(0.12, 0.0, e2) ** 2.0) * 0.5
    t = g.node("ShaderNodeBsdfTransparent")
    g.put(t.inputs[0], g.vm("SCALE", g.vec(1, 1, 1), scale=0.30 + line * 1.9))
    clear = g.node("ShaderNodeBsdfTransparent")
    return g.mix_shader(V(g, g.node("ShaderNodeLightPath").outputs["Is Shadow Ray"]), clear.outputs[0], t.outputs[0])


dens = HAZE["density"]
HAZE["density"] = 0.0
q = 400.0
mesh_object("surface", [[-q, -q, 26], [q, -q, 26], [q, q, 26], [-q, q, 26]], np.array([[0, 1, 2, 3]]), material("gobo", gobo))
HAZE["density"] = dens
if arg("vol", 0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 11))
    dom = bpy.context.object
    dom.scale = (90, 90, 29)
    m = bpy.data.materials.new("vol")
    m.use_nodes = True
    g = Graph(m.node_tree)
    vs = g.node("ShaderNodeVolumeScatter")
    g.put(vs.inputs["Color"], (0.55, 0.95, 0.90))
    vs.inputs["Density"].default_value = arg("vd", 0.012)
    vs.inputs["Anisotropy"].default_value = 0.55
    o = g.node("ShaderNodeOutputMaterial")
    g.t.links.new(vs.outputs[0], o.inputs["Volume"])
    dom.data.materials.append(m)

w = bpy.data.worlds.new("sea")
bpy.context.scene.world = w
w.use_nodes = True
g = Graph(w.node_tree)
d = g.coord("Generated")
z = g.xyz(d)[2]
x, y, _ = g.xyz(d)
up = g.m("MAXIMUM", z, 0.05)
s = g.vec(x / up, y / up, 0)
wob = g.noise(s, 2.6, 5, 0.6)
win = g.step(0.60, 0.80, z + (wob - 0.5) * 0.24)
glint = g.step(0.50, 0.75, g.noise(s, 5.5, 4, 0.6, 0.8))
col = g.mix(win * 0.9, water(g, d), g.mix(glint * 0.7, (0.42, 0.88, 0.85), (1.25, 1.45, 1.30)))
sg = g.m("MAXIMUM", g.vm("DOT_PRODUCT", d, SD), 0.0) ** 14
col = g.mix(sg * 0.8, col, (2.2, 2.4, 2.0))
bg = g.node("ShaderNodeBackground")
g.put(bg.inputs[0], col)
g.out(bg.outputs[0], "ShaderNodeOutputWorld")
add_sun(SUN_AZ, SUN_EL, 5.2, (0.78, 1.0, 0.90), 0.5)

eye = 1.65
NODES = {k: (x, y, floor_at(x, y) + eye, 0) for k, (x, y) in NODE_XY.items()}
log({k: tuple(round(v, 1) for v in n) for k, n in NODES.items()})
render(NODES, "cambrian", volume=bool(arg("vol", 0)), exposure=arg("ev", 0.25), look="AgX - Medium High Contrast")
