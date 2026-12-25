# Late Carboniferous: a coal-forming swamp forest near the equator, about 319-318 million years ago
# (Kozlu Formation, Zonguldak, Turkiye). Scale trees, horsetail relatives and seed ferns; no animals.
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa

reset()
SUN_AZ, SUN_EL = 16, 36
SD = sun_dir(SUN_AZ, SUN_EL)


def mist(g, view):
    z = g.xyz(view)[2]
    return g.ramp(g.step(-0.25, 0.75, z), (0.0, (0.23, 0.26, 0.17)), (0.35, (0.47, 0.50, 0.36)), (1.0, (0.62, 0.68, 0.60)))


HAZE.update(color=mist, density=arg("haze", 0.030), sun=SD, glow=(1.35, 1.12, 0.70), strength=0.62)
from plants import *  # noqa  (materials read HAZE)

rng = np.random.default_rng(12)


def channel(x, y):
    return x - 2.6 - 3.6 * np.sin(y / 11.0 + 0.2) - 0.05 * y


# A cut bank opposite standpoint d: its layers repeat, in soft mud, the coal section of today.
BANK, BT, BN = np.array([5.2, 10.2]), np.array([0.69, 0.724]), np.array([-0.724, 0.69])
HILLS = [(-7.0, 5.6, 0.22, 2.6), (1.6, 13.6, 0.42, 2.2)]


def bank_uv(x, y):
    dx, dy = x - BANK[0], y - BANK[1]
    u = dx * BT[0] + dy * BT[1]
    return u, -(dx * BN[0] + dy * BN[1]) - 0.22 * np.sin(u * 1.25) - 0.05 * u ** 2


def height(x, y):
    r = np.hypot(x, y)
    z = 0.20 + 0.62 * fbm(x / 13, y / 13, 4, seed=4) + 0.20 * fbm(x / 2.7, y / 2.7, 5, 0.55, seed=9)
    z -= 1.25 * np.exp(-(channel(x, y) / 2.7) ** 2)
    z += 0.42 * np.exp(-(r / 2.6) ** 2) + 0.40 * np.exp(-(np.hypot(x + 7.5, y - 13) / 2.6) ** 2)
    for hx, hy, hh, hw in HILLS:
        z += hh * np.exp(-((x - hx) ** 2 + (y - hy) ** 2) / hw ** 2)
    z += 0.80 * np.exp(-(((x - 3.0) ** 2 + (y - 7.0) ** 2) / 1.7 ** 2) ** 1.5)  # low ground that ties the bank to the shore
    u, s = bank_uv(x, y)
    z -= 0.75 * np.exp(-(((s + 1.5) / 1.3) ** 2 + (u / 3.2) ** 2))
    # The bank is the cut edge of higher forest floor: it runs back, and sideways it sinks slowly into the shore.
    w = smooth(0.30, 0.75, s) * (1 - smooth(4.2, 9.5, s)) * (1 - smooth(3.9, 7.6, u)) * (1 - smooth(2.7, 4.6, -u)) * smooth(5.2, 7.8, r)
    z = z * (1 - w) + (1.24 + 0.16 * fbm(x / 1.4, y / 1.4, 4, seed=31)) * w
    z += (1 - smooth(8, 30, r)) * fbm(x / 0.35, y / 0.35, 5, 0.6, seed=22) * 0.035
    return z


def h1(x, y):
    return height(np.asarray(x, float)[None], np.asarray(y, float)[None])[0]


def mud(g):
    p = g.pos()
    z = g.xyz(p)[2]
    n, f = g.noise(p, 0.8, 9, 0.62), g.noise(p, 11, 7, 0.7)
    lit = g.voronoi(g.vm("MULTIPLY", p, (1, 1, 0.2)), 16, out=1)
    c = g.mix(g.step(0.3, 0.7, n), (0.022, 0.016, 0.010), (0.070, 0.049, 0.029))
    c = g.mix(g.step(0.45, 0.75, f) * 0.55, c, (0.17, 0.115, 0.06))
    felt = g.attr("moss") * g.step(0.46, 0.62, g.noise(p, 3.1, 9, 0.72)) * g.step(0.36, 0.60, f)  # thin green film in damp hollows and at the feet of trunks
    c = g.mix(felt * 0.62, c, g.mix(n, (0.026, 0.032, 0.012), (0.058, 0.066, 0.026)))
    wet = g.step(0.34, 0.03, z)
    c = g.mix(wet * 0.6, c, (0.014, 0.011, 0.008))
    return g.bsdf(c, 0.95 - wet * 0.50, g.bump(n * 0.4 + f * 0.55, 0.8, 0.05), Specular_IOR_Level=0.18)


def swamp_water(g):
    p = g.pos()
    r = g.noise(p, 2.2, 4, 0.5)
    film = g.step(0.57, 0.70, g.noise(p, 0.7, 9, 0.66))
    c = g.mix(film * 0.55, (0.010, 0.0085, 0.005), (0.075, 0.075, 0.028))
    return g.bsdf(c, g.m("ADD", 0.025, film * 0.33), g.bump(r, 0.05, 0.03), Specular_IOR_Level=0.7)


FEET = np.array([[-2.9, 5.6], [6.9, 7.8], [5.2, -5.4], [-5.6, -4.6], [-4.4, 17.0], [8.8, 17.5], [-12.4, 9.0], [-9.58, 17.96], [-4.6, 1.2], [-10.4, 14.6]])


def ground(x, y):
    if x.size < 2:
        return height(x, y), {"moss": np.zeros_like(x)}
    k = int(np.searchsorted(np.hypot(x[:, 0], y[:, 0]), 32))  # only near the visitor
    z, far, x, y = height(x, y), np.zeros_like(x[k:]), x[:k], y[:k]
    foot = np.max([np.exp(-((x - a) ** 2 + (y - b) ** 2) / 1.3 ** 2) for a, b in FEET], 0)
    return z, {"moss": np.concatenate([np.maximum(foot, smooth(-0.02, -0.30, fbm(x / 2.7, y / 2.7, 3, 0.55, seed=9))), far])}


polar_terrain("mud", ground, material("mud", mud), r1=260, nr=arg("nr", 520), nt=arg("nt", 1300))
q = 260.0
mesh_object("water", [[-q, -q, 0], [q, -q, 0], [q, q, 0], [-q, q, 0]], np.array([[0, 1, 2, 3]]), material("water", swamp_water))
log("ground")

BARK, JOINT = lepido_bark(), jointed_stem()
LEAF = leaf_mat("leaf", (0.030, 0.062, 0.014), (0.115, 0.185, 0.035))
FERN = leaf_mat("fern", (0.032, 0.080, 0.014), (0.13, 0.235, 0.035))
ROOT = material("root", lambda g: g.bsdf(
    g.mix(g.noise(g.coord("Object"), 5, 8, 0.65), (0.022, 0.019, 0.012), (0.088, 0.072, 0.045)), 0.8,
    g.bump(g.noise(g.vm("MULTIPLY", g.coord("Object"), (9, 9, 1.2)), 2.0, 6), 0.9, 0.03)))



def rib_bark(g):
    """Sigillaria: broad upright ribs; one row of small scars on each, shifted from rib to rib so that no rings appear."""
    u, v, _ = g.xyz(g.coord("UV"))
    rib = g.m("ABSOLUTE", g.m("FRACT", u) - 0.5) * 2
    r = 1 - g.step(0.45, 1.0, rib)
    fv = g.m("ABSOLUTE", g.m("FRACT", v + g.m("FLOOR", u) * 0.618) - 0.5)
    scar = (1 - g.step(0.10, 0.22, fv)) * (1 - g.step(0.20, 0.42, rib))
    p = g.coord("Object")
    n = g.noise(p, 1.6, 8, 0.6)
    streak = g.noise(g.vec(u * 0.45, v * 0.012, 0.0), 1.0, 4, 0.6)
    c = g.mix(g.step(0.3, 0.7, n * 0.45 + streak * 0.55), (0.095, 0.076, 0.058), (0.265, 0.222, 0.18))
    c = g.mix((1 - r) * 0.88, c, (0.022, 0.017, 0.014))
    c = g.mix(scar * 0.42, c, (0.40, 0.35, 0.29))
    c = g.mix(g.step(0.54, 0.70, g.noise(p, 1.2, 7, 0.65)) * 0.35, c, (0.065, 0.075, 0.03))
    return g.bsdf(c, 0.78, g.bump(r * 1.2 + scar * 0.12 + n * 0.2, 1.0, 0.035))


