# Late Jurassic: a seasonally dry river plain (Morrison Formation), about 150 million years ago.
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa

reset()
SUN_AZ, SUN_EL = 232, 38
SD = sun_dir(SUN_AZ, SUN_EL)
HAZE.update(color=(0.60, 0.70, 0.82), density=0.0015, sun=SD, glow=(1.1, 0.95, 0.72), strength=0.80)
from plants import *  # noqa
from creatures import *  # noqa

rng = np.random.default_rng(5)
WATER = -0.85
NODE_XY = {"a": (0.0, 0.0), "b": (15.0, 19.0), "c": (6.5, 9.5), "d": (-8.8, -2.6)}
WALKS = ("ac", "cb", "ad")
PAN = (4.35, 11.95, 2.3)    # a dried-out puddle with thick mud cracks, close to c
BONES = (9.3, 10.0, 2.3)    # river sand with weathered bones, on the other side of c
LOG = (19.8, 17.2)          # a trunk that a flood left behind, close to b
STEGO, ALLO_AT = (-11.0, 5.5), (-2.5, 13.8)


def river(x, y):
    return y - 33 - 9 * np.sin(x / 40 + 0.4) - 3 * np.sin(x / 15)


TRAIL = (-8.8 + 1.6 * math.sin(math.radians(30)), -2.6 - 1.6 * math.cos(math.radians(30)), math.radians(30))


def tracks():
    """Two crossing trackways: a three-toed hunter and a sauropod."""
    out = []
    p, h = np.array(TRAIL[:2]), TRAIL[2]
    for i in range(8):
        sd = 1 if i % 2 else -1
        side = np.array([-math.sin(h), math.cos(h)])
        out.append(("t", *(p + side * sd * 0.17), h + math.pi + sd * 0.08))  # it walked away from the visitor, to where it stands now
        p = p + np.array([math.cos(h), math.sin(h)]) * 1.45
        h += 0.012
    p, h = np.array(TRAIL[:2]), TRAIL[2]
    for i in range(1, 7):  # the same trail further back, past standpoint d
        p = p - np.array([math.cos(h), math.sin(h)]) * 1.45
        h += 0.03
        sd = -1 if i % 2 else 1
        out.append(("t", *(p + np.array([-math.sin(h), math.cos(h)]) * -sd * 0.17), h + math.pi - sd * 0.08))
    p, h = np.array([4.2, -7.5]), math.radians(97)
    for i in range(12):
        sd = 1 if i % 2 else -1
        side = np.array([-math.sin(h), math.cos(h)])
        out.append(("s", *(p + side * sd * 0.30), h))
        out.append(("m", *(p + side * sd * 0.33 + np.array([math.cos(h), math.sin(h)]) * 0.56), h))
        p = p + np.array([math.cos(h), math.sin(h)]) * 1.30
        h += 0.02
    return out


TRACKS = tracks()
HUNT = (TRAIL[0], TRAIL[1], TRAIL[2] + 0.035)  # line of the three-toed prints: a damp strip, so the prints stay sharp


def press(x, y, kinds="tsm"):
    """Depth of the footprints, with a rim of squeezed-up mud."""
    z = np.zeros_like(x)
    for kind, px, py, h in TRACKS:
        if kind not in kinds:
            continue
        dx, dy = x - px, y - py
        m = (np.abs(dx) < 1.2) & (np.abs(dy) < 1.2)
        if not m.any():
            continue
        a = dx[m] * math.cos(h) + dy[m] * math.sin(h)
        b = -dx[m] * math.sin(h) + dy[m] * math.cos(h)
        if kind == "t":
            a, b = a / 0.8, b / 0.8  # 50 cm from heel to claw
            # Three tapering toes with pads and a claw mark; together they make a narrow V-shaped heel.
            d = np.hypot((a + 0.13) / 0.075, b / 0.062)
            for yaw, L in ((-0.47, 0.44), (0.0, 0.58), (0.47, 0.44)):
                ta, tb = (a + 0.15) * math.cos(yaw) + b * math.sin(yaw), -(a + 0.15) * math.sin(yaw) + b * math.cos(yaw)
                t = ta / L
                w = 0.060 * (1 - 0.34 * np.clip(t, 0, 1)) * (1 + 0.13 * np.sin(t * 17.5 - 0.6)) * (0.16 + 0.84 * smooth(1.0, 0.80, t))
                d = np.minimum(d, np.where((t > 0) & (t < 1), np.abs(tb) / w, 9.0))
            deep = 0.056
        else:
            rr = 0.28 if kind == "s" else 0.165
            d = np.hypot(a / (rr * 1.15), b / (rr * (0.88 if kind == "s" else 1.1)))
            if kind == "m":  # the hand leaves a horseshoe, open at the back
                d = d + 1.1 * np.exp(-((a + 0.13) / 0.085) ** 2 - (b / 0.075) ** 2)
            deep = 0.105 if kind == "s" else 0.070
        lo, hi = (0.45, 1.15) if kind == "t" else (0.72, 1.06)
        z[m] += -deep * (1 - smooth(lo, hi, d)) + deep * 0.30 * np.exp(-((d - 1.25) / 0.17) ** 2)
    return z


def cells(x, y, size, seed):
    """Distance to the nearest edge of a random polygon net, and a random number per polygon."""
    rnd = np.random.default_rng(seed).uniform(0.12, 0.88, (64, 64, 3))
    u, v = x / size, y / size
    iu, iv = np.floor(u).astype(int), np.floor(v).astype(int)
    best = np.full(u.shape, 9.0); bx, by, bid = np.zeros_like(u), np.zeros_like(u), np.zeros_like(u)
    pts = []
    for i in range(-2, 3):
        for j in range(-2, 3):
            c = rnd[(iu + i) % 64, (iv + j) % 64]
            px, py = iu + i + c[..., 0], iv + j + c[..., 1]
            pts.append((px, py))
            d = np.hypot(px - u, py - v)
            m = d < best
            best = np.where(m, d, best); bx, by, bid = np.where(m, px, bx), np.where(m, py, by), np.where(m, c[..., 2], bid)
    e = np.full(u.shape, 9.0)
    for px, py in pts:
        L = np.hypot(px - bx, py - by)
        k = ((px + bx) / 2 - u) * (px - bx) + ((py + by) / 2 - v) * (py - by)
        e = np.where(L > 1e-6, np.minimum(e, k / np.maximum(L, 1e-6)), e)
    return e * size, bid


# ── The open woodland is planned before the ground, because needles and twigs colour the soil under it. ──
KIND_H = np.array([7.0, 12.0, 19.0, 26.0, 30.0, 20.0, 15.0, 14.0, 9.0])  # heights of the tree models, see "trees"
KIND_W = np.array([1.6, 2.2, 2.6, 5.0, 5.5, 6.0, 5.0, 0.8, 0.6])          # half width of the crowns
# Open views: standpoint, yaw from, yaw to, steepest angle (as a slope) a treetop may reach there. The animals stand out against sky and haze.
VIEWS = [("a", -78, -52, .11), ("a", -26, 44, .078), ("c", -80, -46, .095), ("c", -26, 56, .13), ("d", -44, 2, .14), ("d", 10, 50, .07), ("b", -80, 60, .20)]
SUNNY = [STEGO, (STEGO[0] - 3, STEGO[1] - 2), (STEGO[0] + 3, STEGO[1] + 2), ALLO_AT, (ALLO_AT[0] - 3, ALLO_AT[1]), (6, 27), (12, 28), (18, 29), BONES[:2], PAN[:2], TRAIL[:2], (TRAIL[0] + 1.3, TRAIL[1] + .8), (TRAIL[0] - 1.6, TRAIL[1] - 1)]


def low(x, y, H, W=0.0):
    """True where a plant of height H leaves the animals their free background."""
    ok = np.ones(len(x), bool)
    for node, y0, y1, slope in VIEWS:
        dx, dy = x - NODE_XY[node][0], y - NODE_XY[node][1]
        yaw, r = np.degrees(np.arctan2(dx, dy)), np.hypot(dx, dy)
        pad = np.degrees(np.arctan2(W, r))
        ok &= ~((yaw > y0 - pad) & (yaw < y1 + pad) & (H > 1.65 + slope * r))
    return ok


def in_sun(x, y, H, W):
    ok = np.ones(len(x), bool)
    sx, sy = math.sin(math.radians(SUN_AZ)), math.cos(math.radians(SUN_AZ))
    for px, py in SUNNY:
        dx, dy = x - px, y - py
        along, across = dx * sx + dy * sy, np.abs(dx * sy - dy * sx)
        ok &= ~((along > 0) & (along < H / math.tan(math.radians(SUN_EL)) + 1) & (across < W + 0.8))
    return ok


