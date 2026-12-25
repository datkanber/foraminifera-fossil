# Late Ypresian (early Eocene): a warm, shallow shell-sand floor at Çayraz near Haymana, Türkiye, about 50 Ma.
# SCALE: 1 unit = 1 cm. The visitor is shrunk 100 times, so a 23 mm Nummulites is 2.3 units wide.
# Sizes: Tosquella & Serra-Kiel 1998 (Nummulites praelorioli B-form to 23 mm, 3-4 mm thick, A-form 3-4.8 mm, 1.3-1.8 thick;
# Assilina maior B-form 10-19 mm, 1.5-2.5 thick, A-form 4.5-8 mm).
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa

reset()
from sea import *  # noqa

SUN = (-82, 50)
PAL = ((0.030, 0.125, 0.165), (0.050, 0.235, 0.310), (0.085, 0.370, 0.450), (0.17, 0.56, 0.66), (0.36, 0.80, 0.84))
water_haze(PAL, visibility=40.0, sun=SUN, glow=(0.46, 0.86, 0.84))
from plants import kites, blades  # noqa
from mathutils import Matrix, Vector

rng = np.random.default_rng(50)
NXY = {"a": (0.0, 0.0), "b": (6.0, 5.5), "c": (-7.0, 5.0), "d": (-1.0, 14.0)}
HERO_A = (-0.35, 3.35)     # the large living Nummulites
HERO_B = (6.75, 8.35)      # the split shell
D = math.radians
TAU = 2 * np.pi


# ── Ground ──
def ground(x, y):
    w = fbm(x / 9, y / 9, 3, seed=31)
    z = 1.5 * fbm(x / 30, y / 30, 4, seed=30) * smooth(3, 22, np.hypot(x, y - 7))
    rip = np.sin((x * 0.42 + y * 0.90) / 7.5 * TAU + w * 4.5)  # low shell ripples, about eight centimetres apart
    z += 0.17 * rip * (0.4 + 0.6 * smooth(-0.2, 0.25, fbm(x / 13 + 5, y / 13, 2, seed=33)))
    z += smooth(22, 110, np.hypot(x, y - 7)) * (fbm(x / 34, y / 34, 4, seed=39) * 11 + 1.0)
    z += 0.10 * fbm(x / 1.3, y / 1.3, 4, 0.55, seed=37)
    z += 0.42 * np.exp(-((x - HERO_B[0] - 0.2) ** 2 + (y - HERO_B[1] - 0.3) ** 2) / 1.5)  # small mound under the split shell
    # A storm has scoured the shell bed north-east of d and left a step.
    dx, dy = x - NXY["d"][0], y - NXY["d"][1]
    rho, brg = np.hypot(dx, dy), np.degrees(np.arctan2(dx, dy))
    r0 = 4.1 + 0.7 * fbm(x / 2.6, y / 2.6, 3, seed=44) + 0.9 * smooth(20, 80, np.abs(brg - 42))
    on = smooth(-42, -8, brg) * smooth(112, 78, brg)
    z += 1.75 * on * smooth(r0 - 0.28, r0 + 0.42, rho) * smooth(26, 8, rho)
    return z


def g1(x, y):
    return ground(np.atleast_1d(np.asarray(x, float))[None], np.atleast_1d(np.asarray(y, float))[None])[0]


def sand(g):
    p = g.pos()
    n, f = g.noise(p, 0.5, 9, 0.62), g.noise(p, 11, 6, 0.75)
    c = g.ramp(n, (0.30, (0.34, 0.275, 0.185)), (0.5, (0.50, 0.425, 0.305)), (0.72, (0.66, 0.595, 0.46)))
    v = g.voronoi(p, 7.0)
    c = g.mix(g.step(0.55, 0.15, v) * 0.35, c, (0.74, 0.69, 0.56))
    c = g.mix(g.step(0.46, 0.34, f) * 0.6, c, (0.19, 0.145, 0.09))
    c = g.mix(g.step(0.52, 0.68, g.noise(p, 0.3, 8, 0.66)) * 0.40, c, (0.235, 0.235, 0.105))
    return g.bsdf(c, 0.92, g.bump(f * 0.5 + v * 0.45, 0.8, 0.05), Specular_IOR_Level=0.2)


polar_terrain("floor", ground, material("sand", sand), r0=0.12, r1=420, nr=560, nt=1000, center=(0, 7))
log("floor")


# ── Shell formulas ──
def worley(x, y, seed=0):
    """Distance to the nearest jittered grid point (cell size 1)."""
    ix, iy = np.floor(x), np.floor(y)
    best = np.full(x.shape, 9.0)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            cx, cy = ix + a, iy + b
            h1, h2 = np.sin(cx * 127.1 + cy * 311.7 + seed) * 43758.5453, np.sin(cx * 269.5 + cy * 183.3 + seed) * 43758.5453
            best = np.minimum(best, np.hypot(cx + 0.15 + 0.7 * (h1 - np.floor(h1)) - x, cy + 0.15 + 0.7 * (h2 - np.floor(h2)) - y))
    return best


class Spiral:
    """Planispiral coil S(w) = a w^p with septa; every length in shell radii."""

    def __init__(self, whorls, p=1.12, n0=14, n1=4.0, bend=0.9, R=0.965):
        self.W, self.p, self.a, self.n0, self.n1, self.bend = whorls, p, R / whorls ** p, n0, n1, bend

    def __call__(self, x, y):
        r, t = np.hypot(x, y) + 1e-6, np.arctan2(y, x) / TAU + 0.5
        u = (r / self.a) ** (1 / self.p) - t
        k = np.floor(u)
        s = np.maximum(k + t, 0.0)
        r_in, r_out = self.a * s ** self.p, self.a * (s + 1) ** self.p
        f = np.clip((r - r_in) / (r_out - r_in), 0, 1)
        q = self.n0 * s + self.n1 * s * s / 2 - self.bend * f ** 2.6
        q = q - np.floor(q)
        n = self.n0 + self.n1 * s
        wide = TAU * r / n
        hi = r_out - r_in
        return dict(r=r, s=s, f=f, hi=hi, wide=wide, cord=np.minimum(f, 1 - f) * hi, cordin=f * hi, sept=np.minimum(q, 1 - q) * wide, last=s + 1 > self.W)


def filaments(x, y, seed, meander=0.10, n=20, w=0.011):
    """Septal filaments: thin raised lines, radial near the centre, winding towards the edge; new ones join as the shell grows."""
    r = np.hypot(x, y) + 1e-6
    wx = meander * fbm(x * 3.2 + seed, y * 3.2, 3, seed=60) + 0.35 * meander * fbm(x * 11, y * 11 + seed, 2, seed=61)
    t = np.arctan2(y, x) + 0.9 * r ** 1.4 + wx / (r + 0.10) * smooth(0.05, 0.45, r) * 1.7
    out = np.zeros_like(r)
    for j in range(4):
        m = n * 2 ** j
        q = t / TAU * m + (0.5 if j else 0.0)
        d = np.abs(q - np.floor(q) - 0.5) * TAU * r / m
        begin = 0.16 * 2 ** j
        out = np.maximum(out, np.exp(-(d / w) ** 2) * smooth(begin * 0.75, begin * 1.1, r) * (1 if j else 1.0))
    return out * smooth(1.0, 0.95, r)