RIB = material("ribs", rib_bark)


def trunk(B, rg, H, r0, top, uvs, mat, sides=48, wob=0.35):
    z = np.concatenate([np.linspace(-0.7, 2, 20), np.linspace(2.4, H, 26)])
    a = rg.uniform(0, 6.28, 2)
    path = np.stack([(np.sin(z / H * 3.2 + a[0]) - np.sin(a[0])) * wob * z / H, (np.sin(z / H * 2.6 + a[1]) - np.sin(a[1])) * wob * z / H, z], -1)
    rad = r0 * (1 + 0.55 * np.exp(-(z + 0.1) / 0.5)) * (1 - (1 - top) * np.clip(z / H, 0, 1) ** 1.2)
    v, f, uv = tube(path, rad, sides, uvs)
    B.add(v, f, uv, mat=mat)
    return path, rad


def scale_tree(name, seed, H, r0, clear=0.70, forks=5, angle=(0.30, 0.55), rise=0.10, lost=0.0, uneven=0.25, bend=0.12, leaf=0.52):
    """Grown Lepidodendron: a clear trunk, then a crown that forks again and again in turning planes; leaf tufts droop at the ends."""
    rg = np.random.default_rng(seed)
    B = Batch()
    path, rad = trunk(B, rg, H * clear, r0, 0.56, (70, 1 / 0.115), 0)
    stigmaria(B, rg, r0)

    def fork(p, d, L, r, depth, side):
        s = np.linspace(0, 1, 4)[:, None]
        q = p + d * L * s + np.array([0, 0, -1.0]) * L * bend * (1.0 - depth / forks) * s ** 2 + unit(rg.normal(0, 1, 3)) * 0.07 * L * np.sin(np.pi * s)
        gone = depth < forks and rg.uniform() < lost
        if gone:
            q = p + (q - p) * rg.uniform(0.15, 0.6)
        v, f, uv = tube(q, r * np.linspace(1, 0.80, 4), 10 if depth > 1 else 6, (26, 9), cap=gone)
        B.add(v, f, uv, mat=0)
        if gone:
            return
        e = unit(q[-1] - q[-2])
        if depth <= 1:
            leafy_axis(B, q[0], q[-1], rg, 85, leaf * 0.9, 0.028, 1.05, 0.75, -0.12)
        if depth == 0:
            leafy_axis(B, q[-1], q[-1] + e * 0.45, rg, 230, leaf * 1.1, 0.030, 0.80, 0.85, 0.08)
            return
        ax = unit(np.cross(e, rot(unit(e), rg.uniform(0.9, 2.2)) @ side))
        a = rg.uniform(*angle, 2)
        k = rg.uniform(1 - uneven, 1.0 + uneven * 0.4, 2)
        for sg, ang, kk in ((1, a[0], k[0]), (-1, a[1], k[1])):
            nd = unit(rot(ax, sg * ang) @ e + np.array([0, 0, rise * depth / forks]))
            fork(q[-1], nd, L * 0.80 * kk, r * 0.72 * kk ** 0.4, depth - 1, unit(np.cross(nd, ax)))

    fork(path[-1], unit(path[-1] - path[-3]), H * (1 - clear) * 0.30, rad[-1], forks, np.array([1.0, 0.2, 0]))
    return B.build(name, [BARK, LEAF, ROOT], link=False)


def brush(B, rg, P, r, n, length, tone=0.0):
    """Long grass-like leaves on the last metre of an axis: the young stand up, the old hang down."""
    d = unit(P[-1] - P[0])
    t = rg.uniform(0, 1, n) ** 0.8
    dd = unit(spiral_dirs(n, d, rg, 1.25) + d * (1.9 * t - 0.45)[:, None])
    base = np.stack([np.interp(t, np.linspace(0, 1, len(P)), P[:, k]) for k in range(3)], -1)
    blades(B, base + dd * r * 0.7, dd, length * rg.uniform(0.65, 1.1, n), 0.026, 1.05 - 0.55 * t, 5, tone=t * 0.6 - 0.35 + tone + rg.normal(0, 0.1, n))


def pole(name, seed, H, r0, leaf=0.85, n=420):
    """Young scale tree: no branches, a brush of long leaves at the top."""
    rg = np.random.default_rng(seed)
    B = Batch()
    path, rad = trunk(B, rg, H, r0, 0.62, (30, 1 / 0.07), 0, 20, 0.25)
    k = max(3, int(26 * min(0.45, 1.5 / H)))
    brush(B, rg, path[-k:], rad[-1], n, leaf)
    return B.build(name, [BARK, LEAF], link=False)


def rib_tree(name, seed, H, r0, arms):
    """Sigillaria: ribbed trunk, no fork or one or two thick ones, grass-like leaf tufts."""
    rg = np.random.default_rng(seed)
    B = Batch()
    path, rad = trunk(B, rg, H, r0, 0.74, (48, 1 / 0.1), 2, wob=0.2)
    R0 = Batch()
    stigmaria(R0, rg, r0, 2.2)
    for v, f4, f3, uv in zip(R0.v, R0.f[4], R0.f[3][::2], R0.u):
        B.add(v, f4 - f4.min(), uv, mat=3)
    if not arms:
        brush(B, rg, path[-5:], rad[-1], 620, 1.0)
    t = np.linspace(0, 1, 12)

    def arm(p, a, L, out, r, more):
        P = p + np.stack([math.cos(a) * out * t ** 0.75, math.sin(a) * out * t ** 0.75, L * t], -1) - [0, 0, 0.12]
        v, f, uv = tube(P, r * (0.80 - 0.14 * t), 26, (36, 1 / 0.1))
        B.add(v, f, uv, mat=2)
        if more:
            arm(P[-1], a + 1.2, L * 0.55, out * 0.75, r * 0.78, 0)
            arm(P[-1], a - 1.5, L * 0.75, out * 0.6, r * 0.78, 0)
        else:
            brush(B, rg, P[-6:], r * 0.6, 520, 1.0)
    if arms:
        a = rg.uniform(0, 6.28)
        arm(path[-1], a, 3.1, 0.95, rad[-1], 0)
        arm(path[-1], a + math.pi, 2.3 if arms == 1 else 1.9, 0.8, rad[-1] * 0.92, arms > 1)
    return B.build(name, [BARK, LEAF, RIB, ROOT], link=False)


def stub(name, seed, H, r0, limb=False):
    """Dead standing trunk: the crown is gone, the hollow bark is torn at the top."""
    rg = np.random.default_rng(seed)
    B = Batch()
    z = np.concatenate([np.linspace(-0.7, 2, 14), np.linspace(2.4, H, 20)])
    path = np.stack([0.25 * np.sin(z / H * 2), 0.2 * np.sin(z / H * 3), z], -1)
    rad = r0 * (1 + 0.5 * np.exp(-(z + 0.1) / 0.5)) * (1 - 0.25 * z.clip(0) / H)
    v, f, uv = tube(path, rad, 40, (56, 1 / 0.115), cap=False)
    a = np.linspace(0, 2 * np.pi, 41)
    tear = 0.9 * np.cos(a - 1) + 0.35 * np.sin(3 * a) + 0.25 * np.sin(7 * a + 1) + 0.14 * np.sin(16 * a)
    v[-41:, 2] += tear * 0.9
    v[-82:-41, 2] += tear * 0.35
    B.add(v, f, uv, mat=0)
    stigmaria(B, rg, r0, 4.0)
    if limb:
        t = np.linspace(0, 1, 6)
        v, f, uv = tube(path[-4] + np.stack([1.5 * t, 0.3 * t, 1.5 * t - 0.5 * t ** 2], -1), r0 * (0.42 - 0.12 * t), 12, (26, 9))
        B.add(v, f, uv, mat=0)
    return B.build(name, [BARK, LEAF, ROOT], link=False)


