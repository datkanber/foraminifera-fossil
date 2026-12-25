# Latest Cretaceous: a sunlit shelf sea over pale sandy lime mud (Davutlar Formation, Devrekâni, Türkiye), about 67 million years ago.
# Real size: 1 unit = 1 m. The animal follows a published outline of Mosasaurus hoffmannii (head about 1/7 of the length).
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa

reset()
from sea import *  # noqa
from plants import *  # noqa
from creatures import *  # noqa


# ── SHAPES ── (numpy only) Bodies are distance functions: jaw, trunk, paddles and fluke melt into each other without seams.
def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


class Tab:
    """Smooth curves through a table; the first column is the position."""

    def __init__(self, rows, n=1200):
        Q = crom(rows, n)
        s = np.linspace(Q[0, 0], Q[-1, 0], n)
        self.a, self.d, self.n = s[0], (n - 1) / (s[-1] - s[0]), n
        self.q = [np.interp(s, Q[:, 0], Q[:, j]).astype(np.float32) for j in range(1, Q.shape[1])]

    def __call__(self, s):
        t = np.clip((s - self.a) * self.d, 0, self.n - 1.001)
        i = t.astype(np.int32)
        f = (t - i).astype(np.float32)
        return [c[i] * (1 - f) + c[i + 1] * f for c in self.q]


def sect(y, z, w, h, n):
    """Distance to an ellipse-like outline (half width w, half height h), measured from its centre."""
    y = np.abs(y) + 1e-4
    q = ((y / w) ** n + (np.abs(z) / h) ** n) ** (1 / n)
    r = np.sqrt(y * y + z * z)
    return r - r / q


def egg(p, c, r):
    """Ellipsoid: p and c are (x, y, z), r three radii."""
    d = [(a - b) / e for a, b, e in zip(p, c, r)]
    k = np.sqrt(sum(v * v for v in d)) + 1e-5
    g = np.sqrt(sum((v / e) ** 2 for v, e in zip(d, r))) + 1e-5
    return k * (k - 1) / g


def net(f, axes, c=4, fix=2):
    """Quad mesh of the surface f = 0 on a grid with free spacing; f(x, y, z) is only worked out near the surface."""
    ax = []
    for a in axes:
        a = np.asarray(a, np.float32)
        k = (-(len(a) - 1)) % c
        ax.append(np.concatenate([a, a[-1] + (a[-1] - a[-2]) * np.arange(1, k + 1)]).astype(np.float32))
    n = [len(a) for a in ax]
    P = np.meshgrid(*(a[::c] for a in ax), indexing="ij")
    D = f(*(p.ravel() for p in P)).reshape(P[0].shape)
    st = np.meshgrid(*(np.gradient(a[::c]) for a in ax), indexing="ij")
    near = np.abs(D) < 1.05 * np.sqrt(sum(s * s for s in st))
    cell = np.zeros([m - 1 for m in near.shape], bool)
    for i in (0, 1):
        for j in (0, 1):
            for k in (0, 1):
                cell |= near[i:near.shape[0] - 1 + i, j:near.shape[1] - 1 + j, k:near.shape[2] - 1 + k]
    fine = np.zeros(n, bool)
    fine[:-1, :-1, :-1] = cell.repeat(c, 0).repeat(c, 1).repeat(c, 2)
    fine[1:] |= fine[:-1].copy()
    fine[:, 1:] |= fine[:, :-1].copy()
    fine[:, :, 1:] |= fine[:, :, :-1].copy()
    F = D.astype(np.float32).repeat(c, 0).repeat(c, 1).repeat(c, 2)[:n[0], :n[1], :n[2]].copy()
    I = np.nonzero(fine)
    F[I] = f(ax[0][I[0]], ax[1][I[1]], ax[2][I[2]])
    neg = F < 0
    cnt = np.zeros([m - 1 for m in n], np.uint8)
    corner = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    for i, j, k in corner:
        cnt += neg[i:n[0] - 1 + i, j:n[1] - 1 + j, k:n[2] - 1 + k]
    act = np.flatnonzero((cnt.ravel() > 0) & (cnt.ravel() < 8))
    C = np.unravel_index(act, cnt.shape)
    pos, num = np.zeros((len(act), 3)), np.zeros(len(act))
    for a in range(3):
        for u in (0, 1):
            for v in (0, 1):
                o = [0, 0, 0]
                o[(a + 1) % 3], o[(a + 2) % 3] = u, v
                i0 = [C[q] + o[q] for q in range(3)]
                i1 = list(i0)
                i1[a] = i0[a] + 1
                f0, f1 = F[tuple(i0)], F[tuple(i1)]
                hit = (f0 < 0) != (f1 < 0)
                t = np.where(hit, f0 / np.where(hit, f0 - f1, 1), 0)
                for q in range(3):
                    p0 = ax[q][i0[q]]
                    pos[:, q] += hit * (p0 + (t * (ax[q][i1[q]] - p0) if q == a else 0))
                num += hit
    pos /= num[:, None]
    lut = np.full(cnt.size, -1, np.int32)
    lut[act] = np.arange(len(act))
    lut = lut.reshape(cnt.shape)
    quads = []
    for a in range(3):
        b, d = (a + 1) % 3, (a + 2) % 3
        s0, s1 = [slice(None)] * 3, [slice(None)] * 3
        s0[a], s1[a] = slice(0, -1), slice(1, None)
        E = np.nonzero(neg[tuple(s0)] != neg[tuple(s1)])
        ok = (E[b] > 0) & (E[b] < n[b] - 1) & (E[d] > 0) & (E[d] < n[d] - 1)
        E = [e[ok] for e in E]
        q = []
        for u, v in ((1, 1), (0, 1), (0, 0), (1, 0)):
            i = list(E)
            i[b], i[d] = E[b] - u, E[d] - v
            q.append(lut[tuple(i)])
        q = np.stack(q, -1)
        flip = ~neg[tuple(E)]
        q[flip] = q[flip][:, ::-1]
        quads.append(q)
    quads = np.concatenate(quads)
    for _ in range(fix):  # pull the corners onto the true surface
        p = pos.astype(np.float32)
        e = 0.002
        d = f(p[:, 0], p[:, 1], p[:, 2])
        g = np.stack([(f(*(p[:, q] + e * (q == a) for q in range(3))) - f(*(p[:, q] - e * (q == a) for q in range(3)))) / (2 * e) for a in range(3)], -1)
        stp = d[:, None] * g / np.maximum((g * g).sum(1), 0.2)[:, None]
        L = np.linalg.norm(stp, axis=1, keepdims=True)
        pos = pos - stp * np.minimum(1, 0.012 / (L + 1e-9))
    nrm = g / (np.linalg.norm(g, axis=1, keepdims=True) + 1e-9)
    return pos, quads, nrm


def steps(*parts):
    """Grid positions: (from, to, spacing) ..."""
    out = [np.linspace(a, b, max(2, int(round((b - a) / d)) + 1))[:-1] for a, b, d in parts]
    return np.concatenate(out + [[parts[-1][1]]])


# The mosasaur lies along s (metres behind the snout), y to its left, z up. Columns: top, bottom, half width, level of the widest place, roundness.
LONG = 11.0
TRUNK = Tab([(1.02, .10, -.10, .06, 0, 2), (1.15, .27, -.25, .24, 0, 2), (1.35, .355, -.40, .350, -.03, 2.1), (1.65, .425, -.53, .455, -.06, 2.1), (1.98, .485, -.66, .560, -.09, 2.1),
             (2.64, .572, -.82, .665, -.13, 2.1), (3.30, .597, -.832, .700, -.13, 2.1), (3.96, .555, -.779, .645, -.12, 2.1), (4.62, .495, -.675, .580, -.09, 2.05), (5.28, .440, -.546, .500, -.05, 2.0),
             (5.94, .400, -.410, .415, 0, 1.95), (6.60, .368, -.286, .325, .04, 1.9), (7.59, .338, -.143, .195, .09, 1.8), (8.25, .328, -.075, .128, .125, 1.7), (8.60, .322, -.052, .108, .135, 1.6),
             (8.90, .310, -.090, .096, .115, 1.5), (9.20, .262, -.185, .084, .05, 1.45), (9.50, .165, -.325, .072, -.06, 1.4), (9.80, .030, -.465, .060, -.20, 1.4), (10.1, -.125, -.590, .049, -.35, 1.4),
             (10.4, -.30, -.695, .039, -.50, 1.4), (10.7, -.480, -.775, .029, -.63, 1.4), (10.9, -.615, -.805, .021, -.715, 1.4), (11.0, -.712, -.782, .012, -.747, 1.6)])
# Head, measured from the gum line: distance from the snout, top, half width. Lower jaw: depth, half width.
SKULL = Tab([(0, .012, .010), (.012, .054, .042), (.035, .088, .066), (.07, .117, .084), (.12, .136, .098), (.21, .152, .116), (.35, .173, .139), (.50, .194, .164), (.66, .216, .195), (.80, .236, .224),
             (.93, .256, .252), (1.10, .286, .292), (1.30, .314, .345), (1.50, .332, .390), (1.75, .30, .36)])
