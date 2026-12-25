# Early Ordovician: the cold, muddy shelf sea of the Fezouata Shale (Draa Valley, Morocco), late Tremadocian, about 478 million years ago.
# SCALE: 1 unit = 25 cm, the visitor is four times smaller. a: the two-metre filter feeder Aegirocassis from its side; b: meadow of stalked eocrinoids;
# c: a storm-cut step with layers and a dead trilobite on its back; d: the giant from the front, floating graptolites.
# Proportions: Aegirocassis after Van Roy et al. 2015 and Potin et al. 2023, Megistaspis after Gutierrez-Marco et al. 2017,
# Rhopalocystis after Allaire et al. 2017, Ampyx after Vannier et al. 2019, sponge after Botting et al. 2019. Colours are guesses.
# test=aeg|meg|eoc|gra|amp builds one model in an empty studio (nodes s1, s2, ...) for close-ups.
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa

reset()
from sea import *  # noqa

SHELF = ((0.020, 0.034, 0.030), (0.044, 0.078, 0.070), (0.085, 0.150, 0.132), (0.155, 0.262, 0.230), (0.30, 0.43, 0.37))
SUN = (142, 50)
water_haze(SHELF, visibility=arg("vis", 34.0), sun=SUN, glow=(0.36, 0.52, 0.42))
from plants import kites, unit, collection  # noqa
from creatures import crom, group  # noqa

D = math.radians
TEST = arg("test", "")
rng = np.random.default_rng(478)


# ─── SMALL HELPERS ──────────────────────────────────────────────────────────
def pch(x, X, Y):
    """Monotone cubic through the points: no overshoot, good for outlines."""
    X, Y, x = np.asarray(X, float), np.asarray(Y, float), np.asarray(x, float)
    h = np.diff(X)
    d = np.diff(Y) / h
    m = np.concatenate([[d[0]], np.where(d[:-1] * d[1:] > 0, 2 * d[:-1] * d[1:] / (d[:-1] + d[1:] + 1e-12), 0), [d[-1]]])
    i = np.clip(np.searchsorted(X, x, side="right") - 1, 0, len(X) - 2)
    t = (np.clip(x, X[0], X[-1]) - X[i]) / h[i]
    return (2 * t ** 3 - 3 * t ** 2 + 1) * Y[i] + (t ** 3 - 2 * t ** 2 + t) * h[i] * m[i] + (3 * t ** 2 - 2 * t ** 3) * Y[i + 1] + (t ** 3 - t ** 2) * h[i] * m[i + 1]


def skin(B, P, closed=False, mat=0, **attrs):
    """A grid of points (n, m, 3) as quads; closed joins the last column to the first."""
    n, m = P.shape[:2]
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m if closed else m - 1), indexing="ij")
    k = (j + 1) % m
    uv = np.stack(np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m), indexing="ij")[::-1], -1).reshape(-1, 2)
    B.add(P.reshape(-1, 3), np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + k, i * m + k], -1).reshape(-1, 4), uv, mat,
          **{key: np.broadcast_to(np.asarray(v, float), (n, m)).ravel() for key, v in attrs.items()})


def rope(B, pts, radii, n=24, sides=8, mat=0, squash=None, warp=None, **attrs):
    """A smooth tapering tube through control points."""
    R = crom(np.column_stack([np.asarray(pts, float), np.broadcast_to(np.asarray(radii, float), (len(pts),))]), n)
    P = R[:, :3] if warp is None else warp(R[:, :3])
    v, f, uv = tube(P, np.maximum(R[:, 3], 1e-5), sides, squash=None if squash is None else np.tile(squash, (n, 1)))
    B.add(v, f, uv, mat=mat, **attrs)
    return R


def adiff(a, b):
    return (a - b + np.pi) % (2 * np.pi) - np.pi


def translucent(g, col, share, surf):
    t = g.node("ShaderNodeBsdfTranslucent")
    g.put(t.inputs[0], col)
    return g.mix_shader(share, surf, t.outputs[0])


EYE = material("eye", lambda g: g.bsdf((0.012, 0.010, 0.008), 0.10, Coat_Weight=0.8))


# ─── AEGIROCASSIS, 2 m ──────────────────────────────────────────────────────
def aeg_shell(g):
    p = g.coord("Object")
    e, k = g.attr("edge"), g.attr("keel")
    n = g.noise(p, 4.5, 8, 0.62)
    blot = g.noise(g.vm("MULTIPLY", p, (0.8, 1.5, 1.5)), 13, 7, 0.62, 0.6)
    c = g.mix(g.step(0.34, 0.66, n), (0.075, 0.036, 0.020), (0.290, 0.140, 0.060))
    c = g.mix(g.step(0.53, 0.62, blot) * 0.75, c, (0.52, 0.34, 0.165))
    c = g.mix(g.step(0.47, 0.38, blot) * 0.80, c, (0.030, 0.020, 0.016))
    c = g.mix(g.step(0.84, 1.0, e + (n - 0.5) * 0.12) * 0.55, c, (0.36, 0.25, 0.125))
    c = g.mix(k * 0.55, c, (0.44, 0.35, 0.21))
    scr = g.noise(g.vm("MULTIPLY", p, (2.0, 46, 46)), 1.7, 4, 0.62)
    c = g.mix(g.step(0.60, 0.72, scr) * 0.40, c, (0.40, 0.35, 0.25))
    c = g.mix(g.step(0.15, -0.35, g.xyz(g.geo("Normal"))[2]) * 0.75, c, (0.40, 0.33, 0.235))
    pits = g.noise(p, 95, 4, 0.7)
    return g.bsdf(c, g.mix(n, (0.36, 0.36, 0.36), (0.58, 0.58, 0.58)), g.bump(pits * 0.35 + scr * 0.45 + n * 0.5, 0.35, 0.006), Coat_Weight=0.22, Coat_Roughness=0.30)


def aeg_trunk(g):
    p = g.coord("Object")
    t, r, dors = g.attr("t"), g.attr("ridge"), g.attr("dors")
    n = g.noise(p, 7, 7, 0.62)
    c = g.mix(g.step(0.34, 0.66, n), (0.085, 0.062, 0.040), (0.215, 0.150, 0.085))
    comb = g.mix(r, (0.075, 0.050, 0.032), g.mix(g.step(0.35, 0.65, n), (0.32, 0.225, 0.13), (0.52, 0.41, 0.265)))
    c = g.mix(dors * g.step(0.06, 0.20, t), c, comb)
    c = g.mix(g.step(0.88, 1.06, t) * 0.55, c, (0.50, 0.38, 0.23))
    c = g.mix(g.step(0.05, -0.55, g.xyz(g.geo("Normal"))[2]) * 0.8, c, (0.42, 0.34, 0.24))
    return g.bsdf(c, 0.46, g.bump(g.noise(p, 70, 5, 0.65) * 0.5 + n * 0.4, 0.3, 0.004), Coat_Weight=0.2, Coat_Roughness=0.3)


def aeg_flap(g):
    c, q = g.attr("c"), g.attr("q")
    n = g.noise(g.coord("Object"), 11, 6, 0.6)
    ray = g.m("ABSOLUTE", g.m("FRACT", c * 15.0) - 0.5) * 2
    col = g.mix(g.step(0.15, 1.0, q + (n - 0.5) * 0.7), (0.165, 0.095, 0.050), (0.50, 0.34, 0.19))
    col = g.mix(g.step(0.62, 0.95, ray) * 0.5, col, (0.075, 0.042, 0.026))
    col = g.mix(g.step(0.90, 1.0, c) * 0.4, col, (0.62, 0.48, 0.30))
    return translucent(g, col, 0.38, g.bsdf(col, 0.36, g.bump(ray, 0.35, 0.003), Coat_Weight=0.2))


AEG = {"shell": material("aeg_shell", aeg_shell), "trunk": material("aeg_trunk", aeg_trunk), "flap": material("aeg_flap", aeg_flap),
       "comb": material("aeg_comb", lambda g: translucent(g, g.mix(g.attr("tone"), (0.36, 0.170, 0.075), (0.88, 0.66, 0.40)), 0.35,
                                                          g.bsdf(g.mix(g.attr("tone"), (0.36, 0.170, 0.075), (0.88, 0.66, 0.40)), 0.42)))}


def aeg_shield(H, seed):
    """Central head shield: a long keeled roof with a pointed tip and two small down-turned points."""
    u = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, 190))
    w = pch(u, (0, .004, .015, .04, .10, .20, .30, .36, .41, .50, .62, .74, .85, .93, .975, 1), (0, .045, .085, .130, .178, .206, .211, .204, .186, .181, .170, .143, .101, .056, .023, 0))
    d = pch(u, (0, .04, .10, .20, .33, .42, .60, .80, .93, 1), (.004, .045, .083, .110, .122, .098, .078, .045, .018, .002))
    zc = pch(u, (0, .04, .12, .25, .45, .65, .85, 1), (.066, .088, .107, .120, .122, .108, .076, .042))
    A = D(78)
    a = np.linspace(-A, A, 111)
    e = np.abs(a) / A
    Y = w[:, None] * np.sin(a) / math.sin(A)
    Z = zc[:, None] - d[:, None] * (1 - np.cos(a)) / (1 - math.cos(A))
    X = np.repeat(u[:, None], len(a), 1)
    tri = np.clip(1 - np.abs(u - .365) / .055, 0, 1)[:, None] ** 1.15 * smooth(.76, 1, e)
    Z, X, Y = Z - .100 * tri, X - .030 * tri, Y * (1 + .02 * tri)
    keel = np.exp(-(Y / .008) ** 2) * smooth(1.0, .93, u)[:, None] * smooth(0, .05, u)[:, None]
    fold = fbm(X * 7 + seed, Y * 24, 3, seed=61)
    Zt = Z + .008 * keel - .0035 * np.exp(-((e - .90) / .035) ** 2) + .0045 * fold * smooth(0, .06, u)[:, None] * smooth(1, .9, u)[:, None]
    th = .0035 + .011 * (1 - e ** 8)
    up, un = np.stack([X, Y, Zt], -1), np.stack([X, Y * .992, Z - th * smooth(0, .03, w)[:, None]], -1)
    skin(H, np.concatenate([up, un[:, ::-1]], 1), True, edge=np.concatenate([np.tile(e, (len(u), 1)), np.zeros_like(X)], 1), keel=np.concatenate([keel, X * 0], 1))