big = collection("big", [
    scale_tree("l0", 101, 28, 0.52), scale_tree("l1", 102, 24, 0.44, 0.66, 5, (0.16, 0.36), 0.30), scale_tree("l2", 103, 30, 0.56, 0.72, 5, (0.32, 0.60), 0.08, 0.16),
    scale_tree("l3", 104, 20, 0.36, 0.62, 5, (0.25, 0.75), 0.16, 0.05, 0.45),
    rib_tree("s0", 201, 13.5, 0.42, 1), rib_tree("s1", 202, 11.5, 0.34, 0), rib_tree("s2", 203, 14.5, 0.44, 2),
    scale_tree("l4", 105, 17, 0.28, 0.76, 3, (0.25, 0.50), 0.22, 0.0, 0.35, 0.2, 0.75),
    pole("p0", 301, 11.5, 0.17, 0.95, 520), pole("p1", 302, 7.5, 0.13), stub("d0", 401, 7.0, 0.40), stub("d1", 402, 13.0, 0.42, True),
    scale_tree("l5", 107, 26, 0.48, 0.64, 6, (0.35, 0.62), 0.0, 0.04, 0.30, 0.38)])
mid = collection("mid", [pole(f"y{i}", 310 + i, H, r, 0.8, 300) for i, (H, r) in enumerate([(5.2, 0.10), (3.1, 0.075)])]
                 + [calamites(f"c{i}", [BARK, LEAF, ROOT, JOINT], 400 + i, H, r) for i, (H, r) in enumerate([(8.5, 0.12), (6.2, 0.09), (4.2, 0.07)])]
                 + [seed_fern(f"t{i}", [BARK, FERN, ROOT], 500 + i, H) for i, H in enumerate([3.4, 2.1, 4.6])])
low = collection("low", [fern_bush(f"f{i}", [BARK, FERN], 600 + i, n, L, p, w) for i, (n, L, p, w) in enumerate([(9, 1.25, 0.62, 0.62), (7, 0.9, 0.75, 0.75), (11, 1.6, 0.55, 0.5), (6, 0.55, 0.6, 0.7)])])
log("plants")

NODE_XY = {"a": (0.0, 0.0), "b": (-7.5, 13.0)}


def place(n, rmin, rmax, gap, taken, water_ok=False, power=0.5, clear=2.4, lane=3.0):
    pts = []
    T = np.zeros((len(taken) + n, 3))
    T[:len(taken)] = taken
    for _ in range(n * 14):
        if len(pts) >= n:
            break
        r, a = rmin + (rmax - rmin) * rng.uniform() ** power, rng.uniform(0, 6.283)
        x, y = r * math.cos(a), r * math.sin(a)
        if any(math.hypot(x - nx, y - ny) < clear for nx, ny in NODE_XY.values()):
            continue
        if abs(channel(x, y)) < lane and r < 75:
            continue
        m = len(taken)
        if ((x - T[:m, 0]) ** 2 + (y - T[:m, 1]) ** 2 < (gap + T[:m, 2]) ** 2 / 4).any():
            continue
        if not water_ok and h1([x], [y])[0] < 0.05:
            continue
        pts.append((x, y))
        T[m] = x, y, gap
        taken.append((x, y, gap))
    return np.array(pts)


# The walk: c is the crossing (a, b, d), b and d are linked too. Nothing may stand on these lines.
WALK = {"a": (0.0, 0.0), "b": (-7.5, 13.0), "c": (-7.0, 5.6), "d": (1.6, 13.6)}
LINKS = [("a", "c"), ("c", "b"), ("c", "d"), ("b", "d")]
# Places that need air: cordaites, creeping plants, fallen crown, the view to the bank.
OPEN = [(-10.4, 4.4, 2.2), (-9.6, 6.4, 1.9), (5.2, 14.6, 2.8), (3.6, 11.6, 2.4), (5.3, 10.0, 2.4), (-7.9, 15.4, 1.9), (4.6, 10.9, 2.4), (6.4, 11.9, 2.0), (3.6, 9.4, 2.0)]


def free(P, path, node, low=False):
    """Mask of the plants that leave the walk, the four eyes and the open places alone."""
    ok = np.ones(len(P), bool)
    for p, q in LINKS:
        p, q = np.array(WALK[p]), np.array(WALK[q])
        t = np.clip(((P - p) @ (q - p)) / ((q - p) @ (q - p)), 0, 1)
        ok &= np.linalg.norm(P - p - t[:, None] * (q - p), axis=1) > path
    for k in "cd":
        ok &= np.linalg.norm(P - np.array(WALK[k]), axis=1) > node
    for x, y, r in OPEN:
        ok &= np.linalg.norm(P - np.array([x, y]), axis=1) > r * (0.72 if low else 1.0)
    return ok


def plant(name, col, pos, turn, size, idx, ok):
    scatter(name, col, pos[ok], turn[ok], size[ok], idx[ok])


taken = []
hero = np.array([[-2.9, 5.6], [6.9, 7.8], [5.2, -5.4], [-5.6, -4.6], [-4.4, 17.0], [8.8, 17.5], [-12.4, 9.0]])
taken += [(x, y, 4.0) for x, y in hero] + [(-1.15, 3.9, 1.2), (2.55, 6.4, 1.2), (-4.6, 1.2, 2.5), (-10.4, 14.6, 1.5)]
P = np.concatenate([hero, place(300, 7, 95, 4.0, taken, True, 0.62, 4.0, 3.4)])
near = P[np.argsort(np.hypot(P[:, 0] + 8.9, P[:, 1] - 16.4))[:1]]
log("root tree", near)
# Groups and gaps: thin the even spread by a slow noise, then set young, ribbed and dead trunks close to some of the rest.
r3 = np.random.default_rng(2024)
R = np.hypot(P[:, 0], P[:, 1])
P = P[(R < 15) | (np.hypot(P[:, 0] + 7.5, P[:, 1] - 13) < 9) | (fbm(P[:, :1] / 9, P[:, 1:] / 9, 3, seed=71)[:, 0] + r3.normal(0, 0.07, len(P)) > -0.06)]
n0 = len(P)
C = P[r3.choice(np.arange(7, n0), 85)] + (lambda a, d: np.stack([np.cos(a) * d, np.sin(a) * d], -1))(r3.uniform(0, 6.283, 85), r3.uniform(1.3, 3.4, 85))
C = C[(np.hypot(C[:, 0], C[:, 1]) > 10) & (np.hypot(C[:, 0] + 7.5, C[:, 1] - 13) > 6) & free(C, 4.0, 6.0)]
P = np.concatenate([P, C])
n = len(P)
WT = np.array([0.12, 0.11, 0.09, 0.11, 0.08, 0.06, 0.07, 0.08, 0.08, 0.05, 0.04, 0.04, 0.07])
idx = r3.choice(13, n, p=WT / WT.sum())
idx[n0:] = r3.choice([4, 5, 6, 7, 8, 9, 10, 11, 3], n - n0, p=[0.08, 0.09, 0.07, 0.16, 0.22, 0.18, 0.07, 0.05, 0.08])
idx[:7] = [0, 4, 2, 5, 1, 3, 12]
idx[np.argmin(np.hypot(P[:, 0] - near[0][0], P[:, 1] - near[0][1]))] = 1
tilt = np.where((np.arange(n) > 6) & (np.hypot(P[:, 0], P[:, 1]) > 11) & (r3.uniform(0, 1, n) < 0.11), r3.uniform(0.10, 0.30, n), 0.0)
rot0 = np.stack([r3.normal(0, 0.028, n) + tilt, r3.normal(0, 0.028, n), r3.uniform(0, 6.28, n)], -1)
size = r3.uniform(0.74, 1.12, n)
size[:7] = [1.0, 1.0, 0.95, 1.05, 0.95, 1.0, 1.0]
plant("trees", big, np.stack([P[:, 0], P[:, 1], h1(P[:, 0], P[:, 1]) - 0.05], -1), rot0, size, idx, free(P, 1.7, 3.2) | (np.arange(n) < 7))
n = 1250
r, a = r3.uniform(84, 235, n), r3.uniform(0, 6.283, n)
x, y = r * np.cos(a), r * np.sin(a)
ok = fbm(x[None] / 26, y[None] / 26, 3, seed=72)[0] + r3.normal(0, 0.10, n) > -0.03
x, y, a, n = x[ok], y[ok], a[ok], int(ok.sum())
scatter("belt", big, np.stack([x, y, h1(x, y) - 0.2], -1), np.stack([r3.normal(0, 0.05, n), r3.normal(0, 0.05, n), a * 7], -1), r3.uniform(0.6, 1.12, n), r3.choice(13, n, p=WT / WT.sum()))
n = 1400
r, a = r3.uniform(52, 190, n), r3.uniform(0, 6.283, n)
x, y = r * np.cos(a), r * np.sin(a)
scatter("under", mid, np.stack([x, y, h1(x, y) - 0.2], -1), np.stack([r3.normal(0, 0.05, n), r3.normal(0, 0.05, n), a * 5], -1), r3.uniform(0.8, 1.8, n), r3.choice(8, n, p=[0.08, 0.08, 0.14, 0.14, 0.10, 0.17, 0.12, 0.17]))
# Middle storey in clumps in front of the tall trunks.
C = np.repeat(np.stack([np.cos(q := np.arange(13) * 0.4833 + 0.2) * (d := r3.uniform(13, 27, 13)), np.sin(q) * d], -1), 3, 0) + r3.normal(0, 1.5, (39, 2))
C = C[free(C, 3.0, 5.5) & (np.hypot(C[:, 0] - 6.8, C[:, 1] - 17.0) > 4.5) & (np.hypot(C[:, 0] + 7.5, C[:, 1] - 13) > 5)]
n = len(C)
scatter("clumps", mid, np.stack([C[:, 0], C[:, 1], h1(C[:, 0], C[:, 1]) - 0.05], -1), np.stack([r3.normal(0, 0.07, n), r3.normal(0, 0.07, n), r3.uniform(0, 6.28, n)], -1), r3.uniform(0.75, 1.3, n), r3.choice([2, 3, 4, 5, 6, 7], n, p=[0.17, 0.13, 0.1, 0.23, 0.14, 0.23]))
P = place(330, 3.2, 58, 1.7, taken, True, 0.6, 2.6, 2.4)
n = len(P)
kinds = rng.choice(8, n, p=[0.08, 0.10, 0.15, 0.13, 0.11, 0.16, 0.14, 0.13])
close = np.min([np.hypot(P[:, 0] - x, P[:, 1] - y) for x, y in WALK.values()], 0) < 6.0
close |= np.hypot(P[:, 0] - 6.8, P[:, 1] - 17.0) < 4.5
kinds[close & (kinds > 4)] = 3  # wide fronds stay out of the faces and first views
plant("mids", mid, np.stack([P[:, 0], P[:, 1], h1(P[:, 0], P[:, 1])], -1),
        np.stack([rng.normal(0, 0.05, n), rng.normal(0, 0.05, n), rng.uniform(0, 6.28, n)], -1), rng.uniform(0.7, 1.15, n), kinds, free(P, 1.5, 3.0))