CHIN = Tab([(.03, .015, .010), (.045, .045, .042), (.08, .070, .066), (.14, .090, .083), (.30, .118, .110), (.45, .145, .134), (.60, .178, .161), (.80, .236, .200), (1.00, .286, .238), (1.19, .280, .270), (1.36, .23, .28), (1.52, .12, .20)])
PAD = Tab([(-.25, .43, -.43, .115), (0, .45, -.41, .098), (.16, .42, -.37, .080), (.35, .46, -.43, .058), (.55, .46, -.53, .041), (.75, .35, -.57, .028), (.88, .18, -.55, .020), (.96, .00, -.47, .015), (1.0, -.20, -.34, .011)])
UPLOBE = Tab([(-.20, 9.40, 9.98, .040), (-.08, 9.02, 9.87, .050), (.05, 8.62, 9.80, .062), (.18, 8.50, 9.765, .060), (.30, 8.70, 9.755, .052), (.42, 9.02, 9.735, .043), (.54, 9.27, 9.75, .034), (.66, 9.47, 9.80, .026), (.76, 9.64, 9.87, .019), (.82, 9.79, 9.92, .014), (.84, 9.88, 9.93, .011)])
TILT, GAPE, SHUT, RIM = math.radians(3.0), math.radians(arg("gape", 9.0)), 0.045, 0.013


def to_head(s, z):
    a, b = s - 1.4, z - .036
    return 1.4 + a * math.cos(TILT) + b * math.sin(TILT), -a * math.sin(TILT) + b * math.cos(TILT)


def from_head(s, z):
    a = s - 1.4
    return 1.4 + a * math.cos(TILT) - z * math.sin(TILT), .036 + a * math.sin(TILT) + z * math.cos(TILT)


def to_jaw(s, z):  # head frame to lower-jaw frame
    a, b = s - 1.47, z + SHUT
    return 1.47 + a * math.cos(GAPE) + b * math.sin(GAPE), -a * math.sin(GAPE) + b * math.cos(GAPE)


def from_jaw(s, z):
    a = s - 1.47
    return 1.47 + a * math.cos(GAPE) - z * math.sin(GAPE), -SHUT + a * math.sin(GAPE) + z * math.cos(GAPE)


def upper(s, y, z):
    top, w = SKULL(s)
    a = np.minimum(np.abs(y) / w, 1.2)
    side = np.maximum(sect(y, np.maximum(z, 0), w, top, 2.25), -s)
    floor = -.012 + .040 * (1 - a ** 2) * smooth(.04, .25, s) - z
    return side, floor


def lower(s, y, z):
    d, w = CHIN(s)
    a = np.minimum(np.abs(y) / w, 1.2)
    side = np.maximum(sect(y, np.maximum(-z, 0), w, d, 2.2), .03 - s)
    top = z + .034 * (1 - a ** 2) * smooth(.06, .25, s)
    return side, top


def head(s, y, z):
    y = np.abs(y)
    h, u = to_head(s, z)
    a, b = upper(h, y, u)
    f = smax(a, b, .026)
    a = h - .90
    f = smin(f, egg((a, y - .28 * a, u - .10 * a), (0, .200, .178), (.30, .040, .034)), .09)  # brow
    f = smin(f, egg((h, y, u), (1.44, .300, .10), (.36, .062, .15)), .14)  # jaw muscle behind the eye
    f = smax(f, -egg((h, y, u), (.455, .058, .182), (.090, .019, .034)), .015)  # nostril slit
    f = smax(f, .066 - np.sqrt((h - .93) ** 2 + (y - .282) ** 2 + (u - .098) ** 2), .025)  # eye socket
    r = np.sqrt((h - .93) ** 2 + ((u - .098) * 1.18) ** 2)
    f = smin(f, np.sqrt((r - .060) ** 2 + (y - .236) ** 2) - .010, .020)  # eyelid
    j, v = to_jaw(h, u)
    a, b = lower(j, y, v)
    g = smax(a, b, .018)
    g = smin(g, egg((j, y, v), (.66, 0, -.050), (.44, .062, .045)), .02)  # tongue
    f = smin(f, g, .012)
    k = smin(egg((h, y, u), (1.34, .07, -.085), (.33, .255, .225)), egg((h, y, u), (1.42, 0, -.25), (.46, .25, .21)), .10)  # cheek and throat
    k = smax(k, -egg((h, y, u), (.90, 0, -.068), (.29, .9, .064)), .030)  # the mouth slit runs into the cheek
    return smin(f, k, .06)


def fin(p, o, u, fwd, turn, span, chord):
    """Paddle: root o, direction u, leading edge towards fwd, turned about its own axis."""
    u = unit(u)
    v = unit(np.asarray(fwd, float) - np.dot(fwd, u) * u)
    v = rot(u, turn) @ v
    n = np.cross(u, v)
    q = [a - b for a, b in zip(p, o)]
    a, b, h = (sum(q[i] * e[i] for i in range(3)) for e in (u, v, n))
    a = a / span
    le, te, t = PAD(a)
    dl, dt = le * chord - b, b - te * chord
    ch = (le - te) * chord
    d = np.minimum(np.minimum(dl, dt), np.minimum((1 - a) * span, (a + .25) * span))
    t = t * np.sqrt(np.clip(dl / (.32 * ch), 0, 1)) * np.clip(dt / (.70 * ch), 0, 1) ** .7
    return np.sqrt(h * h + np.maximum(RIM - d, 0) ** 2) - np.maximum(t, RIM)


FRONT = dict(o=(2.40, .46, -.50), u=(.62, .62, -.56), fwd=(-1, 0, 0), turn=-.30, span=1.58, chord=.58)
HIND = dict(o=(5.72, .28, -.22), u=(.66, .60, -.46), fwd=(-1, 0, 0), turn=-.22, span=1.24, chord=.47)


def mosasaur(s, y, z):
    y = np.abs(y)
    top, bot, w, c, n = TRUNK(s)
    f = np.maximum(sect(y, z - c, w, np.where(z > c, top - c, c - bot), n), np.maximum(1.02 - s, s - LONG))
    m = s < 2.1
    if m.any():
        f[m] = smin(f[m], head(s[m], y[m], z[m]), .10)
    for k, a, b in ((FRONT, 2.0, 4.2), (HIND, 5.2, 7.4)):
        m = (s > a) & (s < b) & (y > .12) & (z < .2)
        if m.any():
            f[m] = smin(f[m], fin((s[m], y[m], z[m]), **k), .12)
    m = (s > 8.0) & (z > -.3) & (z < 1.0)
    if m.any():
        a, b, zz = s[m], y[m], z[m]
        le, te, t = UPLOBE(zz)
        dl, dt = a - le, te - a
        ch = te - le
        d = np.minimum(np.minimum(dl * .7, dt * .95), np.minimum(.84 - zz, zz + .2))
        t = t * np.sqrt(np.clip(dl / (.35 * ch), 0, 1)) * np.clip(dt / (.65 * ch), 0, 1) ** .8
        f[m] = smin(f[m], np.sqrt(b * b + np.maximum(RIM - d, 0) ** 2) - np.maximum(t, RIM), .06)
    return f


def tooth(h, r, back=.25, sides=18, n=16, flat=.80, tip=.03):
    """A pointed crown on z, curved towards -x, with a cutting edge in front and behind."""
    t = np.linspace(0, 1, n)
    path = np.stack([-back * h * t ** 2, 0 * t, h * t], -1)
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    rad = r * (1 - t ** 1.45) ** .85 + tip * r
    e = 1 + .10 * np.abs(np.cos(a)) ** 9  # the two edges
    ring = path[:, None] + rad[:, None, None] * np.stack([np.cos(a) * e, np.sin(a) * flat, 0 * a], -1)[None]
    i, j = np.meshgrid(np.arange(n - 1), np.arange(sides), indexing="ij")
    k = (j + 1) % sides
    q = np.stack([i * sides + j, i * sides + k, (i + 1) * sides + k, (i + 1) * sides + j], -1).reshape(-1, 4)
    top = np.array([[(n - 1) * sides + j, (n - 1) * sides + (j + 1) % sides, n * sides] for j in range(sides)])
    return np.concatenate([ring.reshape(-1, 3), [path[-1] + [0, 0, tip * r]]]), [q, top], np.append(np.repeat(t, sides), 1.0)


