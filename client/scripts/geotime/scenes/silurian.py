# Silurian: a clear, warm shelf sea with small patch reefs (Much Wenlock Limestone, Wren's Nest, Dudley, England), about 428 million years ago.
# SCALE: 1 unit = 10 cm. The visitor is shrunk ten times: a 7 cm Calymene is 0.7 units long, a coral cell of 2.6 mm is 0.026 units wide.
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa

reset()
from sea import *  # noqa

SUN_AZ, SUN_EL = arg("az", -58.0), arg("el", 54.0)
CLEAR = ((0.030, 0.095, 0.100), (0.038, 0.190, 0.225), (0.066, 0.315, 0.365), (0.17, 0.56, 0.60), (0.40, 0.84, 0.82))
water_haze(CLEAR, visibility=arg("vis", 40.0), sun=(SUN_AZ, SUN_EL), glow=(0.50, 0.90, 0.80))
from plants import *  # noqa
from creatures import *  # noqa

SUN = np.array(HAZE["sun"])
plain_water = HAZE["color"]


def water_with_rays(g, view):
    """The colour of the distance, with faint shafts of light that run together towards the sun."""
    e1 = unit(np.cross(SUN, [0, 0, 1.0]))
    e2 = np.cross(e1, SUN)
    a, b = g.vm("DOT_PRODUCT", view, tuple(e1)), g.vm("DOT_PRODUCT", view, tuple(e2))
    q = g.m("SQRT", a * a + b * b + 1e-4)
    n = g.noise(g.vec(a / q, b / q, 0.37), 7.0, 4.0, 0.6)
    shaft = g.step(0.47, 0.72, n) * g.step(-0.25, 0.30, g.xyz(view)[2]) * g.step(0.06, 0.45, q)
    return g.mix(shaft * 0.30, plain_water(g, view), (0.42, 0.86, 0.80))


HAZE["color"] = water_with_rays
D = math.radians
NODE_XY = {"a": (0.0, 0.0), "b": (8.0, 9.2), "c": (-6.0, 6.0), "d": (-1.5, 13.5)}
LINKS = ("ab", "ac", "cd", "db")
STUDIO = arg("studio", 0)
only = arg("part", "")


def want(part):
    return not only or part in only.split(",")


def path_dist(x, y):
    """Distance from the nearest walking line between two linked standpoints."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    out = np.full(x.shape, 1e9)
    for k in LINKS:
        p, d = np.array(NODE_XY[k[0]]), np.subtract(NODE_XY[k[1]], NODE_XY[k[0]])
        t = np.clip(((x - p[0]) * d[0] + (y - p[1]) * d[1]) / (d @ d), 0, 1)
        out = np.minimum(out, np.hypot(x - p[0] - t * d[0], y - p[1] - t * d[1]))
    return out


def node_dist(x, y):
    return np.min([np.hypot(x - a, y - b) for a, b in NODE_XY.values()], axis=0)


# ─── THE FLOOR ──────────────────────────────────────────────────────────────
# Reef mounds: x, y, long half axis, short half axis, turn, height.
MOUNDS = [(16.5, 17.0, 14.5, 11.0, 35, 3.3), (-22.0, 12.0, 8.0, 6.0, -20, 2.0), (-13.0, -21.0, 10.0, 7.0, 30, 2.4), (24.0, -8.0, 8.5, 6.0, 70, 2.1), (-4.0, 33.0, 13.0, 8.0, 5, 3.0)]
FORKS = [(-4.6, 1.4, 1), (1.2, 7.4, 1), (5.6, 1.0, -1), (-3.0, -3.2, 1), (2.4, -4.4, -1), (-7.4, 4.8, -1), (7.8, -3.4, 1), (-8.6, -4.2, 1), (-0.6, 10.8, -1), (5.4, -8.2, 1), (-1.8, -8.4, -1), (10.6, 1.6, 1)]
WAVE = 1.28


def reefness(x, y):
    m = np.zeros_like(x)
    z = np.zeros_like(x)
    wob = fbm(x / 6.5, y / 6.5, 3, seed=61) * 0.55
    for mx, my, a, b, turn, h in MOUNDS:
        c, s = math.cos(D(turn)), math.sin(D(turn))
        u, v = ((x - mx) * c + (y - my) * s) / a, (-(x - mx) * s + (y - my) * c) / b
        r = np.hypot(u, v) + wob * 0.42
        m = np.maximum(m, smooth(1.0, 0.72, r))
        z = np.maximum(z, h * smooth(1.04, 0.10, r))
    return m, z


def floor_full(x, y):
    """Height, plus how much reef ground and how much ripple trough there is at every point."""
    r = np.hypot(x, y)
    m, hill = reefness(x, y)
    ph = (x * -0.85 + y * 0.53) / WAVE + fbm(x / 8.0, y / 8.0, 2, seed=31) * 1.5
    amp = np.ones_like(x)
    for fx, fy, sg in FORKS:  # crests that split in two like a tuning fork
        ph = ph + sg * np.arctan2(y - fy, x - fx) / (2 * np.pi)
        amp = amp * smooth(-0.1, 0.65, np.hypot(x - fx, y - fy))
    s = np.sin(ph * np.pi)
    crest = np.clip(1 - np.sqrt(s * s + 0.012), 0, 1)
    amp = amp * (1 - m) * smooth(34, 14, r) * (0.62 + 0.38 * smooth(-0.35, 0.15, fbm(x / 6 + 4, y / 6, 2, seed=35)))
    amp = amp * (1 - 0.72 * np.exp(-(((x - HERO[0]) ** 2 + (y - HERO[1]) ** 2) / 0.62)))  # a level spot under the trilobite
    z = hill + 0.55 * fbm(x / 21, y / 21, 3, seed=30) * smooth(1.5, 14, r) + 0.205 * amp * (crest ** 1.25 - 0.36)
    z = z + 0.045 * fbm(x / 1.0, y / 1.0, 4, 0.55, seed=37) * (1 - 0.45 * amp)
    z = z + smooth(26, 130, r) * fbm(x / 60, y / 60, 3, seed=39) * 9
    z = z + m * (0.22 * fbm(x / 1.9, y / 1.9, 3, seed=43) + 0.10 * ridged(x / 0.62, y / 0.62, 3, seed=47) - 0.04)
    near = 1 - smooth(4, 9, node_dist(x, y))
    z = z + near * 0.0085 * fbm(x / 0.085, y / 0.085, 3, 0.6, seed=41)
    t = trail_marks(x, y)
    return z + 1.5 * t[0], {"reef": m, "low": amp * (1 - crest) ** 1.5 * (1 - t[1])}


HERO = (0.05, 2.25)          # Calymene, crawling
HERO_YAW = 212.0             # heading in Blender degrees (0 = +x)
HERO_L = 0.74


def trail_marks(x, y):
    """The double furrow that the crawling trilobite leaves behind."""
    h = np.array([math.cos(D(HERO_YAW)), math.sin(D(HERO_YAW))])
    dx, dy = x - HERO[0], y - HERO[1]
    back = -(dx * h[0] + dy * h[1])
    side = -dx * h[1] + dy * h[0] - 0.05 * back ** 1.0 * 0 - 0.32 * np.sin(np.clip(back, 0, 9) * 0.55) * smooth(0, 2.5, back)
    a = np.abs(side)
    on = smooth(0.10, 0.45, back) * smooth(6.4, 4.6, back) * (a < 0.6)
    dz = on * (-0.040 * np.exp(-((a - 0.095) / 0.060) ** 2) + 0.022 * np.exp(-((a - 0.235) / 0.040) ** 2) + 0.008 * np.exp(-(a / 0.022) ** 2)
               + 0.008 * np.sin(2 * np.pi * (back / 0.062 + a * 4.5)) * np.exp(-((a - 0.10) / 0.07) ** 2))
    return dz, on * smooth(0.32, 0.15, a)


def height(x, y):
    return floor_full(x, y)[0]


def h1(x, y):
    return height(np.asarray(x, float)[None], np.asarray(y, float)[None])[0]


def floor_at(x, y):
    return float(h1([x], [y])[0])


def tilt_at(x, y, d=0.25):
    """Rotation that lays an object flat on the slope (Euler x, y)."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    gx = (h1(x + d, y) - h1(x - d, y)) / (2 * d)
    gy = (h1(x, y + d) - h1(x, y - d)) / (2 * d)
    return np.arctan(gy), -np.arctan(gx)


def sand_color(g, p, low, reef):
    n, f, f2 = g.noise(p, 0.55, 8, 0.62), g.noise(p, 17, 5, 0.72), g.noise(p, 62, 3, 0.7)
    c = g.ramp(n, (0.28, (0.165, 0.125, 0.078)), (0.5, (0.270, 0.212, 0.138)), (0.74, (0.385, 0.318, 0.215)))
    c = g.mix(g.step(0.55, 0.70, f) * 0.40, c, (0.56, 0.49, 0.37))
    c = g.mix(g.step(0.44, 0.33, f) * 0.50, c, (0.21, 0.165, 0.115))
    c = g.mix(g.step(0.60, 0.70, f2) * 0.40, c, (0.27, 0.215, 0.16))
    c = g.mix(g.step(0.38, 0.30, f2) * 0.40, c, (0.62, 0.55, 0.43))
    # Brown fluff gathers in the troughs, a thin film of bacteria stains some patches.
    c = g.mix(g.step(0.18, 0.95, low + (g.noise(p, 2.2, 6, 0.65) - 0.5) * 0.9) * 0.50, c, (0.235, 0.190, 0.105))
    film = g.step(0.55, 0.68, g.noise(p, 0.23, 8, 0.62))
    c = g.mix(film * 0.42, c, g.mix(g.noise(p, 3.5, 6, 0.7), (0.115, 0.120, 0.045), (0.30, 0.285, 0.125)))
    crust = g.mix(g.step(0.35, 0.68, g.noise(p, 1.7, 8, 0.68)), (0.120, 0.105, 0.060), (0.40, 0.335, 0.225))
    crust = g.mix(g.step(0.56, 0.66, g.noise(p, 2.9, 5, 0.6)) * 0.55, crust, (0.30, 0.135, 0.105))
    crust = g.mix(g.step(0.58, 0.72, f) * 0.5, crust, (0.62, 0.56, 0.43))
    c = g.mix(g.step(0.30, 0.72, reef + (g.noise(p, 1.1, 6, 0.65) - 0.5) * 1.1), c, crust)
    return c, n, f, f2