def lens(u, T, e=0.86):
    return 0.5 * T * np.clip(1 - u ** 2, 0, 1) ** e


def disc(name, mat, top, bot, nr=70, nt=260, wob=0.02, seed=0, link=False, bend=0.0):
    """Two height fields (top, bottom) over a unit circle; each returns z and a colour mask."""
    t = np.linspace(0, 1, nr)
    rr = 0.004 + 0.996 * (1 - (1 - t) ** 1.25)
    th = np.linspace(0, TAU, nt, endpoint=False)
    U, TH = np.meshgrid(rr, th, indexing="ij")
    X, Y = U * np.cos(TH), U * np.sin(TH)
    E = 1 + wob * smooth(0.5, 1, U) * (fbm(np.cos(TH) * 1.7 + seed, np.sin(TH) * 1.7, 3, seed=71) * 2.2 + 0.5 * fbm(np.cos(TH) * 8 + seed, np.sin(TH) * 8, 2, seed=72))
    vs, fs, msk = [], [], []
    warp = bend * (X * X - Y * Y) + bend * 0.8 * fbm(X * 1.6 + seed, Y * 1.6, 2, seed=73) * U
    base = 0
    for i, fn in enumerate((top, bot)):
        row = np.arange(nr) if i == 0 else np.unique(np.linspace(0, nr - 1, max(12, nr // 4)).astype(int))   # the underside needs fewer rings
        n = len(row)
        z, m = fn(X[row], Y[row])
        z = z * (1 if i == 0 else -1) + warp[row]
        vs += [np.stack([(X * E)[row], (Y * E)[row], z], -1).reshape(-1, 3), [[0, 0, z[0].mean()]]]
        msk += [m.ravel(), [m[0].mean()]]
        a, b = np.meshgrid(np.arange(n - 1), np.arange(nt), indexing="ij")
        c = (b + 1) % nt
        q = np.stack([a * nt + b, (a + 1) * nt + b, (a + 1) * nt + c, a * nt + c], -1).reshape(-1, 4)
        cc = np.arange(nt)
        tr = np.stack([np.full(nt, n * nt), cc, (cc + 1) % nt], -1)
        fs.append((q if i == 0 else q[:, ::-1]) + base)
        fs.append((tr if i == 0 else tr[:, ::-1]) + base)
        base += n * nt + 1
    quads, tris = np.concatenate([fs[0], fs[2]]), np.concatenate([fs[1], fs[3]])
    return mesh_object(name, np.concatenate(vs), [quads, tris], mat, attrs={"m": np.concatenate(msk)}, link=link)


def nummulites(T, seed, meander, gran=0.5, rel=0.010, n=20, w=0.012):
    def face(k):
        def fn(X, Y):
            u = np.hypot(X, Y)
            fil = filaments(X, Y, seed + k * 13.7, meander, n, w)
            g = np.exp(-(worley(X * 15 + seed, Y * 15, seed) / 0.30) ** 2) * smooth(0.85, 0.25, u) * gran
            wear = 0.35 + 0.65 * smooth(-0.35, 0.15, fbm(X * 2 + seed, Y * 2 + k, 3, seed=81))
            m = np.maximum(fil, g) * wear
            z = lens(u, T) * (1 + 0.05 * fbm(X * 2.5 + seed, Y * 2.5, 3, seed=82)) + rel * m * smooth(1.0, 0.9, u)
            return z, m
        return fn
    return face(0), face(1)


def assilina(T, seed, whorls=7.0, rel=0.016, gran=0.6):
    sp = Spiral(whorls, 1.18, 12, 5.0, 0.35, 0.94)

    def face(k):
        def fn(X, Y):
            u = np.hypot(X, Y)
            s = sp(X, Y if k == 0 else -Y)
            cord = np.exp(-(s["cord"] / 0.020) ** 2)
            bar = np.exp(-(s["sept"] / 0.011) ** 2) * smooth(0, 0.12, s["f"])
            bead = 0.6 + 0.4 * np.cos(s["f"] * 5 * TAU) * gran * smooth(0.75, 0.4, u)
            m = np.maximum(cord, bar * bead) * smooth(0.99, 0.93, u)
            m = np.maximum(m, np.exp(-(u / 0.10) ** 4) * 0.9)
            wear = 0.45 + 0.55 * smooth(-0.3, 0.1, fbm(X * 2 + seed, Y * 2 + k, 3, seed=83))
            z = 0.5 * T * (0.80 + 0.20 * smooth(0.75, 0.2, u)) * np.clip(1 - u ** 7, 0, 1) ** 0.55 + rel * m * wear
            return z, m * wear
        return fn
    return face(0), face(1)


def discocyclina(T, seed, umbo=0.06):
    def face(k):
        def fn(X, Y):
            u = np.hypot(X, Y)
            g = np.exp(-(worley(X * 34 + seed, Y * 34, seed + k) / 0.34) ** 2)
            ring = 0.5 + 0.5 * np.cos(u * 26 * TAU / 1.6 + fbm(X * 2, Y * 2 + seed, 2, seed=84) * 2)
            z = 0.5 * T * np.clip(1 - u ** 5, 0, 1) ** 0.6 + umbo * np.exp(-(u / 0.17) ** 2) + 0.005 * g + 0.002 * ring
            return z, g * 0.75 + ring * 0.2
        return fn
    return face(0), face(1)


def orbitolites(T, seed):
    def face(k):
        def fn(X, Y):
            u, t = np.hypot(X, Y), np.arctan2(Y, X)
            a = u * 21 + 0.25 * fbm(X * 2 + seed, Y * 2, 2, seed=85)
            i = np.floor(a)
            q = t / TAU * np.maximum(6, np.round(i * 6.28)) + 0.5 * (i % 2)
            fa, fq = np.abs(a - i - 0.5), np.abs(q - np.floor(q) - 0.5)
            pit = smooth(0.42, 0.20, fa) * smooth(0.42, 0.20, fq)
            ring = smooth(0.32, 0.5, fa)
            z = 0.5 * T * (0.72 + 0.28 * u ** 2) * np.clip(1 - u ** 12, 0, 1) ** 0.5 - 0.0045 * pit + 0.0055 * ring
            return z, np.clip(1 - pit * 0.9, 0, 1)
        return fn
    return face(0), face(1)


# ── Shell surfaces ──
def shellmat(name, dead=((0.33, 0.235, 0.135), (0.55, 0.43, 0.275), (0.74, 0.645, 0.47)), alive=None, fil=0.5):
    def build(g):
        p, m, r = g.coord("Object"), g.attr("m"), g.rand()
        q = g.vm("ADD", p, g.vec(r * 37.0, r * 91.0, r * 13.0))
        n, f = g.noise(q, 2.2, 7, 0.62), g.noise(q, 16, 5, 0.7)
        if alive:
            c = g.mix(g.step(0.32, 0.66, n), alive[0], alive[1])
            rim = g.step(0.80, 1.0, g.vm("LENGTH", g.vm("MULTIPLY", p, (1, 1, 0))))
            c = g.mix(g.step(0.45, 0.64, f) * 0.35, c, alive[2])
            c = g.mix(m * fil, c, alive[3])
            c = g.mix(rim * 0.55, c, alive[3])
            return g.bsdf(c, 0.40, g.bump(f + g.noise(q, 60, 3) * 0.4, 0.25, 0.012), Coat_Weight=0.35, Coat_Roughness=0.35, Subsurface_Weight=0.0)
        c = g.ramp(n * 0.55 + r * 0.48, (0.24, dead[0]), (0.50, dead[1]), (0.78, dead[2]))
        c = g.mix(g.step(0.55, 0.95, g.m("FRACT", r * 7.3)) * 0.70, c, (0.38, 0.205, 0.095))   # iron-stained ones
        c = g.mix(g.step(0.72, 0.97, g.m("FRACT", r * 13.7)) * 0.60, c, (0.27, 0.27, 0.245))     # grey ones
        c = g.mix(g.step(0.55, 0.70, g.noise(q, 1.6, 6, 0.65)) * 0.42, c, (0.225, 0.235, 0.10))   # thin film of algae
        c = g.mix(m * fil * 0.8, c, (0.84, 0.755, 0.58))
        c = g.mix((1 - m) * g.step(0.52, 0.36, f) * 0.5, c, (0.17, 0.13, 0.085))
        return g.bsdf(c, 0.72, g.bump(f * 0.7 + g.noise(q, 48, 4, 0.7) * 0.4, 0.45, 0.016), Specular_IOR_Level=0.35)
    return material(name, build)


OLIVE = ((0.115, 0.080, 0.022), (0.300, 0.215, 0.055), (0.055, 0.048, 0.016), (0.62, 0.50, 0.26))
GOLD = ((0.190, 0.115, 0.028), (0.400, 0.265, 0.075), (0.10, 0.065, 0.02), (0.70, 0.56, 0.32))
DEAD, LIVE, LIVE2 = shellmat("dead"), shellmat("live", alive=OLIVE), shellmat("live2", alive=GOLD)
PALE = shellmat("pale", ((0.47, 0.375, 0.25), (0.65, 0.555, 0.40), (0.79, 0.715, 0.57)), fil=0.35)

lib = bpy.data.collections.new("shells")
THICK, KIND = [], {}


def put(kind, faces, mat, thick, **kw):
    i = len(THICK)
    lib.objects.link(disc(f"s{i:02d}", mat, *faces, seed=i * 3.3, **kw))
    THICK.append(thick)
    KIND.setdefault(kind, []).append(i)


for i in range(4):
    put("numB", nummulites(0.33 + 0.02 * i, i * 5.1, 0.06 + 0.05 * i), DEAD, 0.34, nr=80, nt=340, wob=0.03)
put("numBlive", nummulites(0.34, 3.0, 0.13), LIVE, 0.34, nr=80, nt=340, wob=0.02)
for i in range(4):
    put("numA", nummulites(0.72 + 0.05 * i, 40 + i * 3.7, 0.05, 0.7, 0.020, 14, 0.026), DEAD, 0.76, nr=44, nt=170, wob=0.03)
put("numAlive", nummulites(0.74, 61.0, 0.05, 0.7, 0.020, 14, 0.026), LIVE2, 0.76, nr=44, nt=170)
for i in range(3):
    put("assB", assilina(0.23 + 0.02 * i, i * 7.7, 7.5 + i), DEAD, 0.24, nr=96, nt=420, wob=0.03, bend=0.02 * i)
put("assBlive", assilina(0.23, 9.0, 8.0), LIVE2, 0.24, nr=96, nt=420, wob=0.02)
for i in range(2):
    put("assA", assilina(0.45, 30 + i * 7.7, 4.5, 0.03, 0.3), DEAD, 0.45, nr=56, nt=220, wob=0.03)
for i in range(3):
    put("disco", discocyclina(0.075, i * 9.1), PALE if i else LIVE2, 0.08, nr=80, nt=330, wob=0.05, bend=0.05 + 0.03 * i)
for i in range(2):
    put("orbi", orbitolites(0.13, i * 4.3), PALE, 0.13, nr=90, nt=380, wob=0.04, bend=0.03)
log("shell library", sum(len(o.data.polygons) for o in lib.objects))


# ── Alveolina: a spindle coiled round its long axis; furrows run from tip to tip, tiny chamberlets cross them ──
def alveolina(name, mat, seed, L=1.0, fat=0.30, n=26, cut=None, nu=150, nt=520, link=False):
    """x is the long axis, length 2 L. cut: x where the shell is broken, showing the coils."""
    u = np.linspace(-1, cut if cut is not None else 1, nu)
    t = np.linspace(0, TAU, nt, endpoint=False)
    U, TH = np.meshgrid(u, t, indexing="ij")
    prof = fat * np.clip(1 - np.abs(U) ** 2.1, 0, 1) ** 0.72
    q = TH / TAU * n + 0.55 * np.sin(U * 2.2 + seed) + 0.10 * fbm(U * 3 + seed, np.cos(TH) * 2, 2, seed=91)
    groove = np.exp(-((np.abs(q - np.floor(q) - 0.5) * TAU * fat / n) / 0.0075) ** 2)
    c = U * 46
    rib = 0.5 + 0.5 * np.cos(c * TAU)
    R = prof * (1 + 0.03 * fbm(U * 2 + seed, np.sin(TH) * 1.3, 2, seed=92)) - (0.013 * groove + 0.0028 * rib) * smooth(1.0, 0.85, np.abs(U))
    B = Batch()
    V_ = np.stack([U * L, R * np.cos(TH), R * np.sin(TH)], -1).reshape(-1, 3)
    a, b = np.meshgrid(np.arange(nu - 1), np.arange(nt), indexing="ij")
    d = (b + 1) % nt
    B.add(V_, np.stack([a * nt + b, a * nt + d, (a + 1) * nt + d, (a + 1) * nt + b], -1).reshape(-1, 4), m=np.clip(1 - groove * 1.0 - rib * 0.18, 0, 1).ravel())
    if cut is not None:  # the broken face: tight coils, each with a row of tiny openings
        nr = 150
        k = np.linspace(0, 1, nr)[:, None]
        X2 = k * R[-1][None] * np.cos(t)[None]
        Y2 = k * R[-1][None] * np.sin(t)[None]
        rad = fat * (1 - abs(cut) ** 2.1) ** 0.72
        sp = Spiral(13, 1.0, 26, 3.5, 0.0, 0.985)
        s = sp(X2 / rad, Y2 / rad)
        pit = smooth(0.24, 0.40, np.minimum(s["f"], 1 - s["f"])) * smooth(0.16, 0.34, s["sept"] / s["wide"]) * smooth(0.10, 0.2, s["r"])
        XX = np.full_like(X2, cut * L) + 0.03 * fbm(X2 * 9 + seed, Y2 * 9, 3, seed=93) * smooth(1, 0.8, k) - 0.02 * pit
        a, b = np.meshgrid(np.arange(nr - 1), np.arange(nt), indexing="ij")
        d = (b + 1) % nt
        B.add(np.stack([XX, X2, Y2], -1).reshape(-1, 3), np.stack([a * nt + b, (a + 1) * nt + b, (a + 1) * nt + d, a * nt + d], -1).reshape(-1, 4), m=(1 - pit).ravel())
    ob = B.build(name, mat, link=link)
    return ob


PORC = shellmat("porcelain", ((0.52, 0.41, 0.27), (0.70, 0.60, 0.44), (0.83, 0.765, 0.63)), fil=0.35)
PLIVE = shellmat("porclive", alive=((0.330, 0.215, 0.085), (0.52, 0.375, 0.17), (0.20, 0.125, 0.045), (0.80, 0.70, 0.50)), fil=0.55)
alvs = bpy.data.collections.new("alvs")
for i in range(4):
    alvs.objects.link(alveolina(f"v{i:02d}", PLIVE if i == 3 else PORC, i * 2.7, 1.0, 0.27 + 0.045 * i, 22 + 2 * i, nu=100, nt=360))


# ── Laying the shells down one after another, each on what already lies there ──
CELL, X0, Y0 = 0.05, -20.0, -13.0
gx, gy = X0 + CELL * np.arange(int(40 / CELL)), Y0 + CELL * np.arange(int(42 / CELL))
GX, GY = np.meshgrid(gx, gy, indexing="ij")
H = ground(GX, GY)
SPOTS_KEEP = [(HERO_A[0], HERO_A[1], 1.25), (HERO_B[0], HERO_B[1], 1.5)]


def top(x, y):
    i, j = int(round((x - X0) / CELL)), int(round((y - Y0) / CELL))
    return float(H[i, j]) if 0 <= i < H.shape[0] and 0 <= j < H.shape[1] else float(g1(x, y)[0])


def euler(normal, spin):
    q = Vector((0, 0, 1)).rotation_difference(Vector(normal)).to_matrix() @ Matrix.Rotation(spin, 3, "Z")
    return tuple(q.to_euler())


PLACED = {k: [] for k in ("p", "r", "s", "i")}


def drop(x, y, R, idx, tilt=0.10, sink=0.35, max_slope=0.55):
    T = THICK[idx] * R
    i0, j0, n = int(round((x - X0) / CELL)), int(round((y - Y0) / CELL)), int(math.ceil(R / CELL))
    if i0 - n < 0 or j0 - n < 0 or i0 + n >= H.shape[0] or j0 + n >= H.shape[1]:
        z = float(g1(x, y)[0])
        nrm = (rng.normal(0, 0.15), rng.normal(0, 0.15), 1)
        P = (x, y, z + T * 0.1)
    else:
        sl = (slice(i0 - n, i0 + n + 1), slice(j0 - n, j0 + n + 1))
        ax, ay, h = GX[sl] - x, GY[sl] - y, H[sl]
        rr = np.hypot(ax, ay) / R
        on = rr < 0.92
        if on.sum() < 4:
            on = rr < 9
        A = np.stack([ax[on], ay[on], np.ones(on.sum())], 1)
        co = np.linalg.lstsq(A, h[on], rcond=None)[0]
        sx, sy = np.clip(co[0] + rng.normal(0, tilt), -max_slope, max_slope), np.clip(co[1] + rng.normal(0, tilt), -max_slope, max_slope)
        res = h - (sx * ax + sy * ay)
        for q in (0.80, 0.65, 0.50, 0.35):  # a large disc with much air below it sinks deeper into the pile
            zc = np.quantile(res[on], q) + T * (0.5 - sink)
            if R < 0.42 or (zc - 0.5 * T * np.sqrt(1 - rr[on] ** 2) - res[on] > 0.14).mean() < 0.35:
                break
        nrm, P = (-sx, -sy, 1), (x, y, zc)
        up = sx * ax + sy * ay + zc + 0.5 * T * np.sqrt(np.clip(1 - rr ** 2, 0, 1))
        H[sl] = np.where(rr < 1, np.maximum(h, up), h)
    PLACED["p"].append(P), PLACED["r"].append(euler(nrm, rng.uniform(0, TAU))), PLACED["s"].append(R), PLACED["i"].append(idx)


def pick(kind):
    return int(rng.choice(KIND[kind]))


def zone(x, y):
    """0 = sheltered patch round c (spindles, discs, algae), 1 = shell pavement; second value: how much Discocyclina (towards d)."""
    c = np.hypot(x + 10.0, y - 6.0)
    return smooth(4.0, 8.0, c + 1.5 * fbm(np.array([[x / 3.0]]), np.array([[y / 3.0]]), 2, seed=95)[0, 0]), smooth(8, 15, y) * smooth(-9, -3, x)


def allowed(x, y, R):
    return all(math.hypot(x - a, y - b) > r + 0.6 * R for a, b, r in SPOTS_KEEP) and all(math.hypot(x - a, y - b) > 0.55 + R for a, b in NXY.values() if R > 0.5)


count = 0
for phase, tries in ((0, 900), (1, 5200), (2, 5200), (3, 520)):
    for _ in range(int(tries)):
        r, a = 19.5 * rng.uniform(0, 1) ** 0.62, rng.uniform(0, TAU)
        x, y = r * math.cos(a), 7 + r * math.sin(a)
        paved, deep = zone(x, y)
        clump = fbm(np.array([[x / 2.6]]), np.array([[y / 2.6]]), 3, seed=96)[0, 0]
        if rng.uniform() > paved * 0.92 + 0.13 or (phase in (1, 2) and clump < -0.16 and rng.uniform() < 0.8):
            continue
        u = rng.uniform()
        if phase in (0, 3):  # the few large ones (sexual generation)
            if u < 0.30 * deep + 0.03:
                kind, R = "disco", rng.uniform(0.35, 0.85)
            elif u < 0.62:
                kind, R = "numB", rng.uniform(0.40, 1.02)
            elif u < 0.66:
                kind, R = "numBlive", rng.uniform(0.4, 0.8)
            else:
                kind, R = ("assB" if rng.uniform() < 0.9 else "assBlive"), rng.uniform(0.50, 0.95)
        else:                # the many small ones (asexual generation)
            if u < 0.16 * deep + 0.02:
                kind, R = "disco", rng.uniform(0.15, 0.4)
            elif u < 0.72:
                kind, R = ("numA" if rng.uniform() < 0.93 else "numAlive"), rng.uniform(0.13, 0.25)
            else:
                kind, R = "assA", rng.uniform(0.20, 0.40)
        if not allowed(x, y, R):
            continue
        drop(x, y, R, pick(kind), tilt=0.10 if phase < 3 else 0.2)
log("laid", len(PLACED["s"]))
# Farther out the bed goes on, without the piling.
n = 17000
r, a = 17.5 + 62 * rng.uniform(0, 1, n) ** 1.7, rng.uniform(0, TAU, n)
x, y = r * np.cos(a), 7 + r * np.sin(a)
z = g1(x, y)
big = rng.uniform(0, 1, n) < 0.30
kinds = np.where(big, rng.choice(KIND["numB"] + KIND["assB"], n), rng.choice(KIND["numA"] + KIND["assA"], n))
R = np.where(big, rng.uniform(0.5, 1.1, n), rng.uniform(0.18, 0.42, n))
far_r = np.stack([rng.normal(0, 0.28, n), rng.normal(0, 0.28, n), rng.uniform(0, TAU, n)], -1)


# ── The bank at d: shells seen edge-on in the scoured step, all lying roughly flat ──
bank = {k: [] for k in ("p", "r", "s", "i")}
dx0, dy0 = NXY["d"]
for _ in range(4200):
    b = D(rng.uniform(-22, 96))
    rho = rng.uniform(2.6, 6.6)
    x, y = dx0 + rho * math.sin(b), dy0 + rho * math.cos(b)
    e = 0.06
    z0, z1, z2 = g1([x, x + e, x], [y, y, y + e])
    slope = math.hypot((z1 - z0) / e, (z2 - z0) / e)
    if slope < 0.75:
        continue
    if rng.uniform() < 0.34:
        kind, R = rng.choice(["numB", "assB", "assB", "disco"]), rng.uniform(0.35, 0.85)
    else:
        kind, R = rng.choice(["numA", "numA", "assA"]), rng.uniform(0.14, 0.34)
    inward = rng.uniform(0.35, 0.78) * R   # most of the disc stays buried
    x, y = x + inward * math.sin(b), y + inward * math.cos(b)
    bank["p"].append((x, y, z0)), bank["r"].append(euler((rng.normal(0, 0.10) - 0.05, rng.normal(0, 0.10) - 0.05, 1), rng.uniform(0, TAU))), bank["s"].append(R), bank["i"].append(pick(kind))
log("bank", len(bank["s"]))
scatter("bed", lib, np.concatenate([PLACED["p"], np.stack([x_ := r * np.cos(a), y_ := 7 + r * np.sin(a), z], -1), bank["p"]]),
        np.concatenate([PLACED["r"], far_r, bank["r"]]), np.concatenate([PLACED["s"], R_far := np.where(big, 0.8, 0.3) * 1.0 * rng.uniform(0.7, 1.35, n), bank["s"]]),
        np.concatenate([PLACED["i"], kinds, bank["i"]]).astype(int))


# ── Sand that has drifted between and over the shells ──
def soften(a, cells):
    k = np.exp(-0.5 * (np.arange(-3 * cells, 3 * cells + 1) / cells) ** 2)
    k /= k.sum()
    for ax_ in (0, 1):
        a = np.apply_along_axis(lambda v: np.convolve(np.pad(v, 3 * cells, mode="edge"), k, "valid"), ax_, a)
    return a


HS, G0 = soften(H, 8), ground(GX, GY)
steep = np.hypot(*np.gradient(soften(G0, 10), CELL))
edge_ = np.minimum(np.minimum(GX - gx[0], gx[-1] - GX), np.minimum(GY - gy[0], gy[-1] - GY))
DRIFT = (HS - 0.10 + 0.42 * fbm(GX / 2.4, GY / 2.4, 4, 0.55, seed=120) + 0.05 * fbm(GX / 0.5, GY / 0.5, 3, seed=121)
         - 0.9 * smooth(0.20, 0.42, steep) - 0.8 * smooth(2.5, 0.0, edge_))
for hx, hy, hr in SPOTS_KEEP:   # the two heroes stay free
    DRIFT = np.where(np.hypot(GX - hx, GY - hy) < hr + 0.6, np.minimum(DRIFT, G0 + 0.06), DRIFT)
DRIFT = soften(np.minimum(DRIFT, soften(H, 3) + 0.08), 2)
nx_, ny_ = DRIFT.shape
qi, qj = np.meshgrid(np.arange(nx_ - 1), np.arange(ny_ - 1), indexing="ij")
quads_ = np.stack([qi * ny_ + qj, (qi + 1) * ny_ + qj, (qi + 1) * ny_ + qj + 1, qi * ny_ + qj + 1], -1).reshape(-1, 4)
shown = (DRIFT > G0 - 0.02).ravel()[quads_].any(1)
mesh_object("drift", np.stack([GX, GY, DRIFT], -1).reshape(-1, 3), quads_[shown], bpy.data.materials["sand"])
log("drift", int(shown.sum()), "share above the shells", float((DRIFT > H).mean()))


# ── Alveolina round c: lying on the lime mud ──
def lay_spindle(x, y, half, idx, yaw=None, sink=0.25):
    yaw = rng.uniform(0, TAU) if yaw is None else yaw
    fat = (0.27 + 0.045 * idx) * half
    e = 0.6 * half
    c, s = math.cos(yaw), math.sin(yaw)
    za, zb, zc = top(x - e * c, y - e * s), top(x + e * c, y + e * s), top(x, y)
    pitch = -math.atan2(np.clip(zb - za, -0.5 * e, 0.5 * e), 2 * e)
    return (x, y, max(zc, 0.5 * (za + zb)) + fat * (1 - 2 * sink)), (rng.uniform(0, TAU), pitch, yaw), half, idx


sp = []
spots = [(-10.05, 6.60, 0.62, 3, 2.5), (-9.05, 7.35, 0.70, 2, 0.35), (-10.75, 7.75, 0.55, 0, 1.2), (-8.35, 7.75, 0.45, 1, 2.7), (-9.65, 8.15, 0.60, 1, 0.2)]
for x, y, h, i, yaw in spots:
    sp.append(lay_spindle(x, y, h, i, yaw))
tries = 0
while len(sp) < 430 and tries < 4000:
    tries += 1
    r, a = 7.8 * rng.uniform(0, 1) ** 0.6, rng.uniform(0, TAU)
    x, y = -10 + r * math.cos(a), 6.4 + r * math.sin(a)
    if any(math.hypot(x - p[0][0], y - p[0][1]) < 0.75 for p in sp[:6]) or math.hypot(x + 7, y - 5) < 0.8:
        continue
    sp.append(lay_spindle(x, y, rng.uniform(0.18, 0.62), int(rng.integers(0, 4))))
scatter("spindles", alvs, [p[0] for p in sp], [p[1] for p in sp], [p[2] for p in sp], [p[3] for p in sp])


def place(ob, loc, normal=None, spin=0.0, scale=1.0, euler_=None):
    ob.location, ob.scale = loc, (scale,) * 3
    ob.rotation_euler = euler_ if euler_ is not None else euler(normal, spin)
    return ob


# One spindle broken across, coils towards c.
bx, by = -8.75, 6.35
half = 0.78
place(alveolina("broken", PORC, 4.4, 1.0, 0.36, 26, cut=0.05, nu=130, nt=600, link=True), (bx - 0.35, by + 0.35, top(bx, by) + 0.24), euler_=(0.4, D(-14), D(-38)), scale=half)
# Orbitolites beside it, one leaning on a spindle.
for i, (x, y, R, nrm) in enumerate([(-7.75, 7.55, 0.72, (0.22, -0.66, 0.75)), (-10.6, 5.2, 0.62, (0.5, 0.1, 0.8)), (-9.9, 4.2, 0.5, (0.1, 0.1, 1)), (-6.4, 8.4, 0.5, (-0.1, -0.15, 1)), (-11.6, 6.6, 0.6, (0.4, -0.2, 0.8)), (-8.9, 3.0, 0.45, (0.05, 0.2, 1))]):
    k = math.sqrt(1 - (nrm[2] / np.linalg.norm(nrm)) ** 2)
    place(disc(f"orb{i}", PALE, *orbitolites(0.13, i * 2.1), nr=110, nt=520, wob=0.03, seed=i, bend=0.02, link=True), (x, y, top(x, y) + R * k * 0.86 + 0.03), nrm, i * 1.3, R)
log("spindles", len(sp))

# ── Hero a: a large living Nummulites leaning against the pile, fine threads around it ──
zb = float(g1(*HERO_A)[0])
hn = np.array([0.16, -0.78, 0.60])
hn /= np.linalg.norm(hn)
RA = 1.15
hz = zb + RA * math.sqrt(1 - hn[2] ** 2) - 0.10
place(disc("heroA", LIVE, *nummulites(0.33, 3.0, 0.15, 0.30, 0.0085, 20, 0.0085), nr=340, nt=1600, wob=0.015, seed=1.0, link=True), (*HERO_A, hz), hn, 0.4, RA)
for x, y, R, nrm, i in [(-0.95, 4.05, 0.85, (0.15, -0.35, 0.9), 1), (0.45, 4.15, 0.95, (-0.25, -0.40, 0.85), 11), (-0.2, 4.35, 0.8, (0.0, -0.5, 0.85), 2)]:  # what it leans on
    drop(x, y, R, i, 0.05)
    src = lib.objects[f"s{i:02d}"].copy()
    bpy.context.scene.collection.objects.link(src)
    place(src, (x, y, top(x, y) + 0.05), nrm, x * 3, R)

THREAD = material("thread", lambda g: g.mix_shader(0.55, g.node("ShaderNodeBsdfTransparent").outputs[0], g.emission((0.80, 0.92, 0.84), 0.85)))


def threads(name, center, normal, R, n, reach, w=0.0042, seed=0):
    """Pseudopods: they leave the rim, reach the ground and fork."""
    B, rg = Batch(), np.random.default_rng(seed)
    M = np.array(Matrix(Vector((0, 0, 1)).rotation_difference(Vector(normal)).to_matrix()))
    for _ in range(n):
        a = rg.uniform(0, TAU)
        rim = M @ (R * np.array([math.cos(a), math.sin(a), 0]))
        out = rim / R
        p = np.array(center) + rim * 0.985
        d = out + rg.normal(0, 0.25, 3)
        for branch in range(rg.integers(1, 4)):
            q, dd, pts = p.copy(), d + rg.normal(0, 0.22, 3), [p.copy()]
            L = reach * rg.uniform(0.35, 1.0)
            for s in range(16):
                dd = dd + rg.normal(0, 0.13, 3) + np.array([0, 0, -0.09])
                q = q + dd / np.linalg.norm(dd) * L / 16
                floor_ = top(q[0], q[1]) + 0.012
                if floor_ - q[2] > 0.10:   # a higher shell stands in the way: the thread ends here
                    break
                q[2] = max(q[2], floor_)
                pts.append(q.copy())
            if len(pts) < 5:
                continue
            v, f, _ = tube(pts, np.linspace(w, w * 0.3, len(pts)), 5, cap=False)
            B.add(v, f)
    return B.build(name, THREAD)


threads("threadsA", (*HERO_A, hz), hn, RA, 150, 1.0, seed=3)
# Two smaller living ones near the visitor, lying flat, with their threads.
for i, (x, y, R, k) in enumerate([(1.55, 2.55, 0.42, 4), (-2.1, 2.3, 0.34, 4), (2.9, 1.5, 0.24, 9)]):
    z = top(x, y)
    o = lib.objects[f"s{k:02d}"].copy()
    bpy.context.scene.collection.objects.link(o)
    place(o, (x, y, z + 0.08), (0.05 * i, -0.22, 1), i, R)
    threads(f"th{i}", (x, y, z + 0.08), (0.05 * i, -0.22, 1), R, 60, 0.42, 0.003, seed=20 + i)

# ── Hero b: the shell split along its middle plane ──
SP = Spiral(14, 1.10, 14, 4.1, 0.85, 0.955)


def split(keep=True, seed=0.0, mirror=1):
    def fn(X, Y):
        Y = Y * mirror
        u = np.hypot(X, Y)
        s = SP(X, Y)
        wall = 0.15 * s["hi"] + 0.001
        thin = np.minimum(0.0055, 0.13 * s["wide"])
        hollow = smooth(wall, wall * 2.1, s["cord"]) * smooth(thin, thin * 2.6, s["sept"]) * ~s["last"]
        hollow = np.where(s["s"] < 0.25, smooth(0.016, 0.008, u), hollow)
        fill = smooth(0.05, 0.30, fbm(X * 3.3 + seed, Y * 3.3 + 4, 3, seed=101))   # mud left in some chambers
        z = -0.046 * hollow * (1 - 0.72 * fill) + 0.010 * fbm(X * 2.2 + seed, Y * 2.2, 3, seed=102) - 0.02 * smooth(0.965, 1.0, u)
        m = 1 - hollow * (1 - 0.25 * fill)
        if keep:   # a piece of the other half still sits on one side
            edge = (X * 0.42 - Y * 0.91) - 0.70 + 0.16 * fbm(X * 3.1, Y * 3.1, 4, 0.6, seed=103)
            on = smooth(0.0, 0.022, edge)
            fil = filaments(X, Y, 3.0, 0.15, 20, 0.0085)
            z = z * (1 - on) + on * (lens(u, 0.33) * smooth(0.0, 0.10, edge) ** 0.35 + 0.0085 * fil)
            m = m * (1 - on) + on * fil * 0.8
        return z, np.clip(m, 0, 1)
    return fn


def under(X, Y):
    u = np.hypot(X, Y)
    fil = filaments(X, Y, 8.0, 0.13, 20, 0.0085)
    return lens(u, 0.33) + 0.0085 * fil, fil


def splitmat(g):
    p, m = g.coord("Object"), g.attr("m")
    n, f = g.noise(p, 2.6, 7, 0.62), g.noise(p, 22, 5, 0.7)
    wall = g.mix(g.step(0.35, 0.65, n), (0.66, 0.56, 0.41), (0.84, 0.775, 0.64))
    pit = g.mix(g.step(0.38, 0.62, n), (0.20, 0.125, 0.065), (0.34, 0.235, 0.135))
    c = g.mix(g.step(0.25, 0.75, m), pit, wall)
    c = g.mix(g.step(0.56, 0.70, g.noise(p, 1.9, 6, 0.65)) * 0.35, c, (0.30, 0.27, 0.13))
    return g.bsdf(c, 0.62, g.bump(f, 0.25, 0.012), Specular_IOR_Level=0.35)


SPLIT = material("split", splitmat)
hb = np.array([-0.30, -0.72, 0.62])
hb /= np.linalg.norm(hb)
RB = 1.15
zb = float(g1(*HERO_B)[0])
place(disc("heroB", SPLIT, split(), under, nr=480, nt=2200, wob=0.018, seed=2.0, link=True), (*HERO_B, zb + RB * math.sqrt(1 - hb[2] ** 2) - 0.13), hb, 2.2, RB)
x, y = 8.75, 7.35   # the other half, fallen flat
place(disc("heroB2", SPLIT, split(False, 5.0, -1), under, nr=280, nt=1300, wob=0.018, seed=2.0, link=True), (x, y, top(x, y) + 0.16), (-0.24, -0.16, 1), 0.7, RB)
# A clean large Assilina to the left, leaning, for comparison.
nrm = np.array([0.20, -0.72, 0.66])
nrm /= np.linalg.norm(nrm)
AS = (4.84, 9.54)   # right of the way from b to d
place(disc("heroAss", GOOD := shellmat("assil", ((0.42, 0.31, 0.19), (0.58, 0.47, 0.32), (0.70, 0.60, 0.44)), fil=0.65), *assilina(0.23, 2.0, 9.0, 0.019), nr=240, nt=1100, wob=0.02, seed=5.0, link=True),
      (*AS, top(*AS) + 0.95 * math.sqrt(1 - nrm[2] ** 2) * 0.86), nrm, 1.0, 0.95)
o = lib.objects["s02"].copy()
bpy.context.scene.collection.objects.link(o)
place(o, (4.65, 10.25, top(4.65, 10.25) + 0.12), (0.1, -0.3, 1), 1, 0.8)

# ── d: a thin Discocyclina standing on edge in front of the bank ──
DS = (-3.0, 17.0)
nrm = np.array([0.42, -0.70, 0.55])
nrm /= np.linalg.norm(nrm)
place(disc("heroDis", PALE, *discocyclina(0.075, 1.0, 0.055), nr=180, nt=800, wob=0.05, seed=3.0, bend=0.055, link=True), (*DS, top(*DS) + 0.8 * math.sqrt(1 - nrm[2] ** 2) * 0.88), nrm, 0.5, 0.82)
for i, (x, y, R, nn) in enumerate([(-3.75, 16.4, 0.55, (0.1, 0.1, 1)), (-2.2, 17.45, 0.6, (0.25, -0.35, 0.9)), (-3.6, 17.6, 0.7, (0.2, -0.2, 0.9))]):
    o = lib.objects[f"s{KIND['disco'][1 + i % 2]:02d}"].copy()
    bpy.context.scene.collection.objects.link(o)
    place(o, (x, y, top(x, y) + 0.07), nn, i, R)
log("heroes")


# ── Green algae of the order Dasycladales: upright stems with rings of fine branches ──
def algamat(g):
    t = g.attr("tone")
    n = g.noise(g.pos(), 3.0, 4)
    c = g.mix(g.step(0.0, 1.0, t + (n - 0.5) * 0.5), (0.52, 0.55, 0.40), (0.105, 0.235, 0.045))
    c = g.mix(g.rand() * 0.35, c, (0.20, 0.235, 0.05))
    tr = g.node("ShaderNodeBsdfTranslucent")
    g.put(tr.inputs[0], g.mix(0.4, c, (0.30, 0.50, 0.10)))
    return g.mix_shader(0.42, g.bsdf(c, 0.55), tr.outputs[0])


ALGA = material("alga", algamat)


def dasyclad(B, base, H_, r, lean, rg, segs=None):
    """A thin limy stem with rings of fine branches that curve upward. segs: beaded form with bare joints."""
    def at(t):
        return np.array(base) + np.stack([lean[0] * t ** 1.7, lean[1] * t ** 1.7, H_ * t * (1 - 0.08 * t)], -1)

    def body(t):
        w = r * (0.62 + 0.38 * smooth(0, 0.3, t)) * smooth(1.06, 0.84, t) ** 0.5
        return w * (0.25 + 0.75 * np.abs(np.sin(t * segs * np.pi)) ** 0.5) if segs else w

    t = np.linspace(0, 1, 60)
    v, f, _ = tube(at(t), body(t) * 0.42 + 0.008, 12)
    B.add(v, f, tone=np.concatenate([np.repeat(t * 0.5, 13), [0, 0.6]])[: len(v)])
    m, k = max(8, int(H_ / 0.066)), 38
    q = np.clip(np.repeat((np.arange(m) + 0.7) / m, k) + rg.normal(0, 0.07 / m, m * k), 0, 1)
    a = (np.arange(m)[:, None] * 0.21 + np.arange(k)[None] * TAU / k + rg.normal(0, 0.05, (m, k))).ravel()
    out = np.stack([np.cos(a), np.sin(a), np.zeros_like(a)], -1)
    ln = (body(q) * 1.10 + 0.03) * rg.uniform(0.8, 1.15, m * k)
    blades(B, at(q) + out * (body(q) * 0.38)[:, None], out + [0, 0, 0.30], ln, 0.018, droop=-0.60, segs=3, mat=0, tone=0.20 + 0.80 * q)


algae = bpy.data.collections.new("algae")
for i in range(5):
    B, rg = Batch(), np.random.default_rng(200 + i)
    if i < 3:    # finger-shaped, a few from one foot
        for j in range(rg.integers(2, 5)):
            dasyclad(B, (rg.normal(0, 0.16), rg.normal(0, 0.16), -0.08), rg.uniform(1.1, 2.4), rg.uniform(0.13, 0.20), rg.normal(0, 0.32, 2), rg)
    else:        # beaded and branching
        for j in range(4):
            base, lean = np.array([rg.normal(0, 0.1), rg.normal(0, 0.1), -0.08]), rg.normal(0, 0.45, 2)
            h = rg.uniform(1.0, 1.6)
            dasyclad(B, base, h, 0.10, lean, rg, 6)
            for q in (-1, 1):
                l2 = lean * 0.6 + q * np.array([lean[1], -lean[0]]) * 0.9 + rg.normal(0, 0.15, 2)
                dasyclad(B, base + np.array([lean[0], lean[1], h * 0.91]), rg.uniform(0.7, 1.2), 0.085, l2, rg, 5)
    algae.objects.link(B.build(f"g{i:02d}", ALGA, link=False))
log("algae", [len(o.data.polygons) for o in algae.objects])
P, S, I = [], [], []
hand = [(-10.6, 9.0), (-11.6, 8.2), (-11.3, 9.9), (-12.6, 7.3), (-12.2, 9.4), (-9.6, 10.2), (-13.0, 5.6), (-12.4, 4.2), (-13.6, 8.6), (-8.6, 10.6), (-11.9, 2.6), (-10.8, 1.4), (-10.4, 10.9), (-13.8, 3.4)]
clusters = [(-11.8, 8.8, 26, 2.2), (-13.2, 4.0, 18, 2.0), (-16, 11, 24, 3), (-9.5, -1.5, 8, 1.4), (-4.5, -7.5, 9, 1.4), (6.5, -6, 9, 1.5), (13.5, 3.5, 10, 1.6), (13, 13, 10, 1.8), (-8, 17.5, 8, 1.3), (2.5, 26, 9, 2),
            (-22, 2, 26, 4), (22, -4, 16, 3), (-15, -14, 16, 3), (10, -18, 14, 3), (26, 14, 14, 3), (-14, 26, 16, 3), (1, -24, 14, 3), (-30, 18, 20, 5), (34, 4, 14, 4), (18, 30, 14, 4)]
pts = hand + [(cx + rng.normal(0, s), cy + rng.normal(0, s)) for cx, cy, m, s in clusters for _ in range(m)]


def path_gap(x, y):
    best = 99
    for a, b in ("ab", "ac", "bd", "cd"):
        p, q = np.array(NXY[a]), np.array(NXY[b])
        t = np.clip(np.dot([x - p[0], y - p[1]], q - p) / np.dot(q - p, q - p), 0, 1)
        best = min(best, np.linalg.norm(p + t * (q - p) - [x, y]))
    return best


for x, y in pts:
    if path_gap(x, y) < 1.7 or math.hypot(x - HERO_B[0], y - HERO_B[1]) < 2.5 or any(math.hypot(x - u, y - v) < 0.55 for u, v, _ in P):
        continue
    P.append((x, y, top(x, y) - 0.02)), S.append(rng.uniform(0.75, 1.5)), I.append(int(rng.integers(0, 5)))
scatter("algae", algae, P, np.stack([rng.normal(0, 0.06, len(P)), rng.normal(0, 0.06, len(P)), rng.uniform(0, TAU, len(P))], -1), S, I)


# ── Nodules of coralline red algae: knobbly pink crusts ──
def nodule(name, seed, knob=0.20):
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=6, radius=1)
    co = np.array([v.co[:] for v in bm.verts])
    faces = np.array([[v.index for v in f.verts] for f in bm.faces])
    bm.free()
    rg = np.random.default_rng(seed)
    c = rg.normal(size=(95, 3))
    c /= np.linalg.norm(c, axis=1, keepdims=True)
    d = np.sqrt(np.clip(2 - 2 * co @ c.T, 0, None))
    h = (np.exp(-(d / rg.uniform(0.13, 0.22, 95)) ** 2) * rg.uniform(0.5, 1.2, 95)).max(1)
    s = 1 + 0.18 * perlin(300)(co[:, 0] * 1.4 + seed, co[:, 1] * 1.4 + co[:, 2]) + knob * h + 0.02 * perlin(301)(co[:, 0] * 14, co[:, 1] * 14 + co[:, 2] * 9)
    return mesh_object(name, co * s[:, None] * np.array([1.1, 0.9, 0.72]), faces, REDALGA, attrs={"m": h}, link=False)


def redmat(g):
    m, p = g.attr("m"), g.coord("Object")
    n = g.noise(p, 4, 6, 0.65)
    c = g.mix(g.step(0.30, 0.68, n), (0.225, 0.072, 0.085), (0.42, 0.185, 0.185))
    c = g.mix(g.step(0.45, 1.05, m) * 0.6, c, (0.66, 0.43, 0.40))
    c = g.mix(g.step(0.58, 0.72, g.noise(p, 1.4, 5)) * 0.5, c, (0.50, 0.44, 0.32))
    return g.bsdf(c, 0.75, g.bump(g.noise(p, 30, 5, 0.7), 0.4, 0.02))


REDALGA = material("redalga", redmat)
red = bpy.data.collections.new("red")
for i in range(3):
    red.objects.link(nodule(f"n{i:02d}", i + 3))
P = [(3.1, 5.9 - 9.2, 0.9), (4.3, -4.4, 0.6), (-5.0, 18.8, 0.95), (-6.2, 18.0, 0.55), (10.4, 9.6, 0.85), (11.6, 8.6, 0.5), (-3.6, -4.8, 0.7), (11, -1.5, 1.1), (-5.0, 10.9, 0.38), (17, 9, 1.3), (-17, -3, 1.2), (9, 24, 1.4), (-12, 21, 1.2), (21, 20, 1.5), (0.5, -13, 1.2), (24, 2, 1.6)]
scatter("red", red, [(x, y, top(x, y) + s * 0.40) for x, y, s in P], [(rng.normal(0, 0.2), rng.normal(0, 0.2), rng.uniform(0, 6)) for _ in P], [s for _, _, s in P], [i % 3 for i in range(len(P))])

# ── Shell hash: chips, grains and a few sea-urchin spines between the shells ──
CHIP = material("chip", lambda g: g.bsdf(g.mix(g.step(0.80, 0.95, g.rand()), g.ramp(g.rand(), (0.0, (0.33, 0.245, 0.15)), (0.4, (0.60, 0.52, 0.39)), (0.8, (0.82, 0.775, 0.66))), (0.36, 0.15, 0.13)), 0.75))
chips = rock_variants(5, CHIP, seed=8, detail=2, angular=1.0, prefix="chip")
for o in chips.objects:
    co = np.zeros(len(o.data.vertices) * 3, dtype=np.float32)
    o.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3) * [1, 1, 0.45]
    o.data.vertices.foreach_set("co", co.astype(np.float32).ravel())
B = Batch()
v, f, _ = tube([(-1, 0, 0), (-0.86, 0, 0), (-0.8, 0, 0), (0.3, 0, 0), (1, 0, 0)], [0.05, 0.075, 0.05, 0.045, 0.02], 10)
B.add(v, f)
chips.objects.link(B.build("chip99", CHIP, link=False))
n = 30000
r, a, k = 9.0 * rng.uniform(0, 1, n) ** 0.72, rng.uniform(0, TAU, n), rng.integers(0, 4, n)
C = np.array(list(NXY.values()))[k]
x, y = C[:, 0] + r * np.cos(a), C[:, 1] + r * np.sin(a)
i, j = np.clip(np.round((x - X0) / CELL).astype(int), 0, H.shape[0] - 1), np.clip(np.round((y - Y0) / CELL).astype(int), 0, H.shape[1] - 1)
low = H[i, j] - ground(x[None], y[None])[0] < 0.06   # mostly in the gaps
keep = low | (rng.uniform(0, 1, n) < 0.10)
x, y, zz = x[keep], y[keep], np.where(low, np.maximum(ground(x[None], y[None])[0], DRIFT[i, j]), np.maximum(H[i, j], DRIFT[i, j]))[keep]
n = len(x)
idx = np.where(rng.uniform(0, 1, n) < 0.012, 5, rng.integers(0, 5, n))
idx[(idx == 5) & ~low[keep]] = 0  # a long spine lies on the sand, not across a shell
tip = np.where(idx == 5, 0.05, 0.35)
scatter("chips", chips, np.stack([x, y, zz + np.where(idx == 5, 0.035, 0.004)], -1), np.stack([rng.normal(0, 1, n) * tip, rng.normal(0, 1, n) * tip, rng.uniform(0, TAU, n)], -1),
        np.where(idx == 5, rng.uniform(0.25, 0.5, n), rng.uniform(0.010, 0.060, n) * rng.uniform(0.6, 1.3, n)), idx)

sea_light(depth=26.0, strength=5.4, color=(1.0, 0.99, 0.90), caustics=0.75, scale=0.20, window_size=0.58)
eye = 1.6
NODES = {k: (x, y, round(float(max(top(x, y), g1(x, y)[0])) + eye, 2), 0) for k, (x, y) in NXY.items()}
for i, (k, v) in enumerate(NODES.items()):
    drifting(900, 13, (0.002, 0.006), color=(0.75, 0.92, 0.88), glow=0.7, center=(v[0], v[1], v[2]), seed=60 + i, clear=1.2)
log(NODES)
log("faces", sum(len(m.polygons) for m in bpy.data.meshes), [(m.name, len(m.polygons)) for m in sorted(bpy.data.meshes, key=lambda m: -len(m.polygons))[:8]])
for m_ in bpy.data.materials:   # haze is emission: without this Cycles builds a light tree over all instanced faces (11 GB, two minutes)
    m_.cycles.emission_sampling = "NONE"
render(NODES, "paleogene", exposure=arg("ev", 0.0), look="AgX - Medium High Contrast")