def bite():
    """Teeth of the living animal: base, crown direction, backward direction, height, radius, all in (s, y, z)."""
    out, rng = [], np.random.default_rng(3)
    for i in range(15):
        s = .038 + .0625 * i
        h = float(np.interp(i, [0, 2, 6, 9, 12, 14], [.050, .064, .080, .080, .064, .044]))
        w = SKULL(np.array([s]))[1][0]
        for sd in (-1, 1):
            a = from_head(s, .004)
            out.append(((a[0], sd * (w * .93 - .020), a[1]), (.10, sd * .10, -1), (1, 0, TILT), h, .26 * h))
        if i < 14:
            s, h = .068 + .0625 * i, h * .92
            w = CHIN(np.array([s]))[1][0]
            for sd in (-1, 1):
                a = from_head(*from_jaw(s, -.012))
                out.append(((a[0], sd * (w * .92 - .020), a[1]), (.10, sd * .14, 1), (1, 0, TILT + GAPE), h, .26 * h))
    # Teeth were replaced all the time, so some are still small.
    return [(o, up, b, h * k, r * k ** .6) for (o, up, b, h, r), k in zip(out, np.where(rng.uniform(0, 1, len(out)) < .12, .5, rng.uniform(.84, 1.04, len(out))))]


def set_teeth(B, items, **kw):
    for o, up, back, h, r in items:
        v, f, t = tooth(h, r, .24)
        up = unit(up)
        b = np.asarray(back, float)
        b = unit(b - np.dot(b, up) * up)
        M = np.stack([-b, np.cross(up, -b), up], 1)
        B.add(np.asarray(o) + v @ M.T, f, tone=t, **kw)


def animal_mesh():
    ax = (steps((-.03, .30, .008), (.30, 1.55, .0095), (1.55, 2.0, .015), (2.0, 4.1, .015), (4.1, 5.4, .032), (5.4, 7.1, .015), (7.1, 8.2, .028), (8.2, 11.05, .016)),
          steps((-1.46, -.72, .015), (-.72, -.36, .017), (-.36, -.10, .0095), (-.10, .10, .009), (.10, .36, .0095), (.36, .72, .017), (.72, 1.46, .015)),
          steps((-1.46, -.86, .015), (-.86, -.50, .016), (-.50, .36, .0095), (.36, .62, .016), (.62, .88, .016)))
    return net(mosasaur, ax)

# The upper jaw on the sea floor, measured like the head: h behind the snout, y sideways, u upwards from the gum (it lies on its back, so u points into the sand).
BONE = Tab([(0, .010, .008), (.012, .052, .032), (.035, .084, .052), (.07, .108, .068), (.12, .126, .082), (.21, .138, .102), (.35, .156, .126), (.50, .174, .150), (.66, .194, .174), (.80, .206, .196), (1.0, .215, .225)])
ROW = [(.040 + .0625 * i, sd) for sd in (-1, 1) for i in range(14)]


def gum(h):
    return BONE(np.asarray(h, np.float32))[1] - .043


def muzzle(h, y, u):
    a = np.abs(y)
    T, W = BONE(h)
    f = np.maximum(sect(a, np.maximum(u, 0), W, T, 2.2), -h)
    f = smax(f, -u - .004 * np.sin(h * 40) - .003, .016)
    wide = np.maximum(W - .078, .004)
    f = smax(f, -np.maximum(np.maximum(a - wide, u - .044), .10 - h), .018)  # palate between the tooth rows
    f = smin(f, np.maximum(np.sqrt((a - .016) ** 2 + (u - .030) ** 2) - .010, np.abs(h - .46) - .33), .012)  # the paired vomers
    k = np.clip(np.round((h - .040) / .0625), 0, 13)
    d = h - (.040 + .0625 * k)
    g = a - (W - .043)
    big = np.interp(k, [0, 2, 6, 10, 13], [.80, .95, 1.06, 1.0, .82]).astype(np.float32)
    f = smin(f, egg((d, g, u), (0, 0, .004), (.0285 * big, .0265 * big, .027 * big)), .009)  # swollen tooth bases
    f = smax(f, -egg((d - .030, g + .016, u), (0, 0, -.004), (.011, .013, .020)), .007)  # pits where new teeth grew
    e = h - (.047 + .070 * np.round((h - .047) / .070))
    f = smax(f, -egg((e, a - W, u), (0, .0, .050 + .02 * 0), (.009, .016, .005)), .006)  # nerve openings above the gum
    end = .885 + .065 * np.tanh(y * 25) + .026 * np.sin(u * 44 + 1 + y * 9) + .014 * np.sin(y * 62 + u * 25) + .004 * np.sin(y * 190 + u * 150)
    return smax(f, h - end, .006)


def muzzle_mesh():
    return net(muzzle, (steps((-.01, 1.0, .0036)), steps((-.25, .25, .0036)), steps((-.030, .225, .0036))))


def fang(h, r, n=34, sides=44, back=.30, root=0.0):
    """Tooth crown on z, tip curved to -x: two cutting edges, flat facets on the outer side (+y), round inside; optional swollen root below."""
    t = np.linspace(0, 1, n)
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    path = np.stack([-back * h * t ** 1.9, 0 * t, h * t], -1)
    rad = r * (1 - t ** 1.7) ** .80 * (1 - .10 * t) + .035 * r * (1 - t)
    rad[-1] = .02 * r
    out = np.sin(a) > 0
    fl = np.cos(np.mod(a, np.pi / 3.0) - np.pi / 6.0)  # three flat faces
    sec = np.where(out, .80 * np.cos(np.pi / 6.0) / fl, .92)
    sec = sec * (1 + .16 * np.exp(-(np.minimum(np.abs(np.mod(a + np.pi / 2, np.pi) - np.pi / 2), 9) / .13) ** 2))
    ring = np.stack([np.cos(a) * sec, np.sin(a) * sec * np.where(out, .86, .92), 0 * a], -1)
    P = path[:, None] + rad[:, None, None] * ring[None]
    tone = np.repeat(t, sides)
    if root:
        q = np.linspace(-1, -.03, 26)
        R = r * (1.0 + .46 * np.sin(np.pi * np.clip(-q * .92 + .03, 0, 1)) ** .8 - .30 * smooth(-.75, -1, q))
        c = np.stack([.10 * root * q ** 2, 0 * q, root * q], -1)
        P = np.concatenate([c[:, None] + R[:, None, None] * np.stack([np.cos(a), np.sin(a) * .88, 0 * a], -1)[None], P])
        tone = np.concatenate([np.repeat(q, sides), tone])
    m = len(P)
    i, j = np.meshgrid(np.arange(m - 1), np.arange(sides), indexing="ij")
    k = (j + 1) % sides
    f = np.stack([i * sides + j, i * sides + k, (i + 1) * sides + k, (i + 1) * sides + j], -1).reshape(-1, 4)
    v = np.concatenate([P.reshape(-1, 3), [P[-1].mean(0)], [P[0].mean(0)]])
    j = np.arange(sides)
    cap = [np.stack([(m - 1) * sides + j, (m - 1) * sides + (j + 1) % sides, np.full(sides, m * sides)], -1), np.stack([(j + 1) % sides, j, np.full(sides, m * sides + 1)], -1)]
    return v, [f, np.concatenate(cap)], np.append(tone, [1.0, tone[0]])


def foram(per, turns, high, deep, gap):
    """Shell of a planktonic foraminifer, about 1 unit wide: chambers added along a spiral, each edged by two thin keels. z: spiral side."""
    n = int(per * turns)
    i = np.arange(n)
    grow = .56 ** ((n - 1 - i) / per)  # one turn earlier the chambers were half as large
    a = i * 2 * np.pi / per
    c = np.stack([.225 * grow * np.cos(a), .225 * grow * np.sin(a), high * (1 - grow)], -1)

    def f(x, y, z):
        out = np.full(x.shape, 9.0, np.float32)
        for (cx, cy, cz), r, t in zip(c, .29 * grow, a):
            dx, dy, dz = x - cx, y - cy, z - cz
            p, q = dx * math.cos(t) + dy * math.sin(t), -dx * math.sin(t) + dy * math.cos(t)
            q = q + p * .30 + p * p * .16 / r  # chambers lean back like petals
            m = np.sqrt((p / (r * .92)) ** 2 + (q / (r * 1.02)) ** 2)
            low = -r * deep * np.sqrt(np.clip(1 - (m * .97) ** 2, 0, 1)) ** 1.3
            top = r * (.10 + .10 * smooth(.55, .95, m))  # raised rim on the flat side
            side = (m - 1) * r * .85
            body = np.maximum(np.maximum(dz - top, low - dz), side + .05 * r)
            for k in (0, 1):  # keels
                body = np.minimum(body, np.maximum(np.maximum(side - .03 * r, .60 * r * (0.6 - m)), np.abs(dz - top + r * (.05 + k * gap)) - .035 * r))
            out = smin(out, body, .03 * r)
        return smax(out, .085 - np.sqrt(x * x + y * y + ((z + deep * .26) / 1.4) ** 2), .03)  # navel on the lower side

    return net(f, (steps((-.60, .60, .018)), steps((-.60, .60, .018)), steps((-.42, high + .12, .012))), fix=1)


# ── END SHAPES ──