def seabed(g):
    p = g.pos()
    c, n, f, f2 = sand_color(g, p, g.attr("low"), g.attr("reef"))
    return g.bsdf(c, 0.92, g.bump(g.noise(p, 170, 2, 0.7) * 0.10 + f * 0.42 + f2 * 0.16 + g.noise(p, 5.5, 5, 0.65) * 0.55, 0.62, 0.040), Specular_IOR_Level=0.22)


PATCH = 4.2


def far_floor(x, y):
    z, at = floor_full(x, y)
    for k in "bcd":
        z = z - 0.05 * smooth(PATCH, PATCH - 0.7, np.hypot(x - NODE_XY[k][0], y - NODE_XY[k][1]))
    return z, at


if want("floor"):
    SAND = material("seabed", seabed)
    polar_terrain("floor", far_floor, SAND, r0=0.15, r1=420, nr=arg("nr", 620), nt=arg("nt", 1300))
    for k in "bcd":
        polar_terrain("ground" + k, floor_full, SAND, r0=0.15, r1=PATCH, nr=230, nt=720, center=NODE_XY[k])
    log("floor")


# ─── SMALL TOOLS ────────────────────────────────────────────────────────────
def tubes(P, R, ref, sides=6):
    """Many round rods at once. P (M, S, 3) centre lines, R (M, S) radii, ref (M, 3) any direction across each rod."""
    P, R = np.asarray(P, float), np.asarray(R, float)
    M, S, _ = P.shape
    T = unit(np.gradient(P, axis=1))
    N1 = unit(np.cross(T, np.broadcast_to(np.asarray(ref, float), (M, 3))[:, None]))
    N2 = np.cross(T, N1)
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    V3 = P[:, :, None] + R[:, :, None, None] * (np.cos(a)[None, None, :, None] * N1[:, :, None] + np.sin(a)[None, None, :, None] * N2[:, :, None])
    i, j = np.meshgrid(np.arange(S - 1), np.arange(sides), indexing="ij")
    k = (j + 1) % sides
    q = np.stack([i * sides + j, i * sides + k, (i + 1) * sides + k, (i + 1) * sides + j], -1).reshape(-1, 4)
    F = (np.arange(M)[:, None, None] * S * sides + q[None]).reshape(-1, 4)
    return V3.reshape(-1, 3), F


def grid_faces(n, m, wrap=False):
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m if wrap else m - 1), indexing="ij")
    k = (j + 1) % m
    return np.stack([i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j], -1).reshape(-1, 4)


def turn_z_to(d):
    d = unit(d)
    ax = np.cross([0, 0, 1.0], d)
    s = np.linalg.norm(ax)
    return np.eye(3) if s < 1e-6 else rot(ax, math.atan2(s, d[2]))


# ─── CALYMENE ───────────────────────────────────────────────────────────────
def calymene(name, mat, eyemat, rolled=False, nv=430, nu=190, bend=0.0, arch=0.0, limbs=True, seed=0):
    """Calymene blumenbachii in unit length, head towards +x, belly at z = 0. Proportions from a life-size photograph in the
    Geological Conservation Review: head 0.30 long and 0.58 wide with rounded corners, 13 thorax segments, blunt tail."""
    HEAD, TAIL, SEG = 0.30, 0.84, 13
    v, u = np.linspace(0, 1, nv), np.sin(np.linspace(-1, 1, nu) * np.pi / 2 * 0.86) / math.sin(np.pi / 2 * 0.86)
    Vv, U = np.meshgrid(v, u, indexing="ij")
    au = np.abs(U)
    head, tail = Vv < HEAD, Vv > TAIL
    thor = ~(head | tail)
    th = np.clip((Vv - HEAD) / (TAIL - HEAD), 0, 1)
    f = np.where(thor, th * SEG - np.floor(th * SEG - 1e-9), 0.0)
    f = np.clip(f, 0, 1)
    W = np.interp(Vv, [0, HEAD, 0.45, 0.58, 0.71, TAIL, 1], [0, 0.268, 0.277, 0.262, 0.232, 0.176, 0])
    W = np.where(Vv < 0.26, 0.292 * np.sqrt(np.clip(1 - ((0.26 - Vv) / 0.26) ** 2, 0, 1)) ** 0.93, W)
    W = np.where((Vv >= 0.26) & head, 0.292 - 0.022 * ((Vv - 0.26) / 0.04) ** 2, W)
    W = np.where(tail, 0.176 * np.clip(1 - ((Vv - TAIL) / (1 - TAIL)) ** 2.1, 0, 1) ** 0.56, W)
    W = np.where(thor, W * (1 - 0.055 * np.abs(2 * f - 1) ** 3 * smooth(0.72, 1, au)), W)
    Y = U * W
    ay = np.abs(Y)
    X = 0.5 - Vv - thor * 0.020 * smooth(0.45, 1.0, au) * np.minimum(1, th * 5)

    # Head: a strongly domed shield with a raised rim, a high middle lobe and round side lobes.
    rho = np.sqrt((ay / 0.292) ** 2 + (np.clip(0.26 - Vv, 0, 1) / 0.26) ** 2)
    N = 0.128 * np.clip(1 - rho ** 2.3, 0, 1) ** 0.62
    N += 0.017 * np.exp(-((rho - 0.955) / 0.026) ** 2) - 0.020 * np.exp(-((rho - 0.875) / 0.034) ** 2)
    gw = np.interp(Vv, [0.028, 0.045, 0.07, 0.12, 0.18, 0.262], [0.02, 0.062, 0.084, 0.088, 0.096, 0.112])
    q = ay / gw
    lobe = smooth(1.06, 0.86, q) * smooth(0.024, 0.060, Vv) * smooth(0.270, 0.256, Vv)
    N += lobe * (0.050 + 0.034 * np.sqrt(np.clip(1 - (q / 1.05) ** 2, 0, 1)))
    N -= 0.036 * np.exp(-((q - 1.16) / 0.10) ** 2) * smooth(0.03, 0.07, Vv) * smooth(0.285, 0.265, Vv)
    N -= 0.020 * np.exp(-((Vv - 0.031) / 0.010) ** 2) * (ay < 0.10)
    for lv, ly, lr, up in ((0.226, 0.092, 0.033, 0.030), (0.158, 0.084, 0.0205, 0.018), (0.112, 0.081, 0.012, 0.008)):
        dd = np.hypot(Vv - lv, ay - ly)
        N += up * np.exp(-(dd / lr) ** 4) * smooth(0, 0.02, ay)
        N -= (0.024 + 0.4 * up) * np.exp(-((dd - lr * 1.18) / (lr * 0.24)) ** 2) * (ay > 0.02)
    dd = np.hypot((Vv - 0.150) / 1.15, ay - 0.176)
    N += 0.036 * np.exp(-(dd / 0.024) ** 2.6)
    occ = np.exp(-((Vv - 0.283) / 0.0125) ** 2)
    N = np.where(head, N - 0.024 * np.exp(-((Vv - 0.262) / 0.007) ** 2) * (ay < 0.29) + occ * (0.020 + 0.050 * np.sqrt(np.clip(1 - (ay / 0.108) ** 2, 0, 1))), 0.0)
    head_n = N * smooth(1.0, 0.975, rho)

    # Thorax: arched rings along the axis, ribs with a deep furrow on both sides.
    a = np.interp(Vv, [HEAD, TAIL], [0.103, 0.067])
    q = ay / a
    side = 0.108 * (W / 0.27)
    flank = side * np.sqrt(np.clip(1 - np.clip((au - 0.42) / 0.58, 0, 1) ** 2.1, 0, 1))
    ring = np.sin(np.pi * f) ** 0.55
    dome = np.sqrt(np.clip(1 - (q / 1.04) ** 2, 0, 1))
    axis = side * 0.93 + 0.086 * (a / 0.10) * dome * (0.72 + 0.28 * ring) + 0.004 * ring
    ribs = 0.0175 * (np.exp(-((f - 0.25) / 0.135) ** 2) + 0.90 * np.exp(-((f - 0.76) / 0.135) ** 2)) - 0.012 * np.exp(-(np.minimum(f, 1 - f) / 0.07) ** 2)
    ribs = ribs * smooth(1.0, 1.35, q) * (1 - 0.35 * smooth(0.85, 1, au))
    body_n = np.where(q < 1.0, axis, flank + ribs) - 0.030 * np.exp(-((q - 1.06) / 0.10) ** 2)
    knob = np.exp(-(((q - 0.90) / 0.13) ** 2 + ((f - 0.42) / 0.26) ** 2)) * 0.012
    body_n = body_n + knob

    # Tail: a small half disc with about six rings and five pairs of ribs.
    t = np.clip((Vv - TAIL) / (1 - TAIL), 0, 1)
    ta = 0.066 * (1 - 0.62 * t)
    q = ay / ta
    rt = np.clip(1 - np.sqrt(np.clip((ay / 0.176) ** 2 + t ** 2, 0, 1)), 0, 1)
    fall = 0.083 * np.clip(1 - np.clip((ay / 0.176) ** 2 + t ** 2, 0, 1), 0, 1) ** 0.5
    rg = np.abs(np.sin(np.pi * 6.0 * (t * 1.08))) ** 0.6
    ax_t = fall * 0.95 + 0.048 * (1 - 0.55 * t) * np.sqrt(np.clip(1 - (q / 1.04) ** 2, 0, 1)) * (0.70 + 0.30 * rg) * smooth(1.0, 0.86, t)
    rb = np.abs(np.sin(np.pi * (5.0 * (t - 0.50 * (ay - 0.05) / 0.176) + 0.4))) ** 0.7
    ta_n = np.where(q < 1, ax_t, fall + 0.012 * (rb - 0.4) * smooth(0.03, 0.12, rt)) - 0.020 * np.exp(-((q - 1.08) / 0.12) ** 2) * smooth(0.95, 0.75, t)
    N = np.where(head, head_n, np.where(tail, ta_n, body_n))
    ridge = np.where(head, 0.72 + 0.28 * lobe - 0.9 * np.exp(-((ay / gw - 1.14) / 0.12) ** 2) * smooth(0.03, 0.07, Vv), np.where(q * 0 + ay / np.where(tail, ta, a) < 1, 0.35 + 0.65 * np.where(tail, rg, ring), 0.30 + 30 * np.clip(ribs, 0, 1) * thor + 0.5 * tail * rb))
    N = np.maximum(N, 0.0)
    thick = 0.020 * np.sqrt(np.clip(1 - au ** 6, 0, 1)) * smooth(0, 0.02, Vv) * smooth(1, 0.98, Vv)
    N = N + thick

    # Centre line on the hinge of the segments: straight when crawling, bent by 210 degrees when rolled up.
    nh = 0.07
    if rolled:
        w = np.clip((v - 0.29) / (TAIL - 0.29), 0, 1)
        phi = D(216) * (w + 0.55 * w * (1 - w)) + D(34) * np.clip((v - TAIL) / (1 - TAIL), 0, 1)
    else:
        phi = arch * (v - 0.5) * 2 * smooth(0.2, 0.5, np.abs(v - 0.5) + 0.2)
    dv = np.gradient(v)
    hx = 0.5 - np.concatenate([[0], np.cumsum(np.cos(phi[:-1]) * dv[:-1])])
    hz = nh - np.concatenate([[0], np.cumsum(np.sin(phi[:-1]) * dv[:-1])])
    PH = phi[:, None]
    off = N - nh
    dX = X - (0.5 - Vv)
    if rolled:
        dX = dX * 0.4
    Px = hx[:, None] - np.sin(PH) * off + dX * np.cos(PH)
    Pz = hz[:, None] + np.cos(PH) * off + dX * np.sin(PH) * -1
    Py = Y + bend * (Vv - 0.4) ** 2 * np.sign(Vv - 0.4) * 1.0
    B = Batch()
    F = grid_faces(nv, nu)
    B.add(np.stack([Px, Py, Pz], -1).reshape(-1, 3), F, tone=np.clip(ridge, 0, 1).ravel())
    if not rolled:  # belly plate, so that nobody looks through the shell
        B.add(np.stack([X, Py, 0 * X + 0.012], -1)[::8, ::10].reshape(-1, 3), grid_faces(len(v[::8]), len(u[::10])), tone=0.0)
    rng = np.random.default_rng(seed)
    if limbs and not rolled:
        s = np.linspace(0, 1, 9)
        paths, rad, refs = [], [], []
        for sd in (-1, 1):
            an = np.stack([0.47 + 0.50 * s, sd * (0.055 + 0.22 * s ** 1.4 + 0.03 * np.sin(s * 5 + sd)), 0.05 + 0.13 * np.sin(s * 2.4) + 0.015 * sd * s], -1)
            paths.append(an); rad.append(0.0075 * (1.12 - s)); refs.append([0, 0, 1.0])
            for k in range(1, SEG + 1, 1):
                vv = HEAD + (TAIL - HEAD) * (k - 0.5) / SEG
                w = np.interp(vv, v, W.max(1))
                sw = 0.045 * math.sin(k * 1.05 + (sd > 0) * 2.6)
                lift = 0.030 * max(0, math.cos(k * 1.05 + (sd > 0) * 2.6))
                lg = np.stack([0.5 - vv + sw * s * 1.2, sd * (w * 0.70 + (0.115 + 0.012 * math.cos(k * 1.7)) * s), 0.055 + 0.045 * np.sin(s * 2.2) + lift * s - 0.085 * s ** 2], -1)
                paths.append(lg); rad.append(0.0098 * (1.15 - 0.85 * s)); refs.append([1.0, 0, 0.2])
        tv, tf = tubes(np.array(paths), np.array(rad), np.array(refs), 7)
        B.add(tv, tf, mat=1, tone=0.8)
    E = Batch()
    for sd in (-1, 1):
        ball(E, (0.5 - 0.150, sd * 0.186, 0.142), 0.0165, 12)
    ob = B.build(name, mat if isinstance(mat, (list, tuple)) else [mat, mat])
    return [ob, E.build(name + "eye", eyemat)]