P = place(1150, 1.5, 34, 0.55, [(x, y, 0.8) for x, y, _ in taken], False, 0.62, 1.25, 1.9)
n = len(P)
plant("ferns", low, np.stack([P[:, 0], P[:, 1], h1(P[:, 0], P[:, 1])], -1),
        np.stack([rng.normal(0, 0.12, n), rng.normal(0, 0.12, n), rng.uniform(0, 6.28, n)], -1), rng.uniform(0.55, 1.2, n), rng.integers(0, 4, n), free(P, 1.0, 1.7, True))

scatter("hero_mid", mid, [[-1.15, 3.9, h1([-1.15], [3.9])[0]], [2.55, 6.4, h1([2.55], [6.4])[0]], [-4.6, 1.2, h1([-4.6], [1.2])[0]], [-10.4, 14.6, h1([-10.4], [14.6])[0]]],
        [[0.02, 0.03, 1.0], [0.0, 0.05, 2.0], [0.03, 0, 0.4], [0, 0.02, 3.0]], [0.62, 0.9, 1.0, 1.0], [3, 2, 5, 4])

# Fallen trunks: raw material of the future coal.
DRY = leaf_mat("dry", (0.085, 0.050, 0.022), (0.24, 0.155, 0.065), (0.05, 0.03, 0.015), 0.2)


def rotten(g):
    p = g.coord("Object")
    n = g.noise(g.vm("MULTIPLY", p, (2.5, 14, 14)), 2.0, 7, 0.7)
    return g.bsdf(g.mix(g.step(0.3, 0.75, n), (0.012, 0.009, 0.006), (0.105, 0.070, 0.040)), 0.92, g.bump(n, 0.9, 0.02))


ROTTEN = material("rotten", rotten)


def hollow_log(name, seed, L, r):
    """Fallen scale tree: a thick bark cylinder, torn unevenly at both ends, the soft inside rotted out; mud, litter and a thin wood core in it."""
    rg = np.random.default_rng(seed)
    B = Batch()
    m, nx = 144, 64
    a = np.linspace(0, 2 * np.pi, m + 1)

    def torn(high):
        e = 1.15 * (0.5 + 0.5 * np.cos(a - high)) ** 1.3
        for k in (2, 3, 5, 8, 13, 21):
            e = e + 0.42 / k ** 0.75 * np.sin(k * a + rg.uniform(0, 6.28))
        for c in rg.uniform(0, 6.28, 5):  # deep narrow splits between the splinters
            e = e + rg.uniform(0.4, 1.0) * np.exp(-(np.angle(np.exp(1j * (a - c))) / 0.07) ** 2)
        return r * (e - e.min())
    e0, e1 = -L / 2 + torn(np.pi / 2 + 0.55), L / 2 - torn(np.pi / 2 - 0.3)
    s = np.concatenate([np.linspace(0, 0.08, 14), np.linspace(0.1, 0.9, nx - 28), np.linspace(0.92, 1, 14)])[:, None]
    x = e0 + (e1 - e0) * s

    def shell(rr, x):
        q = rr * (1 - 0.18 * (x / L + 0.5)) * (1 + 0.03 * np.sin(x * 5) + 0.03 * np.sin(2 * a + 1) + 0.02 * np.sin(5 * a + x * 2))
        return np.stack([x, 0.12 * np.sin(x * 0.7) + q * np.cos(a), 0.05 * np.sin(x * 1.3) + q * np.sin(a)], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(nx - 1), np.arange(m), indexing="ij")
    f = np.stack([i * (m + 1) + j, i * (m + 1) + j + 1, (i + 1) * (m + 1) + j + 1, (i + 1) * (m + 1) + j], -1).reshape(-1, 4)
    outer, wall = shell(r, x), r * (0.80 + 0.05 * np.sin(4 * a + 2) + 0.03 * np.sin(11 * a))
    inner = shell(wall, x + 0.10 * r * np.sin(9 * a) * (s < 0.5) - 0.10 * r * np.sin(7 * a) * (s > 0.5))
    B.add(outer, f, np.stack([np.broadcast_to(a / (2 * np.pi) * 50, x.shape), x / 0.115], -1).reshape(-1, 2), mat=0)
    B.add(inner, f[:, ::-1], mat=1)
    j = np.arange(m)
    for o in (0, (nx - 1) * (m + 1)):
        rim = np.concatenate([outer[o:o + m + 1], inner[o:o + m + 1]])
        B.add(rim, np.stack([j, j + 1, j + m + 2, j + m + 1], -1), mat=1)
    for sg, e in ((-1, e0), (1, e1)):  # washed-in mud, litter, the thin wood core
        lo = -sg * e[int(m * 0.75)] - 0.12 * r
        u, w = np.meshgrid(np.linspace(0, 1, 30), np.linspace(-1, 1, 21), indexing="ij")
        X = sg * -(lo + u * 4.0 * r)
        Z = -0.52 * r + 0.95 * r * u ** 1.3 + 0.10 * r * fbm(u * 6 + seed, w * 3, 4, seed=5)
        V = np.stack([X, 0.12 * np.sin(X * 0.7) + w * 0.84 * r * np.sqrt(np.clip(1 - (Z / r) ** 2, 0.1, 1)), Z + 0.05 * np.sin(X * 1.3)], -1)
        p, q = np.meshgrid(np.arange(29), np.arange(20), indexing="ij")
        B.add(V.reshape(-1, 3), np.stack([p * 21 + q, p * 21 + q + 1, (p + 1) * 21 + q + 1, (p + 1) * 21 + q], -1).reshape(-1, 4), mat=1)
        k = 60
        o = V[rg.integers(0, 18, k), rg.integers(2, 19, k)] + [0, 0, 0.012]
        t = rg.uniform(0, 6.28, k)
        blades(B, o, np.stack([np.cos(t), np.sin(t), rg.normal(0.05, 0.12, k)], -1), rg.uniform(0.3, 0.9, k) * r, 0.013, 0.02, 2, mat=2, tone=rg.uniform(-0.9, 0.2, k))
        c = np.linspace(0, 1, 6)
        v, f2, uv = tube(np.stack([sg * -(lo + (0.35 + 4 * c) * r), 0.10 * r + 0.1 * r * c, -0.34 * r + 0.8 * r * c], -1), r * np.array([0.05, 0.12, 0.15, 0.16, 0.16, 0.16]), 11, (6, 3))
        B.add(v, f2, uv, mat=1)
    return B.build(name, [BARK, ROTTEN, DRY], link=False)