rng = np.random.default_rng(8)
D = math.radians
NODE_XY = {"a": (0.0, 0.0), "b": (6.5, 14.5), "c": (3.7, 4.3), "d": (-2.6, 18.0)}
FINE = {"a": 6.4, "b": 4.8, "c": 4.1, "d": 4.8}  # how far the finely modelled floor reaches
HOVER = {"a": 1.5, "b": 1.2, "c": 1.5, "d": 1.5}
DEEP = 17.0  # surface of the sea above the floor
SUN = (128, 57)

# ── Water: beams of light fan out from the sun, so they are painted into the haze as a pattern around the sun's direction. ──
water_haze(OPEN_BLUE, visibility=arg("vis", 25.0), sun=SUN, glow=(0.30, 0.66, 0.74), strength=1.0)
PALETTE = ((0.012, 0.055, 0.088), (0.022, 0.125, 0.215), (0.040, 0.215, 0.345), (0.095, 0.400, 0.560), (0.26, 0.68, 0.80))
SD = np.array(sun_dir(*SUN))
E1 = unit(np.cross(SD, [0, 0, 1.0]))
E2 = np.cross(SD, E1)


def water(g, view):
    base = g.ramp(g.xyz(view)[2] * 0.5 + 0.5, *zip((0.0, 0.44, 0.56, 0.80, 1.0), PALETTE))
    a, b = g.vm("DOT_PRODUCT", view, tuple(E1)), g.vm("DOT_PRODUCT", view, tuple(E2))
    q = g.vm("NORMALIZE", g.vec(a, b, 0))
    c = g.vm("DOT_PRODUCT", view, tuple(SD))
    ray = g.noise(q, 5.5, 3, 0.55) * 0.7 + g.noise(g.vm("ADD", q, (4, 1, 2)), 17, 2, 0.5) * 0.3
    near = g.step(-0.75, 0.55, c) * g.step(0.999, 0.90, c)
    return g.vm("SCALE", base, scale=1 + (g.step(0.42, 0.66, ray) - 0.36) * near * arg("beams", 0.55))


HAZE["color"] = water


# ── Sea floor ──
def bearing(node, yaw, dist):
    """World position (x, y) seen from a standpoint."""
    return NODE_XY[node][0] + dist * math.sin(D(yaw)), NODE_XY[node][1] + dist * math.cos(D(yaw))


LOOK = -141.0  # first look at b, back towards the living animal
JAW = dict(tip=bearing("b", LOOK + 12, 2.05), yaw=D(90 - (LOOK + 90) - 14), sink=.092, tilt=D(4.2), roll=D(-5))
JX, JY = np.array([math.cos(JAW["yaw"]), math.sin(JAW["yaw"])]), np.array([-math.sin(JAW["yaw"]), math.cos(JAW["yaw"])])


def to_jawframe(x, y):
    dx, dy = x - JAW["tip"][0], y - JAW["tip"][1]
    return -(dx * JX[0] + dy * JX[1]), dx * JY[0] + dy * JY[1]


def nearest(x, y):
    return np.min([np.hypot(x - u, y - v) for u, v in NODE_XY.values()], 0)


# ── A step in the sea floor beside standpoint d, where a current has cut into older, firmer layers. ──
def edge(y):
    return -6.0 + .42 * np.sin(y * .55 + .6) + .20 * np.sin(y * 1.31) - .035 * (y - 18) ** 2 * (np.abs(y - 18) > 0) * .6


def step_height(y):
    return (1.80 + .16 * np.sin(y * .7 + 1)) * smooth(10.5, 15.0, y) * smooth(29, 23.5, y)


r5 = np.random.default_rng(44)
MOUNDS = [(NODE_XY[k][0] + d * math.sin(t), NODE_XY[k][1] + d * math.cos(t), q) for k in "abcd" for d, t, q in zip(r5.uniform(1.9, 5.5, 9), r5.uniform(0, 6.28, 9), r5.uniform(.10, .20, 9))]


def broad(x, y):
    """Slow relief: a bank behind the visitor, a slope into deep blue ahead, long sand waves; and where ripples run."""
    r = np.hypot(x, y)
    rn = nearest(x, y)
    t = -0.30 * x + 0.95 * y
    z = -0.030 * np.clip(t, 0, 24) - 0.15 * np.clip(t - 24, 0, 200) + 0.050 * np.clip(-t - 3, 0, 60)
    warp = fbm(x / 13, y / 13, 3, seed=51)
    ph = (x * 0.25 + y * 0.97) / 8.5 + warp * 0.9
    f = ph - np.floor(ph)
    z = z + (0.32 * smooth(0, 0.68, f) * smooth(1.0, 0.68, f) - 0.12) * smooth(1.5, 7, rn) * (0.6 + 0.8 * fbm(x / 21 + 5, y / 21, 2, seed=54))
    z = z + 2.3 * fbm(x / 17, y / 17, 3, seed=50) * smooth(4, 19, rn) + 0.050 * fbm(x / 1.7, y / 1.7, 3, 0.55, seed=57)
    back = edge(y) - x  # metres behind the face of the step
    z = z + step_height(y) * smooth(.75, 1.35, back) * smooth(19, 5, back) + .16 * np.exp(-np.clip(-back, 0, 9) / .55) * smooth(12, 15, y) * smooth(27, 24, y) * (back < 1)
    return z, dict(ph=(x * np.sin(0.42) + y * np.cos(0.42)) / 0.175 + 9 * fbm(x / 9, y / 9, 2, seed=58) + 1.5 * fbm(x / 1.6, y / 1.6, 2, seed=59),
                   n1=fbm(x / 1.15, y / 1.15, 2, seed=71), n2=fbm(x / 1.15 + 9, y / 1.15, 2, seed=73),
                   amt=smooth(-0.22, 0.12, fbm(x / 5.5, y / 5.5, 2, seed=62)), knob=smooth(0.02, 0.30, fbm(x / 4.2 + 3, y / 4.2, 3, seed=64)))


def wave(ph, n1, n2):
    """Ripples with narrow crests; where the two slow fields cross zero together, crests fork."""
    return (1 - np.abs(np.sin(np.pi * (ph + np.arctan2(n1, n2) / (2 * np.pi))))) ** 1.25


def close(x, y, z, a):
    """Relief that is only needed near the visitor: ripples, lumps, sand heaped against the bones."""
    near = np.max([smooth(FINE[k] - .2, FINE[k] - 1.9, np.hypot(x - u, y - v)) for k, (u, v) in NODE_XY.items()], 0)
    for u, v, q in MOUNDS:  # little heaps of sand thrown up by burrowing animals
        d = np.hypot(x - u, y - v)
        k = d < 4 * q
        if k.any():
            z[k] += q * (.62 * np.exp(-(d[k] / q) ** 2) - .52 * np.exp(-(d[k] / (.26 * q)) ** 2))
    h, w = to_jawframe(x, y)
    m = (np.abs(h - .45) < 2.6) & (np.abs(w) < 1.8)
    calm = np.zeros_like(z)
    if m.any():
        hh, ww = h[m], w[m]
        W = np.interp(hh, [-.02, .03, .12, .35, .66, .95], [.0, .05, .085, .13, .178, .215])
        out = np.hypot(np.maximum(np.abs(ww) - W, 0), np.maximum(np.maximum(-hh, hh - .93), 0))  # distance from the bone
        lee = smooth(-.10, .20, ww)
        z[m] += (.012 + .038 * lee) * np.exp(-(out / .085) ** 2) + .050 * np.exp(-((ww - .42) / .28) ** 2 - ((hh - .55) / .62) ** 2) - .034 * np.exp(-((out - .16) / .11) ** 2) * (1 - lee)
        calm[m] = np.exp(-(out / .30) ** 2)
    rip = wave(a["ph"], a["n1"], a["n2"]) - .36
    amt = a["amt"] * (1 - .85 * calm)
    m = near > 0
    if m.any():
        xx, yy = x[m], y[m]
        z[m] += near[m] * (.0165 * rip[m] * amt[m] + .012 * fbm(xx / .42, yy / .42, 3, .55, seed=81) * (1.3 - .7 * amt[m]) + .0035 * fbm(xx / .085, yy / .085, 2, .6, seed=84))
    return z, dict(a, amt=amt, far=amt * (1 - near), near=near)


def surface(x, y):
    z, a = broad(x, y)
    return close(x, y, z.copy(), a)


def floor_at(x, y):
    return float(surface(np.array([[x]], float), np.array([[y]], float))[0][0, 0])


def h1(x, y):
    return surface(np.asarray(x, float)[None], np.asarray(y, float)[None])[0][0]