def aegirocassis(name, seed=0, beat=0.0, turn=0.20, sag=0.05, feed=0.0):
    """x forward, z up, metres; the rear margin of the head shield is x = 0, its tip x = 1. Returns the parts for group()."""
    H, T, F, C, E = (Batch() for _ in range(5))
    r0 = np.random.default_rng(seed)

    def bend(P):  # the trunk swings sideways and hangs a little
        P = np.array(P, float)
        x, y = P[..., 0].copy(), P[..., 1].copy()
        b = np.clip(0.02 - x, 0, None)
        psi = turn * b ** 1.5
        P[..., 0], P[..., 1] = x + np.sin(psi) * y, turn * b ** 2.5 / 2.5 + np.cos(psi) * y
        P[..., 2] += (-sag * b ** 2 + 0.014 * np.sin(b * 5.5 + beat)) * smooth(0, 0.2, b)
        return P

    aeg_shield(H, seed)
    # Lateral shield plates: two ovals with a rounded bulge at the upper front and a ridge just below the middle.
    r, t = np.linspace(0, 1, 46)[:, None], np.linspace(0, 2 * np.pi, 160, endpoint=False)[None]
    R = 1 + .15 * np.exp(-(adiff(t, D(48)) / .55) ** 2) - .05 * np.exp(-(adiff(t, D(205)) / .6) ** 2)
    p, q = r * np.cos(t) * .236 * R, r * np.sin(t) * .128 * R
    out = .054 * (1 - r ** 2.6) ** .62 + .009 * np.exp(-((q + .012) / .009) ** 2) * (1 - r ** 4) - .0035 * np.exp(-((r - .90) / .03) ** 2) + .0045 * fbm(p * 9, q * 22, 3, seed=62) * (1 - r ** 6)
    for sd in (-1, 1):
        upv, nrm = np.array([0, sd * .25, .968]), np.array([0, sd * .968, -.25])
        P = np.array([.246, sd * .116, -.112]) + p[..., None] * np.array([1., 0, 0]) + q[..., None] * upv + out[..., None] * nrm
        P = np.concatenate([P, P[-1:] * [1, .97, 1] - nrm * .004, P[-1:] * [1, .80, 1]], 0)
        skin(H, P, True, edge=np.concatenate([np.repeat(r, 160, 1), np.zeros((2, 160))], 0), keel=np.concatenate([np.exp(-((q + .012) / .009) ** 2) * (1 - r ** 4) * .7, np.zeros((2, 160))], 0))
    # Soft head between the plates.
    Q = crom([(-.05, 0, -.035, .115, .06), (.08, 0, -.045, .125, .075), (.25, 0, -.055, .115, .085), (.40, 0, -.060, .085, .070), (.50, 0, -.055, .05, .040), (.535, 0, -.052, .004, .004)], 50)
    v, f, uv = tube(Q[:, :3], 1.0, 28, squash=Q[:, 3:5])
    T.add(v, f, uv, t=.0, ridge=0, dors=0)
    # Eyes: not known in this animal; modest ones where its relatives carry them.
    for sd in (-1, 1):
        rope(T, [(.055, sd * .10, -.01), (.032, sd * .15, .004), (.020, sd * .182, .010)], [.024, .017, .015], 10, 10, t=.5)
        k = np.linspace(-1, 1, 15)
        v, f, uv = tube(np.array([.016, sd * .190, .012]) + np.outer(k * .0165, unit([-.25, sd * .9, .25])), .0170 * np.sqrt(np.clip(1 - k ** 2, 4e-4, 1)), 18)
        E.add(v, f, uv)
    # Two comb arms: seven joints, each long blade with a fringe of fine bristles.
    for sd in (-1, 1):
        J = crom([(.43, sd * .050, -.085), (.475, sd * .064, -.108), (.520, sd * .074, -.128), (.560, sd * .078, -.158), (.585, sd * .076, -.196)], 40)
        rad = np.interp(np.linspace(0, 1, 40), [0, 1], [.027, .011]) * (1 + .10 * np.abs(np.sin(np.linspace(0, 7 * np.pi, 40))))
        v, f, uv = tube(J, rad, 14)
        C.add(v, f, uv, tone=.25)
        for i, L in enumerate((.085, .215, .245, .25, .24, .215, .175)):
            b = J[int(np.interp(i, [0, 6], [6, 37]))]
            ln = .16 + .058 * i + feed * .5
            d0 = unit([math.sin(ln), -sd * .13, -math.cos(ln)])
            s = np.linspace(0, 1, 15)
            path = b + np.outer(s * L, d0) + np.outer(-.10 * L * np.sin(s * np.pi * .9), [1, 0, 0]) + np.outer(-.10 * L * s ** 2, [0, sd, 0])
            v, f, uv = tube(path, .0125 * (1 - .70 * s), 8, squash=np.tile([.40, 1.0], (15, 1)))
            C.add(v, f, uv, tone=.55)
            ns = 92 if i else 34
            sp = np.linspace(.05, .99, ns)
            pos = np.stack([np.interp(sp, s, path[:, k]) for k in range(3)], -1)
            dr = unit(np.array([.88, -sd * .10, -.42]) + r0.normal(0, .05, (ns, 3)))
            kites(C, pos, dr, np.tile([0, 0, 1.], (ns, 1)), .034 * (1 - .35 * sp), .0027, mat=0, tone=1.0)
    # Trunk: eleven overlapping rings; their upper side carries a band of narrow blades (the gills).
    wt = np.array([1.0, 1.04, 1.06, 1.05, 1.0, .95, .88, .80, .72, .64, .57])
    sx = np.concatenate([[0], np.cumsum(wt) / wt.sum()])
    xs = lambda s: .05 - .93 * s
    W = lambda s: pch(s, (0, .12, .25, .40, .55, .70, .85, 1, 1.2), (.135, .165, .183, .176, .154, .121, .083, .046, .04))
    Hh = lambda s: pch(s, (0, .25, .50, .75, 1, 1.2), (.080, .092, .076, .050, .027, .02))
    zt = lambda s: -.030 + .015 * s
    nb = 58
    ang = np.concatenate([np.linspace(22, 158, nb * 6 + 1), np.linspace(158, 382, 92)[1:-1]])
    A2 = np.radians(ang)
    ph = (ang - 22) / 136 * nb
    env = smooth(20, 32, ang) * smooth(160, 148, ang) * (ang < 159)
    ridge = (.5 + .5 * np.cos(2 * np.pi * ph)) * env
    tt = np.array([-.04, .02, .08, .14, .22, .32, .44, .56, .68, .79, .88, .95, 1.01, 1.06, 1.10, 1.105, 1.06])
    for i in range(11):
        jag = np.interp(ph, np.arange(-1, nb + 2), r0.uniform(0, 1, nb + 3)) * env
        tl = tt[:, None] - .07 * jag * smooth(.8, 1.1, tt)[:, None]
        s = sx[i] + tl * (sx[i + 1] - sx[i])
        grow = .945 + .085 * smooth(-.05, .95, tt)[:, None]
        grow[-1] -= .05
        lift = .0050 * ridge * smooth(.04, .16, tt)[:, None] * (tt < 1.09)[:, None] + .003 * smooth(.7, 1.0, tt)[:, None]
        P = np.stack([xs(s), (W(s) * grow + lift) * np.cos(A2), zt(s) + (Hh(s) * grow + lift) * np.sin(A2) * np.where(np.sin(A2) < 0, .85, 1)], -1)
        skin(T, bend(P), True, t=np.repeat(tt[:, None], len(ang), 1), ridge=ridge, dors=env)
        L = xs(sx[i]) - xs(sx[i + 1])
        x0, x1 = xs(sx[i]) - .10 * L, xs(sx[i + 1]) - .12 * L
        k = 1 - .055 * i
        for sd in (-1, 1):
            swing = beat + i * .72 + (0.25 if sd > 0 else 0)
            for up_, th_, al, curl, span, sweep, pw in ((0, -16, D(-40 + 21 * math.sin(swing)), -.30 + .35 * math.cos(swing), .165 * k ** .8, .62, .78),
                                                        (1, 40, D(56 + 5 * math.sin(swing + 1)), .30, .060 * k ** .8, .75, .62)):
                q, c = np.linspace(0, 1, 18)[:, None], np.linspace(0, 1, 16)[None]
                an = al + curl * q[:, 0]
                dq = np.diff(q[:, 0], prepend=0)
                oy, oz = np.cumsum(np.cos(an) * dq) * span, np.cumsum(np.sin(an) * dq) * span
                xx0, xx1 = (x0, x1) if not up_ else (x0 - .28 * L, x1 + .02 * L)
                m = c * (1 - q) ** pw + sweep * q ** 1.35
                PX = xx0 + (xx1 - xx0) * m
                sm = (.05 - np.clip(PX, xx1, xx0)) / .93
                Py = W(sm) * .985 * math.cos(D(th_)) + oy[:, None]
                Pz = zt(sm) + Hh(sm) * .985 * math.sin(D(th_)) + oz[:, None] + .006 * np.sin(c * 7 + q * 3 + i) * q
                skin(F, bend(np.stack([PX, sd * Py, Pz], -1)), c=c, q=q)
    s = np.linspace(0, 1, 14)
    v, f, uv = tube(np.stack([.05 - .93 + .02 - .062 * s, s * 0, zt(1) - .004 * s], -1), 1.0, 26, squash=np.stack([.041 * np.sqrt(1 - .98 * s ** 2.4), .023 * np.sqrt(1 - .98 * s ** 2.4)], -1))
    T.add(bend(v), f, uv, t=.3, ridge=0, dors=0)
    return [H.build(name + "_shell", AEG["shell"]), T.build(name + "_trunk", AEG["trunk"]), F.build(name + "_flaps", AEG["flap"]), C.build(name + "_combs", AEG["comb"]), E.build(name + "_eyes", EYE)]


# ─── MEGISTASPIS, 20 to 30 cm with its tail spine ───────────────────────────
def meg_shell(g):
    p = g.coord("Object")
    t, ed = g.attr("tone"), g.attr("edge")
    n = g.noise(g.vm("ADD", p, g.vec(g.rand() * 9, 0, 0)), 7, 8, 0.64)
    fine = g.noise(p, 42, 5, 0.7)
    a = g.mix(g.rand(), (0.085, 0.042, 0.020), (0.060, 0.046, 0.030))
    b = g.mix(g.rand(), (0.320, 0.150, 0.058), (0.250, 0.165, 0.080))
    c = g.mix(g.step(0.33, 0.67, n), a, b)
    c = g.mix(g.step(0.56, 0.70, g.noise(p, 16, 5, 0.6)) * 0.35, c, (0.46, 0.29, 0.135))
    c = g.mix(t * 0.55, c, (0.050, 0.034, 0.022))
    c = g.mix(ed * 0.55, c, (0.44, 0.31, 0.165))
    c = g.mix(g.step(0.55, 0.75, fine) * 0.18, c, (0.55, 0.47, 0.34))
    return g.bsdf(c, 0.40, g.bump(fine * 0.5 + n * 0.4, 0.35, 0.010), Coat_Weight=0.25, Coat_Roughness=0.3)


MEG = material("meg", meg_shell)


