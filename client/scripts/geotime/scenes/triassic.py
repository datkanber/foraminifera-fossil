# Late Triassic (Carnian): low bank of a muddy river and a dry side channel, Ischigualasto Formation, Argentina,
# about 230 million years ago. 1 unit = 1 m. Everything below is built from formulas.
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa

reset()
SUN_AZ, SUN_EL = 252, 27
SD = sun_dir(SUN_AZ, SUN_EL)
HAZE.update(color=(0.66, 0.70, 0.74), density=0.00075, sun=SD, glow=(1.15, 0.92, 0.66), strength=0.78)
from plants import *  # noqa
from creatures import crom  # noqa

TEST = arg("test", 0)
rng = np.random.default_rng(11)
D = math.radians
Z = np.array([0, 0, 1.0])


# ══ ANIMAL KIT ══════════════════════════════════════════════════════════════
class Frame:
    """A local coordinate system: +x forward, +z up. Pitch lifts the nose, yaw turns to the left."""

    def __init__(self, o=(0, 0, 0), yaw=0.0, pitch=0.0, roll=0.0, k=1.0):
        self.o, self.k = np.asarray(o, float), k
        self.M = rot((0, 0, 1), yaw) @ rot((0, 1, 0), -pitch) @ rot((1, 0, 0), roll)

    def __call__(self, v):
        return np.asarray(v, float) * self.k @ self.M.T + self.o

    def turn(self, v):
        return np.asarray(v, float) @ self.M.T


HOME = Frame()


def ring_faces(n, m):
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m), indexing="ij")
    k = (j + 1) % m
    return np.stack([i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j], -1).reshape(-1, 4)


def loft(B, rows, n=110, sides=40, F=HOME, p=2.0, **kw):
    """Super-ellipse sections along a spine. rows: (x, y, z, half width, half height, belly) where belly > 0 makes a pear shape."""
    rows = [tuple(r) + (0.0,) * (6 - len(r)) for r in rows]
    Q = crom(rows, n)
    P, hw, hh, pear = Q[:, :3], np.maximum(Q[:, 3], 0.0015), np.maximum(Q[:, 4], 0.0015), Q[:, 5]
    T = unit(np.gradient(P, axis=0))
    S = unit(np.cross(Z, T))
    U = np.cross(T, S)
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    c, s = np.cos(a), np.sin(a)
    c, s = np.sign(c) * np.abs(c) ** (2 / p), np.sign(s) * np.abs(s) ** (2 / p)
    w = 1 - pear[:, None] * s[None]
    v = P[:, None] + (hw[:, None] * c[None] * w)[..., None] * S[:, None] + (hh[:, None] * s[None])[..., None] * U[:, None]
    v = np.concatenate([v.reshape(-1, 3), P[:1], P[-1:]])
    j = np.arange(sides)
    k = (j + 1) % sides
    B.add(F(v), [ring_faces(n, sides), np.stack([np.full(sides, n * sides), k, j], -1), np.stack([np.full(sides, n * sides + 1), (n - 1) * sides + j, (n - 1) * sides + k], -1)], **kw)
    return Q


def egg(B, c, r, F=HOME, yaw=0.0, pitch=0.0, sides=18, **kw):
    """An ellipsoid with three radii."""
    t = np.linspace(0, np.pi, 13)
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    x = -np.cos(t)[:, None] * np.ones(sides)
    q = np.maximum(np.sin(t), 0.02)[:, None]
    v = np.stack([x * r[0], q * np.cos(a) * r[1], q * np.sin(a) * r[2]], -1).reshape(-1, 3)
    v = Frame(c, yaw, pitch)(v)
    j = np.arange(sides)
    k = (j + 1) % sides
    v = np.concatenate([v, v[:sides].mean(0)[None], v[-sides:].mean(0)[None]])
    B.add(F(v), [ring_faces(13, sides), np.stack([np.full(sides, 13 * sides), k, j], -1), np.stack([np.full(sides, 13 * sides + 1), 12 * sides + j, 12 * sides + k], -1)], **kw)


def pipe(B, rows, n=26, sides=16, F=HOME, squash=None, **kw):
    """rows: (x, y, z, radius[, sideways factor, lengthways factor]) from the body to the end."""
    Q = crom([tuple(r) + (1.0,) * (6 - len(r)) for r in rows], n)
    v, f, uv = tube(Q[:, :3], np.maximum(Q[:, 3], 0.001), sides, squash=Q[:, 4:6] if squash is None else np.broadcast_to(squash, (n, 2)))
    B.add(F(v), f, uv, **kw)


def claw(C, base, d, L, r, curve=0.35, F=HOME, **kw):
    t = np.linspace(0, 1, 9)
    d = unit(d)
    path = np.asarray(base, float) + np.outer(t * L, d) + np.outer(-curve * L * t ** 2, Z)
    v, f, uv = tube(path, np.maximum(r * (1 - t) ** 0.75, 0.0004), 9)
    C.add(F(v), f, uv, tone=np.concatenate([np.repeat(t, 10), [0, 1]]), **kw)


def foot(B, C, p, yaw, sd, toes, F=HOME, splay=0.0):
    """Toes with claws on flat ground. toes: (angle in degrees, reach, radius, claw length)."""
    p = np.asarray(p, float)
    for ang, reach, r, cl in toes:
        a = yaw + sd * D(ang) + sd * splay
        d = np.array([math.cos(a), math.sin(a), 0])
        k = [(0.10, 1.9, 1.25), (0.45, 1.75, 1.05), (0.75, 1.15, 0.98), (1.0, 0.92, 0.86)]
        pipe(B, [(*(p + d * reach * s + Z * r * h), r * q) for s, h, q in k], 14, 12, F)
        claw(C, p + d * (reach - r * 0.1) + Z * r * 1.05, d + [0, 0, -0.12], cl, r * 0.62, 0.30, F)


def edges_of(q):
    e = np.concatenate([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]]])
    return np.concatenate([e[:, 0], e[:, 1]]), np.concatenate([e[:, 1], e[:, 0]])