logs = collection("logs", [hollow_log("g0", 1, 11, 0.40), hollow_log("g1", 2, 6.3, 0.27)])
L = np.array([[3.4, 5.1, 0.24, 0.10, 0.03, 2.62, 0], [-9.9, 6.7, 0.36, 0.02, 0.02, 2.2, 1], [1.5, -8.6, 0.2, 0.06, 0.0, 0.15, 0], [-3.0, 21, 0.2, 0.0, 0.03, 1.2, 1], [11, 1.0, 0.2, 0, 0, 1.9, 1]])
scatter("fallen", logs, L[:, :3], L[:, 3:6], [1, 0.75, 1, 1, 1], L[:, 6].astype(int))

# Shed leaves on the mud and the water.
B = Batch()
n = 26000
r, a = 0.35 + 15 * rng.uniform(0, 1, n) ** 0.7, rng.uniform(0, 6.283, n)
x, y = r * np.cos(a), r * np.sin(a)
z = np.maximum(h1(x, y), 0.0) + 0.012
turn = np.random.default_rng(5).uniform(0, 6.283, n)
d = np.stack([np.cos(turn), np.sin(turn), rng.normal(0, 0.08, n)], -1)
blades(B, np.stack([x, y, z], -1), d, rng.uniform(0.10, 0.42, n), 0.012, 0.02, 2, mat=0, tone=rng.uniform(-1.2, -0.2, n))
B.build("litter", [DRY])
log("placed", len(taken))


# ─── ROOTS AT STANDPOINT b, CORDAITES AND SPHENOPHYLLUM AT c, BANK AND FALLEN CROWN AT d ───
r2 = np.random.default_rng(77)

B = Batch()
for (tx, ty), turns in ((near[0], (-1.0, -0.25, 0.75, 2.6)), ((-4.4, 17.0), (-2.3, -1.3, 0.4))):
    base = math.atan2(13 - ty, -7.5 - tx) if tx < -7 else 0.0
    for k in turns:
        for sg in (-1, 1):
            t = np.linspace(0, 1, 34)
            aa = base + k + sg * 0.5 * smooth(0.3, 0.8, t) + 0.12 * np.sin(t * 7 + k)
            L = r2.uniform(2.5, 3.4)
            x, y = tx + 0.35 * math.cos(base + k) + np.cumsum(np.cos(aa)) * L / 34, ty + 0.35 * math.sin(base + k) + np.cumsum(np.sin(aa)) * L / 34
            rad = 0.15 * (1 - t) ** 0.7 + 0.035
            z = h1(x, y) + rad * (0.55 - 1.7 * smooth(0.55, 1, t)) + 0.22 * np.exp(-t * 9)
            v, f, uv = tube(np.stack([x, y, z], -1), rad, 14, (6, 3))
            B.add(v, f, uv, mat=0)
B.build("hero_roots", [ROOT])


def straps(B, base, d, length, width, droop, segs=9, mat=1, tone=0.0):
    """Strap leaves with parallel edges and a blunt tip, folded a little along the middle (Cordaites)."""
    base, d = np.asarray(base, float), unit(d)
    n = len(base)
    t = np.linspace(0, 1, segs + 1)
    L, W, D = (np.broadcast_to(np.asarray(a, float), (n,))[:, None, None] for a in (length, width, droop))
    side = unit(np.cross(d, [0, 0, 1.0]) + r2.normal(0, 0.12, (n, 3)))
    mid = base[:, None] + d[:, None] * L * t[None, :, None] + np.array([0, 0, -1.0]) * L * D * (t ** 2)[None, :, None]
    prof = (0.35 + 0.65 * smooth(0, 0.35, t)) * np.sqrt(np.clip(1 - np.clip((t - 0.72) / 0.29, 0, 1) ** 2, 0.02, 1))
    w = side[:, None] * W * 0.5 * prof[None, :, None]
    up = np.array([0, 0, 1.0]) * W * 0.10 * prof[None, :, None]
    v = np.stack([mid - w + up, mid, mid + w + up], 2).reshape(-1, 3)
    m, s = 3 * (segs + 1), np.arange(segs) * 3
    q = np.concatenate([np.stack([s + k, s + k + 1, s + k + 4, s + k + 3], -1) for k in (0, 1)])
    B.add(v, (np.arange(n)[:, None, None] * m + q[None]).reshape(-1, 4), mat=mat, tone=np.repeat(np.broadcast_to(np.asarray(tone, float), (n,)), m))


def cordaites(name, seed, H, r0, boughs):
    """A small cordaite tree: slender branches, spirals of strap leaves 45 to 75 cm long at their ends."""
    rg = np.random.default_rng(seed)
    B = Batch()
    t = np.linspace(0, 1, 24)
    lean = rg.uniform(-0.5, 0.5, 2)
    path = np.stack([lean[0] * t ** 1.6, lean[1] * t ** 1.6, -0.4 + (H + 0.4) * t], -1)
    v, f, uv = tube(path, r0 * (1.25 - 0.85 * t) + 0.05 * np.exp(-t * 25), 18, (6, 2))
    B.add(v, f, uv, mat=0)
    ends = [(path[-6:], 60)]
    for i in range(boughs):
        k = 0.24 + 0.68 * (i + rg.uniform(0, 0.6)) / boughs
        o = np.array([np.interp(k, t, path[:, j]) for j in range(3)])
        a, L, s = i * 2.39996 + rg.uniform(-0.3, 0.3), H * 0.36 * (1.25 - 0.65 * k) * rg.uniform(0.8, 1.15), np.linspace(0, 1, 10)
        P = o + np.outer(L * (s - 0.18 * s ** 2), [math.cos(a), math.sin(a), 0]) + np.outer(L * (0.25 * s + 0.55 * s ** 2), [0, 0, 1.0])
        v, f, uv = tube(P, r0 * 0.34 * (1.15 - 0.75 * s) + 0.004, 9, (5, 2))
        B.add(v, f, uv, mat=0)
        ends.append((P[3:], 46))
        a2 = a + rg.choice([-1, 1]) * 0.75
        Q = P[4] + np.outer(L * 0.5 * s, [math.cos(a2), math.sin(a2), 0]) + np.outer(L * 0.5 * (0.35 * s + 0.4 * s ** 2), [0, 0, 1.0])
        v, f, uv = tube(Q, r0 * 0.22 * (1.15 - 0.75 * s) + 0.004, 8, (4, 2))
        B.add(v, f, uv, mat=0)
        ends.append((Q[3:], 34))
    for P, n in ends:
        w = np.linspace(0.05, 1, n)
        g = np.linspace(0, 1, len(P))
        base = np.stack([np.interp(w, g, P[:, j]) for j in range(3)], -1)
        ax = unit(P[-1] - P[0])
        d = spiral_dirs(n, ax, rg, 1.0)
        d = unit(d + ax * (w[:, None] * 1.1 - 0.3) + [0, 0, 0.10])
        straps(B, base, d, rg.uniform(0.45, 0.76, n), rg.uniform(0.052, 0.072, n), rg.uniform(0.25, 0.75, n), tone=w * 0.6 - 0.35 + rg.normal(0, 0.16, n))
    return B.build(name, [ROOT, STRAP], link=False)


