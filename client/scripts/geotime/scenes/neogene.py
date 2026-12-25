# Neogene: a light, seasonally dry woodland near Pasalar (Bursa, Turkiye), Middle Miocene, about 14 million years ago.
# Standpoint a: a glade with a short-necked giraffe relative, three-toed horses and two apes in a tree.
# Standpoint b: a stream gully where a flood has washed bones and teeth into sand and gravel.
# Standpoint c: under the tree of the apes, with fallen fruit. Standpoint d: the bank above the last pool, with a pig relative.
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa

reset()
SUN_AZ, SUN_EL = 235, 47
SD = sun_dir(SUN_AZ, SUN_EL)
HAZE.update(color=(0.66, 0.74, 0.70), density=arg("haze", 0.0030), sun=SD, glow=(1.20, 1.08, 0.78), strength=0.78)
from plants import blades, collection, unit  # noqa
from creatures import crom, group  # noqa

DBG = arg("dbg", "")
rng = np.random.default_rng(14)


# ─── SCULPTING: soft unions of tapered capsules, turned into one skin ───────
class Flesh:
    """Distance field on a grid. Muscles are capsules and ellipsoids that melt into each other; surface nets make the mesh."""

    def __init__(self, lo, hi, vox):
        self.lo, self.vox = np.asarray(lo, float), vox
        self.n = np.ceil((np.asarray(hi, float) - self.lo) / vox).astype(int) + 1
        self.ax = [(self.lo[i] + vox * np.arange(self.n[i])).astype(np.float32) for i in range(3)]
        self.d = np.full(self.n, 1.0, np.float32)
        self.t = np.zeros(self.n, np.float32)

    def box(self, lo, hi, pad):
        a = np.clip(np.floor((np.asarray(lo) - pad - self.lo) / self.vox).astype(int), 0, self.n - 2)
        b = np.clip(np.ceil((np.asarray(hi) + pad - self.lo) / self.vox).astype(int) + 1, a + 2, self.n)
        s = tuple(slice(int(i), int(j)) for i, j in zip(a, b))
        return s, self.ax[0][s[0]][:, None, None], self.ax[1][s[1]][None, :, None], self.ax[2][s[2]][None, None, :]

    def join(self, s, d, k, tone, cut=False):
        a = self.d[s]
        if cut:  # smooth subtraction
            h = np.clip(0.5 - 0.5 * (a + d) / k, 0, 1)
            self.d[s] = a * (1 - h) - d * h + k * h * (1 - h)
            if tone is not None:
                self.t[s] = self.t[s] * (1 - h) + tone * h
            return
        h = np.clip(0.5 + 0.5 * (a - d) / k, 0, 1)
        self.d[s] = a * (1 - h) + d * h - k * h * (1 - h)
        if tone is not None:
            self.t[s] = self.t[s] * (1 - h) + tone * h

    def chain(self, rows, k=0.03, n=None, flat=1.0, side=(0, 1, 0), tone=None, cut=False):
        """rows: (x, y, z, radius) along a limb; flat < 1 squeezes the section along 'side'."""
        rows = np.asarray(rows, float)
        Q = crom(rows, n or (len(rows) - 1) * 4 + 1) if len(rows) > 2 else rows
        Q[:, 3] = np.maximum(Q[:, 3], 0.0005)
        R = Q[:, 3:4]
        s, X, Y, Z = self.box((Q[:, :3] - R).min(0), (Q[:, :3] + R).max(0), k + 2 * self.vox)
        best = None
        for a, b in zip(Q[:-1], Q[1:]):
            e = b[:3] - a[:3]
            L2 = float(e @ e) + 1e-12
            px, py, pz = X - a[0], Y - a[1], Z - a[2]
            t = np.clip((px * e[0] + py * e[1] + pz * e[2]) / L2, 0, 1)
            vx, vy, vz = px - t * e[0], py - t * e[1], pz - t * e[2]
            r = a[3] + (b[3] - a[3]) * t
            v2 = vx * vx + vy * vy + vz * vz
            if flat != 1.0:
                c = vx * side[0] + vy * side[1] + vz * side[2]
                w2 = v2 + c * c * (1 / flat ** 2 - 1)
                g = np.sqrt((v2 + c * c * (1 / flat ** 4 - 1)) / (w2 + 1e-12))
                d = (np.sqrt(w2) - r) / np.maximum(g, 0.2)
            else:
                d = np.sqrt(v2) - r
            best = d if best is None else np.minimum(best, d)
        self.join(s, best.astype(np.float32), k, tone, cut)

    def egg(self, c, r, k=0.03, turn=None, tone=None, cut=False):
        """An ellipsoid with half axes r, optionally turned by a 3x3 matrix."""
        c, r = np.asarray(c, float), np.asarray(r, float)
        s, X, Y, Z = self.box(c - r.max(), c + r.max(), k + 2 * self.vox)
        p = [X - c[0], Y - c[1], Z - c[2]]
        if turn is not None:
            p = [p[0] * turn[0, i] + p[1] * turn[1, i] + p[2] * turn[2, i] for i in range(3)]
        f2 = (p[0] / r[0]) ** 2 + (p[1] / r[1]) ** 2 + (p[2] / r[2]) ** 2
        g2 = (p[0] / r[0] ** 2) ** 2 + (p[1] / r[1] ** 2) ** 2 + (p[2] / r[2] ** 2) ** 2
        f = np.sqrt(f2 + 1e-9)
        self.join(s, ((f - 1) * f / np.sqrt(g2 + 1e-9)).astype(np.float32), k, tone, cut)

    def trunk(self, rows, k=0.04, n=70, tone=None):
        """rows: (x, y, z, half width, half height up, half height down), x falling or rising."""
        Q = crom(rows, n)
        Q = Q[np.argsort(Q[:, 0])]
        lo = [Q[:, 0].min(), (Q[:, 1] - Q[:, 3]).min(), (Q[:, 2] - Q[:, 5]).min()]
        hi = [Q[:, 0].max(), (Q[:, 1] + Q[:, 3]).max(), (Q[:, 2] + Q[:, 4]).max()]
        s, X, Y, Z = self.box(lo, hi, k + 2 * self.vox)
        y, z, w, u, b = [np.interp(X[:, 0, 0], Q[:, 0], np.maximum(Q[:, i], 0.004) if i > 2 else Q[:, i])[:, None, None] for i in range(1, 6)]
        dy, dz = Y - y, Z - z
        h = np.where(dz > 0, u, b)
        f = np.sqrt((dy / w) ** 2 + (dz / h) ** 2 + 1e-9)
        g = np.sqrt((dy / w ** 2) ** 2 + (dz / h ** 2) ** 2 + 1e-9) / f
        d = (f - 1) / g
        out = np.maximum(np.maximum(lo[0] - X, X - hi[0]), 0)
        self.join(s, np.where(out > 0, np.sqrt(np.maximum(d, 0) ** 2 + out ** 2), d).astype(np.float32), k, tone)

    def mesh(self, name, mat, relax=1, link=True, attrs=None):
        d = self.d
        I = d < 0
        nx, ny, nz = d.shape
        c = np.zeros((nx - 1, ny - 1, nz - 1), np.uint8)
        K = [(a, b, e) for a in (0, 1) for b in (0, 1) for e in (0, 1)]
        for a, b, e in K:
            c += I[a:nx - 1 + a, b:ny - 1 + b, e:nz - 1 + e]
        act = (c > 0) & (c < 8)
        idx = np.argwhere(act)
        ids = np.full(act.shape, -1, np.int32)
        ids[act] = np.arange(len(idx))
        cv = np.stack([d[idx[:, 0] + a, idx[:, 1] + b, idx[:, 2] + e] for a, b, e in K], 1)
        P, W = np.zeros((len(idx), 3)), np.zeros(len(idx))
        for i in range(8):
            for j in range(i + 1, 8):
                ci, cj = np.array(K[i], float), np.array(K[j], float)
                if np.abs(ci - cj).sum() == 1:
                    m = (cv[:, i] < 0) != (cv[:, j] < 0)
                    t = np.where(m, cv[:, i] / np.where(m, cv[:, i] - cv[:, j], 1), 0)
                    P += m[:, None] * (ci + t[:, None] * (cj - ci))
                    W += m
        V3 = self.lo + self.vox * (idx + P / W[:, None])
        F = []
        for ax in range(3):
            A, D = np.moveaxis(I, ax, 0), np.moveaxis(ids, ax, 0)
            ch = A[:-1] != A[1:]
            ch[:, 0, :] = ch[:, -1, :] = False
            ch[:, :, 0] = ch[:, :, -1] = False
            i, j, k = np.argwhere(ch).T
            q = np.stack([D[i, j - 1, k - 1], D[i, j, k - 1], D[i, j, k], D[i, j - 1, k]], 1)
            ins = A[:-1][ch]
            F.append(np.where((ins if ax != 1 else ~ins)[:, None], q, q[:, ::-1]))
        F = np.concatenate(F)
        F = F[(F >= 0).all(1)]
        for _ in range(relax):
            S, N = np.zeros_like(V3), np.zeros(len(V3))
            for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)):
                for u, w in ((F[:, a], F[:, b]), (F[:, b], F[:, a])):
                    N += np.bincount(u, minlength=len(V3))
                    for q in range(3):
                        S[:, q] += np.bincount(u, V3[w, q], len(V3))
            V3 = V3 * 0.5 + 0.5 * S / np.maximum(N, 1)[:, None]
        at = {"tone": self.t[idx[:, 0], idx[:, 1], idx[:, 2]]}
        at.update({k: f(V3) for k, f in (attrs or {}).items()})
        return mesh_object(name, V3, F, mat, attrs=at, link=link)


# ─── BROADLEAF TREES: branches grow towards free light in the crown ─────────
def grow(rng, goal, seeds, par, step, kill, reach, jitter=0.12, limit=16000, block=None):
    """Space colonisation: every point of the crown pulls the nearest branch tip until it is reached."""
    pos, parent, kids = np.zeros((limit, 3)), np.full(limit, -1), np.zeros(limit, int)
    n = len(seeds)
    pos[:n], parent[:n] = seeds, par
    np.add.at(kids, parent[1:n], 1)
    if block is not None:
        kids[block] += 9
    nd, ni, alive = np.full(len(goal), 1e9), np.zeros(len(goal), int), np.ones(len(goal), bool)

    def near(a0, a1):
        a = np.flatnonzero(alive)
        if not len(a):
            return
        D = ((goal[a, None] - pos[None, a0:a1]) ** 2).sum(-1)
        j = D.argmin(1)
        dist = np.sqrt(D[np.arange(len(a)), j])
        m = dist < nd[a]
        nd[a[m]], ni[a[m]] = dist[m], j[m] + a0

    near(0, n)
    for _ in range(160):
        a = np.flatnonzero(alive & (nd < reach))
        a = a[kids[ni[a]] < 3]
        if not len(a):
            break
        v = unit(goal[a] - pos[ni[a]])
        acc = np.stack([np.bincount(ni[a], v[:, k], n) for k in range(3)], -1)
        g = np.unique(ni[a])
        m = len(g)
        if n + m > limit:
            break
        back = pos[g] - pos[np.maximum(parent[g], 0)]
        dr = unit(unit(acc[g]) + unit(back) * 0.35 + rng.normal(0, jitter, (m, 3)))
        pos[n:n + m], parent[n:n + m] = pos[g] + dr * step, g
        np.add.at(kids, g, 1)
        near(n, n + m)
        n += m
        alive &= nd > kill
    if block is not None:
        kids[block] -= 9
    return pos[:n], parent[:n], kids[:n]


