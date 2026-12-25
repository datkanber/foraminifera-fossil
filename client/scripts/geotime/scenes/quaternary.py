# Quaternary: a glaciated mountain valley about 20 thousand years ago.
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa
import plants as P

reset()
SUN_AZ, SUN_EL = 282, 50  # up the valley (+y) is south: a June morning, about ten o’clock
SD = sun_dir(SUN_AZ, SUN_EL)
HAZE.update(color=(0.50, 0.63, 0.82), density=0.00012, sun=SD, glow=(1.0, 0.90, 0.76), strength=0.75)

SNOUT, LAKE = 262.0, 1.2
BED = (-4.6, 4.2)  # polished bedrock with scratches


def axis(y):
    return 230 * np.sin(y / 1250 + 0.5) - 230 * np.sin(0.5)


def w0(y):
    return 178 + 32 * np.sin(y / 620)


# side, place along the valley, how far up the wall it starts, height of its top
FANS = [(1, 150, 120, 74), (1, 420, 135, 88), (1, -120, 110, 66), (1, 760, 150, 120), (-1, 60, 118, 72), (-1, 330, 130, 84), (-1, -190, 112, 64), (-1, 620, 140, 104), (1, -420, 120, 70), (-1, -470, 120, 72)]
NODE_XY = [(0.0, 0.0), (-123.5, 128.0), (-55.0, 45.0), (-126.0, 60.0)]  # a, b, c, d; the walk is a-c-d-b
WALK = [(NODE_XY[0], NODE_XY[2]), (NODE_XY[2], NODE_XY[3]), (NODE_XY[3], NODE_XY[1])]