def megistaspis(name, seed=0, sway=0.0, lift=0.07, link=False):
    """Length 1 without the tail spine (head +0.5, tail shield -0.5), about 1.5 with it. Flat asaphid with eight body rings."""
    B = Batch()
    # Head: half an ellipse with a wide flat border, low middle lobe, small eyes near it.
    v = np.sin(np.linspace(-np.pi / 2, np.pi / 2, 161))
    u = np.linspace(0, 1, 62)[:, None]
    y = .368 * v[None]
    xr, xf = .155 - .050 * np.abs(v[None]) ** 3, .155 + .345 * np.sqrt(np.clip(1 - v[None] ** 2, 0, 1))
    X, Y = xr + (xf - xr) * u, np.repeat(y, 62, 0)

    def head(X, Y):
        rho = np.sqrt((Y / .368) ** 2 + (np.clip(X - .155, 0, None) / .345) ** 2)
        z = .017 + .074 * np.clip(1 - (rho / .80) ** 2, 0, 1) ** .85 + .007 * np.exp(-((rho - .965) / .022) ** 2) - .004 * np.exp(-((rho - .82) / .03) ** 2)
        z = np.where(rho > .985, z - .012 * (rho - .985) / .015, z)
        gl = np.sqrt((Y / (.098 + .020 * smooth(.25, .36, X))) ** 2 + (np.clip(X - .265, 0, None) / .125) ** 2)
        z += .019 * smooth(1.04, .66, gl) - .0045 * np.exp(-((gl - 1.05) / .07) ** 2)
        z -= .008 * np.exp(-((X - .186) / .008) ** 2) * (np.abs(Y) < .34) * smooth(.36, .30, np.abs(Y))
        for s in (-1, 1):
            z += .026 * np.exp(-(((X - .292) / .027) ** 2 + ((Y - s * .128) / .024) ** 2) ** 1.3)
        return z
    Zh = head(X, Y)
    rho = np.sqrt((Y / .368) ** 2 + (np.clip(X - .155, 0, None) / .345) ** 2)
    P = np.stack([X, Y, Zh], -1)
    P = np.concatenate([P[:1] * [1, 1, 0] + [[[.004, 0, .004]]], P, P[-1:] * [1, .985, 0] + [[[-.006, 0, -.012]]]], 0)
    ed = smooth(.80, .95, rho)
    skin(B, P, tone=np.concatenate([Zh[:1] * 0, .5 * np.exp(-((X - .186) / .010) ** 2), Zh[:1] * 0], 0), edge=np.concatenate([ed[:1], ed, ed[-1:]], 0))
    for s in (-1, 1):
        rope(B, [(.245, s * .300, -.004), (.175, s * .335, .008), (.095, s * .366, .010), (.005, s * .394, .010), (-.085, s * .400, .015)], [.022, .032, .0235, .0125, .0018], 26, 12, squash=(1, .36), edge=.85, tone=0)
        k = np.linspace(-1, 1, 9)
        w_, f_, uv_ = tube(np.array([.293, s * .1385, float(head(np.array([[.292]]), np.array([[s * .128]]))[0, 0]) - .0165]) + np.outer(k * .013, [0, 0, 1.]), .0165 * np.sqrt(np.clip(1 - k ** 2, 4e-4, 1)), 14)
        B.add(w_, f_, uv_, mat=1)
    # Eight thoracic rings, each lying over the next one behind it.
    v = np.linspace(-1, 1, 141)[None]
    t = np.array([0, .10, .20, .30, .40, .50, .60, .70, .80, .90, 1.0, 1.10, 1.12])[:, None]
    for i in range(8):
        hw = (.300, .308, .312, .313, .311, .306, .299, .290)[i]
        x0, ax = .163 - .0375 * i, .102 - .0018 * i
        y = hw * v
        p = np.clip((np.abs(y) - ax) / (hw - ax), 0, 1)
        end = np.sqrt(np.clip(1 - (np.clip(np.abs(v) - .93, 0, None) / .07) ** 2, .02, 1))
        X = x0 - .0375 * (.5 + (t - .5) * end) - .026 * p ** 2.2
        z = np.where(np.abs(y) < ax, .070 + .031 * np.sqrt(np.clip(1 - (y / ax) ** 2, 0, 1)) + .006 * np.sin(np.clip(t, 0, 1) * np.pi), .071 - .010 * p - .046 * smooth(.30, 1.05, p))
        z = z - .009 * np.exp(-((np.abs(y) - ax) / .009) ** 2) + .007 * smooth(.2, 1.0, t) - .0048 * np.exp(-((t - .34 - .22 * p) / .10) ** 2) * smooth(.02, .12, p) * smooth(1.0, .75, p)
        z = np.repeat(z, 1, 0) + np.where(t > 1.11, -.014, 0)
        fur = np.exp(-((np.abs(y) - ax) / .010) ** 2) * np.ones_like(t)
        skin(B, np.stack([X, np.repeat(y, 13, 0), z], -1), tone=.75 * fur + .35 * smooth(.2, 0, t), edge=.6 * smooth(.86, 1.0, np.abs(v)) * np.ones_like(t) + .35 * smooth(.75, 1.0, t))
    # Tail shield: a rounded triangle with a smooth wide border drawn out into the spine.
    v = np.sin(np.linspace(-np.pi / 2, np.pi / 2, 141))[None]
    u = np.linspace(0, 1, 60)[:, None]
    y = .290 * v
    xf, dep = -.133 - .016 * np.abs(v) ** 2, .372 * np.clip(1 - np.abs(v) ** 1.5, 0, 1) ** .85
    X = xf - dep * u
    k = np.clip(1 - np.abs(v) ** 1.5, 0, 1) ** .85 * (1 - u)
    axw = .092 * (1 - .60 * u)
    z = .014 + .060 * smooth(.10, .80, k) ** .8 + .006 * np.exp(-((k - .05) / .03) ** 2)
    z = z + .024 * np.sqrt(np.clip(1 - (y / axw) ** 2, 0, 1)) * smooth(.86, .74, u) - .006 * np.exp(-((np.abs(y) - axw) / .010) ** 2) * smooth(.86, .74, u)
    z = z - .0024 * (.5 + .5 * np.cos(u * 2 * np.pi * 15)) * smooth(.85, .5, u) * smooth(.12, .3, k) - .0018 * (.5 + .5 * np.cos((u * 1.0 + np.abs(v) * .35) * 2 * np.pi * 8)) * (np.abs(y) > axw) * smooth(.15, .35, k)
    P = np.stack([X, np.repeat(y, 60, 0), z], -1)
    P = np.concatenate([P[:1] + [[[.010, 0, -.012]]], P, P[-1:] * [1, .985, 0] + [[[.006, 0, -.010]]]], 0)
    ed = smooth(.22, .08, k)
    skin(B, P, tone=np.concatenate([z[:1] * 0, .5 * np.exp(-((np.abs(y) - axw) / .012) ** 2) * smooth(.86, .74, u), z[:1] * 0], 0), edge=np.concatenate([ed[:1], ed, ed[-1:]], 0))
    rope(B, [(-.440, 0, .012), (-.505, 0, .016), (-.575, .1 * sway, .019), (-.74, .3 * sway, .026 + lift * .3), (-.90, .65 * sway, .030 + lift * .65), (-1.03, sway, .032 + lift)], [.040, .026, .0145, .0095, .0060, .0016], 40, 10, squash=(1, .72), edge=.5, tone=.1)
    # Antennae, thin and bent.
    for s in (-1, 1):
        rope(B, [(.455, s * .055, .004), (.56, s * .105, .030), (.68, s * (.20 + .04 * math.sin(seed)), .042), (.78, s * .33, .022)], [.0062, .0048, .0034, .0014], 22, 6, edge=.8)
    return B.build(name, [MEG, EYE], link=link)


# ─── AMPYX, about 2 cm, blind, three long spines ────────────────────────────
AMP = material("amp", lambda g: g.bsdf(g.mix(g.attr("tone"), g.mix(g.rand(), (0.36, 0.225, 0.120), (0.50, 0.36, 0.205)), g.mix(g.rand(), (0.10, 0.055, 0.032), (0.16, 0.10, 0.058))), 0.42,
                                       g.bump(g.noise(g.coord("Object"), 14, 5), 0.3, 0.02), Coat_Weight=0.25))


def ampyx(name, seed=0):
    """Length 1 without spines. Front spine 1.15, cheek spines more than 2, curved back almost parallel."""
    B = Batch()
    r0 = np.random.default_rng(seed)
    xs_ = np.linspace(0, 1, 90)
    x = .5 - xs_
    hw = pch(xs_, (0, .02, .08, .18, .30, .40, .44, .46, .72, .86, .95, 1), (.02, .07, .165, .275, .375, .435, .44, .415, .375, .27, .14, .0))
    v = np.linspace(-1, 1, 61)[None]
    X, Y = np.repeat(x[:, None], 61, 1), hw[:, None] * v
    z = .03 + .13 * (1 - np.abs(v) ** 2.2) * smooth(0, .16, xs_)[:, None] * smooth(1.0, .8, xs_)[:, None]
    gl = np.sqrt((Y / .15) ** 2 + ((X - .26) / .24) ** 2)
    z = z + .12 * np.clip(1 - gl ** 2, 0, 1) ** .6
    th = (xs_ > .44) & (xs_ < .72)
    seg = np.abs(np.sin((xs_ - .44) / .28 * 6 * np.pi))[:, None]
    z = z + np.where(th[:, None], -.030 * (1 - seg) ** 2, 0) + .05 * np.clip(1 - (Y / .11) ** 2, 0, 1) ** .6 * smooth(.44, .48, xs_)[:, None] * smooth(1.0, .9, xs_)[:, None]
    tone = np.where(th[:, None], (1 - seg) ** 3, 0) + .6 * np.exp(-((xs_ - .435) / .012) ** 2)[:, None]
    P = np.stack([X, Y, z], -1)
    P = np.concatenate([P[:, :1] * [1, 1, 0], P, P[:, -1:] * [1, 1, 0]], 1)
    tone = np.broadcast_to(tone, (90, 61))
    skin(B, P, tone=np.concatenate([tone[:, :1], tone, tone[:, -1:]], 1))
    j = r0.normal(0, .05, 4)
    rope(B, [(.42, 0, .13), (.60, 0, .13), (1.05, j[0], .15), (1.65, 1.6 * j[0], .17 + j[1])], [.050, .034, .026, .006], 22, 7, tone=.15)
    for s in (-1, 1):
        rope(B, [(.17, s * .33, .06), (.08, s * .47, .07), (-.20, s * .62, .07), (-.75, s * (.66 + j[2]), .07), (-1.45, s * (.58 + j[2]), .07), (-2.05, s * (.50 + 2 * j[3]), .08)], [.055, .045, .036, .030, .022, .006], 34, 7, tone=.15)
    return B.build(name, [AMP], link=False)


# ─── RHOPALOCYSTIS, stalked eocrinoids ──────────────────────────────────────
def eoc_mat(g):
    p = g.coord("Object")
    gr, t, arm = g.attr("groove"), g.attr("t"), g.attr("arm")
    n = g.noise(p, 2.2, 6, 0.6)
    a = g.ramp(g.rand(), (0.0, (0.52, 0.375, 0.215)), (0.35, (0.60, 0.475, 0.325)), (0.7, (0.44, 0.265, 0.165)), (1.0, (0.56, 0.44, 0.255)))
    c = g.mix(g.step(0.3, 0.75, n) * 0.5, a, (0.68, 0.57, 0.42))
    c = g.mix(gr * 0.72, c, (0.13, 0.075, 0.045))
    c = g.mix(arm * 0.72, c, g.mix(t, (0.30, 0.155, 0.085), (0.66, 0.47, 0.29)))
    return g.bsdf(c, 0.62, g.bump(g.noise(p, 30, 5, 0.7), 0.35, 0.02))


EOC = material("eoc", eoc_mat)
PROFILE = ((0, .10, .25, .45, .65, .80, .90, .97, 1.02, 1.04), (.066, .092, .118, .168, .224, .254, .250, .205, .11, 0))