def sticks(B, p, q, r0, r1, sides=4, mat=0, tone=0.0):
    """Many thin tapered prisms at once."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    d = unit(q - p)
    ref = np.where(np.abs(d[:, 2:3]) < 0.9, np.array([[0, 0, 1.0]]), np.array([[1.0, 0, 0]]))
    u = unit(np.cross(d, ref))
    w = np.cross(d, u)
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    ring = np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * w[:, None]
    r0, r1 = (np.broadcast_to(np.asarray(r, float), (len(p),))[:, None, None] for r in (r0, r1))
    v = np.stack([p[:, None] + ring * r0, q[:, None] + ring * r1], 1).reshape(-1, 3)
    j = np.arange(sides)
    f = np.stack([j, (j + 1) % sides, (j + 1) % sides + sides, j + sides], -1)
    B.add(v, (np.arange(len(p))[:, None, None] * 2 * sides + f[None]).reshape(-1, 4), mat=mat, tone=tone)


def leaves(B, base, d, up, length, width, fold=0.16, droop=0.10, mat=1, tone=0.0):
    """Six-cornered leaves, folded along the midrib; one row per leaf."""
    n = len(base)
    L = np.broadcast_to(np.asarray(length, float), (n,))[:, None]
    W = np.broadcast_to(np.asarray(width, float), (n,))[:, None]
    d = unit(d)
    s = unit(np.cross(d, up))
    nrm = np.cross(s, d)
    tip = base + d * L - nrm * L * droop
    v = np.stack([base, base + d * L * 0.30 + s * W * 0.50 + nrm * W * fold, base + d * L * 0.70 + s * W * 0.36 + nrm * W * fold * 0.4, tip,
                  base + d * L * 0.70 - s * W * 0.36 + nrm * W * fold * 0.4, base + d * L * 0.30 - s * W * 0.50 + nrm * W * fold], 1).reshape(-1, 3)
    k = np.arange(n)[:, None] * 6
    f = np.concatenate([k + [0, 1, 2, 3], k + [0, 3, 4, 5]])
    B.add(v, f, mat=mat, tone=np.repeat(np.broadcast_to(np.asarray(tone, float), (n,)), 6))


def shoots(B, rng, base, d, L, n=10, leaf=0.085, wide=0.045, tone=0.0, flat=0.5, twig=0.0022):
    """Leafy twigs: leaves alternate left and right and turn their faces to the sky."""
    m = len(base)
    L = np.broadcast_to(np.asarray(L, float), (m,))
    d = unit(d)
    lat = np.cross(d, unit(np.array([0, 0, 1.0]) + rng.normal(0, 0.35, (m, 3))))
    lat = unit(lat + 1e-4)
    t = (np.arange(n) + rng.uniform(0.2, 0.9, (m, n))) / n
    sag = np.array([0, 0, -1.0]) * (0.22 * L)[:, None, None] * (t ** 2)[..., None]
    P = base[:, None] + d[:, None] * (L[:, None] * t)[..., None] + sag
    sg = np.where(np.arange(n) % 2, 1.0, -1.0)[None, :, None]
    ld = unit(d[:, None] * (0.35 + 0.8 * t[..., None] ** 3) + lat[:, None] * sg * 0.9 + rng.normal(0, 0.26, (m, n, 3)) + [0, 0, -0.10])
    up = unit(np.array([0, 0, 1.0]) + rng.normal(0, 0.55 - 0.25 * flat, (m, n, 3)))
    size = rng.uniform(0.68, 1.15, (m, n)) * (1 - 0.25 * np.abs(t - 0.5))
    tn = np.broadcast_to(np.asarray(tone, float), (m,))[:, None] + rng.normal(0, 0.16, (m, n))
    leaves(B, P.reshape(-1, 3), ld.reshape(-1, 3), up.reshape(-1, 3), (size * leaf).ravel(), (size * wide).ravel(), tone=tn.ravel())
    if twig:
        sticks(B, base, P[:, n // 2], twig * 1.6, twig * 1.2, 3)
        sticks(B, P[:, n // 2], P[:, -1], twig * 1.2, twig * 0.6, 3)


def tree(name, seed, mats, r0=0.27, bole=2.8, crown=(0, 0, 7.4, 4.6, 4.6, 3.6), clumps=16, size=(1.0, 1.7), points=2300, dens=2.2, leaf=0.092, wide=0.05,
         n=10, step=0.21, kill=0.36, lean=0.5, tone=0.0, seeds=None, avoid=None, block=None, roots=5, keep=1.0, L=0.34):
    """A broadleaf tree. The crown is a heap of foliage clumps with sky between them."""
    rng = np.random.default_rng(seed)
    cx, cy, cz, rx, ry, rz = crown
    C = np.array([cx, cy, cz])
    u = unit(rng.normal(size=(clumps * 6, 3)))
    cc = C + u * rng.uniform(0.25, 1.0, len(u))[:, None] ** 0.45 * [rx, ry, rz] * 0.80
    cc = cc[cc[:, 2] > cz - rz * 0.72]
    pick = [cc[0]]
    for q in cc[1:]:  # keep the clumps apart
        if len(pick) < clumps and min(np.linalg.norm((q - p) / [1, 1, 0.8]) for p in pick) > size[0] * 1.05:
            pick.append(q)
    pick = np.array(pick)
    s = rng.uniform(size[0], size[1], len(pick))
    w = s ** 2 / (s ** 2).sum()
    k = rng.choice(len(pick), points, p=w)
    goal = pick[k] + unit(rng.normal(size=(points, 3))) * (s[k] * rng.uniform(0, 1, points) ** 0.42)[:, None] * [1, 1, 0.62]
    if avoid is not None:
        for q in avoid:
            goal = goal[np.linalg.norm(goal - q[:3], axis=1) > q[3]]
    if seeds is None:
        z = np.arange(-0.4, bole, 0.24)
        a = rng.uniform(0, 6.28)
        b = lean * 0.6 * np.clip(z / max(bole, 0.1), 0, 1) ** 1.3
        path = np.stack([b * math.cos(a) + 0.05 * np.sin(z * 2.1 + seed), b * math.sin(a) + 0.05 * np.cos(z * 1.7 + seed), z], -1)
        path[:, :2] += np.outer(np.clip(z / max(bole, 0.1), 0, 1), [cx, cy]) * 0.4
        par = np.arange(len(path)) - 1
    else:
        path, par = seeds
    pos, par, kids = grow(rng, goal, path, par, step, kill, 9.0, block=block)
    m = len(pos)
    w = np.where(kids == 0, 1.0, 0.0)
    for i in range(m - 1, 0, -1):
        w[par[i]] += w[i]
    e = math.log(r0 / 0.0042) / math.log(max(w[0], 3))
    rad = 0.0042 * w ** e
    main = np.full(m, -1)
    for i in np.argsort(w):  # the thickest child continues the branch
        if par[i] >= 0:
            main[par[i]] = i
    for _ in range(5):
        j = np.flatnonzero((main >= 0) & (par >= 0) & (np.arange(m) >= min(4, len(path) // 2)))
        pos[j] = pos[j] * 0.5 + 0.25 * (pos[par[j]] + pos[main[j]])
    B = Batch()
    thick = 0.016
    first = [0] + [i for i in range(1, m) if main[par[i]] != i]
    thin_a, thin_b = [], []
    for i in first:
        c = [par[i]] if par[i] >= 0 else []
        while i >= 0:
            c.append(i)
            i = main[i]
        c = np.array(c)
        r = rad[c].copy()
        if len(c) > 1 and par[c[1]] == c[0] and c[0] != 0:
            r[0] = min(r[0], r[1] * 1.25)
        for _ in range(5):  # forks widen gradually
            r[1:-1] = 0.5 * r[1:-1] + 0.25 * (r[:-2] + r[2:])
        big = np.flatnonzero(r >= thick)
        if len(big) > 1:
            q = c[:big[-1] + 1]
            rr = r[:big[-1] + 1]
            P = pos[q]
            if q[0] == 0:
                rr = rr * (1 + 0.75 * np.exp(-np.maximum(P[:, 2] + 0.05, 0) / 0.28))
            v, f, uv = tube(P, rr, 20 if rr[0] > 0.12 else (11 if rr[0] > 0.05 else 7), (1, 1), cap=False)
            B.add(v, f, uv, mat=0)
            c = c[big[-1]:]
        if len(c) > 1:
            thin_a.append(c[:-1])
            thin_b.append(c[1:])
    a, b = np.concatenate(thin_a), np.concatenate(thin_b)
    sticks(B, pos[a], pos[b], np.minimum(rad[a], rad[b] * 1.3), rad[b], 5)
    for i in range(roots):  # surface roots
        an = i * 6.283 / roots + rng.uniform(-0.4, 0.4)
        t = np.linspace(0, 1, 9)
        RL = r0 * rng.uniform(2.6, 4.6)
        P = pos[0] * [1, 1, 0] + np.stack([np.cos(an + 0.5 * t * rng.normal()) * RL * t, np.sin(an + 0.5 * t * rng.normal()) * RL * t, r0 * (0.62 * np.exp(-t * 3.2) - 0.10 - 0.42 * t)], -1)
        v, f, uv = tube(P, r0 * (0.44 * (1 - t) ** 1.1 + 0.05), 9, (1, 1), cap=False)
        B.add(v, f, uv, mat=0)
    tips = np.flatnonzero((w <= 3) & (np.arange(m) >= len(path)))
    tips = tips[rng.uniform(0, 1, len(tips)) < keep]
    k = np.repeat(tips, rng.poisson(dens, len(tips)) + (kids[tips] == 0))
    d = unit(pos[k] - pos[par[k]])
    out = unit((pos[k] - C) / [rx, ry, rz])
    dirs = unit(d * 0.55 + out * 0.45 + rng.normal(0, 0.62, (len(k), 3)) * [1, 1, 0.6])
    depth = np.linalg.norm((pos[k] - C) / [rx, ry, rz], axis=1)
    tn = tone + 0.55 * (np.clip(depth, 0, 1.2) - 0.8) + 0.10 * (pos[k, 2] - cz) / rz + rng.normal(0, 0.10, len(k))
    shoots(B, rng, pos[k], dirs, L * rng.uniform(0.6, 1.2, len(k)), n, leaf, wide, tn)
    ob = B.build(name, mats, link=False)
    if DBG:
        log(name, "nodes", m, "shoots", len(k), "leaves", len(k) * n, "faces", len(ob.data.polygons), "root w", w[0])
    return ob


# ─── MATERIALS ──────────────────────────────────────────────────────────────
def foliage(name, dark, light, glow=0.40, back=1.5):
    def build(g):
        r = g.rand()
        tone = g.attr("tone") + (r - 0.5) * 0.45
        p = g.pos()
        tone = tone + (g.noise(p, 0.55, 4) - 0.5) * 0.55
        c = g.mix(g.step(-0.55, 0.50, tone), dark, light)
        under = g.geo("Backfacing")
        c2 = g.mix(under * 0.45, c, g.vm("MULTIPLY", g.mix(0.5, c, (0.17, 0.20, 0.13)), (back, back, back)))
        tr = g.node("ShaderNodeBsdfTranslucent")
        g.put(tr.inputs[0], g.vm("MULTIPLY", c, (1.55, 1.60, 0.62)))
        return g.mix_shader(glow, g.bsdf(c2, 0.46, Specular_IOR_Level=0.40), tr.outputs[0])
    return material(name, build)


def bark(name="bark", a=(0.070, 0.056, 0.043), b=(0.25, 0.215, 0.175), moss=0.6):
    """Long wavy furrows, lichen patches, moss low down."""
    def build(g):
        p = g.coord("Object")
        z = g.xyz(p)[2]
        n1 = g.noise(g.vm("MULTIPLY", p, (1, 1, 0.13)), 9, 5, 0.55, 0.7)
        n2 = g.noise(g.vm("MULTIPLY", p, (1, 1, 0.22)), 26, 5, 0.6, 0.5)
        fur = g.step(0.13, 0.0, g.m("ABSOLUTE", n1 - 0.5) * 2)
        fin = g.step(0.16, 0.0, g.m("ABSOLUTE", n2 - 0.5) * 2)
        n = g.noise(p, 1.1, 6, 0.6)
        c = g.mix(g.step(0.30, 0.70, n2 * 0.6 + n * 0.4), a, b)
        c = g.mix(fur * 0.75, c, (0.026, 0.020, 0.015))
        c = g.mix(fin * 0.35, c, (0.045, 0.035, 0.026))
        li = g.step(0.58, 0.66, g.noise(p, 2.6, 8, 0.68))
        c = g.mix(li * 0.50, c, g.mix(n, (0.33, 0.34, 0.28), (0.20, 0.22, 0.14)))
        mm = g.step(0.52, 0.66, g.noise(p, 1.7, 7, 0.66) + g.step(1.6, -0.1, z) * 0.17) * moss
        c = g.mix(mm, c, g.mix(g.noise(p, 9, 3), (0.040, 0.050, 0.014), (0.105, 0.115, 0.032)))
        return g.bsdf(c, 0.88, g.bump(n2 * 0.35 - fur * 1.0 - fin * 0.35, 0.9, 0.040), Specular_IOR_Level=0.25)
    return material(name, build)


BARK = bark()
LEAF_A = foliage("leafA", (0.040, 0.066, 0.016), (0.165, 0.215, 0.048), 0.44)
LEAF_B = foliage("leafB", (0.056, 0.086, 0.020), (0.225, 0.270, 0.062), 0.46)
LEAF_C = foliage("leafC", (0.105, 0.094, 0.028), (0.345, 0.275, 0.085), 0.46)

# ─── ANIMALS ────────────────────────────────────────────────────────────────
def turn(yaw=0.0, pitch=0.0, roll=0.0):
    """Head frame: x forward, y left, z up; pitch lifts the nose, yaw turns to the left (degrees)."""
    a, b, c = (math.radians(v) for v in (yaw, pitch, roll))
    Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    Ry = np.array([[math.cos(b), 0, -math.sin(b)], [0, 1, 0], [math.sin(b), 0, math.cos(b)]])
    Rx = np.array([[1, 0, 0], [0, math.cos(c), -math.sin(c)], [0, math.sin(c), math.cos(c)]])
    return Rz @ Ry @ Rx


def ear(B, base, d, face, L, W, cup=0.35, tone=0.0, n=9, m=7):
    """A cupped leaf-shaped ear with an inside and an outside."""
    d, face = unit(d), unit(face)
    s = unit(np.cross(d, face))
    face = np.cross(s, d)
    t, u = np.meshgrid(np.linspace(0, 1, n), np.linspace(-1, 1, m), indexing="ij")
    w = W * 0.5 * np.sin(np.pi * np.clip(0.10 + 0.88 * t, 0, 1)) ** 0.75 * (1 - 0.25 * t)
    bend = cup * w * (u ** 2)
    P = np.asarray(base) + (t * L)[..., None] * d + (u * w)[..., None] * s + (bend - 0.10 * L * t ** 2)[..., None] * face
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij")
    q = np.stack([i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j], -1).reshape(-1, 4)
    v = P.reshape(-1, 3)
    B.add(np.concatenate([v, v - face * 0.006]), np.concatenate([q, q[:, ::-1] + len(v)]), tone=np.concatenate([np.full(len(v), tone + 0.35), np.full(len(v), tone)]))


def tuft(B, rng, base, d, n, L, spread=0.25, width=0.004, droop=0.5, tone=0.6):
    dd = unit(np.asarray(d, float) + rng.normal(0, spread, (n, 3)))
    blades(B, np.asarray(base, float) + rng.normal(0, 0.012, (n, 3)), dd, L * rng.uniform(0.6, 1.1, n), width, droop, 4, mat=0, tone=tone + rng.normal(0, 0.12, n))


def skin_points(ob):
    me = ob.data
    n = len(me.vertices)
    co, no, tn = np.empty(n * 3, np.float32), np.empty(n * 3, np.float32), np.empty(n, np.float32)
    me.vertices.foreach_get("co", co)
    me.vertices.foreach_get("normal", no)
    me.attributes["tone"].data.foreach_get("value", tn)
    return co.reshape(-1, 3), no.reshape(-1, 3), tn


def hairs(G, ob, rn, n, comb, L, width, sel=None, stand=0.35, tone=None, segs=2, droop=0.15, spread=0.22):
    """Hair rooted in the skin and combed along it. sel(co, normal, tone) picks where; tone=None keeps the colour of the skin."""
    co, no, tn = skin_points(ob)
    k = np.arange(len(co)) if sel is None else np.flatnonzero(sel(co, no, tn))
    k = k[rn.integers(0, len(k), n)]
    c = np.broadcast_to(np.asarray(comb, float), (n, 3))
    t = unit(c - no[k] * (c * no[k]).sum(1, keepdims=True))
    d = unit(t + no[k] * stand + rn.normal(0, spread, (n, 3)))
    j = rn.normal(0, 0.004, (n, 3))
    blades(G, co[k] + j - no[k] * .004, d, rn.uniform(L[0], L[1], n), width, droop, segs, mat=0, tone=(tn[k] if tone is None else tone) + rn.normal(0, .12, n))


def fur(G, ob, rn, n, L, width, zleg, face, stand=0.16):
    """A short coat over the whole skin: combed back on the body, down on the legs, shorter on the face."""
    co, no, tn = skin_points(ob)
    k = np.flatnonzero((tn < 0.30) & (co[:, 2] > 0.10))
    k = k[rn.integers(0, len(k), n)]
    w = smooth(zleg - .1, zleg + .15, co[k, 2])[:, None]
    c = np.array([-1.0, 0, -.45]) * w + np.array([-.12, 0, -1.0]) * (1 - w)
    t = unit(c - no[k] * (c * no[k]).sum(1, keepdims=True) + 1e-6)
    d = unit(t + no[k] * stand + rn.normal(0, .13, (n, 3)))
    size = np.where(co[k, 0] > face, 0.40, 1.0) * (0.55 + 0.45 * w[:, 0])
    blades(G, co[k] - no[k] * .003, d, rn.uniform(L[0], L[1], n) * size, width, 0.06, 2, mat=0, tone=tn[k] + rn.normal(0, .13, n))


def eyes(name, pts, r, mat):
    E = Batch()
    t = np.linspace(-1, 1, 13)
    for p in pts:
        v, f, uv = tube(np.asarray(p, float) + np.outer(t * r * 0.999, [0, 0, 1.0]), r * np.sqrt(np.clip(1 - t ** 2, 0.0004, 1)), 20)
        E.add(v, f, uv)
    return E.build(name, mat)


def hoofed_leg(F, rows, foot, side, toes, k=0.045):
    """rows: joints from the body down to the fetlock; foot: where the hoof stands."""
    F.chain(rows, k)
    f = np.asarray(rows[-1], float)
    c = np.asarray(foot, float)
    F.chain([(*f[:3], f[3] * 0.92), (*(f[:3] * 0.45 + c * 0.55), f[3] * 0.74), (*(c + [0, 0, 0.035]), f[3] * 0.80)], 0.012)
    fw = np.array([math.cos(side[0]), math.sin(side[0]), 0])
    lt = np.array([-fw[1], fw[0], 0])
    for off, r, L in toes:
        o = c + lt * off
        F.chain([(*(o - fw * L * 0.45 + [0, 0, 0.055]), r * 0.80), (*(o + fw * L * 0.10 + [0, 0, 0.026]), r), (*(o + fw * L * 0.62 + [0, 0, 0.012]), r * 0.62)], 0.006, tone=1.0)


def giraffid(name, mats, vox=0.013, nod=-16, look=0.0, step=(0.10, -0.12, -0.10, 0.12), neck=0.0, seed=0):
    """Giraffokeryx: okapi-sized, neck a little longer than an okapi's, one pair of ossicones before the eyes, a longer pair behind them."""
    F = Flesh((-1.15, -0.62, -0.03), (1.62, 0.62, 2.62), vox)
    F.trunk([(0.585, 0, 1.18, .07, .11, .11), (0.50, 0, 1.18, .145, .21, .205), (0.36, 0, 1.19, .188, .305, .305), (0.18, 0, 1.20, .212, .345, .335), (0.0, 0, 1.19, .234, .320, .325),
             (-0.2, 0, 1.18, .250, .300, .310), (-0.4, 0, 1.185, .246, .292, .285), (-0.6, 0, 1.20, .224, .276, .235), (-0.76, 0, 1.21, .188, .24, .20), (-0.90, 0, 1.20, .128, .18, .16), (-0.98, 0, 1.17, .05, .09, .09)], tone=0.0)
    a, b, c, d = step
    for sd, f, h in ((1, a, c), (-1, b, d)):
        F.egg((0.34, .150 * sd, 1.17), (.165, .075, .27), 0.06, turn(0, 18))
        hoofed_leg(F, [(0.40, .13 * sd, 1.22, .115), (0.28 + f * .15, .168 * sd, 1.0, .098), (0.20 + f * .3, .172 * sd, .88, .078), (0.245 + f * .55, .160 * sd, .68, .056), (0.275 + f * .85, .150 * sd, .505, .041), (0.280 + f * .88, .150 * sd, .455, .040),
                       (0.272 + f, .148 * sd, .34, .0275), (0.268 + f * 1.1, .148 * sd, .20, .0265), (0.272 + f * 1.15, .148 * sd, .145, .034)], (0.325 + f * 1.2, .150 * sd, 0), (0.0, 0), [(.021, .027, .062), (-.021, .027, .062)])
        F.egg((-0.67, .125 * sd, 1.17), (.215, .095, .245), 0.06, turn(0, -20))
        hoofed_leg(F, [(-0.72, .12 * sd, 1.22, .150), (-0.60 + h * .1, .155 * sd, 1.05, .140), (-0.475 + h * .3, .165 * sd, .90, .098), (-0.60 + h * .6, .155 * sd, .75, .068), (-0.765 + h * .9, .142 * sd, .60, .043), (-0.775 + h * .92, .142 * sd, .55, .040),
                       (-0.765 + h, .140 * sd, .40, .0300), (-0.755 + h * 1.1, .140 * sd, .22, .0290), (-0.750 + h * 1.15, .140 * sd, .16, .0355)], (-0.690 + h * 1.2, .142 * sd, 0), (0.0, 0), [(.021, .027, .060), (-.021, .027, .060)])
        o = np.array([h * .92, 0, 0])
        F.chain([(*(np.array([-0.60, .150 * sd, .90]) + o * .6), .045), (*(np.array([-0.742, .142 * sd, .715]) + o * .85), .026), (*(np.array([-0.826, .142 * sd, .630]) + o), .025)], 0.045)
        # Hip point, hollow of the flank, groove behind the upper arm.
        F.egg((-0.54, .160 * sd, 1.335), (.070, .032, .045), 0.08)
        F.egg((-0.395, .285 * sd, 1.235), (.105, .055, .150), 0.09, turn(0, -12), cut=True)
        F.egg((0.055, .285 * sd, 1.03), (.050, .050, .20), 0.07, turn(0, 10), cut=True)
        F.egg((0.235 + f * .12, .165 * sd, 1.02), (.120, .062, .120), 0.05, turn(0, 25))
        F.chain([(*(np.array([-0.832, .142 * sd, .628]) + o), .024), (*(np.array([-0.785, .142 * sd, .56]) + o), .034)], 0.02)
    lk = math.radians(look)
    top = np.array([1.02, 0.10 * math.sin(lk), 1.93])
    F.chain([(0.30, 0, 1.28, .245), (0.50, 0, 1.43, .200), (0.69, 0.0, 1.59, .158), (0.87, 0.04 * math.sin(lk), 1.78, .124), (*top, .102)], 0.09, flat=0.70, tone=0.0)
    F.chain([(0.50, 0, 1.22, .110), (0.64, 0, 1.36, .085), (0.82, 0, 1.55, .060), (0.99, 0.05 * math.sin(lk), 1.77, .052)], 0.09, tone=0.0)
    R = turn(look, nod)
    H = lambda x, y, z: tuple(top + [0.0, 0, 0.055] + R @ np.array([x, y, z], float))
    sv = R @ np.array([0, 1.0, 0])
    F.egg(H(.050, 0, .000), (.118, .080, .082), 0.05, R)
    F.egg(H(.160, 0, .012), (.105, .076, .062), 0.03, R)
    F.chain([(*H(.13, 0, -.012), .078), (*H(.26, 0, -.026), .060), (*H(.37, 0, -.040), .048), (*H(.445, 0, -.050), .046), (*H(.480, 0, -.054), .036)], 0.03, flat=0.82, side=sv)
    F.chain([(*H(.05, 0, -.070), .046), (*H(.18, 0, -.092), .038), (*H(.33, 0, -.094), .028), (*H(.45, 0, -.088), .026)], 0.03, flat=0.9, side=sv)
    F.egg(H(.485, 0, -.052), (.026, .040, .034), 0.02, R, tone=0.75)
    E, tips = [], []
    for sd in (-1, 1):
        F.egg(H(.095, .058 * sd, -.052), (.085, .026, .062), 0.03, R)
        F.egg(H(.170, .066 * sd, .030), (.044, .022, .030), 0.018, R)
        F.egg(H(.178, .091 * sd, .024), (.020, .012, .013), 0.006, R, cut=True, tone=0.9)
        F.egg(H(.488, .030 * sd, -.034), (.013, .008, .008), 0.006, R, cut=True, tone=1.0)
        E.append(H(.176, .076 * sd, .025))
        # Ossicones: skin-covered bony horns.
        F.chain([(*H(.205, .046 * sd, .045), .026), (*H(.200, .058 * sd, .095), .0185), (*H(.190, .070 * sd, .145), .0150), (*H(.186, .074 * sd, .165), .0135)], 0.016, tone=0.30)
        F.egg(H(.185, .075 * sd, .170), (.0145, .0145, .0145), 0.008, tone=0.95)
        F.chain([(*H(.040, .050 * sd, .060), .034), (*H(-.005, .075 * sd, .135), .0240), (*H(-.065, .102 * sd, .205), .0190), (*H(-.120, .120 * sd, .255), .0150)], 0.022, tone=0.30)
        F.egg(H(-.126, .122 * sd, .260), (.0160, .0160, .0160), 0.010, tone=0.95)
    pale = lambda v: np.clip(0.42 * smooth(.70, .40, v[:, 2]) + 0.55 * smooth(1.02, .88, v[:, 2]) * (np.abs(v[:, 1]) < .2) * (v[:, 0] > -.62) * (v[:, 0] < .45), 0, 1)
    parts = [F.mesh(name, mats[0], 1, attrs={"pale": pale})]
    G = Batch()
    rn = np.random.default_rng(seed)
    for sd in (-1, 1):
        ear(G, H(.012, .070 * sd, .035), R @ np.array([-.34, 1.0 * sd, .30]), R @ np.array([1.0, .30 * sd, .15]), .225, .115, tone=0.12)
    t = np.linspace(0, 1, 10)
    tail = np.stack([-0.955 - 0.05 * np.sin(t * 2.4), 0.02 * np.sin(t * 3), 1.30 - 0.44 * t], -1)
    v, f, uv = tube(tail, 0.024 * (1.15 - 0.75 * t), 9)
    G.add(v, f, uv, tone=0.05)
    tuft(G, rn, tail[-1], (0, 0, -1), 130, 0.20, 0.13, 0.006, 0.1, 0.85)
    mid = lambda c: 0.05 * math.sin(lk) * np.clip((c[:, 0] - .6) / .35, 0, 1)
    hairs(G, parts[0], rn, 2600, (-1, 0, .25), (.030, .058), .005, lambda c, n, q: (np.abs(c[:, 1] - mid(c)) < .017) & (c[:, 0] > .12) & (c[:, 0] < top[0] - .03) & (c[:, 2] > 1.50) & (n[:, 2] > .30), 1.6, 0.72, 3)
    fur(G, parts[0], rn, arg("fur", 70000), (.022, .042), .0044, 0.95, 1.05)
    parts += [G.build(name + "trim", mats[0]), eyes(name + "eye", E, .0215, mats[1])]
    return parts