def sculpt(name, B, voxel, soft, mat, detail=None):
    """Fuses all parts into one skin, then adds relief and a crease map that the shader uses."""
    raw = B.build(name + "raw", mat)
    m = raw.modifiers.new("fuse", "REMESH")
    m.mode, m.voxel_size = "VOXEL", voxel
    s = raw.modifiers.new("soft", "SMOOTH")
    s.factor, s.iterations = 0.5, soft
    me = bpy.data.meshes.new_from_object(raw.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    n = len(me.vertices)
    co, no = np.empty(n * 3, np.float32), np.empty(n * 3, np.float32)
    me.vertices.foreach_get("co", co)
    me.vertices.foreach_get("normal", no)
    q = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", q)
    co, no, q = co.reshape(-1, 3).astype(float), no.reshape(-1, 3).astype(float), q.reshape(-1, 4)
    bpy.data.objects.remove(raw)
    bpy.data.meshes.remove(me)
    if detail:
        co = co + no * detail(co, no)[:, None]
    i, j = edges_of(q)
    deg = np.bincount(i, minlength=n)

    def near(v):
        return np.stack([np.bincount(i, v[j, k], n) for k in range(v.shape[1])], -1) / deg[:, None]

    a = near(near(co))
    fine = ((a - co) * no).sum(1) / voxel
    for _ in range(14):
        a = near(a)
    wide = ((a - co) * no).sum(1) / (voxel * 4)
    ob = mesh_object(name, co, q, mat, attrs={"cav": np.clip(fine, -1, 1), "deep": np.clip(wide, -1, 1), "low": co[:, 2]})
    return ob, co, no, q


def noise3(p, f, seed, octaves=3):
    """Cheap three-axis noise for the relief of the skin."""
    x, y, z = (p * f).T
    return (fbm(x + 3.1, y + z * 0.7, octaves, seed=seed) + fbm(y * 1.1 - 7.7, z - x * 0.6, octaves, seed=seed + 5) + fbm(z * 0.9 + 1.3, x + y * 0.5, octaves, seed=seed + 9)) / 1.7


def eyes(name, E, mat):
    return E.build(name, mat)


def eyeball(E, c, r, out, F=HOME):
    """A ball whose 'tone' is the angle from the direction of the gaze: pupil, iris, rim."""
    t = np.linspace(0, np.pi, 17)
    a = np.linspace(0, 2 * np.pi, 20, endpoint=False)
    out = unit(out)
    u = unit(np.cross(out, Z + 0.01))
    w = np.cross(out, u)
    v = r * (np.cos(t)[:, None, None] * out + np.maximum(np.sin(t), 0.004)[:, None, None] * (np.cos(a)[None, :, None] * u + np.sin(a)[None, :, None] * w))
    E.add(F(v.reshape(-1, 3) + np.asarray(c, float)), ring_faces(17, 20)[:, ::-1], tone=np.repeat(t / np.pi, 20))


def lids(S, c, r, out, F=HOME, open_=(0.62, 0.80, 1.02), low=1.0):
    """A rim of skin with an almond-shaped opening (upper, lower and corner angle) round an eyeball."""
    out = unit(out)
    u = unit(np.cross(out, Z + 0.01))
    w = np.cross(u, out)
    a = np.linspace(0, 2 * np.pi, 28, endpoint=False)
    sn = np.sin(a)
    t0 = np.where(sn > 0, open_[0], open_[1]) * np.abs(sn) ** 1.5 + open_[2] * (1 - np.abs(sn) ** 1.5)
    k = np.array([0.0, 0.05, 0.16, 0.30, 0.55, 0.85])
    rad = np.array([0.97, 1.09, 1.17, 1.19, 1.12, 0.80])
    t = t0[None] + k[:, None]
    v = r * rad[:, None, None] * (np.cos(t)[..., None] * out + np.sin(t)[..., None] * (np.cos(a)[None, :, None] * u + sn[None, :, None] * w))
    S.add(F(v.reshape(-1, 3) + np.asarray(c, float)), ring_faces(len(k), 28), cav=np.repeat([0.9, 0.35, 0.0, 0.1, 0.4, 0.8], 28), deep=0.1, low=low)


def assemble(name, parts, x, y, yaw_deg, scale=1.0, z=0.0, pitch=0.0, roll=0.0):
    """yaw_deg: compass direction in which the animal looks (0 = +y, clockwise)."""
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    for p in parts:
        p.parent = e
    e.location, e.scale = (x, y, z), (scale,) * 3
    e.rotation_euler = (roll, pitch, D(90 - yaw_deg))
    return e


# ══ THE FOUR ANIMALS ════════════════════════════════════════════════════════
def hyperodapedon(name, mats, seed=0, look=0.0, nod=-38.0, reach=0.0, steps=(0.05, -0.05, -0.05, 0.06), sway=0.10, gape=4.0, bend=0.0):
    """Rhynchosaur, 1.45 m: barrel body, short neck, broad triangular head with a hooked beak, stout legs, short tail."""
    skin, horn, eye = mats
    B, C, E, S = Batch(), Batch(), Batch(), Batch()

    def yb(x):
        return bend * (x * x - 0.02) * (1 if x > 0 else -1)

    body = [(0.44, .400, .098, .108, .05), (0.36, .380, .148, .146, .10), (0.25, .364, .190, .176, .14), (0.10, .358, .220, .196, .16), (-0.05, .358, .220, .196, .16), (-0.17, .368, .188, .172, .10),
            (-0.27, .372, .136, .134, .04), (-0.37, .342, .094, .102, 0), (-0.49, .284, .061, .074, 0), (-0.61, .218, .040, .050, 0), (-0.73, .158, .024, .030, 0), (-0.86, .104, .007, .009, 0)]
    tail = lambda x: sway * np.clip((-x - 0.25) / 0.6, 0, 1) ** 1.4
    loft(B, [(x, yb(x) + tail(x), z, w, h, k) for x, z, w, h, k in body], 150, 48)
    # Neck and head: the head hangs from a short thick neck.
    ny, np_ = D(look), D(nod)
    base = np.array([0.35, yb(0.35), 0.392])
    dirn = np.array([math.cos(ny * 0.55) * math.cos(np_ * 0.75), math.sin(ny * 0.55) * math.cos(np_ * 0.75), math.sin(np_ * 0.75)])
    occ = base + np.array([0.085, 0.0, 0.015]) + dirn * (0.085 + reach)
    H = Frame(occ, ny, np_, k=1.12)
    back = H((-0.02, 0, 0.012))
    mid = (base + np.array([0.085, 0, 0.012]) + back) / 2 + [0, 0, 0.012]
    loft(B, [(*(base - [0.06, 0, 0.0]), .136, .136), (*(base + [0.055, 0, 0.012]), .120, .126), (*mid, .112, .116), (*back, .110, .100), (*H((0.03, 0, 0.005)), .108, .092)], 40, 36)
    loft(B, [(-0.035, 0, .018, .080, .064), (0.010, 0, .024, .118, .084), (0.052, 0, .025, .132, .091), (0.098, 0, .018, .108, .084), (0.142, 0, .006, .071, .068), (0.182, 0, -.010, .044, .050), (0.214, 0, -.027, .029, .036), (0.236, 0, -.047, .016, .022)], 60, 36, H, 2.5)
    J = Frame(H((0.015, 0, -0.045)), ny, np_ - D(gape), k=1.12)
    loft(B, [(-0.015, 0, -.016, .084, .036), (0.040, 0, -.027, .090, .047), (0.090, 0, -.033, .072, .043), (0.135, 0, -.036, .046, .033), (0.170, 0, -.036, .028, .023), (0.197, 0, -.030, .015, .014)], 46, 30, J, 2.3)
    loft(B, [(*H((0.04, 0, -.075)), .062, .036), (*((H((-0.02, 0, -.085)) + base + [0.03, 0, -0.10]) / 2), .070, .050), (*(base + [-0.02, 0, -0.085]), .09, .06)], 24, 24)
    for sd in (-1, 1):
        egg(B, (0.050, sd * .116, -.012), (.052, .024, .026), H, sd * -0.35, 0.25)   # cheek bone
        egg(B, (0.110, sd * .064, .086), (.030, .015, .011), H, sd * -0.38, -0.18)  # brow
        egg(B, (0.122, sd * .087, .052), (.024, .009, .008), H, sd * -0.42, -0.10)  # lower lid
        egg(B, (-0.005, sd * .086, .052), (.045, .032, .030), H, sd * 0.2, 0)       # jaw muscle
        eyeball(E, (0.119, sd * .0725, .0650), .0135, (0.35, sd * 0.86, 0.38), H)
        lids(S, (0.119, sd * .0725, .0650), .0135, (0.35, sd * 0.86, 0.38), H)
    # Beak: two bony prongs with a horn cover, hooked over the lower jaw. Single nostril above it.
    pipe(C, [(.196, 0, -.012, .024), (.224, 0, -.022, .025), (.243, 0, -.048, .021), (.248, 0, -.078, .014), (.240, 0, -.104, .004)], 22, 16, H, (1.0, 0.85), tone=0.15)
    pipe(C, [(.165, 0, -.036, .016), (.188, 0, -.030, .0165), (.206, 0, -.016, .010), (.213, 0, -.004, .003)], 16, 14, J, (1.15, 0.8), tone=0.35)
    egg(E, (0.2165, 0, .0065), (.0075, .009, .0045), H, tone=1.0)
    # Front legs sprawl, hind legs stand almost under the body.
    for sd, st, sh in ((1, steps[0], steps[2]), (-1, steps[1], steps[3])):
        o = yb(0.28)
        w = np.array([0.315 + st, sd * .240 + o, 0.0])
        el = np.array([0.215 + st * 0.35, sd * .278 + o, .200 + 0.02 * abs(st) / 0.05])
        pipe(B, [(.295, sd * .085 + o, .345, .088, .8, 1.15), (.275 + st * .1, sd * .172 + o, .298, .084, .9, 1.1), (*(el + [0.012, -sd * .022, .036]), .064), (*el, .055), (*(el * .45 + w * .55 + [0, 0, .010]), .048), (*(w + [-.012, 0, .056]), .040), (*(w + [.004, 0, .022]), .041)], 34, 20)
        egg(B, (*(w + [.012, 0, .017]),), (.042, .040, .020), yaw=sd * 0.25)
        foot(B, C, w + [0.004, 0, 0], 0.0, sd, [(-48, .052, .0125, .020), (-20, .072, .0135, .024), (4, .078, .0135, .025), (28, .070, .013, .022), (56, .052, .0115, .017)], splay=0.22)
        o = yb(-0.2)
        w = np.array([-0.215 + sh, sd * .186 + o, 0.0])
        kn = np.array([-0.095 + sh * 0.55, sd * .226 + o, .210])
        an = w + [-0.035, 0, .068]
        pipe(B, [(-.205, sd * .060 + o, .362, .108, .8, 1.15), (-.165 + sh * .15, sd * .148 + o, .305, .104, .85, 1.12), (*(kn + [-.022, -sd * .022, .040]), .077), (*kn, .060), (*(kn * .5 + an * .5 + [-.016, 0, .012]), .058), (*an, .041), (*(w + [-.012, 0, .026]), .040)], 36, 20)
        egg(B, (*(w + [.012, 0, .018]),), (.058, .037, .021), yaw=sd * 0.12)
        foot(B, C, w + [0.018, 0, 0], 0.0, sd, [(-34, .068, .0130, .030), (-14, .092, .0145, .037), (4, .100, .0145, .038), (22, .088, .0135, .033), (46, .055, .0120, .023)], splay=0.12)

    def relief(p, n):
        x, y, z = p.T
        d = 0.0042 * noise3(p, 9, 210 + seed) + 0.0022 * noise3(p, 26, 230 + seed, 2)
        # Loose skin: folds round the neck, over the shoulder and in front of the thigh.
        fold = np.sin((x + 0.30 * np.abs(z - 0.38) + 0.050 * noise3(p, 6, 250)) * 150) * smooth(0.10, 0.02, np.abs(x - 0.405)) * smooth(0.42, 0.30, z) * smooth(-0.4, 0.5, noise3(p, 5, 255))
        d += 0.0022 * fold
        flank = np.sin((x * 1.0 - 0.35 * z + 0.03 * noise3(p, 5, 260)) * 75) * smooth(0.26, 0.10, np.abs(x + 0.02)) * smooth(0.10, 0.18, np.abs(y)) * smooth(0.52, 0.40, z)
        q = (p - H.o) @ H.M / H.k
        line = np.interp(q[:, 0], [0.03, 0.08, 0.14, 0.20, 0.23], [-0.030, -0.052, -0.058, -0.048, -0.040])
        mouth = np.exp(-((q[:, 2] - line) / 0.0065) ** 2) * smooth(0.040, 0.075, q[:, 0]) * smooth(0.235, 0.20, q[:, 0]) * (np.abs(q[:, 1]) < 0.16)
        return d + 0.0020 * flank - 0.0075 * mouth

    ob = sculpt(name, B, 0.0055, 6, skin, relief)[0]
    return [ob, C.build(name + "horn", horn), E.build(name + "eye", eye), S.build(name + "lids", skin)]


def exaeretodon(name, mats, seed=0, look=0.0, nod=-14.0, steps=(0.06, -0.05, -0.05, 0.07), sway=0.12, gape=0.0, hairs=60000):
    """Gomphodont cynodont, 1.75 m: long low head with strong cheeks, heavy low body, short tail. The coat is a guess."""
    skin, horn, eye, coat = mats
    r = np.random.default_rng(seed)
    B, C, E, S = Batch(), Batch(), Batch(), Batch()
    body = [(0.52, .405, .098, .108, .04), (0.42, .398, .136, .138, .08), (0.28, .388, .160, .160, .12), (0.10, .380, .176, .172, .15), (-0.08, .382, .180, .174, .15), (-0.24, .392, .162, .160, .10),
            (-0.37, .392, .126, .134, .04), (-0.48, .366, .088, .096, 0), (-0.60, .315, .058, .066, 0), (-0.72, .255, .038, .044, 0), (-0.83, .200, .022, .026, 0), (-0.93, .160, .007, .008, 0)]
    tail = lambda x: sway * np.clip((-x - 0.35) / 0.6, 0, 1) ** 1.4
    loft(B, [(x, tail(x), z, w, h, k) for x, z, w, h, k in body], 150, 44)
    ny, np_ = D(look), D(nod)
    base = np.array([0.42, 0, 0.415])
    dirn = np.array([math.cos(ny * 0.5) * math.cos(np_ * 0.6), math.sin(ny * 0.5) * math.cos(np_ * 0.6), math.sin(np_ * 0.6)])
    H = Frame(base + [0.10, 0, 0.02] + dirn * 0.08, ny, np_, k=1.10)
    loft(B, [(*(base - [0.05, 0, 0.01]), .130, .134), (*(base + [0.07, 0, 0.018]), .112, .122), (*H((-0.03, 0, 0.008)), .100, .105), (*H((0.05, 0, 0.012)), .098, .092)], 40, 34)
    loft(B, [(-0.040, 0, .030, .072, .058), (0.010, 0, .034, .104, .074), (0.065, 0, .032, .120, .078), (0.120, 0, .026, .106, .074), (0.170, 0, .018, .080, .070), (0.220, 0, .010, .062, .062), (0.270, 0, .004, .055, .055), (0.315, 0, .000, .050, .047), (0.345, 0, -.004, .036, .032)], 70, 34, H, 2.2)
    J = Frame(H((0.02, 0, -0.03)), ny, np_ - D(gape), k=1.10)
    loft(B, [(0.0, 0, -.018, .080, .044), (0.055, 0, -.030, .084, .046), (0.115, 0, -.036, .066, .042), (0.175, 0, -.036, .050, .036), (0.235, 0, -.034, .043, .031), (0.290, 0, -.030, .031, .024), (0.314, 0, -.026, .016, .014)], 50, 28, J, 2.2)
    egg(B, (0.335, 0, .014), (.022, .026, .018), H)
    for sd in (-1, 1):
        egg(B, (0.085, sd * .104, .000), (.060, .026, .030), H, sd * -0.10, 0.0)
        egg(B, (0.172, sd * .058, .062), (.024, .015, .010), H, sd * -0.25, -0.12)
        egg(B, (0.290, sd * .040, -.012), (.030, .015, .026), H, sd * -0.12, 0.0)     # lip over the canine
        eyeball(E, (0.176, sd * .0655, .0475), .0118, (0.45, sd * 0.85, 0.22), H)
        lids(S, (0.176, sd * .0655, .0475), .0118, (0.45, sd * 0.85, 0.22), H)
        egg(E, (0.351, sd * .013, .016), (.005, .0055, .0045), H, tone=1.0)
        claw(C, (0.303, sd * .043, -.022), (0.12, sd * 0.05, -1.0), .050, .0085, -0.10, H, mat=1)
    for sd, st, sh in ((1, steps[0], steps[2]), (-1, steps[1], steps[3])):
        w = np.array([0.365 + st, sd * .205, 0.0])
        el = np.array([0.245 + st * 0.35, sd * .232, .215])
        pipe(B, [(.350, sd * .075, .380, .088), (.320 + st * .1, sd * .148, .315, .083), (*(el + [0.015, -sd * .018, .038]), .060), (*el, .050), (*(el * .45 + w * .55 + [0, 0, .010]), .043), (*(w + [-.014, 0, .055]), .036), (*(w + [.004, 0, .022]), .036)], 34, 20)
        egg(B, (*(w + [.014, 0, .017]),), (.046, .041, .020), yaw=sd * 0.1)
        foot(B, C, w + [0.008, 0, 0], 0.0, sd, [(-44, .054, .0125, .020), (-18, .074, .0135, .024), (3, .080, .0135, .025), (24, .072, .013, .022), (48, .054, .0115, .017)], splay=0.12)
        w = np.array([-0.345 + sh, sd * .172, 0.0])
        kn = np.array([-0.205 + sh * 0.55, sd * .200, .232])
        an = w + [-0.040, 0, .070]
        pipe(B, [(-.330, sd * .058, .385, .106), (-.285 + sh * .15, sd * .128, .325, .100), (*(kn + [-.024, -sd * .018, .040]), .070), (*kn, .054), (*(kn * .5 + an * .5 + [-.014, 0, .012]), .050), (*an, .035), (*(w + [-.014, 0, .026]), .035)], 36, 20)
        egg(B, (*(w + [.014, 0, .018]),), (.060, .037, .021), yaw=sd * 0.08)
        foot(B, C, w + [0.020, 0, 0], 0.0, sd, [(-32, .066, .0125, .020), (-13, .084, .0135, .024), (4, .090, .0135, .025), (20, .082, .013, .022), (40, .058, .0115, .017)], splay=0.08)

    def relief(p, n):
        return 0.0035 * noise3(p, 8, 310 + seed) + 0.0015 * noise3(p, 30, 330 + seed, 2)

    ob, co, no, q = sculpt(name, B, 0.0068, 5, skin, relief)
    # Short coat: hairs lie backwards and down, thinner on the snout and the feet.
    ctr = co[q].mean(1)
    area = np.linalg.norm(np.cross(co[q[:, 2]] - co[q[:, 0]], co[q[:, 3]] - co[q[:, 1]]), axis=1)
    k = r.choice(len(q), hairs, p=area / area.sum())
    p, nn = ctr[k] + r.normal(0, 0.003, (hairs, 3)), unit(no[q[k, 0]])
    head = H.turn((1, 0, 0))
    rel = (p - H.o) @ H.M
    onhead = rel[:, 0] > 0.0
    lay = np.where(onhead[:, None], -head, np.array([-1.0, 0, -0.45]))
    lay = lay + r.normal(0, 0.16, (hairs, 3)) + np.stack([0 * p[:, 0], 0.25 * np.sign(p[:, 1]), -0.35 * smooth(0.10, 0.2, np.abs(p[:, 1]))], -1)
    lay = unit(lay - nn * (lay * nn).sum(1, keepdims=True))
    ln = 0.023 * r.uniform(0.6, 1.25, hairs) * smooth(0.02, 0.14, p[:, 2]) * np.where(onhead, 1 - 0.80 * smooth(0.02, 0.24, rel[:, 0]), 1.0) + 0.004
    lift = (0.30 + 0.12 * noise3(p, 6, 350)) * (0.45 + 0.55 * smooth(0.14, 0.32, p[:, 2]))
    HB = Batch()
    kites(HB, p - nn * 0.002, unit(lay + nn * lift[:, None]), np.cross(lay, nn), ln, 0.0024, mat=0, tone=r.normal(0, 0.30, hairs) + 0.9 * noise3(p, 5, 360) - 0.55 * smooth(0.42, 0.56, p[:, 2]) + 0.35 * smooth(0.36, 0.20, p[:, 2]))
    return [ob, C.build(name + "horn", [horn, horn]), E.build(name + "eye", eye), S.build(name + "lids", skin), HB.build(name + "coat", coat)]


def runner(name, mats, L, spec, seed=0, look=0.0, nod=0.0, stride=0.16, sway=0.12, gape=0.0, voxel=0.01, soft=5, tail_up=0.0):
    """Early two-legged dinosaur. Everything is given as a share of the body length L; the hip joint is x = 0."""
    skin, horn, eye = mats
    B, C, E, S = Batch(), Batch(), Batch(), Batch()
    s = spec
    body = s["body"]
    tail = lambda x: sway * np.clip((-x - 0.08) / 0.48, 0, 1) ** 1.5
    up = lambda x: tail_up * np.clip((-x - 0.05) / 0.5, 0, 1) ** 1.3
    k_ = lambda rows: [tuple(np.array(rw) * L) if len(rw) == 5 else tuple(np.array(rw[:5]) * L) + (rw[5],) for rw in rows]
    loft(B, k_([(x, tail(x), z + up(x), w, h, p) for x, z, w, h, p in body]), 190, 40)
    ny, np_ = D(look), D(nod)
    nb, ne = np.array(s["neck"][0], float), np.array(s["neck"][-1], float)
    side = np.array([-math.sin(ny * 0.5), math.cos(ny * 0.5), 0])
    neck = []
    for i, rw in enumerate(s["neck"]):
        t = i / (len(s["neck"]) - 1)
        neck.append((rw[0] - abs(math.sin(ny)) * 0.03 * t, math.sin(ny) * 0.045 * t ** 1.5, rw[1], rw[2], rw[3]))
    loft(B, k_(neck), 50, 30)
    o = np.array(neck[-1][:3])
    F = Frame(o * L, ny, np_)
    q = lambda rows: [tuple(np.array(rw) * L) for rw in rows]
    loft(B, q(s["skull"]), 60, 30, F, 2.5)
    J = Frame(F(np.array(s["joint"]) * L), ny, np_ - D(gape))
    loft(B, q(s["jaw"]), 40, 24, J, 2.3)
    ex, ey, ez, er = s["eye"]
    nx, nyy, nz, nr_ = s["nostril"]
    for sd in (-1, 1):
        egg(B, (np.array([ex - er * .1, sd * (ey - er * .35), ez + er * 1.02]) * L), np.array([er * 1.75, er * .75, er * .50]) * L, F, sd * -0.12, -0.05)
        egg(B, (np.array([ex + er * .1, sd * (ey + er * .05), ez - er * 1.05]) * L), np.array([er * 1.5, er * .50, er * .42]) * L, F, sd * -0.12, 0.0)
        eyeball(E, np.array([ex, sd * (ey - er * .10), ez]) * L, er * L * .88, (0.42, sd * 0.88, 0.12), F)
        lids(S, np.array([ex, sd * (ey - er * .10), ez]) * L, er * L * .88, (0.42, sd * 0.88, 0.12), F, (0.80, 0.95, 1.15))
        egg(E, np.array([nx, sd * nyy, nz]) * L, np.array([nr_ * 1.5, nr_ * .6, nr_]) * L, F, tone=1.0)
        # Hind leg: thigh, shin, long foot, standing on the toes.
        a = stride * sd
        g = s["leg"]
        toe = np.array([g["foot"] + a, sd * g["y"], 0.0])
        ankle = toe + [-g["meta"][0] - 0.10 * a, 0, g["meta"][1] + (0.030 if a < 0 else 0.0) * abs(a) / 0.05]
        hip = np.array([0.0, sd * g["y"] * 0.62, g["hip"]])
        # Knee from the two bone lengths.
        d = ankle - hip
        dist = min(np.linalg.norm(d), (g["femur"] + g["tibia"]) * 0.985)
        c = (g["femur"] ** 2 - g["tibia"] ** 2 + dist ** 2) / (2 * dist)
        hgt = math.sqrt(max(g["femur"] ** 2 - c ** 2, 0))
        u = unit(d)
        fw = unit(np.array([1.0, 0, 0]) - u * u[0])
        knee = hip + u * c + fw * hgt + [0, sd * 0.006, 0]
        R = g["r"]
        mus = (hip + knee) / 2 + [-0.012, 0, 0]
        calf = knee * 0.72 + ankle * 0.28 + [-0.010, 0, 0]
        shin = knee * 0.30 + ankle * 0.70 + [-0.002, 0, 0]
        flat = [(.62, 1.10), (.74, 1.12), (.92, 1.05)] + [(1.0, 1.0)] * 5
        pipe(B, [tuple(np.array([*v, rr]) * L) + fl for fl, (v, rr) in zip(flat, ((hip + [0, -sd * .012, .006], R[0]), (hip * .62 + knee * .38 + [-0.012, sd * .001, 0], R[1]), (knee, R[2]), (calf, R[3]), (shin, R[4]), (ankle, R[5]), (toe * .45 + ankle * .55 + [-.003, 0, 0], R[6]), (toe + [-.004, 0, .012], R[7])))], 54, 20)
        egg(B, np.array([*(toe + [0.0, 0, .009])]) * L, np.array([.016, .013, .0085]) * L)
        foot(B, C, toe * L, 0.0, sd, [(t0, t1 * L, t2 * L, t3 * L) for t0, t1, t2, t3 in g["toes"]])
        pipe(B, [tuple(np.array([*v, rr]) * L) for v, rr in ((toe + [-.006, -sd * .010, .020], .0045), (toe + [-.018, -sd * .014, .010], .0036), (toe + [-.026, -sd * .016, .0055], .0028))], 8, 8)
        # Short arm with three long clawed fingers.
        m = s["arm"]
        sh, el, wr = (np.array(v, float) * [1, sd, 1] for v in (m["shoulder"], m["elbow"], m["wrist"]))
        el, wr = el + [-0.25 * a * 0.3, 0, 0], wr + [-0.25 * a * 0.6, 0, 0.0]
        pipe(B, [tuple(np.array([*v, rr]) * L) for v, rr in ((sh + [0, -sd * .012, .010], m["r"][0]), (sh * .5 + el * .5 + [0, sd * .002, 0], m["r"][1]), (el, m["r"][2]), (wr * .6 + el * .4, m["r"][3]), (wr, m["r"][4]))], 26, 14)
        for k, (spread_, ln) in enumerate(((-0.30, 0.8), (0.0, 1.0), (0.30, 0.92))):
            f = unit(np.array([0.72, sd * spread_ * 0.7, -0.62 - 0.12 * k]))
            e = wr + f * m["finger"] * ln
            pipe(B, [tuple(np.array([*v, rr]) * L) for v, rr in ((wr, m["r"][4] * .75), (wr * .5 + e * .5 + [0.002, 0, 0.003], m["r"][4] * .52), (e, m["r"][4] * .42))], 10, 8)
            claw(C, e * L, f + [-0.1, 0, -0.35], m["finger"] * 0.42 * L, m["r"][4] * .36 * L, 0.35)
    teeth = s.get("teeth", 0)
    if teeth:
        for sd in (-1, 1):
            for t in np.linspace(0.42, 0.96, teeth):
                rows = np.array(s["skull"])
                x = rows[0, 0] + t * (rows[-1, 0] - rows[0, 0])
                w, zc, hh = (np.interp(x, rows[:, 0], rows[:, i]) for i in (3, 2, 4))
                claw(C, np.array([x, sd * w * 0.80, zc - hh * 0.80]) * L, (-0.12, 0, -1), 0.0085 * L * (0.7 + 0.5 * math.sin(t * 23) ** 2), 0.0016 * L, 0.0, F, mat=1)

    def relief(p, n):
        f = 1.4 / L
        return L * (0.0020 * noise3(p, 8 * f, 410 + seed) + 0.0009 * noise3(p, 24 * f, 430 + seed, 2))

    ob = sculpt(name, B, voxel, soft, skin, relief)[0]
    return [ob, C.build(name + "horn", [horn, horn]), E.build(name + "eye", eye), S.build(name + "lids", skin)]


HERR = dict(
    body=[(0.235, .272, .030, .036, .0), (0.190, .262, .036, .045, .05), (0.130, .254, .043, .053, .10), (0.065, .251, .045, .055, .08), (0.0, .254, .040, .050, .0), (-0.060, .257, .030, .041, 0), (-0.140, .257, .020, .030, 0), (-0.250, .251, .0125, .0195, 0), (-0.370, .243, .0080, .0115, 0), (-0.470, .238, .0045, .0060, 0), (-0.560, .235, .0014, .0018, 0)],
    neck=[(0.195, .266, .034, .042), (0.238, .280, .0265, .034), (0.270, .305, .0215, .0270), (0.290, .333, .0195, .0240), (0.305, .354, .0190, .0225)],
    skull=[(-0.012, 0, .000, .0155, .0165), (0.010, 0, .003, .0190, .0205), (0.035, 0, .002, .0180, .0195), (0.060, 0, .000, .0140, .0165), (0.085, 0, -.002, .0112, .0140), (0.104, 0, -.004, .0088, .0110), (0.114, 0, -.006, .0050, .0065)],
    joint=(0.004, 0, -.014), jaw=[(-0.010, 0, -.002, .0130, .0080), (0.020, 0, -.0045, .0135, .0085), (0.050, 0, -.0045, .0108, .0070), (0.080, 0, -.0035, .0085, .0055), (0.100, 0, -.0025, .0060, .0042), (0.107, 0, -.0015, .0030, .0025)],
    eye=(0.036, .0165, .0105, .0052), nostril=(0.104, .0080, .0015, .0016), teeth=11,
    leg=dict(hip=.262, femur=.120, tibia=.112, meta=(.028, .058), foot=.022, y=.034, r=[.047, .040, .0225, .0215, .0125, .0110, .0105, .0115], toes=[(-26, .036, .0056, .011), (0, .050, .0062, .012), (26, .037, .0056, .011)]),
    arm=dict(shoulder=(.205, .032, .246), elbow=(.178, .043, .205), wrist=(.212, .040, .176), finger=.040, r=[.017, .0120, .0088, .0072, .0066]))

EORA = dict(
    body=[(0.215, .282, .022, .029, .0), (0.175, .274, .031, .040, .05), (0.120, .268, .037, .047, .10), (0.060, .266, .038, .048, .10), (0.0, .270, .034, .043, .0), (-0.055, .274, .024, .034, 0), (-0.130, .274, .0165, .0245, 0), (-0.240, .268, .0105, .0160, 0), (-0.360, .260, .0068, .0095, 0), (-0.480, .255, .0040, .0052, 0), (-0.605, .252, .0013, .0016, 0)],
    neck=[(0.180, .278, .024, .032), (0.222, .293, .0180, .0230), (0.255, .324, .0140, .0175), (0.276, .358, .0125, .0150), (0.291, .383, .0130, .0150)],
    skull=[(-0.010, 0, .000, .0115, .0120), (0.008, 0, .0025, .0160, .0165), (0.028, 0, .0020, .0158, .0160), (0.046, 0, .000, .0115, .0125), (0.062, 0, -.0015, .0085, .0095), (0.076, 0, -.0025, .0062, .0070), (0.0835, 0, -.004, .0032, .0038)],
    joint=(0.002, 0, -.0095), jaw=[(-0.008, 0, -.0015, .0100, .0058), (0.014, 0, -.0030, .0112, .0060), (0.036, 0, -.0030, .0088, .0050), (0.058, 0, -.0022, .0062, .0040), (0.0735, 0, -.0014, .0042, .0030), (0.079, 0, -.0008, .0022, .0018)],
    eye=(0.030, .0148, .0072, .0066), nostril=(0.075, .0056, .0008, .0011),
    leg=dict(hip=.268, femur=.110, tibia=.114, meta=(.026, .062), foot=.022, y=.034, r=[.040, .035, .0190, .0180, .0098, .0084, .0078, .0088], toes=[(-28, .036, .0042, .0085), (0, .052, .0046, .009), (27, .038, .0042, .0085)]),
    arm=dict(shoulder=(.178, .026, .252), elbow=(.150, .035, .208), wrist=(.182, .033, .180), finger=.032, r=[.0135, .0092, .0066, .0054, .0048]))


def saurosuchus(name, mats, seed=0, look=0.0, nod=-6.0, sway=0.30, steps=(0.16, -0.20, -0.22, 0.24)):
    """Big hunter of the crocodile line, about 6 m: deep narrow head, straight legs under the body, two rows of small plates on the back. Hip at x = 0."""
    skin, horn, eye = mats
    B, C, E, S = Batch(), Batch(), Batch(), Batch()
    body = [(1.98, 1.230, .130, .190, 0), (1.80, 1.170, .165, .230, .04), (1.58, 1.080, .225, .300, .08), (1.30, 1.030, .265, .345, .12), (0.95, 1.010, .285, .355, .14), (0.60, 1.030, .270, .330, .10), (0.28, 1.070, .235, .285, .04), (0.0, 1.090, .215, .265, 0),
            (-0.30, 1.075, .170, .230, 0), (-0.70, 1.010, .125, .185, 0), (-1.20, .900, .090, .140, 0), (-1.75, .770, .060, .100, 0), (-2.30, .660, .037, .064, 0), (-2.80, .590, .019, .032, 0), (-3.15, .560, .006, .008, 0)]
    tail = lambda x: sway * np.clip((-x - 0.4) / 2.6, 0, 1) ** 1.6
    Q = loft(B, [(x, tail(x), z, w, h, k) for x, z, w, h, k in body], 190, 48)
    ny, np_ = D(look), D(nod)
    H = Frame(np.array([2.26, 0.12 * math.sin(ny), 1.385]), ny, np_)
    loft(B, [(1.72, 0, 1.140, .160, .220), (1.95, 0.01 * look / 10, 1.235, .125, .185), (*H((-0.10, 0, -.015)), .108, .150), (*H((0.06, 0, .0)), .100, .130)], 44, 34)
    loft(B, [(-.05, 0, .010, .080, .100), (0.02, 0, .020, .118, .128), (0.12, 0, .026, .126, .134), (0.22, 0, .026, .108, .126), (0.34, 0, .018, .080, .108), (0.46, 0, .008, .064, .092), (0.57, 0, .000, .056, .078), (0.65, 0, -.008, .046, .062), (0.70, 0, -.018, .026, .038)], 80, 36, H, 2.7)
    J = Frame(H((0.0, 0, -.07)), ny, np_ - D(2.5))
    loft(B, [(-.05, 0, -.030, .082, .050), (0.08, 0, -.050, .096, .062), (0.22, 0, -.046, .074, .050), (0.38, 0, -.036, .054, .038), (0.54, 0, -.030, .046, .034), (0.63, 0, -.026, .034, .028), (0.665, 0, -.022, .014, .014)], 60, 30, J, 2.4)
    for sd in (-1, 1):
        egg(B, (0.150, sd * .088, .122), (.080, .026, .018), H, sd * -0.18, -0.05)  # brow
        egg(B, (0.115, sd * .100, -.030), (.080, .034, .050), H, sd * -0.10, 0.0)   # cheek
        egg(B, (0.420, sd * .058, .070), (.150, .013, .013), H, sd * -0.10, -0.10)  # edge of the snout
        eyeball(E, (0.182, sd * .102, .078), .022, (0.40, sd * 0.88, 0.15), H)
        lids(S, (0.182, sd * .102, .078), .022, (0.40, sd * 0.88, 0.15), H)
        egg(E, (0.660, sd * .030, .012), (.013, .008, .007), H, tone=1.0)
        for i, x in enumerate((0.30, 0.355, 0.41, 0.465, 0.52, 0.57, 0.615)):
            claw(C, H((x, sd * float(np.interp(x, [.3, .46, .57, .65], [.082, .062, .055, .043])), -.066 - .004 * (i % 2))), (0.05, sd * 0.05, -1.0), .034 + .014 * ((i * 5) % 3) / 2, .0085, -0.12, mat=1)
    for sd, st, sh in ((1, steps[0], steps[2]), (-1, steps[1], steps[3])):
        w = np.array([1.50 + st, sd * .235, 0.0])
        el = np.array([1.30 + st * 0.40, sd * .272, .570])
        pipe(B, [(1.52, sd * .120, 1.000, .185), (1.47 + st * .1, sd * .205, .850, .150), (*(el + [0.03, 0, .09]), .112), (*el, .092), (*(el * .45 + w * .55 + [0, 0, .02]), .074), (*(w + [-.015, 0, .130]), .058), (*(w + [.005, 0, .050]), .062)], 40, 22)
        egg(B, (*(w + [.03, 0, .035]),), (.095, .080, .040))
        foot(B, C, w + [0.02, 0, 0], 0.0, sd, [(-44, .120, .023, .040), (-18, .160, .026, .050), (3, .172, .026, .050), (24, .150, .024, .040), (50, .110, .021, .030)], splay=0.10)
        w = np.array([0.02 + sh, sd * .215, 0.0])
        kn = np.array([0.27 + sh * 0.50, sd * .285, .660])
        an = w + [-0.115, 0, .200]
        pipe(B, [(0.0, sd * .090, 1.080, .235), (.080 + sh * .12, sd * .195, .930, .215), (*(kn + [-.050, -sd * .02, .110]), .150), (*kn, .112), (*(kn * .5 + an * .5 + [-.045, 0, .030]), .102), (*(an + [0, 0, .03]), .064), (*(w + [-.055, 0, .075]), .064)], 42, 22)
        egg(B, (*(an + [-.030, 0, -.035]),), (.050, .042, .050))
        egg(B, (*(w + [.015, 0, .040]),), (.135, .080, .044))
        foot(B, C, w + [0.05, 0, 0], 0.0, sd, [(-30, .150, .025, .045), (-12, .190, .028, .055), (4, .205, .028, .055), (20, .180, .026, .048), (42, .110, .021, .030)], splay=0.08)
    top = Q[np.argsort(Q[:, 0])]
    for i, x in enumerate(np.arange(-2.3, 1.95, 0.088)):  # paired plates along the spine
        z, hh, yy = (float(np.interp(x, top[:, 0], top[:, k])) for k in (2, 4, 1))
        q = 0.45 + 0.55 * float(smooth(-2.4, -0.4, x))
        for sd in (-1, 1):
            egg(B, (x + 0.02 * (sd > 0), yy + sd * .036 * q, z + hh + .002), (.050 * q, .030 * q, .024 * q), pitch=0.12, sides=10)

    def relief(p, n):
        fold = noise3(p * [1, 1, 0.5], 9, 720 + seed, 3)
        return 0.010 * noise3(p, 3.2, 700 + seed) + 0.004 * fold + 0.0025 * noise3(p, 26, 710 + seed, 2)

    ob, *_ = sculpt(name, B, 0.0150, 3, skin, relief)
    return [ob, C.build(name + "horn", [horn, horn]), E.build(name + "eye", eye), S.build(name + "lids", skin)]


# ══ SKINS ═══════════════════════════════════════════════════════════════════
def hide(name, back, flank, belly, dark, scale=85.0, band=None, mud=0.16, face=None, rough=0.66, unit_=1.0):
    """Broken colours in three sizes, small scales, darker creases, dust on the back and mud on the feet."""
    def build(g):
        p = g.coord("Object")
        x, y, z = g.xyz(p)
        nz = g.xyz(g.geo("Normal"))[2]
        n1, n2, n3 = g.noise(p, 4.5 / unit_, 5, 0.6), g.noise(p, 17 / unit_, 5, 0.65), g.noise(p, 60 / unit_, 4, 0.7)
        up = nz + (n1 - 0.5) * 0.55
        c = g.mix(g.step(-0.75, -0.05, up), belly, flank)
        c = g.mix(g.step(0.05, 0.75, up), c, back)
        c = g.mix(g.step(0.46, 0.66, n2) * 0.42, c, g.vm("MULTIPLY", c, (0.55, 0.52, 0.50)))
        c = g.mix(g.step(0.55, 0.72, g.noise(p, 9 / unit_, 4, 0.6)) * 0.30, c, g.vm("MULTIPLY", c, (1.45, 1.38, 1.28)))
        if band:
            f, wd, lo, hi = band  # dark bars across back and tail, broken and uneven
            w = g.m("SINE", (x + (n1 - 0.5) * 0.30 * unit_ + g.m("ABSOLUTE", y) * 0.25) * f)
            c = g.mix(g.step(wd - 0.35, wd + 0.75, w + (n2 - 0.5) * 2.2 + (g.noise(p, 8 / unit_, 3) - 0.5) * 1.6) * g.step(lo, hi, z + (n1 - 0.5) * 0.16 * unit_) * 0.60, c, dark)
        if face:
            c = g.mix(g.step(face[1], face[2], x + (n2 - 0.5) * 0.08 * unit_) * 0.55, c, face[0])
        cell = g.voronoi(p, scale, "F1")
        edge = g.voronoi(p, scale, "DISTANCE_TO_EDGE")
        tint = g.voronoi(p, scale, "F1", 1)
        c = g.mix(0.30, c, g.vm("SCALE", c, scale=g.xyz(tint)[0] * 1.5 + 0.25))
        c = g.mix(g.step(0.10, 0.0, edge) * 0.38, c, g.vm("MULTIPLY", c, (0.45, 0.42, 0.40)))
        c = g.mix(g.step(0.06, 0.55, g.attr("cav")) * 0.55, c, g.vm("MULTIPLY", c, (0.35, 0.32, 0.30)))
        c = g.mix(g.step(0.05, 0.75, g.attr("deep")) * 0.55, c, g.vm("MULTIPLY", c, (0.42, 0.38, 0.35)))
        c = g.mix(g.step(-0.10, -0.60, g.attr("cav")) * 0.25, c, g.vm("MULTIPLY", c, (1.4, 1.35, 1.3)))
        dust = g.step(0.45, 1.0, nz) * g.step(0.42, 0.70, n1) * 0.30
        c = g.mix(dust, c, (0.36, 0.275, 0.20))
        c = g.mix(g.step(mud, mud * 0.15, g.attr("low") + (n2 - 0.5) * mud * 0.9) * 0.80, c, g.mix(n3, (0.115, 0.066, 0.040), (0.235, 0.145, 0.092)))
        fold = g.voronoi(g.vm("ADD", g.vm("MULTIPLY", p, (1.0, 1.0, 2.1)), g.vm("SCALE", g.vec(n1, n2, n1), scale=0.10 * unit_)), scale * 0.17, "DISTANCE_TO_EDGE")
        c = g.mix(g.step(0.10, 0.0, fold) * 0.35 * g.step(0.35, 0.6, n1), c, g.vm("MULTIPLY", c, (0.45, 0.42, 0.40)))
        h = g.step(0.0, 0.32, edge) * 0.30 - cell * 0.15 + n2 * 0.8 + n3 * 0.22 + g.step(0.0, 0.14, fold) * 0.75
        return g.bsdf(c, rough, g.bump(h, 0.55, 0.006 * unit_), Specular_IOR_Level=0.35)
    return material(name, build)


def horn_mat(name, light, dark):
    def build(g):
        t = g.attr("tone") + (g.noise(g.coord("Object"), 30, 5) - 0.5) * 0.6
        c = g.mix(g.step(0.0, 1.0, t), light, dark)
        return g.bsdf(c, 0.38, g.bump(g.noise(g.vm("MULTIPLY", g.coord("Object"), (30, 90, 90)), 2.0, 3), 0.3, 0.004), Specular_IOR_Level=0.5)
    return material(name, build)


def eye_mat(name, iris):
    def build(g):
        t = g.attr("tone")
        c = g.mix(g.step(0.165, 0.200, t), (0.004, 0.003, 0.002), iris)
        c = g.mix(g.step(0.27, 0.33, t), c, (0.030, 0.018, 0.010))
        return g.bsdf(c, 0.06, Specular_IOR_Level=0.7, Coat_Weight=0.6, Coat_Roughness=0.03)
    return material(name, build)


HYP = hide("hyp", (0.150, 0.092, 0.050), (0.270, 0.178, 0.098), (0.400, 0.315, 0.210), (0.060, 0.036, 0.022), 150, (26, 0.10, 0.30, 0.46), 0.13, ((0.300, 0.140, 0.062), 0.40, 0.56))
EXA = hide("exa", (0.120, 0.085, 0.058), (0.180, 0.130, 0.090), (0.270, 0.210, 0.150), (0.070, 0.048, 0.034), 160, None, 0.12, ((0.110, 0.080, 0.062), 0.62, 0.90))
HER = hide("her", (0.135, 0.098, 0.052), (0.270, 0.205, 0.118), (0.440, 0.375, 0.265), (0.045, 0.032, 0.020), 60, (9.0, 0.05, 0.92, 1.12), 0.30, ((0.230, 0.110, 0.055), 1.15, 1.5), unit_=2.6)
EOR = hide("eor", (0.060, 0.036, 0.024), (0.135, 0.068, 0.034), (0.420, 0.330, 0.210), (0.022, 0.014, 0.010), 190, (42, 0.15, 0.33, 0.40), 0.07, ((0.280, 0.150, 0.075), 0.36, 0.46), unit_=0.75)
SAU = hide("sau", (0.115, 0.090, 0.058), (0.285, 0.210, 0.128), (0.440, 0.365, 0.255), (0.035, 0.028, 0.020), 34, (5.5, 0.15, 0.75, 1.05), 0.36, ((0.170, 0.110, 0.066), 2.2, 2.7), unit_=3.8)
HORN = horn_mat("horn", (0.340, 0.260, 0.165), (0.050, 0.036, 0.026))
CLAWS = horn_mat("claws", (0.110, 0.078, 0.052), (0.030, 0.022, 0.016))
EYE1, EYE2, EYE3 = eye_mat("eye1", (0.150, 0.062, 0.016)), eye_mat("eye2", (0.050, 0.028, 0.014)), eye_mat("eye3", (0.260, 0.150, 0.030))
COAT = material("coat", lambda g: g.bsdf(g.mix(g.step(-0.7, 0.7, g.attr("tone")), (0.052, 0.034, 0.022), (0.250, 0.175, 0.110)), 0.55, Specular_IOR_Level=0.3))

if TEST:
    p_ = material("floor", lambda g: g.bsdf(g.mix(g.noise(g.pos(), 1.5, 8, 0.7), (0.20, 0.13, 0.085), (0.36, 0.26, 0.18)), 0.9, g.bump(g.noise(g.pos(), 14, 8, 0.7), 0.5, 0.02)))
    mesh_object("floor", [[-60, -60, 0], [60, -60, 0], [60, 60, 0], [-60, 60, 0]], np.array([[0, 1, 2, 3]]), p_)
    assemble("h0", hyperodapedon("hyp0", (HYP, HORN, EYE1), 0, 0, -38), 0, 4, 90)
    assemble("h1", hyperodapedon("hyp1", (HYP, HORN, EYE1), 1, -35, -8, 0.02, (-0.05, 0.05, 0.06, -0.05), -0.12), 2.2, 4.2, 215)
    assemble("h2", hyperodapedon("hyp2", (HYP, HORN, EYE1), 2, 15, -62, 0.05, (0.06, -0.02, -0.06, 0.03), 0.2, 9), -2.2, 4.4, 60)
    log("hyperodapedon")
    assemble("e0", exaeretodon("exa0", (EXA, CLAWS, EYE2, COAT), 0), 10, 4, 90)
    assemble("e1", exaeretodon("exa1", (EXA, CLAWS, EYE2, COAT), 1, 25, -5), 12.4, 4.2, 205)
    log("exaeretodon")
    assemble("r0", runner("herr", (HER, CLAWS, EYE3), 4.0, HERR, 0, 12, -6, 0.055, 0.05, 2, 0.014, 5), 20, 9, 90)
    log("herrerasaurus")
    assemble("o0", runner("eora", (EOR, CLAWS, EYE3), 1.4, EORA, 0, -10, -6, 0.050, 0.07, 1, 0.0042, 5), 30, 3, 90)
    assemble("o1", runner("eora1", (EOR, CLAWS, EYE3), 1.4, EORA, 1, 35, -14, -0.045, -0.08, 0, 0.0042, 5), 31.6, 3.2, 200)
    log("eoraptor")
    sky_world(SUN_AZ, SUN_EL, strength=0.115, clouds=0.5, seed=3.0, horizon_haze=0.6)
    add_sun(SUN_AZ, SUN_EL, 4.6, (1, 0.86, 0.68))
    N_ = {"h": (0, 0, 1.65, 0), "i": (0.2, 1.2, 0.75, 0), "e": (10, -1.5, 1.65, 0), "f": (10.6, 1.4, 0.8, 0), "r": (20, 0, 1.65, 0), "s": (21.3, 5.5, 1.5, 0), "o": (30, 0, 1.0, 0), "p": (30.4, 1.7, 0.7, 0)}
    render(N_, "triassic", exposure=arg("ev", 0.0), look="AgX - Medium High Contrast")
    sys.exit(0)


# ══ LAND ════════════════════════════════════════════════════════════════════
# A river runs from the left to the far right. A dry side channel joins it; its outer bank (the wall) shows the layers.
WATER, HALF = -0.95, 6.6
BX, BY = 10.5, 7.8
CX, CY = -5.8, 3.1    # river shore, close to the hunter on the sand bar
DX, DY = 2.9, -8.0    # under the trees, close to the fallen trunk
CA, SA = math.cos(D(35)), math.sin(D(35))
S0, S1 = math.sin(D(115)), math.cos(D(115))  # up the side channel
T0, T1 = math.sin(D(25)), math.cos(D(25))    # towards its outer bank
TW = 4.6                                     # foot of the outer bank, measured from the middle of the channel


def river(x, y):
    """Distance from the middle of the river (positive on the far side) and position along it."""
    u, v = x * CA + y * SA, y * CA - x * SA
    m = 13.0 + 1.1 * np.sin(u / 7.5 + 0.5) + 9.5 * smooth(3, 24, u) + 6 * smooth(-14, -60, u) + 16 * np.sin(u / 95 + 0.4) * smooth(50, 140, np.abs(u))
    return v - m, u


def bend(s):
    return -0.62 * (np.sqrt(s * s + 64) - 8)


def gully(x, y):
    dx, dy = x - BX, y - BY
    s = dx * S0 + dy * S1
    return s, dx * T0 + dy * T1 - bend(s)


def from_gully(s, t):
    t = t + bend(s)
    return BX + s * S0 + t * T0, BY + s * S1 + t * T1


def worley(x, y, size, seed, jitter=0.9):
    """Cells of drying mud: distance to the nearest border and one random number per cell."""
    r_ = np.random.default_rng(seed)
    px, py, val = r_.uniform(-0.5, 0.5, (3, 256, 256))
    X, Y = x / size, y / size
    ix, iy = np.floor(X).astype(np.int64), np.floor(Y).astype(np.int64)
    f1, f2, idn = np.full(X.shape, 9.0), np.full(X.shape, 9.0), np.zeros(X.shape)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            a, b = (ix + dx) & 255, (iy + dy) & 255
            d = np.hypot(ix + dx + 0.5 + px[a, b] * jitter - X, iy + dy + 0.5 + py[a, b] * jitter - Y)
            new = d < f1
            f2 = np.where(new, f1, np.minimum(f2, d))
            idn = np.where(new, val[a, b] + 0.5, idn)
            f1 = np.where(new, d, f1)
    return (f2 - f1) * size * 0.5, idn


# Footprints of the plant eaters on the soft bank: (x, y, heading, size)
_r = np.random.default_rng(77)
STEPS = []
for px_, py_, h_, n_ in ((-3.6, 4.2, 62, 9), (-0.2, 4.0, -35, 8), (1.4, 5.6, -70, 8), (-2.6, 5.4, 15, 7), (-0.4, 6.9, 200, 7), (0.9, 4.3, 25, 6), (-1.6, 3.6, 95, 6)):
    h = D(90 - h_)
    for i in range(n_):
        for off, sz in ((0.0, 0.058), (0.42, 0.045)):
            sd = 1 if (i + (off > 0)) % 2 else -1
            STEPS.append((px_ + math.cos(h) * (i * 0.24 + off) - math.sin(h) * sd * 0.17 + _r.normal(0, .02), py_ + math.sin(h) * (i * 0.24 + off) + math.cos(h) * sd * 0.17 + _r.normal(0, .02), h + _r.normal(0, .15), sz))


def press(x, y):
    z = np.zeros_like(x)
    for px_, py_, h, sz in STEPS:
        m = np.maximum(np.abs(x - px_), np.abs(y - py_)) < sz * 3.2
        if not m.any():
            continue
        dx, dy = x[m] - px_, y[m] - py_
        a, b = dx * math.cos(h) + dy * math.sin(h), -dx * math.sin(h) + dy * math.cos(h)
        d = np.hypot((a + sz * 0.15) / (sz * 0.95), b / (sz * 0.80))
        for an in (-0.75, -0.35, 0.0, 0.35, 0.75):
            ta, tb = a * math.cos(an) + b * math.sin(an), -a * math.sin(an) + b * math.cos(an)
            d = np.minimum(d, np.hypot((ta - sz * 1.15) / (sz * 0.75), tb / (sz * 0.24)))
        z[m] += -0.016 * (1 - smooth(0.60, 1.10, d)) + 0.007 * np.exp(-((d - 1.35) / 0.28) ** 2)
    return z


def surface(x, y):
    r = np.hypot(x, y)
    rv, u = river(x, y)
    half = HALF + 0.45 * np.sin(u / 4.1) + 0.30 * np.sin(u / 1.9 + 1)
    dn, df = -rv - half, rv - half
    d = np.where(rv < 0, dn, df)
    s, t = gully(x, y)
    roll = 0.42 * fbm(x / 34, y / 34, 4, seed=3) * smooth(9, 50, r) + 0.10 * fbm(x / 6.5, y / 6.5, 3, seed=6) + 0.035 * fbm(x / 1.5, y / 1.5, 3, seed=7)
    near = WATER + 0.70 * smooth(-0.3, 1.7, dn) + 0.25 * smooth(1.6, 8, dn)
    far = WATER + 1.30 * smooth(-0.2, 1.7, df) + 0.35 * smooth(2, 14, df)
    z = np.where(rv < 0, near, far) + roll * smooth(0.4, 5, d) - 0.55 * smooth(0, -3, d)
    # Low sand bar in the river.
    bar = WATER - 0.25 + 0.62 * (1 - ((u - 0.0) / 7.8) ** 2 - ((rv - 0.2) / 3.0) ** 2) + 0.03 * fbm(x / 1.2, y / 1.2, 3, seed=21)
    onbar = smooth(-0.05, 0.10, bar - z) * (np.abs(rv) < 6) * (np.abs(u) < 9)
    z = np.maximum(z, np.where((np.abs(rv) < 6) & (np.abs(u) < 9), bar, -9))
    # Dry side channel.
    win = smooth(-10.8, -5.0, s) * (1 - 0.72 * smooth(8, 17, s)) * (1 - smooth(22, 44, s))
    lev = 1.36 * win * np.exp(-(np.maximum(t - TW, 0) / 7.5) ** 2) * smooth(0.2, 4.2, dn)
    floor = np.where(s > 0, -0.66 + 0.008 * s, -0.66 + 0.012 * s) + 0.05 * fbm(x / 2.4, y / 2.4, 3, seed=23) - 0.07 * np.exp(-((t - 1.7 + 0.8 * np.sin(s / 3.1)) / 0.75) ** 2)
    talus = (0.16 + 0.20 * np.clip(fbm(s / 1.5, s * 0 + 4.0, 3, seed=24) + 0.35, 0, 1)) * np.exp(-np.maximum(TW - 0.25 - t, 0) / 0.42) * np.clip(win * 1.4, 0, 1)
    floor = floor + talus
    floor = WATER + (floor - WATER) * smooth(-0.5, 3.8, dn)
    lo = -8.5 + 3.3 * smooth(-4, -10, s)
    inner, cut = smooth(lo, -1.4, t), smooth(0.10, 0.38, t - TW)
    zc = np.where(t < TW + 0.05, z * (1 - inner) + floor * inner, floor * (1 - cut) + (z + lev) * cut)
    on = (1 - smooth(40, 85, s)) * smooth(-0.4, 0.8, dn) * (rv < 0)
    z = z * (1 - on) + zc * on
    chan = on * np.where(t < TW + 0.05, inner, 1 - cut)
    # A last puddle in the channel.
    pud = np.hypot((s - 6.6) / 1.75, (t - 0.6) / 1.05) + 0.25 * fbm(x / 0.9, y / 0.9, 2, seed=25)
    z = z - 0.40 * smooth(1.25, 0.35, pud) * on
    hills = smooth(700, 3200, r) * (ridged(x / 1500, y / 1500, 5, 0.45, seed=50) * 170 + fbm(x / 480, y / 480, 4, seed=57) * 40) * smooth(-0.35, 0.35, fbm(x / 2900 + 2, y / 2900, 2, seed=59) + 0.05)
    z = z + np.maximum(hills, 0)
    wet = np.maximum(smooth(1.25, 0.02, d + 0.35 * fbm(x / 0.8, y / 0.8, 3, seed=26)), 0) * (1 - onbar)
    wet = np.maximum(wet, onbar * smooth(0.20, 0.03, z - WATER))
    wet = np.maximum(wet, on * smooth(1.9, 0.9, pud))
    sand = np.maximum(onbar, 0.85 * chan * smooth(-0.35, 0.25, fbm(x / 2.1, y / 2.1, 3, seed=27) + 0.12))
    veg = smooth(-0.05, 0.30, fbm(x / 5.5, y / 5.5, 4, seed=28) + 0.12 * smooth(3, 14, r)) * smooth(1.4, 4.0, d) * (1 - smooth(0.05, 0.6, chan))
    crk, pol = np.zeros_like(z), np.full_like(z, 0.5)
    q = (r < 15) | (np.hypot(x - BX, y - BY) < 12)
    if q.any():
        X, Y = x[q], y[q]
        n1 = fbm(X / 2.3, Y / 2.3, 3, seed=31)
        zone = np.maximum(smooth(0.5, 1.2, dn[q]) * smooth(6.0, 3.2, dn[q]) * 0.9, smooth(0.35, 0.75, chan[q]) * smooth(TW - 0.5, TW - 1.5, t[q]))
        mask = zone * smooth(-0.10, 0.10, n1) * (1 - 0.95 * wet[q])
        wx, wy = X + 0.05 * fbm(X / 0.35, Y / 0.35, 3, seed=33), Y + 0.05 * fbm(X / 0.35 + 9, Y / 0.35, 3, seed=34)
        e, idn = worley(wx, wy, 0.30, 5)
        e2, id2 = worley(wx, wy, 0.105, 6)
        width = 0.008 + 0.006 * n1
        c = (1 - smooth(width * 0.4, width * 1.5, e)) * mask
        c2 = (1 - smooth(0.002, 0.006, e2)) * mask * smooth(0.35, 0.65, idn) * 0.55
        tread = press(X, Y)
        calm = 1 - smooth(0.002, 0.010, np.abs(tread))
        c, c2 = c * calm, c2 * calm
        lump = 0.012 * fbm(X / 0.30, Y / 0.30, 3, seed=35) + 0.005 * fbm(X / 0.07, Y / 0.07, 3, seed=36)
        rip = 0.006 * np.sin((X * 0.8 + Y * 0.6 + 0.10 * fbm(X / 0.6, Y / 0.6, 2, seed=37)) * 62) * smooth(0.55, 0.9, sand[q]) * (1 - mask) * smooth(-0.1, 0.2, fbm(X / 1.9, Y / 1.9, 2, seed=38))
        dish = 0.010 * smooth(0.075, 0.012, e) * mask * (1 - c) + 0.010 * (idn - 0.5) * mask
        z[q] = z[q] + lump * (1 - 0.6 * mask) + dish - 0.026 * c - 0.007 * c2 + rip + tread
        crk[q], pol[q] = np.clip(c + c2 + np.clip(-tread / 0.03, 0, 0.35), 0, 1), 0.5 + (idn - 0.5) * mask
    return z, {"wet": wet, "sand": sand, "veg": veg, "crk": crk, "pol": pol}


def h1(x, y):
    return surface(np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float)))[0]