def carapace(name, dark, mid, pale):
    def build(g):
        p, t = g.coord("Object"), g.attr("tone")
        n = g.noise(p, 7.0, 6, 0.62)
        c = g.mix(g.step(0.10, 0.85, t + (n - 0.5) * 0.7), dark, mid)
        c = g.mix(g.step(0.70, 1.05, t) * g.step(0.36, 0.62, n) * 0.62, c, pale)
        gran = g.voronoi(p, 78.0)
        c = g.mix(g.step(0.30, 0.10, gran) * 0.30 * g.step(0.3, 0.8, t), c, pale)
        return g.bsdf(c, 0.36, g.bump(g.step(0.55, 0.05, gran) * 0.55 + g.noise(p, 30, 4, 0.7) * 0.35, 0.42, 0.006), Specular_IOR_Level=0.45, Coat_Weight=0.30, Coat_Roughness=0.28)
    return material(name, build)


EYE = material("eye", lambda g: g.bsdf((0.012, 0.010, 0.012), 0.12, Coat_Weight=0.8))
TRI = carapace("tri", (0.052, 0.024, 0.013), (0.235, 0.105, 0.047), (0.52, 0.31, 0.155))
TRI2 = carapace("tri2", (0.045, 0.034, 0.020), (0.180, 0.130, 0.065), (0.44, 0.36, 0.20))
LIMB = material("limb", lambda g: g.bsdf((0.36, 0.20, 0.095), 0.45))


def rest_on(x, y, size):
    """Height at which a stiff object of this size lies on uneven ground."""
    k = np.linspace(-0.5, 0.5, 5) * size
    gx, gy = np.meshgrid(x + k, y + k)
    return float(np.sort(h1(gx.ravel(), gy.ravel()))[-7:].mean())


def slope_to(x, y, heading, d=0.30):
    """Rise of the ground in a direction, as an angle."""
    cx, cy = math.cos(D(heading)) * d, math.sin(D(heading)) * d
    return math.atan2(floor_at(x + cx, y + cy) - floor_at(x - cx, y - cy), 2 * d)


if want("tri"):
    group("hero", calymene("cal0", [TRI, LIMB], EYE, bend=0.05), (HERO[0], HERO[1], rest_on(*HERO, 0.5) - 0.004), D(HERO_YAW), HERO_L, -slope_to(*HERO, HERO_YAW), slope_to(*HERO, HERO_YAW + 90))
    log("trilobites")

# ─── PLACING ────────────────────────────────────────────────────────────────
def lay(x, y, yaw, lean=0.0, d=0.25, follow=1.0, rng=None):
    """Euler angles that turn objects about their own axis and then lay them on the slope."""
    x, y, yaw = (np.atleast_1d(np.asarray(v, float)) for v in (x, y, yaw))
    gx, gy = (h1(x + d, y) - h1(x - d, y)) / (2 * d) * follow, (h1(x, y + d) - h1(x, y - d)) / (2 * d) * follow
    if rng is not None:
        gx, gy = gx + rng.normal(0, lean, len(x)), gy + rng.normal(0, lean, len(x))
    n = unit(np.stack([-gx, -gy, np.ones_like(gx)], -1))
    X = np.stack([np.cos(yaw), np.sin(yaw), 0 * yaw], -1)
    X = unit(X - n * (X * n).sum(1, keepdims=True))
    Y = np.cross(n, X)
    return np.stack([np.arctan2(Y[:, 2], n[:, 2]), -np.arcsin(np.clip(X[:, 2], -1, 1)), np.arctan2(X[:, 1], X[:, 0])], -1)


def collection(name, objects):
    col = bpy.data.collections.new(name)
    for o in objects:
        if o.name in bpy.context.scene.collection.objects:
            bpy.context.scene.collection.objects.unlink(o)
        col.objects.link(o)
    return col


def ico(level):
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=level, radius=1)
    v = np.array([q.co[:] for q in bm.verts])
    f = np.array([[q.index for q in t.verts] for t in bm.faces])
    bm.free()
    return v, f


# ─── REEF BUILDERS ──────────────────────────────────────────────────────────
def lump(v, seed, squash, rough=0.20):
    """Turns points of a unit sphere into an uneven, flattened head."""
    s = seed * 7.7
    k = 1 + rough * (fbm(v[:, 0] * 1.4 + s, v[:, 1] * 1.4 + v[:, 2] * 0.9, 3, seed=71) + fbm(v[:, 2] * 1.6 - s, v[:, 0] - v[:, 1] * 1.3, 2, seed=75)) * 1.5
    w = v * k[:, None]
    return np.stack([w[:, 0], w[:, 1], np.where(w[:, 2] > 0, w[:, 2] * squash, w[:, 2] * 0.35)], -1)


def favosites(name, level, seed, squash, mat, depth=0.75):
    """Honeycomb coral: every corallite is a real cup with its own wall; the cells touch on all sides."""
    v, f = ico(level)
    rng = np.random.default_rng(seed)
    pitch = math.sqrt(4 * math.pi / len(v))
    v = unit(v + rng.normal(0, pitch * 0.17, v.shape))
    c = v[f].mean(1)
    vi, fi = f.T.ravel(), np.tile(np.arange(len(f)), 3)
    e1 = unit(np.cross(v, [0.31, 0.77, 0.55]))
    e2 = np.cross(v, e1)
    d = c[fi] - v[vi]
    o = np.lexsort((np.arctan2((d * e2[vi]).sum(1), (d * e1[vi]).sum(1)), vi))
    vi, fi = vi[o], fi[o]
    start = np.searchsorted(vi, np.arange(len(v)))
    cnt = np.bincount(vi, minlength=len(v))
    ring = np.stack([fi[start + np.minimum(k, cnt - 1)] for k in range(6)], 1)
    V3, C3 = lump(v, seed, squash), lump(c, seed, squash)
    keep = V3[:, 2] > -0.16
    P, rim = V3[keep], C3[ring[keep]]
    n = len(P)
    nrm = unit(np.cross(rim[:, 2] - rim[:, 0], rim[:, 4] - rim[:, 0]))
    nrm = nrm * np.sign((nrm * P).sum(1, keepdims=True) + 1e-9)
    inner = P[:, None] + (rim - P[:, None]) * 0.76 - nrm[:, None] * pitch * 0.05
    low = P[:, None] + (rim - P[:, None]) * 0.62 - nrm[:, None] * pitch * depth
    top = rim + nrm[:, None] * pitch * 0.08
    verts = np.concatenate([top, inner, low], 1).reshape(-1, 3)
    b = np.arange(n)[:, None, None] * 18
    k, kk = np.arange(6), (np.arange(6) + 1) % 6
    q = np.concatenate([np.stack([a * 6 + k, a * 6 + kk, a * 6 + 6 + kk, a * 6 + 6 + k], -1) for a in (0, 1)])
    t = np.stack([np.full(4, 12), 12 + np.arange(1, 5), 12 + np.arange(2, 6)], -1)
    tone = np.tile(np.repeat([1.0, 0.72, 0.0], 6), n)
    return mesh_object(name, verts, [(b + q[None]).reshape(-1, 4), (b + t[None]).reshape(-1, 3)], mat, attrs={"tone": tone}, smooth_shade=False)