def disc(name, center, r0, r1, nr, nt, mat, rim=None, c=3):
    """Floor around one standpoint: rings that widen outwards. The slow relief is worked out on every third point only."""
    nt = nt // c * c
    r = r0 * (r1 / r0) ** np.linspace(0, 1, nr)
    R, TH = np.meshgrid(r, np.arange(nt) * 2 * np.pi / nt, indexing="ij")
    X, Y = center[0] + R * np.cos(TH), center[1] + R * np.sin(TH)
    ri = np.append(np.arange(0, nr - 1, c), nr - 1)
    z, a = broad(X[ri][:, ::c], Y[ri][:, ::c])
    i = np.clip(np.searchsorted(ri, np.arange(nr), "right") - 1, 0, len(ri) - 2)
    fi = ((np.arange(nr) - ri[i]) / (ri[i + 1] - ri[i]))[:, None]
    j, fj = np.arange(nt) // c, ((np.arange(nt) % c) / c)[None]

    def up(A):
        k = (j + 1) % A.shape[1]
        P = A[i] * (1 - fi) + A[i + 1] * fi
        return P[:, j] * (1 - fj) + P[:, k] * fj
    Z, at = close(X, Y, up(z), {k: up(v) for k, v in a.items()})
    if rim:
        Z = Z + rim(X, Y)
    v = np.concatenate([np.stack([X, Y, Z], -1).reshape(-1, 3), [[center[0], center[1], Z[0].mean()]]])
    q, k = np.arange(nr - 1)[:, None] * nt, np.arange(nt)[None]
    k1 = (k + 1) % nt
    quads = np.stack([q + k, q + nt + k, q + nt + k1, q + k1], -1).reshape(-1, 4)
    kk = np.arange(nt)
    return mesh_object(name, v, [quads, np.stack([np.full(nt, nr * nt), kk, (kk + 1) % nt], -1)], mat, attrs={k: np.append(A.ravel(), A[0].mean()) for k, A in at.items()})


def sand(g):
    p = g.pos()
    ph = g.attr("ph") + g.m("ARCTAN2", g.attr("n1"), g.attr("n2")) / (2 * math.pi)
    rip = (1 - g.m("ABSOLUTE", g.m("SINE", ph * math.pi))) ** 1.25
    amt, far = g.attr("amt"), g.attr("far")
    big, mid, fine = g.noise(p, .30, 4, .62), g.noise(p, 5.0, 5, .68), g.noise(p, 70, 3, .72)
    c = g.ramp(big * .55 + mid * .45, (.30, (.340, .262, .150)), (.5, (.500, .400, .250)), (.72, (.640, .540, .370)))
    c = g.mix((1 - rip) * amt * .42, c, (.270, .215, .140))  # dark fluff rests in the troughs
    c = g.mix(rip * amt * .30, c, (.78, .72, .58))
    c = g.mix(g.step(.56, .74, fine) * .40, c, (.86, .82, .72))
    c = g.mix(g.step(.44, .28, fine) * .50, c, (.165, .130, .090))
    c = g.mix(g.step(.55, .68, g.noise(p, 26, 3, .75)) * .34, c, (.30, .225, .135))
    c = g.mix(g.step(.62, .70, g.noise(g.vm("ADD", p, (9, 4, 2)), 38, 3, .6)) * .5, c, (.86, .80, .66))
    c = g.mix(g.step(.52, .72, g.noise(p, 1.3, 5, .72)) * .42, c, (.255, .230, .140))
    h = rip * far * .0150 + mid * .016 + g.noise(p, 22, 3, .66) * .0045 + fine * .0016
    return g.bsdf(c, .96, g.bump(h, 1.0, 1.0), Specular_IOR_Level=.18)


SAND = material("sand", sand)
def hole(X, Y):
    return -sum(.30 * smooth(FINE[k] - .35, FINE[k] - .9, np.hypot(X - NODE_XY[k][0], Y - NODE_XY[k][1])) for k in "bcd")


disc("floor", (0, 0), .15, 420, arg("nr", 760), arg("nt", 1260), SAND, hole)
for k in "bcd":
    disc("floor " + k, NODE_XY[k], .15, FINE[k], arg("nrb", 430), arg("ntb", 1080), SAND, lambda X, Y: -.10 * smooth(FINE[k] - .3, FINE[k], np.hypot(X - NODE_XY[k][0], Y - NODE_XY[k][1])))
log("floor")


def bank():
    """The cut face: firm beds stand out as broken ledges, soft beds are hollowed; a sheet of sand lies on top."""
    rg = np.random.default_rng(12)
    ny, nv, nc = 1500, 330, 90
    y = np.linspace(10.3, 29.2, ny)
    H, xe = step_height(y), edge(y)
    foot = broad(xe[None] + .5, y[None])[0][0]
    crown = broad(xe[None] - 1.7, y[None])[0][0]
    v = np.linspace(-.16, 1, nv)
    z = foot[:, None] + (crown - foot)[:, None] * v[None]
    lev = z - foot.mean() + .05 * (y - 18)[:, None] + .10 * fbm(y / 3.1, y * 0, 2, seed=33)[:, None] + .050 * fbm(np.repeat(y[:, None], nv, 1) / .75, z / .8, 3, seed=34)
    tops, hard, c = [-1.5], [], -1.5
    while c < 4:
        k = len(hard) % 2
        c += math.exp(rg.normal(math.log(.105), .55)) if k else math.exp(rg.normal(math.log(.10), .5))
        tops.append(c)
        hard.append(k)
    tops, hard = np.array(tops), np.array(hard)
    b = np.clip(np.searchsorted(tops, lev) - 1, 0, len(hard) - 1)
    f = (lev - tops[b]) / (tops[b + 1] - tops[b])
    Y = np.repeat(y[:, None], nv, 1)
    out, gap = np.zeros_like(z), np.zeros_like(z)
    for i in np.unique(b):
        m = b == i
        if hard[i]:
            cuts = np.cumsum(np.exp(rg.normal(.1, .6, 60)).clip(.35, 4)) + 8
            Yc = Y[m] + rg.normal(0, .5) * z[m] + .10 * fbm(Y[m] / .3, z[m] / .1, 2, seed=37 + i)
            q = np.searchsorted(cuts, Yc)
            d = np.minimum(np.abs(Yc - cuts[q - 1]), np.abs(cuts[np.minimum(q, 59)] - Yc))
            push = rg.uniform(-.05, .13, 61)[q]
            rim = np.clip(1 - np.abs(2 * f[m] - 1) ** 5, 0, 1) ** .5
            out[m] = push * smooth(0, .10, d) + .07 * rim - .07 * smooth(.022, 0, d) * (rg.uniform(0, 1, 61)[q] > .35) + rg.uniform(-.05, .08)
            gone = smooth(.10, .30, fbm(Y[m] / 1.1, z[m] / .5, 3, seed=61 + i))  # stretches where the ledge has broken away
            out[m] += -.22 * gone + (.055 * fbm(Y[m] / .16, z[m] / .10, 2, .55, seed=90)) * (1 - gone)
            gap[m] = smooth(.02, .0, d) * .6
        else:
            out[m] = -.13 * np.sin(np.pi * np.clip(f[m], 0, 1)) ** .6 - .03
    # soften across beds a little, so ledges get worn edges
    k = np.array([1, 3, 4, 3, 1]) / 12
    out = np.apply_along_axis(lambda a: np.convolve(np.pad(a, 2, mode="edge"), k, "valid"), 1, out)
    out = np.apply_along_axis(lambda a: np.convolve(np.pad(a, 2, mode="edge"), k, "valid"), 0, out)
    out += .55 * fbm(Y / 2.3, z / 5, 3, seed=39) + .16 * fbm(Y / .8, z / .6, 3, seed=35) + .035 * fbm(Y / .13, z / .10, 3, .6, seed=36) - .22 * (v[None] - .4)
    x = xe[:, None] + out
    t = np.linspace(0, 1, nc + 1)[1:]
    cx = x[:, -1:] - t[None] * 2.3
    cy = np.repeat(y[:, None], nc, 1)
    cz = broad(np.minimum(cx, xe[:, None] - 1.7), cy)[0]
    lip = z[:, -1:] * 1
    cz = lip + (cz - lip) * smooth(0, .7, t)[None] + .04 * np.sin(np.pi * np.clip(t * 3, 0, 1))[None] - .12 * smooth(.75, 1, t)[None]
    X, YY, Z = np.concatenate([x, cx], 1), np.concatenate([Y, cy], 1), np.concatenate([z, cz], 1)
    # both ends run out into the sand
    n = nv + nc
    a, c2 = np.meshgrid(np.arange(ny - 1), np.arange(n - 1), indexing="ij")
    q = np.stack([a * n + c2, (a + 1) * n + c2, (a + 1) * n + c2 + 1, a * n + c2 + 1], -1).reshape(-1, 4)
    ext = lambda A, e: np.concatenate([A, np.full((ny, nc), float(e))], 1).ravel()

    def rock(g):
        p = g.pos()
        hd, cp, wet = g.attr("hard"), g.attr("cap"), g.attr("gap")
        n1, n2, n3 = g.noise(p, 3.0, 7, .65), g.noise(p, 17, 6, .7), g.noise(p, 95, 4, .7)
        firm = g.ramp(n1 * .5 + n2 * .5, (.32, (.30, .215, .115)), (.5, (.52, .41, .25)), (.7, (.70, .60, .42)))
        soft = g.ramp(n1 * .4 + n2 * .6, (.32, (.150, .135, .100)), (.7, (.36, .325, .240)))
        c = g.mix(hd, soft, firm)
        c = g.mix(g.step(.60, .72, g.noise(p, 6.5, 6, .7)) * .45, c, (.12, .125, .070))
        c = g.mix(wet * .7, c, (.06, .05, .035))
        dust = g.step(.45, .85, g.xyz(g.geo("Normal"))[2] + (n2 - .5) * .5)
        dust = g.m("MAXIMUM", dust * .85, cp)
        c = g.mix(dust, c, g.mix(n2, (.50, .42, .29), (.70, .62, .47)))
        nod = g.voronoi(g.vm("ADD", p, g.vm("SCALE", g.vec(n1, n2, n1), scale=.12)), 13)
        return g.bsdf(c, .93, g.bump(n2 * .020 + n3 * .004 - nod * .020 * hd + n1 * .02, 1.0, 1.0), Specular_IOR_Level=.2)
    ROCK = material("beds", rock)
    mesh_object("bank", np.stack([X, YY, Z], -1).reshape(-1, 3), q, ROCK, attrs=dict(hard=ext(hard[b] * 1.0, 0), gap=ext(gap, 0), cap=np.concatenate([np.repeat(smooth(.955, 1, v)[None], ny, 0), np.ones((ny, nc))], 1).ravel()))
    SLAB = material("slab", lambda g: g.bsdf(g.mix(g.step(.4, .9, g.xyz(g.geo("Normal"))[2] + (g.noise(g.pos(), 14, 5, .7) - .5) * .6), g.mix(g.noise(g.pos(), 9, 7, .7), (.27, .19, .10), (.66, .55, .37)), (.60, .52, .37)), .93, g.bump(g.noise(g.pos(), 22, 6, .7), .8, .03), Specular_IOR_Level=.2))
    m = 90
    yy = rg.uniform(13.5, 24.5, m)
    dd = .10 + rg.exponential(.42, m)
    xx = edge(yy) + dd
    keep = np.hypot(xx - NODE_XY["d"][0], yy - NODE_XY["d"][1]) > 1.7
    xx, yy = xx[keep], yy[keep]
    m = len(xx)
    w = np.exp(rg.normal(math.log(.10), .55, m)).clip(.035, .34)
    scatter("slabs", rock_variants(8, SLAB, seed=15, detail=4, angular=1.0, prefix="slab"), np.stack([xx, yy, h1(xx, yy) + w * .10], -1), np.stack([rg.normal(0, .22, m), rg.normal(-.12, .22, m), rg.uniform(0, 6.3, m)], -1),
            w[:, None] * np.stack([rg.uniform(1, 1.6, m), rg.uniform(.8, 1.1, m), rg.uniform(.40, .65, m)], -1), rg.integers(0, 8, m))