def woodland():
    """Groups and gaps on the plain, a closer gallery along the river, more forest towards the horizon."""
    rng = np.random.default_rng(23)
    P = []
    for _ in range(150):
        r, a = math.sqrt(rng.uniform(20 ** 2, 165 ** 2)), rng.uniform(0, 6.283)
        n, w = rng.integers(3, 12), rng.uniform(3.5, 9)
        old = rng.uniform(0, 1) < 0.6  # grown stand or young thicket
        p = [.12, .13, .18, .22, .13, .10, .06, .04, .02] if old else [.40, .27, .13, .03, .02, .04, .06, .03, .02]
        P += [(r * math.cos(a) + rng.normal(0, w), r * math.sin(a) + rng.normal(0, w), k) for k in rng.choice(9, n, p=p)]
    for _ in range(520):  # gallery
        x = rng.uniform(-300, 300)
        off = rng.choice([-1, 1]) * (13.5 + rng.gamma(2.0, 6.5))
        P.append((x, 33 + 9 * math.sin(x / 40 + 0.4) + 3 * math.sin(x / 15) + off, rng.choice(9, p=[.22, .17, .16, .16, .09, .09, .06, .03, .02])))
    r, a = rng.uniform(150, 1100, 5200), rng.uniform(0, 6.283, 5200)
    x, y = r * np.cos(a), r * np.sin(a)
    ok = fbm(x / 80, y / 80, 3, seed=91) > 0.10 - 0.16 * smooth(200, 600, r)
    P += list(zip(x[ok], y[ok], rng.choice(9, ok.sum(), p=[.16, .20, .22, .17, .08, .09, .05, .02, .01])))
    x, y, k = np.array(P).T
    k = k.astype(int)
    s = rng.uniform(0.78, 1.15, len(x))
    bad = ~low(x, y, KIND_H[k] * s, KIND_W[k])  # too tall for the view: a sapling may stand there instead
    k = np.where(bad, rng.integers(0, 2, len(x)), k)
    ok = low(x, y, KIND_H[k] * s, KIND_W[k]) & in_sun(x, y, KIND_H[k] * s, KIND_W[k]) & (np.abs(river(x, y)) > 13)
    for nx, ny in NODE_XY.values():
        ok &= np.hypot(x - nx, y - ny) > 15 + KIND_W[k]
    for cx, cy, q in ((12, 28, 15), (42, 58, 15), (-24, 56, 14), (3, 63, 9), (*LOG, 7)):
        ok &= np.hypot(x - cx, y - cy) > q
    x, y, k, s = x[ok], y[ok], k[ok], s[ok]
    hand = np.array([(16.6, 7.6, 3, .85), (22.5, -5.0, 5, .95), (25.5, -9.5, 1, .9), (17.0, -20.5, 2, 1.0), (20.5, -23.0, 0, 1.0), (13.0, -25.5, 3, 1.0), (1.5, -24.0, 1, .85), (-2.0, -26.5, 0, .8), (4.5, -29.5, 4, .9),
                     (-34.0, -4.0, 5, .9), (-31.0, 3.0, 1, .9), (32.0, 22.0, 3, .9), (35.5, 17.5, 1, 1.0), (33.0, 13.0, 0, 1.0), (28.0, 2.0, 7, .9), (30.0, 8.0, 2, 1.0), (-23.0, -27.0, 7, 1.0), (-14.0, -33.0, 3, .95), (-17.5, -31.0, 0, 1.1)], float)
    hk = hand[:, 2].astype(int)
    good = low(hand[:, 0], hand[:, 1], KIND_H[hk] * hand[:, 3], KIND_W[hk] * .5) & in_sun(hand[:, 0], hand[:, 1], KIND_H[hk] * hand[:, 3], KIND_W[hk] * .8)
    log("frame trees left out", hand[~good, :2].tolist())
    hand, hk = hand[good], hk[good]
    x, y, k, s = np.concatenate([hand[:, 0], x]), np.concatenate([hand[:, 1], y]), np.concatenate([hk, k]), np.concatenate([hand[:, 3], s])
    near = np.flatnonzero(np.hypot(x, y) < 330)
    gone = np.zeros(len(x), bool)
    for n, i in enumerate(near[1:], 1):  # no trunks inside each other
        j = near[:n][~gone[near[:n]]]
        gone[i] = np.hypot(x[j] - x[i], y[j] - y[i]).min() < 1.3 + 0.35 * KIND_W[k[i]]
    x, y, k, s = x[~gone], y[~gone], k[~gone], s[~gone]
    r = np.hypot(x, y)
    log("trees", len(x), "within 60 m", int((r < 60).sum()), "within 150 m", int((r < 150).sum()))
    return x, y, k, s


TX, TY, TK, TS = woodland()
_g = np.arange(-240, 241, 2.0)
_w = 2.2 + 0.9 * KIND_W[TK]
SHADE = np.minimum(1.0, sum(np.outer(np.exp(-((_g - a) / w) ** 2), np.exp(-((_g - b) / w) ** 2)) for a, b, w, k in zip(TX, TY, _w, TK) if k != 7 and math.hypot(a, b) < 240)
                   + sum(0.75 * np.outer(np.exp(-((_g - a) / w) ** 2), np.exp(-((_g - b) / w) ** 2)) for a, b, w in ((20.5, 21.5, 3.0), (11.5, 21.0, 2.4), (18.5, 13.5, 2.6), (-13.5, -1.5, 2.5), (2.0, 5.5, 1.8))))


def shade(x, y):
    """0 on open ground, 1 under the trees."""
    u, v = np.clip((x + 240) / 2, 0, 239.99), np.clip((y + 240) / 2, 0, 239.99)
    i, j = u.astype(int), v.astype(int)
    f, g = u - i, v - j
    return ((SHADE[i, j] * (1 - g) + SHADE[i, j + 1] * g) * (1 - f) + (SHADE[i + 1, j] * (1 - g) + SHADE[i + 1, j + 1] * g) * f) * smooth(238, 200, np.maximum(np.abs(x), np.abs(y)))


def surface(x, y):
    r = np.hypot(x, y)
    z = 0.55 * fbm(x / 38, y / 38, 4, seed=3) + 0.10 * fbm(x / 5, y / 5, 5, seed=6)
    rv = river(x, y)
    z = z * smooth(5, 26, r) + 0.02 * fbm(x / 1.6, y / 1.6, 4, seed=7)
    z -= 1.55 * np.exp(-(np.abs(rv) / (7.4 + 1.6 * np.sin(x / 23))) ** 4)
    z += 0.35 * np.exp(-((np.abs(rv) - 11) / 3.2) ** 2) * (0.6 + fbm(x / 9, y / 9, 3, seed=13))
    # Low hazy hills: a range in the north-west, a flat-topped bluff in the south-east, open plain between them.
    az = np.degrees(np.arctan2(x, y))
    west = np.exp(-(((az + 42) / 44) ** 2) ** 1.5)
    bluff = np.exp(-(((az - 118) / 30) ** 2) ** 2)
    z += smooth(480, 1500, r) * (0.18 + 1.65 * west) * (18 + 78 * ridged(x / 900, y / 900, 6, 0.45, seed=50) + 16 * fbm(x / 260, y / 260, 5, seed=57))
    edge = r + 170 * fbm(x / 330, y / 330, 5, seed=61)
    z += bluff * (34 * smooth(640, 900, edge) + 34 * smooth(930, 965, edge))
    near = 1 - smooth(7, 22, r)
    foot = press(x, y, "sm")
    z += near * (foot + 0.006 * fbm(x / 0.16, y / 0.16, 4, seed=77))
    pan = smooth(PAN[2] * 1.05, PAN[2] * 0.55, np.hypot(x - PAN[0], y - PAN[1]) + 0.5 * fbm(x / 1.1, y / 1.1, 3, seed=31))
    sand = smooth(BONES[2] * 1.1, BONES[2] * 0.45, np.hypot(x - BONES[0], (y - BONES[1]) * 0.85) + 0.7 * fbm(x / 1.3, y / 1.3, 4, seed=33))
    z += -0.05 * pan + sand * (0.05 + 0.012 * np.sin((x * 0.8 + y * 0.6) * 24 + 5 * fbm(x / 0.8, y / 0.8, 3, seed=35)) + 0.05 * fbm(x / 0.7, y / 0.7, 3, seed=36))
    return z, {"river": np.clip(np.abs(rv) / 30, 0, 1), "pan": pan, "sand": sand, "shade": shade(x, y), "print": np.clip(-foot / 0.09, 0, 1) * near * 0.6}


SMALL = [(px + 0.104 * math.cos(h), py + 0.104 * math.sin(h)) for kind, px, py, h in TRACKS if kind == "t"]


def height(x, y):
    """The plain mesh. It dips under every three-toed print, because each of those has its own fine mesh."""
    z, extra = surface(x, y)
    for cx, cy in SMALL:
        z = z - 0.14 * smooth(0.50, 0.40, np.hypot(x - cx, y - cy))
    z = z - 0.25 * smooth(PAN[2] * 1.14, PAN[2] * 1.02, np.hypot(x - PAN[0], y - PAN[1]))
    return z, extra


def h1(x, y):
    return surface(np.asarray(x, float)[None], np.asarray(y, float)[None])[0][0]


def soil(g):
    p = g.pos()
    x, y, z = g.xyz(p)
    rv = g.attr("river")
    n, f = g.noise(p, 0.35, 10, 0.65), g.noise(p, 9, 8, 0.72)
    c = g.ramp(n, (0.30, (0.19, 0.115, 0.068)), (0.5, (0.32, 0.215, 0.135)), (0.72, (0.46, 0.345, 0.235)))
    c = g.mix(g.step(0.45, 0.72, f) * 0.45, c, (0.17, 0.115, 0.075))
    # Drying mud shrinks into polygons.
    warp = g.vm("ADD", p, g.vm("SCALE", g.vec(g.noise(p, 2.2, 3), g.noise(g.vm("ADD", p, (9, 3, 1)), 2.2, 3), 0), scale=0.28))
    e1, e2 = g.voronoi(warp, 3.6, "DISTANCE_TO_EDGE"), g.voronoi(warp, 9.5, "DISTANCE_TO_EDGE")
    mask = g.step(0.40, 0.55, g.noise(p, 0.16, 5, 0.6)) * g.step(26, 12, g.vm("LENGTH", g.vec(x, y, 0)))
    at_b = g.vm("LENGTH", g.vec(x - NODE_XY["b"][0], y - NODE_XY["b"][1], 0))
    mask = g.m("MAXIMUM", mask, g.step(0.42, 0.54, g.noise(p, 0.30, 5, 0.6)) * g.step(9.5, 6.0, at_b))
    off = g.m("ABSOLUTE", (x - HUNT[0]) * math.sin(HUNT[2]) - (y - HUNT[1]) * math.cos(HUNT[2]))
    damp = g.step(1.15, 0.55, off + (g.noise(p, 1.1, 5, 0.6) - 0.5) * 1.1) * g.step(16, 9, g.vm("LENGTH", g.vec(x, y, 0)))
    mask = mask * (1 - damp) * (1 - g.step(0.0, 0.35, g.attr("pan"))) * (1 - g.step(0.05, 0.4, g.attr("sand")))
    crack = g.m("MAXIMUM", g.step(0.050, 0.012, e1), g.step(0.030, 0.008, e2) * 0.6) * mask
    c = g.mix(crack * 0.85, c, (0.055, 0.035, 0.022))
    green = g.step(0.50, 0.60, g.noise(p, 0.07, 9, 0.66)) * g.step(14, 40, g.vm("LENGTH", g.vec(x, y, 0)))
    c = g.mix(green * 0.55, c, g.mix(g.noise(p, 0.6, 9, 0.75), (0.070, 0.066, 0.026), (0.185, 0.165, 0.070)))
    far = g.step(90, 330, g.vm("LENGTH", g.vec(x, y, 0)))
    c = g.mix(far * 0.62, c, g.mix(g.noise(p, 0.02, 9, 0.75), (0.052, 0.062, 0.026), (0.150, 0.140, 0.066)))
    duff = g.step(0.18, 0.62, g.attr("shade") + (g.noise(p, 0.9, 8, 0.7) - 0.5) * 0.75)  # needles, twigs and rotten leaves
    straw = g.noise(g.vm("MULTIPLY", p, (1.0, 2.6, 1)), 34, 6, 0.8)
    c = g.mix(duff * 0.80, c, g.mix(straw, (0.050, 0.032, 0.018), (0.255, 0.155, 0.080)))
    crack = crack * (1 - duff * 0.9)
    wet = g.step(WATER + 0.55, WATER + 0.02, z)
    c = g.mix(wet * 0.62, c, (0.085, 0.060, 0.040))
    c = g.mix(damp * 0.42, c, (0.150, 0.098, 0.062))
    c = g.mix(g.attr("pan") * 0.45, c, g.mix(n, (0.26, 0.20, 0.145), (0.50, 0.41, 0.31)))
    grit = g.noise(p, 60, 4, 0.8)
    c = g.mix(g.attr("sand") * 0.85, c, g.mix(g.step(0.35, 0.68, g.noise(p, 1.4, 8, 0.7) * 0.6 + grit * 0.4), (0.21, 0.155, 0.10), (0.47, 0.375, 0.265)))
    c = g.mix(g.attr("print") * 0.90, c, (0.050, 0.032, 0.021))
    return g.bsdf(c, g.m("SUBTRACT", g.m("SUBTRACT", 0.92, wet * 0.5), damp * 0.22), g.bump(n * 0.2 + f * 0.35 - crack * 0.8 + duff * straw * 0.5, 0.75, 0.035),
                  Specular_IOR_Level=0.5 - 0.5 * g.attr("print"))