def eocrinoid(name, seed, stem=2.2, arms=20, arm_len=2.4, lean=.30, spread=1.0):
    """Unit: length of the cup (theca). Root at the origin, current runs toward +x."""
    B = Batch()
    r0 = np.random.default_rng(seed)
    # Stem: creeps over the mud, then rises.
    k = r0.normal(0, 1, 6)
    top = np.array([.16 * stem * lean * 2, .10 * k[0], stem * .78])
    pts = [(-.75, .25 * k[1], -.14), (-.42, .14 * k[1], -.035), (-.10, .03 * k[2], .03), (.05 * k[3], .05 * k[2], .28 * stem), (top[0] * .45 + .06 * k[4], top[1] * .5, .56 * stem), tuple(top)]
    n = 190
    Q = crom([(*p, 0) for p in pts], n)[:, :3]
    s = np.linspace(0, 1, n)
    joint = np.sin(np.cumsum(np.linspace(1.0, .75, n) * (1 + .12 * np.sin(np.arange(n) * .23 + seed))) * 1.9)  # disc after disc
    v, f, uv = tube(Q, np.interp(s, [0, .5, 1], [.030, .045, .078]) * (1 + .075 * joint), 10)
    B.add(v, f, uv, t=np.concatenate([np.repeat(s, 11), [0, 1]]) * .3, groove=np.concatenate([np.repeat(.30 - .30 * joint, 11), [0, 0]]), arm=0)
    # Cup: a club of bulging plates.
    axis = unit(Q[-1] - Q[-8] + np.array([lean * .10, .05 * k[5], .02]))
    e1 = unit(np.cross(axis, [0, 1, .1]))
    e2 = np.cross(axis, e1)
    hh, tt = np.meshgrid(1.04 * (1 - (1 - np.linspace(0, 1, 46)) ** 1.25), np.linspace(0, 2 * np.pi, 72, endpoint=False), indexing="ij")
    rr = pch(hh, *PROFILE)
    cen = [(h + r0.normal(0, .012), 2 * np.pi * (i + .5 * (j % 2) + r0.normal(0, .10)) / m) for j, (h, m) in enumerate(((.04, 3), (.20, 5), (.36, 5), (.50, 8), (.63, 10), (.75, 11), (.86, 11), (.95, 9), (1.02, 5))) for i in range(m)]
    dist = np.stack([np.hypot((hh - h) * 1.05, adiff(tt, a) * np.maximum(rr, .05)) for h, a in cen], -1)
    dist.sort(-1)
    edge = smooth(0, .030, dist[..., 1] - dist[..., 0])
    rr = rr + (.016 * edge + .014 * np.clip(1 - dist[..., 0] / .075, 0, 1) - .012) * smooth(0, .06, 1.04 - hh) * smooth(-.01, .09, hh)
    P = Q[-1] + (hh[..., None] - .02) * axis + rr[..., None] * (np.cos(tt)[..., None] * e1 + np.sin(tt)[..., None] * e2)
    skin(B, P, True, groove=1 - edge, t=hh, arm=0)
    # Feeding arms: thin threads in five bundles, swept by the current.
    cur = np.array([1., 0, 0])
    for i in range(arms):
        a = 2 * np.pi * ((i // 4) + .16 * (i % 4)) / (arms / 4) + r0.normal(0, .06)
        o = math.cos(a) * e1 + math.sin(a) * e2
        rb = .19 - .035 * (i % 2)
        b = Q[-1] + axis * (pch(rb, (0, .11, .205, .25), (1.03, .995, .945, .88)) - .03) + o * rb
        L = arm_len * r0.uniform(.78, 1.12)
        q = np.linspace(0, 1, 16)[:, None]
        w1, w2 = r0.uniform(0, 6), r0.normal(0, 1, 2)
        path = b + L * (axis * (q * .90 - .16 * q ** 2) + o * spread * (.34 * q - .10 * q ** 2 + .10 * np.sin(q * 3.4 + w1) * q) + cur * lean * (.95 * q ** 2) + e2 * .05 * w2[0] * np.sin(q * 5 + w1) * q)
        path = path + np.array([0, 0, -1.]) * L * .10 * q ** 3 * (1 + .6 * w2[1])
        v, f, uv = tube(path, np.linspace(.026, .009, 16), 5)
        B.add(v, f, uv, arm=1, t=np.concatenate([np.repeat(q[:, 0], 6), [0, 1]]), groove=0)
    return B.build(name, [EOC], link=False)


# ─── PELLIPIRANIA, a furry barrel sponge with a crown of needles ────────────
SPO = material("spo", lambda g: g.bsdf(g.mix(g.attr("tone"), g.mix(g.rand(), (0.175, 0.125, 0.075), (0.235, 0.165, 0.10)), g.mix(g.rand(), (0.60, 0.51, 0.36), (0.68, 0.545, 0.375))), 0.75))


def pellipirania(name, seed):
    """Height of the barrel = 1 (84 mm in the fossil), widest 0.48, rim 0.32, crown needles 0.4."""
    B = Batch()
    r0 = np.random.default_rng(seed)
    prof = lambda h: pch(h, (-.06, 0, .10, .30, .55, .70, .88, 1.0), (.06, .10, .15, .200, .232, .238, .200, .162))
    h, t = np.meshgrid(np.concatenate([np.linspace(-.06, 1, 40), np.linspace(.99, .55, 9)]), np.linspace(0, 2 * np.pi, 60, endpoint=False), indexing="ij")
    r = np.where(np.arange(49)[:, None] < 40, prof(h), .150 - .05 * (np.arange(49)[:, None] - 39) / 9)
    r = r * (1 + .05 * fbm(np.cos(t) * 1.6 + seed, np.sin(t) * 1.6 + h * 2, 3, seed=70 + seed))
    leanv = r0.normal(0, .06, 2)
    mid = lambda h: np.stack([leanv[0] * h ** 2, leanv[1] * h ** 2, h], -1)
    skin(B, mid(h) + np.stack([r * np.cos(t), r * np.sin(t), 0 * r], -1), True, tone=np.where(np.arange(49)[:, None] < 40, .25, 0.0))
    n = 9500
    h, t = r0.uniform(-.02, 1, n), r0.uniform(0, 2 * np.pi, n)
    o = np.stack([np.cos(t), np.sin(t), 0 * t], -1)
    dr = unit(o * r0.uniform(.5, 1.0, (n, 1)) + [0, 0, 1.] * r0.uniform(.3, 1.1, (n, 1)) + r0.normal(0, .22, (n, 3)))
    kites(B, mid(h) + o * (prof(h) - .004)[:, None], dr, unit(np.cross(dr, o + r0.normal(0, .3, (n, 3)))), r0.uniform(.045, .090, n), .0042, mat=0, tone=r0.uniform(.35, 1.0, n))
    n = 150
    t = r0.uniform(0, 2 * np.pi, n)
    o = np.stack([np.cos(t), np.sin(t), 0 * t], -1)
    dr = unit(o * r0.uniform(.10, .55, (n, 1)) + [0, 0, 1.] + r0.normal(0, .06, (n, 3)))
    side, lens, foot = unit(np.cross(dr, o)), r0.uniform(.33, .47, n), mid(np.full(n, .97)) + o * .158
    for sd in (side, unit(np.cross(dr, side))):  # two crossed blades per needle, so that none vanishes edge-on
        kites(B, foot, dr, sd, lens, .0085, mat=0, tone=.95)
    return B.build(name, [SPO], link=False)


# ─── GRAPTOLITES, floating nets ─────────────────────────────────────────────
GRA = material("gra", lambda g: g.bsdf(g.mix(g.noise(g.coord("Object"), 5, 5, 0.6), (0.050, 0.040, 0.022), (0.215, 0.150, 0.070)), 0.45, Coat_Weight=0.2))


def net(B, seed, height=1.0, width=.42, start=8, steps=(.10, .24, .50), bars=.050, thick=.0042, turnm=None, bow=.10):
    """A cone of forking threads tied by cross bars: tip at the origin, open side down. turnm: 3x3 matrix, or None."""
    r0 = np.random.default_rng(seed)
    n = start * 2 ** len(steps)
    dr = r0.normal(0, 1, 2) * bow
    ph = r0.uniform(0, 6, 4)

    def on(rho, a):  # a point of the cone, gently dented and bent by the current
        rad = width * rho ** .86 * (1 + .07 * np.sin(2 * a + ph[0]) + .05 * np.sin(3 * a + ph[1] + rho * 2) + .035 * smooth(.6, 1, rho) * np.sin(5 * a + ph[2]))
        P = np.stack([rad * np.cos(a) + dr[0] * rho ** 2, rad * np.sin(a) + dr[1] * rho ** 2, -rho * (1 - .06 * np.sin(2 * a + ph[3]) * rho)], -1) * height
        return P if turnm is None else P @ np.asarray(turnm).T
    own = 2 * np.pi * (np.arange(n) + r0.normal(0, .13, n)) / n
    gen = [own]
    while len(gen[-1]) > start:
        gen.append(gen[-1].reshape(-1, 2).mean(1))
    gen = gen[::-1]  # gen[0] = first branches ... gen[-1] = rim branches

    def angle(i, rho):
        a = gen[0][i >> len(steps)] + 0 * rho
        for j, st in enumerate(steps):
            a = a + (gen[j + 1][i >> (len(steps) - 1 - j)] - gen[j][i >> (len(steps) - j)]) * smooth(st, st + .13, rho)
        return a + .012 * np.sin(rho * 14 + i * 1.7)
    ends = r0.uniform(.93, 1.05, n)
    for lev in range(len(steps) + 1):
        lo = 0.0 if lev == 0 else steps[lev - 1]
        for i in range(0, n, 2 ** (len(steps) - lev)):
            hi = steps[lev] if lev < len(steps) else ends[i]
            rho = np.linspace(lo, hi, 5 if lev < len(steps) else 20)
            v, f, uv = tube(on(rho, angle(i, rho)), thick * height * (1 - .25 * rho), 4, cap=False)
            B.add(v, f, uv)
    for i in range(n):
        for rho in np.arange(.16 + bars * r0.uniform(0, 1), .97, bars * 1.0):
            rho = rho + r0.normal(0, bars * .12)
            a0, a1 = angle(i, np.array([rho]))[0], angle((i + 1) % n, np.array([rho]))[0]
            gap = adiff(a1, a0)
            if gap > .02 and rho < min(ends[i], ends[(i + 1) % n]):
                v, f, uv = tube(on(np.array([rho, rho, rho]), a0 + gap * np.array([0, .5, 1])), thick * height * .55, 3, cap=False)
                B.add(v, f, uv)


def sagenograptus(name, seed, link=False):
    B = Batch()
    net(B, seed)
    rope(B, [(0, 0, -.01), (.02, .01, .10), (-.01, .02, .22), (.03, 0, .36)], [.0050, .0035, .0025, .0015], 16, 5)
    return B.build(name, [GRA], link=link)


def calyxdendrum(name, seed, cones=5, link=False):
    """Four to six little cones joined at their tips like an umbrella; unit: length of one cone (5 cm)."""
    B = Batch()
    r0 = np.random.default_rng(seed)
    for i in range(cones):
        a = 2 * np.pi * (i + r0.normal(0, .06)) / cones
        M = rot([0, 0, 1], a) @ rot([0, 1, 0], -D(56 + r0.normal(0, 5)))
        net(B, seed * 10 + i, 1.0, .42, 6, (.18, .48), .075, .0085, M, .03)
    return B.build(name, [GRA], link=link)


# ─── LIGHT ──────────────────────────────────────────────────────────────────
def cold_light(depth=26.0, strength=4.4, color=(1.0, 0.98, 0.86), caustics=0.30, window=((0.30, 0.47, 0.39), (0.66, 0.84, 0.70)), window_size=.66, softness=7.0):
    """Like sea_light, but the water around the scene uses the same formula as the haze on the things, so the far floor has no edge."""
    colour = HAZE["color"]

    def gobo(g):
        p = g.pos()
        q = g.vm("ADD", p, g.vm("SCALE", g.vec(g.noise(p, 0.35, 3), g.noise(g.vm("ADD", p, (7, 2, 5)), 0.35, 3), 0), scale=2.4))
        line = g.step(0.20, 0.0, g.voronoi(q, 0.55, "DISTANCE_TO_EDGE")) ** 2.0 + g.step(0.14, 0.0, g.voronoi(g.vm("ADD", q, (3.3, 1.7, 0)), 1.0, "DISTANCE_TO_EDGE")) ** 2.0 * 0.5
        t, clear = g.node("ShaderNodeBsdfTransparent"), g.node("ShaderNodeBsdfTransparent")
        g.put(t.inputs[0], g.vm("SCALE", g.vec(1, 1, 1), scale=(0.62 - 0.32 * caustics) + line * 1.9 * caustics))
        return g.mix_shader(V(g, g.node("ShaderNodeLightPath").outputs["Is Shadow Ray"]), clear.outputs[0], t.outputs[0])
    dens, HAZE["density"] = HAZE["density"], 0.0
    q = 400.0
    mesh_object("surface", [[-q, -q, depth], [q, -q, depth], [q, q, depth], [-q, q, depth]], np.array([[0, 1, 2, 3]]), material("gobo", gobo))
    HAZE["density"] = dens
    w = bpy.data.worlds.new("sea")
    bpy.context.scene.world = w
    w.use_nodes = True
    g = Graph(w.node_tree)
    d = g.coord("Generated")
    x, y, z = g.xyz(d)
    toward = g.m("MAXIMUM", g.vm("DOT_PRODUCT", d, HAZE["sun"]), 0.0)
    col = g.mix(toward ** 6 * 0.55, colour(g, d), HAZE["glow"])
    up = g.m("MAXIMUM", z, 0.05)
    s = g.vec(x / up, y / up, 0)
    win = g.step(window_size, window_size + 0.24, z + (g.noise(s, 2.6, 5, 0.6) - 0.5) * 0.20)
    col = g.mix(win * 0.85, col, g.mix(g.step(0.48, 0.78, g.noise(s, 5.5, 4, 0.6, 0.8)) * 0.7, *window))
    bg = g.node("ShaderNodeBackground")
    g.put(bg.inputs[0], col)
    g.out(bg.outputs[0], "ShaderNodeOutputWorld")
    add_sun(*HAZE["sun_angles"], strength, color, softness)


# ─── STUDIO: one model alone, for close-ups while building ──────────────────
if TEST:
    def plain(g):
        n = g.noise(g.pos(), 3, 6)
        return g.bsdf(g.mix(n, (0.07, 0.065, 0.05), (0.17, 0.155, 0.12)), 0.9)
    polar_terrain("floor", lambda x, y: 0 * x, material("plain", plain), r0=.2, r1=200, nr=60, nt=90)
    N = {}
    if TEST == "aeg":
        group("hero", aegirocassis("aeg", 1, 0.6), (0, 0, 1.2), 0, 1.0)
        N = {"s1": (0.1, -2.6, 1.25, 0), "s2": (2.0, -1.7, 1.65, -52), "s3": (0.0, 0.0, 4.0, 0), "s4": (-1.9, -1.5, 1.7, 52), "s5": (1.2, -1.0, .95, -40)}
    if TEST == "meg":
        for i in range(3):
            m = megistaspis(f"meg{i}", i, (-.12, .1, .2)[i], link=True)
            m.location, m.scale, m.rotation_euler = ((i - 1) * 1.3, 0, 0.01), (1, 1, 1), (0, 0, D((90, 90, 60)[i]))
        N = {"s1": (0, -2.4, 1.6, 0), "s2": (0, 0, 3.0, 0), "s3": (-1.6, -1.0, .5, 40)}
    if TEST == "eoc":
        for i in range(5):
            o = eocrinoid(f"eoc{i}", i, 2.0 + .3 * i, lean=.15 + .08 * i)
            bpy.context.scene.collection.objects.link(o)
            o.location, o.scale = ((i - 2) * 1.9, 0, 0), (1, 1, 1)
        for i in range(3):
            o = pellipirania(f"spo{i}", i)
            bpy.context.scene.collection.objects.link(o)
            o.location, o.scale = ((i - 1) * 2.0, -2.2, 0), (1.3, 1.3, 1.3)
        N = {"s1": (0, -9, 2.6, 0), "s2": (0, -5.6, 1.7, 0), "s3": (-3.4, -2.6, 2.6, 0)}
    if TEST == "gra":
        o = sagenograptus("sag", 1, True)
        o.location = (-.7, 0, 1.6)
        for i in range(2):
            o = calyxdendrum(f"cal{i}", i, 4 + i, True)
            o.location, o.scale = (.4 + .75 * i, 0, 1.3), (.35, .35, .35)
        a = ampyx("amp", 1)
        bpy.context.scene.collection.objects.link(a)
        a.location, a.scale, a.rotation_euler = (0, -.8, .15), (.2, .2, .2), (0, 0, .6)
        N = {"s1": (0, -2.4, 1.25, 0), "s2": (0, -1.6, .75, 0)}
    cold_light(strength=arg("sun", 4.4))
    log("studio", TEST)
    render(N, "ordovician", exposure=arg("ev", 0.4), look="AgX - Medium High Contrast")
    sys.exit()


# ─── LAYOUT (1 unit = 25 cm of the real sea floor) ──────────────────────────
# c (step in the mud, dead trilobite) – a (the giant from its side) – b (meadow of eocrinoids) – d (the giant from the front, graptolites)
NODE_XY = {"a": (0.0, 0.0), "b": (6.9, 3.3), "c": (-6.4, 2.4), "d": (7.0, 7.5)}
PTS = {k: np.array(v) for k, v in NODE_XY.items()}
WALKS = [("c", "a"), ("a", "b"), ("b", "d")]
RISE = (10.7, 3.3)           # the low bank with the meadow
RX, RY, WAVE = .40, .917, .27  # storm ripples: direction and wave length
DEAD = (-7.72, 4.35, 215, .92)  # the overturned trilobite at c: x, y, heading, length
# Trilobites: x, y, heading (degrees, 0 = +x), body length without spine, length of the track behind, bend of the track
MEGS = [(1.35, 2.45, 205, .86, 3.0, .16), (3.75, 4.75, 232, .66, 2.4, -.2), (-1.55, 2.75, 330, .76, 2.0, .3), (-.3, 3.75, 190, .60, 0, 0), (-1.5, -2.6, 60, .80, 3.0, .2), (2.7, -2.7, -40, .62, 2.2, -.25),
        (-3.1, 4.4, 20, .60, 0, 0), (8.05, .75, 128, .80, 2.6, -.2), (8.85, 5.75, 200, .70, 1.8, .2), (5.0, .4, 20, .58, 1.5, .3), (10.3, 7.1, 230, .84, 2.6, .18), (5.9, 11.0, -20, .74, 2.2, -.2),
        (11.8, 10.6, 160, .66, 0, 0), (-6.6, -3.9, 75, .7, 2.0, .2), (-5.0, 5.0, -70, .64, 1.8, -.25), (-11.2, 1.2, 40, .62, 0, 0), (1.5, 14.5, 10, .8, 0, 0), (15.0, 6.0, 190, .8, 0, 0)]


def seg_dist(x, y, p, q):
    p, q = np.asarray(p, float), np.asarray(q, float)
    d = q - p
    t = np.clip(((x - p[0]) * d[0] + (y - p[1]) * d[1]) / (d @ d), 0, 1)
    return np.hypot(x - p[0] - t * d[0], y - p[1] - t * d[1])


def scarp_x(y):
    """Edge of a storm-cut step west of standpoint c; the sand sheet lies on its high side (smaller x)."""
    y = np.clip(y, -9, 14)
    return -9.5 - .030 * (y - 2.6) ** 2 + .34 * np.sin(y * .62 + .4) + .16 * np.sin(y * 1.3) + .05 * fbm(y * 1.7, y * 0 + 4.4, 4, seed=56)


def scarp_h(y):
    return 1.05 * (1 - smooth(3.4, 8.2, np.abs(y - 2.4)))


def plain_ground(x, y):
    """Everything but the step and the tracks. Returns height, share of sand, ripple crests."""
    r = np.min([np.hypot(x - p[0], y - p[1]) for p in PTS.values()], 0)
    off = np.min([seg_dist(x, y, PTS[p], PTS[q]) for p, q in WALKS], 0)
    z = 2.0 * fbm(x / 11, y / 11, 3, seed=30) * smooth(1.6, 9, off) + .26 * fbm(x / 2.6, y / 2.6, 3, seed=31)
    z += smooth(16, 70, r) * (fbm(x / 30, y / 30, 4, seed=39) * 9 + 1.5)
    dx, dy = x - RISE[0], y - RISE[1]
    dd = np.hypot(dx / 1.9, dy / 2.5) * (1 + .22 * fbm(x / 1.3, y / 1.3, 3, seed=44))
    bank = np.exp(-dd ** 3.2)
    z += .62 * bank
    sx = x - scarp_x(y)
    high = smooth(.05, -.05, sx) * smooth(.05, .5, scarp_h(y))
    where = smooth(-.10, .14, fbm(x / 3.4 + 3, y / 3.4, 4, seed=35) + .12 * high) * (1 - .8 * bank)
    where = where * smooth(.35, 1.1, np.hypot(x - DEAD[0], y - DEAD[1]) - .15 * np.sin(5 * np.arctan2(y - DEAD[1], x - DEAD[0])))
    near = 1 - smooth(6.6, 9.0, r)
    m = near > 0
    ph = np.zeros_like(x)
    ph[m] = (x[m] * RX + y[m] * RY) / WAVE + 2.4 * fbm(x[m] / 3.0, y[m] / 3.0, 3, .45, seed=33) + .9 * fbm(x[m] / .8 + 5, y[m] / 1.1, 2, seed=34)
    crest = np.where(m, (1 - np.abs(np.sin(ph * np.pi))) ** 1.25, .35)
    z += .042 * (crest - .35) * where * near
    # Small mounds and pits where animals dig in the mud.
    lump = np.clip(fbm(x[m] / .55, y[m] / .55, 4, .58, seed=37), -.5, .8)
    z[m] += ((.10 * lump + .05 * np.clip(ridged(x[m] / .42, y[m] / .42, 3, seed=47) - .55, 0, 1)) * (1 - .8 * where[m]) + .010 * fbm(x[m] / .10, y[m] / .10, 3, .6, seed=41)) * near[m]
    return z, {"sand": where, "crest": crest, "far": 1 - near}


def track_path(t, n=90):
    """Middle line of a track, from under the trilobite backwards: (n, 2) points and the running length."""
    x, y, yaw, size, length, bend = t
    s = np.linspace(-.10 * size / .19, length, n)
    a = D(yaw) + np.pi + bend * s + .22 * np.sin(s * 1.5 + x * 7)
    ds = np.gradient(s)
    P = np.stack([np.cumsum(np.cos(a) * ds), np.cumsum(np.sin(a) * ds)], -1)
    i = np.argmin(np.abs(s))
    return P - P[i] + [x, y], s


TRACKS = [t for t in MEGS if t[4] > 0]


def ground(x, y):
    z, at = plain_ground(x, y)
    sx, h = x - scarp_x(y), scarp_h(y)
    z = z + h * smooth(-.10, -.22, sx) + .16 * smooth(.05, .5, h) * np.exp(-np.clip(sx, 0, None) / .32) * (sx > -.16)
    for t in TRACKS:  # room for the finely modelled tracks
        P, s = track_path(t, 46)
        w = .34 * t[3]
        m = (np.abs(x - P[:, 0].mean()) < np.ptp(P[:, 0]) / 2 + 2 * w) & (np.abs(y - P[:, 1].mean()) < np.ptp(P[:, 1]) / 2 + 2 * w)
        if m.any():
            dd = np.hypot(x[m][:, None] - P[None, :, 0], y[m][:, None] - P[None, :, 1])
            k = dd.argmin(1)
            z[m] -= .085 * smooth(1.18 * w, .98 * w, dd.min(1)) * smooth(t[4], .72 * t[4], s[k]) * smooth(-.16 * t[3], .22 * t[3], s[k])
    return z, at


def h1(x, y):
    x, y = np.atleast_2d(np.asarray(x, float)), np.atleast_2d(np.asarray(y, float))
    z, _ = plain_ground(x.copy(), y.copy())
    return (z + scarp_h(y) * smooth(-.10, -.22, x - scarp_x(y)))[0]


def at1(x, y):
    return float(h1([x], [y])[0])


def seat(x, y, yaw, size=.35, dz=0.0):
    """Position and Euler angles of something that lies on the floor and follows its slope. yaw in radians."""
    from mathutils import Matrix
    hx = (at1(x + size, y) - at1(x - size, y)) / (2 * size)
    hy = (at1(x, y + size) - at1(x, y - size)) / (2 * size)
    n = unit([-hx, -hy, 1.0])
    f = unit(np.array([math.cos(yaw), math.sin(yaw), 0]) - n * (n @ [math.cos(yaw), math.sin(yaw), 0]))
    M = Matrix(np.stack([f, np.cross(n, f), n], 1).tolist())
    z = np.mean([at1(x + size * a, y + size * b) for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))])
    return (x, y, float(z) + dz), tuple(M.to_euler())