def ground(g):
    """Red-brown flood mud with grey-green patches, pale sand, damp edges, cracks, leaf litter and dust."""
    p = g.pos()
    wet, sand, veg, crk, pol = (g.attr(k) for k in ("wet", "sand", "veg", "crk", "pol"))
    n0, n1, n2, n3 = g.noise(p, 0.13, 6, 0.6), g.noise(p, 1.2, 8, 0.62), g.noise(p, 9, 8, 0.70), g.noise(p, 75, 4, 0.75)
    far = g.step(18, 90, g.vm("LENGTH", p))
    c = g.ramp(n1, (0.30, (0.170, 0.088, 0.050)), (0.50, (0.300, 0.176, 0.104)), (0.72, (0.430, 0.290, 0.188)))
    c = g.mix(g.step(0.52, 0.68, n0) * 0.55, c, g.mix(n2, (0.170, 0.150, 0.095), (0.330, 0.300, 0.205)))
    c = g.mix(0.55, c, g.vm("SCALE", c, scale=pol * 0.9 + 0.55))
    sd = g.mix(g.step(0.30, 0.72, n2), (0.300, 0.215, 0.140), (0.520, 0.410, 0.290))
    c = g.mix(sand * 0.85, c, sd)
    c = g.mix(g.step(0.50, 0.75, n2) * 0.35, c, g.vm("MULTIPLY", c, (0.50, 0.46, 0.44)))
    c = g.mix(g.step(0.56, 0.78, n3) * 0.35, c, g.vm("MULTIPLY", c, (1.55, 1.5, 1.42)))
    # Litter: flakes of dead leaves and dark humus.
    fl = g.voronoi(g.vm("MULTIPLY", p, (1.0, 1.7, 1.0)), 34, "F1", 1)
    fr, fg_, _ = g.xyz(fl)
    fe = g.voronoi(g.vm("MULTIPLY", p, (1.0, 1.7, 1.0)), 34, "F1")
    litter = veg * g.step(0.42, 0.60, n2 * 0.6 + n1 * 0.5)
    leafc = g.mix(fr, (0.070, 0.040, 0.022), (0.300, 0.190, 0.090))
    flake = g.step(0.62, 0.40, fe) * g.step(0.35, 0.45, fg_)
    c = g.mix(litter * 0.75, c, (0.085, 0.056, 0.034))
    c = g.mix(litter * flake * 0.8, c, leafc)
    green = far * g.step(0.44, 0.60, g.noise(p, 0.055, 8, 0.66)) * (1 - sand)
    c = g.mix(green * 0.88, c, g.mix(g.noise(p, 0.5, 9, 0.78), (0.040, 0.056, 0.018), (0.150, 0.155, 0.055)))
    c = g.mix(wet * 0.72, c, g.vm("MULTIPLY", c, (0.34, 0.32, 0.31)))
    c = g.mix(crk * 0.88, c, (0.045, 0.026, 0.017))
    dust = g.step(0.45, 0.70, g.noise(p, 0.55, 5)) * (1 - wet) * (1 - crk) * 0.22
    c = g.mix(dust, c, (0.520, 0.395, 0.280))
    rough = g.m("MAXIMUM", 0.94 - g.m("MULTIPLY", wet, 0.62), 0.16)
    h = n1 * 0.25 + n2 * 0.55 + n3 * 0.22 + litter * flake * 0.5 - crk * 0.5
    return g.bsdf(c, rough, g.bump(h, g.m("SUBTRACT", 0.75, wet * 0.45), 0.022), Specular_IOR_Level=0.45)