bank()
log("bank")

# ── The living Mosasaurus ──
def spine(s0, at, yaw, climb, roll):
    """Swimming pose: yaw, climb and roll (tables over s) of the backbone; the point s0 lies at `at`. Heading 0 = towards +x."""
    s = np.linspace(-0.2, LONG + 0.2, 1500)
    ya, cl, ro = (np.radians(np.interp(s, *zip(*k))) for k in (yaw, climb, roll))
    for q in (ya, cl, ro):  # soften the corners of the tables
        k = np.ones(141) / 141
        q[:] = np.convolve(np.pad(q, 70, mode="edge"), k, "valid")
    T = np.stack([np.cos(ya) * np.cos(cl), np.sin(ya) * np.cos(cl), np.sin(cl)], -1)  # towards the head
    P = -np.cumsum(T, 0) * (s[1] - s[0])
    P = P - np.array([np.interp(s0, s, P[:, k]) for k in range(3)]) + np.asarray(at, float)
    N = unit(np.cross([0, 0, 1.0], T))
    U = np.cross(T, N)
    N, U = N * np.cos(ro)[:, None] + U * np.sin(ro)[:, None], U * np.cos(ro)[:, None] - N * np.sin(ro)[:, None]

    def place(v):
        i = lambda A: np.stack([np.interp(v[:, 0], s, A[:, k]) for k in range(3)], -1)
        return i(P) + v[:, 1:2] * i(N) + v[:, 2:3] * i(U)
    return place


def skin(g):
    s, y, z = g.attr("rs"), g.attr("ry"), g.attr("rz")
    q = g.vec(s, y, z)
    lev = g.attr("lev")
    n1, n2, n3 = g.noise(q, 1.3, 5, .6), g.noise(q, 5.5, 7, .66), g.noise(q, 34, 4, .7)
    e = lev + (n1 - .5) * 1.1 + (n2 - .5) * .55
    side = g.mix(g.step(.40, .62, n2), (.115, .135, .140), (.060, .075, .084))
    c = g.mix(g.step(-.34, .02, e), (.47, .455, .385), side)
    c = g.mix(g.step(.10, .62, e), c, (.028, .036, .044))
    c = g.mix(g.step(.60, .72, g.noise(q, 3.1, 6, .62)) * g.step(-.1, .4, e) * .5, c, (.15, .17, .165))
    c = g.mix(g.step(.52, .75, n3) * .22, c, (.02, .025, .03))
    c = g.mix(g.attr("mouth"), c, g.mix(n2, (.20, .070, .066), (.42, .20, .18)))
    bump = n3 * .35 + g.voronoi(g.vm("MULTIPLY", q, (.75, 1.25, 1.25)), 62) * .5 + n2 * .5
    return g.bsdf(c, .46, g.bump(bump, .45, .012), Specular_IOR_Level=.42)


if arg("animal", 1):
    V3, quads, _ = animal_mesh()
    s, y, z = (V3[:, k].astype(np.float32) for k in range(3))
    top, bot, w, c, n = TRUNK(np.maximum(s, 1.3))
    lev = np.where(z > c, (z - c) / (top - c), (z - c) / (c - bot))
    h, u = to_head(s, z)
    j, v = to_jaw(h, u)
    hd = smooth(1.75, 1.15, s)
    lev = lev * (1 - hd) + hd * np.where((u > -.03) & (h < 1.1) | (u > .02), (u - .045) / .11, -1.0)
    a1, a2 = upper(h, np.abs(y), u)
    b1, b2 = lower(j, np.abs(y), v)
    inside = (h < 1.13) * np.maximum(smooth(.004, .020, -a1) * (np.abs(a2) < .03) * smooth(.25, -.10, _[:, 2]), smooth(.004, .020, -b1) * (v > -.06) * (v < .07))
    # Paddles are dark above and pale below; skin folds around neck and shoulders.
    fold = fbm(s * 7, np.arctan2(z - c, np.abs(y)) * 1.2 + 4, 3, seed=61) * smooth(1.2, 1.6, s) * smooth(2.7, 2.0, s) * .010
    fold = fold + fbm(s * 1.6, np.arctan2(z - c, y) * 1.5, 3, seed=63) * .016 * smooth(1.6, 2.4, s) * smooth(8.6, 7.0, s)
    nn = _
    pad = smooth(.03, .16, np.abs(y) - np.interp(s, [0, 1.5, 2.0, 3.6, 5.5, 7, 11], [9, 9, .50, .60, .36, .24, .24])) * smooth(-.05, -.25, z - c)
    lev = lev * (1 - pad) + pad * (.28 + .75 * nn[:, 2])
    V3 = V3 + nn * fold[:, None]
    POSE = spine(3.6, (arg("mx", -2.3), arg("my", 7.2), arg("mz", 2.80)),
                 yaw=[(0, -16), (1.2, -13), (2.4, -5), (4.5, 5), (6.5, 17), (8.2, 21), (9.4, 10), (11, -6)],
                 climb=[(0, 1), (1.5, 3), (4, 6), (8, 5), (11, 2)], roll=[(0, 3), (3, 8), (11, 5)])
    mosa = mesh_object("mosasaur", POSE(V3), quads, material("skin", skin), attrs=dict(rs=s, ry=y, rz=z, lev=lev, mouth=inside))
    log("places", {k: [round(float(q), 2) for q in POSE(np.array([v], float))[0]] for k, v in dict(body=(5.0, -.50, .1), tail=(9.75, 0, -.30), bite=(.62, -.17, 0), paddle=(3.0, -1.35, -1.25), back=(2.9, -.35, .40), eye=(1.0, -.22, .15)).items()})
    B = Batch()
    set_teeth(B, bite())
    B.v = [POSE(np.concatenate(B.v))]
    IVORY = material("ivory", lambda g: g.bsdf(g.mix(g.step(.0, .55, g.attr("tone")), (.62, .52, .36), (.84, .79, .66)), .28, Coat_Weight=.4, Subsurface_Weight=0.0))
    B.build("teeth", IVORY)
    B = Batch()
    for sd in (-1, 1):
        a = from_head(.93, .098)
        t = np.linspace(-1, 1, 60)
        v, f, uv = tube(np.array([a[0], sd * .212, a[1]]) + np.outer(t * .06, unit([-.12, sd * 1.0, .10])), .06 * np.sqrt(np.clip(1 - t ** 2, .0002, 1)), 40)
        B.add(v, f, uv, tone=np.append(np.repeat(t, 41), [t[0], t[-1]]))
    B.v = [POSE(np.concatenate(B.v))]
    B.build("eyes", material("eye", lambda g: g.bsdf(g.ramp(g.attr("tone"), (.0, (.05, .035, .02)), (.78, (.06, .035, .015)), (.84, (.30, .17, .05)), (.915, (.42, .27, .09)), (.925, (.004, .004, .004)), (1.0, (.002, .002, .002))), .10, Coat_Weight=1.0)))
    log("mosasaur", len(V3), "corners")