def halysites(name, R, H, seed, mat, base, cell=0.112, pitch=0.030):
    """Chain coral: oval tubes side by side in single rows; the rows meet and leave open gaps."""
    rng = np.random.default_rng(seed)
    pts, edges, key = [], [], {}
    m = int(R / cell) + 2

    def node(p):
        k = tuple(np.round(np.array(p) / cell * 20).astype(int))
        if k not in key:
            key[k] = len(pts)
            pts.append(np.array(p) + rng.normal(0, cell * 0.30, 2))
        return key[k]

    for i in range(-m, m + 1):
        for j in range(-m, m + 1):
            c = np.array([(i + 0.5 * (j % 2)) * cell * 1.5, j * cell * 1.30])
            h = [node(c + cell * 0.866 * np.array([math.sin(D(60 * k)), math.cos(D(60 * k))])) for k in range(6)]
            edges += [tuple(sorted((h[k], h[(k + 1) % 6]))) for k in range(6)]
    P, T = [], []
    for a, b in sorted(set(edges)):
        if rng.random() < 0.17:
            continue
        p, q = pts[a], pts[b]
        L = np.linalg.norm(q - p)
        n = max(2, int(round(L / pitch)))
        t = (np.arange(n) + 0.5) / n
        side = np.array([-(q - p)[1], (q - p)[0]]) * rng.normal(0, 0.26)
        P.append(p + np.outer(t, q - p) + np.outer(np.sin(t * np.pi), side))
        T.append(np.tile((q - p) / max(L, 1e-6), (n, 1)))
    P, T = np.concatenate(P), np.concatenate(T)
    wob = 1 + 0.16 * fbm(P[:, 0] / R * 2 + seed, P[:, 1] / R * 2, 2, seed=77)
    rr = np.hypot(P[:, 0], P[:, 1]) / (R * wob)
    keep = rr < 0.98
    P, T, rr = P[keep], T[keep], rr[keep]

    def dome(p):
        r = np.hypot(p[:, 0], p[:, 1]) / R
        return H * np.sqrt(np.clip(1 - np.clip(r, 0, 1) ** 2.4, 0, 1)) + 0.05 * H * fbm(p[:, 0] / R * 3 + seed, p[:, 1] / R * 3, 2, seed=79)

    e = 0.02
    N = unit(np.stack([-(dome(P + [e, 0]) - dome(P - [e, 0])) / (2 * e) * 0.55, -(dome(P + [0, e]) - dome(P - [0, e])) / (2 * e) * 0.55, np.ones(len(P))], -1))
    C = np.concatenate([P, dome(P)[:, None]], 1)
    X = unit(np.concatenate([T, np.zeros((len(P), 1))], 1) - N * (np.concatenate([T, np.zeros((len(P), 1))], 1) * N).sum(1, keepdims=True))
    Y = np.cross(N, X)
    up = 0.062 + 0.016 * rng.normal(size=len(P)).clip(-1.5, 1.5) * 0.4 + 0.02 * fbm(P[:, 0] * 6, P[:, 1] * 6, 2, seed=80)
    S = 12
    a = np.linspace(0, 2 * np.pi, S, endpoint=False)
    rings = []
    for sc, hh in ((1.0, -0.10), (1.0, 0.0), (0.86, 0.006), (0.56, 0.002), (0.46, -0.035)):
        off = X[:, None] * (np.cos(a) * pitch * 0.60 * sc)[None, :, None] + Y[:, None] * (np.sin(a) * pitch * 0.40 * sc)[None, :, None]
        rings.append(C[:, None] + N[:, None] * (up[:, None, None] * (1 if hh > -0.09 else 0) + hh) + off)
    verts = np.stack(rings, 1).reshape(-1, 3)
    n = len(P)
    i, j = np.meshgrid(np.arange(4), np.arange(S), indexing="ij")
    k = (j + 1) % S
    q = np.stack([i * S + j, i * S + k, (i + 1) * S + k, (i + 1) * S + j], -1).reshape(-1, 4)
    lid = np.stack([np.full(S - 2, 4 * S), 4 * S + np.arange(1, S - 1), 4 * S + np.arange(2, S)], -1)
    b0 = np.arange(n)[:, None, None] * S * 5
    B = Batch()
    B.add(verts, [(b0 + q[None]).reshape(-1, 4), (b0 + lid[None]).reshape(-1, 3)], tone=np.tile(np.repeat([0.10, 0.62, 1.0, 0.80, 0.0], S), n))
    r, t = np.meshgrid(np.linspace(0, 1, 26), np.linspace(0, 2 * np.pi, 64, endpoint=False), indexing="ij")
    g = np.stack([(r * np.cos(t)).ravel(), (r * np.sin(t)).ravel()], -1)
    g = g * (R * (1 + 0.16 * fbm(g[:, 0] * 2 + seed, g[:, 1] * 2, 2, seed=77)))[:, None]
    B.add(np.concatenate([g, (dome(g) - 0.012 - 0.12 * (r.ravel() > 0.97))[:, None]], 1), grid_faces(26, 64, True), mat=1, tone=0.0)
    return B.build(name, [mat, base])


def stroma(name, seed, squash, mat, level=6):
    """Stromatoporoid: a smooth, layered cushion with small swellings."""
    v, f = ico(level)
    p = lump(v, seed + 40, squash, 0.26)
    r = np.hypot(p[:, 0], p[:, 1])
    bumps = np.clip(fbm(v[:, 0] * 7 + seed, v[:, 1] * 7 + v[:, 2] * 5, 2, seed=83), 0, 1)
    step = np.abs(np.sin(p[:, 2] * 26 + 2 * fbm(p[:, 0] * 2, p[:, 1] * 2, 2, seed=84)))
    p = p + unit(p) * (0.10 * bumps + 0.022 * step * (r > 0.45))[:, None]
    keep = (p[f][:, :, 2].max(1) > -0.2)
    return mesh_object(name, p, f[keep], mat, attrs={"tone": np.clip(bumps * 2.2, 0, 1)})


def syringopora(name, seed, mat, n=230):
    rng = np.random.default_rng(seed)
    r, a = 0.5 * np.sqrt(np.linspace(0.01, 1, n)), np.arange(n) * 2.39996
    x, y = r * np.cos(a) + rng.normal(0, 0.012, n), r * np.sin(a) + rng.normal(0, 0.012, n)
    t = np.linspace(0, 1, 9)
    H = 0.50 * (1 - 0.9 * r ** 2) * rng.uniform(0.85, 1.05, n)
    P = np.stack([x[:, None] * (0.75 + 0.5 * t) + 0.014 * np.sin(t * 9 + a[:, None]), y[:, None] * (0.75 + 0.5 * t) + 0.014 * np.cos(t * 8 + a[:, None] * 3), H[:, None] * t - 0.05], -1)
    B = Batch()
    v, f = tubes(P, np.full(P.shape[:2], 0.0135), [1.0, 0.3, 0], 7)
    B.add(v, f, tone=np.tile(np.repeat(t, 7), n))
    d = np.stack([P[:, -1] + [0, 0, 0.0], P[:, -1] - [0, 0, 0.03]], 1)
    v, f = tubes(d, np.tile([0.0125, 0.0001], (n, 1)), [1.0, 0.3, 0], 7)
    B.add(v, f, tone=-0.4)
    j = rng.integers(0, n - 14, 260)
    k = j + rng.choice([8, 13], 260)
    s = rng.integers(2, 8, 260)
    v, f = tubes(np.stack([P[j, s], P[np.minimum(k, n - 1), s]], 1), np.full((260, 2), 0.006), [0.1, 0.1, 1.0], 5)
    B.add(v, f, tone=0.3)
    return B.build(name, mat)


def horn(name, seed, mat):
    """Solitary rugose coral: a ringed horn with a cup full of radial walls."""
    rng = np.random.default_rng(seed)
    B = Batch()
    n, m = 34, 120
    t = np.linspace(0, 1, n)
    a = np.linspace(0, 2 * np.pi, m, endpoint=False)
    bend = rng.uniform(0.1, 0.3)
    c = np.stack([bend * (1 - t) ** 2, 0 * t, 0.62 * t - 0.08], -1)
    r = 0.045 + 0.17 * t ** 0.8 + 0.008 * np.sin(t * 40 + rng.uniform(0, 6)) + 0.012 * np.sin(t * 13)
    rr = r[:, None] * (1 + 0.012 * np.cos(30 * a))
    v = np.stack([c[:, :1] + rr * np.cos(a), c[:, 1:2] + rr * np.sin(a), np.repeat(c[:, 2:], m, 1)], -1)
    q = np.linspace(1, 0.02, 14)
    top = c[-1]
    cup = np.stack([top[0] + r[-1] * q[:, None] * np.cos(a), top[1] + r[-1] * q[:, None] * np.sin(a), top[2] - 0.13 * (1 - q[:, None] ** 2.5) + 0.020 * np.cos(30 * a) * smooth(1, 0.85, q)[:, None] * smooth(0.1, 0.4, q)[:, None]], -1)
    B.add(np.concatenate([v, cup]).reshape(-1, 3), grid_faces(n + 14, m, True), tone=np.concatenate([np.repeat(0.35 + 0.3 * t, m), (0.5 + 0.5 * np.cos(30 * a)[None] * np.ones((14, 1))).ravel()]))
    return B.build(name, mat)