def anchithere(name, mats, vox=0.011, nod=-34, look=0.0, step=(0.10, -0.10, -0.10, 0.10), graze=0.0, seed=0):
    """Anchitherium: a horse about one metre tall at the shoulder, with three toes on every foot."""
    F = Flesh((-0.86, -0.40, -0.03), (1.10, 0.40, 1.52), vox)
    F.trunk([(0.42, 0, .765, .06, .07, .07), (0.33, 0, .775, .108, .145, .145), (0.21, 0, .785, .138, .205, .195), (0.07, 0, .785, .156, .218, .205), (-0.10, 0, .775, .168, .202, .202), (-0.26, 0, .775, .168, .198, .188),
             (-0.42, 0, .785, .154, .192, .155), (-0.54, 0, .790, .128, .165, .130), (-0.64, 0, .780, .082, .112, .105), (-0.70, 0, .765, .035, .055, .055)], tone=0.0)
    a, b, c, d = step
    toes = [(0, .031, .058), (.040, .0165, .034), (-.040, .0165, .034)]
    for sd, f, h in ((1, a, c), (-1, b, d)):
        F.egg((0.245, .095 * sd, .765), (.105, .052, .175), 0.045, turn(0, 16))
        hoofed_leg(F, [(0.27, .085 * sd, .80, .080), (0.19 + f * .2, .112 * sd, .64, .066), (0.145 + f * .35, .114 * sd, .565, .052), (0.17 + f * .65, .106 * sd, .44, .036), (0.188 + f * .9, .100 * sd, .325, .0300),
                       (0.182 + f, .099 * sd, .22, .0215), (0.182 + f * 1.1, .099 * sd, .125, .0265)], (0.212 + f * 1.15, .100 * sd, 0), (0.0, 0), toes, 0.035)
        F.egg((-0.47, .082 * sd, .765), (.150, .066, .175), 0.045, turn(0, -20))
        hoofed_leg(F, [(-0.51, .082 * sd, .80, .105), (-0.41 + h * .1, .108 * sd, .68, .094), (-0.330 + h * .3, .114 * sd, .59, .066), (-0.42 + h * .6, .106 * sd, .49, .045), (-0.535 + h * .9, .098 * sd, .395, .0310),
                       (-0.530 + h, .096 * sd, .26, .0230), (-0.520 + h * 1.1, .096 * sd, .13, .0270)], (-0.488 + h * 1.15, .097 * sd, 0), (0.0, 0), toes, 0.035)
        o = np.array([h * .9, 0, 0])
        F.chain([(*(np.array([-0.43, .104 * sd, .600]) + o * .6), .030), (*(np.array([-0.528, .099 * sd, .470]) + o * .85), .018), (*(np.array([-0.582, .098 * sd, .425]) + o), .0170), (*(np.array([-0.545, .098 * sd, .38]) + o), .022)], 0.03)
        F.egg((-0.375, .125 * sd, .865), (.050, .024, .034), 0.045)
        F.egg((-0.265, .195 * sd, .800), (.070, .038, .095), 0.06, turn(0, -12), cut=True)
        F.egg((0.045, .190 * sd, .660), (.034, .032, .130), 0.045, turn(0, 10), cut=True)
        F.egg((0.165 + f * .12, .108 * sd, .660), (.080, .040, .080), 0.035, turn(0, 25))
    lk = math.radians(look)
    up = 1 - graze
    top = np.array([0.60 + 0.12 * graze, 0.08 * math.sin(lk), 1.225 * up + 0.42 * graze])
    F.chain([(0.20, 0, .845, .165), (0.36, 0, .97 * up + .80 * graze, .128), (0.49, 0.02 * math.sin(lk), 1.10 * up + .62 * graze, .096), (*top, .080)], 0.06, flat=0.64, tone=0.0)
    R = turn(look, nod)
    H = lambda x, y, z: tuple(top + [0, 0, .030] + R @ np.array([x, y, z], float))
    sv = R @ np.array([0, 1.0, 0])
    F.egg(H(.035, 0, 0), (.080, .054, .058), 0.03, R)
    F.chain([(*H(.05, 0, .004), .060), (*H(.15, 0, -.004), .050), (*H(.25, 0, -.018), .036), (*H(.315, 0, -.026), .034), (*H(.340, 0, -.030), .027)], 0.02, flat=0.80, side=sv)
    F.chain([(*H(.02, 0, -.058), .040), (*H(.12, 0, -.072), .034), (*H(.23, 0, -.064), .022), (*H(.315, 0, -.056), .019)], 0.022, flat=0.85, side=sv)
    F.egg(H(.342, 0, -.034), (.018, .029, .026), 0.014, R, tone=0.75)
    E = []
    for sd in (-1, 1):
        F.egg(H(.065, .036 * sd, -.046), (.062, .019, .050), 0.022, R)
        F.egg(H(.118, .043 * sd, .022), (.030, .014, .020), 0.012, R)
        F.egg(H(.345, .020 * sd, -.020), (.010, .006, .007), 0.004, R, cut=True, tone=1.0)
        E.append(H(.120, .050 * sd, .020))
    pale = lambda v: np.clip(0.75 * smooth(.66, .58, v[:, 2]) * (np.abs(v[:, 1]) < .13) * (v[:, 0] > -.40) * (v[:, 0] < .32) * (v[:, 2] > .5), 0, 1)
    dark = lambda v: smooth(.42, .22, v[:, 2])
    parts = [F.mesh(name, mats[0], 1, attrs={"pale": pale, "sock": dark})]
    G, rn = Batch(), np.random.default_rng(seed)
    for sd in (-1, 1):
        ear(G, H(.000, .036 * sd, .042), R @ np.array([-.10, .30 * sd, 1.0]), R @ np.array([.75, .65 * sd, .0]), .125, .055, 0.5, tone=0.1)
    mid = lambda c: 0.04 * math.sin(lk) * np.clip((c[:, 0] - .4) / .2, 0, 1)
    hairs(G, parts[0], rn, 3200, (-.8, 0, .5), (.045, .085), .005, lambda c, n, q: (np.abs(c[:, 1] - mid(c)) < .014) & (c[:, 0] > .10) & (c[:, 0] < top[0] + .01) & (c[:, 2] > .97 - .4 * graze) & (n[:, 2] > .30), 1.9, 0.86, 3)
    fur(G, parts[0], rn, arg("fur", 70000) // 2, (.016, .032), .0038, 0.60, 0.64)
    t = np.linspace(0, 1, 8)
    tail = np.stack([-0.655 - 0.075 * np.sin(t * 2.2), t * 0, .865 - 0.30 * t ** 1.3], -1)
    v, f, uv = tube(tail, 0.0175 * (1.15 - .75 * t), 8)
    G.add(v, f, uv, tone=0.4)
    for z in np.linspace(0.35, 1, 7):
        c0 = [np.interp(z, t, tail[:, i]) for i in range(3)]
        tuft(G, rn, c0, (-.10, 0, -1), 45, 0.10 + 0.16 * z, 0.06, 0.004, 0.05, 0.75)
    parts += [G.build(name + "trim", mats[0]), eyes(name + "eye", E, .0145, mats[1])]
    return parts


def digits(F, p, fw, lt, n=4, gap=.0115, L=.055, r=.0072, curl=.034):
    p, fw, lt = (np.asarray(v, float) for v in (p, fw, lt))
    for i in range(n):
        q = p + lt * (i - (n - 1) / 2) * gap
        l = L * (1 - 0.10 * abs(i - 1.3))
        F.chain([(*q, r * 1.2), (*(q + fw * l * .55 + [0, 0, .003]), r), (*(q + fw * l * .95 - [0, 0, curl]), r * .8)], 0.003, tone=0.85)


def ape(name, mats, pose="walk", vox=0.0056, look=0.0, nod=-8, seed=0):
    """Griphopithecus: tailless, arms about as long as the legs, trunk deep and narrow, short snout. z = 0 is the top of the branch."""
    F = Flesh((-0.52, -0.40, -0.16), (0.66, 0.40, 0.92), vox)
    if pose == "walk":
        F.trunk([(0.245, 0, .450, .055, .05, .06), (0.185, 0, .442, .100, .078, .100), (0.08, 0, .440, .112, .085, .118), (-0.05, 0, .435, .106, .083, .105), (-0.16, 0, .420, .094, .078, .082), (-0.25, 0, .398, .072, .062, .062), (-0.305, 0, .378, .030, .028, .03)], 0.03, tone=0.0)
        top, base = np.array([0.315, 0, .512]), (0.21, 0, .455)
        arms = [(0.15, 0.10), (-0.09, 0.0)]
        legs = [(0.02, 0.0), (0.16, 0.05)]
        for sd, (f, e), (h, g) in zip((1, -1), arms, legs):
            F.chain([(0.175, .095 * sd, .445, .058), (0.155 + f * .35, .128 * sd, .345, .043), (0.120 + f * .6, .138 * sd, .235, .034), (0.165 + f * .85, .100 * sd, .120, .0265), (0.195 + f, .058 * sd, .035, .0200)], 0.03, tone=0.05)
            F.chain([(0.195 + f, .056 * sd, .036, .0205), (0.235 + f, .046 * sd, .020, .0210), (0.262 + f, .046 * sd, .014, .0170)], 0.014, tone=0.85)
            digits(F, (0.262 + f, .046 * sd, .010), (.95, .30 * sd, 0), (-.30 * sd, .95, 0))
            F.chain([(-0.215, .060 * sd, .395, .072), (-0.145 + h * .6, .108 * sd, .315, .058), (-0.075 + h, .128 * sd, .225, .042), (-0.150 + h, .100 * sd, .125, .032), (-0.215 + h, .058 * sd, .045, .0225)], 0.03, tone=0.05)
            F.chain([(-0.225 + h, .054 * sd, .040, .024), (-0.165 + h, .046 * sd, .022, .0215), (-0.118 + h, .046 * sd, .012, .0175)], 0.014, tone=0.85)
            digits(F, (-0.118 + h, .046 * sd, .008), (.95, .30 * sd, 0), (-.30 * sd, .95, 0), L=.050)
    else:  # sitting, one hand holding a twig above
        F.trunk([(0.165, 0, .30, .04, .10, .10), (0.10, 0, .30, .098, .20, .165), (0.02, 0, .27, .118, .235, .20), (-0.07, 0, .25, .110, .21, .21), (-0.14, 0, .21, .075, .12, .15), (-0.18, 0, .18, .03, .05, .07)], 0.04, tone=0.0)
        top, base = np.array([0.135, 0, .605]), (0.03, 0, .47)
        F.chain([(0.02, .110, .455, .055), (0.10, .175, .52, .042), (0.19, .190, .62, .032), (0.25, .150, .745, .025), (0.275, .125, .820, .019)], 0.03, tone=0.05)
        F.chain([(0.275, .125, .820, .021), (0.285, .112, .865, .021), (0.265, .098, .895, .012)], 0.012, tone=0.85)
        F.chain([(0.03, -.110, .455, .055), (0.11, -.158, .355, .042), (0.17, -.140, .235, .033), (0.27, -.100, .165, .025), (0.32, -.080, .140, .019)], 0.03, tone=0.05)
        F.chain([(0.32, -.080, .140, .021), (0.352, -.070, .125, .017)], 0.012, tone=0.85)
        digits(F, (0.352, -.070, .125), (.90, .20, -.35), (-.2, .95, 0), L=.050)
        for sd in (1, -1):
            F.chain([(-0.03, .070 * sd, .085, .078), (0.10, .135 * sd, .175, .062), (0.205, .145 * sd, .255, .044), (0.200, .105 * sd, .140, .033), (0.190, .062 * sd, .045, .0235)], 0.03, tone=0.05)
            F.chain([(0.180, .058 * sd, .035, .025), (0.250, .050 * sd, .020, .0215), (0.292, .050 * sd, .010, .0170)], 0.014, tone=0.85)
            digits(F, (0.292, .050 * sd, .006), (.95, .30 * sd, 0), (-.30 * sd, .95, 0), L=.050)
    F.chain([(*base, .078), (*(top * .6 + np.array(base) * .4), .066), (*top, .060)], 0.035, tone=0.0)
    R = turn(look, nod)
    H = lambda x, y, z: tuple(top + R @ np.array([x, y, z], float))
    F.egg(H(.030, 0, .035), (.078, .064, .062), 0.02, R, tone=0.0)
    F.egg(H(.085, 0, .012), (.040, .050, .045), 0.02, R, tone=0.55)
    F.chain([(*H(.085, 0, -.018), .040), (*H(.125, 0, -.024), .034), (*H(.146, 0, -.028), .025)], 0.018, flat=1.1, side=R @ np.array([0, 1.0, 0]), tone=0.9)
    F.chain([(*H(.040, 0, -.045), .036), (*H(.100, 0, -.056), .026), (*H(.132, 0, -.056), .018)], 0.018, tone=0.8)
    E = []
    for sd in (-1, 1):
        F.chain([(*H(.104, .004 * sd, .034), .0125), (*H(.100, .026 * sd, .036), .0130), (*H(.084, .046 * sd, .028), .0100)], 0.012, tone=0.75)
        F.egg(H(.116, .021 * sd, .014), (.012, .011, .009), 0.006, R, cut=True, tone=1.0)
        F.egg(H(.012, .068 * sd, .010), (.016, .008, .022), 0.006, R, tone=0.9)
        F.egg(H(.152, .008 * sd, -.014), (.006, .0045, .004), 0.003, R, cut=True, tone=1.0)
        E.append(H(.1085, .021 * sd, .014))
    ob = F.mesh(name, mats[0], 1)
    # Fur, so the outline is not smooth: combed backwards and down, following the skin.
    rn, G = np.random.default_rng(seed), Batch()
    hairs(G, ob, rn, 30000, (-0.6, 0, -0.75) if pose == "walk" else (-0.15, 0, -1.0), (.016, .036), .0036, lambda c, n, q: q < 0.35, 0.30)
    return [ob, G.build(name + "fur", mats[0]), eyes(name + "eye", E, .0085, mats[1])]


def listriodon(name, mats, vox=0.0105, nod=-20, look=0.0, step=(0.07, -0.07, -0.08, 0.08), seed=0):
    """Listriodon: a pig relative with a long broad snout and upper tusks that bend outwards and up."""
    F = Flesh((-0.80, -0.36, -0.03), (1.12, 0.36, 1.08), vox)
    F.trunk([(0.47, 0, .57, .06, .07, .07), (0.39, 0, .575, .115, .155, .145), (0.24, 0, .580, .150, .225, .190), (0.06, 0, .575, .166, .215, .200), (-0.12, 0, .565, .172, .195, .200),
             (-0.30, 0, .570, .166, .182, .180), (-0.46, 0, .580, .145, .165, .140), (-0.56, 0, .570, .105, .125, .110), (-0.62, 0, .555, .04, .06, .06)], tone=0.0)
    a, b, c, d = step
    toes = [(.016, .0205, .044), (-.016, .0205, .044)]
    for sd, f, h in ((1, a, c), (-1, b, d)):
        F.egg((0.28, .100 * sd, .56), (.110, .055, .165), 0.045, turn(0, 16))
        hoofed_leg(F, [(0.30, .090 * sd, .58, .082), (0.235 + f * .2, .118 * sd, .455, .068), (0.200 + f * .4, .118 * sd, .390, .052), (0.225 + f * .75, .108 * sd, .285, .035), (0.232 + f * .95, .102 * sd, .205, .0290),
                       (0.228 + f, .100 * sd, .135, .0225), (0.228 + f * 1.1, .100 * sd, .085, .0250)], (0.252 + f * 1.15, .100 * sd, 0), (0.0, 0), toes, 0.035)
        F.egg((-0.43, .090 * sd, .555), (.140, .066, .160), 0.045, turn(0, -20))
        hoofed_leg(F, [(-0.46, .090 * sd, .58, .100), (-0.375 + h * .1, .112 * sd, .480, .088), (-0.310 + h * .3, .114 * sd, .400, .060), (-0.385 + h * .6, .106 * sd, .320, .042), (-0.465 + h * .9, .100 * sd, .245, .0300),
                       (-0.460 + h, .098 * sd, .160, .0235), (-0.455 + h * 1.1, .098 * sd, .090, .0255)], (-0.428 + h * 1.15, .099 * sd, 0), (0.0, 0), toes, 0.035)
        o = np.array([h * .9, 0, 0])
        F.chain([(*(np.array([-0.385, .106 * sd, .390]) + o * .6), .034), (*(np.array([-0.462, .101 * sd, .300]) + o * .85), .020), (*(np.array([-0.500, .100 * sd, .262]) + o), .0165)], 0.03)
    lk = math.radians(look)
    top = np.array([0.60, 0.05 * math.sin(lk), .655])
    F.chain([(0.28, 0, .60, .170), (0.45, 0, .635, .148), (*top, .118)], 0.06, flat=0.82, tone=0.0)
    R = turn(look, nod)
    H = lambda x, y, z: tuple(top + R @ np.array([x, y, z], float))
    sv = R @ np.array([0, 1.0, 0])
    F.egg(H(.040, 0, .010), (.095, .075, .082), 0.04, R)
    F.chain([(*H(.06, 0, -.005), .078), (*H(.17, 0, -.020), .060), (*H(.28, 0, -.034), .046), (*H(.375, 0, -.042), .044), (*H(.400, 0, -.044), .036)], 0.03, side=sv, flat=0.95)
    F.chain([(*H(.03, 0, -.070), .058), (*H(.16, 0, -.082), .044), (*H(.30, 0, -.080), .030), (*H(.360, 0, -.078), .026)], 0.03, side=sv, flat=1.0)
    F.egg(H(.352, 0, -.046), (.050, .052, .024), 0.02, R)
    F.egg(H(.412, 0, -.040), (.012, .036, .030), 0.008, R, tone=0.85)
    T, G, rn, E = Batch(), Batch(), np.random.default_rng(seed), []
    for sd in (-1, 1):
        F.egg(H(.120, .058 * sd, .022), (.030, .014, .018), 0.014, R)
        F.egg(H(.420, .013 * sd, -.038), (.008, .006, .007), 0.003, R, cut=True, tone=1.0)
        F.egg(H(.285, .045 * sd, -.040), (.026, .016, .020), 0.012, R)
        E.append(H(.126, .066 * sd, .023))
        t = np.linspace(0, 1, 14)
        q = crom([H(.286, .040 * sd, -.046), H(.296, .076 * sd, -.044), H(.296, .098 * sd, -.014), H(.278, .104 * sd, .024), H(.262, .100 * sd, .048)], 14)
        v, f, uv = tube(q, .0120 * (1 - t ** 1.7) + .0012, 10)
        T.add(v, f, uv)
        ear(G, H(.000, .052 * sd, .055), R @ np.array([-.35, .42 * sd, 1.0]), R @ np.array([.8, .6 * sd, .0]), .115, .070, 0.45, tone=0.1)
    ob = F.mesh(name, mats[0], 1)
    t = np.linspace(0, 1, 9)
    tail = np.stack([-0.605 - 0.05 * np.sin(t * 2.0), 0.03 * np.sin(t * 4), .640 - 0.26 * t], -1)
    v, f, uv = tube(tail, 0.0125 * (1.2 - .7 * t), 8)
    G.add(v, f, uv, tone=0.1)
    tuft(G, rn, tail[-1], (0, 0, -1), 50, 0.09, 0.14, 0.003, 0.05, 0.8)
    hairs(G, ob, rn, 26000, (-1, 0, -.35), (.016, .034), .0030, lambda c, n, q: q < .3, 0.22, None, 2)
    hairs(G, ob, rn, 2200, (-1, 0, .3), (.030, .062), .0036, lambda c, n, q: (np.abs(c[:, 1]) < .030) & (c[:, 0] > -.35) & (c[:, 0] < .60) & (n[:, 2] > .6), 0.9, 0.80, 3)
    return [ob, G.build(name + "trim", mats[0]), T.build(name + "tusk", mats[2]), eyes(name + "eye", E, .0115, mats[1])]


def coat(name, base, dark, pale, black=(0.020, 0.016, 0.013), stripe=0.0, rough=0.62):
    """Short fur: a darker back, a paler belly, broken colour, fine hair lines."""
    def build(g):
        p = g.coord("Object")
        x, y, z = g.xyz(p)
        n, m = g.noise(p, 2.2, 7, 0.62), g.noise(p, 9, 5, 0.6)
        nz = g.xyz(g.geo("Normal"))[2]
        c = g.mix(g.step(-0.10, 0.95, nz + (n - 0.5) * 0.9), base, dark)
        c = g.mix(g.step(-0.15, -0.85, nz + (n - 0.5) * 0.5) * 0.65, c, pale)
        c = g.mix(g.step(0.45, 0.75, m) * 0.28, c, g.vm("SCALE", c, scale=0.55))
        if stripe:
            w = g.m("SINE", x * 44 + (g.noise(p, 3.0, 3) - 0.5) * 16 + z * 5)
            c = g.mix(g.step(0.55, 0.95, w) * g.step(0.35, 0.65, n + 0.06) * stripe, c, pale)
        c = g.mix(g.attr("pale") * g.step(0.15, 0.55, m + g.attr("pale") * 0.4) * 0.80, c, pale)
        c = g.mix(g.attr("sock") * 0.72, c, black)
        c = g.mix(g.step(0.42, 0.80, g.attr("tone")) * 0.92, c, black)
        hair = g.noise(g.vm("MULTIPLY", p, (60, 190, 90)), 1.0, 3, 0.7)
        c = g.mix(g.step(0.40, 0.70, hair) * 0.30, c, g.vm("SCALE", c, scale=1.55))
        return g.bsdf(c, rough, g.bump(hair * 0.5 + m * 0.4, 0.35, 0.010), Specular_IOR_Level=0.30, Sheen_Weight=0.25, Sheen_Roughness=0.45)
    return material(name, build)


def hide(name, back, mid, belly, leg, z0, z1, zleg, neck=(9.0, 0.0), stripes=0.0, face=9.0, black=(0.020, 0.016, 0.013)):
    """Coat of a large animal, painted by place on the body so that hairs and skin agree: dark back, pale belly and legs, thin broken stripes."""
    def build(g):
        p = g.coord("Object")
        x, y, z = g.xyz(p)
        n, m, f = g.noise(p, 2.6, 6, 0.6), g.noise(p, 11, 5, 0.65), g.noise(g.vm("MULTIPLY", p, (40, 130, 75)), 1.0, 3, 0.7)
        t = z - g.m("MAXIMUM", x - neck[0], 0.0) * neck[1] + (n - 0.5) * 0.24 + (m - 0.5) * 0.07
        c = g.mix(g.step(z1 - 0.30 * (z1 - z0), z1 + 0.10, t), mid, back)
        w = g.m("SINE", x * 38 + (n - 0.5) * 34 + z * 4)
        c = g.mix(g.step(0.70, 1.05, w + (m - 0.5) * 2.6) * g.step(z0 + 0.02, z0 + 0.13, t) * g.step(neck[0] + 0.02, neck[0] - 0.14, x) * stripes, c, belly)
        c = g.mix(g.step(z0 + 0.075, z0 - 0.045, t) * (0.92 - 0.72 * g.step(face - 0.05, face + 0.06, x)), c, belly)
        c = g.mix(g.step(zleg + 0.10, zleg - 0.10, z + (n - 0.5) * 0.30) * 0.90, c, leg)
        c = g.mix(g.step(0.44, 0.74, m) * 0.42, c, g.vm("SCALE", c, scale=0.52))
        tone = g.attr("tone")
        c = g.vm("SCALE", c, scale=0.82 + f * 0.36 + g.m("MINIMUM", g.m("MAXIMUM", tone, -0.35), 0.35) * 1.1)
        c = g.mix(g.step(0.42, 0.80, tone) * 0.92, c, black)
        return g.bsdf(c, 0.74, g.bump(f * 0.5 + m * 0.5 + n * 0.6, 0.45, 0.014), Specular_IOR_Level=0.22)
    return material(name, build)


EYE = material("eye", lambda g: g.bsdf((0.012, 0.007, 0.004), 0.05, Specular_IOR_Level=0.8))
GIR = hide("gir", (0.105, 0.052, 0.027), (0.200, 0.108, 0.057), (0.420, 0.340, 0.240), (0.350, 0.275, 0.195), 0.99, 1.42, 0.66, (0.42, 1.25), 0.26, 1.10)
ANC = hide("anc", (0.075, 0.048, 0.030), (0.165, 0.103, 0.058), (0.360, 0.280, 0.190), (0.070, 0.047, 0.032), 0.635, 0.93, 0.34, (0.22, 1.1), 0.0, 0.52)
PIG = hide("pig", (0.110, 0.082, 0.060), (0.225, 0.168, 0.118), (0.300, 0.235, 0.170), (0.120, 0.090, 0.066), 0.40, 0.72, 0.22, (0.40, 0.3), 0.0, 9.0, (0.050, 0.036, 0.030))
TUSK = material("tusk", lambda g: g.bsdf((0.62, 0.54, 0.40), 0.35))
APE = coat("ape", (0.200, 0.098, 0.044), (0.140, 0.066, 0.030), (0.270, 0.155, 0.085), black=(0.085, 0.060, 0.047))

if DBG == "ani":
    g0 = material("grey", lambda g: g.bsdf((0.16, 0.14, 0.11), 0.95))
    mesh_object("floor", [[-90, -90, 0], [90, -90, 0], [90, 90, 0], [-90, 90, 0]], np.array([[0, 1, 2, 3]]), g0)
    D = math.radians
    group("g", giraffid("gi", [GIR, EYE], look=arg("look", 40)), (0, 6, 0), D(180))
    log("giraffid")
    group("h", anchithere("an", [ANC, EYE], look=25), (4.6, 6, 0), D(180))
    log("anchithere")
    group("p", ape("ap", [APE, EYE], "walk", look=30), (8.0, 6, 1.0), D(180))
    group("p2", ape("aq", [APE, EYE], "sit", look=30), (9.3, 6, 1.0), D(180))
    v, f, uv = tube([[7.2, 6, 0.915], [10, 6, 0.915]], 0.085, 16)
    mesh_object("limb", v, f, BARK)
    log("apes")
    sky_world(SUN_AZ, SUN_EL, strength=0.14, clouds=0.45, cloud_scale=0.5, seed=2.0, horizon_haze=0.6)
    add_sun(SUN_AZ, SUN_EL, 5.0, (1, 0.92, 0.78))
    NODES = {"a": (0, 0, 1.65, 0), "b": (4.6, 2.2, 1.2, 0), "c": (8.6, 3.6, 1.5, 0), "d": (-4.2, 3.4, 1.65, 0), "e": (0.3, 11, 1.65, 180), "f": (-0.9, 3.0, 2.0, 0)}
    render(NODES, "neogene", exposure=arg("ev", 0.0), look="AgX - Medium High Contrast", bounces=6)
    sys.exit(0)

# ─── FOSSIL BONES AND TEETH ─────────────────────────────────────────────────
def bone_look(g):
    p = g.coord("Object")
    r = g.rand()
    n, m, f = g.noise(p, 14, 7, 0.62), g.noise(p, 55, 6, 0.65), g.noise(g.vm("MULTIPLY", p, (40, 260, 260)), 1.0, 4, 0.6)
    c = g.mix(g.step(0.30, 0.72, n + (r - 0.5) * 0.35), (0.345, 0.255, 0.150), (0.660, 0.560, 0.390))
    c = g.mix(g.step(0.54, 0.70, m) * 0.55, c, (0.225, 0.150, 0.085))
    c = g.mix(g.step(0.60, 0.70, g.noise(p, 30, 8, 0.7)) * 0.55, c, (0.090, 0.075, 0.062))
    t = g.step(0.45, 0.75, g.attr("tone"))
    en = g.mix(g.step(0.35, 0.65, m), (0.40, 0.335, 0.235), (0.74, 0.685, 0.560))
    c = g.mix(t, c, g.mix(g.step(0.80, 0.55, g.attr("tone")), en, (0.13, 0.085, 0.050)))
    return g.bsdf(c, 0.62 - 0.36 * t, g.bump(m * 0.45 * (1 - t) + f * 0.35 * (1 - t) + n * 0.3, 0.55, 0.0035), Specular_IOR_Level=0.42)


def horse_teeth(F, xs, z=0.0, y0=0.0, roots=False):
    """Low crowns with sharp W-shaped ridges: the cheek teeth of the three-toed horse."""
    for x in xs:
        F.egg((x, y0, z + .0045), (.0128, .0082, .0095), .0015, tone=0.95)
        F.chain([(x + .0108, y0 + .0045, z + .0138, .0024), (x + .0062, y0 - .0052, z + .0150, .0026), (x + .0008, y0 + .0050, z + .0146, .0025), (x - .0046, y0 - .0052, z + .0150, .0026), (x - .0104, y0 + .0044, z + .0138, .0024)], .0016, 17, tone=0.98)
        for dx in (.0060, -.0050):
            F.egg((x + dx, y0 + .0046, z + .0148), (.0030, .0044, .0050), .0012, cut=True, tone=0.62)
        if roots:
            for dx in (.0065, -.0065):
                F.chain([(x + dx, y0, z + .001, .0068), (x + dx * 1.15, y0, z - .014, .0052), (x + dx * 1.3, y0, z - .026, .0026)], .002, tone=0.0)


def horse_jaw(mat):
    F = Flesh((-.178, -.036, -.082), (.224, .036, .148), .0017)
    F.chain([(.152, 0, -.003, .0125), (.110, 0, -.013, .0180), (.055, 0, -.021, .0245), (0, 0, -.026, .0300), (-.060, 0, -.028, .0345), (-.100, 0, -.020, .0395)], .008, flat=.42)
    F.egg((-.122, 0, .012), (.046, .0090, .060), .010)
    F.chain([(-.110, 0, .030, .032), (-.124, 0, .070, .024), (-.128, 0, .098, .017)], .010, flat=.32)
    F.chain([(-.112, 0, .095, .013), (-.107, 0, .122, .0085), (-.116, 0, .137, .0045)], .006, flat=.5)
    F.chain([(-.140, 0, .075, .017), (-.150, 0, .098, .0100)], .008, flat=.5)
    F.chain([(-.150, -.019, .103, .0080), (-.150, .019, .103, .0080)], .006)
    F.egg((-.116, .017, .045), (.030, .0085, .038), .008, cut=True)
    F.chain([(.150, 0, -.003, .0125), (.180, .004, .004, .0118), (.204, .008, .012, .0095)], .006, flat=.85)
    for k in range(3):
        F.chain([(.200 + .004 * k, -.004 + .008 * k, .014, .0044), (.209 + .004 * k, -.004 + .009 * k, .024, .0036)], .0015, tone=0.95)
    horse_teeth(F, [.0725 - .0238 * i for i in range(6)], .0065)
    return F.mesh("horsejaw", mat, 1, link=False)


def molar(F, x, y, z, k=1.0, roots=False):
    """A low crown with five round cusps: the lower molar of the ape."""
    F.egg((x, y, z + .0022 * k), (.0063 * k, .0056 * k, .0054 * k), .001, tone=0.95)
    for dx, dy in ((.0035, -.0029), (-.0004, -.0032), (-.0040, -.0022), (.0031, .0029), (-.0027, .0030)):
        F.egg((x + dx * k, y + dy * k, z + .0064 * k), (.0024 * k, .0022 * k, .0021 * k), .0011, tone=0.98)
    if roots:
        for dx in (.0030, -.0030):
            F.chain([(x + dx * k, y, z - .001, .0036 * k), (x + dx * 1.2 * k, y, z - .009 * k, .0028 * k), (x + dx * 1.5 * k, y, z - .0155 * k, .0012 * k)], .001, tone=0.0)


def ape_jaw(mat):
    F = Flesh((-.064, -.050, -.032), (.056, .016, .020), .00078)
    F.chain([(-.054, .003, -.006, .0160), (-.030, .001, -.0100, .0146), (-.004, -.001, -.0115, .0136), (.020, -.004, -.0115, .0132)], .003, flat=.54)
    F.chain([(.014, -.003, -.0115, .0132), (.029, -.009, -.0112, .0130), (.038, -.019, -.0110, .0128)], .004, flat=.56, side=(.62, .78, 0))
    F.chain([(.034, -.014, -.0110, .0130), (.041, -.027, -.0110, .0126), (.042, -.040, -.0110, .0120)], .004, flat=.60, side=(.97, .24, 0))
    for x, y, k in ((-.0400, .0005, 1.04), (-.0272, -.0005, 1.02), (-.0150, -.0012, .96)):
        molar(F, x, y, .0035, k)
    F.egg((-.0050, -.0018, .0050), (.0040, .0050, .0052), .001, tone=0.95)
    F.egg((-.0050, -.0042, .0095), (.0020, .0020, .0022), .001, tone=0.98)
    F.egg((-.0050, .0008, .0092), (.0020, .0020, .0020), .001, tone=0.98)
    F.chain([(.0040, -.0024, .003, .0044), (.0046, -.0030, .0105, .0022)], .0015, tone=0.95)
    F.chain([(.0150, -.0056, .000, .0050), (.0172, -.0072, .0095, .0040), (.0186, -.0084, .0165, .0015)], .0015, tone=0.95)
    for x, y in ((.0262, -.0120), (.0320, -.0180), (.0358, -.0252)):
        F.chain([(x, y, .000, .0030), (x + .002, y + .001, .0070, .0022)], .001, tone=0.95)
    return F.mesh("apejaw", mat, 1, link=False)


def single(name, mat, kind):
    if kind == "horse":
        F = Flesh((-.020, -.014, -.032), (.020, .014, .022), .0009)
        horse_teeth(F, [0], 0, 0, True)
    else:
        F = Flesh((-.011, -.010, -.020), (.011, .010, .013), .0005)
        molar(F, 0, 0, 0, 1.0, True)
    return F.mesh(name, mat, 1, link=False)


def gompho_tooth(mat):
    """Cheek tooth of the proboscidean Gomphotherium: three rows of blunt cones."""
    F = Flesh((-.095, -.050, -.066), (.095, .050, .074), .0017)
    F.chain([(-.054, 0, 0, .0330), (0, 0, 0, .0355), (.054, 0, 0, .0310)], .006, flat=1.08, tone=0.90)
    for x, k in ((-.053, .95), (0, 1.0), (.050, .92)):
        for y in (-.0175, .0175):
            F.chain([(x, y * 1.12, .014, .0182 * k), (x + .002, y * 1.07, .030, .0150 * k), (x + .003, y * 1.02, .036, .0120 * k)], .003, tone=0.96)
            F.chain([(x + .026, y * .55, .010, .0085), (x + .026, y * .50, .024, .0050)], .004, tone=0.96)
    F.chain([(-.050, 0, -.018, .026), (-.056, 0, -.052, .014)], .008, tone=0.0)
    F.chain([(.030, 0, -.018, .028), (.046, 0, -.056, .015)], .008, tone=0.0)
    return F.mesh("gompho", mat, 1, link=False)


def cannon(name, mat, L=.30, broken=False):
    """Lower leg bone of a cud-chewer with its double pulley."""
    F = Flesh((-.03, -.036, -.030), (L + .03, .036, .030), .0019)
    x0 = L * .42 if broken else 0.0
    F.chain([(x0, 0, 0, .0190 if not broken else .0150), (x0 + (L - x0) * .15, 0, 0, .0165), (x0 + (L - x0) * .5, 0, 0, .0148), (L - .045, 0, 0, .0155), (L - .016, 0, 0, .0195)], .006, flat=1.12)
    for y in (-.0122, .0122):
        F.egg((L, y, 0), (.0170, .0086, .0165), .003)
        F.egg((L, y, 0), (.0192, .0022, .0188), .002)
    if broken:
        F.chain([(x0 - .03, 0, 0, .0090), (x0 + .05, 0, 0, .0060)], .002, cut=True, tone=0.3)
        F.egg((x0 - .004, .010, .010), (.020, .012, .012), .003, cut=True)
    else:
        F.egg((.002, 0, 0), (.0120, .0265, .0185), .008)
    F.chain([(x0 + .02, 0, .0165, .0028), (L - .03, 0, .0168, .0028)], .003, cut=True)
    return F.mesh(name, mat, 1, link=False)


def long_end(mat):
    """The knobby end of a big limb bone, snapped off."""
    F = Flesh((-.040, -.060, -.045), (.215, .060, .045), .0023)
    F.chain([(.010, 0, 0, .0300), (.045, 0, 0, .0235), (.100, 0, 0, .0185), (.190, 0, .002, .0190)], .012, flat=1.05)
    for y in (-.024, .024):
        F.egg((-.002, y, 0), (.0215, .0215, .0235), .008)
    F.egg((.012, 0, .022), (.022, .013, .012), .008, cut=True)
    F.chain([(.215, 0, .002, .0125), (.110, 0, .001, .0085)], .002, cut=True, tone=0.3)
    F.egg((.198, .018, .012), (.030, .016, .014), .003, cut=True)
    return F.mesh("longend", mat, 1, link=False)


def vertebra(mat):
    F = Flesh((-.055, -.075, -.036), (.050, .075, .108), .0021)
    F.chain([(-.026, 0, 0, .0240), (0, 0, 0, .0195), (.026, 0, 0, .0245)], .004)
    F.egg((.034, 0, 0), (.0100, .0190, .0190), .003, cut=True)
    F.chain([(-.012, -.017, .015, .0075), (-.012, -.0135, .036, .0070), (-.012, 0, .044, .0080), (-.012, .0135, .036, .0070), (-.012, .017, .015, .0075)], .005)
    F.chain([(-.006, 0, .046, .0100), (-.020, 0, .072, .0090), (-.032, 0, .097, .0065)], .006, flat=.45)
    for sd in (-1, 1):
        F.chain([(-.008, .017 * sd, .018, .0085), (-.010, .045 * sd, .022, .0062), (-.014, .064 * sd, .024, .0040)], .005)
        F.chain([(.004, .014 * sd, .036, .0065), (.022, .015 * sd, .040, .0045)], .004)
    return F.mesh("vert", mat, 1, link=False)


def ankle(mat):
    """Astragalus: the double-pulley ankle bone of a cud-chewer."""
    F = Flesh((-.036, -.024, -.022), (.036, .024, .022), .0011)
    F.egg((0, 0, 0), (.0190, .0135, .0095), .003)
    for x in (-.0135, .0145):
        for y in (-.0082, .0082):
            F.egg((x, y, 0), (.0140, .0076, .0120), .0035)
    return F.mesh("ankle", mat, 1, link=False)


def rib(name, mat, L=.30, bend=1.5):
    t = np.linspace(0, 1, 40)
    a = bend * (t - .3)
    r = L / bend
    path = np.stack([r * np.sin(a), 0.02 * np.sin(t * 3), r * (1 - np.cos(a)) * .9], -1)
    v, f, uv = tube(path, 1.0, 14, squash=np.stack([.0045 + .003 * np.exp(-t / .12), .0085 + .004 * t - .006 * smooth(.92, 1, t)], -1))
    return mesh_object(name, v, f, mat, link=False)


def splinter(name, mat, rn):
    """A piece of a smashed marrow bone: part of a hollow shaft with jagged ends."""
    R, th, arc, L = rn.uniform(.009, .017), rn.uniform(.0030, .0050), rn.uniform(1.4, 3.6), rn.uniform(.030, .090)
    nu, nv = 12, 9
    a = np.linspace(-arc / 2, arc / 2, nu)
    lo = np.abs(rn.normal(0, .16, nu)) * L + 0.12 * L * np.abs(np.sin(a * rn.uniform(1, 3)))
    hi = L - np.abs(rn.normal(0, .16, nu)) * L - 0.10 * L * np.abs(np.sin(a * rn.uniform(1, 3) + 1))
    t = np.linspace(0, 1, nv)[:, None]
    x = lo * (1 - t) + np.maximum(hi, lo + .1 * L) * t - L / 2
    out = np.stack([x, np.broadcast_to(np.sin(a) * R, x.shape), np.broadcast_to(np.cos(a) * R - R * .6, x.shape)], -1)
    inn = np.stack([x, np.broadcast_to(np.sin(a) * (R - th), x.shape), np.broadcast_to(np.cos(a) * (R - th) - R * .6, x.shape)], -1)
    ring = np.concatenate([out, inn[:, ::-1]], 1)
    m = ring.shape[1]
    i, j = np.meshgrid(np.arange(nv - 1), np.arange(m), indexing="ij")
    q = np.stack([i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j], -1).reshape(-1, 4)
    j = np.arange(nu - 1)
    e = (nv - 1) * m
    caps = np.concatenate([np.stack([j, m - 1 - j, m - 2 - j, j + 1], -1), np.stack([e + j, e + j + 1, e + m - 2 - j, e + m - 1 - j], -1)])
    return mesh_object(name, ring.reshape(-1, 3), np.concatenate([q, caps]), mat, link=False, smooth_shade=False)


# ─── GROUND ─────────────────────────────────────────────────────────────────
B_XY = (11.3, 7.15)
WATER = -1.245
C_XY, D_XY = (6.0, 5.4), (10.4, 12.2)
WAYS = [((0.0, 0.0), C_XY), (C_XY, B_XY), (B_XY, D_XY), (C_XY, D_XY)]
PADS = []  # animals stand on level ground: (x, y, radius)


def xc(y):
    """Centre line of the gully; at b its outer, steep bank lies in the east."""
    return 10.6 + 1.2 * np.cos((y - 11) / 6.5)


def pits(x, y):
    """Where the last flood has filled hollows with gravel and bones (0 to 1)."""
    d = x - xc(y)
    w = 0.32 * fbm(x / 0.55, y / 0.55, 4, seed=71)
    bed = 1 - smooth(0.74, 1.10, np.hypot((y - 8.35) / 1.85, (d - 1.55) / 0.66) + w)
    spill = (1 - smooth(0.62, 1.15, np.abs(y - 8.1) / (0.62 + 0.45 * smooth(1.2, 0.5, d)) + w)) * smooth(1.5, 1.2, d) * smooth(0.20, 0.5, d)
    return np.maximum(bed, spill)


def plain(x, y):
    r = np.hypot(x, y)
    z = 0.26 * fbm(x / 12, y / 12, 4, seed=4) + 0.09 * fbm(x / 2.6, y / 2.6, 4, seed=9)
    d = np.abs(x - xc(y))
    z = z * (0.25 + 0.75 * smooth(2.5, 9, d))
    z += smooth(60, 250, r) * (13 + 30 * (fbm(x / 120, y / 120, 4, 0.45, seed=31) + 0.35))
    return z


def surface(x, y):
    r = np.minimum(np.hypot(x, y), np.hypot(x - B_XY[0], y - B_XY[1]) + 1)
    z = plain(x, y)
    for px, py, pr in PADS:
        w = 1 - smooth(pr * 0.7, pr * 1.6, np.hypot(x - px, y - py))
        z = z * (1 - w) + PAD_Z[(px, py)] * w
    near = 1 - smooth(6, 24, r)
    z = z + near * (0.030 * fbm(x / 0.55, y / 0.55, 4, 0.55, seed=22) + 0.008 * fbm(x / 0.09, y / 0.09, 3, seed=23))
    fade = 1 - smooth(34, 60, np.abs(y - 8))
    wob = 0.16 * fbm(y / 1.3 + 3, x * 0 + 1.7, 3, seed=61) + 0.06 * fbm(y / 0.30, x / 0.30, 3, seed=62)
    d = x - xc(y) + wob
    west = -1.2 * smooth(-4.5, -0.95, d)
    east = -1.2 * smooth(3.5, 0.85, d)
    ramp = 1 - smooth(0.55, 1.25, np.abs(y - 8.1) + 0.35 * fbm(y / 0.5, x / 0.5, 3, seed=72))
    hard = np.interp(d, [0.62, 0.78, 0.94, 1.12, 1.6, 2.10, 2.22, 2.34, 2.50, 2.75, 3.8], [-1.2, -1.04, -0.77, -0.64, -0.49, -0.33, -0.25, -0.03, 0.075, 0.10, 0.0])
    soft = np.interp(d, [0.40, 0.62, 1.12, 1.6, 2.10, 2.22, 2.34, 2.50, 2.75, 3.8], [-1.2, -1.10, -0.68, -0.49, -0.33, -0.25, -0.03, 0.075, 0.10, 0.0])
    cut = hard * (1 - ramp) + soft * ramp
    cb = smooth(3.9, 5.8, y) * smooth(13.4, 11.4, y)
    prof = np.where(d < 0, west, east * (1 - cb) + cut * cb)
    floor = smooth(-1.05, -1.17, prof)
    ch = 0.13 * np.exp(-((d - 0.20 - 0.13 * np.sin(y * 0.9)) / 0.24) ** 2) + 0.36 * np.exp(-((y - 14.2) / 2.0) ** 2) * np.exp(-((d - 0.05) / 0.80) ** 4)
    prof = prof - ch + floor * 0.035 * fbm(x / 0.5, y / 0.5, 4, seed=66)
    pit = pits(x, y) * cb
    prof = prof - 0.03 * pit * smooth(1.0, 1.2, d)
    # Lumps and small slumps in the banks.
    steep = smooth(-0.05, -0.25, prof) * (1 - floor)
    prof = prof + steep * near * (0.050 * fbm(x / 0.33, y / 0.33, 4, 0.6, seed=68) + 0.016 * fbm(x / 0.07, y / 0.07, 3, seed=69))
    z = z + fade * prof
    grav = np.maximum(floor * smooth(-1.6, -0.9, d), pit) * fade
    bare = smooth(-0.20, -0.42, prof) * cb * smooth(0.2, 0.5, d)
    toe = smooth(-0.62, -1.08, prof + 0.30 * fbm(x / 0.9, y / 0.9, 4, seed=75)) * 0.85
    return z, {"silt": np.clip(np.maximum(bare, toe) * fade, 0, 1), "gravel": np.clip(grav, 0, 1), "wet": smooth(WATER + 0.075, WATER - 0.01, z) * fade,
               "soil": np.clip(smooth(-0.42, -0.10, prof), 0, 1)}


P0, P1 = (-3.0, 18.5), (-5.0, 5.0)  # patch around the gully: range of y and of d


def height(x, y):
    z, extra = surface(x, y)
    d = x - xc(y)
    m = np.minimum(np.minimum(y - P0[0], P0[1] - y), np.minimum(d - P1[0], P1[1] - d))
    return z - 0.45 * smooth(0.10, 0.55, m), extra


def h1(x, y):
    return surface(np.asarray(x, float)[None], np.asarray(y, float)[None])[0][0]


def grade(x, y, e=0.05):
    """Upward normal of the ground."""
    gx, gy = (h1(x + e, y) - h1(x - e, y)) / (2 * e), (h1(x, y + e) - h1(x, y - e)) / (2 * e)
    return unit(np.stack([-gx, -gy, np.ones_like(gx)], -1))


def lie(nrm, yaw):
    """Euler angles that lay an instance on a slope and turn it by yaw."""
    c, s_ = np.cos(yaw), np.sin(yaw)
    mx, my = nrm[:, 0] * c + nrm[:, 1] * s_, -nrm[:, 0] * s_ + nrm[:, 1] * c
    return np.stack([np.arcsin(np.clip(-my, -1, 1)), np.arctan2(mx, nrm[:, 2]), yaw], -1)


def ground(g):
    p = g.pos()
    n, m, f = g.noise(p, 0.55, 5, 0.62), g.noise(p, 3.2, 6, 0.66), g.noise(p, 17, 5, 0.72)
    silt, grav, wet, soil = (g.attr(k) for k in ("silt", "gravel", "wet", "soil"))
    # Forest floor: dark soil, broken leaves, dry grass.
    warp = g.vm("ADD", p, g.vm("SCALE", g.vec(m, f, 0), scale=0.10))
    lf1, lf2 = g.voronoi(g.vm("MULTIPLY", warp, (1, 1.7, 1)), 15, out=1), g.voronoi(g.vm("MULTIPLY", warp, (1.7, 1, 1)), 24, out=1)
    tint = g.xyz(lf1)[0] * 0.6 + g.xyz(lf2)[1] * 0.4
    tint = tint * 0.42 + g.xyz(g.voronoi(warp, 58, out=1))[0] * 0.22 + f * 0.42
    c = g.ramp(tint, (0.18, (0.060, 0.036, 0.020)), (0.42, (0.150, 0.092, 0.047)), (0.62, (0.245, 0.160, 0.082)), (0.85, (0.340, 0.245, 0.135)))
    c = g.mix(g.step(0.42, 0.64, m) * 0.62, c, (0.072, 0.046, 0.028))
    grass = g.step(0.50, 0.62, g.noise(p, 0.23, 5, 0.62))
    c = g.mix(grass * 0.55, c, g.mix(f, (0.120, 0.118, 0.040), (0.300, 0.270, 0.120)))
    big = g.noise(p, 0.95, 6, 0.6)
    c = g.mix(g.step(0.54, 0.66, big) * 0.75, c, g.mix(f, (0.052, 0.034, 0.021), (0.120, 0.082, 0.050)))
    c = g.mix(g.step(0.46, 0.33, big) * 0.65, c, g.mix(f, (0.045, 0.062, 0.018), (0.150, 0.165, 0.060)))
    # Earth of steep banks: no leaves stay on it.
    nz = g.xyz(g.geo("True Normal"))[2]
    steep = g.step(0.90, 0.70, nz + (m - 0.5) * 0.16)
    earth = g.mix(g.step(0.30, 0.72, m), (0.070, 0.046, 0.028), (0.190, 0.130, 0.078))
    earth = g.mix(g.step(0.58, 0.72, f) * 0.6, earth, (0.300, 0.250, 0.170))
    c = g.mix(steep, c, earth)
    # Limy silt: thin beds, white nodules, damp at the foot.
    x, y, z = g.xyz(p)
    band = g.noise(g.vec(x * 0.25, y * 0.25, z * 17), 1.0, 5, 0.6)
    s1 = g.mix(g.step(0.30, 0.72, m * 0.55 + band * 0.45), (0.130, 0.117, 0.074), (0.305, 0.280, 0.190))
    s1 = g.mix(g.step(0.48, 0.72, f) * 0.50, s1, (0.105, 0.090, 0.056))
    s1 = g.mix(g.step(0.655, 0.690, g.noise(p, 21, 3, 0.5)) * 0.60, s1, (0.480, 0.455, 0.360))
    s1 = g.mix(g.step(-0.75, -1.18, z) * 0.45, s1, (0.085, 0.076, 0.050))
    c = g.mix(silt * g.step(0.10, 0.60, silt + (m - 0.5) * 0.9), c, s1)
    # Flood sand and fine gravel: every grain its own colour.
    gr1, gr2 = g.xyz(g.voronoi(p, 95, out=1))[0], g.xyz(g.voronoi(p, 260, out=1))[1]
    s2 = g.ramp(gr1 * 0.45 + gr2 * 0.30 + n * 0.25, (0.20, (0.055, 0.050, 0.041)), (0.42, (0.135, 0.120, 0.095)), (0.62, (0.215, 0.193, 0.152)), (0.86, (0.360, 0.335, 0.275)))
    s2 = g.mix(g.step(0.42, 0.62, m) * 0.45, s2, (0.150, 0.125, 0.085))
    gm = grav * g.step(0.15, 0.62, grav + (m - 0.5) * 0.70)
    c = g.mix(gm, c, s2)
    c = g.mix(wet * 0.62, c, g.vm("MULTIPLY", c, (0.32, 0.29, 0.24)))
    grain = g.voronoi(p, 95) * gm * (1 - steep * 0.7)
    leafy = g.voronoi(g.vm("MULTIPLY", warp, (1, 1.7, 1)), 15) * (1 - gm) * (1 - silt) * (1 - steep)
    return g.bsdf(c, 0.94 - wet * 0.55, g.bump(m * 0.45 + f * 0.45 + band * 0.25 * silt - grain * 0.30 + leafy * 0.40, 0.85, 0.030), Specular_IOR_Level=0.30)


def pebble_look(g):
    """Marble, quartz and granite: the rocks around the Pasalar basin."""
    p, r = g.coord("Object"), g.rand()
    o = g.vm("ADD", p, g.vm("SCALE", g.vec(r, r, r), scale=37.0))
    n, m = g.noise(o, 1.4, 7, 0.62, 0.8), g.noise(o, 9, 5, 0.7)
    marble = g.mix(g.step(0.44, 0.56, n), (0.44, 0.435, 0.415), (0.68, 0.665, 0.62))
    quartz = g.mix(n, (0.44, 0.36, 0.26), (0.62, 0.55, 0.44))
    granite = g.mix(g.step(0.50, 0.56, m), g.mix(n, (0.30, 0.235, 0.190), (0.42, 0.355, 0.30)), (0.060, 0.056, 0.052))
    dark = g.mix(n, (0.095, 0.092, 0.080), (0.205, 0.190, 0.160))
    c = g.mix(g.step(0.330, 0.331, r), marble, quartz)
    c = g.mix(g.step(0.560, 0.561, r), c, granite)
    c = g.mix(g.step(0.760, 0.761, r), c, dark)
    z = g.xyz(g.pos())[2]
    w = g.step(WATER + 0.035, WATER, z)
    c = g.mix(0.42 + 0.35 * w, c, g.vm("MULTIPLY", c, (0.36, 0.33, 0.27)))
    return g.bsdf(c, 0.80 - 0.50 * w, g.bump(n * 0.5 + m * 0.3, 0.4, 0.06), Specular_IOR_Level=0.35)


def water_look(g):
    p = g.pos()
    r = g.noise(g.vm("MULTIPLY", p, (1.0, 0.45, 1)), 9.0, 3, 0.5) + 0.5 * g.noise(p, 26, 2, 0.5)
    nrm = g.bump(r, 0.16, 0.02)
    fr = g.node("ShaderNodeFresnel")
    g.put(fr.inputs["IOR"], 1.33)
    g.put(fr.inputs["Normal"], nrm)
    tr, gl = g.node("ShaderNodeBsdfTransparent"), g.node("ShaderNodeBsdfGlossy")
    g.put(tr.inputs[0], (0.80, 0.84, 0.74))
    g.put(gl.inputs["Roughness"], 0.03)
    g.put(gl.inputs["Normal"], nrm)
    return g.mix_shader(g.m("MINIMUM", V(g, fr.outputs[0]) * 1.5, 1.0), tr.outputs[0], gl.outputs[0])


def dry_leaf(g):
    r = g.rand()
    p = g.coord("Object")
    n = g.noise(p, 30, 5, 0.65)
    c = g.ramp(r, (0.05, (0.088, 0.048, 0.026)), (0.26, (0.190, 0.108, 0.050)), (0.48, (0.330, 0.200, 0.092)), (0.66, (0.250, 0.128, 0.056)), (0.84, (0.440, 0.330, 0.170)), (0.97, (0.260, 0.255, 0.085)))
    c = g.mix(g.step(0.45, 0.70, n) * 0.45, c, g.vm("SCALE", c, scale=0.50))
    tr = g.node("ShaderNodeBsdfTranslucent")
    g.put(tr.inputs[0], c)
    return g.mix_shader(0.18, g.bsdf(c, 0.68, Specular_IOR_Level=0.30), tr.outputs[0])


GROUND, BONE = material("ground", ground), material("bone", bone_look)
PEBBLE, WATERM, DRY = material("pebble", pebble_look), material("water", water_look), material("dry", dry_leaf)
GRASS = foliage("grass", (0.085, 0.092, 0.028), (0.330, 0.285, 0.125), 0.30, 1.2)

HERO, NAG1, NAG2, BOAR = (-0.8, 6.6), (-4.3, 5.3), (-5.6, 11.4), (11.55, 15.5)
PADS = [(*HERO, 1.5), (*NAG1, 1.1), (*NAG2, 1.1)]
PAD_Z = {(px, py): float(plain(np.array([[px]]), np.array([[py]]))[0, 0]) for px, py, _ in PADS}

polar_terrain("ground", height, GROUND, r0=0.22, r1=420, nr=arg("nr", 480), nt=arg("nt", 1260))


def spaced(lo, hi, c, fine, coarse, grow_=0.045):
    """Sample positions, dense around c, wider with distance."""
    out = [c]
    for sg, end in ((1, hi), (-1, lo)):
        q, st, row = c, fine, []
        while (end - q) * sg > st:
            q += st * sg
            row.append(q)
            if abs(q - c) > 1.9:
                st = min(coarse, st * (1 + grow_))
        row.append(end)
        out = out + row
    return np.unique(out)


ys, ds = spaced(*P0, 7.6, arg("fine", 0.012), 0.07), spaced(*P1, 0.55, arg("fine", 0.012), 0.06)
Y, D = np.meshgrid(ys, ds, indexing="ij")
X = xc(Y) + D
Z, extra = surface(X, Y)
rim = np.minimum(np.minimum(Y - P0[0], P0[1] - Y), np.minimum(D - P1[0], P1[1] - D))
Z = Z - 0.035 * smooth(0.25, 0.0, rim)
i, j = np.meshgrid(np.arange(len(ys) - 1), np.arange(len(ds) - 1), indexing="ij")
m = len(ds)
mesh_object("gully", np.stack([X, Y, Z], -1).reshape(-1, 3), np.stack([i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j], -1).reshape(-1, 4), GROUND, attrs={k: v.ravel() for k, v in extra.items()})
yy = np.linspace(-26, 42, 90)
wv = np.stack([np.stack([xc(yy) + q, yy, np.full_like(yy, WATER)], -1) for q in (-1.5, 1.35)], 1).reshape(-1, 3)
k = np.arange(len(yy) - 1) * 2
mesh_object("water", wv, np.stack([k, k + 1, k + 3, k + 2], -1), WATERM)
log("ground", len(ys), len(ds))

# ─── PLANTS ─────────────────────────────────────────────────────────────────
trees = collection("tree", [
    tree("t0", 1, [BARK, LEAF_A], r0=0.32, bole=1.5, crown=(0.4, 0, 5.9, 5.2, 4.9, 4.1), clumps=27, size=(1.0, 1.8), points=6200, step=0.17, kill=0.27, dens=2.5),
    tree("t1", 2, [BARK, LEAF_B], r0=0.36, bole=2.2, crown=(0.4, 0, 8.4, 5.2, 5.0, 5.2), clumps=30, size=(1.1, 1.9), points=7000, step=0.18, kill=0.28, dens=2.5),
    tree("t2", 3, [BARK, LEAF_B], r0=0.16, bole=1.1, crown=(0, 0.3, 4.2, 2.7, 2.7, 2.9), clumps=14, size=(0.7, 1.2), points=2900, step=0.16, kill=0.26, dens=2.0),
    tree("t3", 4, [BARK, LEAF_C], r0=0.25, bole=0.9, crown=(-0.4, 0.3, 5.1, 4.2, 4.2, 3.6), clumps=20, size=(0.9, 1.5), points=4300, step=0.17, kill=0.27, dens=1.8),
    tree("t4", 5, [BARK, LEAF_A], r0=0.24, bole=3.6, crown=(0.7, 0, 9.4, 3.2, 3.2, 3.8), clumps=17, size=(0.9, 1.6), points=4200, step=0.18, kill=0.28, dens=2.4),
    tree("t5", 6, [BARK, LEAF_C], r0=0.27, bole=2.0, crown=(0, 0.5, 7.2, 4.7, 4.3, 4.0), clumps=22, size=(0.9, 1.6), points=4600, step=0.18, kill=0.28, dens=1.5, keep=0.5)])
shrubs = collection("shrub", [
    tree("s0", 11, [BARK, LEAF_A], r0=0.030, bole=0.10, crown=(0.1, 0, 0.72, 1.05, 0.90, 0.85), clumps=9, size=(0.24, 0.44), points=900, step=0.07, kill=0.115, dens=1.7, leaf=0.080, wide=0.040, L=0.24, lean=0.1, roots=0),
    tree("s1", 12, [BARK, LEAF_B], r0=0.040, bole=0.14, crown=(0, 0.1, 1.20, 1.15, 1.30, 1.45), clumps=11, size=(0.30, 0.56), points=1200, step=0.09, kill=0.145, dens=1.7, leaf=0.090, wide=0.042, L=0.28, lean=0.15, roots=0),
    tree("s2", 13, [BARK, LEAF_C], r0=0.024, bole=0.08, crown=(0, 0, 0.48, 0.80, 0.70, 0.55), clumps=8, size=(0.18, 0.34), points=700, step=0.06, kill=0.10, dens=1.7, leaf=0.052, wide=0.026, L=0.18, lean=0.1, roots=0)])


def seedling(name, seed, mat, H=0.34, stems=5, leaf=0.075, wide=0.036):
    rn, B = np.random.default_rng(seed), Batch()
    a = rn.uniform(0, 6.28, stems)
    d = unit(np.stack([np.cos(a) * .42, np.sin(a) * .42, np.ones(stems)], -1) + rn.normal(0, .12, (stems, 3)))
    shoots(B, rn, np.stack([np.cos(a) * .03, np.sin(a) * .03, np.full(stems, -.02)], -1), d, H * rn.uniform(.6, 1.15, stems), 9, leaf, wide, 0.1, twig=.0022)
    return B.build(name, [BARK, mat], link=False)


def grass_tuft(name, seed, n, L, spread, w=0.0052, droop=.45):
    rn, B = np.random.default_rng(seed), Batch()
    a = rn.uniform(0, 6.28, n)
    q = rn.uniform(0, 1, n) ** .5 * spread
    d = np.stack([np.cos(a) * (.18 + q * 4), np.sin(a) * (.18 + q * 4), np.ones(n)], -1) + rn.normal(0, .16, (n, 3))
    blades(B, np.stack([np.cos(a) * q, np.sin(a) * q, np.full(n, -.02)], -1), d, L * rn.uniform(.45, 1.1, n), w, droop * rn.uniform(.4, 1.5, n), 5, mat=0, tone=rn.normal(0.05, .34, n))
    return B.build(name, [GRASS], link=False)


herbs = collection("herb", [seedling("h0", 1, LEAF_B), seedling("h1", 2, LEAF_A, 0.22, 7, 0.055, 0.032), seedling("h2", 3, LEAF_B, 0.55, 4, 0.095, 0.042), seedling("h3", 4, LEAF_C, 0.30, 6, 0.045, 0.020)])
grasses = collection("grass", [grass_tuft("g0", 1, 90, .34, .05), grass_tuft("g1", 2, 130, .24, .08), grass_tuft("g2", 3, 70, .50, .05, .0060, .55), grass_tuft("g3", 4, 60, .16, .06)])


def curled(name, seed, L=0.085, W=0.045):
    rn = np.random.default_rng(seed)
    t, u = np.meshgrid(np.linspace(0, 1, 7), np.linspace(-1, 1, 5), indexing="ij")
    w = W * .5 * np.sin(np.pi * (0.04 + 0.93 * t ** 0.85)) ** .8
    k1, k2, tw = rn.uniform(-.35, .9), rn.uniform(.2, 1.3), rn.uniform(-.9, .9)
    y, z = u * w * (1 - .25 * k2 * u ** 2), np.abs(u) ** 1.6 * w * k2 * .8 + k1 * L * (t - .5) ** 2
    z = z + tw * u * w * (t - .4)
    v = np.stack([(t - .5) * L, y, z - z.min() + .001], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(6), np.arange(4), indexing="ij")
    return mesh_object(name, v, np.stack([i * 5 + j, i * 5 + j + 1, (i + 1) * 5 + j + 1, (i + 1) * 5 + j], -1).reshape(-1, 4), DRY, link=False)


def twig_piece(name, seed, L):
    rn, B = np.random.default_rng(seed), Batch()
    n = 12
    t = np.linspace(0, 1, n)
    q = np.stack([(t - .5) * L, .06 * L * np.sin(t * 5 + seed), .02 * L * np.sin(t * 7)], -1)
    v, f, uv = tube(q, L * .012 * (1.3 - t), 7)
    B.add(v, f, uv)
    for k in (4, 7):
        e = q[k] + unit(np.array([.8, rn.choice([-1, 1]) * .7, .2])) * L * rn.uniform(.18, .32)
        v, f, uv = tube([q[k], (q[k] + e) / 2 + [0, 0, .01 * L], e], [L * .008, L * .006, L * .003], 6)
        B.add(v, f, uv)
    return B.build(name, [BARK], link=False)


litter = collection("litter", [curled(f"l{i}", 20 + i, L, W) for i, (L, W) in enumerate([(.085, .045), (.070, .042), (.100, .046), (.060, .030), (.090, .055), (.075, .034), (.110, .050)])])
sticks_ = collection("stick", [twig_piece(f"k{i}", 40 + i, L) for i, L in enumerate([.35, .55, .8])])
stones = rock_variants(7, PEBBLE, seed=5, detail=2, angular=0.18, prefix="peb")
boulders = rock_variants(4, PEBBLE, seed=9, detail=4, angular=0.55, prefix="boulder")
log("plants")

# ─── THE TREE OF THE APES ───────────────────────────────────────────────────
APE_Y = 0.0
main_limb = crom([(4.62, 9.75, 2.55), (4.35, 9.35, 3.35), (3.85, 8.85, 3.92), (3.20, 8.42, 4.18), (2.45, 8.12, 4.27), (1.74, 7.90, 4.66), (1.22, 7.76, 5.45)], 26)  # the end points up into the crown, or the twigs turn back in a hook
stem = crom([(4.75, 9.95, -0.45), (4.72, 9.88, 0.5), (4.62, 9.75, 1.5), (4.62, 9.75, 2.55), (4.80, 9.95, 3.6), (4.85, 10.15, 4.6)], 24)
limb2 = crom([(4.70, 9.83, 3.1), (5.30, 9.55, 3.9), (6.1, 9.3, 4.6), (6.8, 9.2, 5.3)], 14)
o0 = np.array([4.75, 9.95, 0.0])
seed_pts = np.concatenate([stem, main_limb[1:], limb2[1:]]) - o0
k0 = int(np.abs(stem[:, 2] - 2.55).argmin())
k1 = int(np.abs(stem[:, 2] - 3.1).argmin())
n0, n1 = len(stem), len(main_limb) - 1
par0 = np.concatenate([np.arange(n0) - 1, [k0], n0 + np.arange(n1 - 1), [k1], n0 + n1 + np.arange(len(limb2) - 2)])
clear = [(*(np.array(q) - o0), r) for q, r in (((3.25, 8.45, 4.62), 0.85), ((3.95, 8.95, 4.35), 0.80), ((2.6, 8.15, 4.62), 0.80), ((3.3, 7.6, 4.3), 0.75), ((2.7, 7.2, 4.1), 0.8), ((3.9, 8.1, 4.0), 0.7), ((3.1, 8.3, 3.7), 0.5), ((2.3, 6.4, 3.5), 0.8))]
sun_, view_ = np.array(SD), unit(np.array([3.4, 8.6, 3.05]))
for c_ in (np.array([3.05, 8.35, 4.65]), np.array([3.90, 8.90, 4.40])):
    clear += [(*(c_ + sun_ * t - o0), 0.85) for t in (1.1, 2.2, 3.3, 4.4, 5.5, 6.6)] + [(*(c_ + view_ * t - o0), 0.70 + 0.10 * t) for t in (1.1, 2.1, 3.1, 4.2, 5.4)]
apetree = tree("apetree", 21, [BARK, LEAF_B], r0=0.31, bole=2.4, crown=(0.2, 0.2, 7.1, 5.0, 4.6, 3.6), clumps=27, size=(0.9, 1.6), points=6400, step=0.17, kill=0.27, dens=2.4, seeds=(seed_pts, par0), avoid=clear,
               block=np.arange(n0 - 1, n0 + int(n1 * 0.74)))
bpy.context.scene.collection.objects.link(apetree)
apetree.location = (o0[0], o0[1], float(h1([o0[0]], [o0[1]])[0]))
APE_Z = apetree.location[2]
log("ape tree")

# ─── WHERE THINGS STAND ─────────────────────────────────────────────────────
#        x      y     kind turn scale
NEAR = [(-7.4, -5.6, 0, 0.6, 1.05), (2.9, -5.6, 1, 2.0, 0.95), (8.4, -4.9, 3, 0.3, 1.0), (-14.6, 3.6, 1, 1.0, 1.0), (-12.4, 11.8, 0, 3.6, 1.0), (-9.0, 17.4, 5, 0.0, 1.1), (-3.4, 15.6, 1, 4.4, 1.05),
        (1.4, 17.5, 0, 2.2, 1.0), (17.4, 5.2, 0, 5.0, 1.0), (15.9, 9.9, 4, 1.0, 0.95), (17.8, 14.6, 1, 0.4, 1.0), (15.2, -1.8, 5, 2.5, 1.0), (-2.4, -11.2, 1, 5.5, 1.1), (-13.6, -2.6, 3, 1.4, 1.1),
        (-7.6, 13.6, 2, 0.4, 1.0), (-0.6, 13.2, 2, 2.4, 0.9), (13.9, 20.5, 0, 1.9, 1.0), (3.2, 24.5, 3, 0.2, 1.1), (5.6, -10.5, 0, 3.0, 1.05), (12.2, -8.4, 1, 1.1, 0.95), (-9.8, -11.6, 5, 4.0, 1.1), (-10.6, 7.3, 2, 5.2, 0.85), (-2.7, -5.2, 4, 1.7, 1.0)]


def grid_points(rng, rmin, rmax, gap, jit=0.42):
    n = int(rmax / gap) + 2
    q = np.stack(np.meshgrid(np.arange(-n, n + 1), np.arange(-n, n + 1), indexing="ij"), -1).reshape(-1, 2).astype(float)
    q[:, 0] += 0.5 * (q[:, 1] % 2)
    q = (q + rng.uniform(-jit, jit, q.shape)) * [gap, gap * 0.87]
    r = np.hypot(q[:, 0], q[:, 1])
    return q[(r > rmin) & (r < rmax)]


def free(q, trees_xy, dist):
    ok = np.ones(len(q), bool)
    for x, y in trees_xy:
        ok &= np.hypot(q[:, 0] - x, q[:, 1] - y) > dist
    return ok


near = np.array(NEAR)
inner = grid_points(rng, 15, 62, 6.0)
g_ = np.abs(inner[:, 0] - xc(inner[:, 1]))
yaw_ = np.degrees(np.arctan2(inner[:, 0], inner[:, 1]))
r_ = np.hypot(inner[:, 0], inner[:, 1])
inner = inner[free(inner, near[:, :2], 5.0) & (g_ > 3.4) & free(inner, [B_XY, C_XY, D_XY], 5.0) & ~((yaw_ > 13) & (yaw_ < 29) & (r_ < 46)) & (rng.uniform(0, 1, len(inner)) < 0.55 + 1.5 * (fbm(inner[:, 0] / 17, inner[:, 1] / 17, 3, seed=88) + 0.25))]
outer = np.concatenate([grid_points(rng, 62, 150, 7.4), grid_points(rng, 150, 400, 13.0)])
Q = np.concatenate([near[:, :2], inner, outer])
kind = np.concatenate([near[:, 2], rng.choice(6, len(Q) - len(near), p=[0.27, 0.23, 0.14, 0.15, 0.13, 0.08])]).astype(int)
turn_ = np.concatenate([near[:, 3], rng.uniform(0, 6.28, len(Q) - len(near))])
size_ = np.concatenate([near[:, 4], rng.uniform(0.78, 1.2, len(Q) - len(near)) * np.where(np.hypot(*Q[len(near):].T) > 150, 1.35, 1.0)])
tilt = rng.normal(0, 0.030, (len(Q), 2))
scatter("wood", trees, np.stack([Q[:, 0], Q[:, 1], h1(Q[:, 0], Q[:, 1]) - 0.04], -1), np.concatenate([tilt, turn_[:, None]], 1), size_, kind)
log("trees", len(Q))


def on_path(x, y, w=1.0):
    """The ways between the standpoints stay open."""
    near_ = np.full(np.shape(x), 99.0)
    for (ax, ay), (bx, by) in WAYS:
        t = np.clip(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1)
        near_ = np.minimum(near_, np.hypot(x - ax - t * (bx - ax), y - ay - t * (by - ay)))
    return near_ < w


def strew(name, col, x, y, scale, idx, dz=0.0, slope=True, yaw=None):
    yaw = rng.uniform(0, 6.283, len(x)) if yaw is None else yaw
    e = lie(grade(x, y), yaw) if slope else np.stack([rng.normal(0, .06, len(x)), rng.normal(0, .06, len(x)), yaw], -1)
    scatter(name, col, np.stack([x, y, h1(x, y) + dz], -1), e, scale, idx)


animals_xy = [(*HERO, 1.7), (*NAG1, 1.3), (*NAG2, 1.3), (*BOAR, 1.2)]


def open_spot(x, y, near_b=2.6, path=1.1):
    ok = (np.hypot(x, y) > 2.2) & (np.hypot(x - B_XY[0], y - B_XY[1]) > near_b) & ~on_path(x, y, path)
    for ax, ay in (C_XY, D_XY):
        ok &= np.hypot(x - ax, y - ay) > 1.7
    for ax, ay, ar in animals_xy:
        ok &= np.hypot(x - ax, y - ay) > ar
    return ok


# Shrubs: around the trunks and in thickets at the edge of the glade.
n = 2600
r, a = 5.0 + 72 * rng.uniform(0, 1, n) ** 0.75, rng.uniform(0, 6.283, n)
x, y = r * np.cos(a), r * np.sin(a)
d = x - xc(y)
thick = fbm(x / 6.5, y / 6.5, 3, seed=90) + 0.30 * smooth(9, 17, r)
view = (np.degrees(np.arctan2(x, y)) > -60) & (np.degrees(np.arctan2(x, y)) < 62) & (r < 11.5)
k = (thick > 0.17) & open_spot(x, y, 4.0, 1.9) & ((d < -4.6) | (d > 3.6)) & ~view
x, y = x[k], y[k]
strew("shrubs", shrubs, x, y, rng.uniform(0.7, 1.45, len(x)), rng.choice(3, len(x), p=[.42, .30, .28]), -0.03, False)
hx = np.array([[-6.2, -2.6, 0, 1.0], [-4.9, -4.4, 2, 1.1], [4.9, -3.2, 0, 1.0], [-8.6, 4.4, 1, .9], [15.0, 7.7, 2, 1.0], [14.9, 11.9, 0, 1.0], [6.6, 11.6, 2, 1.2], [-3.2, 12.4, 1, 1.0], [1.9, 12.8, 0, 1.2], [7.5, 14.4, 0, .9], [14.6, 3.9, 0, .9], [-7.9, 10.4, 0, 1.1]])
strew("shrub2", shrubs, hx[:, 0], hx[:, 1], hx[:, 3], hx[:, 2].astype(int), -0.03, False)

# Grass in patches, seedlings everywhere.
n = 9000
r, a = 1.6 + 60 * rng.uniform(0, 1, n) ** 1.35, rng.uniform(0, 6.283, n)
x, y = r * np.cos(a), r * np.sin(a)
d = x - xc(y)
k = (fbm(x / 3.4, y / 3.4, 3, seed=95) + 0.25 * fbm(x / 0.8, y / 0.8, 2, seed=96) + 0.10 * (np.abs(d + 3) < 1.7) > 0.10) & open_spot(x, y, 1.6, 0.8) & ((d < -1.75) | (d > 2.75))
x, y = x[k], y[k]
strew("grass", grasses, x, y, rng.uniform(0.65, 1.35, len(x)), rng.choice(4, len(x), p=[.32, .30, .16, .22]), 0, False)
n = 5200
r, a = 1.7 + 55 * rng.uniform(0, 1, n) ** 1.2, rng.uniform(0, 6.283, n)
x, y = r * np.cos(a), r * np.sin(a)
d = x - xc(y)
k = (fbm(x / 4.1, y / 4.1, 3, seed=97) + 0.08 * (np.abs(d + 2.8) < 1.6) > 0.05) & open_spot(x, y, 1.8, 0.9) & ((d < -1.6) | (d > 2.7))
x, y = x[k], y[k]
strew("herbs", herbs, x, y, rng.uniform(0.6, 1.3, len(x)), rng.choice(4, len(x), p=[.3, .3, .15, .25]), 0, False)

# Dry leaves, twigs and a few stones.
n = arg("leaves", 85000)
r, a = 0.10 + 17 * rng.uniform(0, 1, n) ** 0.78, rng.uniform(0, 6.283, n)
x, y = r * np.cos(a), r * np.sin(a)
k = rng.uniform(0, 1, n) < np.clip(0.50 + 1.3 * fbm(x / 1.3, y / 1.3, 4, seed=99) + 1.5 * fbm(x / 5.0, y / 5.0, 3, seed=119), 0.04, 1)
x, y = x[k], y[k]
nb = 30000
yb, db = rng.uniform(0.5, 15.5, nb), rng.uniform(-6, 5.5, nb)
k = rng.uniform(0, 1, nb) < np.where(db > 2.5, 0.9, smooth(-0.9, -2.6, db) * 0.95 + 0.05) * np.clip(0.55 + 1.7 * fbm(db / 0.8, yb / 0.8, 4, seed=103), 0.04, 1)
x, y = np.concatenate([x, xc(yb[k]) + db[k]]), np.concatenate([y, yb[k]])
d = x - xc(y)
k = (d < -1.4) | (d > 2.45) | (rng.uniform(0, 1, len(x)) < 0.10)
x, y = x[k], y[k]
k = h1(x, y) > WATER + 0.01
x, y = x[k], y[k]
strew("leaves", litter, x, y, rng.uniform(0.50, 1.08, len(x)), rng.integers(0, 7, len(x)), 0.002)
log("leaves", len(x))
n = 1300
r, a = 1.2 + 24 * rng.uniform(0, 1, n) ** 0.8, rng.uniform(0, 6.283, n)
x, y = r * np.cos(a), r * np.sin(a)
k = np.hypot(x - 12.8, y - 7.8) > 1.6
x, y, n = x[k], y[k], int(k.sum())
strew("twigs", sticks_, x, y, np.exp(rng.normal(-0.35, 0.45, n)), rng.choice(3, n, p=[.5, .35, .15]), 0.008)
n = 60
r, a = 3.2 + 30 * rng.uniform(0, 1, n), rng.uniform(0, 6.283, n)
x, y = r * np.cos(a), r * np.sin(a)
k = open_spot(x, y, 2.2, 1.0)
strew("boulders", boulders, x[k], y[k], rng.uniform(0.03, 0.085, k.sum()), rng.integers(0, 4, k.sum()), -0.02, False)

# Close ground of c and d: drifts of leaves, bits of wood, stones washed out of the bank, a few more tufts.
def around(c_, n, r1, gap, seed):
    q_, a_ = r1 * rng.uniform(0, 1, n) ** 0.6, rng.uniform(0, 6.283, n)
    px, py = c_[0] + q_ * np.cos(a_), c_[1] + q_ * np.sin(a_)
    k_ = (fbm(px / gap, py / gap, 4, seed=seed) > rng.uniform(-0.35, 0.40, n)) & (h1(px, py) > WATER + 0.02)
    return px[k_], py[k_]


for tag, c_, n, r1 in (("c", C_XY, 9000, 5.0), ("d", D_XY, 2200, 3.2)):
    x, y = around(c_, n, r1, 0.9, 131)
    strew("drift" + tag, litter, x, y, rng.uniform(0.40, 1.0, len(x)), rng.integers(0, 7, len(x)), 0.004)
    x, y = around(c_, 260, r1, 0.7, 133)
    strew("bits" + tag, sticks_, x, y, rng.uniform(0.10, 0.38, len(x)), rng.choice(3, len(x)), 0.004)
    x, y = around(c_, 1500 if tag == "d" else 220, r1, 0.5, 135)
    strew("grit" + tag, stones, x, y, np.exp(rng.normal(math.log(0.0065), 0.6, len(x))).clip(0.002, 0.034), rng.integers(0, 7, len(x)), 0.0)
    x, y = around(c_, 150 if tag == "c" else 60, r1 + 1, 1.3, 137)
    k = open_spot(x, y, 2.6, 0.8)
    strew("tufts" + tag, grasses, x[k], y[k], rng.uniform(0.5, 1.1, int(k.sum())), rng.integers(0, 4, int(k.sum())), 0, False)

# A fallen trunk beside the way, with snapped branches.
B = Batch()
t = np.linspace(0, 1, 60)
lx, ly = 4.1 + 1.7 * t + 0.14 * np.sin(t * 6), -1.9 + 3.9 * t
lr = 0.180 - 0.085 * t + 0.018 * fbm(t * 9, t * 0 + 3.3, 3, seed=140)
lz = np.convolve(np.pad(h1(lx, ly), 12, mode="edge"), np.ones(25) / 25, "valid") + lr * 0.72
v, f, uv = tube(np.stack([lx, ly, lz], -1), lr, 40)
v = v + 0.016 * np.stack([fbm(v[:, 0] * 5, v[:, 2] * 9 + v[:, 1] * 9, 4, seed=141 + i_) for i_ in range(3)], -1)
B.add(v, f, uv)
for s_, dx, dy, dz, r0 in ((.34, .42, .30, .34, .046), (.63, -.12, .42, .52, .036), (.86, .50, .22, .16, .030)):
    k = int(s_ * 59)
    a0 = np.array([lx[k], ly[k], lz[k]])
    w = np.linspace(0, 1, 14)
    q = a0 + np.outer(w, [dx, dy, dz]) + np.stack([0.05 * np.sin(w * 6), 0.04 * np.cos(w * 7) - .04, 0.05 * np.sin(w * 4)], -1)
    v, f, uv = tube(q, r0 * (1.25 - 0.65 * w), 12)
    B.add(v, f, uv)
B.build("log", [BARK])


def fruit_look(g):
    """Hard-shelled fruits: some still in a green husk, most brown."""
    r, p = g.rand(), g.coord("Object")
    n = g.noise(p, 4, 5, 0.65)
    c = g.ramp(r, (0.10, (0.150, 0.170, 0.045)), (0.32, (0.290, 0.215, 0.070)), (0.55, (0.255, 0.120, 0.045)), (0.80, (0.130, 0.062, 0.030)))
    c = g.mix(g.step(0.45, 0.72, n) * 0.6, c, g.vm("SCALE", c, scale=0.42))
    return g.bsdf(c, 0.50, g.bump(n, 0.5, 0.15), Specular_IOR_Level=0.35)


fruits = rock_variants(4, material("fruit", fruit_look), seed=51, detail=3, angular=0.05, prefix="fruit")
n = 170
fx = np.concatenate([rng.normal(5.45, 0.22, 70), rng.uniform(1.5, 9.0, n - 70)])
fy = np.concatenate([rng.normal(7.75, 0.19, 70), rng.uniform(6.6, 13.0, n - 70)])
strew("fruits", fruits, fx, fy, rng.uniform(0.026, 0.040, n), rng.integers(0, 4, n), 0.022, False)

# Gravel of the stream.
PIECE_XY = [(float(xc(q)) + d_, q) for q, d_ in ((8.00, 1.06), (7.92, 1.02), (8.08, 1.04), (7.42, 1.10), (8.62, 0.98), (8.55, 1.42), (7.18, 1.56), (9.22, 1.32), (7.68, 1.52), (8.05, 1.02), (13.0, 1.10), (13.06, 1.13), (12.95, 1.05))]
n = arg("pebbles", 60000)
yb = np.where(rng.uniform(0, 1, n) < 0.72, rng.normal(7.9, 1.5, n), np.where(rng.uniform(0, 1, n) < 0.5, rng.normal(12.9, 1.3, n), rng.uniform(-3, 18, n)))
db = rng.uniform(-1.75, 2.3, n)
x, y = xc(yb) + db, yb
g_ = surface(x[None], y[None])[1]["gravel"][0]
k = (rng.uniform(0, 1, n) < g_ * np.clip(0.50 + 1.6 * fbm(x / 0.6, y / 0.6, 3, seed=101), 0.05, 1)) & free(np.stack([x, y], -1), PIECE_XY, 0.075)
x, y = x[k], y[k]
sc = np.exp(rng.normal(math.log(0.0068), 0.62, len(x))).clip(0.0025, 0.045)
strew("pebbles", stones, x, y, sc, rng.integers(0, 7, len(x)), 0.0)
log("pebbles", len(x))
n = 90
yb, db = rng.uniform(-8, 24, n), rng.normal(-0.2, 0.9, n)
k = np.hypot(xc(yb) + db - B_XY[0], yb - B_XY[1]) > 0.9
strew("cobbles", boulders, (xc(yb) + db)[k], yb[k], rng.uniform(0.035, 0.115, k.sum()), rng.integers(0, 4, k.sum()), -0.012, False)

# Roots that hang out of the cut bank.
B = Batch()
for i in range(46):
    yb = rng.uniform(4.9, 11.6)
    d0 = rng.uniform(2.30, 2.55)
    t = np.linspace(0, 1, 16)
    L, sw, ph = rng.uniform(0.18, 0.75), rng.normal(0, 0.30), rng.uniform(0, 6)
    dd = d0 + 0.10 - (0.22 + 0.20 * L) * t ** 0.7 + 0.03 * np.sin(t * 8 + ph)
    yy = yb + sw * t + 0.05 * np.sin(t * 7 + ph)
    x = xc(yy) + dd
    z = np.minimum(h1(np.full(16, xc(yb) + 2.62), np.full(16, yb))[0] - 0.07 - L * 0.62 * t ** 1.25 + 0.02 * np.sin(t * 9 + ph), 9)
    r0 = rng.choice([0.005, 0.009, 0.016, 0.028], p=[.4, .33, .20, .07])
    z = np.maximum(z, h1(x, yy) + r0 * 0.4)
    v, f, uv = tube(np.stack([x, yy, z], -1), r0 * (1.1 - 0.85 * t) + 0.0012, 7)
    B.add(v, f, uv)
B.build("roots", [BARK])
log("gully")

# ─── BONES: washed together, half buried ────────────────────────────────────
def lay(ob, y, d, yaw, tilt=0.0, roll=0.0, dz=0.0, scale=1.0):
    """Puts a piece on the sloping bed; yaw in degrees within the slope, tilt lifts the nose, roll turns it about its own length."""
    if ob.name not in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.link(ob)
    x = float(xc(np.array(y)) + d)
    up = grade(np.array([x]), np.array([float(y)]), 0.16)[0]
    e1 = unit(np.array([1.0, 0, 0]) - up * up[0])
    base = np.stack([e1, np.cross(up, e1), up], 1)
    M = base @ turn(yaw, tilt, roll) * scale
    at = np.array([x, y, float(h1([x], [y])[0])]) + up * dz
    ob.matrix_world = mathutils.Matrix([[*map(float, M[k]), float(at[k])] for k in range(3)] + [[0, 0, 0, 1]])
    return at


import mathutils  # noqa
PIECES = []


def piece(ob, y, d, yaw, tilt=0.0, roll=0.0, dz=0.0, scale=1.0):
    PIECES.append((float(xc(np.array(y)) + d), y))
    return lay(ob, y, d, yaw, tilt, roll, dz, scale)


JAW = piece(horse_jaw(BONE), 8.00, 1.10, 122, 2, -8, 0.050)
APEJAW = piece(ape_jaw(BONE), 7.42, 1.14, 100, 3, -14, 0.024)
TOOTH = piece(gompho_tooth(BONE), 13.0, 1.10, 160, 4, 24, 0.036, 1.08)
piece(cannon("cannon0", BONE), 8.55, 1.46, 112, 3, 50, 0.014)
piece(cannon("cannon1", BONE, .28, True), 7.18, 1.60, 68, 3, 10, 0.014)
piece(long_end(BONE), 9.22, 1.36, 205, 7, 25, 0.026)
piece(vertebra(BONE), 7.68, 1.56, 30, 6, 74, 0.034)
piece(ankle(BONE), 7.66, 0.98, 80, 0, 15, 0.014)
piece(rib("rib0", BONE, .34, 1.5), 8.12, 1.78, 95, 2, 80, 0.014)
piece(rib("rib1", BONE, .27, 1.1), 9.00, 1.84, 60, -3, 95, 0.010)
piece(rib("rib2", BONE, .22, 1.3), 7.95, 0.74, 160, 2, 85, 0.010)
piece(cannon("cannon2", BONE, .26, True), 8.45, 0.66, 20, 2, 120, 0.014)
PIECES = np.array(PIECES)
rn = np.random.default_rng(77)
frag = collection("frag", [splinter(f"f{i}", BONE, rn) for i in range(9)] + [single(f"th{i}", BONE, "horse") for i in range(1)] + [single("ta", BONE, "ape")])
chips = rock_variants(5, BONE, seed=31, detail=1, angular=0.9, prefix="chip")
n = 900
yb, db = rng.normal(8.2, 0.95, n), rng.normal(1.42, 0.42, n)
x = xc(yb) + db
k = (pits(x, yb) > 0.5) & (db > 0.45) & free(np.stack([x, yb], -1), PIECES, 0.07)
x, yb = x[k][:230], yb[k][:230]
n = len(x)
ix = rng.choice(11, n, p=[.082] * 9 + [.112, .15])
e = lie(grade(x, yb), rng.choice([0, 1.5], n) + rng.normal(0, .6, n))
e[:, 0] += rng.normal(0, .5, n)
scatter("frags", frag, np.stack([x, yb, h1(x, yb) + 0.005], -1), e, rng.uniform(0.6, 1.15, n), ix)
n = 6000
yb, db = np.where(rng.uniform(0, 1, n) < .7, rng.normal(8.2, 1.1, n), rng.uniform(4, 12, n)), rng.uniform(-1.2, 2.2, n)
x = xc(yb) + db
k = rng.uniform(0, 1, n) < pits(x, yb) + 0.10 * surface(x[None], yb[None])[1]["gravel"][0]
x, yb = x[k], yb[k]
n = len(x)
sc = np.exp(rng.normal(math.log(0.0062), 0.45, n)).clip(0.002, 0.018)[:, None] * [1.6, 0.8, 0.55]
scatter("chips", chips, np.stack([x, yb, h1(x, yb) + 0.002], -1), lie(grade(x, yb), rng.uniform(0, 6.28, n)), sc, rng.integers(0, 5, n))
log("bones", n)

# ─── ANIMALS ────────────────────────────────────────────────────────────────
D = math.radians


def stand(name, parts, xy, yaw, scale=1.0, dz=0.0):
    return group(name, parts, (xy[0], xy[1], float(h1([xy[0]], [xy[1]])[0]) + dz), D(yaw), scale)


def again(parts, tag):
    """The same body once more, for an animal far away."""
    out = []
    for p_ in parts:
        o = bpy.data.objects.new(p_.name + tag, p_.data)
        bpy.context.scene.collection.objects.link(o)
        out.append(o)
    return out


gi = giraffid("gi", [GIR, EYE], look=arg("look", 38))
stand("hero", gi, HERO, 170)
stand("hero2", again(gi, "x"), (-14.5, 21.5), 35, 0.93)
an = anchithere("an", [ANC, EYE], look=22)
stand("nag1", an, NAG1, 205)
stand("nag2", anchithere("ao", [ANC, EYE], look=-10, nod=-52, step=(-0.06, 0.08, 0.09, -0.05), graze=0.35, seed=3), NAG2, 20, 0.96)
stand("boar", listriodon("li", [PIG, EYE, TUSK], look=-20), BOAR, 215)


def limb_top(s):
    """Point on the upper side of the limb and its direction (degrees), s from 0 at the trunk to 1."""
    q = crom(main_limb, 101)
    i = int(s * 100)
    t = q[min(i + 3, 100)] - q[max(i - 3, 0)]
    return q[i], math.degrees(math.atan2(t[1], t[0])), math.degrees(math.atan2(t[2], math.hypot(t[0], t[1])))


APE_AT = []
for nm, pose, s_, back, lk, off in (("ape1", "walk", 0.60, 0, 42, 0.0), ("ape2", "sit", 0.36, 0, 28, 0.0)):
    q, yw, pt = limb_top(s_)
    APE_AT.append([round(float(v), 2) for v in (q[0], q[1], q[2] + APE_Z + 0.4)])
    group(nm, ape(nm + "m", [APE, EYE], pose, look=lk, seed=len(nm + pose)), (q[0], q[1], q[2] + APE_Z + 0.085 + off), D(yw), 1.0, -D(pt * 0.8))
log("animals")

# ─── LIGHT ──────────────────────────────────────────────────────────────────
sky_world(SUN_AZ, SUN_EL, strength=arg("sky", 0.21), clouds=0.45, cloud_scale=0.5, seed=2.0, dust=1.5, horizon_haze=0.75)
add_sun(SUN_AZ, SUN_EL, arg("sun", 5.8), (1, 0.92, 0.77))

NODES = {k: (*q, round(float(h1([q[0]], [q[1]])[0]) + 1.65, 3), 0) for k, q in (("a", (0.0, 0.0)), ("b", B_XY), ("c", C_XY), ("d", D_XY))}
log({k: tuple(round(float(v), 3) for v in n) for k, n in NODES.items()})
log("faces", sum(len(m_.polygons) for m_ in bpy.data.meshes) / 1e6, "biggest", sorted(((len(m_.polygons), m_.name) for m_ in bpy.data.meshes), reverse=True)[:9])
log("jaw", [round(float(v), 2) for v in JAW], "ape jaw", [round(float(v), 2) for v in APEJAW], "tooth", [round(float(v), 2) for v in TOOTH], "apes", APE_AT)
render(NODES, "neogene", exposure=arg("ev", 0.55), look="AgX - Medium High Contrast", bounces=5)