def strap_leaf(g):
    tone = g.attr("tone") + (g.noise(g.pos(), 1.2, 3) - 0.5) * 0.5
    c = g.mix(g.step(-0.5, 0.5, tone), (0.030, 0.060, 0.020), (0.120, 0.185, 0.050))
    c = g.mix(g.step(0.60, 0.72, g.noise(g.pos(), 5, 5, 0.7)) * 0.5, c, (0.19, 0.14, 0.06))
    tr = g.node("ShaderNodeBsdfTranslucent")
    g.put(tr.inputs[0], g.vm("MULTIPLY", c, (1.25, 1.35, 0.75)))
    return g.mix_shader(0.36, g.bsdf(c, 0.38, Specular_IOR_Level=0.45), tr.outputs[0])


STRAP = material("strap", strap_leaf)
cord = collection("cord", [cordaites("k0", 41, 4.4, 0.085, 9), cordaites("k1", 42, 3.0, 0.06, 7)])
C = np.array([[-10.45, 4.35], [-13.6, 5.4], [-12.6, 1.6], [-8.9, 0.2], [-15.5, 8.6]])
scatter("cordaites", cord, np.stack([C[:, 0], C[:, 1], h1(C[:, 0], C[:, 1]) - 0.03], -1), [[0, 0, 0.3], [0.05, 0, 2.0], [0, 0.04, 4.1], [0.03, 0, 1.0], [0, 0, 5.0]], [1.0, 1.0, 0.85, 1.0, 1.1], [0, 1, 0, 1, 0])


def spheno(name, seed, L):
    """Sphenophyllum cuneifolium: a thin jointed shoot, six or more wedge leaves in a ring at each joint."""
    rg = np.random.default_rng(seed)
    B = Batch()
    s = np.linspace(0, 1, 16)

    def shoot(o, a, L, rise):
        aa = a + 0.5 * np.sin(s * 3 + rg.uniform(0, 6))
        P = o + np.stack([np.cumsum(np.cos(aa)) * L / 16, np.cumsum(np.sin(aa)) * L / 16, rise * np.sin(np.pi * s * 0.62)], -1)
        v, f, uv = tube(P, 0.0026 * (1.2 - 0.6 * s), 5, cap=False)
        B.add(v, f, uv, mat=0, tone=-0.3)
        for w in np.arange(0.035, L, 0.030):
            c = np.array([np.interp(w / L, s, P[:, j]) for j in range(3)])
            ax = unit(np.array([np.interp(min(1, w / L + 0.05), s, P[:, j]) for j in range(3)]) - c)
            n = rg.choice([6, 6, 9])
            u = unit(np.cross(ax, [0.1, 0.2, 1.0])); q = np.cross(ax, u)
            b = rg.uniform(0, 6.28) + np.arange(n) * 6.283 / n
            d = unit(np.cos(b)[:, None] * u + np.sin(b)[:, None] * q + ax * 0.45)
            sd = unit(np.cross(d, ax))
            l = 0.020 * rg.uniform(0.85, 1.15) * (1 - 0.5 * (w / L) ** 4)
            vv = np.stack([c + d * 0.001 - sd * 0.0008, c + d * 0.001 + sd * 0.0008, c + d * l + sd * l * 0.27, c + d * l - sd * l * 0.27], 1).reshape(-1, 3)
            B.add(vv, np.arange(n * 4).reshape(-1, 4), mat=0, tone=np.repeat(rg.normal(0.1 + 0.3 * w / L, 0.12, n), 4))
        return P
    P = shoot(np.zeros(3), 0.0, L, 0.10)
    for k in (4, 8, 11):
        shoot(P[k], rg.choice([-1, 1]) * rg.uniform(0.5, 1.0), L * rg.uniform(0.35, 0.6), 0.09)
    return B.build(name, [SPHEN], link=False)


SPHEN = leaf_mat("sphen", (0.045, 0.095, 0.020), (0.16, 0.27, 0.055))
sph = collection("sph", [spheno(f"q{i}", 60 + i, L) for i, L in enumerate([0.75, 0.6, 0.9, 0.5])])
n = 430
ld = np.array([math.cos(2.2), math.sin(2.2)])
q, o = r2.uniform(-1.45, 1.9, n), r2.normal(0.12, 0.42, n)
P = np.array([-9.9, 6.7]) + q[:, None] * ld + o[:, None] * np.array([ld[1], -ld[0]])
ok = np.hypot(P[:, 0] + 7, P[:, 1] - 5.6) > 1.35
P, o, n = P[ok], o[ok], int(ok.sum())
over = 0.36 + np.sqrt(np.clip(0.205 ** 2 - o ** 2, 0, 1))  # height of the log under the shoot
g0 = h1(P[:, 0], P[:, 1])
z = np.where(np.abs(o) < 0.2, np.maximum(over, g0), g0 + 0.16 * np.exp(-((np.abs(o) - 0.2) / 0.12) ** 2)) + 0.012
scatter("spheno", sph, np.stack([P[:, 0], P[:, 1], z], -1), np.stack([r2.normal(0, 0.12, n), r2.normal(0, 0.10, n), r2.uniform(0, 6.283, n)], -1), r2.uniform(0.75, 1.15, n), r2.integers(0, 4, n))

# Ferns in front of the broken end of the log.
E = np.array([[-9.10, 4.30], [-8.60, 4.05], [-9.55, 4.75]])
scatter("log_ferns", low, np.stack([E[:, 0], E[:, 1], h1(E[:, 0], E[:, 1]) - 0.02], -1), [[0.05, 0, 1.0], [0, 0.08, 3.1], [0, 0, 5.0]], [0.62, 0.42, 0.7], [1, 3, 0])


def bank_mat(g):
    p = g.pos()
    z = g.xyz(p)[2] + (g.noise(p, 0.7, 4) - 0.5) * 0.22 + (g.noise(p, 5, 5, 0.6) - 0.5) * 0.035
    n, f = g.noise(p, 3.5, 8, 0.65), g.noise(p, 26, 6, 0.7)
    lam = g.noise(g.vm("MULTIPLY", p, (0.8, 0.8, 34)), 1.0, 5, 0.6)
    clay = g.mix(n, (0.038, 0.037, 0.033), (0.098, 0.090, 0.074))
    peat = g.mix(g.step(0.35, 0.75, g.noise(g.vm("MULTIPLY", p, (4, 4, 26)), 1.0, 7, 0.7)), (0.006, 0.005, 0.004), (0.040, 0.026, 0.016))
    leafy = g.mix(g.step(0.35, 0.65, lam), (0.040, 0.034, 0.028), (0.165, 0.140, 0.105))
    sand = g.mix(g.step(0.3, 0.7, lam), (0.20, 0.150, 0.092), (0.37, 0.295, 0.19))
    soil = g.mix(n, (0.026, 0.019, 0.011), (0.085, 0.062, 0.034))
    side = g.vm("MULTIPLY", p, (1, 1, 0))  # every bed swells and thins along the bank
    d1, d2, d3 = ((g.noise(g.vm("ADD", side, (k, 0, 0)), 0.95, 3) - 0.5) * a for k, a in ((3, 0.20), (17, 0.26), (31, 0.34)))
    c = g.mix(g.step(0.255, 0.280, z + d1), clay, peat)
    c = g.mix(g.step(0.665, 0.685, z + d2), c, leafy)
    c = g.mix(g.step(0.815, 0.840, z + d2 * 0.6 + d3), c, sand)
    deep = g.attr("deep") + (g.noise(p, 2.6, 6, 0.65) - 0.5) * 0.16
    c = g.mix(g.step(0.125, 0.095, deep), c, soil)
    c = g.mix(g.step(0.40, 0.70, g.noise(g.vm("MULTIPLY", p, (2.2, 2.2, 0.7)), 1.0, 6, 0.65)) * 0.55, c, (0.05, 0.04, 0.028))  # mud washed down
    wet = g.step(0.22, 0.03, g.xyz(p)[2])
    c = g.mix(wet * 0.6, c, (0.02, 0.018, 0.014))
    return g.bsdf(c, 0.9 - wet * 0.5, g.bump(lam * 0.5 + f * 0.5 + n * 0.4, 0.8, 0.02), Specular_IOR_Level=0.25)


nu, nf, nt = 520, 130, 30
U0, U1 = -5.0, 8.2
u = np.linspace(U0, U1, nu)[:, None]


def bank_xy(U, S):
    sw = S + 0.22 * np.sin(U * 1.25) + 0.05 * U ** 2
    return BANK[0] + U * BT[0] - sw * BN[0], BANK[1] + U * BT[1] - sw * BN[1]