def stream(g):
    p = g.pos()
    w = g.noise(g.vm("MULTIPLY", p, (0.6, 1.5, 1)), 1.3, 5, 0.55)
    c = g.mix(g.noise(p, 0.05, 4), (0.10, 0.085, 0.045), (0.17, 0.145, 0.085))
    return g.bsdf(c, 0.07, g.bump(w, 0.13, 0.05), Specular_IOR_Level=0.6)


polar_terrain("plain", height, material("soil", soil), r0=0.2, r1=9000, nr=arg("nr", 1150), nt=arg("nt", 1700))
prints = Batch()
for cx, cy in SMALL:
    d, t = np.meshgrid(np.concatenate([np.linspace(0, 0.46, 70), np.linspace(0.475, 0.66, 10)]), np.linspace(0, 2 * np.pi, 220, endpoint=False), indexing="ij")
    X, Y = cx + d * np.cos(t), cy + d * np.sin(t)
    z, extra = surface(X, Y)
    foot = press(X, Y, "t")
    n, m = d.shape
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m), indexing="ij")
    k = (j + 1) % m
    prints.add(np.stack([X, Y, z + foot + 0.004 * smooth(0.50, 0.34, d) * fbm(X * 22, Y * 22, 3, seed=78) + 0.0012 - 0.0035 * smooth(0.48, 0.66, d)], -1).reshape(-1, 3),
               np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + k, i * m + k], -1).reshape(-1, 4),
               river=extra["river"].ravel(), print=0.50 * np.clip(-foot / 0.05, 0, 1).ravel())
prints.build("prints", bpy.data.materials["soil"])
# The mud cracks at c are real geometry: plates with curled edges and deep gaps, small cracks inside the big ones.
d, t = np.meshgrid(np.linspace(0.0, PAN[2] * 1.16, 400), np.linspace(0, 2 * np.pi, 1100, endpoint=False), indexing="ij")
X, Y = PAN[0] + d * np.cos(t), PAN[1] + d * np.sin(t)
z, extra = surface(X, Y)
wx, wy = X + 0.10 * fbm(X * 2.2, Y * 2.2, 4, seed=41), Y + 0.10 * fbm(X * 2.2, Y * 2.2, 4, seed=43)
e1, id1 = cells(wx, wy, 0.46, 44)
e2, id2 = cells(wx + 7, wy + 3, 0.20, 46)
k = extra["pan"]
gap = np.maximum(1 - smooth(0.006, 0.026 * (0.6 + 0.4 * k), e1), 0.75 * (id1 > 0.45) * (1 - smooth(0.002, 0.012, e2)))
curl = 0.026 * np.exp(-e1 / 0.045) * (0.35 + id1) + 0.010 * (id1 - 0.5)
z = z + k * (curl * (1 - gap) - 0.060 * gap) + 0.003 * fbm(X * 14, Y * 14, 4, seed=47) - 0.005 * smooth(PAN[2] * 1.02, PAN[2] * 1.16, d) + 0.002
n, m = d.shape
i, j = np.meshgrid(np.arange(n - 1), np.arange(m), indexing="ij")
j2 = (j + 1) % m
mesh_object("pan", np.stack([X, Y, z], -1).reshape(-1, 3), np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + j2, i * m + j2], -1).reshape(-1, 4),
            bpy.data.materials["soil"], attrs={"river": extra["river"], "pan": k, "sand": extra["sand"], "print": np.clip(gap * k * 1.1, 0, 1)})
q = 420.0
mesh_object("river", [[-q, -30, WATER], [q, -30, WATER], [q, 90, WATER], [-q, 90, WATER]], np.array([[0, 1, 2, 3]]), material("stream", stream))
log("ground")


# ── Plants: conifers, tree ferns, cycad-like bushes, ferns, horsetails. No grass, no flowers. ──
def grow(B, rng, path, bare, whorls, per, reach, prof, lift, sag, up, start=0.2, dens=1.0, gaps=0.08, tone=0.0):
    """Boughs along a stem. prof(c): length of a bough, c = 0 at the lowest, 1 at the top; start: where on the bough the twigs begin."""
    h = np.linspace(0, 1, len(path))
    at = lambda q: np.array([np.interp(q, h, path[:, i]) for i in range(3)])
    for q in bare + (1 - bare) * np.clip((np.arange(whorls) + rng.uniform(-0.4, 0.4, whorls)) / (whorls - 0.6), 0, 0.99):
        c = (q - bare) / (1 - bare)
        a0 = rng.uniform(0, 6.283)
        for j in range(per + rng.integers(-1, 2)):
            if rng.uniform() < gaps:
                continue
            a = a0 + j * 6.283 / per + rng.normal(0, 0.25)
            L = reach * max(prof(c), 0.07) * rng.uniform(0.65, 1.15)
            d, sd_ = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
            t = np.linspace(0, 1, 9)
            P = at(q) + np.outer(t * L, d) + np.outer(L * ((lift + 0.4 * c) * t - sag * t ** 2 + up * t ** 3), [0, 0, 1.0]) + np.outer(np.sin(t * 3) * L * rng.normal(0, 0.05), sd_)
            B.add(*tube(P, 0.050 * (1.08 - t) * (L / 3.5) ** 0.8 + 0.008, 5, cap=False), mat=0)
            for s in np.linspace(start, 1.0, max(4, int(L * (1 - start) * 3.2))):
                b = np.array([np.interp(s, t, P[:, i]) for i in range(3)])
                for sd in ((-1, 1) if s < 0.99 else (0,)):
                    dd = unit(d * 0.8 + sd_ * sd * rng.uniform(0.6, 1.1) + [0, 0, rng.normal(0.02 + 0.5 * up, 0.18)])
                    l2 = (0.36 + 0.60 * (1 - s)) * min(1.0, L / 2.5) * rng.uniform(0.7, 1.3) + 0.16
                    n = int((38 * l2 / 0.5 + 8) * dens)
                    tt = rng.uniform(0, 1, n)
                    ld = spiral_dirs(n, dd, rng, 0.72)
                    kites(B, b + np.outer(tt * l2, dd) - np.outer(tt ** 2 * l2 * 0.12, [0, 0, 1.0]), ld, unit(np.cross(ld, dd)), rng.uniform(0.13, 0.21, n), 0.046, tone=tone + 0.25 * c + 0.25 * s - 0.25 + rng.normal(0, 0.15, n))


def stem_path(rng, H, wob=0.018, n=40):
    k = np.linspace(0, 1, n)
    p = rng.uniform(0, 6.28, 2)
    return np.stack([wob * H * (np.sin(k * 3.2 + p[0]) - math.sin(p[0])), wob * H * (np.sin(k * 2.4 + p[1]) - math.sin(p[1])), k * (H + 0.5) - 0.5], -1)


def stubs(B, rng, path, n, lo, hi, L=(0.4, 1.5)):
    h = np.linspace(0, 1, len(path))
    for _ in range(n):
        a, q = rng.uniform(0, 6.28), rng.uniform(lo, hi)
        o = np.array([np.interp(q, h, path[:, i]) for i in range(3)])
        t = np.linspace(0, 1, 7)
        B.add(*tube(o + np.outer(t * rng.uniform(*L), [math.cos(a), math.sin(a), rng.uniform(-0.25, 0.45)]) - np.outer(t ** 2 * 0.15, [0, 0, 1.0]), 0.045 * (1.05 - 0.75 * t), 6), mat=0)


def bole(B, path, r0, r1):
    z = path[:, 2]
    k = np.linspace(0, 1, len(path))
    B.add(*tube(path, (r0 * (1 - k) + r1 * k) * (1 + 0.55 * np.exp(-np.maximum(z, 0) / 0.5)), 20, (7, 2.2)), mat=0)


def young(name, mats, seed, H, r0):
    """A cone with branches down to the ground."""
    rng = np.random.default_rng(seed); B = Batch()
    path = stem_path(rng, H, 0.010)
    bole(B, path, r0, 0.02)
    grow(B, rng, path, 0.10, int(9 + H * 1.1), 7, H * (0.27 if H < 9 else 0.21), lambda c: (1 - c) ** 0.85, 0.10, 0.36, 0.18, 0.18, 0.85, 0.05)
    return B.build(name, mats, link=False)


def spire(name, mats, seed, H, r0):
    """Half-grown: bare foot, narrow uneven crown."""
    rng = np.random.default_rng(seed); B = Batch()
    path = stem_path(rng, H)
    bole(B, path, r0, 0.03)
    stubs(B, rng, path, 9, 0.12, 0.33)
    grow(B, rng, path, 0.32, 19, 6, H * 0.150, lambda c: (1 - c) ** 0.6 * (0.80 + 0.28 * math.sin(c * 17 + seed)), 0.05, 0.42, 0.18, 0.22, 0.8, 0.14)
    return B.build(name, mats, link=False)


def umbrella(name, mats, seed, H, r0, tiers):
    """Grown tree of the araucaria kind: a bare pole, then candelabra boughs with tufts at their upturned ends."""
    rng = np.random.default_rng(seed); B = Batch()
    path = stem_path(rng, H, 0.012)
    bole(B, path, r0, 0.10)
    stubs(B, rng, path, 8, 0.35, 0.68, (0.3, 1.2))
    grow(B, rng, path, 0.72 if tiers < 9 else 0.60, tiers, 8, H * 0.215, lambda c: 0.62 + 0.55 * math.sin(c * 2.6) - 0.42 * c ** 3, -0.12, 0.05, 0.36, 0.50, 1.35, 0.06, 0.05)
    return B.build(name, mats, link=False)