def off_walk(x, y):
    """Distance to the walking line, and the height of a dry gravel beach along it."""
    best = np.full(np.shape(x), 1e9)
    for (x0, y0), (x1, y1) in WALK:
        t = np.clip(((x - x0) * (x1 - x0) + (y - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2), 0, 1)
        best = np.minimum(best, np.hypot(x - x0 - t * (x1 - x0), y - y0 - t * (y1 - y0)))
    return best


BED_PLANE = [0.0, 0.0, 0.0]
FINE = [False]


def crests(x, y, octaves=7, gain=0.5, lac=2.03, seed=0):
    """Mountain ridges with straight flanks (ridged() makes needles)."""
    out, amp, norm, w = 0.0, 1.0, 0.0, 1.0
    for i in range(octaves):
        n = np.clip(1 - np.abs(perlin(seed + i)(x, y)) * 1.7, 0, 1)
        out = out + amp * n * w
        w = np.clip(n * 1.4, 0, 1)  # the valleys are smoother than the ridges
        norm += amp
        x, y, amp = x * lac + 31.7, y * lac + 5.3, amp * gain
    return out / norm


def front_edge(x, y):
    """How far down the valley the ice reaches."""
    out = SNOUT + 30 * fbm(x / 46, y * 0 + 3.0, 5, 0.6, seed=71) + 46 * ((x - axis(y)) / 170) ** 2
    if FINE[0]:  # buttresses that lean out of the calving front
        out = out + 7.0 * (ridged(x / 37, y * 0 + 1.0, 5, 0.62, seed=73) - 0.45) + 3.0 * fbm(x / 9, y * 0 + 7.0, 4, 0.6, seed=74)
    return out


def blocks(x, y, seed):
    """A broken face: every block has a number of its own (-0.5 to 0.5); and how far it is to the next crack."""
    q = np.random.default_rng(seed).uniform(0, 1, (64, 64, 3))
    ix, iy = np.floor(x).astype(int), np.floor(y).astype(int)
    first, second, own = np.full(x.shape, 9.0), np.full(x.shape, 9.0), np.zeros(x.shape)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            r = q[(ix + i) % 64, (iy + j) % 64]
            far = np.hypot(ix + i + r[..., 0] - x, iy + j + r[..., 1] - y)
            near = far < first
            second = np.where(near, first, np.minimum(second, far))
            own = np.where(near, r[..., 2] - 0.5, own)
            first = np.where(near, far, first)
    return own, second - first


def part(mask, f, *c, rest=0.0):
    """f only where it counts: most of the noise is needed on a part of the valley only."""
    out = np.full(np.shape(mask), rest, float)
    if mask.any():
        out[mask] = f(*[v[mask] for v in c])
    return out


def height(x, y):
    d0 = x - axis(y)
    side, d = np.sign(d0), np.abs(d0)
    wx, wy = fbm(x / 260, y / 260, 4, seed=101) * 90, fbm(x / 260 + 9, y / 260, 4, seed=105) * 90
    w = 178 + 32 * np.sin(y / 620) + 20 * fbm(y / 240, side * 3.0, 3, seed=5)
    s = np.clip((d - w) / 820, 0, None)
    c = np.clip(s, 0, 1)
    # U-shaped trough: flat floor, walls that steepen upward, gullies running downslope.
    v1, v2, wall = (y + wy) / 260, (d + wx) / 620 + side * 5, s > 0
    gully = part(wall, lambda a, b: ridged(a, b, 7, 0.46, seed=33), v1, v2)
    # Below the old ice surface the rock is ground smooth; frost has splintered only what stood above it.
    sharp = smooth(0.30, 0.62, s + 0.10 * fbm(x / 300, y / 300, 3, seed=37))
    broad = part(wall, lambda a, b: ridged(a, b, 2, 0.46, seed=33), v1, v2)
    gully = broad * (1 - sharp) * 0.75 + gully * sharp + 0.125 * (1 - sharp)
    peaks = part(s > 0.4, lambda a, b: crests(a, b, 8, 0.47, seed=20), (x + wx) / 1150, (y + wy) / 1150)
    z = 800 * c ** 1.5 + smooth(0.02, 0.4, s) * (gully - 0.5) * 190 * (0.35 + 0.8 * c)
    z += smooth(0.4, 1.2, s) * (peaks * 640 - 330)
    crags = part(wall & (sharp > 0), lambda a, b, a2, b2: fbm(a, b, 7, 0.55, seed=41) * 24 + (ridged(a2, b2, 5, 0.6, seed=47) - 0.4) * 9, (x + wx * 0.3) / 42, (y + wy * 0.3) / 42, x / 17, y / 17)
    z += smooth(0, 0.22, s) * (crags * sharp + (1 - sharp) * part(wall & (sharp < 1), lambda a, b: fbm(a / 95, b / 95, 4, 0.42, seed=43) * 15 + fbm(a / 14, b / 14, 5, 0.55, seed=44) * 1.6, x, y))
    # Scree: fans of fallen stones that lean against the foot of the walls.
    for sg, cy, ca, ch in FANS:
        px, py = axis(cy) + sg * (w0(cy) + ca), cy
        near = np.hypot(x - px, y - py) < (ch + 12) / 0.62
        if near.any():
            xn, yn = x[near], y[near]
            rib = 1 + 0.05 * np.sin(np.arctan2(yn - py, xn - px) * 9 + cy)
            z[near] = np.maximum(z[near], ch - 0.66 * np.hypot(xn - px, yn - py) * rib + fbm(xn / 5, yn / 5, 4, 0.55, seed=49) * 0.8)
    # The valley ends in a steep, curved headwall.
    head = smooth(2350, 3500, y + 420 * np.clip(d / 700, 0, 1.2) ** 2)
    z += head * (1 - smooth(0.25, 0.9, s)) * (470 + 520 * part(head > 0, lambda a, b: crests(a, b, 8, 0.48, seed=61), (x + wx) / 800, (y + wy) / 800))
    far = smooth(2600, 5200, np.hypot(x, y))
    z += far * (part(far > 0, lambda a, b: crests(a, b, 8, 0.48, seed=66), x / 1600, y / 1600) * 620 - 170)
    z += 20 * np.exp(-((d - w - 30) / 55) ** 2) * (0.7 + 0.8 * fbm(x / 60, y / 40, 4, seed=8))
    floor = 3.4 + part(s < 0.3, lambda a, b: fbm(a / 45, b / 45, 6, 0.5, seed=2) * 2.2 + fbm(a / 6, b / 6, 5, 0.55, seed=3) * 0.38, x, y)
    z += floor * (1 - smooth(0.0, 0.3, s))
    # Terminal moraine under the visitor, older ones around it, side moraines by the ice.
    u = d0 / 170
    lump = 1 + 0.55 * fbm(x / 24, y / 24, 6, seed=11)
    for yc, amp, wid in ((0, 8.0, 15), (-170, 5.0, 20), (52, 2.6, 9)):
        z += amp * np.exp(-((y - yc - 60 * u ** 2) / wid) ** 2) * (1 - smooth(0.8, 1.6, np.abs(u))) * lump
    z += smooth(120, 420, y) * 36 * np.exp(-((d - w - 30) / 17) ** 2) * lump
    basin = smooth(34, 80, y) * (1 - smooth(SNOUT + 30, SNOUT + 120, y)) * (1 - smooth(0.62, 0.98, np.abs(u)))
    z -= basin * 12.0
    ch = np.abs(fbm(x / 60 + 7, y / 210, 4, seed=14))
    z -= np.exp(-(ch / 0.12) ** 2) * (1 - smooth(-120, -50, y)) * (1 - smooth(0.6, 1.0, np.abs(u))) * 2.3
    dry = 1 - smooth(2.5, 11.0, off_walk(x, y) + 1.6 * fbm(x / 7, y / 7, 3, seed=97))
    z += dry * np.clip(LAKE + 1.0 + 0.5 * fbm(x / 9, y / 9, 3, seed=98) - z, 0, None)
    # Ice: a long broad tongue with a broken front, crevasses across and debris bands along the flow.
    prof = np.clip(1 - (d / (w + 60)) ** 6, 0, 1)
    t = np.clip((y - front_edge(x, y)) / 300, 0, None)
    ice = -7 + (31 * (1 - np.exp(-t * (70 if FINE[0] else 26))) + 31 * t + 1.1 * t ** 2) * prof ** 0.35
    on = t > 0
    cre = part(on, lambda a, b: ridged(a / 150 + 0.4 * np.sin(b / 60), (b + 20 * np.sin(a / 45)) / 12, 5, 0.6, seed=80), x, y, rest=1.0)
    ice += (cre - 0.5) * 9.0 * smooth(0.0, 0.06, t) + part(on, lambda a, b: fbm(a / 8, b / 6, 6, 0.62, seed=83), x, y) * 4.5 * smooth(0, 0.03, t)
    if FINE[0]:
        ice += part(on, lambda a, b: (ridged(a / 6.5, b / 4.5, 5, 0.6, seed=84) - 0.45) * 5.0 + fbm(a / 1.6, b / 1.3, 4, 0.6, seed=85) * 1.1, x, y) * smooth(0, 0.02, t) * (0.35 + 0.65 * np.exp(-t * 3))
    way = d0 + 9 * np.sin(y / 190) + part(on, lambda a, b: fbm(a / 14, b / 40, 4, 0.6, seed=87), x, y) * 7
    stripe = sum(k * np.exp(-((way - c0) / wd) ** 2) for c0, wd, k in ((-62, 7.5, 1.0), (22, 10.0, 1.0), (96, 6.0, 0.8))) * smooth(-0.02, 0.0, t)
    ice += stripe * 7.0 * smooth(0, 0.12, t)
    ice = np.where((t > 0) & (y < 3300), ice - 420 * smooth(2350, 3300, y), -99)
    is_ice = smooth(-0.3, 0.8, ice - z)
    z = np.maximum(z, ice)
    if not FINE[0]:  # leave room for the detailed mesh of the front
        z = z - 7.0 * is_ice * ((np.abs(x) < 196) & (y > SNOUT - 40) & (y < SNOUT + 236))
    band = ridged(d0 / 44 + 0.5 * fbm(y / 200, x * 0, 3, seed=88), y / 1600, 3, 0.5, seed=86)
    near = 1 - smooth(25, 60, np.minimum(np.hypot(x, y), off_walk(x, y)))
    z += part(near > 0, lambda a, b, c: c * (fbm(a / 0.9, b / 0.9, 6, 0.6, seed=90) * 0.13 + fbm(a / 3.6, b / 3.6, 3, 0.5, seed=91) * 0.22), x, y, near)
    # Whale-back of bedrock, planed smooth by the ice.
    e = np.exp(-(((x - BED[0]) / 2.5) ** 2 + ((y - BED[1]) / 4.2) ** 2))
    bed = smooth(0.355, 0.405, e + 0.07 * fbm(x / 0.7, y / 0.7, 5, seed=92))
    dome = BED_PLANE[0] + BED_PLANE[1] * (x - BED[0]) + BED_PLANE[2] * (y - BED[1]) + 1.25 * (e - 0.30) + 0.06 * fbm(x / 1.6, y / 4.2, 3, seed=95) + 0.035 * fbm((x + 0.05 * y) / 0.45, y / 9, 2, seed=96)
    if any(BED_PLANE):  # known only after the first call
        z += smooth(0.015, 0.10, e) * (np.minimum(z, dome + 0.04 + 1.6 * np.clip(0.40 - e, 0, 1)) - z)  # the ground runs out on the rock, there is no bank
    z = z * (1 - bed) + dome * bed
    rim = smooth(0.70, 0.97, d / (w + 34) + 0.10 * fbm(x / 30, y / 60, 4, seed=89))  # stones from the walls lie along the edge of the ice
    return z, {"ice": is_ice, "rim": rim, "crev": np.clip(1.2 - cre * 1.4, 0, 1), "band": band, "stripe": stripe, "bed": bed, "sharp": sharp * wall}


def rock_color(g, p, scale=1.0):
    n = g.noise(p, 0.9 * scale, 10, 0.62)
    fine = g.noise(p, 14 * scale, 6, 0.7)
    c = g.ramp(n, (0.25, (0.10, 0.095, 0.09)), (0.5, (0.23, 0.215, 0.20)), (0.75, (0.40, 0.375, 0.345)))
    return g.mix(g.step(0.5, 0.72, fine) * 0.5, c, (0.52, 0.50, 0.47)), n, fine


def ground(g):
    p = g.pos()
    x, y, z = g.xyz(p)
    ice, crev, bed = g.attr("ice"), g.attr("crev"), g.attr("bed")
    nz = g.xyz(g.geo("Normal"))[2]
    big = g.noise(p, 0.012, 8, 0.6)
    rc, n, fine = rock_color(g, p, 0.12)
    rc = g.mix(g.step(50, 190, z) * 0.5, rc, (0.085, 0.080, 0.076))
    strata = g.noise(g.vec(x * 0.010, y * 0.010, z * 0.035 + x * 0.006), 1.0, 9, 0.68)
    rc = g.mix(g.step(0.42, 0.60, strata) * 0.6, rc, (0.135, 0.115, 0.10))
    rc = g.mix(g.step(0.55, 0.70, g.noise(p, 0.05, 8, 0.7)) * 0.5, rc, (0.36, 0.31, 0.26))
    rc = g.mix(g.attr("sharp") * g.step(60, 200, z) * 0.6, rc, (0.070, 0.062, 0.056))
    silt = g.ramp(g.noise(p, 1.3, 12, 0.72), (0.30, (0.085, 0.077, 0.068)), (0.52, (0.185, 0.17, 0.15)), (0.75, (0.30, 0.28, 0.25)))
    damp = g.step(0.44, 0.62, g.noise(p, 0.33, 9, 0.68))
    silt = g.mix(damp * 0.6, silt, (0.085, 0.066, 0.050))
    silt = g.mix(g.step(0.56, 0.70, g.noise(p, 0.55, 8, 0.7)) * 0.45, silt, (0.34, 0.285, 0.225))
    grit = g.noise(p, 55, 4, 0.8)
    silt = g.mix(g.step(0.5, 0.72, grit) * 0.6, silt, (0.40, 0.38, 0.35))
    moss = g.mix(g.noise(p, 2.7, 7, 0.7), (0.075, 0.072, 0.022), (0.20, 0.155, 0.055))
    mm = g.step(0.50, 0.60, g.noise(p, 0.20, 10, 0.7)) * g.step(0.80, 0.95, nz) * (1 - g.step(40, 130, z))
    soil = g.mix(mm * 0.85, silt, moss)
    base = g.mix(g.step(0.88, 0.66, nz), soil, rc)
    line = 120 + (big - 0.5) * 380
    above = g.attr("sharp")
    rough_ = g.noise(p, 0.05, 11, 0.70)
    cover = g.step(-45, 60, z - line) * g.step(0.49, 0.59, nz - (1 - above) * 0.10 + (rough_ - 0.5) * 0.60)
    ledge = g.step(0.545, 0.585, g.noise(g.vec(x * 0.016, y * 0.016, z * 0.055), 1.0, 9, 0.66)) * g.step(0.20, 0.34, nz + (rough_ - 0.5) * 0.5)
    cover = g.m("MAXIMUM", cover, ledge * g.step(-20, 90, z - line))  # snow lies on the ledges of the steep faces
    patch = g.step(0.61, 0.66, g.noise(p, 0.06, 9, 0.6)) * g.step(0.86, 0.97, nz)
    snow = g.m("MAXIMUM", cover, patch * 0.95)
    col = g.mix(snow, base, (0.86, 0.90, 0.95))
    # Polished, scratched bedrock.
    scr = g.noise(g.vec(x * 26 + y * 1.2, y * 0.35, 0), 1.0, 6, 0.8)
    pol = g.mix(g.noise(p, 1.4, 8, 0.6), (0.130, 0.120, 0.108), (0.270, 0.248, 0.220))
    groove = g.noise(g.vec(x * 6 + y * 0.30, y * 0.10, 0), 1.0, 4, 0.6)
    pol = g.mix(g.step(0.56, 0.42, groove) * 0.55, pol, (0.085, 0.076, 0.066))
    pol = g.mix(g.step(0.56, 0.66, scr) * 0.8, pol, (0.50, 0.475, 0.44))
    pol = g.mix(g.step(0.42, 0.33, scr) * 0.6, pol, (0.070, 0.063, 0.056))
    col = g.mix(bed, col, pol)
    dirt = g.step(0.42, 0.66, g.attr("band")) * g.step(0.30, 0.55, g.noise(p, 0.05, 9, 0.7) + 0.08)
    dirt = g.m("MAXIMUM", dirt, g.step(0.35, 0.75, g.attr("rim") + (g.noise(p, 0.12, 8, 0.7) - 0.5) * 0.7))
    blk = g.attr("blk")
    steep = g.step(0.70, 0.35, nz)
    fresh = g.step(0.40, 0.60, g.noise(g.vec(x * 0.085, y * 0.085, z * 0.13), 1.0, 5, 0.6) + blk * 0.7)
    icec = g.mix(crev * crev * (1 - steep * 0.75 * (1 - fresh)), (0.76, 0.83, 0.87), (0.16, 0.41, 0.57))
    icec = g.mix(steep * g.step(0.02, 0.32, blk) * 0.45, icec, (0.86, 0.91, 0.94))
    icec = g.mix(steep * g.step(-0.02, -0.34, blk) * 0.45, icec, (0.30, 0.52, 0.66))
    layer = g.noise(g.vec(x * 0.035, y * 0.035, z * 0.85 + x * 0.05), 1.0, 6, 0.62)
    icec = g.mix(steep * g.step(0.53, 0.66, layer) * 0.45, icec, (0.33, 0.38, 0.41))
    icec = g.mix(steep * g.step(LAKE + 2.4, LAKE + 0.5, z) * 0.6, icec, (0.09, 0.27, 0.39))
    icec = g.mix(g.step(35, 90, z) * 0.7, icec, (0.88, 0.92, 0.96))
    icec = g.mix(g.step(0.45, 0.7, g.noise(p, 0.16, 9, 0.7)) * 0.35, icec, (0.42, 0.40, 0.38))
    icec = g.mix(dirt * 0.82, icec, (0.16, 0.145, 0.13))
    stones = g.step(0.38, 0.62, g.attr("stripe") + (g.noise(p, 0.35, 8, 0.7) - 0.5) * 0.8)
    icec = g.mix(stones * 0.93 * (1 - steep * 0.42), icec, g.mix(g.noise(p, 1.1, 6, 0.8), (0.055, 0.048, 0.042), (0.21, 0.185, 0.16)))
    col = g.mix(ice, col, icec)
    wet = g.step(LAKE + 1.1, LAKE + 0.1, z) * (1 - ice)
    col = g.mix(wet * 0.6, col, (0.05, 0.047, 0.042))
    h = n * 0.5 + fine * 0.3 + grit * 0.10
    nrm = g.bump(h, g.m("SUBTRACT", 0.8, bed * 0.55), 0.10)
    nrm = g.bump(scr * bed, 0.55, 0.012, nrm)
    rough = g.m("SUBTRACT", 0.92, ice * 0.5 + wet * 0.45 + bed * 0.14)
    return g.bsdf(col, rough, nrm)


def stone(g, snowy=1.0):
    p = g.coord("Object")
    r = g.rand()
    q = g.vm("ADD", p, g.vec(r * 50, r * 31, r * 77))
    n = g.noise(q, 1.6, 9, 0.6)
    speck = g.noise(q, 38, 3, 0.7)
    c = g.ramp(n, (0.28, (0.17, 0.16, 0.15)), (0.55, (0.34, 0.325, 0.31)), (0.8, (0.50, 0.48, 0.45)))
    c = g.mix(r * 0.55, c, (0.20, 0.175, 0.155))
    c = g.mix(g.step(0.56, 0.64, speck) * 0.5, c, (0.07, 0.07, 0.072))
    lich = g.step(0.60, 0.67, g.noise(q, 3.3, 8, 0.65))
    c = g.mix(lich * 0.55, c, g.mix(g.step(0.4, 0.6, g.noise(q, 1.1, 2)), (0.36, 0.33, 0.12), (0.52, 0.53, 0.47)))
    nz = g.xyz(g.geo("Normal"))[2]
    sn = g.step(0.80, 0.93, nz + (g.noise(q, 2.4, 6) - 0.5) * 0.5) * g.step(0.55, 0.8, r)
    c = g.mix(sn * snowy, c, (0.88, 0.91, 0.95))
    return g.bsdf(c, 0.86, g.bump(n * 0.7 + speck * 0.12, 0.7, 0.08))


def erratic(g):
    """The big boulder: polished face with parallel scratches."""
    p = g.coord("Object")
    x, y, z = g.xyz(p)
    n = g.noise(p, 1.8, 9, 0.6)
    speck = g.noise(p, 46, 3, 0.7)
    c = g.ramp(n, (0.3, (0.095, 0.088, 0.080)), (0.52, (0.20, 0.188, 0.172)), (0.78, (0.33, 0.31, 0.285)))
    c = g.mix(g.step(0.55, 0.63, speck) * 0.55, c, (0.08, 0.08, 0.082))
    scr = g.noise(g.vec(x * 0.9 + y * 0.22, y * 34 - x * 7, z * 34), 1.0, 5, 0.75)
    line = g.step(0.60, 0.70, scr)
    c = g.mix(line * 0.5, c, (0.46, 0.44, 0.41))
    c = g.mix(g.step(0.58, 0.66, g.noise(p, 2.6, 8, 0.7)) * 0.6, c, (0.27, 0.27, 0.17))
    return g.bsdf(c, 0.62, g.bump(n * 0.35 + speck * 0.05 - line * 0.35, 0.8, 0.05))


def water(g):
    p = g.pos()
    w1 = g.noise(g.vm("MULTIPLY", p, (1.0, 0.45, 1)), 1.4, 6, 0.55)
    w2 = g.noise(p, 0.11, 4, 0.5)
    col = g.mix(w2, (0.10, 0.30, 0.31), (0.16, 0.39, 0.39))
    return g.bsdf(col, 0.06, g.bump(w1, 0.10, 0.06), Specular_IOR_Level=0.6)


# Fit the hump to the slope around it (sampled outside the hump itself).
_a = np.linspace(0, 2 * np.pi, 60, endpoint=False)
_x, _y = BED[0] + 3.9 * np.cos(_a), BED[1] + 6.4 * np.sin(_a)
_z = height(_x[None], _y[None])[0][0]
BED_PLANE[:] = np.linalg.lstsq(np.stack([np.ones(60), _x - BED[0], _y - BED[1]], -1), _z, rcond=None)[0].tolist()
log("bedrock plane", [round(v, 2) for v in BED_PLANE])

M_GROUND, M_STONE = material("ground", ground), material("stone", stone)


def far_ground(x, y):
    """The rings are fine only around a: under the other standpoints they make room for discs of their own."""
    z, attrs = height(x, y)
    return z - 0.9 * (1 - smooth(12.0, 15.0, np.min([np.hypot(x - nx, y - ny) for nx, ny in NODE_XY[1:]], 0))), attrs


def disc(nx, ny):
    def f(x, y):
        z, attrs = height(x, y)
        return z - 0.9 * smooth(15.0, 18.0, np.hypot(x - nx, y - ny)), attrs
    return f


polar_terrain("valley", far_ground, M_GROUND, r1=9000, nr=arg("nr", 700), nt=arg("nt", 1500))
for k, (nx, ny) in zip("bcd", NODE_XY[1:]):
    polar_terrain("ground_" + k, disc(nx, ny), M_GROUND, r1=18.0, nr=230, nt=600, center=(nx, ny))
FINE[0] = True
cols = np.linspace(-200, 200, arg("fx", 900))
edge = np.full(len(cols), SNOUT)
for _ in range(8):
    edge = front_edge(cols, edge)
rows = np.concatenate([[-1.0, -0.5], 14 * np.linspace(0, 1, arg("fy", 180)) ** 1.5, np.linspace(14, 240, arg("ft", 420))[1:]])  # many on the steep face
gx, gy = np.broadcast_to(cols, (len(rows), len(cols))).copy(), rows[:, None] + edge
gz, ga = height(gx, gy)
FINE[0] = False
# Blocks have broken out of the face: push it to and fro, each block by its own amount.
bend = 0.5 * fbm(gx / 11, gz / 11, 3, seed=76)
own1, gap1 = blocks(gx / 11 + bend, gz / 8.5 + 0.35 * bend + 0.06 * gx, 5)
own2, gap2 = blocks(gx / 4.2 + bend, gz / 3.1 - bend, 6)
face = (1 - smooth(8, 20, rows))[:, None] * ga["ice"]
crack = np.maximum(1 - gap1 / 0.10, 0) * 1.2 + np.maximum(1 - gap2 / 0.12, 0) * 0.5
gy = gy - face * (own1 * 8.0 + own2 * 2.6 - crack + fbm(gx / 1.7, gz / 1.4, 4, 0.6, seed=77) * 0.6)
ga["blk"] = (own1 * 0.6 + own2 * 0.4) * face
m, k = gx.shape
i, j = np.meshgrid(np.arange(m - 1), np.arange(k - 1), indexing="ij")
quads = np.stack([i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j], -1).reshape(-1, 4)
quads = quads[(ga["ice"].ravel()[quads] > 0.02).any(1)]
mesh_object("front", np.stack([gx, gy, gz], -1).reshape(-1, 3), quads, M_GROUND, attrs={a: v.ravel() for a, v in ga.items()})
log("terrain")

wv = np.array([[-700, -2600, 0], [700, -2600, 0], [700, 700, 0], [-700, 700, 0]], float)
wv[:, 2] = LAKE
mesh_object("water", wv, np.array([[0, 1, 2, 3]]), material("water", water))

rng = np.random.default_rng(7)
col = rock_variants(9, M_STONE, seed=3)
gravel = rock_variants(7, material("gravel", lambda g: stone(g, 0.0)), seed=8, detail=3, prefix="gravel")


def h1(x, y):
    return height(np.asarray(x, float)[None], np.asarray(y, float)[None])[0][0]


HEROES = [(5.4, 6.4, 3.3), (-120.6, 53.6, 4.2), (-50.6, 51.4, 3.2)]  # keep big stones out of these places


def rocks(n, rmax, smin, smax, power, name, rmin=1.4, about=(0, 0)):
    r = rmin + (rmax - rmin) * rng.uniform(0, 1, n) ** 0.62
    a = rng.uniform(0, 2 * np.pi, n)
    x, y = about[0] + r * np.cos(a), about[1] + r * np.sin(a)
    s = smin + (smax - smin) * rng.uniform(0, 1, n) ** power
    clump = fbm(x / 9, y / 9, 3, seed=55)
    keep = (clump > -0.12) | (rng.uniform(0, 1, n) < (0.9 if name.startswith("beach") else 0.42))
    for nx, ny in NODE_XY:
        keep &= (np.hypot(x - nx, y - ny) > s * 1.6 + 0.9) | (s < 0.05)
    keep &= (((x - BED[0]) / 2.5) ** 2 + ((y - BED[1]) / 4.2) ** 2 > 1.05) | ((s < 0.03) & (rng.uniform(0, 1, n) < 0.06))
    keep &= (off_walk(x, y) > s * 1.5 + 0.6) | (s < 0.16)
    for hx, hy, hr in HEROES:
        keep &= (np.hypot(x - hx, y - hy) > hr) | (s < 0.2)
    x, y, s = x[keep], y[keep], s[keep]
    z = h1(x, y)
    ok = z > LAKE - 0.4
    x, y, s, z = x[ok], y[ok], s[ok], z[ok]
    m = len(x)
    small = smax < 0.2
    scatter(name, gravel if small else col, np.stack([x, y, z - s * 0.12], -1),
            np.stack([rng.uniform(-0.35, 0.35, m), rng.uniform(-0.35, 0.35, m), rng.uniform(0, 6.28, m)], -1), s, rng.integers(0, 7 if small else 9, m))


for k, (nx, ny) in enumerate(NODE_XY):
    rocks(28000, 9, 0.008, 0.045, 1.6, f"gravel{k}", 0.1, (nx, ny))
    rocks(12000, 34, 0.025, 0.11, 2.2, f"pebbles{k}", 0.4, (nx, ny))
    rocks(4200, 90, 0.07, 0.46, 2.5, f"cobbles{k}", 1.4, (nx, ny))
keep_rng, rng = rng, np.random.default_rng(77)
for i, (cx, cy) in enumerate(((-121.6, 124.6), (-126.5, 131.0), (-119.6, 130.4), (-127.5, 125.5))):  # the bare beach at b
    rocks(2600, 5, 0.015, 0.13, 2.0, f"beach{i}", 0.05, (cx, cy))
    rocks(60, 6, 0.10, 0.34, 2.0, f"beachstones{i}", 0.3, (cx, cy))
rng = keep_rng
rocks(900, 330, 0.3, 1.7, 4.0, "boulders", 6)

big = rock_variants(1, material("erratic", erratic), seed=23, detail=6, angular=1.0, prefix="erratic")
bx, by = 5.4, 6.4
scatter("erratic1", big, [[bx, by, h1([bx], [by])[0] + 0.75]], [[0.12, -0.1, 0.7]], [2.35], [0])

# Two angular blocks that fell from the wall, by standpoint d.
def fallen_rock(g):
    p = g.coord("Object")
    n = g.noise(p, 1.5, 10, 0.68)
    c = g.ramp(n, (0.30, (0.075, 0.068, 0.062)), (0.52, (0.175, 0.160, 0.145)), (0.75, (0.30, 0.275, 0.245)))
    c = g.mix(g.step(0.57, 0.64, g.noise(p, 3.4, 8, 0.7)) * 0.65, c, (0.30, 0.29, 0.14))  # lichen
    crack = g.step(0.030, 0.0, g.voronoi(g.vm("ADD", p, g.vec(n * 0.5, n * 0.3, 0)), 1.1, "DISTANCE_TO_EDGE"))
    c = g.mix(crack * 0.8, c, (0.03, 0.027, 0.024))
    return g.bsdf(c, 0.88, g.bump(n + g.noise(p, 9, 7, 0.7) * 0.35 - crack * 0.6, 0.9, 0.12))


fallen = rock_variants(3, material("fallen", fallen_rock), seed=57, detail=6, angular=1.0, prefix="fallen")
fx, fy, fs = np.array([-120.6, -117.6, -123.4]), np.array([53.6, 52.2, 49.6]), np.array([2.3, 1.2, 0.85])
scatter("blocks", fallen, np.stack([fx, fy, h1(fx, fy) + fs * 0.10], -1), [[0.1, 0.12, 2.6], [-0.4, 0.3, 2.2], [0.2, 0.5, 4.0]], fs, [0, 1, 2])

# Ice in the lake: about nine tenths of each floating piece lie under water, so only low tops show.
def ice_block(g):
    p = g.coord("Object")
    n = g.noise(p, 1.3, 7)
    layers = g.noise(g.vm("MULTIPLY", p, (0.5, 0.5, 5.0)), 1.6, 6, 0.6)
    c = g.mix(g.step(0.35, 0.65, n), (0.30, 0.60, 0.76), (0.80, 0.90, 0.95))
    c = g.mix(g.step(0.60, 0.72, layers) * 0.6, c, (0.33, 0.33, 0.32))
    c = g.mix(g.step(0.55, 0.9, g.xyz(g.geo("Normal"))[2]) * 0.6, c, (0.90, 0.94, 0.97))
    return g.bsdf(c, 0.28, g.bump(g.noise(p, 3, 8) + g.noise(p, 14, 4) * 0.25, 0.6, 0.15))


bcol = rock_variants(5, material("berg", ice_block), seed=31, detail=6, angular=0.9, prefix="berg")
n = 60
x, y = rng.uniform(-100, 95, n), 68 + 180 * rng.uniform(0, 1, n) ** 0.55
ok = (h1(x, y) < LAKE - 7) & (off_walk(x, y) > 16)
x, y = x[ok], y[ok]
s = 0.5 + 3.4 * rng.uniform(0, 1, len(x)) ** 2.2
x, y, s = np.append(x, [-37.0, -50.6, -48.2]), np.append(y, [81.0, 51.4, 53.4]), np.append(s, [3.6, 1.55, 0.6])
lift = np.where(np.arange(len(x)) < len(x) - 2, LAKE - 0.12 * s, h1(x, y) + s * 0.38)  # the last two are stranded
scatter("bergs", bcol, np.stack([x, y, lift], -1), np.stack([x * 0 + 0.12, x * 0, x], -1), s, np.append(rng.integers(0, 5, len(x) - 2), [2, 0]))

# Sparse steppe plants of the cold time: grey wormwood cushions and dry grass, away from the shore.
grey = P.leaf_mat("wormwood", (0.27, 0.285, 0.23), (0.60, 0.61, 0.52), glow=0.25)
straw = P.leaf_mat("steppe", (0.24, 0.20, 0.09), (0.56, 0.46, 0.24), glow=0.2)
wood = material("twig", lambda g: g.bsdf((0.11, 0.085, 0.06), 0.9))
tufts = []
for i in range(5):
    B, q = Batch(), np.random.default_rng(300 + i)
    if i < 3:  # low shrub: many thin upright shoots with fine leaves
        for k in range(60):
            a, lean = q.uniform(0, 6.28), q.uniform(0.05, 1.0)
            d = np.array([np.cos(a) * lean, np.sin(a) * lean, 1.0]); d /= np.linalg.norm(d)
            L = q.uniform(0.5, 1.0) * (1 - 0.35 * lean)
            t = np.linspace(0, 1, 5)[:, None]
            path = np.array([np.cos(a), np.sin(a), 0]) * 0.05 + d * t * L + np.array([0, 0, 0.12]) * t ** 2
            v, f, u = tube(path, np.linspace(0.011, 0.004, 5), 4)
            B.add(v, f, u, 0)
            P.leafy_axis(B, path[1], path[-1], q, per_m=130, length=0.12, width=0.016, angle=0.8, droop=0.1, tone=q.uniform(-0.2, 0.2))
        tufts.append(B.build(f"wormwood{i}", [wood, grey], link=False))
    else:
        for k in range(130):
            a, lean = q.uniform(0, 6.28), q.uniform(0.05, 0.75)
            d = np.array([[np.cos(a) * lean, np.sin(a) * lean, 1.0]])
            P.blades(B, np.array([[np.cos(a), np.sin(a), 0]]) * q.uniform(0, 0.12), d / np.linalg.norm(d), q.uniform(0.45, 1.0), 0.012, droop=0.6, tone=q.uniform(-0.2, 0.2))
        tufts.append(B.build(f"grass{i}", [wood, straw], link=False))
pcol = P.collection("tufts", tufts)
px, py, ps, pk = [np.array([-121.2, -122.9, -122.2, -120.0, -124.2, -118.6])], [np.array([57.0, 56.0, 55.4, 57.6, 52.6, 56.4])], [np.array([0.75, 0.6, 0.5, 0.5, 0.62, 0.55])], [np.array([0, 3, 1, 4, 2, 3])]
for cx, cy, n, R in ((-126, 56, 1500, 34), (0, 0, 1100, 45), (-55, 36, 450, 24), (-128, 124, 600, 28)):
    a, q = rng.uniform(0, 6.28, n), R * rng.uniform(0.05, 1, n) ** 0.6
    x, y = cx + q * np.cos(a), cy + q * np.sin(a)
    ok = (fbm(x / 6, y / 6, 3, seed=57) > 0.02) & (off_walk(x, y) > 1.3) & (h1(x, y) > LAKE + 1.3) & (((x - BED[0]) / 2.5) ** 2 + ((y - BED[1]) / 4.2) ** 2 > 1.3)
    for hx, hy, hr in HEROES[:2]:
        ok &= np.hypot(x - hx, y - hy) > hr * 0.8
    px.append(x[ok]), py.append(y[ok]), ps.append(rng.uniform(0.2, 0.62, ok.sum())), pk.append(rng.choice([0, 1, 2, 3, 3, 4, 4], ok.sum()))
px, py, ps, pk = map(np.concatenate, (px, py, ps, pk))
scatter("steppe", pcol, np.stack([px, py, h1(px, py) - 0.02], -1), np.stack([px * 0, px * 0, px * 7], -1), ps, pk)
log("scattered")

sky_world(SUN_AZ, SUN_EL, strength=0.095, clouds=0.42, cloud_scale=0.42, seed=3.7, cloud_col=(0.98, 0.97, 0.96), shade_col=(0.46, 0.53, 0.65),
          horizon_haze=0.55, cloud_strength=0.95)
add_sun(SUN_AZ, SUN_EL, 5.0, (1, 0.93, 0.83))

eye = 1.65
NODES = {k: (x, y, max(float(h1([x], [y])[0]), LAKE + 0.2) + eye, 0) for k, (x, y) in zip("abcd", NODE_XY)}
log({k: tuple(round(v, 1) for v in n) for k, n in NODES.items()})
render(NODES, "quaternary", exposure=0.0, look="AgX - Medium High Contrast")