def muddy(g):
    """Slow brown water: a mirror at low angles, mud when seen from above."""
    p = g.pos()
    a = g.noise(g.vm("MULTIPLY", p, (1.0, 1.5, 1)), 1.1, 4, 0.55, 0.4)
    b = g.noise(g.vm("MULTIPLY", p, (1.3, 0.9, 1)), 6.5, 3, 0.5, 0.3)
    calm = g.step(0.38, 0.62, g.noise(p, 0.17, 3))
    c = g.mix(g.noise(p, 0.10, 4), (0.120, 0.080, 0.045), (0.205, 0.145, 0.088))
    return g.bsdf(c, 0.045, g.bump(a * 0.8 + b * 0.22, 0.05 + calm * 0.12, 0.05), IOR=1.33, Specular_IOR_Level=0.5)


def holes(x, y):
    inb = np.hypot(x - BX, y - BY) < 7.30
    ina = (np.abs(x - HX) < 2.94) & (np.abs(y - HY) < 2.94)
    return inb | ina | (np.hypot(x - CX, y - CY) < 3.4) | (np.hypot(x - DX, y - DY) < 3.9)


HX, HY = -0.9, 5.2  # middle of the group of plant eaters: this piece of ground has its own fine mesh


def polar(name, cx, cy, r0, R, nr, nt, mat, cutout=False, skip=None):
    r = r0 * (R / r0) ** np.linspace(0, 1, nr)
    a = np.linspace(0, 2 * np.pi, nt, endpoint=False)
    X, Y = cx + r[:, None] * np.cos(a)[None], cy + r[:, None] * np.sin(a)[None]
    X, Y = np.append(X.ravel(), cx), np.append(Y.ravel(), cy)
    z, at = surface(X, Y)
    q = ring_faces(nr, nt)[:, ::-1]
    j = np.arange(nt)
    tri = np.stack([np.full(nt, nr * nt), j, (j + 1) % nt], -1)
    if cutout:
        q = q[~holes(X[q].mean(1), Y[q].mean(1))]
    if skip:
        q = q[~skip(X[q].mean(1), Y[q].mean(1))]
    return mesh_object(name, np.stack([X, Y, z], -1), [q, tri], mat, attrs=at)


GROUND = material("ground", ground)
polar("plain", 0, 0, 0.15, 9000, arg("nr", 1050), arg("nt", 1400), GROUND, True)
polar("channel", BX, BY, 0.12, 7.4, 420, 1000, GROUND)
polar("shore", CX, CY, 0.12, 3.5, 300, 720, GROUND, False, lambda x, y: (np.abs(x - HX) < 2.94) & (np.abs(y - HY) < 2.94))
polar("grove", DX, DY, 0.12, 4.0, 300, 720, GROUND)
n_ = arg("hero", 500)
X_, Y_ = np.meshgrid(np.linspace(HX - 3, HX + 3, n_), np.linspace(HY - 3, HY + 3, n_))
z_, at_ = surface(X_.ravel(), Y_.ravel())
i_, j_ = np.meshgrid(np.arange(n_ - 1), np.arange(n_ - 1), indexing="ij")
mesh_object("bank", np.stack([X_.ravel(), Y_.ravel(), z_], -1), np.stack([i_ * n_ + j_, i_ * n_ + j_ + 1, (i_ + 1) * n_ + j_ + 1, (i_ + 1) * n_ + j_], -1).reshape(-1, 4), GROUND, attrs=at_)
q_ = 3500.0
mesh_object("river", [[-q_, -q_, WATER], [q_, -q_, WATER], [q_, q_, WATER], [-q_, q_, WATER]], np.array([[0, 1, 2, 3]]), material("muddy", muddy))
log("ground")


# ── The cut bank: layers of flood mud, a band of volcanic ash, sand, soil with roots ──
ASH0, ASH1 = 0.22, 0.41  # height of the ash band


def layer_height(s, z):
    """Height inside the pile of layers; the layers sag and rise a little along the bank."""
    return z + 0.010 * s + 0.055 * fbm(s / 4.5, s * 0 + 1.7, 2, seed=41) + 0.012 * fbm(s / 0.7, s * 0 + 2.9, 2, seed=42)


def wall_offset(s, z, top, base):
    """How far the face stands out towards the visitor."""
    H = np.clip((z - base) / np.maximum(top - base, 0.05), 0, 1)
    lay = layer_height(s, z)
    off = 0.20 * (top - z)
    off += 0.16 * fbm(s / 1.5, z / 1.3, 3, seed=43) * (1 - 0.4 * H)
    off -= 0.13 * ridged(s / 0.95, z / 4.5 + 3, 3, 0.5, seed=44) * (1.05 - H) * smooth(0, 0.12, 1 - H)
    band = lambda a, b, e=0.018: smooth(a - e, a + e, lay) * smooth(b + e, b - e, lay)
    off += 0.045 * band(ASH0, ASH1) + 0.060 * band(0.86, 1.00) - 0.030 * band(-0.27, -0.12) + 0.05 * smooth(1.10, 1.22, lay)
    e, idn = worley(s + 0.03 * fbm(s / 0.2, z / 0.2, 2, seed=45), z * 1.35, 0.15, 7)
    e2, id2 = worley(s, z * 1.25, 0.055, 8)
    mud = 1 - 0.75 * band(ASH0, ASH1)
    patch = smooth(-0.12, 0.28, fbm(s / 0.55, z / 0.40, 3, seed=47))  # blocky cracks only here and there
    off += 0.022 * fbm(s / 0.9, lay / 0.035, 3, seed=48) * (1 - 0.6 * patch)  # thin beds
    off += mud * (0.006 + 0.022 * patch) * (idn - 0.5) - mud * (0.002 + 0.018 * patch) * (1 - smooth(0.002, 0.012, e)) + (0.4 + 0.6 * mud) * (0.3 + 0.7 * patch) * (0.010 * (id2 - 0.5) - 0.006 * (1 - smooth(0.001, 0.005, e2)))
    off += 0.012 * fbm(s / 0.12, z / 0.09, 3, seed=46)
    return off, lay