def old_tree(name, mats, seed, H, r0, leaders):
    """Broad old tree: a thick stem that divides, a wide open crown with holes."""
    rng = np.random.default_rng(seed); B = Batch()
    path = stem_path(rng, H * 0.46, 0.03, 20)
    bole(B, path, r0, r0 * 0.68)
    stubs(B, rng, path, 5, 0.5, 0.95, (0.5, 1.8))
    a0 = rng.uniform(0, 6.28)
    for i in range(leaders):
        a, top = a0 + i * 6.283 / leaders + rng.normal(0, 0.3), H * 0.56 * rng.uniform(0.72, 1.02)
        out = (0.16 + 0.16 * (i > 0)) * H * rng.uniform(0.7, 1.15)
        t = np.linspace(0, 1, 22)
        P = path[-1] - [0, 0, 0.25] + np.outer(out * np.sin(t * 1.5), [math.cos(a), math.sin(a), 0]) + np.outer(t ** 1.1 * top, [0, 0, 1.0]) + 0.012 * H * np.stack([np.sin(t * 6 + i), np.cos(t * 5 + i) - math.cos(i), t * 0], -1) * t[:, None]
        B.add(*tube(P, r0 * 0.52 * (1 - 0.88 * t), 12, (5, 2.2)), mat=0)
        grow(B, rng, P, 0.24, 9, 6, H * 0.175, lambda c: 0.45 + 0.62 * math.sin(0.5 + c * 2.3) - 0.35 * c ** 4, 0.12, 0.34, 0.16, 0.30, 0.95, 0.20, -0.08)
    return B.build(name, mats, link=False)


def snag(name, mats, seed, H, r0):
    """A dead tree: bleached pole with a splintered top and the stumps of its boughs."""
    rng = np.random.default_rng(seed); B = Batch()
    path = stem_path(rng, H, 0.022)
    bole(B, path, r0, r0 * 0.36)
    for i in range(5):
        a = i * 1.257
        B.add(*tube(path[-1] + np.outer(np.linspace(-0.2, rng.uniform(0.3, 1.1), 5), [0.06 * math.cos(a), 0.06 * math.sin(a), 1]) + np.array([math.cos(a), math.sin(a), 0]) * r0 * 0.2, r0 * 0.18 * np.linspace(1, 0.15, 5), 5), mat=0)
    stubs(B, rng, path, 22, 0.35, 0.97, (0.35, 2.6))
    return B.build(name, mats, link=False)


def cycad(name, mats, seed, stem=0.6, leaves=26, length=1.25):
    rng = np.random.default_rng(seed)
    B = Batch()
    z = np.linspace(-0.2, stem, 12)
    v, f, uv = tube(np.stack([z * 0.05, z * 0, z], -1), 0.19 * (1 + 0.12 * np.sin(z * 30)) * (1 - 0.2 * z / max(stem, 0.1)), 20, (9, 12))
    B.add(v, f, uv, mat=2)
    for i in range(leaves):
        k = i / leaves
        h = i * 2.39996
        lift, L = 1.35 - 1.25 * k, length * rng.uniform(0.85, 1.12)
        t = np.linspace(0, 1, 16)
        ang = lift - 1.15 * t ** 1.4
        st = L / 15
        o = np.concatenate([[0], np.cumsum(np.cos(ang[:-1]) * st)])
        u = np.concatenate([[0], np.cumsum(np.sin(ang[:-1]) * st)])
        d, s = np.array([math.cos(h), math.sin(h), 0]), np.array([-math.sin(h), math.cos(h), 0])
        P = np.array([stem * 0.05, 0, stem - 0.02]) + np.outer(o, d) + np.outer(u, [0, 0, 1.0])
        v, f, uv = tube(P, 0.011 * (1.2 - t), 5, cap=False)
        B.add(v, f, uv, mat=1, tone=-0.3)
        n = 34
        tp = np.linspace(0.12, 0.99, n)
        base = np.stack([np.interp(tp, t, P[:, j]) for j in range(3)], -1)
        tan = unit(np.stack([np.interp(tp, t, np.gradient(P[:, j])) for j in range(3)], -1))
        ll = 0.24 * np.sin(np.pi * np.clip(0.10 + 0.86 * tp, 0, 1)) ** 0.6 * L
        for sd in (-1, 1):
            dd = unit(s * sd + tan * 0.55 + [0, 0, 0.12])
            kites(B, base, dd, tan, ll, 0.026, tone=0.15 - 0.4 * k + rng.normal(0, 0.08, n))
    return B.build(name, mats, link=False)


BARK = material("cbark", lambda g: g.bsdf(
    g.mix(g.noise(g.vm("MULTIPLY", g.coord("Object"), (4, 4, 0.8)), 2.4, 8, 0.65), (0.075, 0.048, 0.032), (0.26, 0.185, 0.135)), 0.88,
    g.bump(g.noise(g.vm("MULTIPLY", g.coord("Object"), (7, 7, 1.1)), 2.0, 7), 0.9, 0.05)))
NEEDLE = leaf_mat("needle", (0.022, 0.045, 0.014), (0.080, 0.125, 0.034), glow=0.25)
FERN = leaf_mat("fern", (0.050, 0.085, 0.017), (0.165, 0.225, 0.045))
CYC = leaf_mat("cyc", (0.028, 0.065, 0.020), (0.095, 0.165, 0.045), glow=0.28)
STEM = material("stem", lambda g: g.bsdf(
    g.mix(g.noise(g.coord("Object"), 9, 6), (0.07, 0.045, 0.03), (0.22, 0.155, 0.10)), 0.9, g.bump(g.voronoi(g.coord("Object"), 16), 0.9, 0.04)))
JOINT = jointed_stem()
def tree_bark(g):
    p = g.coord("Object")
    furrow = g.voronoi(g.vm("ADD", g.vm("MULTIPLY", p, (9, 9, 1.5)), g.vm("SCALE", g.vec(g.noise(p, 2.5, 4), g.noise(p, 3.1, 4), 0), scale=1.6)), 1.0, "DISTANCE_TO_EDGE")
    fine, big = g.noise(g.vm("MULTIPLY", p, (10, 10, 2)), 2.2, 7, 0.7), g.noise(p, 0.7, 5, 0.6)
    c = g.mix(fine, (0.070, 0.044, 0.030), g.mix(g.rand(), (0.235, 0.160, 0.112), (0.195, 0.155, 0.125)))
    c = g.mix(g.step(0.16, 0.02, furrow) * 0.80, c, (0.026, 0.017, 0.012))
    c = g.mix(g.step(0.52, 0.72, big) * 0.45, c, (0.050, 0.036, 0.027))
    c = g.mix(g.step(0.60, 0.72, g.noise(p, 3.4, 6, 0.7)) * 0.40, c, (0.270, 0.265, 0.215))
    return g.bsdf(c, 0.92, g.bump(g.step(0.0, 0.25, furrow) + fine * 0.35, 1.0, 0.05))


TBARK = material("tbark", tree_bark)
NEEDLE2 = leaf_mat("needle2", (0.034, 0.052, 0.017), (0.115, 0.145, 0.045), (0.22, 0.14, 0.055), 0.25)
DEAD = material("dead", lambda g: g.bsdf(
    g.mix(g.noise(g.vm("MULTIPLY", g.coord("Object"), (8, 8, 0.8)), 2.4, 8, 0.68), (0.13, 0.105, 0.085), (0.42, 0.37, 0.31)), 0.9,
    g.bump(g.noise(g.vm("MULTIPLY", g.coord("Object"), (9, 9, 0.9)), 2.6, 7), 0.9, 0.04)))
trees = collection("con", [young("t0", [TBARK, NEEDLE2], 31, 7, 0.14), young("t1", [TBARK, NEEDLE], 32, 12, 0.21), spire("t2", [TBARK, NEEDLE], 33, 19, 0.32), umbrella("t3", [TBARK, NEEDLE], 34, 26, 0.46, 7),
                           umbrella("t4", [TBARK, NEEDLE2], 35, 30, 0.56, 10), old_tree("t5", [TBARK, NEEDLE], 36, 20, 0.60, 4), old_tree("t6", [TBARK, NEEDLE2], 37, 15, 0.42, 3), snag("t7", [DEAD], 38, 14, 0.34), snag("t8", [DEAD], 39, 9, 0.24)])
shrubs = collection("shr", [cycad("y0", [BARK, CYC, STEM], 1, 0.45), cycad("y1", [BARK, CYC, STEM], 2, 1.0, 30, 1.4), cycad("y2", [BARK, CYC, STEM], 3, 0.15, 20, 0.95),
                            tree_fern("y3", [BARK, FERN, STEM], 4, 2.4, 0.10, 14, 1.9), tree_fern("y4", [BARK, FERN, STEM], 5, 3.9, 0.13, 15, 2.2)])
ferns = collection("fer", [fern_bush(f"f{i}", [BARK, FERN], 60 + i, n, L, p, w) for i, (n, L, p, w) in enumerate([(8, 0.75, 0.6, 0.6), (6, 0.5, 0.7, 0.7), (10, 0.95, 0.55, 0.55)])])
reeds = collection("ree", [calamites(f"r{i}", [BARK, CYC, STEM, JOINT], 80 + i, H, 0.10) for i, H in enumerate([8, 6])])
log("plants")

keepout = [(*STEGO, 5.0), (*ALLO_AT, 5.2), (*NODE_XY["c"], 3.0), (*NODE_XY["d"], 2.8), (*PAN[:2], 3.4), (*BONES[:2], 3.0), (LOG[0], LOG[1], 3.6), (LOG[0] + 2, LOG[1] + 3.5, 3), (LOG[0] - 2, LOG[1] - 3.5, 3), (11, 28, 8), (1, 24, 4), (22, 31, 5), (42, 58, 14), (-24, 56, 13), (0, 0, 3.2), (15, 19, 3.0)]


def free(x, y, extra=0.0):
    ok = np.ones(len(x), bool)
    for cx, cy, r in keepout:
        ok &= np.hypot(x - cx, y - cy) > r + extra
    for p, q in WALKS:  # the paths between the standpoints stay open
        (ax, ay), (bx, by) = NODE_XY[p], NODE_XY[q]
        L = math.hypot(bx - ax, by - ay)
        s = np.clip(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / L ** 2, 0, 1)
        ok &= np.hypot(x - ax - s * (bx - ax), y - ay - s * (by - ay)) > 1.7 + max(extra, -0.6)
    return ok


def spread(n, rmin, rmax, power=0.6):
    r, a = rmin + (rmax - rmin) * rng.uniform(0, 1, n) ** power, rng.uniform(0, 6.283, n)
    return r * np.cos(a), r * np.sin(a)


def put(name, col, x, y, s, k, tilt=0.03, sink=0.03):
    n = len(x)
    scatter(name, col, np.stack([x, y, h1(x, y) - sink], -1), np.stack([rng.normal(0, tilt, n), rng.normal(0, tilt, n), rng.uniform(0, 6.28, n)], -1), s, k)


n = len(TX)
lean, az_ = np.abs(rng.normal(0, 0.025, n)), rng.uniform(0, 6.283, n)
odd = (rng.uniform(0, 1, n) < np.where(TK >= 7, 0.5, 0.05)) & (np.arange(n) > 18)
lean[odd] = rng.uniform(0.16, 0.42, odd.sum())  # a few leaning trunks
scatter("trees", trees, np.stack([TX, TY, h1(TX, TY) - 0.12], -1), np.stack([lean * np.cos(az_), lean * np.sin(az_), rng.uniform(0, 6.283, n)], -1), np.stack([TS * rng.uniform(0.9, 1.15, n), TS * rng.uniform(0.9, 1.15, n), TS], -1), TK)