def fan(name, seed, mat):
    """Net-like bryozoan (Fenestella type): stiff rods joined by short crossbars."""
    rng = np.random.default_rng(seed)
    M, S = 46, 26
    A = np.linspace(-0.95, 0.95, M)
    t = np.linspace(0, 1, S)
    h = 0.62 * (1 - 0.30 * A ** 2) * (1 + 0.10 * np.sin(A * 6 + seed))
    rad = (0.06 + h[:, None] * t)
    P = np.stack([rad * np.sin(A[:, None] + 0.02 * np.sin(t * 9 + A[:, None] * 7)), 0.16 * np.sin(A[:, None] * 2.6 + seed) * t ** 1.3 + 0.10 * t ** 2, rad * np.cos(A[:, None] * 0.9) - 0.05], -1)
    B = Batch()
    v, f = tubes(P, np.full((M, S), 0.0062), [0, 1.0, 0], 5)
    B.add(v, f, tone=0.8)
    a = np.concatenate([P[:-1, k] for k in range(3, S)])
    b = np.concatenate([P[1:, k] for k in range(3, S)])
    v, f = tubes(np.stack([a, b], 1), np.full((len(a), 2), 0.0034), [0, 1.0, 0], 4)
    B.add(v, f, tone=0.3)
    return B.build(name, mat)


def twig(name, seed, mat):
    """Small stony bryozoan (Hallopora type), a few centimetres high."""
    rng = np.random.default_rng(seed)
    B = Batch()

    def grow(p, d, r, L, depth):
        t = np.linspace(0, 1, 9)[:, None]
        d2 = unit(d + rng.normal(0, 0.22, 3) + [0, 0, 0.18])
        path = p + unit(d) * L * t * (1 - t * 0.5) + d2 * L * t * t * 0.5
        v, f, uv = tube(path, r * (1 - 0.12 * t[:, 0]) * (1 + 0.07 * np.sin(t[:, 0] * 14 + r * 900)), 9)
        B.add(v, f, uv, tone=0.4 + 0.12 * (3 - depth))
        if depth == 0:
            ball(B, path[-1], r * 0.88, 9, tone=0.9)
            return
        ax = unit(np.cross(d2, rng.normal(size=3)))
        for sg in (-1, 1):
            grow(path[-1], rot(ax, sg * rng.uniform(0.35, 0.62)) @ d2, r * 0.86, L * rng.uniform(0.7, 0.95), depth - 1)

    for k in range(3):
        grow(np.array([rng.normal(0, 0.03), rng.normal(0, 0.03), -0.04]), unit(rng.normal(0, 0.5, 3) + [0, 0, 1.3]), 0.026, 0.17, 3)
    return B.build(name, mat)


def stony(name, dark, mid, pale, scale=9.0, cups=0.0, rough=0.78):
    """Living tissue over stone: broken colours, darker in the cups, paler on the walls."""
    def build(g):
        p, t, r = g.coord("Object"), g.attr("tone"), g.rand()
        n = g.noise(g.vm("ADD", p, g.vm("SCALE", g.vec(1, 2, 3), scale=r * 9.0)), scale * 0.28, 6, 0.62)
        f = g.noise(p, scale * 4, 4, 0.7)
        c = g.mix(g.step(0.02, 0.62, t), dark, g.mix(g.step(0.36, 0.64, n), mid, tuple(0.62 * a + 0.38 * b for a, b in zip(mid, dark))))
        c = g.mix(g.step(0.60, 1.0, t) * g.step(0.30, 0.60, n) * 0.85, c, pale)
        c = g.mix(g.step(0.60, 0.74, f) * 0.35, c, pale)
        c = g.mix(g.step(0.40, 0.28, f) * 0.45, c, dark)
        if cups:
            w = g.voronoi(p, cups, randomness=0.55)
            c = g.mix(g.step(0.30, 0.16, w) * 0.72, c, dark)
        c = g.vm("MULTIPLY", c, g.vm("ADD", g.vm("SCALE", g.vec(1.0, 0.9, 0.7), scale=(r - 0.5) * 0.55), (1, 1, 1)))
        return g.bsdf(c, rough, g.bump(f + (g.step(0.10, 0.30, g.voronoi(p, cups, randomness=0.55)) * 0.8 if cups else 0.0), 0.45, 0.012), Specular_IOR_Level=0.3)
    return material(name, build)


REEF = {}
if want("reef"):
    M_FAV = stony("fav", (0.085, 0.045, 0.022), (0.42, 0.27, 0.115), (0.68, 0.52, 0.29))
    M_FAV2 = stony("fav2", (0.050, 0.052, 0.030), (0.235, 0.245, 0.120), (0.52, 0.50, 0.30))
    M_HAL = stony("hal", (0.060, 0.026, 0.032), (0.46, 0.215, 0.185), (0.82, 0.62, 0.50))
    M_HBASE = stony("halbase", (0.050, 0.044, 0.028), (0.105, 0.088, 0.052), (0.24, 0.20, 0.13))
    M_STR = stony("str", (0.105, 0.075, 0.070), (0.295, 0.205, 0.185), (0.52, 0.42, 0.36), scale=5)
    M_HEL = stony("hel", (0.055, 0.060, 0.062), (0.23, 0.245, 0.215), (0.46, 0.45, 0.36), cups=19.0)
    M_SYR = stony("syr", (0.050, 0.040, 0.020), (0.33, 0.235, 0.105), (0.66, 0.53, 0.30))
    M_HORN = stony("horn", (0.075, 0.052, 0.036), (0.335, 0.250, 0.170), (0.62, 0.52, 0.38))
    M_FAN = stony("fan", (0.20, 0.13, 0.13), (0.48, 0.34, 0.30), (0.70, 0.58, 0.48))
    M_TWIG = stony("twig", (0.16, 0.095, 0.045), (0.46, 0.29, 0.13), (0.72, 0.58, 0.36), scale=30)
    # name: objects, unit radius of the footprint, size range (half width in units), how deep it sits, share
    REEF = {
        "fav": (collection("fav", [favosites("f1", 6, 1, 0.66, M_FAV), favosites("f2", 6, 2, 0.88, M_FAV), favosites("f3", 6, 3, 0.52, M_FAV2), favosites("f4", 6, 4, 0.74, M_FAV2)]), 1.0, (0.35, 0.85), 0.02, 0.24),
        "str": (collection("str", [stroma(f"s{k}", k, q, M_STR) for k, q in enumerate((0.42, 0.62, 0.30))]), 1.0, (0.35, 1.25), 0.02, 0.18),
        "hel": (collection("hel", [stroma(f"h{k}", k + 9, q, M_HEL) for k, q in enumerate((0.70, 0.55))]), 1.0, (0.28, 0.70), 0.02, 0.12),
        "hal": (collection("hal", [halysites("c1", 0.72, 0.40, 1, M_HAL, M_HBASE), halysites("c2", 0.55, 0.26, 2, M_HAL, M_HBASE)]), 0.75, (0.8, 1.15), 0.02, 0.12),
        "syr": (collection("syr", [syringopora("y1", 1, M_SYR), syringopora("y2", 2, M_SYR, 150)]), 0.6, (0.7, 1.3), 0.0, 0.10),
        "horn": (collection("horn", [horn(f"o{k}", k, M_HORN) for k in range(3)]), 0.25, (0.45, 0.95), 0.0, 0.10),
        "fan": (collection("fan", [fan(f"n{k}", k, M_FAN) for k in range(3)]), 0.45, (0.7, 1.2), 0.0, 0.07),
        "twig": (collection("twig", [twig(f"t{k}", k, M_TWIG) for k in range(4)]), 0.30, (0.7, 1.2), 0.0, 0.07),
    }
    log("reef shapes")

HAL_AT, FAV_AT = (9.35, 11.45), (10.95, 10.55)   # the two corals that are examined from b
if want("reef"):
    rng = np.random.default_rng(12)
    names = list(REEF)
    taken = [(0.0, 0.0, 0.0)]
    put = {k: [] for k in names}  # x, y, size, yaw, index

    def place(kind, x, y, size, yaw, idx):
        put[kind].append((x, y, size, yaw, idx))
        taken.append((x, y, REEF[kind][1] * size))

    place("hal", *HAL_AT, 1.25, 0.6, 0)
    place("fav", *FAV_AT, 1.00, 0.0, 0)
    place("str", 11.0, 13.4, 1.20, 1.0, 1)
    place("fav", 8.1, 13.3, 0.80, 2.0, 1)
    place("syr", 8.35, 11.75, 1.0, 0.0, 0)
    place("fan", 9.05, 13.0, 1.0, 0.9, 1)
    place("fan", 9.75, 12.75, 1.2, 2.6, 0)
    place("horn", 9.95, 10.85, 0.95, 0.4, 0)
    place("horn", 10.35, 11.35, 0.75, 2.4, 1)
    place("twig", 10.0, 11.85, 1.1, 0.0, 2)
    share = np.array([REEF[k][4] for k in names])
    want_n = arg("reefn", 5200)
    big = rng.random(want_n)
    cx = np.empty((want_n, 2))
    pick = rng.choice(len(MOUNDS), want_n, p=[0.42, 0.13, 0.17, 0.12, 0.16])
    for i, k in enumerate(pick):
        mx, my, a, b, turn, _ = MOUNDS[k]
        r, t = math.sqrt(rng.random()) * 1.15, rng.uniform(0, 2 * np.pi)
        c, s_ = math.cos(D(turn)), math.sin(D(turn))
        u, v = r * a * math.cos(t), r * b * math.sin(t)
        cx[i] = mx + u * c - v * s_, my + u * s_ + v * c
    mask = reefness(cx[:, 0], cx[:, 1])[0]
    pd, nd = path_dist(cx[:, 0], cx[:, 1]), node_dist(cx[:, 0], cx[:, 1])
    kinds = rng.choice(len(names), want_n, p=share / share.sum())
    for i in range(want_n):
        k = names[kinds[i]]
        lo, hi = REEF[k][2]
        size = lo + (hi - lo) * big[i] ** 2.0
        foot = REEF[k][1] * size
        if mask[i] < rng.uniform(0.25, 0.85) or pd[i] < 0.75 + foot or nd[i] < 1.45 + foot:
            continue
        q = np.array(taken)
        if (np.hypot(q[:, 0] - cx[i, 0], q[:, 1] - cx[i, 1]) < 0.80 * (q[:, 2] + foot)).any():
            continue
        place(k, *cx[i], size, rng.uniform(0, 6.28), rng.integers(0, 9))
    for k in names:
        a = np.array(put[k])
        z = h1(a[:, 0], a[:, 1])
        turn = lay(a[:, 0], a[:, 1], a[:, 3], 0.06, 0.35, 0.25 if k in ("fan", "twig", "horn") else 0.8, rng)
        scatter("reef_" + k, REEF[k][0], np.stack([a[:, 0], a[:, 1], z - REEF[k][3] * a[:, 2]], -1), turn, a[:, 2], a[:, 4].astype(int) % len(REEF[k][0].objects))
    log("reef", {k: len(v) for k, v in put.items()})