def silt(g, sand, crest, far, layer=None):
    """Blue-grey mud and warm fine sand: undulating tone, flakes, shell grit, small holes, grain."""
    p = g.pos()
    x, y, _ = g.xyz(p)
    big, mid, fine, grain = g.noise(p, 0.40, 7, 0.62), g.noise(p, 4.5, 7, 0.66), g.noise(p, 36, 5, 0.70), g.noise(p, 230, 3, 0.7)
    tri = g.m("ABSOLUTE", g.m("FRACT", (x * RX + y * RY) / WAVE + g.noise(p, 0.30, 3, 0.45) * 5.0) - 0.5) * 2
    cr = crest * (1 - far) + tri * tri * far
    mud = g.ramp(mid * 0.55 + big * 0.45, (0.34, (0.050, 0.050, 0.044)), (0.50, (0.105, 0.098, 0.080)), (0.66, (0.185, 0.160, 0.118)))
    snd = g.ramp(fine * 0.4 + mid * 0.6, (0.34, (0.265, 0.200, 0.120)), (0.50, (0.390, 0.305, 0.190)), (0.68, (0.55, 0.455, 0.305)))
    c = g.mix(sand, mud, snd)
    c = g.mix(sand * g.step(0.55, 0.05, cr) * 0.60, c, (0.090, 0.074, 0.052))
    film = g.step(0.50, 0.62, g.noise(p, 0.75, 8, 0.66))
    c = g.mix(film * 0.62, c, g.mix(mid, (0.085, 0.052, 0.022), (0.27, 0.155, 0.060)))
    c = g.mix(g.step(0.56, 0.72, fine) * 0.38, c, (0.46, 0.38, 0.265))
    c = g.mix(g.step(0.44, 0.30, fine) * 0.50, c, (0.034, 0.030, 0.024))
    c = g.mix(g.step(0.60, 0.72, grain) * 0.30, c, (0.58, 0.50, 0.38))
    c = g.mix(g.step(0.40, 0.28, grain) * 0.40, c, (0.024, 0.021, 0.017))
    grit = g.step(0.17, 0.08, g.voronoi(p, 44)) * g.step(0.70, 0.74, g.xyz(g.voronoi(p, 44, out=1))[0])
    c = g.mix(grit * 0.8, c, (0.62, 0.54, 0.42))
    hole = g.voronoi(p, 2.6)
    some = g.step(0.62, 0.66, g.xyz(g.voronoi(p, 2.6, out=1))[1])
    c = g.mix(g.step(0.075, 0.040, hole) * some, c, (0.008, 0.007, 0.005))
    ring = g.step(0.040, 0.10, hole) * g.step(0.24, 0.10, hole) * some
    c = g.mix(ring * 0.35, c, (0.40, 0.33, 0.22))
    if layer is not None:
        c = layer(g, c, mid, fine)
    hgt = fine * 0.55 + grain * 0.22 + mid * 0.9 + grit * 0.25 + ring * 0.8 + film * mid * 0.6 + tri * far * sand * 1.4
    return g.bsdf(c, 0.93, g.bump(hgt, 0.8, 0.022), Specular_IOR_Level=0.18)