# Middle storey in the shade of the groups: tree ferns and cycad-like bushes.
near = np.flatnonzero((np.hypot(TX, TY) < 170) & (TK < 7))
i = rng.choice(near, 1500)
x, y = TX[i] + rng.normal(0, 4.2, len(i)), TY[i] + rng.normal(0, 4.2, len(i))
k = rng.choice(5, len(x), p=[.17, .20, .10, .25, .28])
tall = np.array([1.6, 2.2, 1.0, 3.6, 5.2])[k]
keep = free(x, y, 1.5) & (np.abs(river(x, y)) > 11.5) & low(x, y, tall) & in_sun(x, y, tall, 1.4)
keep &= np.all([np.hypot(x - a, y - b) > 6.5 for a, b in NODE_XY.values()], axis=0)
keep &= np.array([np.hypot(TX[near] - a, TY[near] - b).min() > 0.9 for a, b in zip(x, y)])
log("middle storey", int(keep.sum()))
put("midstorey", shrubs, x[keep], y[keep], rng.uniform(0.7, 1.3, keep.sum()), k[keep], 0.06)

x, y = spread(1500, 5, 150, 0.7)
keep = free(x, y, 0.5) & (np.abs(river(x, y)) > 10.5) & (fbm(x / 16, y / 16, 3, seed=95) > 0.12)
keep &= ~((np.degrees(np.arctan2(x, y)) > -22) & (np.degrees(np.arctan2(x, y)) < 62) & (np.hypot(x, y) < 46))
x, y = x[keep], y[keep]
put("shrubs", shrubs, x, y, rng.uniform(0.7, 1.35, len(x)), rng.choice(5, len(x), p=[.34, .24, .27, .10, .05]), 0.06)

x, y = spread(42000, 3.2, 130, 0.66)
i = rng.choice(near, 16000)
x, y = np.concatenate([x, TX[i] + rng.normal(0, 4.5, len(i))]), np.concatenate([y, TY[i] + rng.normal(0, 4.5, len(i))])
keep = free(x, y, -0.6) & (np.abs(river(x, y)) > 9.8) & (fbm(x / 11, y / 11, 4, seed=97) > 0.06 - 0.05 * smooth(10, 40, np.hypot(x, y)) - 0.30 * shade(x, y))
u, v = (x - HUNT[0]) * math.cos(HUNT[2]) + (y - HUNT[1]) * math.sin(HUNT[2]), np.abs((x - HUNT[0]) * math.sin(HUNT[2]) - (y - HUNT[1]) * math.cos(HUNT[2]))
keep &= ~((v < 1.5) & (u > -9.5) & (u < 14))  # keep the trackways open
keep &= ~np.any([np.hypot(x - px, y - py) < 0.95 for kind, px, py, _ in TRACKS if kind == "s"], axis=0)
x, y = x[keep], y[keep]
own = [(NODE_XY["b"][0] + r * math.sin(math.radians(q)) + rng.normal(0, w), NODE_XY["b"][1] + r * math.cos(math.radians(q)) + rng.normal(0, w)) for q, r, n, w in (
    (-88, 4.6, 7, .55), (-62, 5.6, 5, .5), (-22, 5.0, 3, .35), (12, 5.6, 5, .5), (38, 4.6, 8, .6), (62, 6.0, 6, .6), (150, 4.0, 6, .5), (178, 5.2, 8, .7), (-168, 3.9, 4, .35), (100, 3.0, 3, .2)) for _ in range(n)]
ox, oy = np.array(own).T
ok = free(ox, oy, -0.9)
x, y = np.concatenate([x, ox[ok]]), np.concatenate([y, oy[ok]])
log("ferns", len(x))
put("ferns", ferns, x, y, rng.uniform(0.5, 1.2, len(x)), rng.integers(0, 3, len(x)), 0.12)

x = rng.uniform(-70, 75, 5200)
off = rng.normal(0, 1.0, 5200) + np.where(rng.uniform(0, 1, 5200) > 0.45, 8.6, -8.6)
y = 33 + 9 * np.sin(x / 40 + 0.4) + 3 * np.sin(x / 15) + off
keep = free(x, y, -2) & (fbm(x / 9, y / 9, 3, seed=99) > 0.05)
x, y = x[keep], y[keep]
put("reeds", reeds, x, y, rng.uniform(0.12, 0.25, len(x)), rng.integers(0, 2, len(x)), 0.06)

ST = material("peb", lambda g: g.bsdf(g.mix(g.rand(), (0.20, 0.14, 0.10), (0.50, 0.42, 0.33)), 0.85, g.bump(g.noise(g.coord("Object"), 5, 6), 0.5, 0.1)))
x, y = spread(9000, 0.4, 26, 0.6)
keep = fbm(x / 3, y / 3, 3, seed=98) > 0.08
x, y = x[keep], y[keep]
put("pebbles", rock_variants(5, ST, seed=9, detail=3), x, y, rng.uniform(0.006, 0.035, len(x)) ** 1.0, rng.integers(0, 5, len(x)), 0.3, 0.0)
log("placed")

# ── Animals ──
STEG = hide("steg", (0.155, 0.115, 0.050), (0.37, 0.29, 0.17), (0.085, 0.075, 0.032), 30)
ALLO = hide("allo", (0.20, 0.115, 0.055), (0.42, 0.31, 0.20), (0.06, 0.042, 0.03), 34)
EYE = material("eye", lambda g: g.bsdf((0.012, 0.008, 0.005), 0.08))
CLAW = material("claw", lambda g: g.bsdf(g.mix(g.noise(g.coord("Object"), 7, 5), (0.055, 0.042, 0.032), (0.16, 0.125, 0.095)), 0.45))
PLATE = material("plate", lambda g: g.bsdf(
    g.mix(g.step(0.15, 1.0, g.attr("tone") + (g.noise(g.coord("Object"), 5, 6) - 0.5) * 0.7), (0.17, 0.105, 0.05), (0.50, 0.20, 0.075)), 0.62,
    g.bump(g.noise(g.vm("MULTIPLY", g.coord("Object"), (9, 9, 2)), 3, 6), 0.7, 0.02)))
D = math.radians


def skin(name, top, belly, dark, stripes=0.0, scale=60.0):
    """Hide for animals seen close up: small scales, fine wrinkles, a pale belly, broken dark markings."""
    def build(g):
        p = g.coord("Object")
        x, y, zz = g.xyz(p)
        n = g.noise(p, 1.3, 9, 0.66)
        nz = g.xyz(g.geo("Normal"))[2]
        c = g.mix(g.step(-0.60, 0.30, nz + (n - 0.5) * 0.7), belly, top)
        band = g.m("SINE", x * 6.5 + (g.noise(p, 1.4, 5) - 0.5) * 7.0) * 0.5 + 0.5
        mark = g.step(0.50, 0.68, g.noise(p, 2.1, 7, 0.66)) * (1 - stripes) + g.step(0.45, 0.85, band * 0.6 + n * 0.55) * stripes
        c = g.mix(mark * g.step(-0.35, 0.35, nz + 0.1) * 0.72, c, dark)
        c = g.mix(g.step(0.40, 0.80, g.noise(p, 14, 6, 0.75)) * 0.30, c, (0.05, 0.036, 0.025))
        sc = g.voronoi(p, scale)
        c = g.mix(g.step(0.35, 0.75, sc) * 0.30, c, (0.045, 0.034, 0.024))
        wr = g.noise(g.vm("MULTIPLY", p, (6, 6, 2.2)), 2.4, 8, 0.7)
        return g.bsdf(c, 0.66, g.bump(wr * 0.75 - sc * 0.22, 0.55, 0.022), Specular_IOR_Level=0.32)
    return material(name, build)


def sauropod_hide(g):
    """Fine scales, creases where the skin bends, soft broken colours, dried mud on the feet. Object space: metres, x to the head."""
    p = g.coord("Object")
    x, y, z = g.xyz(p)
    n1, n2, n3 = g.noise(p, 0.8, 6, 0.6), g.noise(p, 3.2, 7, 0.68), g.noise(p, 16, 6, 0.75)
    nz = g.xyz(g.geo("Normal"))[2]
    up = nz + (n1 - 0.5) * 0.9 + (n2 - 0.5) * 0.5
    c = g.mix(g.step(-0.75, 0.15, up), (0.37, 0.305, 0.235), (0.235, 0.178, 0.128))
    c = g.mix(g.step(0.10, 0.95, up) * 0.75, c, (0.150, 0.112, 0.082))
    c = g.mix(g.step(0.44, 0.60, n1 * 0.5 + n2 * 0.5) * 0.62, c, (0.092, 0.074, 0.060))
    c = g.mix(g.step(0.47, 0.60, g.noise(p, 1.1, 8, 0.66)) * 0.60, c, (0.440, 0.350, 0.235))
    c = g.mix(g.step(0.48, 0.60, g.noise(g.vm("ADD", p, (3, 8, 2)), 1.9, 8, 0.68)) * g.step(-0.5, 0.5, nz) * 0.60, c, (0.105, 0.078, 0.058))
    cell, edge = g.voronoi(p, 21), g.voronoi(p, 21, "DISTANCE_TO_EDGE")
    c = g.mix(g.step(0.12, 0.0, edge) * 0.32, c, (0.062, 0.046, 0.034))
    c = g.mix(g.step(0.45, 0.75, n3) * 0.28, c, (0.085, 0.064, 0.047))

    def crease(q, f, wob):
        return g.step(0.70, 0.0, g.m("ABSOLUTE", g.m("SINE", q * f + (n1 - 0.5) * wob + (n2 - 0.5) * 2.4))) * g.step(0.30, 0.55, g.noise(g.vm("ADD", p, (4, 1, 7)), 1.7, 4))

    hub = lambda hx, hz: g.vm("LENGTH", g.vec(x - hx, 0, (z - hz) * 0.8))
    ring = lambda q, a, b, w: g.step(a - w, a, q) * g.step(b + w, b, q)
    side = g.step(0.80, 0.45, g.m("ABSOLUTE", nz))
    neck = crease(x + z * 0.35, 8.5, 5.0) * ring(x, 5.0, 10.8, 0.9)
    sh, hip = hub(4.35, 2.75), hub(-0.35, 2.85)
    joint = g.m("MAXIMUM", crease(sh, 10, 4.0) * ring(sh, 0.55, 1.15, 0.25), crease(hip, 9, 4.0) * ring(hip, 0.7, 1.35, 0.25)) * side
    knee = crease(z, 21, 4.0) * g.m("MAXIMUM", ring(z, 1.35, 1.85, 0.15), ring(z, 0.28, 0.50, 0.08))
    belly = crease(z + x * 0.05, 13, 5.0) * ring(z, 2.15, 2.75, 0.20) * ring(x, 0.3, 3.7, 0.5)
    tail = crease(x, 9, 4.0) * ring(x, -9.0, -2.2, 0.8) * 0.6
    fold = g.m("MAXIMUM", g.m("MAXIMUM", neck, joint), g.m("MAXIMUM", g.m("MAXIMUM", knee, belly), tail))
    c = g.mix(fold * 0.34, c, (0.066, 0.048, 0.036))
    mud = g.step(1.35, 0.55, z + (n2 - 0.5) * 1.3 + (n1 - 0.5) * 0.5)
    c = g.mix(mud * 0.90, c, g.mix(g.step(0.35, 0.65, n3 * 0.4 + n2 * 0.6), (0.048, 0.030, 0.019), (0.185, 0.115, 0.070)))
    web = g.voronoi(g.vm("MULTIPLY", p, (1, 1, 1.8)), 4.2, "DISTANCE_TO_EDGE")  # net of fine wrinkles between the folds
    c = g.mix(g.step(0.05, 0.0, web) * 0.14, c, (0.075, 0.056, 0.042))
    h = g.step(0.0, 0.25, edge) * 0.16 - cell * 0.06 + n2 * 0.30 + n3 * 0.12 - fold * 0.70 + g.step(0.0, 0.10, web) * 0.09 + mud * n3 * 0.25
    return g.bsdf(c, 0.72, g.bump(h, 0.80, 0.038), Specular_IOR_Level=0.28)