# The upper edge follows the forest floor behind it, with bites and hanging sods.
body = np.clip((height(*bank_xy(u, 0 * u + 0.85)) - 0.35) / 0.6, 0, 1)
top = height(*bank_xy(u, 0 * u + 0.85)) + 0.02 + body * (0.20 * fbm(u * 1.0, u * 0 + 3, 4, seed=56) + 0.09 * fbm(u * 4.5, u * 0 + 8, 3, seed=59))
bite = body * (0.42 * np.exp(-((u - 2.05) / 0.42) ** 2) + 0.30 * np.exp(-((u + 1.75) / 0.35) ** 2) + 0.36 * np.exp(-((u - 4.3) / 0.6) ** 2))
top = top - 0.55 * bite
k = np.linspace(0, 1, nf)[None]
z = -0.55 + (top + 0.55) * k
s = 0.16 * z + 0.10 * np.exp(-((z - 0.48) / 0.13) ** 2) - 0.07 * np.exp(-((z - 1.0) / 0.12) ** 2) - 0.05 * np.exp(-((z - 0.70) / 0.05) ** 2) - 0.30 * smooth(0.28, -0.2, z)
s = s + bite * smooth(0.15, 0.9, z) - 0.09 * body * np.exp(-((top - z) / 0.10) ** 2)
s = s + 0.55 * fbm(u * 0.75 + 0 * k, z * 0.35, 4, seed=51) - 0.28 * smooth(0.30, -0.1, z) * (0.5 + fbm(u * 1.9 + 0 * k, z * 1.2, 4, seed=58) * 1.6) + 0.075 * fbm(u * 4 + 0 * k, z * 5, 5, 0.6, seed=52) + 0.018 * fbm(u * 5 + 0 * k, z * 45, 3, seed=53)
kb = np.linspace(0, 1, nt + 1)[None, 1:]
sb = s[:, -1:] + kb * 1.15
S = np.concatenate([s, sb], 1)
U = np.broadcast_to(u, S.shape)
X, Y = bank_xy(U, S)
zb = top + (height(X[:, nf:], Y[:, nf:]) - 0.05 - top) * smooth(0.0, 0.85, kb) + 0.05 * np.sin(kb * np.pi) + 0.02 * fbm(X[:, nf:] * 6, Y[:, nf:] * 6, 4, seed=55)
Z = np.concatenate([z, zb], 1)
i, j = np.meshgrid(np.arange(nu - 1), np.arange(nf + nt - 1), indexing="ij")
m = nf + nt
mesh_object("bank", np.stack([X, Y, Z], -1).reshape(-1, 3), np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1], -1).reshape(-1, 4), material("bank", bank_mat), attrs={"deep": np.concatenate([top - z, 0 * zb], 1)})


def on_bank(uu, zz):
    a = int(np.clip((uu - U0) / (U1 - U0) * (nu - 1), 0, nu - 1))
    b = int(np.argmin(np.abs(Z[a, :nf] - zz)))
    return np.array([X[a, b], Y[a, b], Z[a, b]])


B = Batch()
out = np.array([BN[0], BN[1], 0])
for k in range(230):  # roots going down from the peat into the clay, and hanging from the edge under the plants
    edge = k % 3 > 0
    uu = r2.uniform(-3.2, 5.6) if k % 2 else r2.choice([-2.6, -1.1, 0.3, 1.3, 3.0, 4.9]) + r2.normal(0, 0.22)
    lip = float(np.interp(uu, u[:, 0], top[:, 0]))
    p = on_bank(uu, lip - r2.uniform(0.03, 0.12) if edge else 0.30)
    t = np.linspace(0, 1, 10)[:, None]
    L = min(0.8 * lip, r2.uniform(0.18, 0.80) if edge else r2.uniform(0.10, 0.32))
    P = p + out * (0.10 * np.sin(t * 2.6) + 0.02 * np.sin(t * 9 + k) - 0.012 * (0 if edge else 1)) + np.array([BT[0], BT[1], 0]) * (r2.normal(0, 0.13) * t + 0.025 * np.sin(t * 8 + k)) + np.array([0, 0, -L]) * t
    v, f, uv = tube(P, (r2.uniform(0.005, 0.017) if edge else r2.uniform(0.004, 0.010)) * (1.1 - 0.95 * t[:, 0]), 6, (4, 4))
    B.add(v, f, uv, mat=0)
for _ in range(26):  # wood pressed flat in the peat
    p = on_bank(r2.uniform(-2.7, 4.6), r2.uniform(0.34, 0.60))
    d = unit(out * r2.uniform(0.2, 1.0) + np.array([BT[0], BT[1], 0]) * r2.uniform(-1, 1) + [0, 0, r2.normal(0, 0.05)])
    L, rr = r2.uniform(0.25, 0.6), r2.uniform(0.018, 0.05)
    v, f, uv = tube(np.stack([p - d * L * 0.6, p, p + d * L * 0.28]), [rr, rr, rr * 0.9], 14, (12, 12))
    v[:, 2] = p[2] + (v[:, 2] - p[2]) * 0.5
    B.add(v, f, uv, mat=1)
B.build("bank_bits", [ROOT, material("coalwood", lambda g: g.bsdf(g.mix(g.noise(g.vm("MULTIPLY", g.pos(), (3, 3, 20)), 2, 6), (0.012, 0.009, 0.007), (0.075, 0.050, 0.032)), 0.7))])
# Slumped lumps of soil and peat at the foot of the bank, below the bites.
B = Batch()
th, ph = np.meshgrid(np.linspace(0, np.pi, 34), np.linspace(0, 2 * np.pi, 60), indexing="ij")
ball0 = np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)], -1)
i, j = np.meshgrid(np.arange(33), np.arange(59), indexing="ij")
fq = np.stack([i * 60 + j, i * 60 + j + 1, (i + 1) * 60 + j + 1, (i + 1) * 60 + j], -1).reshape(-1, 4)
for k, (uu, ss, rr) in enumerate([(2.0, -0.62, 0.36), (2.45, -0.85, 0.19), (1.55, -0.70, 0.22), (-1.7, -0.60, 0.30), (-2.15, -0.75, 0.17), (4.2, -0.55, 0.34), (4.75, -0.80, 0.18), (0.5, -0.72, 0.13), (3.2, -0.70, 0.15), (-1.2, -0.9, 0.12)]):
    n1 = fbm(ball0[..., 0] * 1.4 + k * 7, ball0[..., 1] * 1.4 + ball0[..., 2] * 1.1, 5, 0.6, seed=61) + 0.6 * fbm(ball0[..., 2] * 2.2 + k * 3, ball0[..., 0] * 2.0 - ball0[..., 1], 4, seed=62)
    x, y = bank_xy(uu, ss)
    n1 = 0.36 * n1 + 0.22 * fbm(ball0[..., 0] * 4.5 + k, ball0[..., 1] * 4.5 + ball0[..., 2] * 3.7, 4, 0.65, seed=63)
    v = ball0 * (1 + n1)[..., None] * rr * np.array([1.45, 1.05, 0.40])
    v = v @ (rot(np.array([0, 0, 1.0]), r2.uniform(0, 6.28)) @ rot(np.array([1.0, 0, 0]), r2.normal(0, 0.35))).T
    B.add((v + [x, y, 0.01 + 0.05 * rr]).reshape(-1, 3), fq, mat=0)
B.build("slump", [material("slump", lambda g: g.bsdf(g.mix(g.step(0.32, 0.70, g.noise(g.pos(), 5.0, 8, 0.7)), (0.008, 0.006, 0.005), (0.048, 0.034, 0.021)), 0.9, g.bump(g.noise(g.pos(), 13, 8, 0.75), 1.0, 0.07)))])
n = 128
uu, ss = r2.uniform(-3.8, 7.2, n), np.where(np.arange(n) < 58, r2.uniform(0.55, 2.4, n), r2.uniform(2.4, 7.0, n))
sw = ss + 0.22 * np.sin(uu * 1.25) + 0.05 * uu ** 2
x, y = BANK[0] + uu * BT[0] - sw * BN[0], BANK[1] + uu * BT[1] - sw * BN[1]
x[-14:], y[-14:] = 2.9 + r2.normal(0, 0.8, 14), 7.0 + r2.normal(0, 0.65, 14)
ok = (np.hypot(x, y) > 5.8) & (np.hypot(x - 2.55, y - 6.4) > 0.35)
x, y, n = x[ok], y[ok], int(ok.sum())
scatter("bank_ferns", low, np.stack([x, y, h1(x, y) - 0.02], -1), np.stack([r2.normal(0, 0.1, n), r2.normal(0, 0.1, n), r2.uniform(0, 6.28, n)], -1), r2.uniform(0.45, 0.85, n), r2.integers(0, 4, n))