# ─── CRINOIDS ───────────────────────────────────────────────────────────────
CUPS = {}


def crinoid(name, kind, H, seed, mats, openness=0.8, size=1.0):
    """Sea lily. "peri": tall ribbed cup and many arms with fine side branches (Periechocrinus type).
    "giss": small cup, arms that fork again and again, no side branches (Gissocrinus type)."""
    rng = np.random.default_rng(seed)
    B = Batch()
    r0 = 0.034 * size if kind == "peri" else 0.026 * size
    n = int(H / 0.0125)
    t = np.linspace(0, 1, n)
    lean = H * rng.uniform(0.10, 0.24)
    path = np.stack([lean * t ** 2.2 + 0.05 * H * np.sin(t * 5 + seed) * t * (1 - t) * 2, 0.045 * H * np.sin(t * 6.5 + seed * 2) * t, H * t - 0.05 - 0.10 * lean * t ** 3], -1)
    seg = np.arange(n)
    joint = np.where(seg % 3 == 0, 0.80, 1.0)
    node = np.where((seg // 3) % 4 == 0, 1.17, 1.0)
    v, f, uv = tube(path, r0 * (1.06 - 0.22 * t) * joint * node, 10)
    B.add(v, f, uv, tone=np.concatenate([np.repeat(np.where(seg % 3 == 0, 0.05, 0.45 + 0.35 * (node > 1)), 11), [0, 0]]))
    s = np.linspace(0, 1, 8)
    roots = []
    for k in range(9):  # roots that grip the ground
        a = k * 0.70 + rng.uniform(-0.2, 0.2)
        L = rng.uniform(0.14, 0.30) * size
        roots.append(np.stack([np.cos(a + s * 0.5) * L * s, np.sin(a + s * 0.5) * L * s, 0.10 * (1 - s) ** 2 - 0.045 * s - 0.01], -1))
    v, f = tubes(np.array(roots), np.tile(0.020 * size * (1.1 - 0.8 * s), (9, 1)), [0, 0, 1.0], 6)
    B.add(v, f, tone=0.4)
    T = turn_z_to(path[-1] - path[-6]) @ rot([0, 1.0, 0], rng.uniform(0.0, 0.35))
    top = path[-1]
    CUPS[name] = top + T[:, 2] * 0.18 * size
    # cup
    if kind == "peri":
        ch, cr, m = 0.30 * size, 0.125 * size, 60
        u = np.linspace(0, 1, 30)
        prof = r0 * 0.9 + (cr - r0) * np.sin(np.pi / 2 * np.clip(u * 1.12, 0, 1)) ** 0.9 * (1 - 0.10 * smooth(0.75, 1, u))
        a = np.linspace(0, 2 * np.pi, m, endpoint=False)
        ribs = np.abs(np.cos(5 * a + 0 * u[:, None])) ** 6 * 0.05 + 0.030 * np.abs(np.sin(u[:, None] * 22 + 2 * np.cos(5 * a))) ** 3
        rr = prof[:, None] * (1 + ribs)
    else:
        ch, cr, m = 0.115 * size, 0.080 * size, 40
        u = np.linspace(0, 1, 16)
        prof = r0 * 0.9 + (cr - r0) * u ** 0.7
        a = np.linspace(0, 2 * np.pi, m, endpoint=False)
        ribs = 0.05 * np.abs(np.cos(5 * a + np.pi * (u[:, None] > 0.5) / 2)) ** 3
        rr = prof[:, None] * (1 + ribs)
    cup = np.stack([rr * np.cos(a), rr * np.sin(a), np.repeat((ch * u)[:, None], m, 1)], -1).reshape(-1, 3)
    lid = np.stack([0.02 * np.cos(a), 0.02 * np.sin(a), 0 * a + ch * 1.15], -1)
    B.add(np.concatenate([cup, lid]) @ T.T + top, grid_faces(len(u) + 1, m, True), tone=np.concatenate([np.clip(0.25 + 9 * ribs, 0, 1).ravel(), 0 * a + 0.2]), mat=1)
    # arms
    S = 34
    s = np.linspace(0, 1, S)
    L = (0.80 if kind == "peri" else 0.92) * size
    if kind == "peri":
        N = 20
        az = np.repeat(np.arange(5) * 2 * np.pi / 5, 4) + np.tile([-0.40, -0.13, 0.13, 0.40], 5) * 1.17
        AZ = az[:, None] + 0.07 * np.sin(s * 5 + rng.uniform(0, 6, (N, 1))) * s
        rad = 0.0145 * size * (1.05 - 0.75 * s)
    else:
        N = 40
        sg = np.array([[(k >> q & 1) * 2 - 1 for q in range(3)] for k in range(8)])
        AZ = np.repeat(np.arange(5) * 2 * np.pi / 5, 8)[:, None] + sum(np.tile(sg[:, q], 5)[:, None] * w * smooth(l, l + 0.40, s) for q, (l, w) in enumerate(((0.05, 0.31), (0.22, 0.16), (0.45, 0.085))))
        AZ = AZ + 0.05 * np.sin(s * 7 + rng.uniform(0, 6, (N, 1))) * s
        rad = 0.0125 * size * (1.1 - 0.80 * s ** 0.8)
    o = openness * rng.uniform(0.85, 1.12, (N, 1))
    ph = 0.16 + o * (1.15 * s ** 0.8 + 0.55 * np.clip(s - 0.6, 0, 1) * (1 if openness > 0.6 else -2))
    ds = L / (S - 1) * rng.uniform(0.9, 1.05, (N, 1))
    rr = cr * 0.92 + np.cumsum(np.sin(ph) * ds, 1) - np.sin(ph[:, :1]) * ds
    zz = ch * 0.97 + np.cumsum(np.cos(ph) * ds, 1) - np.cos(ph[:, :1]) * ds
    P = np.stack([rr * np.cos(AZ), rr * np.sin(AZ), zz], -1)
    tang = np.stack([-np.sin(AZ), np.cos(AZ), 0 * AZ], -1)
    v, f = tubes(P, np.tile(rad, (N, 1)), tang[:, S // 2], 6)
    band = 0.45 + 0.4 * (np.sin(s * 60) > 0.2)
    B.add(v @ T.T + top, f, mat=1, tone=np.tile(np.repeat(band, 6), N))
    if kind == "peri":  # fine side branches, the net for food particles
        K = 44
        w = np.linspace(0.10, 0.99, K)
        i0 = np.clip((w * (S - 1)).astype(int), 0, S - 2)
        fr = (w * (S - 1) - i0)[None, :, None]
        base = P[:, i0] * (1 - fr) + P[:, i0 + 1] * fr
        along = unit(P[:, i0 + 1] - P[:, i0])
        out = []
        for side in (-1, 1):
            ln = (0.150 * size * np.sin(np.pi * np.clip(w * 0.86 + 0.10, 0, 1)) ** 0.7)[None, :, None] * rng.uniform(0.85, 1.1, (N, K, 1))
            d = unit(tang[:, i0] * side * 0.80 + along * 0.62)
            inward = unit(np.cross(along, tang[:, i0]))
            out.append(np.stack([base, base + d * ln * 0.5 + inward * ln * 0.05, base + unit(d + along * 0.35) * ln], 2).reshape(-1, 3, 3))
        Q = np.concatenate(out)
        v, f = tubes(Q, np.tile(np.array([0.0040, 0.0032, 0.0012]) * size, (len(Q), 1)), [0.21, 0.35, 0.9], 3)
        B.add(v @ T.T + top, f, mat=1, tone=0.95)
    return B.build(name, mats)


def lily(name, dark, mid, pale):
    def build(g):
        p, t, r = g.coord("Object"), g.attr("tone"), g.rand()
        n = g.noise(p, 5.0, 5, 0.6)
        c = g.mix(g.step(0.0, 0.55, t), dark, mid)
        c = g.mix(g.step(0.55, 1.0, t + (n - 0.5) * 0.8) * 0.8, c, pale)
        c = g.mix(g.step(0.52, 0.66, g.noise(p, 2.2, 4, 0.6)) * 0.35, c, dark)
        c = g.vm("MULTIPLY", c, g.vm("ADD", g.vm("SCALE", g.vec(0.8, 1.0, 1.2), scale=(r - 0.5) * 0.45), (1, 1, 1)))
        tr = g.node("ShaderNodeBsdfTranslucent")
        g.put(tr.inputs[0], c)
        return g.mix_shader(0.22, g.bsdf(c, 0.55, Specular_IOR_Level=0.35), tr.outputs[0])
    return material(name, build)


NAUT = (-0.85, 16.75)
ROLL = (0.25, 15.95)


def in_view(x, y):
    """True where a stem would stand in front of or right behind the things to look at: free cones (from, to, half angle, reach)."""
    for k, to, half, reach in (("c", (-3.35, 6.55), 13, 6.5), ("d", NAUT, 15, 9.0), ("d", ROLL, 9, 4.0), ("a", HERO, 9, 5.5), ("a", (8.66, 5.0), 13, 9.0)):
        ex, ey = NODE_XY[k]
        d = math.degrees(math.atan2(x - ex, y - ey) - math.atan2(to[0] - ex, to[1] - ey))
        if abs((d + 180) % 360 - 180) < half and math.hypot(x - ex, y - ey) < reach:
            return True
    return False


GARDEN = [(-3.4, 6.7, 1.3, 7), (-5.7, 9.6, 1.7, 10), (-9.6, 5.6, 1.9, 13), (-8.6, 9.4, 1.6, 9), (-7.0, 2.4, 1.5, 8), (-3.0, 9.4, 1.0, 4), (-1.0, 8.6, 1.5, 9), (2.3, 9.6, 1.4, 7), (-11.5, 10.0, 2.4, 13), (-4.6, 14.4, 1.6, 7),
          (-10.8, 1.6, 1.9, 9), (-5.2, -1.6, 1.3, 5), (3.6, 13.9, 1.4, 6), (0.5, 18.2, 2.0, 8), (4.9, 3.2, 0.9, 3), (6.2, -2.4, 1.5, 6), (-1.6, -7.2, 1.7, 7), (9.6, 3.4, 1.6, 6), (5.0, -9.6, 1.9, 8), (-9.0, -6.0, 2.0, 8), (12.8, -3.0, 2.0, 7), (-14.8, 4.0, 2.2, 9), (-8.0, 17.5, 2.6, 12), (-2.0, -14.5, 2.5, 9), (13.5, 3.5, 1.8, 6), (-16, 17, 3, 12), (6.0, 21.0, 3, 10), (-17, -5, 3, 10), (17, -14, 3, 9)]
if want("lily"):
    P1 = [lily("peri_s", (0.115, 0.055, 0.035), (0.39, 0.23, 0.13), (0.66, 0.50, 0.32)), lily("peri_c", (0.215, 0.070, 0.045), (0.60, 0.245, 0.130), (0.86, 0.56, 0.33))]
    P2 = [lily("giss_s", (0.080, 0.065, 0.035), (0.31, 0.26, 0.135), (0.58, 0.51, 0.32)), lily("giss_c", (0.115, 0.055, 0.080), (0.42, 0.235, 0.275), (0.78, 0.57, 0.55))]
    P3 = [P1[0], lily("peri_y", (0.200, 0.125, 0.040), (0.60, 0.425, 0.165), (0.86, 0.73, 0.43))]
    LILY = collection("lily", [crinoid("l00", "peri", 1.75, 1, P1, 0.85, 1.25), crinoid("l01", "peri", 3.3, 2, P1, 0.72), crinoid("l02", "peri", 2.7, 3, P3, 0.95, 1.1), crinoid("l03", "peri", 4.2, 4, P3, 0.80, 1.1),
                              crinoid("l04", "giss", 2.0, 5, P2, 0.80), crinoid("l05", "giss", 2.9, 6, P2, 0.95, 1.05), crinoid("l06", "giss", 1.4, 7, P2, 0.45, 0.9), crinoid("l07", "peri", 1.3, 8, P1, 0.35, 0.8), crinoid("l08", "peri", 2.2, 9, P3, 0.55, 0.95)])
    rng = np.random.default_rng(23)
    L = [(-3.35, 6.55, 0.6, 1.12, 0), (-3.55, 4.55, 0.2, 0.95, 4), (-3.6, 7.65, 0.4, 0.85, 8)]  # the ones in front of c
    for gx, gy, spread, n in GARDEN:
        got = 0
        for _ in range(n * 6):
            x, y = gx + rng.normal(0, spread * 0.62), gy + rng.normal(0, spread * 0.62)
            if got >= n or float(path_dist(x, y)) < 1.05 or float(node_dist(x, y)) < 2.0 or in_view(x, y) or min(math.hypot(x - q[0], y - q[1]) for q in L) < 0.42:
                continue
            L.append((x, y, 0.45 + rng.normal(0, 0.45), rng.uniform(0.78, 1.18), int(rng.integers(0, 9))))
            got += 1
    L = np.array(L)
    e = rng.normal(0, 0.05, (len(L), 3))
    e[:, 2] = L[:, 2]
    e[0] = (0, 0, L[0, 2])
    log("hero cup", (rot([0, 0, 1.0], L[0, 2]) @ CUPS["l00"]) * L[0, 3] + [L[0, 0], L[0, 1], floor_at(L[0, 0], L[0, 1])])
    scatter("lilies", LILY, np.stack([L[:, 0], L[:, 1], h1(L[:, 0], L[:, 1])], -1), e, L[:, 3], L[:, 4].astype(int))
    log("crinoids", len(L))


# ─── SHELLS, STEM PIECES, SAND GRAINS ───────────────────────────────────────
def lampshell(name, mat, ribs=34, both=True, flat=1.0):
    """Atrypa type: rounded outline, straight short hinge, fine ribs crossed by growth lines. Unit width."""
    B = Batch()
    r, a = np.linspace(0, 1, 34), np.linspace(0, 2 * np.pi, 180, endpoint=False)
    Rr, Aa = np.meshgrid(r, a, indexing="ij")
    out = 0.5 * (1 - 0.10 * smooth(0.55, 1.0, -np.sin(Aa)) + 0.02 * np.cos(2 * Aa))
    x, y = out * Rr * np.cos(Aa), out * Rr * np.sin(Aa)
    d = np.hypot(x, y + 0.47)
    phi = np.arctan2(x, y + 0.47 + 1e-6)
    rb = np.cos(phi * ribs) * smooth(0.06, 0.3, d)
    gl = (d * 8.5) % 1.0
    rough = 0.010 * rb + 0.012 * gl * smooth(0.2, 0.6, d)
    for sg, h in ((1, 0.27 * flat), (-1, 0.15 * flat))[: 2 if both else 1]:
        z = h * (1 - Rr ** 2.3) ** 0.75 * (1 + 0.35 * np.exp(-(d / 0.30) ** 2)) - 0.03 * np.exp(-((x) / 0.12) ** 2) * smooth(0.2, 0.5, y) * sg
        z = sg * (z + rough * smooth(1.0, 0.9, Rr))
        B.add(np.stack([x, y, z], -1).reshape(-1, 3), grid_faces(34, 180, True), tone=np.clip(0.45 + 0.35 * rb + 0.35 * (gl - 0.5), 0, 1).ravel())
    return B.build(name, mat)


def stem_piece(name, mat, n, seed):
    """Fallen piece of crinoid stem: a stack of coin-like discs with a hole; lies on its side."""
    B = Batch()
    m = 26
    a = np.linspace(0, 2 * np.pi, m, endpoint=False)
    x, r, tn = [], [], []
    for k in range(n):
        q = 1.10 if k % 3 == 0 else 1.0
        x += [k + 0.03, k + 0.16, k + 0.84, k + 0.97]
        r += [0.84, q, q, 0.84]
        tn += [0.0, 0.8, 0.8, 0.0]
    x, r = np.array([0.0, 0.03] + x + [n - 0.03, float(n)]) * 0.42 - 0.21 * n, np.array([0.18, 0.2] + r + [0.2, 0.18])
    tn = np.array([0, 0.0] + tn + [0.0, 0])
    v = np.stack([np.repeat(x[:, None], m, 1) + 0 * a, r[:, None] * np.cos(a) * 0.5, r[:, None] * np.sin(a) * 0.5], -1).reshape(-1, 3)
    B.add(v, grid_faces(len(x), m, True), tone=np.repeat(tn, m))
    return B.build(name, mat)


if want("small"):
    M_SH1 = stony("shell1", (0.115, 0.080, 0.050), (0.36, 0.27, 0.175), (0.64, 0.55, 0.42), scale=8, rough=0.5)
    M_SH2 = stony("shell2", (0.10, 0.080, 0.070), (0.44, 0.38, 0.31), (0.78, 0.74, 0.65), scale=8, rough=0.5)
    M_STEM = stony("stem", (0.10, 0.070, 0.042), (0.36, 0.285, 0.190), (0.62, 0.53, 0.39), scale=5, rough=0.7)
    SHELL = collection("shell", [lampshell("b0", M_SH1), lampshell("b1", M_SH1, 26, flat=0.8), lampshell("b2", M_SH2, 22, False, 0.7), lampshell("b3", M_SH2, 38, False, 0.45)])
    STEMS = collection("stems", [stem_piece(f"q{k}", M_STEM, n, k) for k, n in enumerate((1, 2, 5, 9, 14))])
    CHIP = rock_variants(5, material("chip", lambda g: g.bsdf(g.mix(g.rand(), (0.20, 0.155, 0.10), (0.62, 0.54, 0.40)), 0.85)), seed=5, detail=2, prefix="chip")
    rng = np.random.default_rng(31)

    def strew(n, seed, near=0.7, far=9.0, power=1.2, clump=0.10):
        """Points around all standpoints: dense near the visitor, in drifts, not on the trail of the trilobite."""
        q = np.random.default_rng(seed)
        out = []
        for x0, y0 in NODE_XY.values():
            r, t = near + (far - near) * q.random(n) ** power, q.uniform(0, 6.283, n)
            out.append(np.stack([x0 + r * np.cos(t), y0 + r * np.sin(t)], -1))
        p = np.concatenate(out)
        keep = fbm(p[:, 0] / 1.7, p[:, 1] / 1.7, 3, seed=91) + q.normal(0, 0.10, len(p)) > clump
        keep &= np.hypot(p[:, 0] - HERO[0], p[:, 1] - HERO[1]) > 0.62
        keep &= trail_marks(p[:, 0], p[:, 1])[1] < 0.05
        return p[keep]

    p = strew(520, 1)
    n = len(p)
    size = 0.07 + 0.19 * rng.random(n) ** 1.6
    k = rng.integers(0, 4, n)
    flip = np.where((k >= 2) & (rng.random(n) < 0.3), np.pi, 0)
    e = lay(p[:, 0], p[:, 1], rng.uniform(0, 6.28, n), 0.20, 0.08, 1.0, rng)
    e[:, 0] += flip
    scatter("shells", SHELL, np.stack([p[:, 0], p[:, 1], h1(p[:, 0], p[:, 1]) + np.where(flip > 0, 0.16, np.where(k < 2, 0.10, -0.01)) * size], -1), e, size, k)
    p = strew(1000, 2, clump=0.10)
    q = np.random.default_rng(8)
    extra = np.array([-4.35, 4.9]) + q.normal(0, 0.42, (170, 2))  # a drift of stem pieces in front of c
    p = np.concatenate([p, extra])
    n = len(p)
    size = 0.022 + 0.040 * rng.random(n) ** 1.7
    k = rng.choice(5, n, p=[0.60, 0.20, 0.10, 0.06, 0.04])
    e = lay(p[:, 0], p[:, 1], rng.uniform(0, 6.28, n), 0.10, 0.08, 1.0, rng)
    e[:, 1] += np.where((k == 0) & (rng.random(n) < 0.75), np.pi / 2, 0)
    scatter("stems", STEMS, np.stack([p[:, 0], p[:, 1], h1(p[:, 0], p[:, 1]) + size * np.where(k == 0, 0.20, 0.40)], -1), e, size, k)
    p = strew(9000, 3, near=0.5, far=7.0, clump=-0.02)
    n = len(p)
    size = 0.005 + 0.020 * rng.random(n) ** 3
    scatter("chips", CHIP, np.stack([p[:, 0], p[:, 1], h1(p[:, 0], p[:, 1]) + size * 0.2], -1), rng.uniform(0, 6.28, (n, 3)), size, rng.integers(0, 5, n))
    # living Atrypa in groups beside d and b
    nest = [(-2.55, 15.25, 13, 0.30), (0.75, 12.35, 6, 0.24), (9.0, 7.45, 5, 0.22), (4.4, 1.3, 5, 0.26), (-6.9, 7.9, 5, 0.24)]
    q = np.random.default_rng(6)
    L = []
    for x0, y0, m, wd in nest:
        for _ in range(m * 8):
            if sum(1 for w in L if w[4] == x0) >= m:
                break
            x, y = x0 + q.normal(0, wd), y0 + q.normal(0, wd * 0.8)
            if all(math.hypot(x - w[0], y - w[1]) > 0.24 for w in L):
                L.append((x, y, q.uniform(0.24, 0.34), q.uniform(0, 6.28), x0))
    L = np.array(L)
    e = lay(L[:, 0], L[:, 1], L[:, 3], 0.22, 0.12, 1.0, q)
    scatter("atrypa", SHELL, np.stack([L[:, 0], L[:, 1], h1(L[:, 0], L[:, 1]) + 0.11 * L[:, 2]], -1), e, L[:, 2], q.integers(0, 2, len(L)))
    log("small things")


# ─── ORTHOCONE AND ROLLED-UP TRILOBITE ──────────────────────────────────────
def orthocone(name, shell, skin, eyemat):
    """Dawsonoceras type: straight ringed shell with wavy growth lines, unit length without arms, opening towards +x."""
    n, m = 620, 96
    t = np.linspace(0, 1, n)
    a = np.linspace(0, 2 * np.pi, m, endpoint=False)
    r = 0.012 + 0.088 * t
    ph = np.cumsum(1 / (0.35 + 0.9 * t)) / n * 19
    wave = 0.030 * np.cos(9 * a)
    ring = 0.5 + 0.5 * np.cos(2 * np.pi * (ph[:, None]))
    fine = np.abs(np.sin(np.pi * (ph[:, None] * 7 + wave * 14)))
    rr = r[:, None] * (1 + 0.085 * ring ** 1.4 + 0.016 * fine) * smooth(0, 0.012, t)[:, None] ** 0.5
    B = Batch()
    x = t - 1.0
    v = np.stack([np.repeat(x[:, None], m, 1), rr * np.cos(a), rr * np.sin(a)], -1).reshape(-1, 3)
    B.add(v, grid_faces(n, m, True), tone=np.clip(0.25 + 0.45 * ring + 0.30 * fine, 0, 1).ravel())
    # head, eyes and arms (soft parts are a guess)
    u = np.linspace(0, 1, 18)
    hr = 0.090 * np.interp(u, [0, 0.35, 0.7, 1], [0.98, 0.98, 0.90, 0.55])
    hv, hf, uv = tube(np.stack([-0.03 + 0.15 * u, 0 * u, -0.006 * u], -1), hr, 40, squash=np.stack([0 * u + 1, 0 * u + 0.94], -1))
    B.add(hv, hf, uv, mat=1, tone=0.35)
    s = np.linspace(0, 1, 26)
    P, Rr = [], []
    for k in range(10):
        q = 2 * np.pi * (k + 0.5) / 10
        L = 0.22 + 0.05 * math.sin(k * 2.1)
        spread = 0.045 + 0.075 * s ** 1.2 + 0.03 * np.sin(s * 5 + k * 1.7) * s
        P.append(np.stack([0.095 + L * s, math.cos(q) * spread + 0.02 * np.sin(s * 6 + k) * s, math.sin(q) * spread * 0.9 - 0.035 * s ** 2], -1))
        Rr.append(0.0185 * (1.04 - 0.93 * s))
    v, f = tubes(np.array(P), np.array(Rr), [0, 0.3, 1.0], 10)
    B.add(v, f, mat=1, tone=np.tile(np.repeat(0.3 + 0.6 * s, 10), 10))
    E = Batch()
    for sd in (-1, 1):
        ball(B, (0.052, sd * 0.076, 0.022), 0.026, 18, mat=1, tone=0.9)
        ball(E, (0.056, sd * 0.090, 0.024), 0.0155, 16)
    return [B.build(name, [shell, skin]), E.build(name + "eye", eyemat)]


def nacre(g):
    p, t = g.coord("Object"), g.attr("tone")
    n = g.noise(p, 9.0, 6, 0.62)
    z = g.xyz(p)[2]
    c = g.mix(g.step(0.15, 0.85, t), (0.17, 0.095, 0.050), (0.52, 0.385, 0.235))
    c = g.mix(g.step(0.70, 1.0, t) * 0.6, c, (0.78, 0.68, 0.50))
    y = g.xyz(p)[1]
    band = g.m("SINE", g.m("ARCTAN2", z, y) * 11.0 + (n - 0.5) * 1.2)  # colour bands along the shell, as on fossils from Gotland
    c = g.mix(g.step(-0.05, 0.45, band) * 0.78, c, (0.17, 0.070, 0.040))
    return g.bsdf(c, 0.38, g.bump(g.noise(p, 90, 3), 0.12, 0.002), Specular_IOR_Level=0.5, Coat_Weight=0.25, Coat_Roughness=0.3)


def squid(g):
    p, t = g.coord("Object"), g.attr("tone")
    c = g.mix(t, (0.36, 0.165, 0.115), (0.66, 0.42, 0.31))
    c = g.mix(g.step(0.26, 0.12, g.voronoi(p, 62)) * 0.55, c, (0.24, 0.060, 0.045))
    return g.bsdf(c, 0.38, Specular_IOR_Level=0.45, Subsurface_Weight=0.15, Subsurface_Scale=0.02)


if want("orth"):
    S1, S2 = material("nacre", nacre), material("squid", squid)
    group("orth", orthocone("orth", S1, S2, EYE), (NAUT[0], NAUT[1], floor_at(*NAUT) + 0.98), D(205), 1.75, D(66), 0.0)
    group("orthfar2", orthocone("orth3", S1, S2, EYE), (5.6, 22.0, floor_at(5.6, 22.0) + 3.4), D(120), 1.4, D(62), 0.0)
    group("orthfar", orthocone("orth2", S1, S2, EYE), (-13.5, 12.8, floor_at(-13.5, 12.8) + 2.6), D(20), 1.8, D(74), 0.0)
if want("tri"):
    parts = calymene("roll", [TRI2, LIMB], EYE, rolled=True, seed=3)
    co = np.array([v.co[:] for v in parts[0].data.vertices])
    mid, low = (co.min(0) + co.max(0)) / 2, co[:, 2].min()
    v, f = ico(4)  # the soft body, seen as a dark filling between the edges of the shell
    # The ends of the ribs meet at the sides, so the filling is ribbed as well and reaches almost to the edge of the shell.
    turn = np.arctan2(v[:, 2], v[:, 0])
    comb_ = 1 + 0.030 * np.cos(turn * 26) * np.clip(1 - v[:, 1] ** 2, 0, 1) ** 0.5
    parts.append(mesh_object("rollbody", v * np.stack([comb_, comb_, comb_], -1) * [0.205, 0.245, 0.185] + mid, f, TRI2, attrs={"tone": np.clip(0.30 + 0.30 * np.cos(turn * 26), 0, 1)}))
    k, yaw = 0.78, D(arg("rollyaw", 158))
    group("rolled", parts, (ROLL[0] - mid[0] * k * math.cos(yaw), ROLL[1] - mid[0] * k * math.sin(yaw), floor_at(*ROLL) - low * k - 0.035), yaw, k, 0.0, 0.0)
    log("rolled centre", ROLL, floor_at(*ROLL) + (mid[2] - low) * k)
    group("second", calymene("cal2", [TRI2, LIMB], EYE, bend=-0.06, seed=2, nv=300, nu=130), (-1.75, 4.55, rest_on(-1.75, 4.55, 0.4) + 0.012), D(-20), 0.58, 0.0, 0.0)
    log("animals")


# ─── LIGHT, WATER AND CAMERA ────────────────────────────────────────────────
sea_light(strength=arg("sun", 4.7), color=(0.98, 1.0, 0.85), caustics=arg("cau", 0.85), window=((0.46, 0.88, 0.84), (1.25, 1.45, 1.28)))
for i, (k, (x, y)) in enumerate(NODE_XY.items()):
    drifting(1300, 13.0, center=(x, y, floor_at(x, y) + 1.3), seed=6 + i, clear=1.1, glow=0.8)
EYE_H = {"a": 1.28, "b": 1.45, "c": 1.60, "d": 1.35}
NODES = {k: (x, y, round(floor_at(x, y) + EYE_H[k], 3), 0) for k, (x, y) in NODE_XY.items()}
log(NODES)
for k in "efgh":  # extra cameras for close-ups while building: e=x,y,z
    if arg(k, ""):
        NODES[k] = (*[float(q) for q in arg(k, "").split(",")], 0)
render(NODES, "silurian", exposure=arg("ev", 0.25), look="AgX - Medium High Contrast")