def claw_path(o, dirv, L, r, drop, B, **kw):
    t = np.linspace(0, 1, 9)[:, None]
    v, f, uv = tube(np.asarray(o, float) + t * L * np.asarray(dirv, float) - np.array([0, 0, 1.0]) * drop * t ** 2, r * (1.03 - t[:, 0]) ** 0.75, 10)
    B.add(v, f, uv, **kw)


def allosaurus(name, mat, claw, eye, stride=0.27):
    """About 8.4 m long, hip near 2 m, skull 0.85 m, short arms with three clawed fingers, a blunt horn before each eye."""
    B, C = Batch(), Batch()
    rows = [(2.98, 2.47, .13, .18), (2.68, 2.49, .19, .26), (2.32, 2.40, .22, .31), (1.90, 2.21, .265, .40), (1.45, 2.06, .33, .51), (0.75, 1.98, .40, .60), (0.0, 2.03, .37, .54),
            (-0.55, 2.10, .34, .47), (-1.2, 2.10, .265, .37), (-2.2, 2.08, .165, .25), (-3.3, 2.00, .095, .15), (-4.2, 1.95, .05, .07), (-4.8, 1.95, .014, .018)]
    sway = lambda x: -0.75 * max(0, (-x - 0.9) / 3.9) ** 1.8 + 0.10 * max(0, (x - 1.4) / 2) ** 2
    body(B, [(x, sway(x), z, w, h) for x, z, w, h in rows], 170, 36)
    for sd in (-1, 1):
        a = stride * sd
        limb(B, [(-0.66, .06 * sd, 2.34, .10), (-0.60, .15 * sd, 2.12, .245), (-0.38 + a * .45, .25 * sd, 1.76, .315), (-0.06 + a * .85, .33 * sd, 1.36, .215), (-0.22 + a * 1.05, .33 * sd, 1.05, .165), (-0.47 + a * 1.25, .32 * sd, .66, .088), (-0.40 + a * 1.35, .31 * sd, .36, .072), (-0.20 + a * 1.5, .30 * sd, .10, .085)], 34, 20)
        foot = np.array([-0.20 + a * 1.5, .30 * sd, .08])
        for w, L in ((-0.42, .30), (0.0, .38), (0.42, .30)):
            dv = np.array([math.cos(w), math.sin(w), 0])
            limb(B, [(*foot, .075), (*(foot + dv * L * .5 - [0, 0, .015]), .056), (*(foot + dv * L * .8 - [0, 0, .028]), .050), (*(foot + dv * L - [0, 0, .035]), .034)], 14, 10)
            claw_path(foot + dv * L * .95 - [0, 0, .03], dv, .105, .027, .035, C)
        limb(B, [(1.50, .22 * sd, 1.90, .14), (1.30, .35 * sd, 1.66, .092), (1.16, .38 * sd, 1.48, .064), (1.30, .38 * sd, 1.36, .055), (1.45, .36 * sd, 1.27, .040), (1.52, .35 * sd, 1.22, .038)], 24, 14)
        for w, L in ((-0.35, .13), (0.0, .19), (0.32, .16)):
            o = np.array([1.51, .35 * sd, 1.21])
            dv = unit(np.array([0.62, 0.30 * w * sd + 0.02, -0.72 + 0.9 * w]))
            limb(B, [(*o, .028), (*(o + dv * L * .6), .022), (*(o + dv * L), .019)], 8, 8)
            claw_path(o + dv * L * .92, unit(dv + [-0.15, 0, -0.35]), .10, .018, .015, C)
    ob = fuse(B.build(name, mat), 0.022, 5)
    # Head: a loft with separate top and bottom lines; the openings of the skull show as shallow hollows.
    s, th = np.meshgrid(np.linspace(0, 1, 260), np.linspace(0, 2 * np.pi, 220, endpoint=False), indexing="ij")
    k = [0, .10, .22, .34, .46, .60, .75, .88, .96, 1.0]
    sm = lambda ys: np.interp(s, np.linspace(0, 1, 260), np.convolve(np.pad(np.interp(np.linspace(0, 1, 260), k, ys), 9, "edge"), np.ones(19) / 19, "valid"))
    top, bot, wid = sm([.12, .185, .215, .220, .195, .165, .135, .100, .055, .005]), sm([-.13, -.215, -.235, -.215, -.195, -.180, -.170, -.160, -.130, -.055]), sm([.125, .165, .170, .155, .125, .105, .092, .078, .056, .012])
    cs, sn = np.cos(th), np.sin(th)
    sq = lambda q, e: np.sign(q) * np.abs(q) ** e
    zc = (top + bot) / 2
    y, zz = wid * sq(cs, 0.72), zc + (top - bot) / 2 * sq(sn, 0.80)
    y = y * (1 - 0.18 * smooth(0.0, -0.2, zz))  # narrower lower jaw
    x = s * 0.87  # skull and skin; enlarged by 1.12 below
    side = smooth(0.15, 0.75, np.abs(cs))
    g2 = lambda cx, cz, rx, rz, p=2: np.exp(-(((x - cx) / rx) ** 2 + ((zz - cz) / rz) ** 2) ** (p / 2))
    mouth = -0.070 + 0.030 * np.sin(x * 7.5) - 0.02 * smooth(0.35, 0.1, x)
    dy = -0.022 * g2(.47, .035, .105, .055, 3) - 0.016 * g2(.235, .10, .042, .050, 4) - 0.014 * g2(.10, .045, .05, .06, 3) - 0.009 * g2(.775, .035, .030, .020)
    dy += 0.020 * g2(.255, .165, .055, .022) + 0.012 * g2(.33, .155, .20, .016) + 0.012 * g2(.12, -.08, .07, .08) + 0.007 * np.sin(x * 46) * g2(.6, -.03, .3, .02)
    lip = smooth(0.13, 0.20, x)
    dy += lip * (-0.020 * np.exp(-((zz - mouth) / 0.0065) ** 2) + 0.007 * np.exp(-((zz - mouth - 0.020) / 0.013) ** 2))
    y = y + np.sign(cs) * side * dy
    zz = zz + 0.050 * np.exp(-((x - .275) / .050) ** 2 - ((np.abs(y) - .115) / .032) ** 2) * (sn > 0) + 0.006 * fbm(x * 18, y * 18 + zz * 9, 4, seed=5) * (sn > 0)
    P = np.stack([x, y, zz], -1).reshape(-1, 3) * 1.12 @ rot((0, 1, 0), 0.13).T + [2.66, sway(3.0), 2.51]
    n, m = s.shape
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m), indexing="ij")
    j2 = (j + 1) % m
    dark = lip * np.exp(-((zz - mouth) / 0.008) ** 2) * (np.abs(cs) > 0.3)
    head = mesh_object(name + "head", P, np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + j2, i * m + j2], -1).reshape(-1, 4)[:, ::-1], mat, attrs={"dark": dark})
    E = Batch()
    for sd in (-1, 1):
        ball(E, np.array([.235, sd * .143, .098]) * 1.12 @ rot((0, 1, 0), 0.13).T + [2.66, sway(3.0), 2.51], 0.033)
    return [ob, head, C.build(name + "claws", claw), E.build(name + "eye", eye)]


def stego_close(name, mat, plate, claw, eye, step=0.18):
    """The shared Stegosaurus body with thin upright plates, bony spikes and hoof-like toes."""
    old = stegosaurus(name, mat, plate, eye, step)
    old[0].modifiers["fuse"].voxel_size = 0.024
    bpy.data.objects.remove(old[1])
    rows = [(3.05, 0, .86, .05, .05), (2.88, 0, .93, .10, .10), (2.62, 0, 1.0, .125, .14), (2.35, 0, 1.08, .12, .15), (1.95, 0, 1.24, .17, .22), (1.35, 0, 1.48, .33, .47),
            (0.55, 0, 1.78, .48, .68), (-0.35, 0, 2.02, .55, .78), (-1.15, 0, 2.08, .47, .66), (-1.85, 0, 1.92, .28, .41), (-2.8, 0, 1.66, .17, .24), (-3.8, 0, 1.5, .09, .12), (-4.6, 0, 1.45, .035, .045)]
    Q = crom(rows, 160)
    B, C = Batch(), Batch()
    out = np.array([[-.36, -.12], [-.56, .16], [-.55, .42], [-.33, .74], [-.05, 1.0], [.06, 1.0], [.32, .72], [.52, .40], [.52, .15], [.34, -.12]])
    ring = crom(np.concatenate([out, out[:3]]), 97)[8:88]
    m = len(ring)
    rad = np.linspace(0, 1, 15) ** 0.7
    rnd = np.random.default_rng(4)
    for i, t in enumerate(np.linspace(0.15, 0.82, 18)):
        c = np.array([np.interp(t * 159, np.arange(160), Q[:, j]) for j in range(5)])
        hgt = 0.13 + 0.74 * math.exp(-((t - 0.59) / 0.17) ** 2)
        wid = 0.15 + 0.58 * math.exp(-((t - 0.57) / 0.19) ** 2)
        sd = 1 if i % 2 else -1
        o = c[:3] + np.array([0, sd * (0.045 + 0.13 * c[3]), c[4] * 0.95])
        o[2] -= 0.02
        tilt, lean = sd * rnd.uniform(0.13, 0.22), rnd.uniform(-0.06, 0.06)
        mid = np.array([0.0, 0.42])
        for face in (-1, 1):
            q = mid + (ring - mid)[None] * rad[:, None, None]
            u, v = q[..., 0] * wid, q[..., 1] * hgt
            thick = face * (0.022 * np.sqrt(np.clip(1 - rad ** 4, 0, 1)))[:, None] * (1.5 - q[..., 1]) + 0.012 * np.sin(u * 14 + i) * (1 - rad[:, None] ** 3)
            x = -u - v * (0.16 + lean)
            P = np.stack([x, v * math.sin(tilt) + thick, v * math.cos(tilt)], -1) + o
            a, b = np.meshgrid(np.arange(len(rad) - 1), np.arange(m), indexing="ij")
            b2 = (b + 1) % m
            B.add(P.reshape(-1, 3), np.stack([a * m + b, (a + 1) * m + b, (a + 1) * m + b2, a * m + b2], -1).reshape(-1, 4)[:, ::-face], tone=(q[..., 1] * 0.8 + 0.3 * rad[:, None] ** 6).ravel())
    for x, sd in ((-3.72, 1), (-3.72, -1), (-4.18, 1), (-4.18, -1)):
        t = np.linspace(0, 1, 14)[:, None]
        path = np.array([x, sd * 0.03, 1.52]) + t * np.array([-0.24, sd * 0.62, 0.20]) + t ** 2 * np.array([-0.12, 0, 0.10])
        v, f, uv = tube(path, 0.060 * (1.03 - t[:, 0]) ** 0.75, 14)
        C.add(v, f, uv)
    for sd in (-1, 1):
        for x0, y0, r in ((-0.92 + step * sd * 1.5, .46 * sd, .185), (1.1 - step * sd * 1.4, .43 * sd, .145)):
            for w in (-0.55, 0.0, 0.55):
                claw_path((x0 + math.cos(w) * r * .72, y0 + math.sin(w) * r * .72, .075), (math.cos(w), math.sin(w), -.25), .12, .052, .03, C)
    v, f, uv = tube([(2.93, 0, .905), (3.02, 0, .868), (3.10, 0, .825)], [.075, .062, .02], 16)
    C.add(v, f, uv)
    return [old[0], B.build(name + "plates2", plate), C.build(name + "horn", claw), old[2]]