def wall_point(s, z):
    s, z = np.atleast_1d(np.asarray(s, float)), np.atleast_1d(np.asarray(z, float))
    top = h1(*from_gully(s, TW + 0.42 + 0 * s))
    base = h1(*from_gully(s, TW - 0.8 + 0 * s)) - 0.25
    off, _ = wall_offset(s, z, top, base)
    x, y = from_gully(s, TW + 0.05 - off)
    return np.stack([x, y, z], -1)


def strata(g):
    p = g.pos()
    lay = g.attr("lay") + (g.noise(p, 14, 5, 0.65) - 0.5) * 0.022
    n1, n2, n3 = g.noise(p, 2.2, 6, 0.6), g.noise(p, 13, 7, 0.68), g.noise(p, 80, 4, 0.75)
    tall = g.noise(g.vm("MULTIPLY", p, (1, 1, 0.28)), 7.0, 5, 0.6)
    red = g.mix(g.step(0.30, 0.72, n1 * 0.5 + n2 * 0.5), (0.170, 0.070, 0.040), (0.360, 0.185, 0.110))
    grey = g.mix(n2, (0.185, 0.180, 0.125), (0.380, 0.365, 0.270))
    mott = g.mix(g.step(0.56, 0.66, tall) * 0.85, red, grey)          # grey-green root traces in red mud
    dark = g.mix(g.step(0.60, 0.72, tall) * 0.5, g.mix(n2, (0.115, 0.055, 0.036), (0.255, 0.140, 0.090)), grey)
    fine = g.m("SINE", lay * 420 + n1 * 9)
    ash = g.mix(g.step(0.35, 0.70, n2), (0.440, 0.405, 0.350), (0.640, 0.600, 0.530))
    ash = g.mix(g.step(0.2, 0.9, fine) * 0.22, ash, (0.470, 0.420, 0.360))
    sandc = g.mix(g.step(-0.2, 0.9, g.m("SINE", lay * 260 + n1 * 26)) * 0.5, g.mix(n2, (0.330, 0.245, 0.155), (0.520, 0.415, 0.280)), (0.240, 0.165, 0.105))
    soil_ = g.mix(n2, (0.105, 0.062, 0.038), (0.265, 0.165, 0.102))
    e = 0.012
    c = g.mix(g.step(-0.27 - e, -0.27 + e, lay), mott, grey)
    c = g.mix(g.step(-0.12 - e, -0.12 + e, lay), c, mott)
    c = g.mix(g.step(ASH0 - 0.006, ASH0 + 0.006, lay), c, ash)
    c = g.mix(g.step(ASH1 - 0.02, ASH1 + 0.03, lay), c, dark)
    c = g.mix(g.step(0.60, 0.74, lay), c, mott)
    c = g.mix(g.step(0.86 - e, 0.86 + e, lay), c, sandc)
    c = g.mix(g.step(1.00 - e, 1.00 + e, lay), c, soil_)
    # Mud washed down over the face, crevices, dust on the ledges.
    run = g.step(0.56, 0.74, g.noise(g.vm("MULTIPLY", p, (1, 1, 0.12)), 5.5, 5, 0.6))
    c = g.mix(run * 0.34, c, g.vm("MULTIPLY", red, (0.9, 0.95, 1.0)))
    c = g.mix(g.step(0.03, 0.45, g.attr("cav")) * 0.55, c, g.vm("MULTIPLY", c, (0.34, 0.31, 0.30)))
    c = g.mix(g.step(0.05, 0.55, g.attr("deep")) * 0.45, c, g.vm("MULTIPLY", c, (0.40, 0.36, 0.34)))
    c = g.mix(g.step(0.55, 0.78, n3) * 0.30, c, g.vm("MULTIPLY", c, (1.5, 1.45, 1.4)))
    up = g.xyz(g.geo("Normal"))[2]
    c = g.mix(g.step(0.45, 0.90, up) * 0.55, c, (0.330, 0.215, 0.140))
    return g.bsdf(c, 0.92, g.bump(n2 * 0.6 + n3 * 0.3 + fine * 0.05, 0.7, 0.014), Specular_IOR_Level=0.35)


STRATA = material("strata", strata)
SA0, SA1 = -10.6, 17.0
ns, nq, lip = arg("ws", 1750), 150, 10
s_ = np.linspace(SA0, SA1, ns)
top_ = h1(*from_gully(s_, TW + 0.42 + 0 * s_))
base_ = h1(*from_gully(s_, TW - 0.8 + 0 * s_)) - 0.25
q_ = np.linspace(0, 1, nq)
S_ = np.repeat(s_[:, None], nq, 1)
Zw = base_[:, None] + (top_ - base_)[:, None] * q_[None]
off_, lay_ = wall_offset(S_, Zw, top_[:, None], base_[:, None])
Tw = TW + 0.05 - off_
k_ = np.arange(1, lip + 1) / lip
Tl = Tw[:, -1:] + (TW + 0.62 - Tw[:, -1:]) * k_[None]
Sl = np.repeat(s_[:, None], lip, 1)
xl, yl = from_gully(Sl, Tl)
Zl = h1(xl.ravel(), yl.ravel()).reshape(ns, lip)
Zl = np.maximum(Zl, Zw[:, -1:] * (1 - k_) + Zl * k_) + 0.012 * (1 - k_) - 0.004
S_, Tw, Zw = np.concatenate([S_, Sl], 1), np.concatenate([Tw, Tl], 1), np.concatenate([Zw, Zl], 1)
lay_ = np.concatenate([lay_, layer_height(Sl, Zl) * 0 + 1.3], 1)
xw, yw = from_gully(S_, Tw)
m_ = nq + lip
i_, j_ = np.meshgrid(np.arange(ns - 1), np.arange(m_ - 1), indexing="ij")
Qw = np.stack([i_ * m_ + j_, i_ * m_ + j_ + 1, (i_ + 1) * m_ + j_ + 1, (i_ + 1) * m_ + j_], -1).reshape(-1, 4)
Pw = np.stack([xw, yw, Zw], -1).reshape(-1, 3)
nrm = np.zeros_like(Pw)
fn = np.cross(Pw[Qw[:, 2]] - Pw[Qw[:, 0]], Pw[Qw[:, 3]] - Pw[Qw[:, 1]])
for k in range(4):
    for ax in range(3):
        nrm[:, ax] += np.bincount(Qw[:, k], fn[:, ax], len(Pw))
nrm = unit(nrm)
if (nrm[:, 0] * T0 + nrm[:, 1] * T1).mean() > 0:
    nrm, Qw = -nrm, Qw[:, ::-1]
i_, j_ = edges_of(Qw)
deg = np.bincount(i_, minlength=len(Pw))
blur = lambda v: np.stack([np.bincount(i_, v[j_, k], len(Pw)) for k in range(3)], -1) / deg[:, None]
a_ = blur(blur(Pw))
cav = ((a_ - Pw) * nrm).sum(1) / 0.010
for _ in range(10):
    a_ = blur(a_)
deep = ((a_ - Pw) * nrm).sum(1) / 0.045
mesh_object("wall", Pw, Qw, STRATA, attrs={"lay": lay_.ravel(), "cav": np.clip(cav, -1, 1), "deep": np.clip(deep, -1, 1)})
log("wall")


# ══ PLANTS ══════════════════════════════════════════════════════════════════
# Seed ferns with forked leaves (Dicroidium), conifers, cycads, ferns, horsetails. No grass and no flowers: neither existed.
def fork_template(pairs=7, slim=1.0):
    """One leaf in the plane, length 1: a stalk that forks like a Y, leaflets on both arms. Rows: u, v, angle, length, width."""
    st, rows = 0.33, [(0, 0, 0, 0.35, 0.022)]
    for t in (0.17, 0.24, 0.31):
        rows += [(t, 0, sd * D(56), 0.055 + 0.12 * (t - 0.1), 0.055) for sd in (-1, 1)]
    for arm in (-1, 1):
        a0 = arm * D(21)
        rows.append((st, 0, a0, 0.70, 0.016))
        for i in range(pairs):
            q = (i + 0.35) / pairs
            rows += [(st + math.cos(a0) * q * 0.65, math.sin(a0) * q * 0.65, a0 + sd * D(50), 0.128 * (1 - 0.50 * q ** 1.5) * slim, 0.090 * (1 - 0.42 * q) * 7 / pairs) for sd in (-1, 1)]
        rows.append((st + math.cos(a0) * 0.63, math.sin(a0) * 0.63, a0, 0.085, 0.042))
    return np.array(rows)


FORK, FORK5 = fork_template(8), fork_template(5)


def fork_leaves(B, base, d, up, L, tpl=FORK, droop=0.22, tone=0.0, mat=1):
    base, d, up = (np.asarray(a, float).reshape(-1, 3) for a in (base, d, up))
    d = unit(d)
    n = unit(up - d * (up * d).sum(1, keepdims=True))
    s = np.cross(n, d)
    L = np.broadcast_to(np.asarray(L, float), (len(base),))
    dr = np.broadcast_to(np.asarray(droop, float), (len(base),))[:, None, None]
    u, v, a, l, w = tpl.T
    P = base[:, None] + L[:, None, None] * (u[None, :, None] * d[:, None] + v[None, :, None] * s[:, None] - dr * (u ** 2 + 0.6 * v ** 2)[None, :, None] * n[:, None])
    dd = unit(np.cos(a)[None, :, None] * d[:, None] + np.sin(a)[None, :, None] * s[:, None] - 2 * dr * (u * np.cos(a) + 0.6 * v * np.sin(a))[None, :, None] * n[:, None])
    sd = np.broadcast_to(-np.sin(a)[None, :, None] * d[:, None] + np.cos(a)[None, :, None] * s[:, None], P.shape)
    tn = np.broadcast_to(np.asarray(tone, float), (len(base),))[:, None] + 0.10 * np.sin(np.arange(len(tpl)) * 2.7)[None]
    kites(B, P, dd, sd, (L[:, None] * l[None]).ravel(), (L[:, None] * w[None]).ravel(), mat, tn.ravel())


def around(e):
    ref = Z if abs(e[2]) < 0.9 else np.array([1.0, 0, 0])
    u = unit(np.cross(e, ref))
    return u, np.cross(e, u)


def trunk(B, path, rad, sides=30, lobes=0.12, flare=0.9, seed=0, mat=0):
    """A stem with rounded ribs that spread into the roots."""
    P = np.asarray(path, float)
    a = np.linspace(0, 2 * np.pi, sides + 1)
    h = P[:, 2] - P[0, 2]
    f = flare * np.exp(-h / 0.28)
    r_ = np.random.default_rng(seed)
    p1, p2 = r_.uniform(0, 6.28, 2)
    R = rad[:, None] * (1 + lobes * (np.cos(5 * a + p1)[None] + 0.5 * np.cos(3 * a + p2)[None]) + f[:, None] * (0.7 + 0.6 * np.maximum(np.cos(5 * a + p1), 0)[None]))
    v = np.stack([P[:, 0, None] + R * np.cos(a), P[:, 1, None] + R * np.sin(a), np.repeat(P[:, 2, None], sides + 1, 1)], -1)
    n, m = len(P), sides + 1
    i, j = np.meshgrid(np.arange(n - 1), np.arange(sides), indexing="ij")
    uv = np.stack([np.repeat((a / 6.283)[None], n, 0) * 9, np.repeat(h[:, None] * 2.2, m, 1)], -1)
    B.add(v.reshape(-1, 3), np.stack([i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j], -1).reshape(-1, 4), uv.reshape(-1, 2), mat=mat)