FLOOR = material("floor", lambda g: silt(g, g.attr("sand"), g.attr("crest"), g.attr("far")))


def floor_disc(key):
    """Fine rings around one standpoint; where another standpoint is nearer the disc dives and ends."""
    c = PTS[key]
    r = np.concatenate([np.geomspace(.12, .9, 40), np.linspace(.9, 6.2, arg("nr", 270))[1:], np.geomspace(6.2, 18, 110)[1:], np.geomspace(18, 260, 60)[1:]])
    nt = arg("nt", 1000)
    R, TH = np.meshgrid(r, np.linspace(0, 2 * np.pi, nt, endpoint=False), indexing="ij")
    X, Y = c[0] + R * np.cos(TH), c[1] + R * np.sin(TH)
    over = R - np.min([np.hypot(X - PTS[k][0], Y - PTS[k][1]) for k in PTS if k != key], 0)
    keep = over < .9
    Z, at = np.zeros_like(X), {k: np.zeros_like(X) for k in ("sand", "crest", "far")}
    z_, a_ = ground(X[keep][None], Y[keep][None])
    Z[keep] = z_[0] - .5 * smooth(.10, .7, over[keep])
    for k in at:
        at[k][keep] = a_[k][0]
    n = len(r)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(nt), indexing="ij")
    k = (j + 1) % nt
    ok = keep[:-1] & keep[1:]
    ok = (ok & np.roll(ok, -1, 1)).ravel()
    quads = np.stack([i * nt + j, (i + 1) * nt + j, (i + 1) * nt + k, i * nt + k], -1).reshape(-1, 4)[ok]
    z0, a0 = ground(np.array([[c[0]]]), np.array([[c[1]]]))
    jj = np.arange(nt)
    verts = np.concatenate([np.stack([X, Y, Z], -1).reshape(-1, 3), [[c[0], c[1], z0[0, 0]]]])
    return mesh_object("floor_" + key, verts, [quads, np.stack([np.full(nt, n * nt), jj, (jj + 1) % nt], -1)], FLOOR, attrs={q: np.append(at[q].ravel(), a0[q][0, 0]) for q in at})


for k in PTS:
    floor_disc(k)
log("floor")

# The cut face of the step: pale storm sand on top, dark mud below, thin older sand layers in it.
LAYERS = ((-.03, .150, 1.0), (.36, .47, .9), (.60, .635, .7), (.79, .90, .85))  # from, to (below the edge), paleness


def face(g):
    zr = g.attr("zr")

    def layer(g, c, mid, fine):
        d = zr + (g.noise(g.vm("MULTIPLY", g.pos(), (1, 1, 4)), 2.6, 5, 0.6) - 0.5) * 0.035
        lam = g.m("ABSOLUTE", g.m("FRACT", d * 34) - 0.5) * 2
        k = 0.0
        for a, b, w in LAYERS:
            k = g.m("MAXIMUM", k, g.step(a - .008, a + .008, d) * g.step(b + .012, b - .012, d) * w)
        dark = g.mix(mid, (0.062, 0.064, 0.058), (0.155, 0.148, 0.120))
        pale = g.mix(lam * 0.5, g.mix(fine, (0.38, 0.285, 0.165), (0.62, 0.50, 0.32)), (0.24, 0.175, 0.105))
        rust = g.step(0.56, 0.70, g.noise(g.vm("MULTIPLY", g.pos(), (1, 1, 3)), 1.9, 6, 0.65))
        cut = g.mix(k, g.mix(g.step(0.72, 0.95, lam) * 0.45, dark, (0.23, 0.195, 0.140)), pale)
        return g.mix(g.attr("cut"), c, g.mix(rust * 0.45, cut, (0.30, 0.135, 0.050)))
    return silt(g, g.attr("sand"), g.attr("crest"), 0.0, layer)


def step_face():
    y = np.linspace(-7.0, 11.8, 1700)
    x = scarp_x(y)
    tx, ty = np.gradient(x), np.gradient(y)
    n = np.stack([ty, -tx], -1) / np.hypot(tx, ty)[:, None]  # toward the low side (+x)
    H = scarp_h(y)
    s1, k, s3 = np.linspace(-.46, 0, 9), np.linspace(0, 1, 60), np.linspace(0, .6, 14)
    m = len(s1) + len(k) + len(s3)
    P, zr, cut = np.zeros((len(y), m, 3)), np.zeros((len(y), m)), np.zeros((len(y), m))
    soft = smooth(.05, .5, H)
    for j in range(m):
        if j < 9:
            off, d, c = np.full(len(y), s1[j]), np.zeros(len(y)), 0.0
        elif j < 9 + len(k):
            q = k[j - 9]
            d = H * q
            hard = sum(w * smooth(a - .012, a + .012, d) * smooth(b + .016, b - .016, d) for a, b, w in LAYERS)
            off = .20 * q ** 1.4 + .05 * hard * soft - .05 * np.sin(q * np.pi) + (.13 * fbm(y * 1.9, d * 5 + 3, 5, .62, seed=52) + .02 * ridged(y * 5, d * 9, 3, seed=54)) * np.sin(q * np.pi) ** .5
            c = 1.0
        else:
            off, d, c = .20 + s3[j - 9 - len(k)], H.copy(), float(np.interp(s3[j - 9 - len(k)], [0, .18, .4], [1, .5, 0]))
        low = j >= 9 + len(k)
        X, Y = x + n[:, 0] * off, y + n[:, 1] * off
        zg, _ = plain_ground(X[None].copy(), Y[None].copy())
        foot = .16 * soft * np.exp(-np.clip(off, 0, None) / .32) * smooth(0, .5, d / np.maximum(H, 1e-3)) + (.05 * fbm(X * 5, Y * 5, 3, .6, seed=53) * soft if low else 0)
        q3 = s3[j - 9 - len(k)] / .6 if low else 0
        P[:, j] = np.stack([X, Y, zg[0] + H - d + foot - (.03 if j == 0 else 0) - .05 * q3 ** 3], -1)
        zr[:, j], cut[:, j] = d, c * smooth(.08, .3, H)
    _, at = plain_ground(P[:, :, 0].copy(), P[:, :, 1].copy())
    B = Batch()
    skin(B, P, zr=zr, cut=cut, sand=at["sand"], crest=at["crest"], far=0)
    B.build("step", material("face", face))


step_face()


def tracks():
    """Two shallow lobes with slanting scratches, as wide as the animal; finer than the floor mesh."""
    B = Batch()
    for t in TRACKS:
        n, m = int(110 * t[4]) + 80, 49
        P, s = track_path(t, n)
        P, s = P[s > -.14 * t[3]], s[s > -.14 * t[3]]
        T = unit(np.gradient(P, axis=0))
        N = np.stack([-T[:, 1], T[:, 0]], -1)
        w = .34 * t[3]
        v = np.linspace(-1.32, 1.32, m)
        X, Y = P[:, :1] + N[:, :1] * v * w, P[:, 1:] + N[:, 1:] * v * w
        z, at = plain_ground(X.copy(), Y.copy())
        a = np.abs(v)[None]
        fade = (smooth(t[4], .70 * t[4], s) * smooth(-.14 * t[3], .1, s))[:, None] * (.75 + .5 * fbm(s[:, None] * 1.6, s[:, None] * 0 + t[0], 3, seed=57))
        rel = -.050 * np.exp(-((a - .46) / .27) ** 2) + .036 * np.exp(-((a - 1.02) / .13) ** 2) - .012 * np.exp(-(a / .10) ** 2)
        scr = np.sin(2 * np.pi * (s[:, None] / .055 + a * 1.9 + .8 * fbm(s[:, None] * 2.4 + 0 * a, s[:, None] * 0 + v[None] * 2 + t[1], 2, seed=58)))
        rel = rel + .012 * scr * np.exp(-((a - .5) / .28) ** 2) + .010 * fbm(X * 16, Y * 16, 3, seed=59)
        Z = z + rel * fade - .06 * smooth(1.2, 1.32, a)
        skin(B, np.stack([X, Y, Z], -1), **{**at, "crest": np.clip(at["crest"] * .4 + .3 + rel * 8, 0, 1), "sand": np.clip(at["sand"] * .6 + .12, 0, 1)})
    B.build("tracks", FLOOR)


tracks()


def burrow_ridges():
    """Worms just under the surface push up thin winding ridges."""
    B, r0, keys = Batch(), np.random.default_rng(77), list(PTS)
    n = 0
    while n < 60:
        c = PTS[keys[n % 4]] + r0.uniform(-6, 6, 2)
        k = 46
        a = r0.uniform(0, 6.28) + np.cumsum(r0.normal(0, .16, k)) + 1.1 * np.sin(np.linspace(0, r0.uniform(2, 7), k))
        P = c + np.stack([np.cumsum(np.cos(a)), np.cumsum(np.sin(a))], -1) * r0.uniform(.03, .07)
        n += 1
        if np.abs(P[:, 0] - scarp_x(P[:, 1])).min() < .7 or min(np.hypot(*(P - q[:2]).T).min() for q in MEGS + [DEAD]) < .6:
            continue
        rad = r0.uniform(.009, .019) * (1 + .22 * np.sin(np.arange(k) * 1.3)) * np.sin(np.linspace(.12, np.pi - .12, k)) ** .4
        v, f, uv = tube(np.column_stack([P, h1(P[:, 0], P[:, 1]) - .002]), rad, 8, squash=np.tile([1, .75], (k, 1)))
        B.add(v, f, uv, sand=.35, crest=.8, far=0)
    B.build("ridges", FLOOR)