SKIN = material("skin", sauropod_hide)


def ground_at(x, y):
    return float(h1([x], [y])[0])


for i, (x, y, yaw, s, lift, sway, st) in enumerate([(12, 28, 197, 1.0, 0.10, 0.45, 0.45), (42, 58, 172, 0.92, 0.75, 0.8, -0.3), (-24, 56, -18, 0.86, -0.75, 0.6, 0.25), (3, 63, 188, 0.52, 0.2, 0.4, 0.4)]):
    group(f"sauro{i}", sauropod(f"sau{i}", SKIN, EYE, 40 + i, lift, sway, st, CLAW), (x, y, ground_at(x, y) - 0.13), D(yaw), s)
STEG = skin("stegskin", (0.150, 0.112, 0.055), (0.36, 0.285, 0.18), (0.062, 0.050, 0.026), 0.0, 42)
ALLO = skin("alloskin", (0.165, 0.092, 0.046), (0.42, 0.31, 0.20), (0.034, 0.022, 0.015), 0.9, 70)
SPIKE = material("spike", lambda g: g.bsdf(g.mix(g.noise(g.coord("Object"), 5, 7, 0.65), (0.10, 0.078, 0.055), (0.42, 0.34, 0.24)), 0.5))
group("stego", stego_close("ste", STEG, PLATE, SPIKE, EYE), (*STEGO, ground_at(*STEGO) - 0.02), D(38), 1.05)
group("allo", allosaurus("all", ALLO, CLAW, EYE), (*ALLO_AT, ground_at(*ALLO_AT) - 0.01), D(9), 1.0)


# ── Bones in river sand at c, a flood-borne trunk at b ──
def bone_mat(g):
    p = g.coord("Object")
    x, y, z = g.xyz(p)
    n, f = g.noise(p, 3.5, 9, 0.68), g.noise(g.vm("MULTIPLY", p, (1.5, 14, 14)), 3, 7, 0.7)
    c = g.mix(g.step(0.30, 0.70, n), (0.20, 0.135, 0.082), (0.52, 0.42, 0.295))
    c = g.mix(g.step(0.50, 0.66, f) * 0.7, c, (0.15, 0.10, 0.065))
    scores = g.attr("scored")
    c = g.mix(scores * 0.88, c, (0.060, 0.036, 0.021))
    soilz = g.step(0.10, 0.0, g.xyz(g.geo("Normal"))[2] + 0.25)
    c = g.mix(soilz * 0.5, c, (0.25, 0.18, 0.12))
    return g.bsdf(c, 0.82, g.bump(n * 0.4 + f * 0.4 , 0.8, 0.018))


BONE = material("bone", bone_mat)


def long_bone(name, L=1.42):
    """Thigh bone of a sauropod: straight flat shaft, round head on the inner side, two knuckles at the knee."""
    NT, NA = 640, 300
    t = np.linspace(0, 1, NT)
    a = np.linspace(0, 2 * np.pi, NA, endpoint=False)
    T, A = np.meshgrid(t, a, indexing="ij")
    w = 0.110 + 0.105 * np.exp(-(T / 0.15) ** 2) + 0.085 * np.exp(-((1 - T) / 0.13) ** 2)
    h = 0.075 + 0.035 * np.exp(-(T / 0.12) ** 2) + 0.070 * np.exp(-((1 - T) / 0.12) ** 2)
    end = np.sqrt(np.clip(1 - np.clip((0.045 - np.minimum(T, 1 - T)) / 0.045, 0, 1) ** 2, 0, 1)) * 0.97 + 0.03
    y = np.cos(A) * w * end + 0.075 * np.exp(-((T - 0.03) / 0.07) ** 2)
    z = np.sin(A) * h * end * (1 - 0.38 * np.exp(-((1 - T) / 0.10) ** 2) * np.exp(-(np.cos(A) / 0.28) ** 2))
    x = (T - 0.5) * L
    bump = 1 + 0.05 * fbm(x * 5, A * 1.2 + 3, 4, seed=61)
    y, z = y * bump, z * bump
    # Tooth marks: uneven, slightly bent grooves that a sideways pull of the jaw cut across the shaft, and two pits.
    cut, colour = np.zeros_like(x), np.zeros_like(x)
    for x0, y0, x1, y1, bow, wide, deep in ((-.115, -.090, -.055, .060, .014, .0085, .0075), (-.060, -.098, .005, .085, .018, .0120, .0110), (-.012, -.070, .030, .030, .010, .0070, .0055),
                                            (.062, -.100, .112, .050, .020, .0110, .0100), (.108, -.060, .150, .066, .012, .0075, .0060)):
        s = np.linspace(0, 1, 40)
        cx, cy = x0 + (x1 - x0) * s + bow * np.sin(s * math.pi), y0 + (y1 - y0) * s
        m = (z > 0) & (x > x0 - .05) & (x < x1 + .06)
        d = np.hypot(x[m][:, None] - cx, y[m][:, None] - cy) / (wide * (0.30 + 0.70 * np.sin(math.pi * np.clip(s, .02, .98) ** 0.7)))
        d = d.min(1)
        cut[m] = np.maximum(cut[m], deep * np.exp(-d ** 2.0)) - 0.10 * deep * np.exp(-((d - 2.1) / 0.5) ** 2)
        colour[m] = np.maximum(colour[m], np.exp(-(d * 1.05) ** 2))
    for px, py, wide, deep in ((.195, -.045, .0125, .013), (-.170, -.035, .0100, .010)):
        d = np.hypot((x - px) / wide, (y - py) / wide * 0.8)
        cut += np.where(z > 0, deep * np.exp(-d ** 3) - 0.12 * deep * np.exp(-((d - 1.7) / 0.4) ** 2), 0)
        colour = np.maximum(colour, np.where(z > 0, np.exp(-d ** 3), 0))
    rr = np.hypot(y, z) + 1e-6
    P = np.stack([x, y * (1 - cut / rr), z * (1 - cut / rr)], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(NT - 1), np.arange(NA), indexing="ij")
    k = (j + 1) % NA
    cap = [np.stack([np.zeros(NA - 2, int) + o, o + np.arange(1, NA - 1), o + np.arange(2, NA)], -1) for o in (0, (NT - 1) * NA)]
    return mesh_object(name, P, [np.stack([i * NA + j, i * NA + k, (i + 1) * NA + k, (i + 1) * NA + j], -1).reshape(-1, 4)] + cap, BONE, attrs={"scored": colour.ravel()})


def tail_bone(name, r, L):
    """A tail vertebra: a waisted drum with a spine on top and short side processes."""
    B = Batch()
    t = np.linspace(0, 1, 22)
    v, f, uv = tube(np.stack([(t - .5) * L, t * 0, t * 0], -1), r * (0.80 + 0.20 * np.abs(2 * t - 1) ** 2.2) * np.where((t < .02) | (t > .98), .93, 1), 28)
    B.add(v, f, uv)
    limb(B, [(0, 0, r * .6, r * .42), (-.02, 0, r * 1.35, r * .30), (-.06, 0, r * 2.2, r * .24), (-.08, 0, r * 2.7, r * .26)], 14, 12)
    for sd in (-1, 1):
        limb(B, [(0, sd * r * .6, r * .2, r * .34), (-.01, sd * r * 1.3, r * .25, r * .22), (-.03, sd * r * 1.7, r * .22, r * .12)], 10, 10)
        limb(B, [(L * .3, sd * r * .25, r * 1.05, r * .20), (L * .8, sd * r * .30, r * 1.35, r * .13)], 8, 8)
    return fuse(B.build(name, BONE), 0.012, 3)


def rib(name, L, seed):
    t = np.linspace(0, 1, 40)
    P = np.stack([(t - .5) * L, 0.30 * L * (1 - (2 * t - 1) ** 2) * (1 + 0.1 * seed), 0.05 * np.sin(t * 5 + seed)], -1)
    w = 0.036 * (1 - 0.35 * t) + 0.035 * np.exp(-(t / 0.06) ** 2)
    v, f, uv = tube(P, w, 16, squash=np.tile([1.0, 0.55], (40, 1)))
    return mesh_object(name, v, f, BONE, uv)


def lay(ob, x, y, up, rx, ry, rz):
    ob.location, ob.rotation_euler = (x, y, ground_at(x, y) + up), (D(rx), D(ry), D(rz))


bx, by, _ = BONES
lay(long_bone("femur"), bx - 0.05, by - 0.10, 0.015, 6, -3, 254)
for i, (dx, dy, up, rx, ry, rz, r) in enumerate([(0.75, 0.72, 0.03, 78, 8, 40, .135), (1.25, 0.10, -0.03, 128, 4, 120, .125), (0.55, -1.05, 0.015, 102, -6, 160, .115), (1.9, 0.85, -0.02, 70, 10, 210, .10), (1.75, -0.70, -0.02, 84, 14, 75, .095)]):
    lay(tail_bone(f"vert{i}", r, r * 1.35), bx + dx, by + dy, up, rx, ry, rz)