# ── The dead one: an upper jaw on its back, a cheekbone and loose teeth ──
def bone(g, dust=True):
    p = g.coord("Object")
    t = g.vec(g.attr("bx") * 15, g.attr("by") * 40, g.attr("bz") * 40)
    grain, blot, fine = g.noise(t, 1.0, 6, .68), g.noise(p, 9, 6, .62), g.noise(p, 130, 4, .7)
    c = g.ramp(blot * .6 + grain * .4, (.32, (.085, .058, .038)), (.48, (.190, .135, .088)), (.62, (.320, .240, .160)), (.78, (.500, .410, .290)))
    c = g.mix(g.step(.50, .36, grain) * .55, c, (.075, .045, .025))
    c = g.mix(g.step(.60, .70, g.noise(p, 21, 5, .7)) * .35, c, (.10, .10, .055))
    if dust:  # fine lime mud settles on everything that faces up
        c = g.mix(g.step(.66, .94, g.xyz(g.geo("Normal"))[2] + (g.noise(p, 15, 6, .7) - .5) * .75) * .85, c, g.mix(fine, (.40, .34, .24), (.66, .59, .46)))
    return g.bsdf(c, .72, g.bump(grain * .0022 + g.noise(p, 45, 5, .7) * .0016 + fine * .0005, 1.0, 1.0), Specular_IOR_Level=.35)


def enamel(g):
    t = g.attr("tone")
    p = g.coord("Object")
    n = g.noise(p, 55, 5, .62)
    c = g.ramp(t + (n - .5) * .22, (.0, (.40, .27, .14)), (.10, (.62, .50, .32)), (.45, (.83, .76, .60)), (1.0, (.93, .90, .82)))
    root = g.mix(n, (.33, .235, .14), (.58, .47, .32))
    c = g.mix(g.step(.012, -.012, t), c, root)
    lines = g.noise(g.vec(g.attr("fa") * 34, t * 1.2, 0), 1.0, 3, .6)
    ro = g.mix(g.step(.01, -.01, t), (.17,) * 3, (.75,) * 3)
    return g.bsdf(c, g.xyz(ro)[0], g.bump(lines * .0006 + n * .0004, 1.0, 1.0), Coat_Weight=.35, Coat_Roughness=.08)


ENAMEL = material("enamel", enamel)
z0 = floor_at(*(np.array(JAW["tip"]) - JX * .45))
RJ = np.stack([np.append(JX, 0), np.append(JY, 0), [0, 0, 1.0]], 1)  # columns: towards the tip, sideways, up


def jaw_place(h, y, u):
    """Bone frame to world: upside down, tip a little higher than the broken end."""
    v = np.stack([-(np.asarray(h, float) - .45), np.asarray(y, float), -np.asarray(u, float)], -1)
    v = v @ rot([1, 0, 0], JAW["roll"]).T @ rot([0, 1, 0], -JAW["tilt"]).T
    return v @ RJ.T + [JAW["tip"][0] - JX[0] * .45, JAW["tip"][1] - JX[1] * .45, z0 + JAW["sink"]]


V3, q, _ = muzzle_mesh()
V3 = V3 + 0.0016 * fbm(V3[:, 0] * 14, V3[:, 1] * 50 + V3[:, 2] * 50, 3, .6, seed=91)[:, None] * _
mesh_object("upper jaw", jaw_place(*V3.T), q, material("bone", bone), attrs=dict(bx=V3[:, 0], by=V3[:, 1], bz=V3[:, 2]))
B = Batch()
r7 = np.random.default_rng(17)
LOST = {(3, 1), (8, 1), (9, 1), (13, 1), (12, -1), (13, -1), (5, -1), (10, -1), (0, -1), (1, 1)}
for i, (h, sd) in enumerate(ROW):
    k = i % 14
    if (k, sd) in LOST:
        continue
    size = float(np.interp(k, [0, 2, 6, 10, 13], [.046, .060, .072, .066, .046])) * r7.uniform(.90, 1.06) * (.45 if (k, sd) == (7, -1) else 1)
    v, f, tone = fang(size, .30 * size if (k, sd) != (7, -1) else .017)
    ang = np.arctan2(v[:, 1], v[:, 0] + .3 * size * np.clip(v[:, 2] / size, 0, 1) ** 1.9)
    v = v @ rot([1, 0, 0], r7.normal(0, .05)).T @ rot([0, 1, 0], r7.normal(0, .05)).T * [1, sd, 1]  # crown on z, tip to -x = backwards
    B.add(jaw_place(h - v[:, 0], sd * gum([h])[0] + v[:, 1], -(.020 + v[:, 2])), [g if sd > 0 else g[:, ::-1] for g in f], tone=tone, fa=ang)


def lay(v, xy, heading, roll, lift, pitch=0.0):
    """Put a small bone on the sand: long axis x."""
    v = v @ rot([1, 0, 0], roll).T @ rot([0, 1, 0], -pitch).T @ rot([0, 0, 1], heading).T
    return v + [xy[0], xy[1], floor_at(*xy) + lift]


LOOSE = [(bearing("b", LOOK - 13, 1.75), D(158), 1.9, .026, .084), (bearing("b", LOOK + 31, 2.45), D(-65), 1.2, .015, .058), (bearing("b", -38, 2.6), D(120), 2.2, .017, .064)]
for xy, hd, ro, lift, size in LOOSE:
    v, f, tone = fang(size, .30 * size, root=size * .98)
    ang = np.arctan2(v[:, 1], v[:, 0])
    B.add(lay(v[:, [2, 0, 1]], xy, hd, ro, lift, .05), f, tone=tone, fa=ang)
B.build("fossil teeth", ENAMEL)
# Cheekbone (jugal): a slim bar that runs under the eye and turns up behind it.
B = Batch()
path = crom([(-.19, .012, 0), (-.12, .0, 0), (-.03, -.006, 0), (.05, .0, 0), (.095, .022, 0), (.118, .062, 0), (.130, .115, 0), (.138, .165, 0)], 60)
rad = np.interp(np.linspace(0, 1, 60), [0, .1, .45, .62, .70, .80, 1], [.010, .015, .017, .023, .026, .021, .010])
v, f, uv = tube(path, rad, 24, squash=np.stack([np.full(60, .62), np.ones(60)], -1))
B.add(lay(v, bearing("b", LOOK + 34, 3.05), D(150), .22, .010, .06), f, uv, bx=v[:, 0], by=v[:, 1], bz=v[:, 2])
B.build("cheekbone", material("bone2", lambda g: bone(g, True)))
log("bones")

# ── Grit, firm nodules and the rain of plankton shells ──
PEB = material("nodule", lambda g: g.bsdf(g.mix(g.noise(g.pos(), 16, 7, .7), g.mix(g.rand(), (.30, .245, .165), (.46, .39, .27)), (.74, .68, .54)), .92, g.bump(g.noise(g.coord("Object"), 5, 7, .7), .7, .10)))
GRIT = material("grit", lambda g: g.bsdf(g.ramp(g.rand(), (.0, (.20, .155, .105)), (.3, (.48, .41, .30)), (.65, (.74, .70, .60)), (1.0, (.90, .88, .82))), .75))


def around(n, reach, seed, spread=.7):
    """Random places near both standpoints, thinning out with distance."""
    r8 = np.random.default_rng(seed)
    k = r8.integers(0, 4, n)
    c = np.array(list(NODE_XY.values()))[k]
    r, a = .3 + reach * r8.uniform(0, 1, n) ** spread, r8.uniform(0, 2 * np.pi, n)
    return c[:, 0] + r * np.cos(a), c[:, 1] + r * np.sin(a), r8


def clear_of_jaw(x, y, d=.05):
    h, w = to_jawframe(x, y)
    return ~((h > -.05 - d) & (h < 1.0) & (np.abs(w) < np.interp(h, [0, .1, .95], [.04, .09, .22]) + d))