def seed_tree(name, mats, seed, H=11.0, r0=0.20, bare=0.32, levels=5, leaf=0.30, per=20, wide=1.0, tpl=FORK5, stems=1):
    """Corystosperm tree or shrub: forking branches, tufts of forked leaves at the ends of the twigs."""
    r = np.random.default_rng(seed)
    B = Batch()
    bs, dr, up, ln, tn = [], [], [], [], []

    def tuft(p, e, n, spread=1.0):
        k = r.uniform(0, 1, n)
        d = np.concatenate([spiral_dirs(1, e, r, o) for o in 0.35 + 1.05 * k * spread])
        bs.append(p - np.outer(k * 0.16 * leaf / 0.3, e))
        dr.append(d)
        up.append(np.repeat(unit(e + [0, 0, 0.5])[None], n, 0))
        ln.append(leaf * r.uniform(0.65, 1.15, n))
        tn.append(0.25 - 0.5 * k + r.normal(0, 0.14, n))

    def grow(p, d, L, rad, lev, ctr):
        t = np.linspace(0, 1, 7)
        P = p + np.outer(t * L, d) + np.outer(np.sin(np.pi * t), r.normal(0, 0.055 * L, 3)) + np.outer(t ** 2, [0, 0, 0.07 * L])
        v, f, uv = tube(P, rad * (1 - 0.28 * t), 10 if lev > 2 else 5, (6, 3), cap=False)
        B.add(v, f, uv, mat=0)
        e = unit(P[-1] - P[-2])
        if lev <= 1:
            for q in (3, 5):
                tuft(P[q], unit(e + r.normal(0, 0.7, 3)), max(2, per // 4))
        if lev == 0:
            tuft(P[-1], e, per)
            return
        k = 3 if r.uniform() < 0.42 else 2
        u, w = around(e)
        az = r.uniform(0, 6.28)
        for i in range(k):
            ang = r.uniform(0.35, 0.72) * wide * (0.55 if i == 0 else 1.0)
            a = az + i * 6.283 / k + r.normal(0, 0.25)
            nd = math.cos(ang) * e + math.sin(ang) * (math.cos(a) * u + math.sin(a) * w)
            out = np.array([*(P[-1] - ctr)[:2], 0])
            nd = unit(nd + [0, 0, 0.10] + 0.10 * out / (np.linalg.norm(out) + 0.2))
            grow(P[-1], nd, L * r.uniform(0.64, 0.92), rad * (0.76 if k == 2 else 0.66), lev - 1, ctr)

    L0 = H * (1 - bare) * (0.30 if levels > 3 else 0.36)
    for k in range(stems):
        a = r.uniform(0, 6.28)
        lean = np.array([math.cos(a), math.sin(a), 0]) * (r.uniform(0.02, 0.10) if stems == 1 else r.uniform(0.35, 0.65))
        z = np.concatenate([np.linspace(-0.25, 0.8, 9) * min(1, H * bare / 2.5), np.linspace(0.36, 1, 12) * H * bare]) if stems == 1 else np.linspace(-0.05, H * bare, 7)
        z = np.unique(z)
        t = z / (H * bare)
        path = np.stack([lean[0] * z + 0.05 * H * bare * np.sin(t * 2.6 + seed), lean[1] * z + 0.04 * H * bare * np.sin(t * 3.3 + k), z], -1)
        rad = r0 * (1 - 0.30 * np.clip(t, 0, 1))
        if stems == 1:
            trunk(B, path, rad, seed=seed)
        else:
            v, f, uv = tube(path, rad, 8, (6, 3))
            B.add(v, f, uv, mat=0)
        grow(path[-1], unit(path[-1] - path[-2]), L0, rad[-1] * 0.95, levels, np.array([0, 0, 0.0]))
    fork_leaves(B, np.concatenate(bs), np.concatenate(dr), np.concatenate(up), np.concatenate(ln), tpl, r.uniform(0.12, 0.38, sum(map(len, ln))), np.concatenate(tn))
    return B.build(name, mats, link=False)


def conifer(name, mats, seed, H=20.0, r0=0.36, bare=0.42, reach=0.19, top=0.5, whorls=17):
    """Tall conifer with uneven whorls: broken stubs below, sagging boughs above."""
    r = np.random.default_rng(seed)
    B = Batch()
    z = np.linspace(-0.4, H, 44)
    k = np.clip(z / H, 0, 1)
    path = np.stack([0.02 * H * np.sin(k * 3 + seed), 0.016 * H * np.sin(k * 2.3 + 2 * seed), z], -1)
    v, f, uv = tube(path, r0 * (1 + 0.6 * np.exp(-(z + 0.1) / 0.5)) * (1 - 0.86 * k) + 0.02, 22, (7, 2.2))
    B.add(v, f, uv, mat=0)
    at = lambda h: np.array([np.interp(h, z, path[:, i]) for i in range(3)])
    for _ in range(7):
        a, h = r.uniform(0, 6.28), H * r.uniform(0.12, bare)
        d = np.array([math.cos(a), math.sin(a), r.uniform(-0.2, 0.25)])
        v, f, uv = tube(at(h) + np.outer(np.linspace(0, 1, 5), d * r.uniform(0.5, 1.6)), 0.035 * np.linspace(1, 0.35, 5), 6)
        B.add(v, f, uv, mat=0)
    hs = H * (bare + (1 - bare) * (np.arange(whorls) + r.uniform(-0.35, 0.35, whorls)) / whorls)
    for h in hs:
        c = np.clip((h / H - bare) / (1 - bare), 0, 1)
        shape = (1 - top) * (1 - c) ** 0.75 + top * (0.50 + 0.62 * c - 0.82 * c ** 5)
        for j in range(r.integers(4, 8)):
            if r.uniform() < 0.10:
                continue
            a = r.uniform(0, 6.28) if j else r.uniform(0, 1)
            a = j * 2.39996 + h * 5
            L = H * reach * max(shape, 0.07) * r.uniform(0.55, 1.18)
            d, sdv = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
            t = np.linspace(0, 1, 10)
            lift = 0.10 + 0.55 * c
            P = at(h) + np.outer(t * L, d) + np.outer(L * (lift * t - 0.42 * t ** 2 + 0.20 * t ** 4), Z) + np.outer(np.sin(t * 3) * L * r.normal(0, 0.05), sdv)
            v, f, uv = tube(P, 0.052 * (1.08 - t) * (L / 4) ** 0.7 + 0.006, 5, cap=False)
            B.add(v, f, uv, mat=0)
            for s in np.linspace(0.26, 1.0, max(5, int(L * 3.6))):
                b = np.array([np.interp(s, t, P[:, i]) for i in range(3)])
                for sd in ((-1, 1) if s < 0.99 else (0,)):
                    dd = unit(d * 0.8 + sdv * sd * r.uniform(0.6, 1.1) + [0, 0, r.normal(-0.10, 0.18)])
                    l2 = (0.30 + 0.62 * (1 - s)) * min(1.0, L / 3) * r.uniform(0.6, 1.3) + 0.14
                    nn = int(46 * l2 / 0.5) + 8
                    tt = r.uniform(0, 1, nn)
                    ld = spiral_dirs(nn, dd, r, 0.70)
                    kites(B, b + np.outer(tt * l2, dd) + np.outer(tt ** 2 * l2, [0, 0, -0.18]), ld, unit(np.cross(ld, dd)), r.uniform(0.10, 0.18, nn), 0.036, tone=(0.35 * c - 0.2) + 0.25 * s - 0.1 + r.normal(0, 0.15, nn))
    return B.build(name, mats, link=False)


def cycad(name, mats, seed, stem=0.5, leaves=24, length=1.2):
    r = np.random.default_rng(seed)
    B = Batch()
    z = np.linspace(-0.2, stem, 12)
    v, f, uv = tube(np.stack([z * 0.05, z * 0, z], -1), 0.17 * (1 + 0.12 * np.sin(z * 30)) * (1 - 0.2 * z / max(stem, 0.1)), 20, (9, 12))
    B.add(v, f, uv, mat=2)
    for i in range(leaves):
        k = i / leaves
        h = i * 2.39996 + r.normal(0, 0.15)
        lift, L = 1.35 - 1.35 * k + r.normal(0, 0.08), length * r.uniform(0.75, 1.15)
        t = np.linspace(0, 1, 16)
        ang = lift - r.uniform(0.9, 1.4) * t ** 1.4
        o = np.concatenate([[0], np.cumsum(np.cos(ang[:-1]) * L / 15)])
        u = np.concatenate([[0], np.cumsum(np.sin(ang[:-1]) * L / 15)])
        d, s = np.array([math.cos(h), math.sin(h), 0]), np.array([-math.sin(h), math.cos(h), 0])
        P = np.array([stem * 0.05, 0, stem - 0.02]) + np.outer(o, d) + np.outer(u, Z) + np.outer(t ** 2 * L * r.normal(0, 0.08), s)
        v, f, uv = tube(P, 0.011 * (1.2 - t), 5, cap=False)
        B.add(v, f, uv, mat=1, tone=-0.3)
        n = 34
        tp = np.linspace(0.12, 0.99, n)
        base = np.stack([np.interp(tp, t, P[:, j]) for j in range(3)], -1)
        tan = unit(np.stack([np.interp(tp, t, np.gradient(P[:, j])) for j in range(3)], -1))
        ll = 0.22 * np.sin(np.pi * np.clip(0.10 + 0.86 * tp, 0, 1)) ** 0.6 * L
        for sd in (-1, 1):
            kites(B, base, unit(s * sd + tan * 0.55 + [0, 0, 0.12]), tan, ll, 0.028, tone=0.15 - (0.4 if k < 0.8 else 0.95) * k + r.normal(0, 0.08, n))
    return B.build(name, mats, link=False)


def horsetails(name, mats, seed, stems=9, H=1.5, wide=0.32):
    """A clump of Neocalamites: jointed stems with whorls of long narrow leaves."""
    r = np.random.default_rng(seed)
    B = Batch()
    for _ in range(stems):
        a, q = r.uniform(0, 6.28), wide * r.uniform(0, 1) ** 0.6
        o = np.array([q * math.cos(a), q * math.sin(a), 0])
        h, rad = H * r.uniform(0.45, 1.12), r.uniform(0.009, 0.015)
        lean = np.array([math.cos(a), math.sin(a), 0]) * r.uniform(0.02, 0.22) + r.normal(0, 0.05, 3) * [1, 1, 0]
        joint = r.uniform(0.10, 0.14)
        z = np.linspace(-0.08, h, int(h / joint) * 2 + 3)
        P = o + np.outer(z, Z) + np.outer(z ** 2 / h, lean)
        v, f, uv = tube(P, rad * (1.05 - 0.75 * np.clip(z / h, 0, 1)), 8, (12, 1 / joint))
        B.add(v, f, uv, mat=3)
        zj = np.arange(joint * 2, h, joint)
        zj = zj[zj > h * r.uniform(0.15, 0.4)]
        if not len(zj):
            continue
        m = 14
        ph = np.arange(m) * 6.283 / m
        c = np.repeat(np.stack([np.interp(zj, z, P[:, i]) for i in range(3)], -1), m, 0)
        aa = np.tile(ph, len(zj)) + np.repeat(np.arange(len(zj)) * 0.22, m)
        rise = np.tile(r.uniform(0.75, 1.15, m), len(zj))
        d = np.stack([np.cos(aa), np.sin(aa), rise], -1)
        L = 0.17 * np.repeat(0.45 + 0.75 * np.sin(np.pi * np.clip(0.2 + 0.75 * zj / h, 0, 1)), m) * r.uniform(0.75, 1.15, len(c))
        blades(B, c, d, L, 0.0075, 0.55, 3, mat=1, tone=np.repeat(0.3 * zj / h - 0.1, m) + r.normal(0, 0.12, len(c)))
    return B.build(name, mats, link=False)


def rosette(name, mats, seed, n=8, L=0.17):
    """A seedling: a few small forked leaves close to the ground."""
    r = np.random.default_rng(seed)
    B = Batch()
    a = np.arange(n) * 2.39996 + r.uniform(0, 6)
    lift = r.uniform(0.25, 1.1, n)
    d = np.stack([np.cos(a) * np.cos(lift), np.sin(a) * np.cos(lift), np.sin(lift)], -1)
    fork_leaves(B, np.zeros((n, 3)) - [0, 0, 0.005], d, np.repeat(Z[None], n, 0) - d * 0.3, L * r.uniform(0.6, 1.2, n), FORK5, r.uniform(0.2, 0.5, n), r.normal(0, 0.2, n))
    return B.build(name, mats, link=False)


def snag(name, mats, seed, L=3.2, r0=0.15, stubs=4, root=True):
    """A dead trunk washed down by a flood."""
    r = np.random.default_rng(seed)
    B = Batch()
    x = np.linspace(-L / 2, L / 2, 40)
    k = (x + L / 2) / L
    path = np.stack([x, 0.06 * L * np.sin(k * 3 + seed), 0.02 * L * np.sin(k * 4)], -1)
    a = np.linspace(0, 2 * np.pi, 29)
    R = r0 * (1 - 0.45 * k)[:, None] * (1 + 0.10 * np.cos(5 * a + 1)[None] + 0.05 * np.cos(9 * a + k[:, None] * 4) + (0.9 * np.exp(-k * 14)[:, None] if root else 0))
    v = np.stack([np.repeat(path[:, 0, None], 29, 1), path[:, 1, None] + R * np.cos(a), path[:, 2, None] + R * np.sin(a)], -1)
    i, j = np.meshgrid(np.arange(39), np.arange(28), indexing="ij")
    B.add(v.reshape(-1, 3), np.stack([i * 29 + j, i * 29 + j + 1, (i + 1) * 29 + j + 1, (i + 1) * 29 + j], -1).reshape(-1, 4), np.stack([np.repeat(a[None], 40, 0), np.repeat(k[:, None] * L, 29, 1)], -1).reshape(-1, 2))
    for e, q in ((0, True), (39, False)):
        c = v[e, :-1].mean(0) + [(-0.03 if q else 0.05), 0, 0]
        w = np.concatenate([v[e, :-1], c[None]])
        jj = np.arange(28)
        fc = np.stack([np.full(28, 28), jj, (jj + 1) % 28], -1)
        B.add(w, fc if q else fc[:, ::-1])
    for _ in range(stubs):
        t = r.uniform(0.35, 0.95)
        o = np.array([np.interp(t, k, path[:, i]) for i in range(3)])
        an = r.uniform(-0.3, 3.4)
        d = unit(np.array([0.6, math.cos(an), math.sin(an)]))
        v2, f, uv = tube(o + np.outer(np.linspace(0, 1, 7), d * r.uniform(0.25, 0.8)) + np.outer(np.linspace(0, 1, 7) ** 2, r.normal(0, 0.08, 3)), 0.032 * np.linspace(1, 0.3, 7), 8)
        B.add(v2, f, uv)
    if root:
        for q in range(8):
            an = q * 0.785 + r.normal(0, 0.2)
            d = np.array([-0.25, math.cos(an), math.sin(an)])
            t = np.linspace(0, 1, 9)
            p = path[0] + np.outer(t * r.uniform(0.25, 0.55), d) + np.outer(np.sin(t * 5) * 0.03, r.normal(size=3))
            v2, f, uv = tube(p, 0.045 * (1.08 - t), 8)
            B.add(v2, f, uv)
    return B.build(name, mats, link=False)


def twig(name, mat, seed):
    r = np.random.default_rng(seed)
    B = Batch()
    t = np.linspace(0, 1, 9)
    P = np.stack([t - 0.5, 0.08 * np.sin(t * 4 + seed), 0.02 * np.sin(t * 7)], -1)
    B.add(*tube(P, 0.016 * (1.1 - 0.7 * t), 6)[:2])
    for q in (3, 5, 6):
        d = unit(np.array([0.7, r.choice([-1, 1]) * 0.7, r.uniform(0, 0.25)]))
        B.add(*tube(P[q] + np.outer(t * r.uniform(0.15, 0.4), d), 0.009 * (1.1 - 0.8 * t), 5)[:2])
    return B.build(name, mat, link=False)


def bark(name, a, b, k=(6, 6, 0.9)):
    return material(name, lambda g: g.bsdf(
        g.mix(g.step(0.60, 0.75, g.noise(g.coord("Object"), 1.7, 6)) * 0.5, g.mix(g.noise(g.vm("MULTIPLY", g.coord("Object"), k), 2.6, 8, 0.68), a, b), (0.33, 0.31, 0.26)), 0.9,
        g.bump(g.noise(g.vm("MULTIPLY", g.coord("Object"), k), 3.2, 7, 0.65), 1.0, 0.03)))


BARK = bark("cbark", (0.060, 0.040, 0.028), (0.250, 0.180, 0.130))
SBARK = bark("sbark", (0.075, 0.058, 0.045), (0.290, 0.235, 0.180), (9, 9, 1.3))
DEAD = bark("dead", (0.120, 0.095, 0.075), (0.400, 0.340, 0.270), (0.8, 9, 9))
LEAF = leaf_mat("fork", (0.040, 0.066, 0.022), (0.150, 0.190, 0.058), (0.27, 0.19, 0.07), 0.32)
LEAF2 = leaf_mat("fork2", (0.052, 0.072, 0.020), (0.200, 0.205, 0.062), (0.30, 0.19, 0.07), 0.32)
NEEDLE = leaf_mat("needle", (0.020, 0.040, 0.014), (0.078, 0.115, 0.036), glow=0.22)
FERN = leaf_mat("fern", (0.055, 0.085, 0.018), (0.185, 0.225, 0.052), (0.33, 0.20, 0.08))
CYC = leaf_mat("cyc", (0.030, 0.060, 0.020), (0.105, 0.155, 0.045), glow=0.26)
STEM = material("stem", lambda g: g.bsdf(
    g.mix(g.noise(g.coord("Object"), 9, 6), (0.07, 0.045, 0.03), (0.22, 0.155, 0.10)), 0.9, g.bump(g.voronoi(g.coord("Object"), 16), 0.9, 0.04)))
JOINT = jointed_stem()
LITTER = material("litter", lambda g: g.bsdf(g.mix(g.rand(), (0.110, 0.062, 0.030), (0.360, 0.235, 0.105)), 0.8))

trees = collection("tre", [seed_tree("t0", [SBARK, LEAF], 1, 12.0, 0.23, 0.33, 5, 0.31, 22), seed_tree("t1", [SBARK, LEAF], 2, 8.5, 0.17, 0.26, 5, 0.29, 18, 1.15),
                           seed_tree("t2", [SBARK, LEAF2], 3, 14.5, 0.27, 0.42, 5, 0.33, 24, 0.95), seed_tree("t3", [SBARK, LEAF2], 5, 6.0, 0.12, 0.22, 4, 0.30, 24, 1.2)])
cons = collection("con", [conifer("k0", [BARK, NEEDLE], 11, 24, 0.42, 0.45, 0.17, 0.65, 19), conifer("k1", [BARK, NEEDLE], 12, 18, 0.32, 0.30, 0.20, 0.25, 18),
                          conifer("k2", [BARK, NEEDLE], 13, 29, 0.50, 0.55, 0.16, 0.85, 18), conifer("k3", [BARK, NEEDLE], 14, 11, 0.20, 0.15, 0.20, 0.10, 15)])
log("trees")
shrubs = collection("shr", [seed_tree(f"s{i}", [SBARK, LEAF if i % 2 else LEAF2], 20 + i, H, 0.026, 0.40, 2, lf, per, 1.1, FORK, st) for i, (H, lf, per, st) in enumerate(
    [(1.25, 0.27, 13, 5), (1.75, 0.30, 14, 6), (0.85, 0.24, 11, 5), (2.30, 0.32, 14, 6)])])
cycs = collection("cyc", [cycad("y0", [BARK, CYC, STEM], 1, 0.35), cycad("y1", [BARK, CYC, STEM], 2, 0.8, 28, 1.35), cycad("y2", [BARK, CYC, STEM], 3, 0.1, 18, 0.9)])
ferns = collection("fer", [fern_bush(f"f{i}", [BARK, FERN], 60 + i, n, L, p, w) for i, (n, L, p, w) in enumerate([(9, 0.55, 0.62, 0.6), (7, 0.38, 0.70, 0.7), (11, 0.72, 0.58, 0.55), (6, 0.28, 0.75, 0.7)])])
reeds = collection("ree", [horsetails(f"h{i}", [BARK, CYC, STEM, JOINT], 80 + i, n, H, w) for i, (n, H, w) in enumerate([(10, 1.45, 0.30), (13, 1.05, 0.34), (8, 1.9, 0.26), (7, 0.7, 0.22)])])
sprouts = collection("spr", [rosette(f"r{i}", [SBARK, LEAF if i % 2 else FERN], 90 + i, n, L) for i, (n, L) in enumerate([(8, 0.17), (6, 0.12), (10, 0.21)])])


def dead_leaf(name, seed):
    B = Batch()
    fork_leaves(B, [[-0.5, 0, 0.03]], [[1, 0, 0.02]], [[0, 0.1 * (seed - 1), 1]], 1.0, FORK5, 0.10 + 0.08 * seed, mat=0)
    return B.build(name, LITTER, link=False)


leaves = collection("lea", [dead_leaf(f"l{i}", i) for i in range(3)])
twigs = collection("twi", [twig(f"w{i}", DEAD, i) for i in range(3)])
log("plants")


# ══ PLACING ═════════════════════════════════════════════════════════════════
def polar_xy(yaw, dist, frm=(0.0, 0.0)):
    return frm[0] + math.sin(D(yaw)) * dist, frm[1] + math.cos(D(yaw)) * dist


# name: (x, y, heading, scale)
HERD = dict(h0=(*polar_xy(-10, 2.95), 104, 1.0), h1=(*polar_xy(9, 4.0), 226, 1.04), h2=(*polar_xy(-33, 4.05), 66, 0.94), h3=(*polar_xy(-9, 5.7), 318, 0.97), h4=(*polar_xy(-20, 4.7), 150, 0.62))
EXAE = (*polar_xy(31, 4.5), 262, 1.0)
HERR_AT = (-8.17, 9.05, 80, 1.0)
SAUR_AT = (5.8, -13.9, 278, 0.85)
EORA_AT = (*from_gully(-1.7, 2.3), 104, 1.0)
FARS = [(*polar_xy(222, 21), 60), (*polar_xy(229, 24), 290), (*polar_xy(205, 33), 100), (*polar_xy(97, 27), 200)]
BODIES = [(x, y, 0.85 * s) for x, y, _, s in HERD.values()] + [(EXAE[0], EXAE[1], 1.0), (HERR_AT[0], HERR_AT[1], 2.2), (EORA_AT[0], EORA_AT[1], 0.8)] + [(x, y, 1.0) for x, y, _ in FARS] + [(SAUR_AT[0] + k * -1.0, SAUR_AT[1] + k * 0.14, 1.3) for k in (-3, -1.5, 0, 1.5, 3)]


EYES = [(0.0, 0.0), (BX, BY), (CX, CY), (DX, DY)]


def open_land(x, y, bodies=0.0, nodes=2.6, water=0.7):
    """Where a plant may stand: not in the water, the side channel, an animal or the way of the visitor."""
    rv, u = river(x, y)
    half = HALF + 0.45 * np.sin(u / 4.1) + 0.30 * np.sin(u / 1.9 + 1)
    s, t = gully(x, y)
    ok = (np.abs(rv) - half > water) & ~((s > -12.5) & (s < 60) & (t > -4.2) & (t < TW + 0.35))
    for cx, cy, r in BODIES:
        ok &= np.hypot(x - cx, y - cy) > r + bodies
    for ex, ey in EYES:
        ok &= np.hypot(x - ex, y - ey) > nodes
    for ex, ey in EYES[1:]:  # the three walks from a
        way = np.clip((x * ex + y * ey) / (ex ** 2 + ey ** 2), 0, 1)
        ok &= np.hypot(x - way * ex, y - way * ey) > 0.95
    return ok


SUNNY = [(6.3, -7.8), (6.0, -6.0), SAUR_AT[:2], (SAUR_AT[0] - 2.5, SAUR_AT[1] + 0.3), (CX, CY), HERD["h0"][:2], HERD["h1"][:2], HERD["h2"][:2], EXAE[:2], HERR_AT[:2], EORA_AT[:2], from_gully(np.array(0.0), np.array(TW)), from_gully(np.array(3.0), np.array(TW)), from_gully(np.array(-4.0), np.array(TW)), from_gully(np.array(6.0), np.array(TW)), (0, 0), (BX, BY)]


def in_sun(x, y, h, wide):
    """True where a plant of height h does not throw its shadow on the animals or on the cut bank."""
    ok = np.ones(len(x), bool)
    sx, sy = math.sin(D(SUN_AZ)), math.cos(D(SUN_AZ))
    for px_, py_ in SUNNY:
        dx, dy = x - float(px_), y - float(py_)
        along, across = dx * sx + dy * sy, np.abs(dx * sy - dy * sx)
        ok &= ~((along > 0) & (along < h / math.tan(D(SUN_EL)) + 1) & (across < wide + 0.6))
    return ok


def put(name, col, x, y, s, k, tilt=0.03, sink=0.03, z=None):
    n = len(x)
    scatter(name, col, np.stack([x, y, (h1(x, y) if z is None else z) - sink], -1), np.stack([rng.normal(0, tilt, n), rng.normal(0, tilt, n), rng.uniform(0, 6.28, n)], -1), s, k)


def spread(n, rmin, rmax, power=0.6, c=(0.0, 0.0)):
    r, a = rmin + (rmax - rmin) * rng.uniform(0, 1, n) ** power, rng.uniform(0, 6.283, n)
    return c[0] + r * np.cos(a), c[1] + r * np.sin(a)


yaw_of = lambda x, y: np.degrees(np.arctan2(x, y))
# Trees: a gallery along the river, loose stands on the plain, more and more forest towards the horizon.
hand = [(DX + 4.8, DY + 5.0, 0, 2, 0.75), (DX - 2.7, DY - 12.7, 0, 1, 0.9), (DX - 7.4, DY + 4.2, 0, 3, 0.8), (DX + 7.5, DY - 1.0, 0, 0, 0.7), (DX + 9.0, DY + 2.5, 1, 1, 0.8), (DX - 6.5, DY - 4.5, 1, 2, 0.6), (*polar_xy(137, 16.5), 0, 0, 1.0), (*polar_xy(196, 17), 0, 1, 1.0), (*polar_xy(118, 21), 0, 2, 1.0), (*polar_xy(-14, 33), 0, 0, 1.0), (*polar_xy(3, 31), 0, 1, 1.05), (*polar_xy(12, 37), 0, 2, 0.95),
        (*polar_xy(-29, 34), 0, 3, 1.1), (*polar_xy(-66, 33), 0, 0, 0.95), (*polar_xy(176, 34), 1, 0, 0.9), (*polar_xy(136, 40), 1, 2, 1.0), (*polar_xy(-8, 47), 1, 2, 1.0), (*polar_xy(22, 52), 1, 0, 1.0),
        (*from_gully(-1.2, TW + 5.2), 0, 3, 1.0), (*from_gully(5.0, TW + 6.5), 0, 1, 0.95), (*from_gully(-6.5, TW + 4.2), 0, 3, 0.8), (*from_gully(11.0, TW + 9), 0, 0, 0.95), (*from_gully(17.0, TW + 3.0), 0, 1, 0.9),
        (*from_gully(20, -9), 0, 3, 1.0), (*from_gully(27, -13), 1, 3, 1.0)]
x, y = spread(5200, 24, 1100, 0.62)
rv, u = river(x, y)
kind = np.where(rng.uniform(0, 1, len(x)) < 0.36, 1, 0)
d = np.abs(rv) - HALF
stand = fbm(x / 70, y / 70, 3, seed=91)
r = np.hypot(x, y)
keep = open_land(x, y, 2.0, 12, 2.0) & ((d < 26) & (rng.uniform(0, 1, len(x)) < 0.75) | (stand > 0.14 - 0.10 * smooth(120, 500, r)) | (rng.uniform(0, 1, len(x)) < 0.07))
keep &= in_sun(x, y, 17, 4)
va = yaw_of(x, y)
keep &= ~((va > -54) & (va < -33) & (r < 420))  # view of the volcano
keep &= ~((r < 60) & (rv < 0) & (rng.uniform(0, 1, len(x)) < 0.6))
x, y, kind = x[keep], y[keep], kind[keep]
gone = np.zeros(len(x), bool)
near = np.hypot(x, y) < 140
for i in np.flatnonzero(near):  # no trunks inside each other
    j = np.flatnonzero(near & ~gone & (np.arange(len(x)) < i))
    gone[i] = len(j) > 0 and np.hypot(x[j] - x[i], y[j] - y[i]).min() < 3.0
x, y, kind = x[~gone], y[~gone], kind[~gone]
hx, hy, hk, hi, hs = (np.array(v) for v in zip(*[(a, b, k, i, s) for a, b, k, i, s in hand]))
hx, hy = hx.astype(float), hy.astype(float)
for i in range(len(hx)):  # no trunk may stand in the river: move it to the nearest dry ground
    ok = lambda px, py: np.abs(river(px, py)[0]) > HALF + 2.0
    if ok(hx[i:i + 1], hy[i:i + 1])[0]: continue
    rr, aa = np.meshgrid(np.arange(0.5, 24, 0.5), np.arange(0, 6.28, 0.2), indexing="ij")
    px, py = hx[i] + (rr * np.cos(aa)).ravel(), hy[i] + (rr * np.sin(aa)).ravel()
    q = np.flatnonzero(ok(px, py) & open_land(px, py, 2.0, 12, 2.0))
    log("tree moved out of the river", i, hx[i], hy[i], "->", px[q[0]], py[q[0]])
    hx[i], hy[i] = px[q[0]], py[q[0]]
for k, col, name in ((0, trees, "trees"), (1, cons, "conifers")):
    m, q = kind == k, hk == k
    n = m.sum()
    put(name, col, np.concatenate([hx[q], x[m]]), np.concatenate([hy[q], y[m]]), np.concatenate([hs[q], rng.uniform(0.70, 1.15, n)]),
        np.concatenate([hi[q], rng.choice(4, n, p=[.30, .27, .25, .18])]).astype(int), 0.03, 0.08)
log("trees placed", len(x))

# Shrubs with forked leaves, cycads.
x, y = spread(5200, 3.4, 170, 0.62)
r, va = np.hypot(x, y), yaw_of(x, y)
s, t = gully(x, y)
rv, u = river(x, y)
wall_top = (t > TW + 0.5) & (t < TW + 9) & (s > -8) & (s < 20)
keep = open_land(x, y, 0.9, 3.4, 1.2) & (fbm(x / 13, y / 13, 3, seed=95) > 0.10 - 0.10 * smooth(20, 80, r) - 0.22 * wall_top - 0.14 * ((rv > 0) & (rv < 30)))
keep &= in_sun(x, y, 1.9, 0.6)
keep &= ~((va > -62) & (va < 74) & (r < 17) & (rv < 0) & ~wall_top)
keep &= (t < 0) | (t > TW + 0.9) | (s > 24)
x, y = x[keep], y[keep]
own = [(*polar_xy(76, 4.3), 2, 1.0), (*polar_xy(90, 5.6), 1, 0.95), (DX - 2.7, DY - 1.0, 0, 1.0), (DX - 2.4, DY - 3.6, 1, 0.75), (DX + 5.2, DY - 1.9, 3, 0.9), (DX - 4.0, DY - 2.2, 2, 0.8), (DX - 2.6, DY + 2.4, 1, 0.9), (CX - 2.7, CY - 1.7, 3, 0.85), (CX - 0.6, CY - 3.4, 2, 0.8), (*polar_xy(100, 6.2), 3, 0.95), (*polar_xy(133, 6.6), 3, 0.9), (*polar_xy(-150, 5.0), 1, 1.0),
       (*from_gully(-4.4, TW + 1.15), 0, 0.9), (*from_gully(2.6, TW + 1.4), 3, 0.8), (*from_gully(3.9, TW + 1.1), 0, 1.0), (*from_gully(-0.7, TW + 1.7), 2, 1.1), (*from_gully(7.6, TW + 1.3), 1, 0.9)]
ox, oy, ok_, os_ = (np.array(v) for v in zip(*own))
put("shrubs", shrubs, np.concatenate([ox, x]), np.concatenate([oy, y]), np.concatenate([os_, rng.uniform(0.6, 1.25, len(x))]), np.concatenate([ok_, rng.choice(4, len(x), p=[.30, .27, .23, .20])]).astype(int), 0.05)
x, y = spread(700, 6, 120, 0.7)
keep = open_land(x, y, 0.8, 4.2, 3.0) & (fbm(x / 17, y / 17, 3, seed=96) > 0.06) & in_sun(x, y, 1.6, 0.6)
va, r = yaw_of(x, y), np.hypot(x, y)
keep &= ~((va > -62) & (va < 74) & (r < 19))
x, y = np.concatenate([[polar_xy(-112, 6.4)[0], from_gully(9.4, TW + 1.6)[0]], x[keep]]), np.concatenate([[polar_xy(-112, 6.4)[1], from_gully(9.4, TW + 1.6)[1]], y[keep]])
put("cycads", cycs, x, y, rng.uniform(0.7, 1.3, len(x)), rng.integers(0, 3, len(x)), 0.05)

# Ferns: thick where the group feeds, in patches elsewhere.
x, y = spread(26000, 2.4, 95, 0.60)
r, va = np.hypot(x, y), yaw_of(x, y)
s, t = gully(x, y)
keep = open_land(x, y, 0.25, 2.3, 0.9) & (fbm(x / 7.5, y / 7.5, 4, seed=97) > 0.13 - 0.10 * smooth(12, 40, r) - 0.10 * ((t > TW + 0.4) & (t < TW + 6)))
keep &= (t < -3) | (t > TW + 0.45) | (s > 26)
x, y = x[keep], y[keep]
fx, fy = [], []
for cx, cy, n, w in ((0.30, 2.62, 2, .07), (-1.3, 4.9, 4, .22), (-3.2, 3.9, 3, .2), (-0.6, 5.2, 4, .25), (1.6, 5.9, 5, .35), (-3.4, 5.2, 4, .3), (1.45, 4.95, 2, .12), (-0.1, 7.6, 5, .4), (-2.3, 6.4, 4, .3),
                     (3.0, -0.6, 4, .35), (2.6, -2.4, 3, .35), (-1.0, -3.3, 5, .4), (-3.0, -1.9, 5, .45), (-3.4, 0.2, 3, .3), (DX - 1.9, DY - 1.9, 4, .35), (DX + 0.2, DY - 3.4, 3, .3), (DX + 1.6, DY + 1.8, 3, .25), (DX + 1.5, DY - 2.4, 4, .35), (DX - 1.2, DY + 1.9, 4, .35), (DX + 2.3, DY + 0.9, 3, .3), (DX - 2.0, DY - 3.0, 5, .5), (DX - 0.9, DY - 2.6, 3, .25), (CX + 1.6, CY - 2.3, 4, .4), (CX + 2.4, CY + 1.6, 3, .3)):
    fx += list(cx + rng.normal(0, w, n))
    fy += list(cy + rng.normal(0, w, n))
fx, fy = np.array(fx), np.array(fy)
ok = np.hypot(fx, fy) > 2.3
for ex, ey in EYES[1:]:
    way = np.clip((fx * ex + fy * ey) / (ex ** 2 + ey ** 2), 0, 1)
    ok &= (np.hypot(fx - ex, fy - ey) > 1.7) & (np.hypot(fx - way * ex, fy - way * ey) > 0.75)
for cx, cy, _, s_c in HERD.values():
    ok &= np.hypot(fx - cx, fy - cy) > 0.38 * s_c
fx, fy = fx[ok], fy[ok]
put("ferns", ferns, np.concatenate([fx, x]), np.concatenate([fy, y]), np.concatenate([rng.uniform(0.6, 1.05, len(fx)), rng.uniform(0.5, 1.25, len(x))]), np.concatenate([rng.integers(0, 4, len(fx)), rng.integers(0, 4, len(x))]), 0.12)

# Seedlings and low leaves between them.
x1, y1 = spread(19000, 1.3, 30, 0.58)
x2, y2 = spread(6000, 3.0, 16, 0.62, (BX, BY))
x, y = np.concatenate([x1, x2]), np.concatenate([y1, y2])
s, t = gully(x, y)
keep = open_land(x, y, -0.3, 1.3, 0.9) & (fbm(x / 2.6, y / 2.6, 4, seed=98) > 0.10) & ((t < -3.2) | (t > TW + 0.4))
x, y = x[keep], y[keep]
put("sprouts", sprouts, x, y, rng.uniform(0.45, 1.25, len(x)), rng.integers(0, 3, len(x)), 0.15, 0.004)

# Horsetails stand in the wet margin on both sides.
u_ = np.concatenate([rng.uniform(-45, 60, 5200), rng.uniform(-9, 4, 500)])
sd = np.concatenate([np.where(rng.uniform(0, 1, 5200) < 0.45, -1, 1), np.full(500, -1)])
half = HALF + 0.45 * np.sin(u_ / 4.1) + 0.30 * np.sin(u_ / 1.9 + 1)
rv = sd * (half + rng.normal(0.25, 0.55, len(u_)))
m = 13.0 + 1.1 * np.sin(u_ / 7.5 + 0.5) + 9.5 * smooth(3, 24, u_) + 6 * smooth(-14, -60, u_) + 16 * np.sin(u_ / 95 + 0.4) * smooth(50, 140, np.abs(u_))
v_ = rv + m
x, y = u_ * CA - v_ * SA, u_ * SA + v_ * CA
s, t = gully(x, y)
va = yaw_of(x, y)
keep = (fbm(x / 4.2, y / 4.2, 3, seed=99) > 0.05) & (np.hypot(x, y) > 3.5) & ~((sd < 0) & (t > -5) & (t < TW) & (s > -14))
keep &= ~((sd < 0) & (va > -52) & (va < 20))  # open shore behind the group
vc = yaw_of(x - CX, y - CY)
keep &= ~((sd < 0) & (vc > -58) & (vc < 60) & (np.hypot(x - CX, y - CY) < 9)) & (np.hypot(x - CX, y - CY) > 2.0)
for cx, cy, q in BODIES:
    keep &= np.hypot(x - cx, y - cy) > q + 0.3
x, y = x[keep], y[keep]
put("reeds", reeds, x, y, rng.uniform(0.55, 1.15, len(x)), rng.integers(0, 4, len(x)), 0.07, 0.05, np.maximum(h1(x, y), WATER - 0.3))
log("shrubs, ferns, horsetails", len(x))

# Litter, twigs, dead trunks, stones, clods.
x1, y1 = spread(5000, 0.7, 14, 0.7)
x2, y2 = spread(4000, 0.7, 12, 0.7, (BX, BY))
x, y = np.concatenate([x1, x2]), np.concatenate([y1, y2])
_, at_ = surface(x, y)
keep = (rng.uniform(0, 1, len(x)) < 0.10 + 0.55 * at_["veg"]) & (at_["wet"] < 0.7)
x, y = x[keep], y[keep]
put("leaves", leaves, x, y, rng.uniform(0.07, 0.24, len(x)), rng.integers(0, 3, len(x)), 0.12, -0.002)
x, y = np.concatenate([x1[:700], x2[:500]]), np.concatenate([y1[:700], y2[:500]])
keep = open_land(x, y, -0.3, 0.6, 0.2) | (rng.uniform(0, 1, len(x)) < 0.25)
x, y = x[keep], y[keep]
put("twigs", twigs, x, y, rng.uniform(0.10, 0.55, len(x)), rng.integers(0, 3, len(x)), 0.04, -0.004)
logs = collection("log", [snag("g0", DEAD, 3, 3.6, 0.17), snag("g1", DEAD, 4, 2.3, 0.10, 3, False), snag("g2", bark("logbark", (0.070, 0.050, 0.038), (0.330, 0.255, 0.185), (1.2, 11, 11)), 6, 5.0, 0.24, 5)])
lx, ly = zip(from_gully(5.2, -2.9), polar_xy(-86, 7.0), (6.3, -7.8), polar_xy(-74, 15.0), from_gully(8.6, 2.9))
lx, ly = np.array(lx, float), np.array(ly, float)
lr = np.array([[0.4, 0.02, 0.9], [1.1, 0.03, 2.2], [2.0, 0.01, 1.72], [0.3, 0.0, 0.8], [1.7, 0.05, 2.7]])
half_ = np.array([1.5, 0.9, 2.1, 1.2, 0.8])
z0_, z1_ = h1(lx - half_ * np.cos(lr[:, 2]), ly - half_ * np.sin(lr[:, 2])), h1(lx + half_ * np.cos(lr[:, 2]), ly + half_ * np.sin(lr[:, 2]))
lr[:, 1] = -np.arctan2(z1_ - z0_ - np.array([0.06, 0.03, 0.10, 0.05, 0.03]), 2 * half_)  # lies on the ground with both ends
scatter("logs", logs, np.stack([lx, ly, (z0_ + z1_) / 2 + [0.08, 0.05, 0.07, 0.05, 0.04]], -1), lr, np.array([1.0, 1.0, 1.0, 0.8, 0.9]), np.array([0, 1, 2, 0, 1]))

PEB = material("peb", lambda g: g.bsdf(g.mix(g.step(0.2, 0.9, g.rand()), g.mix(g.rand(), (0.150, 0.095, 0.065), (0.330, 0.250, 0.180)), (0.520, 0.460, 0.370)), 0.8, g.bump(g.noise(g.coord("Object"), 5, 6), 0.5, 0.1)))
CLOD = material("clod", lambda g: g.bsdf(g.mix(g.noise(g.pos(), 16, 6, 0.7), g.mix(g.rand(), (0.140, 0.062, 0.036), (0.250, 0.150, 0.092)), g.mix(g.rand(), (0.330, 0.185, 0.115), (0.390, 0.340, 0.245))), 0.95, g.bump(g.noise(g.coord("Object"), 4, 8, 0.7), 0.7, 0.15)))
ASHY = material("ashy", lambda g: g.bsdf(g.mix(g.noise(g.pos(), 20, 6, 0.7), (0.46, 0.42, 0.36), (0.76, 0.72, 0.64)), 0.95, g.bump(g.noise(g.coord("Object"), 5, 8, 0.7), 0.6, 0.12)))
x1, y1 = spread(7000, 0.5, 20, 0.62)
x2, y2 = spread(6000, 0.5, 11, 0.62, (BX, BY))
x, y = np.concatenate([x1, x2]), np.concatenate([y1, y2])
keep = fbm(x / 1.7, y / 1.7, 3, seed=101) > 0.06
x, y = x[keep], y[keep]
put("pebbles", rock_variants(5, PEB, seed=9, detail=3, prefix="peb"), x, y, 0.004 + 0.022 * rng.uniform(0, 1, len(x)) ** 3, rng.integers(0, 5, len(x)), 0.3, 0.0)
s = rng.uniform(-9.5, 13, 2600)
t = TW - 0.30 - np.abs(rng.normal(0, 0.42, 2600))
x, y = from_gully(s, t)
put("clods", rock_variants(5, CLOD, seed=19, detail=3, angular=0.9, prefix="clo"), x, y, 0.008 + 0.075 * rng.uniform(0, 1, 2600) ** 4, rng.integers(0, 5, 2600), 0.6, 0.0)
s = rng.uniform(-8, 12, 260)
x, y = from_gully(s, TW - 0.32 - np.abs(rng.normal(0, 0.25, 260)))
put("ashbits", rock_variants(3, ASHY, seed=29, detail=3, angular=0.9, prefix="ash"), x, y, 0.008 + 0.05 * rng.uniform(0, 1, 260) ** 3, rng.integers(0, 3, 260), 0.6, 0.0)
log("debris")

# ── Bones in the cut bank and roots hanging over its edge ──
BONE = material("bone", lambda g: g.bsdf(
    g.mix(g.step(0.45, 0.72, g.noise(g.pos(), 11, 6, 0.65)) * 0.75, g.mix(g.noise(g.pos(), 45, 5, 0.7), (0.50, 0.42, 0.30), (0.74, 0.66, 0.52)), (0.330, 0.200, 0.120)), 0.62,
    g.bump(g.noise(g.vm("MULTIPLY", g.pos(), (60, 60, 60)), 1.0, 5, 0.7), 0.4, 0.004)))
out_ = -np.array([T0, T1, 0])
bones = Batch()


def on_wall(s, z, lift=0.0):
    """Points on the face, a little smoothed, moved outwards by lift."""
    P = wall_point(s, z)
    k = np.array([1, 2, 3, 2, 1.0]) / 9
    if len(P) > 6:
        e = np.concatenate([P[:1], P[:1], P, P[-1:], P[-1:]])
        P = np.stack([np.convolve(e[:, i], k, "valid") for i in range(3)], -1)
    return P + np.asarray(lift, float).reshape(-1, 1) * out_ if np.ndim(lift) else P + lift * out_


def rib(s, z, L, curve, tilt, r_=0.011):
    q = np.linspace(0, 1, 24)
    a = tilt + curve * q
    ds, dz = np.cumsum(np.sin(a)) * L / 24, -np.cumsum(np.cos(a)) * L / 24
    P = on_wall(s + ds, z + dz, 0.010 + 0.020 * np.sin(np.pi * np.clip(q * 1.1, 0, 1)))
    v, f, _ = tube(P, r_ * (0.75 + 0.35 * np.sin(np.pi * q)) * (1.25 - 0.55 * q), 9)
    bones.add(v, f)


def vertebra(s, z, size, turn=0.0):
    p = on_wall([s], [z], 0.018)[0]
    ax = np.array([S0, S1, 0]) * math.cos(turn) + Z * math.sin(turn)
    nx = np.cross(ax, out_)
    t = np.linspace(-0.5, 0.5, 9)
    v, f, _ = tube(p + np.outer(t * size, ax), size * 0.40 * (0.80 + 0.9 * t ** 2 * 2), 12)
    bones.add(v, f)
    e = np.linspace(0, 1, 6)
    for d, L, w in ((nx * (1 if nx[2] > 0 else -1), 0.95, 0.16), (out_ * 0.8 + nx * 0.3, 0.55, 0.13)):
        v, f, _ = tube(p + np.outer(e * size * L, d), size * w * (1.15 - 0.4 * e), 8, squash=np.repeat([[1.7, 0.7]], 6, 0))
        bones.add(v, f)


def longbone(p, q, r_):
    t = np.linspace(0, 1, 26)
    P = np.asarray(p) + np.outer(t, np.asarray(q) - np.asarray(p)) + np.outer(np.sin(np.pi * t), [0, 0, 0.012])
    v, f, _ = tube(P, r_ * (0.62 + 0.75 * np.exp(-(t / 0.13) ** 2) + 0.65 * np.exp(-((1 - t) / 0.12) ** 2)), 14)
    bones.add(v, f)


SK = 1.35  # middle of the skeleton along the bank
for i in range(12):
    vertebra(SK - 0.42 + 0.078 * i, 0.075 - 0.010 * abs(i - 4) ** 1.25 + 0.006 * math.sin(i * 2.1), 0.066, 0.05 * (4 - i) * 0.5)
for i in range(8):
    rib(SK - 0.36 + 0.080 * i, 0.055 - 0.004 * i, 0.31 - 0.018 * abs(i - 3), 0.95 - 0.07 * i, -0.35 + 0.05 * i)
a_, b_ = on_wall([SK + 0.72], [-0.06], 0.030)[0], on_wall([SK + 1.02], [-0.21], 0.035)[0]
longbone(a_, b_, 0.030)
a_, b_ = on_wall([SK - 1.36], [-0.17], 0.025)[0], on_wall([SK - 1.13], [-0.215], 0.03)[0]
longbone(a_, b_, 0.020)
for s, z, sz in ((-2.35, 0.71, 0.060), (4.3, 0.62, 0.055)):  # single bones above the ash
    vertebra(s, z, sz, 0.5)
a_, b_ = on_wall([-2.10], [0.66], 0.02)[0], on_wall([-1.90], [0.735], 0.026)[0]
longbone(a_, b_, 0.017)
# A skull of the plant eater in side view, half out of the mud: a relief with eye socket, cheek opening, deep jaw and hooked beak.
# Outlines in skull lengths: x from the tip of the beak to the back, y up.
CRANIUM = np.array([(.000, .055), (.012, .170), (.040, .285), (.090, .375), (.170, .445), (.290, .505), (.430, .555), (.600, .580), (.780, .565), (.910, .515), (.985, .430), (.985, .320), (.945, .215), (.900, .165), (.850, .170), (.800, .225), (.700, .262), (.580, .255), (.450, .222), (.320, .205), (.200, .215), (.120, .205), (.075, .135), (.040, .060), (.015, .025)])
JAW = np.array([(.105, .150), (.092, .075), (.135, .000), (.240, -.060), (.420, -.088), (.620, -.075), (.800, -.020), (.930, .070), (.950, .125), (.885, .125), (.800, .165), (.680, .196), (.560, .190), (.430, .160), (.310, .142), (.205, .160), (.150, .180)])


def edge_distance(poly, x, y):
    """Distance to the outline, positive inside."""
    a, b = poly, np.roll(poly, -1, 0)
    best, inside = np.full(x.shape, 9.0), np.zeros(x.shape, bool)
    for (ax, ay), (bx, by) in zip(a, b):
        ex, ey = bx - ax, by - ay
        t = np.clip(((x - ax) * ex + (y - ay) * ey) / (ex * ex + ey * ey), 0, 1)
        best = np.minimum(best, np.hypot(x - ax - t * ex, y - ay - t * ey))
        inside ^= ((ay > y) != (by > y)) & (x < (y - ay) * ex / (ey if abs(ey) > 1e-9 else 1e-9) + ax)
    return np.where(inside, best, -best)


KX, KY = np.meshgrid(np.linspace(-0.04, 1.03, 330), np.linspace(-0.12, 0.62, 230))
wob = (fbm(KX * 9, KY * 9, 4, seed=71) - 0.5) * 0.030
dc, dj = edge_distance(CRANIUM, KX, KY) + wob * 0.5, edge_distance(JAW, KX, KY) + wob * 0.5
hole = lambda cx, cy, rx, ry, turn=0.0: np.hypot(((KX - cx) * math.cos(turn) + (KY - cy) * math.sin(turn)) / rx, (-(KX - cx) * math.sin(turn) + (KY - cy) * math.cos(turn)) / ry)
eye_, cheek, nose = hole(.445, .432, .078, .070), hole(.735, .405, .098, .112, -0.35), hole(.125, .318, .030, .020, 0.8)
dome = lambda d, wide, high: high * np.sqrt(np.clip(1 - (1 - np.clip(d / wide, 0, 1)) ** 2, 0, 1))
up = dome(dc, 0.17, 0.150) * (0.72 + 0.28 * smooth(0.0, 0.45, KX))
up += 0.030 * np.exp(-((eye_ - 1.22) / 0.20) ** 2) + 0.022 * np.exp(-((cheek - 1.20) / 0.16) ** 2)      # rims of the openings
up *= smooth(0.86, 1.12, eye_) * smooth(0.86, 1.10, cheek) * smooth(0.7, 1.3, nose)
low = dome(dj, 0.10, 0.098)
relief = np.where(dc > dj, up, low)
relief += (fbm(KX * 26, KY * 26, 5, seed=72) - 0.5) * 0.020 * (relief > 0.01)
crack = np.abs(fbm(KX * 6.5, KY * 6.5, 3, seed=73) - 0.5)
relief -= 0.016 * np.exp(-(crack / 0.012) ** 2) * (relief > 0.03)
open_ = np.minimum(np.minimum(eye_ / 1.0, cheek / 1.0), nose / 1.0) < 1.0
solid = np.maximum(dc, dj) > 0
KL, tip, lean = 0.315, SK - 0.905, D(-9)
ks, kz = tip + KL * (KX * math.cos(lean) - KY * math.sin(lean)), -0.075 + KL * (KX * math.sin(lean) + KY * math.cos(lean))
face_ = on_wall([tip + KL * 0.5], [0.0], 0.0)[0]
flat = face_ + np.outer(ks.ravel() - (tip + KL * 0.5), [S0, S1, 0]) + np.outer(kz.ravel(), Z)
rough = np.median(((on_wall(np.linspace(tip, tip + KL, 24), np.linspace(-0.05, 0.08, 24)) - face_) @ out_))
stick = np.where(solid, 0.020 + KL * relief, -0.05).ravel() + rough
gn, gm = KX.shape
ix = np.arange(gn * gm).reshape(gn, gm)
quads = np.stack([ix[:-1, :-1], ix[:-1, 1:], ix[1:, 1:], ix[1:, :-1]], -1).reshape(-1, 4)
keep = solid.ravel()[quads].any(1)
KB = Batch()
KB.add(flat + stick[:, None] * out_, quads[keep], mud=np.where(open_ | ~solid, 1.0, np.exp(-relief / 0.022)).ravel())
KB.build("skull", material("skull", lambda g: g.bsdf(
    g.mix(g.step(0.35, 0.75, g.attr("mud")), g.mix(g.step(0.45, 0.72, g.noise(g.pos(), 11, 6, 0.65)) * 0.65, g.mix(g.noise(g.pos(), 45, 5, 0.7), (0.50, 0.42, 0.30), (0.74, 0.66, 0.52)), (0.330, 0.200, 0.120)), (0.250, 0.120, 0.070)), 0.68,
    g.bump(g.noise(g.vm("MULTIPLY", g.pos(), (60, 60, 60)), 1.0, 5, 0.7), 0.4, 0.004))))
# Pieces that already fell down.
fx, fy = from_gully(np.array([SK - 0.25, SK + 0.45, SK + 0.9, SK - 0.7]), np.array([TW - 0.75, TW - 0.95, TW - 0.70, TW - 0.85]))
fz = h1(fx, fy)
for i, (an, L, w) in enumerate(((0.4, 0.20, 0.013), (1.9, 0.13, 0.016), (2.7, 0.24, 0.012), (0.9, 0.09, 0.014))):
    d = np.array([math.cos(an), math.sin(an), 0.06])
    longbone(np.array([fx[i], fy[i], fz[i] + w * 0.8]), np.array([fx[i], fy[i], fz[i] + w * 0.8]) + d * L, w)
bones.build("bones", BONE)
RT = Batch()
for i in range(150):
    s = rng.uniform(-8, 13)
    n = 9
    q = np.linspace(0, 1, n)
    top = float(h1(*from_gully(np.array([s]), np.array([TW + 0.42])))[0])
    L = 0.10 + 0.50 * rng.uniform(0, 1) ** 2.2
    if top - float(h1(*from_gully(np.array([s]), np.array([TW - 0.8])))[0]) < 0.9:
        continue
    P = on_wall(s + np.cumsum(rng.normal(0, 0.018, n)), top - 0.04 - q * L, 0.004 + 0.05 * np.sin(np.pi * q) * rng.uniform(0.2, 1.0))
    v, f, _ = tube(P, rng.uniform(0.0025, 0.008) * (1.1 - 0.85 * q), 6)
    RT.add(v, f)
RT.build("roots", DEAD)
log("bones")


# ══ THE ANIMALS ON THE GROUND ═══════════════════════════════════════════════
def stand_on(name, parts, x, y, yaw, scale, span=0.45, wide=0.36, sink=0.008):
    a = D(90 - yaw)
    f, l = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
    P = np.array([[x, y]]) + np.array([f * span / 2, -f * span / 2, l * wide / 2, -l * wide / 2, [0, 0]]) * scale
    z = h1(P[:, 0], P[:, 1])
    pitch, roll = -math.atan2(z[0] - z[1], span * scale), math.atan2(z[2] - z[3], wide * scale)
    return assemble(name, parts, x, y, yaw, scale, float((z[0] + z[1]) / 2) - sink * scale, pitch, roll)


def again(parts):
    out = []
    for p in parts:
        q = bpy.data.objects.new(p.name + "again", p.data)
        bpy.context.scene.collection.objects.link(q)
        out.append(q)
    return out


MH = (HYP, HORN, EYE1)
herd = dict(h0=hyperodapedon("hyp0", MH, 0, 14, -44, 0.03, (0.05, -0.05, -0.05, 0.06), 0.10, 5), h1=hyperodapedon("hyp1", MH, 1, 22, -6, 0.02, (-0.04, 0.05, 0.05, -0.05), -0.14, 0, 0.10),
            h2=hyperodapedon("hyp2", MH, 2, -20, -58, 0.05, (0.06, -0.02, -0.06, 0.03), 0.20, 8), h3=hyperodapedon("hyp3", MH, 3, 0, -52, 0.05, (0.02, 0.03, -0.04, 0.02), -0.08, 3), h4=hyperodapedon("hyp4", MH, 4, -30, -20, 0.0, (-0.05, 0.05, 0.05, -0.05), 0.16, 0))
for k, (x, y, yaw, s) in HERD.items():
    stand_on(k, herd[k], x, y, yaw, s)
exa = exaeretodon("exa0", (EXA, CLAWS, EYE2, COAT), 0, 18, -20)
stand_on("exa", exa, *EXAE, span=0.7)
stand_on("herr", runner("her0", (HER, CLAWS, EYE3), 4.0, HERR, 0, -16, -8, 0.045, 0.05, 2, 0.013, 5, 0.02), *HERR_AT, span=0.4, wide=0.3)
stand_on("eora", runner("eor0", (EOR, CLAWS, EYE3), 1.4, EORA, 0, -26, -8, 0.050, 0.07, 1, 0.0042, 5, 0.015), *EORA_AT, span=0.2, wide=0.14, sink=0.004)
stand_on("saur", saurosuchus("sau0", (SAU, CLAWS, EYE3), 0, 20, -8), *SAUR_AT, span=1.5, wide=0.45, sink=0.02)
stand_on("far0", again(herd["h2"]), *FARS[0], 1.0)
stand_on("far1", again(herd["h0"]), *FARS[1], 0.95)
stand_on("far2", again(exa), *FARS[2], 1.0, 0.7)
stand_on("far3", again(herd["h1"]), *FARS[3], 0.9)
log("animals")

# ══ VOLCANO, SKY, LIGHT ═════════════════════════════════════════════════════
VAZ, VDIST = -43.0, 16000.0


def volcano():
    a = np.linspace(0, 2 * np.pi, 420, endpoint=False)
    q = np.linspace(0, 1, 150) ** 1.4
    R = 60 + 9500 * q[:, None] * np.ones(420)[None]
    X, Y = R * np.cos(a), R * np.sin(a)
    z = 2050 * np.exp(-(R - 60) / 2350) - 40 + 260 * smooth(420, 60, R) * -0.9
    gul = ridged(a[None] * 5.5 + 0.35 * fbm(R / 900, a[None] * 3, 2, seed=61), R / 5200, 4, 0.55, seed=62)
    z = z * (1 - 0.20 * gul * smooth(200, 900, R)) + 170 * ridged(X / 2600, Y / 2600, 4, 0.5, seed=66) * smooth(1500, 4500, R) * smooth(9500, 7000, R)
    z -= 260 * smooth(7600, 9500, R)
    cx, cy = polar_xy(VAZ, VDIST)

    def build(g):
        p = g.pos()
        zz = g.xyz(p)[2]
        c = g.mix(g.noise(p, 0.0016, 8, 0.65), (0.090, 0.075, 0.070), (0.230, 0.200, 0.185))
        surf = g.bsdf(c, 0.95)
        fac = 0.93 - g.step(0, 1900, zz) * 0.36
        view = g.vm("SCALE", g.geo("Incoming"), scale=-1.0)
        toward = g.m("MAXIMUM", g.vm("DOT_PRODUCT", view, HAZE["sun"]), 0.0) ** 6
        return g.mix_shader(fac, surf, g.emission(g.mix(toward * 0.55, g.mix(g.step(0, 1900, zz), HAZE["color"], (0.50, 0.58, 0.68)), HAZE["glow"]), HAZE["strength"]))
    keep_ = HAZE["density"]
    HAZE["density"] = 0.0
    mat = material("volcano", build)
    HAZE["density"] = keep_
    mesh_object("volcano", np.stack([X + cx, Y + cy, z], -1).reshape(-1, 3), ring_faces(150, 420), mat)


volcano()


def sky(az, el, strength, clouds=0.5, scale=0.5, seed=4.0, cloud_col=(1.05, 0.98, 0.90), shade=(0.50, 0.52, 0.58), haze=0.6, cloud_strength=1.0):
    """Physical sky, thin fair-weather clouds and a plume of ash that drifts away from the volcano."""
    w = bpy.data.worlds.new("sky")
    bpy.context.scene.world = w
    w.use_nodes = True
    g = Graph(w.node_tree)
    tex = g.node("ShaderNodeTexSky", sky_type="MULTIPLE_SCATTERING")
    tex.sun_disc = False
    tex.sun_elevation, tex.sun_rotation = D(el), D(az)
    for k, v in (("air_density", 1.0), ("aerosol_density", 1.6), ("dust_density", 1.6)):
        if hasattr(tex, k):
            setattr(tex, k, v)
    x, y, z = g.xyz(g.coord("Generated"))
    up = g.m("MAXIMUM", z, 0.015)
    p = g.vec(x / (up + 0.13), y / (up + 0.13), seed)
    sd = sun_dir(az, el)
    lo = 0.62 - clouds * 0.26

    def density(v):
        big = g.noise(v, scale, 2.0, 0.5)
        return g.step(lo, lo + 0.22, g.noise(v, scale * 2.6, 9.0, 0.60, 0.3) * 0.62 + big * 0.42)

    a, b = density(p), density(g.vm("ADD", p, (sd[0] * 0.16, sd[1] * 0.16, 0)))
    ccol = g.mix(g.m("ADD", 0.72, (a - b) * 0.9, clamp=True), shade, cloud_col)
    mask = a * g.step(0.03, 0.20, z) * 0.85
    col = g.vm("SCALE", V(g, tex.outputs[0]), scale=strength)
    toward = g.m("MAXIMUM", g.vm("DOT_PRODUCT", g.coord("Generated"), sd), 0.0) ** 6
    hz = g.vm("SCALE", g.mix(toward * 0.55, HAZE["color"], HAZE["glow"]), scale=HAZE["strength"])
    col = g.mix(haze * (1 - g.step(-0.02, 0.24, z)), col, hz)
    col = g.mix(mask, col, g.vm("SCALE", ccol, scale=cloud_strength))
    # Ash plume: rises from the crater, bends over and spreads downwind (to the right).
    da = g.m("ARCTAN2", x, y) * 57.2958 - VAZ
    e = g.m("ARCSINE", z) * 57.2958
    n1, n2 = g.noise(g.vec(da * 0.10, e * 0.30, 3.3), 1.6, 7, 0.62, 0.4), g.noise(g.vec(da * 0.35, e * 0.9, 7.1), 1.8, 7, 0.65, 0.3)
    dw = g.m("MAXIMUM", da, 0.0)
    mid = 6.9 + 5.2 * (1 - g.m("EXPONENT", dw * -0.13)) + (n1 - 0.5) * 3.2
    half = 0.45 + dw * 0.115
    core = g.m("EXPONENT", ((e - mid) / half) ** 2 * -1.0) * g.step(-0.6, 0.8, da) * g.step(46, 8, da) * g.step(0.25, 0.62, n2 + 0.12)
    pcol = g.mix(g.m("ADD", 0.45, (e - mid) / half * 0.35 + (n2 - 0.5) * 0.9, clamp=True), (0.33, 0.30, 0.29), (0.78, 0.71, 0.63))
    col = g.mix(g.m("MULTIPLY", core, 0.80, clamp=True), col, pcol)
    bg = g.node("ShaderNodeBackground")
    g.put(bg.inputs[0], col)
    g.out(bg.outputs[0], "ShaderNodeOutputWorld")


sky(SUN_AZ, SUN_EL, arg("sky", 0.115))
add_sun(SUN_AZ, SUN_EL, arg("sun", 5.4), (1, 0.85, 0.66), 0.7)
eye = 1.65
NODES = {"a": (0.0, 0.0, round(float(h1([0.0], [0.0])[0]) + eye, 2), 0), **{k: (px_, py_, round(float(h1([px_], [py_])[0]) + eye, 2), 0) for k, (px_, py_) in zip("bcd", EYES[1:])}}
log(NODES)
log("faces", sum(len(m.polygons) for m in bpy.data.meshes) // 1000, "k")
render(NODES, "triassic", exposure=arg("ev", 0.0), look="AgX - Medium High Contrast")