def cone(B, p, d, L, R):
    """A scale-tree cone: overlapping pointed scales in spirals around a spindle."""
    n = 230
    t = (np.arange(n) + 0.5) / n
    prof = R * np.clip(np.sin(np.pi * np.clip(0.10 + 0.86 * t, 0, 1)), 0, 1) ** 0.45
    a = np.arange(n) * 2.39996
    d = unit(d)
    e = unit(np.cross(d, [0.3, 0.1, 1.0])); h = np.cross(d, e)
    rad = np.cos(a)[:, None] * e + np.sin(a)[:, None] * h
    base = p + d * (t * L)[:, None] + rad * (prof * 0.72)[:, None]
    kites(B, base, unit(d * 1.0 + rad * 0.42), unit(np.cross(d, rad)), L * 0.17, R * 0.62, mat=2, tone=r2.normal(0.0, 0.28, n))
    v, f, uv = tube(p + np.outer(np.linspace(0, 1, 12), d) * L, np.maximum(0.004, 0.80 * R * np.clip(np.sin(np.pi * np.clip(0.10 + 0.86 * np.linspace(0, 1, 12), 0, 1)), 0, 1) ** 0.45), 12, (6, 20))
    B.add(v, f, uv, mat=2, tone=-0.6)


# The top of a scale tree, broken off and lying at the water's edge.
B = Batch()
CROWN, tips = np.array([6.65, 15.55, 0.42]), []


def bough(p, d, L, r, depth, sg0=1):
    q = p + d * L
    mid = (p + q) / 2 + r2.normal(0, 0.03 * L, 3)
    v, f, uv = tube([p, mid, q], [r, r * 0.88, r * 0.76], 16 if depth > 1 else 9, (26, 9), cap=False)
    B.add(v, f, uv, mat=0)
    if depth <= 2:
        leafy_axis(B, p, q, r2, 120 if depth else 170, 0.30, 0.013, 1.0, 0.30, -0.1 * depth)
    if depth == 0:
        leafy_axis(B, q, q + d * 0.25, r2, 330, 0.30, 0.013, 0.7, 0.25, 0.15)
        tips.append((q, d))
        return
    a = r2.uniform(0.30, 0.46)
    ax = np.array([r2.normal(0, 0.45), r2.normal(0, 0.45), 1.0])
    for sg, k in ((1, r2.uniform(0.9, 1.05)), (-1, r2.uniform(0.8, 1.0))):
        nd = rot(unit(ax), sg * a) @ d
        nd[2] = nd[2] * 0.6 + (0.10 if (q[2] < 0.35) else -0.10)
        bough(q, unit(nd), L * 0.80 * k, r * 0.74, depth - 1)


d0 = unit(np.array([-1.0, -0.22, 0.03]))
bough(CROWN, d0, 0.95, 0.19, 4)
x = np.linspace(-0.85, 6.5, 40)
v, f, uv = tube(CROWN - np.outer(x, d0) + np.outer(0.05 * np.sin(x), [0, 0, 1.0]), np.where(x < 0, 0.194 + 0.045 * x, 0.194 + 0.012 * x), 40, (60, 1 / 0.115))
B.add(v, f, uv, mat=0)
eye_d = np.array([1.6, 13.6, 2.1])
order = sorted(range(len(tips)), key=lambda q: np.linalg.norm(tips[q][0] - eye_d))
for q in order[:12]:
    p, d = tips[q]
    cd = unit(d * 0.45 + np.array([-0.15, -0.2, 0.85]) + r2.normal(0, 0.16, 3))
    cone(B, p - d * 0.05 + [0, 0, 0.05], cd, r2.uniform(0.19, 0.27), r2.uniform(0.026, 0.032))
# Fruiting twigs that stand clear of the leaves, on the open side of the crown, against the dark water.
turnd = [math.atan2(q[0] - eye_d[0], q[1] - eye_d[1]) for q, _ in tips]
free_cones = []
for q in sorted(range(len(tips)), key=lambda q: -turnd[q]):
    p = tips[q][0]
    if np.linalg.norm(p[:2] - eye_d[:2]) > 3.9 or any(np.linalg.norm(p[:2] - o[:2]) < 0.20 for o, _ in free_cones):
        continue
    k = len(free_cones)
    e = p + np.array([0.02, -0.34 + 0.07 * k, 0.40 + 0.07 * (k % 2)])
    m = (p + e) / 2 + [0, -0.07, -0.03]
    v, f, uv = tube([p, m, e], [0.017, 0.015, 0.012], 9, (12, 9), cap=False)
    B.add(v, f, uv, mat=0)
    leafy_axis(B, p, m, r2, 170, 0.20, 0.011, 1.0, 0.3, 0.0)
    cone(B, e, unit(e - m + [0, -0.05, 0.10]), 0.268 - 0.012 * k, 0.034)
    free_cones.append((p, e))
    if k == 4:
        break
log("free cones", [np.round(e + [0, 0, 0.12], 2).tolist() for _, e in free_cones])
log("cones", [tuple(np.round(tips[q][0] + tips[q][1] * 0.0 + [0, 0, 0.16], 2)) for q in order[:4]])
CONE = leaf_mat("cone", (0.17, 0.105, 0.045), (0.46, 0.33, 0.165), (0.07, 0.045, 0.022), 0.1)
B.build("crown", [BARK, LEAF, CONE])

# More shed leaves around c and d.
B = Batch()
n = 7000
r, a = 0.4 + 5.5 * r2.uniform(0, 1, n) ** 0.7, r2.uniform(0, 6.283, n)
w = np.where(np.arange(n) % 2, 0, 1)
x, y = np.where(w, -7.0, 1.6) + r * np.cos(a), np.where(w, 5.6, 13.6) + r * np.sin(a)
_, sb = bank_uv(x, y)
ok = (sb < -0.6) | (w > 0)
x, y, a, n = x[ok], y[ok], r2.uniform(0, 6.283, ok.sum()), int(ok.sum())
blades(B, np.stack([x, y, np.maximum(h1(x, y), 0.0) + 0.012], -1), np.stack([np.cos(a), np.sin(a), r2.normal(0, 0.08, n)], -1), r2.uniform(0.10, 0.42, n), 0.012, 0.02, 2, mat=0, tone=r2.uniform(-1.2, -0.2, n))
B.build("litter2", [bpy.data.materials["dry"]])
log("extension")


if arg("vol", 0):
    # Real light shafts: thin mist inside a box around the visitor.
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 14))
    dom = bpy.context.object
    dom.scale = (150, 150, 34)
    m = bpy.data.materials.new("vol")
    m.use_nodes = True
    g = Graph(m.node_tree)
    vs = g.node("ShaderNodeVolumeScatter")
    g.put(vs.inputs["Color"], (1.0, 0.95, 0.82))
    vs.inputs["Density"].default_value = 0.011
    vs.inputs["Anisotropy"].default_value = 0.72
    o = g.node("ShaderNodeOutputMaterial")
    g.t.links.new(vs.outputs[0], o.inputs["Volume"])
    dom.data.materials.append(m)

HAZE["color"] = (0.62, 0.68, 0.60)
sky_world(SUN_AZ, SUN_EL, strength=0.15, clouds=0.5, cloud_scale=0.5, seed=1.2, cloud_col=(1.25, 1.18, 1.0), shade_col=(0.62, 0.66, 0.64), dust=4.0, horizon_haze=0.95)
add_sun(SUN_AZ, SUN_EL, 6.2, (1, 0.90, 0.70), 1.0)

eye = 1.65
NODES = {k: (x, y, float(h1([x], [y])[0]) + eye, 0) for k, (x, y) in WALK.items()}
log({k: tuple(round(v, 2) for v in n) for k, n in NODES.items()})
render(NODES, "carboniferous", volume=bool(arg("vol", 0)), exposure=arg("ev", 0.35), look="AgX - Medium High Contrast", bounces=6)