burrow_ridges()
log("floor details")

# ─── WHO LIVES HERE ─────────────────────────────────────────────────────────
HERO = (-.95, 5.9, at1(-.95, 5.9) + 2.25)
group("hero", aegirocassis("aeg", 1, 0.6, turn=.26), HERO, D(-7), 4.3, .09, D(20))
other = aegirocassis("aeg2", 2, 2.4, turn=-.30, sag=.02)
group("far1", other, (-24, 16, 8.5), D(158), 3.7, -.06, D(-8))
for i, (x, y, z, yaw, s, p_, r_) in enumerate([(27, 22, 9.0, 215, 3.6, .05, .12), (2, -25, 9.5, -35, 3.4, -.03, -.1)]):
    group(f"far{i + 2}", [o.copy() for o in other], (x, y, z), D(yaw), s, p_, r_)
    for o in bpy.data.objects[f"far{i + 2}"].children:
        bpy.context.scene.collection.objects.link(o)


def old_shell(g):  # a loose shield: dull, half covered with silt
    p = g.coord("Object")
    n = g.noise(p, 5, 8, 0.65)
    c = g.mix(g.step(0.42, 0.58, n), (0.075, 0.040, 0.020), (0.34, 0.190, 0.085))
    c = g.mix(g.attr("keel") * 0.5, c, (0.48, 0.37, 0.23))
    dust = g.step(0.50, 0.64, g.noise(g.pos(), 2.2, 8, 0.68) - 0.03 + (g.xyz(g.geo("Normal"))[2] - 0.8) * 0.4)
    c = g.mix(dust * 0.85, c, g.mix(g.noise(g.pos(), 24, 5, 0.7), (0.10, 0.088, 0.062), (0.32, 0.26, 0.17)))
    return g.bsdf(c, 0.75, g.bump(g.noise(p, 60, 5, 0.7) * 0.5 + dust * 0.5, 0.5, 0.02))


OLD = material("old_shell", old_shell)
B = Batch()
aeg_shield(B, 5)
loose = B.build("loose", [OLD])
(lx, ly, lz), e_ = seat(-6.0, -1.7, D(172), 1.0)
loose.rotation_euler = e_
loose.location = (lx - 1.7 * math.cos(D(172)), ly - 1.7 * math.sin(D(172)), lz + .02)
loose.scale = (3.4, 3.4, 2.7)

variants = collection("megs", [megistaspis(f"meg{i}", i, (-.10, .08, .20, 0.0)[i], (.05, .10, .03, .12)[i]) for i in range(4)])
pos, eul = zip(*[seat(x, y, D(yaw), .28, .008) for x, y, yaw, *_ in MEGS])
scatter("megs", variants, pos, eul, np.array([m[3] for m in MEGS]), np.arange(len(MEGS)) % 4)

# The key evidence: a dead Megistaspis on its back, legs up, half covered by storm silt.
LEG = material("leg", lambda g: g.bsdf(g.mix(g.attr("tone"), (0.33, 0.195, 0.100), (0.105, 0.055, 0.030)), 0.42, g.bump(g.noise(g.coord("Object"), 45, 4), .25, .01), Coat_Weight=.2))


def underside(name):
    """The soft side of Megistaspis, same frame as megistaspis(); below is -z. Three pairs of head legs (spiny), eight of the trunk, smaller ones under the tail."""
    B, r0 = Batch(), np.random.default_rng(12)
    # Skin between the shell edges, with a raised body axis.
    u, v = np.meshgrid(np.linspace(-.44, .47, 90), np.linspace(-1, 1, 61), indexing="ij")
    hw = pch(u, (-.45, -.40, -.30, -.15, 0, .15, .30, .42, .48), (.02, .10, .20, .275, .295, .33, .29, .15, .03))
    ax = .085 * smooth(-.46, -.1, u) + .015
    z = .012 - .040 * np.clip(1 - (v * hw / ax) ** 2, 0, 1) ** .6 + .010 * np.abs(v) - .005 * np.sin(u * 2 * np.pi / .0375) * (u < .16) * np.exp(-(v * hw / (ax * 1.3)) ** 2)
    skin(B, np.stack([u, v * hw, z], -1), tone=.25 + .55 * smooth(.6, 1.6, np.abs(v * hw) / ax))
    # Mouth plate (hypostome): a smooth unforked oval under the front of the head.
    a, r = np.meshgrid(np.linspace(0, 2 * np.pi, 40, endpoint=False), np.linspace(0, 1, 14), indexing="ij")
    skin(B, np.stack([.325 + .095 * r * np.cos(a), .070 * r * np.sin(a) * (1 - .18 * np.cos(a)), -.030 - .035 * (1 - r ** 2) ** .6], -1).transpose(1, 0, 2), True, mat=1)
    # Legs
    xs = [.235, .195, .165] + [.135 - .0375 * i for i in range(8)] + [-.165 - .030 * i for i in range(7)]
    for i, x in enumerate(xs):
        head = i < 3
        k = 1.0 if i < 11 else 1 - .095 * (i - 10)
        for sd in (-1, 1):
            L = (.30 if head else .275) * k * r0.uniform(.92, 1.06)
            sw = (.45 if head else .02 - .03 * (i - 3)) + r0.normal(0, .17)
            fold = r0.uniform(.8, 2.0)
            s = np.linspace(0, 1, 7)
            out = L * (.95 * s - .36 * fold * s ** 2.6)
            up = -.028 - L * (.40 * np.sin(s * np.pi * .72) + .16 * s * r0.uniform(.4, 1.5))
            Q = np.stack([x + math.sin(sw) * out, sd * (.055 * k + math.cos(sw) * out), up], -1)
            R = crom(Q, 60)
            jo = np.abs(np.sin(np.linspace(0, 7 * np.pi, 60)))
            rad = np.interp(np.linspace(0, 1, 60), [0, .5, 1], [.0150, .0100, .0028]) * (1.25 if head else 1) * k ** .5 * (.90 + .12 * jo ** .6)
            t_, f_, uv = tube(R, rad, 9)
            B.add(t_, f_, uv, tone=np.concatenate([np.repeat(.55 * (1 - jo) ** 2, 10), [0, 0]]))
            if head:  # stout triangular spines on the inner joints
                for q in np.linspace(6, 36, 7).astype(int):
                    for w in (-1, 1):
                        d = unit(np.array([.8 * w, sd * .35, -.25]))
                        t_, f_, uv = tube(R[q] + np.outer([0, .5, 1], d) * .040, [.0085, .0055, .0006], 6)
                        B.add(t_, f_, uv, tone=.7)
            if i > 0:  # gill branch: a flat comb lying on the skin beside the leg
                n = 26
                e = np.linspace(.15, 1, n)[:, None]
                base = np.array([x - .004, sd * .075 * k, -.006]) + e * L * .72 * np.array([-.18, sd * .98, -.02])
                kites(B, base, unit(np.tile([-1., sd * .18, -.10], (n, 1)) + r0.normal(0, .05, (n, 3))), np.tile([0., 1, .2], (n, 1)), .052 * k, .0042, tone=.85)
    return B.build(name, [LEG, MEG], link=True)


dead = [megistaspis("dead_shell", 1, .12, .02, link=True), underside("dead_legs")]
dx_, dy_, dyaw, dsize = DEAD
from mathutils import Matrix
(px, py, pz), e_ = seat(dx_, dy_, D(dyaw), .3, .125 * dsize)
flip = Matrix.Translation((px, py, pz)) @ Matrix.Rotation(D(dyaw), 4, "Z") @ Matrix.Rotation(D(13), 4, "Y") @ Matrix.Rotation(D(180 - 9), 4, "X") @ Matrix.Scale(dsize, 4)
for o in dead:
    o.matrix_world = flip


def drape():
    """Storm silt washed over the tail and one flank of the dead animal."""
    B = Batch()
    u, v = np.meshgrid(np.linspace(-1, 1, 120), np.linspace(-1, 1, 100), indexing="ij")
    f = np.array([math.cos(D(dyaw)), math.sin(D(dyaw))])
    s_ = np.array([-f[1], f[0]])
    X, Y = dx_ + f[0] * (u * .55 - .60) + s_[0] * (v * .62), dy_ + f[1] * (u * .55 - .60) + s_[1] * (v * .62)
    r = np.hypot(u, v) * (1 + .20 * fbm(u * 2.2, v * 2.2, 3, seed=71))
    z, at = plain_ground(X.copy(), Y.copy())
    Z = z + .17 * smooth(1.0, .15, r) - .03 * smooth(.85, 1.05, r) + .012 * fbm(X * 5, Y * 5, 4, seed=72) * smooth(1, .6, r)
    skin(B, np.stack([X, Y, Z], -1), sand=np.maximum(at["sand"], .9 * smooth(1.0, .6, r)), crest=.7, far=0)
    B.build("drape", FLOOR)


drape()
log("big animals")

# Meadow of eocrinoids on the bank: clumps, gaps, large and small cups; all lean with the current (+x).
eocs = collection("eocs", [eocrinoid(f"eoc{i}", i, (2.0, 2.6, 1.7, 2.3, 2.9, 2.1, 1.8, 2.5)[i], (20, 18, 22, 20, 17, 21, 19, 20)[i], (2.3, 2.5, 2.1, 2.6, 2.2, 2.4, 2.7, 2.0)[i],
                                     (.22, .34, .28, .40, .18, .30, .36, .25)[i], (1.0, .8, 1.2, .9, 1.1, .8, 1.0, 1.25)[i]) for i in range(8)])
spos = collection("spos", [pellipirania(f"spo{i}", i) for i in range(3)])
E, S = [], []


def far_enough(x, y, r, lists):
    return all(math.hypot(x - q[0], y - q[1]) > (r + q[3]) for l in lists for q in l)


def free(x, y, r=1.7):
    return min(math.hypot(x - p[0], y - p[1]) for p in PTS.values()) > r and min(float(seg_dist(x, y, PTS[p], PTS[q])) for p, q in WALKS) > 1.15 and \
        min(math.hypot(x - m[0], y - m[1]) for m in MEGS + [DEAD]) > .75 and abs(x - float(scarp_x(np.array(y)))) > .7


for x, y, s in ((-1.25, -.55, .36), (-1.45, .95, .42), (-.35, -1.35, .33), (.5, .6, .36), (-.75, 1.75, .30), (-1.0, .15, .24)):
    S.append((RISE[0] + x, RISE[1] + y, s, .30 * s))
clumps = [(RISE[0] + a, RISE[1] + b, sd, n) for a, b, sd, n in ((-.55, -.45, .36, 15), (.15, .35, .42, 14), (-.35, 1.25, .30, 9), (.4, -1.1, .36, 10), (.9, -.2, .5, 10), (-.7, -1.55, .22, 5), (.5, 1.7, .4, 7))]
clumps += [(cx, cy, .5, n) for cx, cy, n in ((3.9, 2.95 + 3.4, 0), (-3.6, 5.9, 7), (4.6, -2.6, 9), (-2.6, -4.3, 8), (12.2, 8.2, 9), (5.6, 13.0, 8), (10.6, 12.4, 8), (-8.2, -4.6, 6), (-13.0, 4.2, 8),
                                                (-4.4, 9.2, 7), (9.5, -2.2, 8), (3.0, -6.5, 8), (15.5, 1.0, 10), (.5, 13.8, 7), (-12.5, -2.5, 6), (16, 12, 8), (-1, -9, 7))]