for i, (dx, dy, up, rx, ry, rz, L) in enumerate([(0.85, -0.35, 0.02, 4, -5, 70, 1.35), (1.15, 0.55, 0.015, -6, 4, 25, 1.15), (0.25, 1.15, 0.0, 5, 3, 150, 0.9)]):
    lay(rib(f"rib{i}", L, i), bx + dx, by + dy, up, rx, ry, rz)


def drift_log(name, L=9.5, r=0.44):
    """Trunk along z (like the living trees, so that the bark runs lengthwise): root flare below, a snapped top, broken branch stubs."""
    rnd = np.random.default_rng(8)
    B = Batch()
    t, a = np.meshgrid(np.linspace(0, 1, 260), np.linspace(0, 2 * np.pi, 132, endpoint=False), indexing="ij")
    jag = 0.55 * np.abs(perlin(71)(np.cos(a) * 3 + 5, np.sin(a) * 3)) + 0.35 * np.abs(perlin(72)(np.cos(a) * 9, np.sin(a) * 9 + 3))
    zz = t * L + jag * smooth(0.90, 1.0, t)
    rr = r * (1 - 0.22 * t) * (1 + np.exp(-t * L / 0.45) * (0.30 + 0.9 * fbm(np.cos(a) * 1.6 + 3, np.sin(a) * 1.6, 3, seed=76)))
    furrow = np.abs(perlin(73)(a * 6.5, zz * 0.9)) + 0.5 * np.abs(perlin(74)(a * 15, zz * 2.4))
    rr = rr * (1 + 0.055 * furrow + 0.03 * fbm(np.cos(a) * 2, zz * 0.7 + np.sin(a) * 2, 3, seed=75))
    rr = rr * (1 - 0.30 * smooth(0.93, 1.0, t))
    P = np.stack([rr * np.cos(a) + 0.10 * np.sin(zz * 0.5), rr * np.sin(a), zz], -1)
    n, m = t.shape
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m), indexing="ij")
    k = (j + 1) % m
    B.add(P.reshape(-1, 3), np.stack([i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j], -1).reshape(-1, 4), mat=0)
    for row, z0, flip in ((0, 0.10, True), (n - 1, L - 0.45, False)):  # bare wood at both ends
        c = np.array([[0.10 * math.sin(z0 * 0.5), 0, z0]])
        q = np.arange(m)
        f = np.stack([np.full(m, m), q, (q + 1) % m], -1)
        B.add(np.concatenate([P[row], c]), f[:, ::-1] if flip else f, mat=0 if flip else 1)
    for w in range(12):  # torn roots
        an = rnd.uniform(0, 6.283)
        d = np.array([math.cos(an), math.sin(an), 0])
        s = np.linspace(0, 1, 14)[:, None]
        LL = rnd.uniform(0.25, 0.95)
        v, f, uv = tube(d * 0.32 + s * d * LL + np.array([0, 0, 1.0]) * (rnd.uniform(0.0, 0.35) - 0.30 * s + 0.3 * s ** 2 * rnd.normal()) + 0.05 * np.sin(s * 9 + w) * np.array([-d[1], d[0], 0]), rnd.uniform(0.05, 0.13) * (1.05 - s[:, 0]) ** 0.8 + 0.008, 12)
        B.add(v, f, uv, mat=0)
    for w in range(11):  # branch stubs in whorls towards the top
        an, z0 = rnd.uniform(0, 6.28), L * rnd.uniform(0.50, 0.93)
        d = unit(np.array([math.cos(an), math.sin(an), 0.45]))
        s = np.linspace(0, 1, 10)[:, None]
        v, f, uv = tube(np.array([0.10 * math.sin(z0 * .5), 0, z0]) + d * (r * 0.5 + s * rnd.uniform(0.25, 1.0)), 0.060 * (1.0 - 0.45 * s[:, 0]) * rnd.uniform(0.7, 1.2), 10)
        B.add(v, f, uv, mat=0)
    return B.build(name, [BARK, WOOD])


WOOD = material("wood", lambda g: g.bsdf(g.mix(g.noise(g.vm("MULTIPLY", g.coord("Object"), (12, 12, 0.7)), 2, 7, 0.7), (0.17, 0.10, 0.055), (0.52, 0.37, 0.22)), 0.85,
                                         g.bump(g.noise(g.vm("MULTIPLY", g.coord("Object"), (16, 16, 0.8)), 2, 6), 0.8, 0.03)))
az = D(58)
root, tip = np.array([LOG[0] - 4.4 * math.cos(az), LOG[1] - 4.4 * math.sin(az)]), np.array([LOG[0] + 4.4 * math.cos(az), LOG[1] + 4.4 * math.sin(az)])
zr, zt = ground_at(*root) + 0.40, ground_at(*tip) + 0.17
lg = drift_log("driftlog")
lg.location = (*root, zr)
from mathutils import Vector
lg.rotation_euler = Vector((*(tip - root), zt - zr)).to_track_quat("Z", "Y").to_euler()
log("animals")

# Twigs and bark splinters that the last flood dropped around the trunk and near the standpoints.
def twig(name, seed):
    rnd = np.random.default_rng(seed)
    t = np.linspace(0, 1, 9)
    v, f, uv = tube(np.stack([t - .5, 0.07 * np.sin(t * 5 + seed), 0.02 * np.sin(t * 9)], -1), 0.030 * (1.1 - 0.7 * t), 6)
    B = Batch()
    B.add(v, f, uv)
    for q in range(3):
        o = np.array([rnd.uniform(-.3, .3), 0.02, 0.01])
        v, f, uv = tube(o + np.outer(np.linspace(0, 1, 5), [0.22, rnd.choice([-1, 1]) * 0.18, 0.05]), 0.013 * (1.1 - np.linspace(0, 1, 5)), 5)
        B.add(v, f, uv)
    return B.build(name, BARK, link=False)


twigs = collection("twg", [twig(f"w{i}", i) for i in range(4)])
cx, cy, sp, cnt = np.array([(*LOG, 2.4, 420), (15, 19, 3.2, 130), (*NODE_XY["c"], 3.0, 90), (*NODE_XY["d"], 3.0, 70)]).T
x = np.concatenate([rng.normal(a, b, int(n)) for a, b, n in zip(cx, sp, cnt)])
y = np.concatenate([rng.normal(a, b, int(n)) for a, b, n in zip(cy, sp, cnt)])
keep = ~np.any([np.hypot(x - px, y - py) < 0.6 for _, px, py, _ in TRACKS], axis=0) & (np.hypot(x - PAN[0], y - PAN[1]) > PAN[2])
keep &= ~np.any([np.hypot(x - px, y - py) < 1.1 for px, py in NODE_XY.values()], axis=0)
x, y = x[keep], y[keep]
put("twigs", twigs, x, y, rng.uniform(0.07, 0.42, len(x)) ** 1.15, rng.integers(0, 4, len(x)), 0.08, 0.0)

# Cones, dry sprays of needles and bark flakes: thick in the shade of the trees, thin in the open.
def litter_piece(name, seed):
    rnd = np.random.default_rng(seed)
    B = Batch()
    if seed < 2:  # a seed cone, 1 unit long
        t = np.linspace(0, 1, 12)
        B.add(*tube(np.stack([t - .5, t * 0, t * 0 + .22], -1), 0.26 * np.sin(math.pi * np.clip(t, .04, .97)) ** 0.7, 12))
        n = 90
        q, a = np.linspace(0.04, 0.95, n), np.arange(n) * 2.39996
        rad = np.stack([a * 0, np.cos(a), np.sin(a)], -1)
        o = np.stack([q - .5, q * 0, q * 0 + .22], -1) + rad * (0.24 * np.sin(math.pi * q) ** 0.7)[:, None]
        kites(B, o, unit(rad + [0.8, 0, 0]), np.stack([a * 0, -np.sin(a), np.cos(a)], -1), 0.20, 0.17, mat=0)
    else:
        t = np.linspace(0, 1, 8)
        P = np.stack([t - .5, 0.10 * np.sin(t * 4 + seed), 0.03 + 0.03 * np.sin(t * 7)], -1)
        B.add(*tube(P, 0.014 * (1.2 - t), 5))
        n = 56
        q = rnd.uniform(0, 1, n)
        o = np.stack([np.interp(q, t, P[:, i]) for i in range(3)], -1)
        d = unit(np.stack([np.full(n, .75), rnd.choice([-1, 1], n) * rnd.uniform(.4, 1, n), rnd.uniform(-.05, .30, n)], -1))
        kites(B, o, d, unit(np.cross(d, [0, 0, 1.0])), rnd.uniform(0.08, 0.26, n), 0.022, mat=0)
    return B.build(name, LITTER, link=False)


LITTER = material("litter", lambda g: g.bsdf(g.mix(g.rand(), (0.085, 0.048, 0.026), (0.330, 0.200, 0.095)), 0.85))
bits = collection("lit", [litter_piece(f"l{i}", i) for i in range(5)])
x1, y1 = spread(16000, 1.2, 42, 0.6)
r, q = 1.2 + 11 * rng.uniform(0, 1, 7000) ** 0.7, rng.uniform(0, 6.283, 7000)
x, y = np.concatenate([x1, NODE_XY["b"][0] + r * np.cos(q)]), np.concatenate([y1, NODE_XY["b"][1] + r * np.sin(q)])
keep = rng.uniform(0, 1, len(x)) < 0.035 + 0.75 * shade(x, y)
keep &= ~np.any([np.hypot(x - px, y - py) < 0.62 for _, px, py, _ in TRACKS], axis=0) & (np.hypot(x - PAN[0], y - PAN[1]) > PAN[2] * 1.05) & (np.hypot(x - BONES[0], y - BONES[1]) > 1.3)
keep &= np.abs(river(x, y)) > 9
x, y = x[keep], y[keep]
k = rng.choice(5, len(x), p=[.10, .08, .28, .28, .26])
log("litter", len(x))
put("litter", bits, x, y, np.where(k < 2, rng.uniform(0.07, 0.12, len(x)), rng.uniform(0.12, 0.32, len(x))), k, 0.10, 0.0)

sky_world(SUN_AZ, SUN_EL, strength=0.125, clouds=0.60, cloud_scale=0.55, seed=8.3, cloud_col=(1.05, 1.0, 0.95), shade_col=(0.50, 0.55, 0.64), horizon_haze=0.6, cloud_strength=1.0)
add_sun(SUN_AZ, SUN_EL, 4.8, (1, 0.90, 0.74))
eye = 1.65
NODES = {k: (x, y, ground_at(x, y) + eye, 0) for k, (x, y) in NODE_XY.items()}
log({k: tuple(round(v, 1) for v in n) for k, n in NODES.items()})
render(NODES, "jurassic", exposure=0.0, look="AgX - Medium High Contrast")