x, y, r8 = around(13000, 13, 21, .8)
_, a = broad(x[None], y[None])
keep = (r8.uniform(0, 1, len(x)) < a["knob"][0] ** 1.5 * .55 + .012) & clear_of_jaw(x, y, .08)
x, y = x[keep], y[keep]
size = np.exp(r8.normal(math.log(.018), .55, len(x))).clip(.006, .060)
scatter("nodules", rock_variants(6, PEB, seed=12, detail=3, angular=.12, prefix="nod"), np.stack([x, y, h1(x, y) - size * .12], -1), np.stack([r8.normal(0, .3, len(x)), r8.normal(0, .3, len(x)), r8.uniform(0, 6.3, len(x))], -1),
        size[:, None] * np.stack([r8.uniform(.9, 1.5, len(x)), np.ones(len(x)), r8.uniform(.7, 1.0, len(x))], -1), r8.integers(0, 6, len(x)))
x, y, r8 = around(52000, 7, 22, .75)
keep = clear_of_jaw(x, y, -.02)
x, y = x[keep], y[keep]
n = len(x)
size = np.exp(r8.normal(math.log(.0032), .5, n)).clip(.0012, .011)
scatter("grit", rock_variants(5, GRIT, seed=13, detail=2, angular=.95, prefix="grit"), np.stack([x, y, h1(x, y)], -1), np.stack([r8.normal(0, .5, n), r8.normal(0, .5, n), r8.uniform(0, 6.3, n)], -1),
        size[:, None] * np.array([1.2, 1.0, .5]), r8.integers(0, 5, n))
TEST = material("calcite", lambda g: g.bsdf(g.mix(g.noise(g.coord("Object"), 9, 5, .7), (.66, .62, .52), (.93, .91, .85)), .42, g.bump(g.voronoi(g.coord("Object"), 26), .22, .02), Emission_Color=(.70, .92, .92), Emission_Strength=.10))
shells = []
for i, k in enumerate(((5, 2.6, .10, .95, .34), (6.4, 2.6, .07, .62, .16))):
    v, q, _ = foram(*k)
    shells.append(mesh_object(f"foram{i}", v, q, TEST, link=False))
r8 = np.random.default_rng(31)
P = []
for node, yaw, pitch, num, spread in (("a", 62, 12, 5, 16), ("a", 165, 8, 6, 16), ("a", -115, 10, 4, 14), ("c", 75, 10, 5, 18), ("c", 150, 14, 4, 14), ("b", 40, 8, 7, 18), ("b", -28, 6, 5, 14), ("d", -24, 5, 13, 13), ("d", 25, 10, 9, 14), ("d", 150, 12, 4, 14)):
    x0, y0 = NODE_XY[node]
    for _ in range(num):
        yw, pt, d = D(yaw + r8.normal(0, spread)), D(pitch + r8.normal(0, 9)), r8.uniform(1.6, 4.2)
        P.append((x0 + d * math.sin(yw) * math.cos(pt), y0 + d * math.cos(yw) * math.cos(pt), floor_at(x0, y0) + HOVER[node] + d * math.sin(pt)))
size = r8.uniform(.085, .15, len(P))
turn = r8.uniform(0, 6.3, (len(P), 3))
for yw, pt, d, w, tr in ((-34, 3, 1.75, .15, (2.0, .3, .5)), (-25, 11, 2.0, .15, (-1.3, .2, 2)), (-19, -2, 1.9, .13, (1.55, .1, 1)), (-41, 13, 2.3, .15, (1.2, .5, 4)), (-12, 6, 2.1, .14, (2.3, -.3, 3))):
    P.append((NODE_XY["d"][0] + d * math.sin(D(yw)) * math.cos(D(pt)), NODE_XY["d"][1] + d * math.cos(D(yw)) * math.cos(D(pt)), floor_at(*NODE_XY["d"]) + HOVER["d"] + d * math.sin(D(pt))))
    size, turn = np.append(size, w), np.vstack([turn, tr])
P = np.array(P)
scatter("plankton", collection("plankton", shells), P, turn, size, r8.integers(0, 2, len(P)))
log("bits")

# ── Light ──
sea_light(depth=DEEP, strength=arg("sun", 4.6), color=(0.86, 1.0, 0.90), caustics=arg("caus", 0.55), scale=0.55, softness=0.7)


def surface_world():
    """The sea surface from below: the round bright window of the sky, tilted by waves; around it the water mirrors the deep."""
    w = bpy.data.worlds.new("surface")
    bpy.context.scene.world = w
    w.use_nodes = True
    g = Graph(w.node_tree)
    d = g.coord("Generated")
    x, y, z = g.xyz(d)
    up = g.m("MAXIMUM", z, 0.05)
    k = g.m("DIVIDE", DEEP, up)
    p = g.vec(x * k, y * k, 0)
    w1, w2 = g.noise(p, .16, 3, .5), g.noise(g.vm("ADD", p, (31, 17, 5)), .16, 3, .5)
    r1, r2 = g.noise(p, .75, 4, .62, .5), g.noise(g.vm("ADD", p, (13, 57, 9)), .75, 4, .62, .5)
    tx, ty = (w1 - .5) * .75 + (r1 - .5) * .42, (w2 - .5) * .75 + (r2 - .5) * .42
    c = z + x * tx + y * ty
    win = g.step(.640, .725, c)
    dd = g.vm("NORMALIZE", g.vm("ADD", d, g.vec(tx * .42, ty * .42, 0)))
    s = g.m("MAXIMUM", g.vm("DOT_PRODUCT", dd, tuple(SD)), 0.0)
    sky = g.mix(g.step(.62, 1.0, c), (.52, .95, 1.02), (.95, 1.30, 1.30))
    # waves seen from below: broad swells, small ripples and bright creases
    cell = g.voronoi(g.vm("ADD", p, g.vec((r1 - .5) * 3.2, (r2 - .5) * 3.2, 0)), .42, "DISTANCE_TO_EDGE")
    swell = g.step(.36, .64, w1) * .26 + g.step(.34, .66, r1) * .30 + g.step(.38, .62, g.noise(p, 2.4, 4, .6, .6)) * .14
    sky = g.vm("SCALE", g.mix(swell * 1.3, (.30, .74, .90), sky), scale=.42 + swell * .78 + g.step(.12, .0, cell) * .30)
    sky = g.vm("ADD", sky, g.vm("SCALE", g.vec(1.0, .98, .86), scale=s ** 260 * 26 + s ** 24 * 1.1))
    mirror = g.vm("SCALE", g.ramp(z, (0.0, PALETTE[2]), (.35, (.060, .270, .400)), (.7, (.10, .40, .53))), scale=.72 + r1 * .5)
    col = g.mix(win, mirror, sky)
    far = 1 - g.m("EXPONENT", k * -HAZE["density"] * .62)
    col = g.mix(far, col, water(g, d))
    col = g.mix(g.step(.0, .10, z), water(g, d), col)
    bg = g.node("ShaderNodeBackground")
    g.put(bg.inputs[0], col)
    bg.inputs[1].default_value = arg("amb", 1.0)
    # light that only falls on things needs no waves: a plain gradient is much faster
    plain = g.node("ShaderNodeBackground")
    g.put(plain.inputs[0], g.mix(g.step(.60, .74, z), g.ramp(z * .5 + .5, *zip((0.0, 0.44, 0.56, 0.80, 1.0), PALETTE)), (.66, 1.02, 1.06)))
    plain.inputs[1].default_value = arg("amb", 1.0)
    seen = V(g, g.node("ShaderNodeLightPath").outputs["Is Camera Ray"])
    g.out(g.mix_shader(seen, plain.outputs[0], bg.outputs[0]), "ShaderNodeOutputWorld")


surface_world()
for i, (k, (x, y)) in enumerate(NODE_XY.items()):
    drifting(1500, 13.0, (0.0016, 0.0042), (0.62, 0.86, 0.86), 0.8, (x, y, floor_at(x, y) + 1.4), 6 + i, 1.1)

NODES = {k: (x, y, round(floor_at(x, y) + HOVER[k], 3), 0) for k, (x, y) in NODE_XY.items()}
log(NODES)
if arg("test", 0):  # close-ups of the animal: side, head, front, back, below
    c, h = POSE(np.array([[4.6, 0, 0]]))[0], POSE(np.array([[.8, 0, 0]]))[0]
    NODES.update(s=(c[0], c[1] - 9.5, c[2], 0), h=(h[0] + .3, h[1] - 2.3, h[2] - .1, 0), f=(h[0] + 3.2, h[1] - 1.0, h[2], 0), t=(c[0] - 1, c[1] + 6, c[2] + 5, 0), u=(c[0] + 1, c[1] - 3.0, c[2] - 2.6, 0))
render(NODES, "cretaceous", exposure=arg("ev", 0.15), look="AgX - Medium High Contrast")