for j, (cx, cy, sd, n) in enumerate(clumps):
    if j >= 7:
        for _ in range(int(rng.integers(1, 4))):
            x, y, s = cx + rng.normal(0, .8), cy + rng.normal(0, .8), rng.uniform(.26, .46)
            if free(x, y) and far_enough(x, y, .55, (E, S)):
                S.append((x, y, s, .30 * s))
    k = tries = 0
    while k < n and tries < 300:
        tries += 1
        x, y = cx + rng.normal(0, sd), cy + rng.normal(0, sd * .9)
        s = rng.choice([rng.uniform(.145, .20), rng.uniform(.10, .14), rng.uniform(.05, .085)], p=[.45, .33, .22])
        if far_enough(x, y, .36 * s + .02, (E, S)) and free(x, y, 2.0):
            E.append((x, y, s, .36 * s))
            k += 1
E, S = np.array(E), np.array(S)
n = len(E)
scatter("eocs", eocs, np.column_stack([E[:, 0], E[:, 1], h1(E[:, 0], E[:, 1]) - .012]), np.stack([rng.normal(0, .07, n), rng.normal(0, .07, n), rng.normal(.05, .28, n)], -1), E[:, 2], rng.permutation(np.arange(n) % 8))
n = len(S)
scatter("spos", spos, np.column_stack([S[:, 0], S[:, 1], h1(S[:, 0], S[:, 1]) - .012]), np.stack([rng.normal(0, .06, n), rng.normal(0, .06, n), rng.uniform(0, 6, n)], -1), S[:, 2], np.arange(n) % 3)

# Single files of Ampyx: the spines of each touch the one in front.
amps = collection("amps", [ampyx(f"amp{i}", i) for i in range(4)])


def queue(path, n, gap, size, seed):
    r0 = np.random.default_rng(seed)
    Q = crom(path, 400)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(Q, axis=0).T))])
    at = np.cumsum(gap * r0.uniform(.85, 1.2, n))
    x, y = np.interp(at, s, Q[:, 0]), np.interp(at, s, Q[:, 1])
    yaw = np.interp(at, s, np.unwrap(np.arctan2(np.gradient(Q[:, 1]), np.gradient(Q[:, 0])))) + r0.normal(0, .07, n)
    p, e = zip(*[seat(a, b, c, .07, .003) for a, b, c in zip(x, y, yaw)])
    return list(p), list(e), list(size * r0.uniform(.88, 1.1, n))


qp, qe, qs = queue([(8.35, 1.75), (8.70, 2.35), (8.62, 2.95), (8.85, 3.60), (8.75, 4.25)], 17, .150, .092, 3)
for args in (([(3.4, -.9), (2.9, -1.5), (2.2, -1.6), (1.6, -2.0)], 11, .145, .088, 4), ([(6.1, 11.9), (6.7, 12.3), (7.4, 12.2), (8.0, 12.6)], 10, .145, .086, 5)):
    a, b, c = queue(*args)
    qp, qe, qs = qp + a, qe + b, qs + c
scatter("queue", amps, qp, qe, np.array(qs), np.arange(len(qp)) % 4)
log("meadow")

# Floating graptolites: big conical nets and small umbrellas of joined cones. The swarm hangs around d.
nets = collection("nets", [sagenograptus(f"sag{i}", i + 1) for i in range(3)])
P = [(4.7, 10.0, 2.7, 1.25), (6.6, 11.6, 2.9, 1.30), (9.4, 13.4, 3.9, 1.35), (10.9, 12.0, 3.0, 1.15), (4.4, 11.6, 3.5, 1.2), (7.6, 15.6, 4.6, 1.3), (12.6, 9.6, 4.2, 1.25), (3.2, 14.6, 4.6, 1.2), (13.5, 14.0, 5.0, 1.3), (6.9, 18.5, 5.6, 1.3), (11.3, 6.9, 5.2, 1.1),
     (5.4, -4.6, 4.4, 1.2), (-5.0, 13.0, 5.6, 1.2), (-9.8, 9.0, 4.6, 1.2), (-3.4, -6.5, 4.4, 1.2), (14.8, -2.0, 4.8, 1.3), (13.6, 4.6, 4.6, 1.2), (-13.5, -1.0, 5.6, 1.2), (.8, -10, 5.6, 1.3), (-12, 14, 7, 1.3), (17, 9, 7, 1.3), (3.5, 21, 7.5, 1.3), (-8, -9, 6, 1.2)]
n = len(P)
scatter("nets", nets, [(x, y, at1(x, y) + z) for x, y, z, _ in P], np.stack([rng.normal(0, .16, n), rng.normal(-.10, .14, n), rng.uniform(0, 6, n)], -1), np.array([q[3] for q in P]), np.arange(n) % 3)
umbs = collection("umbs", [calyxdendrum(f"cal{i}", i, 4 + i % 3) for i in range(4)])
P = [(7.4, 12.4, 2.5), (9.9, 11.6, 2.0), (5.3, 10.4, 2.6), (8.7, 14.2, 2.9), (11.6, 10.6, 2.6), (6.6, 14.0, 3.5), (10.6, 8.7, 3.3), (4.2, 12.9, 2.7), (12.4, 12.4, 3.4), (5.4, 15.5, 3.8), (8.3, 17.0, 4.0), (10.2, 15.4, 3.4),
     (9.8, 1.2, 2.9), (12.3, 5.6, 3.0), (4.4, -1.8, 3.2), (-3.4, 2.6, 4.6), (-2.6, -3.2, 3.4), (-7.4, 7.2, 3.2), (-9.6, -2.6, 3.4), (1.2, -5.2, 3.6), (4.8, 6.9, 4.6), (-10.8, 6.0, 3.6), (14, 1.5, 3.6)]
n = len(P)
scatter("umbs", umbs, [(x, y, at1(x, y) + z) for x, y, z in P], np.stack([rng.normal(0, .22, n), rng.normal(0, .22, n), rng.uniform(0, 6, n)], -1), rng.uniform(.19, .25, n), np.arange(n) % 4)

# A colony that has sunk: pressed flat on the dark mud in front of d.
flat = sagenograptus("sunk", 7, True)
(fx, fy, fz), e_ = seat(5.9, 9.35, D(20), .3, .018)
flat.matrix_world = Matrix.Translation((fx, fy, fz)) @ Matrix.Rotation(D(25), 4, "Z") @ Matrix.Diagonal((1.15, 1.15, .035, 1)) @ Matrix.Rotation(D(90), 4, "Y")


# ─── SHELLS, GRIT, SNOW ─────────────────────────────────────────────────────
def valve(name, seed, mat):
    """One half of a small ribbed lamp shell, width 1."""
    B = Batch()
    a, r = np.meshgrid(np.linspace(-1.42, 1.42, 49), np.linspace(.02, 1, 14), indexing="ij")
    R = (.50 + .30 * np.cos(a)) * (1 + .03 * np.sin(a * 5 + seed))
    z = .24 * r ** .8 * (1 - r ** 2.2) + .10 * (1 - r) * r + .012 * np.cos(a * 17) * r
    P = np.stack([R * r * np.sin(a) * 1.02, R * r * np.cos(a) - .3, z], -1)
    skin(B, P, t=r)
    skin(B, P * [1, 1, .72] - [0, 0, .012], t=r)
    return B.build(name, [mat], link=False)


SH = material("valve", lambda g: g.bsdf(g.mix(g.step(0.55, 0.85, g.m("FRACT", g.attr("t") * 5.0)) * 0.4,
                                               g.ramp(g.rand(), (0.0, (0.40, 0.27, 0.155)), (0.4, (0.60, 0.48, 0.32)), (0.75, (0.74, 0.65, 0.50)), (1.0, (0.20, 0.135, 0.085))), (0.20, 0.13, 0.08)), 0.55))
valves = collection("valves", [valve(f"valve{i}", i, SH) for i in range(4)])


def spread(center, n, reach, power=.6):
    r, a = .3 + reach * rng.uniform(0, 1, n) ** power, rng.uniform(0, 6.283, n)
    return center[0] + r * np.cos(a), center[1] + r * np.sin(a)


xs_, ys_ = [], []
for c, n, sx, sy in ((RISE, 1500, 1.35, 1.5), (RISE, 600, 2.2, 2.4), ((-2.6, 4.2), 170, .9, .5), ((3.6, 1.0), 200, .9, .5), ((2.2, 5.6), 160, .9, .6), ((-2.4, -2.2), 170, .8, .6), ((7.0, 6.4), 200, .8, .9),
                     ((9.8, 11.2), 220, .9, .6), ((5.2, 8.0), 150, .7, .7), ((-5.4, 5.0), 180, .8, .7), ((-7.7, .2), 160, .7, .6), ((3.6, -4.0), 160, 1, .8)):
    xs_.append(c[0] + rng.normal(0, sx, n)), ys_.append(c[1] + rng.normal(0, sy, n))
for c in PTS.values():
    a, b = spread(c, 260, 8)
    xs_.append(a), ys_.append(b)


def off_tracks(x, y, lim=.36):
    ok = np.abs(x - scarp_x(y)) > .45
    for t in TRACKS:
        P = track_path(t, 40)[0]
        ok &= np.min(np.hypot(x[:, None] - P[None, :, 0], y[:, None] - P[None, :, 1]), 1) > lim * t[3]
    for t in MEGS:
        ok &= np.hypot(x - t[0], y - t[1]) > .62 * t[3]
    return ok & (np.hypot(x - DEAD[0], y - DEAD[1]) > .75) & (np.min([np.hypot(x - p[0], y - p[1]) for p in PTS.values()], 0) > .5)


x, y = np.concatenate(xs_), np.concatenate(ys_)
ok = off_tracks(x, y)
x, y = x[ok], y[ok]
n = len(x)
s = np.clip(rng.lognormal(math.log(.046), .40, n), .02, .11)
scatter("valves", valves, np.stack([x, y, h1(x, y) + .003], -1), np.stack([rng.normal(0, .22, n) + (rng.uniform(0, 1, n) < .22) * np.pi, rng.normal(0, .22, n), rng.uniform(0, 6.3, n)], -1), s, rng.integers(0, 4, n))

CR = material("crumbs", lambda g: g.bsdf(g.ramp(g.rand(), (0.0, (0.085, 0.076, 0.058)), (0.45, (0.17, 0.140, 0.095)), (0.8, (0.33, 0.26, 0.165)), (1.0, (0.50, 0.41, 0.28))), 0.85))
crumbs = rock_variants(5, CR, seed=5, detail=2, angular=0.9, prefix="crumb")
xs_, ys_ = [], []
for c in PTS.values():
    a, b = spread(c, 5200, 8, .7)
    xs_.append(a), ys_.append(b)
nf = 900
yy = rng.uniform(-4.5, 9.0, nf)  # lumps fallen from the step
xs_.append(scarp_x(yy) + .28 + rng.exponential(.32, nf)), ys_.append(yy)
x, y = np.concatenate(xs_), np.concatenate(ys_)
n = len(x)
s = np.clip(rng.lognormal(math.log(.0080), .50, n), .004, .028)
s[-nf:] *= 1.0 + 2.2 * rng.uniform(0, 1, nf) ** 3
foot = np.zeros(n)
foot[-nf:] = .16 * smooth(.05, .5, scarp_h(yy)) * np.exp(-(x[-nf:] - scarp_x(yy)) / .32)
ok = np.abs(x - scarp_x(y) + .06) > .2
scatter("crumbs", crumbs, np.stack([x, y, h1(x, y) + foot + s * .15], -1)[ok], rng.uniform(-3.14, 3.14, (n, 3))[ok], s[ok], rng.integers(0, 5, n)[ok])

EYES = {"a": 1.40, "b": 1.40, "c": 1.35, "d": 1.35}
NODES = {k: (float(p[0]), float(p[1]), round(at1(*p) + EYES[k], 3), 0) for k, p in PTS.items()}
for i, (x, y, z, _) in enumerate(NODES.values()):
    drifting(1500, 16, (.0025, .0065), (0.55, 0.68, 0.58), .60, (x, y, z), 6 + i, 1.2)
cold_light(strength=arg("sun", 5.6))
log(NODES)
render(NODES, "ordovician", exposure=arg("ev", 0.55), look="AgX - Medium High Contrast")
