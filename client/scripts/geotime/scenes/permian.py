# Middle to Late Permian: a humid coastal thicket with thin coals beside a shallow carbonate sea,
# Hazro near Diyarbakir, Turkiye (Kas and Gomaniibrik Formations), about 265-255 million years ago.
# SCALE: 1 unit = 10 cm. The visitor is shrunk ten times: a 15 cm Glossopteris leaf is as long as the visitor is tall.
# Numbers from the literature
#   Glossopteris anatolica (Archangelsky & Wagner 1983): leaf 15 cm or more x 4 cm, midrib up to 4 mm made of 5-6 strands,
#     side veins arch away within 4-5 mm and reach the margin at 65-80 degrees; meshes 1.5-2 x 1 mm near the midrib, longer outside; blunt, slightly notched tip.
#   Lobatannularia heianensis (Kawasaki, specimen in Brussels): at each joint two opposite fans of fused, round-tipped leaves, about 2.5-3 cm.
#   Gigantopterid leaves up to 26 x 13 cm; climbers on Pecopteris tree ferns, with hooks (Seyfullah 2014, Shu 2025).
#   Branchiosaurid of Hazro (Fortuny 2015): skull 27.6 mm long, 34 mm wide behind, eyes 8.3 mm apart, humerus 14.7 mm, 101 mm without tail.
#   Wagner 1962: leaves in two thin beds above a thin coal, roots reach below coal and leaf beds.
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa

reset()
SUN_AZ, SUN_EL = 104, 43
SD = sun_dir(SUN_AZ, SUN_EL)


def air(g, view):
    z = g.xyz(view)[2]
    return g.ramp(g.step(-0.35, 0.60, z), (0.0, (0.36, 0.40, 0.28)), (0.36, (0.66, 0.72, 0.64)), (1.0, (0.62, 0.74, 0.84)))


HAZE.update(color=air, density=arg("haze", 0.0070), sun=SD, glow=(1.22, 1.06, 0.78), strength=0.78)
from plants import *  # noqa  (materials read HAZE)
from creatures import *  # noqa

rng = np.random.default_rng(21)
NODE_XY = {"a": (0.0, 0.0), "b": (12.5, 11.2), "c": (3.5, -5.3), "d": (6.95, 6.25)}
SEA = -3.82                                  # level of the lagoon; the swamp pools stand at 0
PEAT0, PEAT1, LEAF1, LEAF2 = -2.85, -2.15, -1.22, -0.34   # layers in the bank


# ─── GROUND ─────────────────────────────────────────────────────────────────
def sw(x, y):
    """s: towards the sea, w: along the shore."""
    return 0.883 * x + 0.469 * y, -0.469 * x + 0.883 * y


def xy(s, w):
    return 0.883 * s - 0.469 * w, 0.469 * s + 0.883 * w


def edge(w):
    return 11.9 + 1.0 * np.sin(w / 7.3 + 0.9) + 0.42 * np.sin(w / 2.7 + 2.0) + 0.14 * np.sin(w / 0.93)


def warp(w):
    return 0.13 * np.sin(w / 5.1 + 0.4) + 0.05 * np.sin(w / 1.9)


def land(x, y):
    r = np.hypot(x, y)
    s, w = sw(x, y)
    z = 0.32 + 0.32 * fbm(x / 19, y / 19, 3, seed=4) * smooth(4, 14, r) + 0.18 * fbm(x / 4.3, y / 4.3, 4, 0.5, seed=9) * smooth(0.5, 4, r)
    z -= 0.95 * smooth(0.06, 0.36, fbm(x / 13 + 7, y / 13, 2, seed=14)) * smooth(9, 16, r) * smooth(5, 0, s)
    z -= 1.0 * smooth(1.15, 0.45, ((x - 7.2) / 4.3) ** 2 + ((y + 1.5) / 3.3) ** 2)
    z -= 0.9 * smooth(1.15, 0.45, ((x + 1.4) / 3.4) ** 2 + ((y - 9.6) / 2.2) ** 2)
    z += 0.34 * np.exp(-((s - (edge(w) - 2.6)) / 1.9) ** 2)
    z += 1.12 * np.exp(-((x - 0.10) / 1.60) ** 2 - ((y - 4.05) / np.where(y < 4.05, 1.05, 1.5)) ** 2)
    z += smooth(45, 170, r) * (2.6 * fbm(x / 60, y / 60, 3, seed=17) + 1.6)
    z += (1 - smooth(14, 40, r)) * (0.050 * fbm(x / 0.9, y / 0.9, 4, 0.55, seed=22) + 0.012 * (1 - smooth(4, 12, r)) * fbm(x / 0.16, y / 0.16, 3, 0.6, seed=26))
    top = z
    # A small gully drains the thicket to the shore; it is also the way from a to b.
    q, p = 0.745 * x + 0.667 * y, 0.667 * x - 0.745 * y + 0.30 * np.sin((0.745 * x + 0.667 * y) * 0.62)
    floor = np.interp(q, [0, 3, 4, 6, 8, 10, 12, 14, 16, 22], [0.34, 0.28, 0.06, -0.60, -1.28, -2.0, -2.72, -3.28, -3.58, -3.8])
    kd = np.exp(-((q - 9.4) / 2.3) ** 2)              # around standpoint d the gully is a small basin with steep cut walls
    wd = 0.95 + 0.045 * np.clip(q, 0, 18) + 0.62 * kd
    on = smooth(2.2, 3.6, q) * (1 - smooth(wd * (0.45 + 0.38 * kd), wd * (1.75 - 0.53 * kd), np.abs(p) + 0.18 * fbm(x / 1.3, y / 1.3, 3, seed=28)))
    z = z + (np.minimum(floor + 0.05 * fbm(x / 0.7, y / 0.7, 3, seed=29), z) - z) * on
    return z, top


def flat(x, y):
    """Lime mud in front of the bank, sinking slowly under the lagoon."""
    s, w = sw(x, y)
    d = s - edge(w)
    rb = np.hypot(x - NODE_XY["b"][0], y - NODE_XY["b"][1])
    z = -3.54 - 0.036 * np.clip(d, 0, 9) - 0.009 * np.clip(d - 9, 0, 500) + 0.11 * fbm(x / 5.5, y / 5.5, 3, seed=41)
    ph = (s * 0.90 + w * 0.42) / 0.66 + 1.7 * fbm(x / 4, y / 4, 3, seed=42)
    rip = (1 - np.abs(np.sin(ph * np.pi))) ** 1.5 - 0.35
    z += 0.055 * rip * smooth(-0.30, 0.12, fbm(x / 6 + 3, y / 6, 2, seed=43)) * smooth(1.0, 3.0, d) * (1 - smooth(16, 40, rb))
    z += 0.008 * fbm(x / 0.14, y / 0.14, 3, 0.6, seed=44) * (1 - smooth(4, 10, rb))
    z += smooth(30, 80, rb) * 1.55 * smooth(0.16, 0.42, fbm(x / 46 + 1.7, y / 30, 3, seed=45))     # low bars far out
    return z - 1.8 * smooth(0.2, -1.6, d)


def ground(x, y):
    s, w = sw(x, y)
    return np.where(s < edge(w), land(x, y)[0], flat(x, y))


def h1(x, y):
    return ground(np.asarray(x, float)[None], np.asarray(y, float)[None])[0]


def land_mesh(x, y):
    z, top = land(x, y)
    s, w = sw(x, y)
    e = edge(w)
    return z - 4.0 * smooth(e - 0.60, e - 0.20, s) - 30 * smooth(e + 0.2, e + 6, s), {"cut": np.clip((top - z) / 0.55, 0, 1), "lev": z + warp(w)}


def face(w, z, zt, zf):
    """How far the bank stands out in front of the edge line at height z."""
    f = np.clip((z - zf) / np.maximum(zt - zf, 0.05), 0, 1)
    k = np.clip((zt - zf) / 3.2, 0, 1)
    lev = z + warp(w)
    g = lambda c, s: np.exp(-((lev - c) / s) ** 2)
    o = 0.95 * (1 - f) ** 1.7 + k * (0.15 * smooth(PEAT0 - 0.05, PEAT0 + 0.08, lev) * smooth(PEAT1 + 0.05, PEAT1 - 0.06, lev) - 0.13 * g(PEAT1 + 0.17, 0.13)
                                     + 0.06 * g(LEAF1, 0.045) + 0.06 * g(LEAF2, 0.045) - 0.05 * g(LEAF1 - 0.16, 0.10) - 0.05 * g(LEAF2 - 0.16, 0.10) + 0.12 * smooth(0.90, 1.0, f))
    o += k * (0.26 * fbm(w / 1.25, z / 1.1, 3, seed=71) + 0.085 * fbm(w / 0.30, z / 0.17, 3, seed=72) + 0.012 * np.sin(lev * 46 + 4 * fbm(w / 2, z / 2, 2, seed=73)))
    o -= k * 0.20 * smooth(0.45, 0.85, ridged(w / 2.1, z * 0 + 0.3, 2, seed=74)) * (1 - f * 0.7)
    return o


def bank_z(w):
    e = edge(w)
    return land(*xy(e - 0.05, w))[0], flat(*xy(e + 1.0, w)) - 0.04


def bank_point(w, z, out=0.0):
    w, z = np.atleast_1d(np.asarray(w, float)), np.atleast_1d(np.asarray(z, float))
    zt, zf = (v[0] for v in bank_z(w[None]))
    x, y = xy(edge(w) + face(w[None], z[None], zt[None], zf[None])[0] + out, w)
    return np.stack([x, y, z], -1)


def layers(g, lev, p):
    """Colour and roughness of the cut: root clay, peat, laminated mud with two leaf beds, soil."""
    x, y, z = g.xyz(p)
    n, f = g.noise(p, 1.1, 8, 0.62), g.noise(p, 13, 6, 0.7)
    lam = g.noise(g.vec(x * 0.5, y * 0.5, lev * 9.0), 1.6, 6, 0.65)
    fib = g.noise(g.vec(x * 1.8, y * 1.8, lev * 17.0), 1.8, 6, 0.7)
    l2 = lev + (n - 0.5) * 0.10
    clay = g.mix(g.step(0.32, 0.68, n), (0.100, 0.096, 0.076), (0.205, 0.195, 0.158))
    mud = g.mix(g.step(0.34, 0.66, lam), (0.088, 0.088, 0.084), (0.225, 0.218, 0.200))
    peat = g.mix(g.step(0.36, 0.68, fib), (0.0085, 0.0062, 0.0046), (0.062, 0.040, 0.024))
    soil = g.mix(g.step(0.35, 0.68, f), (0.045, 0.031, 0.020), (0.125, 0.088, 0.055))
    c = g.mix(g.step(PEAT0 - 0.03, PEAT0 + 0.03, l2), clay, peat)
    c = g.mix(g.step(PEAT1 - 0.03, PEAT1 + 0.03, l2), c, mud)
    for k in (LEAF1, LEAF2):
        d = g.m("ABSOLUTE", l2 - k)
        c = g.mix(g.step(0.085, 0.03, d) * g.step(0.42, 0.58, g.noise(g.vec(x * 1.1, y * 1.1, lev * 30.0), 2.2, 4, 0.6)) * 0.92, c, (0.050, 0.026, 0.012))
    c = g.mix(g.step(0.0, 0.16, l2), c, soil)
    rust = g.step(0.56, 0.72, g.noise(g.vec(x * 2.4, y * 2.4, z * 0.35), 1.5, 5, 0.6)) * g.step(PEAT0 - 0.7, PEAT0, lev) * g.step(0.3, -0.6, lev)
    c = g.mix(rust * 0.38, c, (0.30, 0.135, 0.045))
    return c, lam * 0.5 + f * 0.30 + fib * 0.35 * g.step(PEAT0, PEAT0 + 0.1, l2) * g.step(PEAT1 + 0.1, PEAT1, l2)


def mudmat(g):
    p = g.pos()
    x, y, z = g.xyz(p)
    n, m, f = g.noise(p, 0.55, 9, 0.62), g.noise(p, 3.1, 8, 0.66), g.noise(p, 19, 6, 0.72)
    c = g.mix(g.step(0.32, 0.68, n), (0.026, 0.020, 0.014), (0.078, 0.060, 0.041))
    c = g.mix(g.step(0.48, 0.72, m) * 0.55, c, (0.135, 0.105, 0.070))
    c = g.mix(g.step(0.56, 0.70, f) * 0.45, c, (0.20, 0.150, 0.090))      # crumbs of rotten leaf
    c = g.mix(g.step(0.42, 0.30, f) * 0.6, c, (0.012, 0.009, 0.006))
    film = g.step(0.53, 0.66, g.noise(p, 0.42, 9, 0.68))
    c = g.mix(film * 0.55, c, g.mix(m, (0.030, 0.042, 0.012), (0.090, 0.110, 0.028)))
    wet = g.step(0.40, 0.03, z + (m - 0.5) * 0.22)
    c = g.mix(wet * 0.62, c, (0.013, 0.010, 0.0075))
    cut = g.step(0.25, 0.75, g.attr("cut") + (n - 0.5) * 0.5)
    lc, lh = layers(g, g.attr("lev"), p)
    floor = g.step(0.80, 0.93, g.xyz(g.geo("True Normal"))[2] + (m - 0.5) * 0.12)
    silt = g.mix(g.step(0.30, 0.70, n), (0.070, 0.058, 0.043), (0.185, 0.160, 0.125))
    silt = g.mix(g.step(0.52, 0.70, f) * 0.5, silt, (0.035, 0.024, 0.015))
    silt = g.mix(g.step(0.55, 0.75, m) * 0.4, silt, (0.26, 0.235, 0.195))
    c = g.mix(cut, c, g.mix(floor * 0.92, lc, silt))
    return g.bsdf(c, 0.92 - wet * 0.52 + cut * wet * 0.30, g.bump(n * 0.25 + m * 0.45 + f * 0.50 + lh * cut * 0.4, 0.85, 0.045), Specular_IOR_Level=0.30)


def bankmat(g):
    c, h = layers(g, g.attr("lev"), g.pos())
    z = g.xyz(g.pos())[2]
    damp = g.step(-2.3, -3.4, z)
    return g.bsdf(g.mix(damp * 0.45, c, (0.055, 0.050, 0.038)), 0.86 - damp * 0.36, g.bump(h, 0.9, 0.050), Specular_IOR_Level=0.32)


def limemat(g):
    p = g.pos()
    x, y, z = g.xyz(p)
    n, m, f = g.noise(p, 0.35, 9, 0.62), g.noise(p, 2.4, 8, 0.66), g.noise(p, 24, 6, 0.74)
    c = g.mix(g.step(0.30, 0.70, n), (0.265, 0.240, 0.182), (0.43, 0.400, 0.318))
    c = g.mix(g.step(0.50, 0.75, m) * 0.40, c, (0.205, 0.183, 0.135))
    c = g.mix(g.step(0.60, 0.70, f) * 0.55, c, (0.62, 0.590, 0.505))      # grains of broken algae and shell
    c = g.mix(g.step(0.38, 0.28, f) * 0.45, c, (0.130, 0.107, 0.075))
    c = g.mix(g.attr("fan") * 0.72, c, g.mix(m, (0.085, 0.070, 0.050), (0.215, 0.185, 0.140)))
    film = g.step(0.56, 0.68, g.noise(p, 0.22, 9, 0.68))
    c = g.mix(film * 0.42, c, (0.235, 0.235, 0.105))
    wet = g.step(SEA + 0.24, SEA + 0.03, z + (m - 0.5) * 0.08)
    c = g.mix(wet * 0.45, c, (0.125, 0.112, 0.082))
    q = g.vec(x * 0.95 + (g.noise(p, 1.3, 3) - 0.5) * 1.1, y * 0.95 + (g.noise(p, 1.7, 3) - 0.5) * 1.1, 0)
    net = g.step(0.16, 0.0, g.voronoi(q, 1.6, "DISTANCE_TO_EDGE"))         # light gathered by the ripples of the water
    c = g.vm("SCALE", c, scale=1 + g.step(SEA - 0.04, SEA - 0.22, z) * (net * 0.75 - 0.12))
    return g.bsdf(c, 0.88 - wet * 0.62, g.bump(n * 0.2 + m * 0.35 + f * 0.45, 0.6, 0.030), Specular_IOR_Level=0.40)


def lagoon(g):
    """Clear water over the flats; the colour of suspended lime takes over with depth."""
    p = g.pos()
    d = g.attr("depth")
    n = g.noise(p, 0.5, 6, 0.6)
    c = g.ramp(g.step(0.0, 3.6, d + (n - 0.5) * 0.25), (0.0, (0.27, 0.300, 0.235)), (0.12, (0.235, 0.335, 0.275)), (0.30, (0.165, 0.330, 0.290)), (0.62, (0.065, 0.225, 0.225)), (1.0, (0.028, 0.130, 0.155)))
    near = g.step(60, 5, V(g, g.node("ShaderNodeCameraData").outputs["View Distance"]))
    rip = g.bump(g.noise(g.vm("MULTIPLY", p, (0.8, 1.5, 1)), 1.5, 5, 0.55), 0.10 + near * 0.05, 0.06)
    tr, df, gl, fr = (g.node("ShaderNode" + k) for k in ("BsdfTransparent", "BsdfDiffuse", "BsdfGlossy", "Fresnel"))
    g.put(tr.inputs[0], (0.86, 0.95, 0.92))
    g.put(df.inputs[0], c)
    gl.inputs["Roughness"].default_value = 0.06
    g.put(gl.inputs["Normal"], rip)
    g.put(fr.inputs["Normal"], rip)
    fr.inputs["IOR"].default_value = 1.33
    a = 1 - g.m("EXPONENT", d * -1.25)
    return g.mix_shader(g.m("MINIMUM", V(g, fr.outputs[0]), 0.80), g.mix_shader(a, tr.outputs[0], df.outputs[0]), gl.outputs[0])


def poolmat(g):
    p = g.pos()
    film = g.step(0.58, 0.72, g.noise(p, 0.9, 9, 0.66))
    c = g.mix(film * 0.5, (0.0085, 0.0075, 0.0048), (0.070, 0.074, 0.028))
    return g.bsdf(c, g.m("ADD", 0.025, film * 0.30), g.bump(g.noise(p, 1.4, 4, 0.5), 0.045, 0.03), Specular_IOR_Level=0.65)


MUD = material("mud", mudmat)
polar_terrain("land", land_mesh, MUD, r0=0.16, r1=1500, nr=arg("nr", 860), nt=arg("nt", 1500))


def flat_mesh(x, y):
    q, p = 0.745 * x + 0.667 * y, 0.667 * x - 0.745 * y
    fan = smooth(11, 14, q) * (1 - smooth(16, 22, q)) * (1 - smooth(0.6, 2.4, np.abs(p + 0.3) + 0.8 * fbm(x / 1.6, y / 1.6, 3, seed=47)))
    return flat(x, y), {"fan": fan}


polar_terrain("limeflat", flat_mesh, material("lime", limemat), r0=0.16, r1=6000, nr=560, nt=1200, center=NODE_XY["b"])
polar_terrain("lagoon", lambda x, y: (np.full_like(x, SEA), {"depth": SEA - flat(x, y)}), material("lagoon", lagoon), r0=0.5, r1=9000, nr=220, nt=500, center=NODE_XY["b"])

# The bank: rows from the lip on top, down the face, to the foot on the flat.
ww = 4.0 + 2.5 * np.sinh(np.linspace(-4.3, 4.3, 1250))
zt, zf = (v[0] for v in bank_z(ww[None]))
lip = np.linspace(-1.25, 0, 14)
LX = [xy(edge(ww) + d, ww) for d in lip]
rows = [np.stack([x, y, land(x[None], y[None])[0][0] + 0.03 * smooth(-1.25, -0.8, d) - 0.05 * (d < -1.2)], -1) for (x, y), d in zip(LX, lip)]
lipz = rows[-1][:, 2]
for f in np.linspace(0, 1, 170)[1:]:
    z = lipz + (zf - lipz) * f
    x, y = xy(edge(ww) + face(ww[None], z[None], lipz[None], zf[None])[0] * smooth(0, 0.05, f), ww)
    rows.append(np.stack([x, y, z], -1))
for d in np.linspace(0, 1.3, 10)[1:]:
    x, y = xy(edge(ww) + face(ww[None], zf[None], lipz[None], zf[None])[0] + d, ww)
    rows.append(np.stack([x, y, np.minimum(zf + 0.03, flat(x[None], y[None])[0] + 0.05 - 0.14 * d / 1.3)], -1))
BV = np.stack(rows)
i, j = np.meshgrid(np.arange(len(rows) - 1), np.arange(len(ww) - 1), indexing="ij")
m = len(ww)
mesh_object("bank", BV.reshape(-1, 3), np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1], -1).reshape(-1, 4), material("bankmat", bankmat),
            attrs={"lev": (BV[..., 2] + warp(ww)[None]).ravel()})


def sheet(name, cx, cy, rx, ry, mat, n=48):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    v = np.concatenate([[[cx, cy, 0]], np.stack([cx + rx * np.cos(a), cy + ry * np.sin(a), 0 * a], -1)])
    k = np.arange(n)
    mesh_object(name, v, np.stack([0 * k, 1 + k, 1 + (k + 1) % n], -1), mat)


POOL = material("pool", poolmat)
sheet("pool1", 7.2, -1.5, 4.5, 3.5, POOL)
sheet("pool2", -1.4, 9.6, 3.7, 2.5, POOL)
c = [xy(s, w) for s, w in ((2.0, -420), (2.0, 420), (-420, 420), (-420, -420))]
mesh_object("pools", [[x, y, 0] for x, y in c], np.array([[0, 1, 2, 3]]), POOL)
log("ground")


# ─── LEAVES ─────────────────────────────────────────────────────────────────
S2 = 1.05  # distance between the side veins of the gigantopterid leaf, cm


def outline(kind, t):
    """Half width along the leaf, 0..1."""
    if kind == "glos":
        lo = 0.05 + 0.95 * np.sin(np.clip(t / 0.52, 0, 1) * np.pi / 2) ** 1.25
        return lo * np.sqrt(np.clip(1 - np.clip((t - 0.70) / 0.30, 0, 1) ** 2.3, 0, 1))
    if kind == "gig":
        lo = 0.07 + 0.93 * np.sin(np.clip(t / 0.38, 0, 1) * np.pi / 2) ** 0.80
        return lo * (1 - np.clip((t - 0.38) / 0.62, 0, 1) ** 1.75) ** 0.92
    lo = 0.10 + 0.90 * np.sin(np.clip(t / 0.30, 0, 1) * np.pi / 2)
    return lo * np.sqrt(np.clip(1 - np.clip((t - 0.80) / 0.20, 0, 1) ** 2.2, 0, 1))


def frames(along, up):
    """Rotation matrices with the columns across, along, up."""
    a = unit(np.asarray(along, float).reshape(-1, 3))
    n = np.broadcast_to(np.asarray(up, float).reshape(-1, 3), a.shape)
    n = unit(n - (n * a).sum(-1, keepdims=True) * a + 1e-6)
    return np.stack([np.cross(a, n), a, n], -1)


def leaves(B, kind, base, R, L, W, rng, bend=0.6, fold=0.25, wave=0.05, twist=0.0, tone=0.0, mat=0, nu=5, nv=9, drape=None, lift=0.0, curl=0.0):
    """Any number of leaves at once. drape: height function on which they lie."""
    base = np.asarray(base, float).reshape(-1, 3)
    N = len(base)
    L, W, bend, fold, wave, twist, lift, curl = (np.broadcast_to(np.asarray(q, float), (N,))[:, None, None] for q in (L, W, bend, fold, wave, twist, lift, curl))
    t = 1 - (1 - np.linspace(0, 1, nv)) ** 1.25
    u = np.linspace(-1, 1, nu)
    U, T = np.meshgrid(u, t)
    X = U * outline(kind, t)[:, None]
    x = X[None] * W / 2
    s = T[None] * L
    if kind == "gig" and nv > 60:
        x = x * (1 + 0.028 * np.cos(2 * np.pi * (s * 10 - np.abs(x) * 7.2) / S2) * smooth(0.6, 1.0, np.abs(U))[None])
    ph = rng.uniform(0, 6.28, (N, 1, 1))
    ang = -bend * t[None, :, None] ** 1.25
    dt = np.diff(t, prepend=0)[None, :, None]
    cy, cz = np.cumsum(np.cos(ang) * dt, 1) * L, np.cumsum(np.sin(ang) * dt, 1) * L
    z = fold * np.abs(x) + wave * W * (np.sin(T[None] * 8.0 + ph + np.sign(U)[None] * 1.3) + 0.5 * np.sin(T[None] * 17 + ph * 2 + U[None])) * np.abs(X)[None] ** 1.6
    if kind == "gig":  # the blade bulges up between the side veins
        psi = s * 10 - np.abs(x) * 7.2 - (np.abs(x) * 10) ** 2 * 0.055
        z = z + 0.0145 * (0.5 - 0.5 * np.cos(2 * np.pi * psi / S2)) * smooth(0.0, 0.22, np.abs(U))[None] * (1 - 0.6 * np.abs(U))[None]
    if kind == "glos":
        cy = cy - 0.035 * L * smooth(0.90, 1.0, T)[None] * np.exp(-(U / 0.30) ** 2)[None]
    tw = twist * T[None]
    xr, zr = x * np.cos(tw) - z * np.sin(tw), x * np.sin(tw) + z * np.cos(tw)
    a, b, c = xr, cy - np.sin(ang) * zr, cz + np.cos(ang) * zr
    P = base[:, None, None, :] + a[..., None] * R[:, None, None, :, 0] + b[..., None] * R[:, None, None, :, 1] + c[..., None] * R[:, None, None, :, 2]
    if drape is not None:
        P[..., 2] = drape(P[..., 0], P[..., 1]) + lift + c + curl * ((T[None] - 0.45) ** 2 * L * 0.9 + X[None] ** 2 * W * 0.30)
    i, j = np.meshgrid(np.arange(nv - 1), np.arange(nu - 1), indexing="ij")
    q = np.stack([i * nu + j, i * nu + j + 1, (i + 1) * nu + j + 1, (i + 1) * nu + j], -1).reshape(-1, 4)
    f = (np.arange(N)[:, None, None] * nu * nv + q[None]).reshape(-1, 4)
    uv = np.stack([x * 10, np.broadcast_to(s, x.shape) * 10], -1).reshape(-1, 2)
    B.add(P.reshape(-1, 3), f, uv, mat=mat, tone=np.repeat(np.broadcast_to(np.asarray(tone, float), (N,)), nu * nv), t=np.tile(T.ravel(), N), edge=np.tile(np.abs(U).ravel(), N))


def cells(g, a, b, rnd):
    n = g.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE", voronoi_dimensions="2D")
    g.put(n.inputs["Vector"], g.vec(a, b, 0))
    n.inputs["Scale"].default_value, n.inputs["Randomness"].default_value = 1.0, rnd
    return V(g, n.outputs["Distance"])


def veins(g, kind):
    """(net, midrib, relief) from the leaf coordinates in centimetres."""
    x, y, _ = g.xyz(g.coord("UV"))
    t, ax = g.attr("t"), g.m("ABSOLUTE", x)
    dist = V(g, g.node("ShaderNodeCameraData").outputs["View Distance"])
    if kind == "glos":
        rib = 0.20 - 0.155 * t
        out = g.m("MAXIMUM", ax - rib * 0.55, 0.0)
        psi = y - ax * 0.36 - (1 - g.m("EXPONENT", out * -4.6)) * 0.55     # veins leave steeply, arch away and run at about 70 degrees
        e = cells(g, psi / 0.115, g.m("LOGARITHM", 1 + out * 1.5, 2.71828) * 3.6, 0.62)
        net = g.step(0.21, 0.07, e) * g.step(18, 6, dist)
        mid = g.step(rib * 1.12, rib * 0.86, ax)
        strand = g.m("COSINE", x / rib * 8.6) * 0.5 + 0.5
        return net * (1 - mid), mid, net * 0.35 * (1 - mid) + mid * (0.75 + strand * 0.35)
    if kind == "gig":
        rib = 0.17 - 0.125 * t
        psi = y - ax * 0.72 - ax * ax * 0.055
        d = g.m("ABSOLUTE", g.m("FRACT", psi / S2) - 0.5)                    # 0.5 on a side vein, 0 half way
        sec = g.step(0.440, 0.480, d)
        ter = g.m("ABSOLUTE", g.m("FRACT", (ax * 1.23 - (0.5 - d) * 0.95) / 0.30) - 0.5)
        ter = g.step(0.40, 0.475, ter) * 0.75
        fine = g.step(0.16, 0.03, cells(g, psi / 0.125, ax / 0.125, 0.85)) * 0.55
        mid = g.step(rib * 1.12, rib * 0.82, ax)
        net = g.m("MAXIMUM", sec, g.m("MAXIMUM", ter, fine) * g.step(18, 6, dist))
        return net * (1 - mid), mid, g.m("MAXIMUM", net * 0.55, mid)
    rib = 0.10 - 0.06 * t
    d = g.m("ABSOLUTE", g.m("FRACT", (y - ax * 0.12) / 0.11) - 0.5)
    mid = g.step(rib * 1.1, rib * 0.8, ax)
    net = g.step(0.33, 0.47, d) * 0.8 * g.step(18, 6, dist)
    return net * (1 - mid), mid, g.m("MAXIMUM", net * 0.4, mid)


LIVING = ((0.0, (0.030, 0.019, 0.011)), (0.20, (0.115, 0.066, 0.030)), (0.36, (0.235, 0.165, 0.050)), (0.50, (0.050, 0.078, 0.021)), (0.74, (0.098, 0.150, 0.035)), (1.0, (0.225, 0.280, 0.075)))


def veined(name, kind, ramp=LIVING, vein=(0.36, 0.39, 0.155), glow=0.36, rough=0.44, show=0.62):
    """Leaf surface. tone -1 rotten, -0.3 yellow, 0 dark green, 1 young."""
    def build(g):
        p = g.pos()
        n = g.noise(p, 2.2, 6, 0.62)
        tone = g.attr("tone") + (g.rand() - 0.5) * 0.22 + (n - 0.5) * 0.34
        c = g.ramp(tone * 0.5 + 0.5, *ramp)
        net, mid, h = veins(g, kind)
        dead = g.step(-0.10, -0.45, tone)
        vc = g.mix(dead, vein, g.vm("SCALE", c, scale=0.42))
        c = g.mix(net * show, c, vc)
        c = g.mix(mid * 0.80, c, g.mix(dead, g.mix(0.5, vein, (0.42, 0.40, 0.17)), (0.17, 0.105, 0.052)))
        spots = g.step(0.665, 0.72, g.noise(p, 7.5, 5, 0.65)) * g.step(0.75, 0.2, tone)
        c = g.mix(spots * 0.65, c, (0.060, 0.034, 0.016))
        c = g.mix(g.step(0.86, 1.0, g.attr("edge") + (n - 0.5) * 0.16) * 0.35, c, (0.130, 0.090, 0.034))
        back = g.geo("Backfacing")
        c = g.mix(back * 0.45, c, (0.205, 0.225, 0.120))
        tr = g.node("ShaderNodeBsdfTranslucent")
        g.put(tr.inputs[0], g.vm("MULTIPLY", c, (1.30, 1.40, 0.72)))
        s = g.bsdf(c, rough, g.bump(h + g.noise(p, 30, 3) * 0.10, 0.55, 0.012), Specular_IOR_Level=0.42)
        return g.mix_shader(glow * (1 - dead * 0.7), s, tr.outputs[0])
    return material(name, build)


GLOS, GIG, TAE = veined("glos", "glos"), veined("gig", "gig", vein=(0.40, 0.43, 0.18), rough=0.36), veined("tae", "tae")


def fernmat(g):
    x, y, _ = g.xyz(g.coord("UV"))
    p = g.pos()
    tone = g.attr("tone") + (g.rand() - 0.5) * 0.30 + (g.noise(p, 0.8, 4) - 0.5) * 0.55
    c = g.ramp(tone * 0.5 + 0.5, (0.0, (0.045, 0.026, 0.014)), (0.24, (0.150, 0.092, 0.040)), (0.42, (0.040, 0.066, 0.016)), (0.70, (0.080, 0.135, 0.028)), (1.0, (0.185, 0.255, 0.060)))
    c = g.mix(g.step(0.13, 0.03, g.m("ABSOLUTE", x)) * 0.40, c, (0.26, 0.30, 0.10))
    tr = g.node("ShaderNodeBsdfTranslucent")
    g.put(tr.inputs[0], g.vm("MULTIPLY", c, (1.30, 1.40, 0.70)))
    return g.mix_shader(0.38, g.bsdf(c, 0.50, Specular_IOR_Level=0.35), tr.outputs[0])


def fanmat(g):
    """Fused leaves of Lobatannularia: a seam between neighbours, a faint vein in the middle of each."""
    x, y, _ = g.xyz(g.coord("UV"))
    p = g.pos()
    ax = g.m("ABSOLUTE", x)
    tone = g.attr("tone") + (g.rand() - 0.5) * 0.3 + (g.noise(p, 1.2, 4) - 0.5) * 0.5
    c = g.ramp(tone * 0.5 + 0.5, (0.0, (0.090, 0.055, 0.024)), (0.30, (0.070, 0.088, 0.024)), (0.65, (0.125, 0.180, 0.045)), (1.0, (0.255, 0.310, 0.095)))
    c = g.mix(g.step(0.80, 0.97, ax) * 0.65, c, (0.035, 0.050, 0.015))
    c = g.mix(g.step(0.14, 0.03, ax) * 0.45, c, (0.33, 0.36, 0.14))
    tr = g.node("ShaderNodeBsdfTranslucent")
    g.put(tr.inputs[0], g.vm("MULTIPLY", c, (1.30, 1.38, 0.72)))
    return g.mix_shader(0.40, g.bsdf(c, 0.42, g.bump(1 - g.step(0.72, 1.0, ax), 0.6, 0.01)), tr.outputs[0])


FERN, FAN = material("fern", fernmat), material("fan", fanmat)
BARK = material("bark", lambda g: g.bsdf(
    g.mix(g.step(0.30, 0.70, g.noise(g.vm("MULTIPLY", g.coord("Object"), (3.2, 3.2, 0.55)), 2.0, 8, 0.66)), (0.062, 0.050, 0.038), (0.235, 0.205, 0.165)), 0.88,
    g.bump(g.noise(g.vm("MULTIPLY", g.coord("Object"), (6, 6, 0.8)), 2.4, 7, 0.65), 0.9, 0.05)))
TWIG = material("twig", lambda g: g.bsdf(
    g.mix(g.noise(g.coord("Object"), 5, 6), (0.085, 0.060, 0.034), (0.215, 0.165, 0.095)), 0.75, g.bump(g.noise(g.coord("Object"), 16, 5), 0.6, 0.012)))
GREENSTEM = material("greenstem", lambda g: g.bsdf(
    g.mix(g.noise(g.pos(), 3, 6), (0.070, 0.082, 0.026), (0.185, 0.180, 0.070)), 0.55, g.bump(g.noise(g.vm("MULTIPLY", g.coord("Object"), (9, 9, 2)), 2, 5), 0.5, 0.01)))
MANTLE = material("mantle", lambda g: g.bsdf(
    g.mix(g.step(0.34, 0.70, g.noise(g.vm("MULTIPLY", g.coord("Object"), (5, 5, 0.7)), 2.2, 8, 0.7)), (0.020, 0.013, 0.008), (0.125, 0.080, 0.045)), 0.92,
    g.bump(g.noise(g.vm("MULTIPLY", g.coord("Object"), (9, 9, 0.7)), 2.0, 7, 0.7), 1.0, 0.07)))
JOINT = jointed_stem()


# ─── PLANTS ─────────────────────────────────────────────────────────────────
def basis(ax):
    ax = unit(ax)
    u = unit(np.cross(ax, [0, 0, 1.0] if abs(ax[2]) < 0.9 else [1.0, 0, 0]))
    return ax, u, np.cross(ax, u)


def tuft(B, p, ax, n, L, rng, tone=0.0, nu=5, nv=9, ratio=0.24, gap=0.05):
    """Glossopteris leaves in a tight spiral at the end of a shoot."""
    ax, u, w = basis(np.asarray(ax, float))
    k = (np.arange(n) + 0.5) / n
    a = np.arange(n) * 2.39996 + rng.uniform(0, 6.28)
    out = np.cos(a)[:, None] * u + np.sin(a)[:, None] * w
    el = -0.05 + 1.20 * k ** 1.5 + rng.normal(0, 0.12, n)
    d = out * np.cos(el)[:, None] + ax * np.sin(el)[:, None]
    base = np.asarray(p, float) - ax * ((1 - k) * gap * n)[:, None] + out * 0.02
    Ln = L * (1.0 - 0.58 * k ** 2.4) * rng.uniform(0.80, 1.12, n)
    leaves(B, "glos", base, frames(d, ax + rng.normal(0, 0.18, (n, 3))), Ln, Ln * ratio * rng.uniform(0.88, 1.12, n), rng, bend=rng.uniform(0.55, 1.15, n) * (1.05 - 0.6 * k), fold=rng.uniform(0.10, 0.35, n),
           wave=0.05, twist=rng.normal(0, 0.22, n), tone=tone + 0.62 * k - 0.05 + rng.normal(0, 0.10, n), mat=1, nu=nu, nv=nv)


def glossopteris(name, seed, H, r0, bare=0.28, nb=17, L=1.35, per=12, nu=5, nv=9):
    """Small tree or shrub; leaf crowns sit at the ends of short side shoots."""
    rng = np.random.default_rng(seed)
    B = Batch()
    z = np.linspace(-0.6, H, 40)
    k = np.clip(z / H, 0, 1)
    path = np.stack([0.022 * H * np.sin(k * 3.1 + seed), 0.022 * H * np.sin(k * 2.3 + seed * 2.0), z], -1)
    v, f, uv = tube(path, r0 * (1 + 0.8 * np.exp(-(z + 0.1) / (2.2 * r0))) * (1 - 0.82 * k) + 0.02, 16, (6, 1))
    B.add(v, f, uv, mat=0)
    at = lambda c: np.array([np.interp(c * H, z, path[:, i]) for i in range(3)])
    tuft(B, at(1.0) + [0, 0, 0.1], [0, 0, 1], per + 3, L, rng, nu=nu, nv=nv)
    for i in range(nb):
        c = bare + (0.97 - bare) * (i + rng.uniform(0.2, 0.8)) / nb
        a = i * 2.39996 + rng.normal(0, 0.3)
        Lb = (0.30 * H * (1 - c) ** 0.8 + 0.9) * rng.uniform(0.75, 1.15)
        s = np.linspace(0, 1, 9)
        rise = rng.uniform(0.35, 0.75)
        d = np.array([math.cos(a), math.sin(a), 0])
        side = np.array([-d[1], d[0], 0]) * rng.normal(0, 0.12)
        P = at(c) + np.outer(s * Lb * 0.86, d) + np.outer(s ** 2 * Lb, side) + np.outer(Lb * (rise * s + 0.18 * s ** 2.5), [0, 0, 1.0])
        v, f, uv = tube(P, (0.018 + 0.013 * Lb) * (1.12 - s), 6, (3, 1), cap=False)
        B.add(v, f, uv, mat=2)
        tuft(B, P[-1], P[-1] - P[-3], per, L * rng.uniform(0.85, 1.1), rng, rng.normal(0, 0.1), nu, nv)
        for q in np.linspace(0.38, 0.86, max(1, int(Lb / 1.25))):
            o = np.array([np.interp(q, s, P[:, j]) for j in range(3)])
            dd = unit(d * 0.5 + np.array([-d[1], d[0], 0]) * rng.choice([-1, 1]) * rng.uniform(0.5, 1.0) + [0, 0, rng.uniform(0.3, 1.0)])
            l2 = rng.uniform(0.35, 0.95)
            v, f, uv = tube([o, o + dd * l2 * 0.5 + [0, 0, 0.03], o + dd * l2], [0.030, 0.026, 0.022], 5, (3, 1), cap=False)
            B.add(v, f, uv, mat=2)
            tuft(B, o + dd * l2, dd + [0, 0, 0.35], per - 2, L * rng.uniform(0.75, 1.05), rng, rng.normal(-0.05, 0.12), nu, nv)
    return B.build(name, [BARK, GLOS, TWIG], link=False)


def pinnules(B, base, d, side, size, fat, tone, mat):
    """Short tongue-shaped leaflets sitting on a broad base (Pecopteris)."""
    base, d, side = (np.asarray(a, float).reshape(-1, 3) for a in (base, d, side))
    n = len(base)
    s = np.broadcast_to(np.asarray(size, float), (n,))[:, None]
    w = s * fat * 0.5
    P = np.stack([base - side * w * 1.1, base + side * w * 1.1, base + d * s * 0.66 + side * w * 1.0, base + d * s * 0.66 - side * w * 1.0,
                  base + d * s + side * w * 0.56, base + d * s - side * w * 0.56], 1).reshape(-1, 3)
    k = np.arange(n)[:, None] * 6
    f = np.concatenate([k + [[0, 1, 2, 3]], k + [[3, 2, 4, 5]]])
    uv = np.tile(np.array([[-.5, 0], [.5, 0], [.46, .62], [-.46, .62], [.21, 1], [-.21, 1]]), (n, 1))
    B.add(P, f, uv, mat=mat, tone=np.repeat(np.broadcast_to(np.asarray(tone, float), (n,)), 6))


def strips(B, a, b, w, mat, tone):
    """Thin straight stalks from a to b."""
    a, b = np.asarray(a, float).reshape(-1, 3), np.asarray(b, float).reshape(-1, 3)
    d = unit(b - a)
    s = unit(np.cross(d, [0, 0, 1.0]) + 1e-6) * np.broadcast_to(np.asarray(w, float), (len(a),))[:, None] * 0.5
    P = np.stack([a - s, a + s, b + s * 0.4, b - s * 0.4], 1).reshape(-1, 3)
    B.add(P, np.arange(len(P)).reshape(-1, 4), mat=mat, tone=tone)


def frond_path(length, lift, droop, n=40, roll=0.0):
    t = np.linspace(0, 1, n)
    ang = lift - droop * t ** 1.3
    st = length / (n - 1)
    x, z = np.concatenate([[0], np.cumsum(np.cos(ang[:-1]) * st)]), np.concatenate([[0], np.cumsum(np.sin(ang[:-1]) * st)])
    return t, np.stack([x, roll * length * t ** 2, z], -1)


def fern_frond(B, rng, length, pinna, n1, n2, n3=0, lift=1.1, droop=1.7, tone=0.0, fat=0.62, stalk=0.14, roll=0.0, heading=0.0, origin=(0, 0, 0), r=0.10, mats=(0, 1)):
    """A fern frond divided twice (n3 = 0) or three times, arching out from its base."""
    t, P = frond_path(length, lift, droop, roll=roll)
    M = rot([0, 0, 1], heading)
    P = P @ M.T + np.asarray(origin, float)
    v, f, uv = tube(P, r * (1.12 - t) ** 0.8 + 0.006, 7, (3, 1), cap=False)
    B.add(v, f, uv, mat=mats[0], tone=-0.2)
    tan = unit(np.gradient(P, axis=0))
    q = (np.arange(n1) + 0.5) / n1
    tp = stalk + (1 - stalk) * q
    at = lambda A: np.stack([np.interp(tp, t, A[:, k]) for k in range(3)], -1)
    pos, tg = at(P), unit(at(tan))
    lat = np.array([-math.sin(heading), math.cos(heading), 0])
    nrm = unit(np.cross(tg, lat))
    Lp = pinna * np.clip(np.sin(np.pi * np.clip(0.22 + 0.78 * q, 0, 1)) ** 0.8, 0.04, 1)
    for sg in (1, -1):
        d = unit(lat * sg + tg * 0.36 + nrm * -0.05 * sg + [0, 0, -0.10] + rng.normal(0, 0.05, (n1, 3)))
        k = (np.arange(n2) + 0.7) / n2
        sag = lambda s: np.array([0, 0, -1.0]) * (Lp[:, None] * s[None] ** 2 * 0.14)[..., None]
        Q = pos[:, None] + d[:, None] * (Lp[:, None] * k[None])[..., None] + sag(k)
        strips(B, pos, Q[:, -1], 0.055 * Lp ** 0.5 if n3 else 0.045 * Lp ** 0.5, mats[1], -0.1)
        e0 = unit(np.cross(nrm, d) * sg)
        gap = Lp / n2
        tn = tone + rng.normal(0, 0.10, n1)[:, None]
        for s2 in (1, -1):
            e = unit(e0 * s2 + d * (0.16 if not n3 else 0.30))
            if not n3:
                size = gap[:, None] * 1.62 * (1.08 - 0.70 * k[None] ** 2.5)
                pinnules(B, Q, np.broadcast_to(e[:, None], Q.shape), np.broadcast_to(d[:, None], Q.shape), size.ravel(), fat, (tn + rng.normal(0, 0.08, size.shape)).ravel(), mats[1])
                continue
            Ls = gap[:, None] * 3.3 * (1.06 - 0.80 * k[None] ** 2.2)
            m = (np.arange(n3) + 0.7) / n3
            A = Q[:, :, None] + e[:, None, None] * (Ls[..., None] * m)[..., None] + np.array([0, 0, -1.0]) * (Ls[..., None] * m ** 2 * 0.12)[..., None]
            strips(B, Q, A[:, :, -1], 0.016, mats[1], -0.1)
            g3 = Ls[..., None] / n3
            for s3 in (1, -1):
                f3 = unit(d * s3 + e * 0.28)
                size = g3 * 1.55 * (1.06 - 0.65 * m ** 2.5)
                pinnules(B, A, np.broadcast_to(f3[:, None, None], A.shape), np.broadcast_to(e[:, None, None], A.shape), size.ravel(), 0.60, (tn[..., None] + rng.normal(0, 0.08, size.shape)).ravel(), mats[1])


def fern_bush2(name, seed, fronds, length, pinna, n1, n2, fat=0.56):
    rng = np.random.default_rng(seed)
    B = Batch()
    for i in range(fronds):
        fern_frond(B, rng, length * rng.uniform(0.6, 1.15), pinna * rng.uniform(0.85, 1.1), n1, n2, 0, rng.uniform(0.75, 1.35), rng.uniform(1.1, 1.9), rng.uniform(-0.15, 0.45), fat,
                   0.22, rng.uniform(-0.18, 0.18), i * 2.39996 + rng.uniform(-0.3, 0.3), (0, 0, -0.05), 0.030)
    return B.build(name, [GREENSTEM, FERN], link=False)


def fern_trunk(name, seed, H, r0):
    """Stem of a tree fern wrapped in its own roots, with stubs of old fronds."""
    rng = np.random.default_rng(seed)
    B = Batch()
    z = np.linspace(-0.6, H, 60)
    k = np.clip(z / H, 0, 1)
    path = np.stack([0.35 * np.sin(k * 2.2 + seed), 0.30 * np.sin(k * 1.7 + seed), z], -1)
    path[:, :2] -= path[8, :2]
    rad = r0 * (1 + 0.95 * (1 - k) ** 2.4)
    v, f, uv = tube(path, rad * 0.93, 30, (9, 1))
    B.add(v, f, uv, mat=0)
    at = lambda q: np.array([np.interp(q, k, path[:, i]) for i in range(3)])
    for i in range(int(16 * H ** 0.6)):   # roots running down the stem
        a, q0 = rng.uniform(0, 6.28), rng.uniform(0.15, 1.0)
        s = np.linspace(q0, max(-0.02, q0 - rng.uniform(0.25, 0.75)), 14)
        aa = a + 0.35 * np.sin(s * 9 + i) * 0.5
        rr = np.interp(s, k, rad) * (0.99 + 0.05 * np.sin(s * 23 + i))
        P = np.stack([np.interp(s, k, path[:, 0]) + rr * np.cos(aa), np.interp(s, k, path[:, 1]) + rr * np.sin(aa), s * H], -1)
        v, f, uv = tube(P, rng.uniform(0.022, 0.050), 5, (2, 1), cap=False)
        B.add(v, f, uv, mat=0)
    for i in range(int(H * 2.6)):   # broken frond stalks
        q = rng.uniform(0.55, 0.99)
        a = i * 2.39996
        d = np.array([math.cos(a), math.sin(a), 0])
        s = np.linspace(0, 1, 7)
        Ls = rng.uniform(0.35, 1.2)
        P = at(q) + np.outer(np.interp(q, k, rad) * 0.85 + s * Ls * 0.6, d) + np.outer(Ls * (0.8 * s - 0.55 * s ** 2), [0, 0, 1.0])
        v, f, uv = tube(P, 0.085 * (1.1 - 0.5 * s), 7, (2, 1))
        B.add(v, f, uv, mat=1)
    for i in range(3):    # young fronds still rolled up
        a = rng.uniform(0, 6.28)
        s = np.linspace(0, 1, 46)
        ang = 1.45 - np.where(s > 0.45, ((s - 0.45) / 0.55) ** 1.6 * 15, 0)
        st = 2.6 * (1.15 - s) / 46
        o, h = np.cumsum(np.cos(ang) * st), np.cumsum(np.sin(ang) * st)
        P = path[-1] + np.outer(0.15 + o, [math.cos(a), math.sin(a), 0]) + np.outer(h, [0, 0, 1.0])
        v, f, uv = tube(P, 0.085 * (1.05 - 0.75 * s), 8, (2, 1))
        B.add(v, f, uv, mat=1)
    ob = B.build(name, [MANTLE, GREENSTEM], link=False)
    return ob, path[-1]


def fan(B, base, R, size, rng, tone=0.0, nseg=13, spread=1.36, mat=1):
    """Half a leaf whorl of Lobatannularia: fused leaves with free, round tips."""
    base = np.asarray(base, float).reshape(-1, 3)
    N, per = len(base), 4
    nf = nseg * per + 1
    phi = np.linspace(-spread, spread, nf)
    sg = np.linspace(0, nseg, nf)
    sig = 2 * (sg - np.floor(np.minimum(sg, nseg - 1e-6))) - 1
    rho = np.array([0.03, 0.30, 0.62, 0.86, 1.0])
    lon = 0.68 + 0.32 * np.cos(phi * 0.98) ** 0.9
    tip = 1 - 0.17 * np.abs(sig) ** 2.6
    r = rho[:, None] * lon[None] * np.where(rho[:, None] > 0.8, 1 + (tip[None] - 1) * ((rho[:, None] - 0.62) / 0.38), 1)
    size = np.broadcast_to(np.asarray(size, float), (N,))[:, None, None]
    a, b = (r * np.sin(phi)[None])[None] * size, (r * np.cos(phi)[None])[None] * size
    c = (0.20 * rho[:, None] ** 1.7 - 0.16 * rho[:, None] ** 4 + 0.030 * (1 - np.abs(sig)[None] ** 2) * rho[:, None])[None] * size
    P = base[:, None, None, :] + a[..., None] * R[:, None, None, :, 0] + b[..., None] * R[:, None, None, :, 1] + c[..., None] * R[:, None, None, :, 2]
    i, j = np.meshgrid(np.arange(4), np.arange(nf - 1), indexing="ij")
    q = np.stack([i * nf + j, i * nf + j + 1, (i + 1) * nf + j + 1, (i + 1) * nf + j], -1).reshape(-1, 4)
    f = (np.arange(N)[:, None, None] * nf * 5 + q[None]).reshape(-1, 4)
    uv = np.stack(np.broadcast_arrays(sig[None], rho[:, None]), -1).reshape(-1, 2)
    B.add(P.reshape(-1, 3), f, np.tile(uv, (N, 1)), mat=mat, tone=np.repeat(np.broadcast_to(np.asarray(tone, float), (N,)), nf * 5))


def lobatannularia(name, seed, H, r0=0.085, joint=0.85, size=0.34):
    rng = np.random.default_rng(seed)
    B = Batch()
    n = int(H / joint)
    z = np.linspace(-0.4, H, n * 5 + 1)
    k = np.clip(z / H, 0, 1)
    lean = rng.uniform(-0.09, 0.09, 2) * H
    path = np.stack([lean[0] * k ** 2, lean[1] * k ** 2, z], -1)
    v, f, uv = tube(path, r0 * (1 - 0.72 * k) + 0.008, 14, (14, 1 / joint))
    B.add(v, f, uv, mat=0)
    base, out, up, big, tn = [], [], [], [], []
    for i in range(1, n + 1):
        o = np.array([np.interp(i * joint, z, path[:, j]) for j in range(3)])
        c = i / n
        a = i * 1.35 + rng.normal(0, 0.15)
        d = np.array([math.cos(a), math.sin(a), 0])
        for sd in (1, -1):
            base.append(o), out.append(d * sd + [0, 0, rng.uniform(0.25, 0.75)]), up.append([0, 0, 1.0] - d * sd * 0.4), big.append(size * rng.uniform(0.85, 1.2) * (1.15 - 0.45 * c)), tn.append(0.5 * c)
        if i < 3 or c > 0.93:
            continue
        for sd in (1, -1):      # side shoots spread flat, their fans turned to the light
            dd = np.array([-d[1], d[0], 0]) * sd
            Lb = (1.0 + 2.5 * math.sin(math.pi * min(1, 0.15 + 0.85 * c)) ** 0.8) * rng.uniform(0.7, 1.15)
            s = np.linspace(0, 1, 10)
            P = o + np.outer(s * Lb, dd) + np.outer(Lb * (0.42 * s - 0.30 * s ** 2), [0, 0, 1.0])
            v, f, uv = tube(P, 0.030 * (1.15 - s), 6, (6, 2.2), cap=False)
            B.add(v, f, uv, mat=0)
            tb = unit(P[-1] - P[0])
            sv = np.cross(tb, [0, 0, 1.0])
            for q in np.linspace(0.22, 1.0, max(3, int(Lb / 0.42))):
                c2 = np.array([np.interp(q, s, P[:, j]) for j in range(3)])
                for s3 in (1, -1):
                    base.append(c2), out.append(sv * s3 + tb * 0.55), up.append([0, 0, 1.0] + rng.normal(0, 0.15, 3)), big.append(size * 0.86 * (1.12 - 0.5 * q) * rng.uniform(0.85, 1.12)), tn.append(0.25 + 0.4 * q)
    fan(B, base, frames(out, np.array(up)), big, rng, np.array(tn) + rng.normal(0, 0.12, len(tn)))
    return B.build(name, [JOINT, FAN], link=False)


def sphenophyllum(name, seed, shoots=13):
    """Low scrambling plant with six wedge-shaped leaves at every joint."""
    rng = np.random.default_rng(seed)
    B = Batch()
    for i in range(shoots):
        a, Ls = i * 2.39996, rng.uniform(0.7, 1.7)
        s = np.linspace(0, 1, 12)
        d = np.array([math.cos(a), math.sin(a), 0])
        P = np.outer(s * Ls * 0.82, d) + np.outer(Ls * (0.75 * s - 0.62 * s ** 2), [0, 0, 1.0]) + np.outer(np.sin(s * 5 + i) * 0.06, [-d[1], d[0], 0])
        v, f, uv = tube(P, 0.016, 5, (3, 1), cap=False)
        B.add(v, f, uv, mat=0)
        for q in np.linspace(0.15, 1.0, max(4, int(Ls / 0.17))):
            c = np.array([np.interp(q, s, P[:, j]) for j in range(3)])
            ax, u, w = basis(unit(d + [0, 0, 0.75 - 1.24 * q]) * 0.6 + np.array([0, 0, 0.8]))
            an = np.array([-0.45, 0.45, 1.30, 1.84, -1.30, -1.84]) + a
            dd = np.cos(an)[:, None] * [1, 0, 0] + np.sin(an)[:, None] * [0, 1, 0] + np.array([0, 0, 0.12])
            l = np.array([0.145, 0.145, 0.165, 0.110, 0.165, 0.110]) * (1.12 - 0.45 * q) * rng.uniform(0.9, 1.1)
            sd = unit(np.cross(dd, ax))
            dd = unit(dd)
            W = l[:, None] * 0.50
            o = np.repeat(c[None], 6, 0)
            V_ = np.stack([o - sd * W * 0.06, o + sd * W * 0.06, o + dd * l[:, None] * 0.90 + sd * W * 0.5, o + dd * l[:, None] * 0.90 - sd * W * 0.5, o + dd * l[:, None] + sd * W * 0.34, o + dd * l[:, None] - sd * W * 0.34], 1).reshape(-1, 3)
            kk = np.arange(6)[:, None] * 6
            B.add(V_, np.concatenate([kk + [[0, 1, 2, 3]], kk + [[3, 2, 4, 5]]]), np.tile(np.array([[-.1, 0], [.1, 0], [.5, .7], [-.5, .7], [.24, 1], [-.24, 1]]), (6, 1)), mat=1, tone=0.35 + 0.4 * q + rng.normal(0, 0.1))
    return B.build(name, [GREENSTEM, FERN], link=False)


def big_tree(name, seed, H, r0, strap=True):
    """Tall trees of the drier ground, only seen far away: long strap leaves in tufts (Cordaites)."""
    rng = np.random.default_rng(seed)
    B = Batch()
    z = np.linspace(-1, H, 40)
    k = np.clip(z / H, 0, 1)
    path = np.stack([0.02 * H * np.sin(k * 3 + seed), 0.02 * H * np.sin(k * 2.4), z], -1)
    v, f, uv = tube(path, r0 * (1 + 0.6 * np.exp(-(z + 1) / 4)) * (1 - 0.8 * k) + 0.1, 12, (5, 0.3))
    B.add(v, f, uv, mat=0)
    for i in range(26):
        c = 0.45 + 0.54 * (i + 0.5) / 26
        a = i * 2.39996
        d = np.array([math.cos(a), math.sin(a), 0])
        o = np.array([np.interp(c * H, z, path[:, j]) for j in range(3)])
        Lb = 0.22 * H * (1.08 - c) ** 0.6 * rng.uniform(0.7, 1.2)
        s = np.linspace(0, 1, 7)
        P = o + np.outer(s * Lb, d) + np.outer(Lb * (0.55 * s + 0.1 * s ** 2), [0, 0, 1.0])
        v, f, uv = tube(P, 0.02 * Lb * (1.1 - s) + 0.05, 5, cap=False)
        B.add(v, f, uv, mat=0)
        for q in np.linspace(0.4, 1.0, 5):
            c2 = np.array([np.interp(q, s, P[:, j]) for j in range(3)])
            for _ in range(2):
                n = 15
                cc = c2 + rng.normal(0, 0.06 * Lb, 3)
                dd = spiral_dirs(n, unit(d + [0, 0, 0.8]), rng, 0.95)
                blades(B, np.repeat(cc[None], n, 0), dd, rng.uniform(3.0, 5.5, n), 0.62, 0.45, 3, tone=rng.normal(0.1, 0.25, n))
    return B.build(name, [BARK, leaf_mat("strap", (0.035, 0.058, 0.018), (0.095, 0.135, 0.042), glow=0.28)], link=False)


# ─── WHERE THINGS MAY STAND ─────────────────────────────────────────────────
def bearing(x, y):
    return np.degrees(np.arctan2(x, y))


def open_ground(x, y, tall=0.0, crown=0.0):
    """True where a plant may stand. tall: keep the sun and the view to the sea open."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    s, w = sw(x, y)
    r, az = np.hypot(x, y), bearing(x, y)
    q, p = 0.745 * x + 0.667 * y, 0.667 * x - 0.745 * y + 0.3 * np.sin((0.745 * x + 0.667 * y) * 0.62)
    ok = (s < edge(w) - 0.35) & (h1(x, y) > 0.07) & (r > 1.7)
    ok &= ~((q > 1) & (q < 20) & (np.abs(p) < 1.75 + 0.02 * q))                                   # the way to b
    ok &= ~((np.abs((x - 4) * 0.24 + (y - 6) * 0.97) < 1.5) & (x > 4) & (x < 11.5))                  # the sun reaches the climber
    ok &= ~((np.abs(q - 9.4) < 2.6) & (np.abs(p) < 2.75))
    ok &= np.hypot(x - NODE_XY["c"][0], y - NODE_XY["c"][1]) > 1.9
    u = np.clip((x * 3.5 - y * 5.3) / 40.34, 0, 1)
    ok &= np.hypot(x - 3.5 * u, y + 5.3 * u) > 1.15                                                  # the way to c
    ok &= ~((x > 3.4) & (x < 11) & (y > -5.0) & (y < 1.6) & (h1(x, y) < 0.16))                       # the open pool
    ok &= ~((np.abs(x - 0.1) < 2.0) & (y > 0.6) & (y < 5.0))                                        # the hummock with the two leaves
    if tall:
        for h in (0.45, 0.7, 0.95):      # no crown may throw its shade on the clearing
            k = tall * h * SD[2] ** -1 * np.hypot(SD[0], SD[1])
            u = np.array([SD[0], SD[1]]) / np.hypot(SD[0], SD[1])
            ok &= np.hypot(x - u[0] * k + 0.6, y - u[1] * k - 2.0) > crown + 5.0
            ok &= np.hypot(x - 5.0 - u[0] * k, y + 3.6 - u[1] * k) > crown + 3.5
        ok &= ~((az > 37) & (az < 60) & (r < 40))
        ok &= ~((np.abs(az - 4) < 15) & (r < 6.5))
    return ok


def spread(n, rmin, rmax, power=0.6, around=(0, 0)):
    r, a = rmin + (rmax - rmin) * rng.uniform(0, 1, n) ** power, rng.uniform(0, 6.283, n)
    return around[0] + r * np.cos(a), around[1] + r * np.sin(a)


def apart(x, y, gap, taken):
    keep = []
    for i in range(len(x)):
        if all((x[i] - a) ** 2 + (y[i] - b) ** 2 > ((gap + g) / 2) ** 2 for a, b, g in taken):
            keep.append(i)
            taken.append((x[i], y[i], gap))
    return np.array(keep, int)


def put(name, col, x, y, s, k, tilt=0.03, sink=0.05, turn=None):
    n = len(x)
    if n:
        scatter(name, col, np.stack([x, y, h1(x, y) - sink], -1), np.stack([rng.normal(0, tilt, n), rng.normal(0, tilt, n), rng.uniform(0, 6.28, n) if turn is None else turn], -1), s, k)


# ─── THE THICKET ────────────────────────────────────────────────────────────
trees = collection("glo", [glossopteris(f"g{i}", 30 + i, H, r, b, nb) for i, (H, r, b, nb) in enumerate([(30, 0.50, 0.34, 20), (23, 0.38, 0.28, 18), (38, 0.62, 0.42, 22), (15, 0.26, 0.20, 14)])])
saps = collection("sap", [glossopteris(f"q{i}", 50 + i, H, r, b, nb, 1.35, 11, 7, 13) for i, (H, r, b, nb) in enumerate([(6.0, 0.11, 0.30, 5), (8.5, 0.15, 0.25, 7), (3.6, 0.075, 0.45, 3)])])
lobs = collection("lob", [lobatannularia(f"l{i}", 70 + i, H) for i, H in enumerate([10.5, 8.0, 6.0, 12.5])])
bush = collection("bus", [fern_bush2(f"f{i}", 90 + i, *a) for i, a in enumerate([(8, 4.2, 1.15, 20, 13), (6, 2.8, 0.85, 17, 11), (10, 5.4, 1.35, 23, 14), (6, 1.8, 0.60, 14, 9)])])
sphe = collection("sph", [sphenophyllum(f"s{i}", 110 + i) for i in range(3)])
log("small plants")
FR = []
for i, (L, lift, droop) in enumerate([(13, 1.25, 1.75), (14.5, 1.0, 1.55), (12, 0.72, 1.60), (11, 0.35, 1.30)]):
    r2 = np.random.default_rng(130 + i)
    B = Batch()
    fern_frond(B, r2, L, 3.4, 23, 19, 7, lift, droop, 0.28 - 0.14 * i, stalk=0.13, roll=r2.uniform(-0.1, 0.1), r=0.12)
    FR.append(B.build(f"fr{i}", [GREENSTEM, FERN], link=False))
r2 = np.random.default_rng(139)
B = Batch()
fern_frond(B, r2, 10, 2.2, 17, 12, 0, -0.6, 0.75, -0.75, stalk=0.1, r=0.09)
FR.append(B.build("fr4", [TWIG, FERN], link=False))       # dead frond hanging against the stem
fronds = collection("fro", FR)
TR = [fern_trunk(f"t{i}", 150 + i, H, r) for i, (H, r) in enumerate([(15.0, 0.62), (10.5, 0.52), (21.0, 0.70), (6.0, 0.42)])]
TOPS = [np.array(t) for _, t in TR]
trunks = collection("tru", [o for o, _ in TR])
bigs = collection("big", [big_tree(f"b{i}", 170 + i, H, r) for i, (H, r) in enumerate([(120, 2.6), (90, 2.0), (145, 3.0)])])
log("tree ferns")

taken = [(0, 0, 3.4), (0.1, 3.4, 4.0)]
HF = (3.15, 6.15)                          # the tree fern that carries the climber
tf = [(*HF, 0, 1.0), (-7.4, 3.0, 1, 1.0), (-4.6, -6.2, 2, 0.95), (2.6, -8.6, 0, 1.0), (-12.5, 9.5, 2, 1.0), (4.6, 15.5, 1, 1.0), (-2.0, 14.5, 0, 1.05)]
tf = [t for t in tf if t[:2] == HF or open_ground([t[0]], [t[1]])[0]]
taken += [(a, b, 4.2) for a, b, *_ in tf]
x, y = spread(900, 9, 120, 0.72)
ok = open_ground(x, y, 17, 9)
x, y = x[ok], y[ok]
k = apart(x, y, 6.5, taken)[:80]
tf += [(a, b, int(rng.integers(0, 4)), rng.uniform(0.8, 1.2)) for a, b in zip(x[k], y[k])]
TF = np.array(tf)
turn = rng.uniform(0, 6.28, len(TF))
turn[0] = 0.0
put("fern_trunks", trunks, TF[:, 0], TF[:, 1], TF[:, 3], TF[:, 2].astype(int), 0.0, 0.05, turn)
P, R_, S_, I_ = [], [], [], []
for (a, b, kind, s), tu in zip(TF, turn):
    top = rot([0, 0, 1], tu) @ TOPS[int(kind)] * s + [a, b, h1([a], [b])[0] - 0.05]
    n = int(rng.integers(9, 13))
    for i in range(n):
        q = i / n
        P.append(top - [0, 0, 0.35 * q]), R_.append((rng.normal(0, 0.10), rng.normal(0, 0.10), i * 2.39996 + tu + rng.uniform(-0.2, 0.2))), S_.append(s * rng.uniform(0.80, 1.1) * (0.62 if kind == 3 else 1.0)), I_.append(min(3, int(q * 4)))
    for i in range(int(rng.integers(2, 5))):
        P.append(top - [0, 0, 0.5]), R_.append((0, 0, rng.uniform(0, 6.28))), S_.append(s * rng.uniform(0.6, 0.95) * (0.6 if kind == 3 else 1.0)), I_.append(4)
scatter("crowns", fronds, P, R_, np.array(S_), I_)

HERO = (-2.05, 4.55)
sx = [(-6.3, 6.6, 1, 1.0), (-3.9, 1.0 - 3.0, 0, 1.0), (1.2, -4.4, 2, 1.0), (5.4, 9.3, 0, 0.9), (-5.2, 1.4 + 0.6, 2, 1.1)]
taken += [(*HERO, 3.4)] + [(a, b, 3.0) for a, b, *_ in sx]
x, y = spread(1500, 7.5, 130, 0.72)
ok = open_ground(x, y, 28, 5)
x, y = x[ok], y[ok]
k = apart(x, y, 5.2, taken)[:150]
x, y = np.concatenate([[-8.8, 5.6, -9.5], x[k]]), np.concatenate([[7.0, 13.0, -3.0], y[k]])
put("glosso_trees", trees, x, y, rng.uniform(0.75, 1.15, len(x)), np.concatenate([[1, 0, 0], rng.choice(4, len(k), p=[.28, .30, .20, .22])]).astype(int), 0.03, 0.1)
x, y = spread(1600, 3.6, 70, 0.75)
ok = open_ground(x, y, 7, 0.5)
x, y = x[ok], y[ok]
k = apart(x, y, 2.6, taken)[:190]
SX = np.array(sx)
put("saplings", saps, np.concatenate([SX[:, 0], x[k]]), np.concatenate([SX[:, 1], y[k]]), np.concatenate([SX[:, 3], rng.uniform(0.75, 1.2, len(k))]), np.concatenate([SX[:, 2], rng.choice(3, len(k), p=[.4, .3, .3])]).astype(int), 0.06, 0.05)

# Lobatannularia grows in clumps with its feet in the water or close to it.
LX = [(-1.9, 8.0), (-0.4, 7.9), (0.9, 8.6), (-3.3, 8.6), (-0.9, 11.6), (4.6, 1.75), (5.4, 1.9), (10.9, 0.4), (8.6, -4.9), (6.6, -3.1), (-6.5, -2.0), (-9, 11), (5.75, -2.65), (7.4, -6.6)]
x, y = spread(9000, 5, 90, 0.8)
z = h1(x, y)
s, w = sw(x, y)
ok = (s < edge(w) - 1.0) & (z > -0.40) & (z < 0.16) & (np.abs(0.667 * x - 0.745 * y) > 2.6) & ~((x > 2.5) & (x < 9) & (y > -7) & (y < 0.6)) & (np.hypot(x - 3.5, y + 5.3) > 2.2)
x, y = np.concatenate([[a for a, _ in LX], x[ok][:210]]), np.concatenate([[b for _, b in LX], y[ok][:210]])
put("lobatannularia", lobs, x, y, rng.uniform(0.70, 1.10, len(x)), np.concatenate([[0, 3, 1, 1, 0, 2, 1, 0, 3, 2, 2, 0, 0, 1], rng.integers(0, 4, len(x) - len(LX))]).astype(int), 0.05, 0.05)

fx = [(-3.3, 2.3, 1, 1.0), (2.35, 5.0, 3, 1.1), (-4.3, 5.8, 0, 1.0), (1.9, 7.4, 1, 1.0), (-2.4, -2.9, 0, 0.9), (0.4, -3.6, 1, 1.0), (-2.2, -8.0, 1, 1.0), (-4.6, -0.2, 2, 0.85), (2.3, 8.4, 0, 1.0)]
t2 = [(a, b, 1.6) for a, b, *_ in fx] + [(a, b, min(g, 1.6)) for a, b, g in taken]
x, y = spread(5200, 2.9, 75, 0.68)
ok = open_ground(x, y) & (fbm(x / 7, y / 7, 3, seed=97) > -0.10)
ok &= np.hypot(x - NODE_XY["c"][0], y - NODE_XY["c"][1]) > 3.9
x, y = x[ok], y[ok]
k = apart(x, y, 1.55, t2)[:760]
FX = np.array(fx)
fk, fs = rng.integers(0, 4, len(k)), rng.uniform(0.6, 1.15, len(k))
near = (np.hypot(x[k] - NODE_XY["c"][0], y[k] - NODE_XY["c"][1]) < 8.5) | (np.hypot(x[k] - NODE_XY["d"][0], y[k] - NODE_XY["d"][1]) < 6.5)
fk = np.where(near, 1 + 2 * (fk % 2), fk)
fs = np.where(near, np.minimum(fs, 0.85), fs)
fk = np.where(np.hypot(x[k], y[k]) > 30, 3, fk)
put("ferns", bush, np.concatenate([FX[:, 0], x[k]]), np.concatenate([FX[:, 1], y[k]]), np.concatenate([FX[:, 3], fs]), np.concatenate([FX[:, 2], fk]).astype(int), 0.10)
x, y = spread(420, 2.0, 26, 0.7)
ok = open_ground(x, y) & (fbm(x / 3, y / 3, 2, seed=98) > 0.02) & (np.hypot(x - 2.95, y + 2.2) > 1.8) & (np.hypot(x - 3.5, y + 5.3) > 2.1)
x, y = np.concatenate([[-2.3, -1.9, 4.9], x[ok]]), np.concatenate([[0.9, -1.8, -6.9], y[ok]])
put("sphenophyllum", sphe, x, y, rng.uniform(0.7, 1.15, len(x)), rng.integers(0, 3, len(x)), 0.08)
n = 1500
r, a = rng.uniform(100, 430, n), rng.uniform(0, 6.283, n)
x, y = r * np.cos(a), r * np.sin(a)
s, w = sw(x, y)
ok = s < edge(w) - 14
put("far_trees", bigs, x[ok], y[ok], rng.uniform(0.55, 1.1, ok.sum()), rng.integers(0, 3, ok.sum()), 0.02, 0.5)
n = 900
r, a = rng.uniform(70, 260, n), rng.uniform(0, 6.283, n)
x, y = r * np.cos(a), r * np.sin(a)
s, w = sw(x, y)
ok = s < edge(w) - 2
put("far_under", trees, x[ok], y[ok], rng.uniform(0.9, 1.6, ok.sum()), rng.integers(0, 4, ok.sum()), 0.03, 0.3)
n = 9000                      # low islands far out in the lagoon carry the same thicket
r, a = 45 + 520 * rng.uniform(0, 1, n) ** 0.7, rng.uniform(0, 6.283, n)
x, y = NODE_XY["b"][0] + r * np.cos(a), NODE_XY["b"][1] + r * np.sin(a)
s, w = sw(x, y)
ok = (s > edge(w) + 25) & (h1(x, y) > SEA + 0.22)
x, y = x[ok][:520], y[ok][:520]
put("islands", trees, x, y, rng.uniform(0.35, 0.95, len(x)), rng.integers(0, 4, len(x)), 0.04, 0.1)
log("thicket", len(TF), len(taken), "island plants", len(x))

# The Glossopteris shoot next to the visitor, with fine leaves.
B = Batch()
r2 = np.random.default_rng(301)
gz = h1([HERO[0]], [HERO[1]])[0]
z = np.linspace(-0.5, 7.6, 40)
k = np.clip(z / 7.6, 0, 1)
path = np.stack([HERO[0] + 0.35 * np.sin(k * 2.4), HERO[1] - 0.25 * np.sin(k * 3.0), gz + z], -1)
v, f, uv = tube(path, 0.125 * (1 - 0.70 * k) + 0.09 * np.exp(-(z + 0.1) / 0.25), 18, (5, 1))
B.add(v, f, uv, mat=0)
at = lambda h: np.array([np.interp(h, z, path[:, j]) for j in range(3)])
tuft(B, at(7.6), [0.05, -0.05, 1], 15, 1.35, r2, 0.1, 11, 27)
for h, a, Lb, n, Lf in ((2.05, -0.25, 1.05, 16, 1.55), (2.7, 2.7, 1.15, 14, 1.45), (3.5, 1.2, 0.9, 13, 1.4), (4.5, -1.3, 1.1, 14, 1.45), (5.5, 3.4, 0.9, 12, 1.35), (6.3, 0.4, 0.7, 12, 1.25)):
    d = np.array([math.cos(a), math.sin(a), 0])
    s = np.linspace(0, 1, 8)
    Q = at(h) + np.outer(s * Lb, d) + np.outer(Lb * (0.25 * s + 0.35 * s ** 2), [0, 0, 1.0])
    v, f, uv = tube(Q, 0.055 * (1.1 - 0.45 * s), 9, (3, 1), cap=False)
    B.add(v, f, uv, mat=2)
    tuft(B, Q[-1], Q[-1] - Q[-3] + [0, 0, 0.2], n, Lf, r2, 0.05, 13, 33)
B.build("hero_glossopteris", [BARK, GLOS, TWIG])


# ── The climber: a gigantopterid winding up the tree fern, holding on with forked hooks. ──
def hook(B, o, d, size, rng, depth=2):
    d = unit(np.asarray(d, float))
    s = np.linspace(0, 1, 7)
    side = unit(np.cross(d, rng.normal(size=3)))
    if depth == 0:
        P = o + np.outer(np.sin(s * 2.6) * size, d) + np.outer((1 - np.cos(s * 2.6)) * size * 0.5, side)
        v, f, uv = tube(P, 0.020 * (1.06 - s) + 0.003, 6)
        B.add(v, f, uv, mat=0)
        return
    e = o + d * size
    v, f, uv = tube([o, (o + e) / 2, e], [0.024, 0.022, 0.020], 6, cap=False)
    B.add(v, f, uv, mat=0)
    for sg in (1, -1):
        hook(B, e, d + side * sg * 0.75, size * 0.75, rng, depth - 1)


B = Batch()
r2 = np.random.default_rng(311)
hz = h1([HF[0]], [HF[1]])[0]
zz = np.linspace(0.05, 11.5, 230)
kk = zz / 15.0
cx, cy = (np.interp(kk, np.clip(np.linspace(-0.6, 15, 60) / 15, 0, 1), v) for v in (0.35 * np.sin(np.clip(np.linspace(-0.6, 15, 60) / 15, 0, 1) * 2.2 + 150), 0.30 * np.sin(np.clip(np.linspace(-0.6, 15, 60) / 15, 0, 1) * 1.7 + 150)))
off = np.array([0.35 * np.sin(np.clip((-0.6 + 8 * 15.6 / 59) / 15, 0, 1) * 2.2 + 150), 0.30 * np.sin(np.clip((-0.6 + 8 * 15.6 / 59) / 15, 0, 1) * 1.7 + 150)])
rad = 0.62 * (1 + 0.95 * (1 - kk) ** 2.4) + 0.06
ga = lambda z, a0: a0 - z * 0.62                              # left-handed, as in the Chinese fossils
for a0, z1 in ((4.1, 11.5), (1.6, 8.0), (1.35, 5.2)):
    m_ = zz <= z1
    a = ga(zz, a0)
    V0 = np.stack([HF[0] + cx - off[0] + rad * np.cos(a), HF[1] + cy - off[1] + rad * np.sin(a), hz + zz], -1)[m_]
    v, f, uv = tube(V0, 0.052 * (1.1 - 0.6 * zz[m_] / z1) + 0.012, 9, (3, 1))
    B.add(v, f, uv, mat=0)
    nl = int(z1 * (8.0 if a0 == 1.35 else 4.6))
    for i in range(nl):
        h = 0.55 + (z1 - 0.7) * (i + r2.uniform(0, 0.8)) / nl
        o = np.array([np.interp(h, zz[m_], V0[:, j]) for j in range(3)])
        ang = ga(h, a0) + r2.normal(0, 0.55)
        lean = np.array([-0.35, -0.75, 0]) if a0 != 1.35 and r2.uniform() < 0.62 else np.array([1.15, 0.05 + r2.normal(0, 0.35), 0])
        # Leaves lean towards the open side, where the light and the visitor are.
        d = unit(np.array([math.cos(ang), math.sin(ang), 0]) + lean * 0.75)
        Lp = r2.uniform(0.35, 0.85)
        s = np.linspace(0, 1, 7)
        Q = o + np.outer(s * Lp, d) + np.outer(Lp * (0.45 * s - 0.20 * s ** 2), [0, 0, 1.0])
        v, f, uv = tube(Q, 0.024 * (1.1 - 0.35 * s), 6, cap=False)
        B.add(v, f, uv, mat=0)
        Ln = r2.uniform(1.25, 1.95) * (1 - 0.35 * (h / z1) ** 2)
        al = d * r2.uniform(0.45, 0.8) + np.array([-d[1], d[0], 0]) * r2.normal(0, 0.35) + [0, 0, -r2.uniform(0.35, 0.85)]
        leaves(B, "gig", Q[-1], frames(al, d * 0.65 + np.array([0, 0, 0.75])), Ln, Ln * r2.uniform(0.42, 0.50), r2, bend=r2.uniform(0.2, 0.7), fold=r2.uniform(0.02, 0.18), wave=0.035, twist=r2.normal(0, 0.12),
               tone=0.05 + 0.75 * (h / z1) ** 1.5 + r2.normal(0, 0.12), mat=1, nu=15, nv=53)
    for i in range(int(z1 * 1.1)):
        h = r2.uniform(0.8, z1)
        o = np.array([np.interp(h, zz[m_], V0[:, j]) for j in range(3)])
        ang = ga(h, a0) + r2.normal(0, 0.5)
        hook(B, o, [math.cos(ang) - 0.3, math.sin(ang) - 0.5, 0.35], r2.uniform(0.14, 0.24), r2)
# One runner creeps over the ground towards the hummock.
s = np.linspace(0, 1, 60)
gx, gy = HF[0] - 0.7 - 1.7 * s, HF[1] - 0.5 - 0.75 * s + 0.22 * np.sin(s * 7)
Q = np.stack([gx, gy, h1(gx, gy) + 0.05 + 0.10 * np.abs(np.sin(s * 8))], -1)
v, f, uv = tube(Q, 0.034 * (1.1 - 0.5 * s), 7, (3, 1))
B.add(v, f, uv, mat=0)
for i in range(9):
    o = Q[6 * i + 5]
    a = 3.9 + (1 if i % 2 else -1) * r2.uniform(0.5, 1.1)
    d = np.array([math.cos(a), math.sin(a), 0])
    v, f, uv = tube([o, o + d * 0.15 + [0, 0, 0.22], o + d * 0.32 + [0, 0, 0.36]], 0.020, 6, cap=False)
    B.add(v, f, uv, mat=0)
    Ln = r2.uniform(0.9, 1.35)
    leaves(B, "gig", o + d * 0.32 + [0, 0, 0.36], frames(d + [0, 0, 0.12], [0, 0, 1.0] - d * 0.2), Ln, Ln * 0.47, r2, bend=0.75, fold=0.10, wave=0.035, tone=0.35 + r2.normal(0, 0.15), mat=1, nu=15, nv=53)
B.build("climber", [GREENSTEM, GIG])
log("climber")


# ─── WHAT LIES ON THE GROUND ────────────────────────────────────────────────
def drape(x, y):
    z = ground(x, y)
    return np.maximum(z, np.where(sw(x, y)[0] < edge(sw(x, y)[1]), np.where(np.abs(0.667 * x - 0.745 * y) < 3.2 + 0 * x, z, 0.0), z))


def steep(x, y, e=0.0):
    if not e:
        return np.maximum(steep(x, y, 0.3), steep(x, y, 0.8))
    return np.hypot(h1(x + e, y) - h1(x - e, y), h1(x, y + e) - h1(x, y - e)) / (2 * e)


AM = (2.95, -1.95)                         # where the small amphibian lies


def flatR(a, n):
    return frames(np.stack([np.cos(a), np.sin(a), 0 * a], -1), np.repeat([[0, 0, 1.0]], n, 0))


def in_gully(x, y):
    q, p = 0.745 * x + 0.667 * y, 0.667 * x - 0.745 * y
    return (q > 6.3) & (q < 14.5) & (np.abs(p) < 3.6)


# The key evidence: one leaf of each world, side by side on the hummock.
B = Batch()
r2 = np.random.default_rng(401)
soft = lambda x, y: sum(ground(x + dx, y + dy) for dx, dy in ((0, 0), (.09, 0), (-.09, 0), (0, .09), (0, -.09))) / 5
leaves(B, "glos", [[0.98, 2.62, 0]], flatR(np.array([math.radians(172)]), 1), 1.56, 0.41, r2, bend=0.0, fold=0.10, wave=0.020, tone=0.10, mat=0, nu=61, nv=181, drape=soft, lift=0.055, curl=0.10)
leaves(B, "gig", [[-0.80, 3.32, 0]], flatR(np.array([math.radians(5)]), 1), 1.78, 0.80, r2, bend=0.0, fold=0.05, wave=0.022, tone=0.12, mat=1, nu=81, nv=201, drape=soft, lift=0.055, curl=0.09)
B.build("leaf_pair", [GLOS, GIG])

DRY = ((0.0, (0.020, 0.013, 0.008)), (0.25, (0.062, 0.037, 0.019)), (0.50, (0.140, 0.082, 0.037)), (0.75, (0.255, 0.170, 0.066)), (0.92, (0.210, 0.190, 0.060)), (1.0, (0.110, 0.140, 0.038)))
LIT = [veined("lit_glos", "glos", DRY, (0.27, 0.205, 0.105), 0.10, 0.62, 0.45), veined("lit_gig", "gig", DRY, (0.27, 0.205, 0.105), 0.10, 0.60, 0.45), veined("lit_tae", "tae", DRY, (0.27, 0.205, 0.105), 0.10, 0.62, 0.40)]
B = Batch()
for kind, mat, n, (l0, l1), ratio, (nu, nv) in (("glos", 0, 900, (0.55, 1.6), 0.25, (7, 15)), ("gig", 1, 260, (0.9, 1.9), 0.46, (11, 41)), ("strap", 2, 150, (0.8, 1.9), 0.15, (5, 13))):
    x, y = spread(n * 3, 1.0, 17, 0.62)
    s, w = sw(x, y)
    ok = (s < edge(w) - 1.0) & (h1(x, y) > -0.02) & (np.hypot((x - 0.25) / 2.35, (y - 3.05) / 1.65) > 1) & (steep(x, y) < 0.42) & ~in_gully(x, y) & (np.hypot(x - AM[0] - 0.3, y - AM[1]) > 1.65) & (fbm(x / 2.3, y / 2.3, 2, seed=81) > -0.22)
    x, y = x[ok][:n], y[ok][:n]
    n = len(x)
    L = rng.uniform(l0, l1, n)
    leaves(B, kind, np.stack([x, y, 0 * x], -1), flatR(rng.uniform(0, 6.28, n), n), L, L * ratio * rng.uniform(0.85, 1.15, n), rng, bend=0.0, fold=rng.uniform(0, 0.25, n), wave=0.05, tone=rng.uniform(-1, 0.75, n), mat=mat, nu=nu, nv=nv,
           drape=drape, lift=rng.uniform(0.012, 0.060, n), curl=rng.uniform(0.02, 0.32, n))
# Leaves and small debris on the floor of the gully.
q, p = rng.uniform(5.2, 14.5, 330), rng.normal(0, 0.75, 330)
x, y = 0.745 * q + 0.667 * p, 0.667 * q - 0.745 * p
ok = (np.hypot(x - NODE_XY["d"][0], y - NODE_XY["d"][1]) > 0.9) & (steep(x, y) < 0.55) & (fbm(x / 1.4, y / 1.4, 2, seed=85) > -0.08)
x, y = x[ok][:120], y[ok][:120]
for kind, mat, pick, ratio, (nu, nv) in (("glos", 0, np.arange(len(x)) % 4 > 0, 0.25, (7, 15)), ("gig", 1, np.arange(len(x)) % 4 == 0, 0.46, (11, 41))):
    k = int(pick.sum())
    L = rng.uniform(0.40, 1.25, k)
    leaves(B, kind, np.stack([x[pick], y[pick], 0 * x[pick]], -1), flatR(rng.uniform(0, 6.28, k), k), L, L * ratio, rng, bend=0.0, fold=rng.uniform(0, 0.2, k), wave=0.05, tone=rng.uniform(-1, 0.5, k), mat=mat, nu=nu, nv=nv,
           drape=lambda x, y: ground(x, y), lift=rng.uniform(0.012, 0.03, k), curl=rng.uniform(0.02, 0.22, k))
# Leaves blown on to the pools.
n = 170
a, q = rng.uniform(0, 6.28, n), rng.uniform(0, 1, n) ** 0.5
x, y = 7.2 + 4.1 * q * np.cos(a), -1.5 + 3.1 * q * np.sin(a)
ok = (h1(x, y) < -0.06) & (np.hypot(x - 3.4, y + 2.1) > 1.7)
x, y, n = x[ok], y[ok], ok.sum()
L = rng.uniform(0.6, 1.5, n)
leaves(B, "glos", np.stack([x, y, 0 * x], -1), flatR(rng.uniform(0, 6.28, n), n), L, L * 0.25, rng, bend=0.0, fold=0.02, wave=0.02, tone=rng.uniform(-0.6, 0.9, n), mat=0, nu=7, nv=15, drape=lambda x, y: 0 * x, lift=0.010, curl=0.05)
# What the last high water left on the strand: leaves from the thicket.
x, y = spread(5200, 1.5, 17, 0.7, NODE_XY["b"])
s, w = sw(x, y)
z = h1(x, y)
ok = (s > edge(w) + 1.3) & (np.abs(z - SEA - 0.085 - 0.05 * np.sin(w * 1.3)) < 0.045) & (fbm(x / 2.2, y / 2.2, 2, seed=83) > -0.12)
x, y = x[ok][:240], y[ok][:240]
n = len(x)
pick = rng.uniform(0, 1, n)
for kind, mat, m_, ratio, (nu, nv) in (("glos", 0, pick < 0.72, 0.25, (7, 15)), ("gig", 1, (pick >= 0.72) & (pick < 0.90), 0.46, (11, 41)), ("strap", 2, pick >= 0.90, 0.14, (5, 13))):
    k = m_.sum()
    L = rng.uniform(0.45, 1.45, k)
    leaves(B, kind, np.stack([x[m_], y[m_], 0 * x[m_]], -1), flatR(rng.uniform(0, 6.28, k), k), L, L * ratio, rng, bend=0.0, fold=rng.uniform(0, 0.2, k), wave=0.05, tone=rng.uniform(-1, 0.1, k), mat=mat, nu=nu, nv=nv,
           drape=lambda x, y: ground(x, y), lift=rng.uniform(0.012, 0.03, k), curl=rng.uniform(0.02, 0.28, k))
B.build("litter", LIT)
STRAND = (x, y)

# Twigs, bits of fern, crumbs.
B = Batch()
x, y = spread(700, 0.5, 15, 0.62)
s, w = sw(x, y)
ok = (s < edge(w) - 0.8) & (h1(x, y) > 0.0) & (np.hypot((x - 0.10) / 1.40, (y - 3.05) / 0.92) > 1) & (steep(x, y) < 0.45) & (np.hypot(x - AM[0], y - AM[1]) > 1.1)
for a, b in zip(x[ok], y[ok]):
    h, Lt = rng.uniform(0, 6.28), rng.uniform(0.25, 1.9)
    t = np.linspace(-0.5, 0.5, 9)
    px, py = a + t * Lt * math.cos(h) + 0.06 * np.sin(t * 7), b + t * Lt * math.sin(h)
    v, f, uv = tube(np.stack([px, py, h1(px, py) + 0.02], -1), rng.uniform(0.010, 0.034) * (1.1 - 0.5 * np.abs(t)), 6, (2, 1))
    B.add(v, f, uv, mat=0)
for a, b in zip(STRAND[0][::2] + 0.15, STRAND[1][::2] + 0.1):
    h, Lt = rng.uniform(0, 6.28), rng.uniform(0.2, 1.3)
    t = np.linspace(-0.5, 0.5, 9)
    px, py = a + t * Lt * math.cos(h) + 0.05 * np.sin(t * 7), b + t * Lt * math.sin(h)
    v, f, uv = tube(np.stack([px, py, h1(px, py) + 0.015], -1), rng.uniform(0.008, 0.024) * (1.1 - 0.5 * np.abs(t)), 6, (2, 1))
    B.add(v, f, uv, mat=0)
B.build("twigs", [TWIG])
CR = material("crumbs", lambda g: g.bsdf(g.mix(g.rand(), (0.020, 0.015, 0.010), (0.170, 0.115, 0.065)), 0.9, g.bump(g.noise(g.coord("Object"), 4, 5), 0.6, 0.1)))
crumbs = rock_variants(5, CR, seed=9, detail=2, angular=0.8, prefix="crumb")
x, y = spread(15000, 0.3, 14, 0.62)
s, w = sw(x, y)
ok = (s < edge(w) - 0.5) & (h1(x, y) > -0.02)
x, y = x[ok], y[ok]
scatter("crumbs", crumbs, np.stack([x, y, h1(x, y) + 0.002], -1), rng.uniform(-1, 1, (len(x), 3)) * [0.6, 0.6, 3.14], rng.uniform(0.18, 1, len(x)) ** 2.4 * 0.050 + 0.006, rng.integers(0, 5, len(x)))
q, p = rng.uniform(4.5, 14.5, 5200), rng.normal(0, 0.95, 5200)
x, y = 0.745 * q + 0.667 * p, 0.667 * q - 0.745 * p
ok = steep(x, y) < 0.9
x, y = x[ok], y[ok]
scatter("gully_crumbs", crumbs, np.stack([x, y, h1(x, y) + 0.002], -1), rng.uniform(-1, 1, (len(x), 3)) * [0.6, 0.6, 3.14], rng.uniform(0.15, 1, len(x)) ** 3 * 0.060 + 0.006, rng.integers(0, 5, len(x)))
log("litter")


# ─── THE ANIMAL ─────────────────────────────────────────────────────────────
def branchiosaurid(name, mat, eye):
    """Small amphibian with a broad flat head; snout at +X, length 1.42 with a restored tail."""
    B = Batch()
    swing = lambda d: 0.075 * math.sin(d * 5.2 + 0.4) * smooth(0.25, 0.7, np.array(d)) - 0.03
    rows = [(d, w, h, z) for d, w, h, z in ((0.0, .030, .012, .085), (0.025, .072, .024, .086), (0.07, .106, .036, .089), (0.14, .140, .047, .092), (0.21, .163, .054, .090), (0.265, .165, .056, .086), (0.32, .128, .056, .080),
                                               (0.40, .112, .064, .076), (0.55, .126, .074, .078), (0.72, .130, .076, .078), (0.88, .108, .068, .072), (1.0, .080, .058, .066), (1.08, .052, .052, .062), (1.2, .026, .050, .058), (1.33, .014, .036, .052), (1.42, .005, .012, .046))]
    body(B, [(-d, float(swing(d)), z, w, h) for d, w, h, z in rows], 170, 40)
    for sd in (-1, 1):
        ball(B, (-0.128, float(swing(0.128)) + sd * 0.078, 0.126), 0.036, 16)
        st = 0.05 * sd
        y0 = float(swing(0.40))
        E, H = np.array([-0.46 - st, y0 + sd * 0.235, 0.060]), np.array([-0.385 - st, y0 + sd * 0.292, 0.012])
        limb(B, [(-0.385, y0 + sd * .06, .080, .040), (-0.42 - st * .5, y0 + sd * .155, .078, .031), (*E, .023), (*(E * .45 + H * .55), .019), (*H, .017)], 22, 12)
        for q in (-0.75, -0.25, 0.25, 0.75):
            a = q + sd * 0.55
            e = H + np.array([math.cos(a) * .070, math.sin(a) * .070, -0.012])
            limb(B, [(*H, .013), (*(H * .5 + e * .5 + [0, 0, .006]), .010), (*e, .0065)], 8, 8)
        y0 = float(swing(1.0))
        E, H = np.array([-0.905 + st, y0 + sd * 0.200, 0.070]), np.array([-0.985 + st, y0 + sd * 0.265, 0.012])
        limb(B, [(-1.0, y0 + sd * .04, .066, .040), (-0.955 + st * .5, y0 + sd * .12, .074, .034), (*E, .025), (*(E * .45 + H * .55), .020), (*H, .017)], 22, 12)
        for q in (-0.9, -0.45, 0.0, 0.45, 0.9):
            a = q + sd * 0.75
            e = H + np.array([math.cos(a) * .078, math.sin(a) * .078, -0.012])
            limb(B, [(*H, .013), (*(H * .5 + e * .5 + [0, 0, .006]), .010), (*e, .0065)], 8, 8)
    ob = fuse(B.build(name, mat), 0.0062, 3)
    G = Batch()
    for sd in (-1, 1):
        ball(G, (-0.122, float(swing(0.128)) + sd * 0.092, 0.137), 0.0275, 18)
    return [ob, G.build(name + "eye", eye)]


def skin(g):
    p = g.coord("Object")
    n, f = g.noise(p, 5.5, 6, 0.6), g.noise(p, 26, 5, 0.65)
    z = g.xyz(g.geo("Normal"))[2]
    top = g.mix(g.step(0.42, 0.60, n), (0.085, 0.050, 0.020), (0.300, 0.185, 0.070))
    top = g.mix(g.step(0.60, 0.68, g.noise(p, 11, 4, 0.55)) * 0.75, top, (0.022, 0.014, 0.008))
    c = g.mix(g.step(-0.45, 0.25, z + (n - 0.5) * 0.4), (0.36, 0.285, 0.170), top)
    return g.bsdf(c, 0.34, g.bump(g.voronoi(p, 62) * 0.5 + f * 0.5, 0.35, 0.006), Specular_IOR_Level=0.55, Coat_Weight=0.45, Coat_Roughness=0.14)


SKIN = material("skin", skin)
EYE = material("eye", lambda g: g.bsdf(g.mix(g.step(0.60, 0.66, g.vm("LENGTH", g.vm("MULTIPLY", g.geo("Normal"), (0.5, 1, 0.75)))), (0.004, 0.003, 0.002), (0.16, 0.105, 0.025)), 0.06, Coat_Weight=1.0))
group("amphibian", branchiosaurid("amph", SKIN, EYE), (AM[0], AM[1], h1([AM[0] + 0.3], [AM[1] - 0.2])[0] + 0.03), math.radians(158), 1.0, math.radians(arg("apitch", 6.0)))
log("animal")

# ─── THE BANK AND THE SHORE ─────────────────────────────────────────────────
ROOT = material("root", lambda g: g.bsdf(g.mix(g.noise(g.pos(), 6, 6), (0.030, 0.018, 0.010), (0.155, 0.092, 0.045)), 0.85, g.bump(g.noise(g.pos(), 22, 4), 0.6, 0.012)))
FILM = ((0.0, (0.012, 0.0085, 0.006)), (0.5, (0.030, 0.019, 0.012)), (1.0, (0.075, 0.045, 0.024)))
CARB = [veined("carb_glos", "glos", FILM, (0.115, 0.078, 0.045), 0.0, 0.40, 0.55), veined("carb_gig", "gig", FILM, (0.115, 0.078, 0.045), 0.0, 0.40, 0.60)]
B = Batch()
r2 = np.random.default_rng(501)


def root(B, w0, z0, z1, r, out, depth=1):
    """A root on the cut face, following its relief."""
    n = max(5, int(abs(z0 - z1) / 0.06))
    t = np.linspace(0, 1, n)
    w = w0 + np.cumsum(r2.normal(0, 0.030, n)) + r2.normal(0, 0.20) * t
    z = z0 + (z1 - z0) * t
    P = bank_point(w, z, out)
    v, f, uv = tube(P, r * (1.08 - 0.75 * t), 6)
    B.add(v, f, uv, mat=0)
    if depth:
        for _ in range(3):
            i = r2.integers(1, n - 2)
            root(B, w[i], z[i], z[i] + (z1 - z0) * r2.uniform(0.15, 0.45), r * 0.5, out, 0)


for _ in range(150):       # in place: from the peat and the leaf beds down into the clay
    w = 4 + 2.5 * math.sinh(r2.uniform(-2.6, 2.9))
    zt0, zf0 = (v[0, 0] for v in bank_z(np.array([[w]])))
    if zt0 < -0.4:
        continue
    lv = warp(w)
    if r2.uniform() < 0.62:
        root(B, w, PEAT0 - lv + 0.10, max(zf0 + 0.05, PEAT0 - lv - r2.uniform(0.35, 0.8)), r2.uniform(0.014, 0.034), 0.012)
    else:
        z0 = r2.choice([LEAF1, LEAF2, 0.1]) - lv
        root(B, w, min(z0, zt0 - 0.05), z0 - r2.uniform(0.4, 1.3), r2.uniform(0.010, 0.024), 0.012)
for _ in range(70):        # hanging from the turf
    w = 4 + 2.5 * math.sinh(r2.uniform(-2.4, 2.7))
    zt0 = bank_z(np.array([[w]]))[0][0, 0]
    if zt0 < -0.4:
        continue
    o = bank_point(w, zt0 - 0.10, 0.02)[0]
    Lr, t = r2.uniform(0.3, 1.3), np.linspace(0, 1, 12)
    P = o + np.outer(t * 0.16 + 0.05 * np.sin(t * 6), [0.883, 0.469, 0]) + np.outer(0.06 * np.sin(t * 5 + w), [-0.469, 0.883, 0]) - np.outer(t * Lr, [0, 0, 1.0])
    v, f, uv = tube(P, r2.uniform(0.008, 0.022) * (1.1 - t), 5)
    B.add(v, f, uv, mat=0)
n = 330                    # leaf edges sticking out of the two leaf beds
w = 4 + 2.5 * np.sinh(r2.uniform(-2.7, 3.0, n))
lv = np.where(r2.uniform(0, 1, n) < 0.5, LEAF1, LEAF2)
z = lv - warp(w) + r2.normal(0, 0.022, n)
ok = bank_z(w[None])[0][0] > z + 0.15
w, z, n = w[ok], z[ok], ok.sum()
o = bank_point(w, z, -r2.uniform(0.25, 0.75, n))
a = r2.normal(0, 0.8, n)
d = np.stack([0.883 * np.cos(a) - 0.469 * np.sin(a), 0.469 * np.cos(a) + 0.883 * np.sin(a), r2.normal(-0.05, 0.08, n)], -1)
L = r2.uniform(0.7, 1.2, n)
leaves(B, "glos", o, frames(d, [0, 0, 1.0]), L, L * 0.26, r2, bend=0.35, fold=0.05, wave=0.03, tone=r2.uniform(-1, 1, n), mat=1, nu=5, nv=11)
# The same two leaf beds in the walls of the gully.
gq = np.repeat(np.linspace(6.6, 13.0, 170), 2) + r2.normal(0, 0.05, 340)
gs = np.tile([-1.0, 1.0], 170)
pp = np.linspace(0.6, 4.5, 90)
GX, GY = 0.745 * gq[:, None] + 0.667 * gs[:, None] * pp, 0.667 * gq[:, None] - 0.745 * gs[:, None] * pp
GZ = land(GX, GY)[0]
for bed, chance in ((LEAF1, 0.42), (LEAF2, 0.34), (0.12, 0.17)):
    hit = (GZ[:, 1:] >= bed) & (GZ[:, :-1] < bed)
    pick = np.flatnonzero(hit.any(1) & (r2.uniform(0, 1, 340) < chance))
    j = hit[pick].argmax(1) + 1
    o = np.stack([GX[pick, j], GY[pick, j], GZ[pick, j]], -1)
    inn = np.stack([0.667 * gs[pick], -0.745 * gs[pick], 0 * gs[pick]], -1)
    n = len(pick)
    if bed < 0:
        o = o + inn * r2.uniform(0.35, 0.80, n)[:, None] + np.stack([0 * j, 0 * j, r2.normal(-0.02, 0.06, n)], -1)
        L = r2.uniform(0.55, 1.05, n)
        d = -inn * 1.3 + np.stack([0.745 * np.ones(n), 0.667 * np.ones(n), 0 * gs[pick]], -1) * r2.normal(0, 0.55, n)[:, None] + np.stack([0 * j, 0 * j, r2.normal(-0.16, 0.10, n)], -1)
        big_ = r2.uniform(0, 1, n) < 0.25
        for kind, mm, k, ra in (("glos", 1, ~big_, 0.26), ("gig", 2, big_, 0.46)):
            leaves(B, kind, o[k], frames(d[k], [0, 0, 1.0]), L[k], L[k] * ra, r2, bend=0.18, fold=0.05, wave=0.03, tone=r2.uniform(-1, 1, k.sum()), mat=mm, nu=7, nv=17)
    else:                      # roots hanging from the turf
        for a, b in zip(o, inn):
            Lr, t = r2.uniform(0.3, 1.2), np.linspace(0, 1, 12)
            P = a + [0, 0, 0.05] + np.outer(-t * 0.30 - 0.06 * np.sin(t * 6), b) + np.outer(0.09 * np.sin(t * 5 + a[0] * 9), [0.745, 0.667, 0]) - np.outer(t * Lr, [0, 0, 1.0])
            v, f, uv = tube(P, r2.uniform(0.008, 0.024) * (1.1 - t), 5)
            B.add(v, f, uv, mat=0)
B.build("bank_roots", [ROOT] + CARB)

# A slab that broke out of a leaf bed: the leaves lie on it as dark films.
SLABMAT = material("slab", lambda g: g.bsdf(
    g.mix(g.step(0.32, 0.68, g.noise(g.vm("MULTIPLY", g.coord("Object"), (1.2, 1.2, 9)), 1.7, 7, 0.65)), (0.062, 0.061, 0.056), (0.150, 0.143, 0.128)), 0.84,
    g.bump(g.noise(g.vm("MULTIPLY", g.coord("Object"), (2, 2, 10)), 3.0, 7, 0.68), 0.8, 0.035)))


def slab(B, rx, ry, th, seed):
    na, nr = 160, 22
    a = np.linspace(0, 2 * np.pi, na, endpoint=False)
    rr = np.random.default_rng(seed)
    cut = np.full(na, 9.0)
    for k in range(7):     # straight broken sides
        b = k * 2 * np.pi / 7 + rr.uniform(-0.3, 0.3)
        cut = np.minimum(cut, rr.uniform(0.86, 1.05) / np.maximum(np.cos(a - b), 0.05))
    cut = np.minimum(cut, 1.25) * (1 + 0.008 * np.sin(a * 23) + 0.006 * np.sin(a * 41))
    top = lambda x, y: 0.022 * fbm(x * 1.3 + seed, y * 1.3, 4, seed=88) + 0.05 * fbm(x * 0.4 + seed, y * 0.4, 2, seed=89)
    rows = []
    for q in np.linspace(0, 1, nr):
        x, y = rx * cut * q * np.cos(a), ry * cut * q * np.sin(a)
        rows.append(np.stack([x, y, top(x, y)], -1))
    e = rows[-1]
    for q, k in ((0.25, 1.015), (0.5, 0.99), (0.75, 1.02), (1.0, 0.97)):
        rows.append(np.stack([e[:, 0] * k * (1 + 0.012 * np.sin(a * 31 + q * 9)), e[:, 1] * k, e[:, 2] - th * q], -1))
    rows.append(np.stack([0 * a, 0 * a, 0 * a - th], -1))
    v = np.concatenate(rows)
    i, j = np.meshgrid(np.arange(len(rows) - 1), np.arange(na), indexing="ij")
    k = (j + 1) % na
    B.add(v, np.stack([i * na + j, (i + 1) * na + j, (i + 1) * na + k, i * na + k], -1).reshape(-1, 4), mat=0)
    return top


B = Batch()
top = slab(B, 1.25, 0.95, 0.26, 3)
drp = lambda x, y: top(x, y)
r2 = np.random.default_rng(511)
leaves(B, "glos", [[-0.72, -0.42, 0]], flatR(np.array([0.62]), 1), 1.42, 0.37, r2, bend=0, fold=0, wave=0, tone=-0.1, mat=1, nu=31, nv=91, drape=drp, lift=0.007)
leaves(B, "gig", [[0.88, -0.48, 0]], flatR(np.array([2.02]), 1), 1.12, 0.52, r2, bend=0, fold=0, wave=0, tone=0.0, mat=2, nu=31, nv=91, drape=drp, lift=0.007)
leaves(B, "glos", [[-0.70, 0.62, 0], [-0.95, 0.05, 0]], flatR(np.array([0.25, 1.3]), 2), [0.85, 0.75], [0.22, 0.21], r2, bend=0, fold=0, wave=0, tone=0.3, mat=1, nu=15, nv=41, drape=drp, lift=0.006)
ob = B.build("slab", [SLABMAT] + CARB)
sb = bank_point(6.55, -3.05, 0.62)[0]
from mathutils import Matrix
eb = np.array([NODE_XY["b"][0], NODE_XY["b"][1], -1.95])
up = unit(unit(eb - sb) * 0.62 + np.array([0, 0, 0.78]))
xa = unit(np.cross([0, 0, 1.0], up))
M = np.stack([xa, np.cross(up, xa), up], -1)
ob.matrix_world = Matrix([[*M[0], sb[0]], [*M[1], sb[1]], [*M[2], sb[2] + 0.02], [0, 0, 0, 1]])

chunks = rock_variants(5, SLABMAT, seed=12, detail=4, angular=1.0, prefix="chunk")
pea = rock_variants(3, material("peatbit", lambda g: g.bsdf(g.mix(g.noise(g.coord("Object"), 3, 6), (0.010, 0.007, 0.005), (0.065, 0.042, 0.026)), 0.9, g.bump(g.noise(g.coord("Object"), 5, 6), 0.9, 0.12))), seed=13, detail=3, angular=0.8, prefix="peatbit")
for nm, col, n, big_, kinds in (("chunks", chunks, 330, 0.30, 5), ("peatbits", pea, 260, 0.16, 3)):
    w = 4 + 2.5 * np.sinh(rng.uniform(-3.0, 3.2, n))
    d = 0.75 + rng.exponential(0.42, n)
    x, y = xy(edge(w) + d, w)
    ok = (np.hypot(x - NODE_XY["b"][0], y - NODE_XY["b"][1]) > 1.6) & (np.hypot(x - sb[0], y - sb[1]) > 1.45) & (np.abs(0.667 * x - 0.745 * y) > 1.0) & (bank_z(w[None])[0][0] > -0.6)
    x, y, n = x[ok], y[ok], ok.sum()
    sz = big_ * rng.uniform(0.12, 1, n) ** 2.2 + 0.02
    zf1 = np.maximum(h1(x, y), -3.62)
    scatter(nm, col, np.stack([x, y, zf1 + sz * 0.15], -1), rng.uniform(-1, 1, (n, 3)) * [0.35, 0.35, 3.14], sz, rng.integers(0, kinds, n))


# Calcareous algae: branching strings of white beads (Mizzia), growing at the water's edge and washed up along it.
def beads(name, seed, stems, link=False):
    rng = np.random.default_rng(seed)
    B = Batch()

    def grow(p, d, n, r, forks):
        for i in range(n):
            p = p + d * r * 1.92
            d = unit(d + rng.normal(0, 0.10, 3) + [0, 0, 0.02])
            t = np.linspace(-1, 1, 6)
            v, f, uv = tube(p + np.outer(t * r * 0.99, d), r * np.sqrt(np.clip(1 - t ** 2, 0.02, 1)), 8)
            B.add(v, f, uv, mat=0, tone=rng.uniform(-0.5, 0.5))
        if forks and rng.uniform() < 0.9:
            for sg in (-1, 1):
                grow(p, unit(d + unit(np.cross(d, rng.normal(size=3))) * 0.55 * sg), max(3, int(n * rng.uniform(0.6, 0.9))), r * 0.92, forks - 1)
        else:
            m = 9
            blades(B, np.repeat(p[None], m, 0), spiral_dirs(m, d, rng, 0.6), 0.055, 0.007, 0.2, 2, mat=1, tone=0.3)

    for i in range(stems):
        a = rng.uniform(0, 6.28)
        grow(np.array([rng.normal(0, 0.10), rng.normal(0, 0.10), -0.02]), unit([math.cos(a) * 0.42, math.sin(a) * 0.42, 1.0]), int(rng.integers(5, 9)), rng.uniform(0.019, 0.026), 2)
    return B.build(name, [BEAD, TUFT], link=link)


BEAD = material("bead", lambda g: g.bsdf(g.mix(g.step(-0.4, 0.6, g.attr("tone") + (g.noise(g.pos(), 9, 4) - 0.5)), (0.52, 0.475, 0.365), (0.80, 0.77, 0.68)), 0.55, g.bump(g.voronoi(g.pos(), 160), 0.5, 0.003)))
TUFT = leaf_mat("tuft", (0.050, 0.110, 0.030), (0.150, 0.240, 0.060))
algae = collection("alg", [beads(f"m{i}", 610 + i, s) for i, s in enumerate((7, 11, 5))])
bx, by = NODE_XY["b"]
x, y = spread(2600, 1.7, 15, 0.75, NODE_XY["b"])
z = h1(x, y)
s, w = sw(x, y)
ok = (z < SEA - 0.24) & (fbm(x / 1.7, y / 1.7, 2, seed=91) > 0.0)
x, y, z = x[ok][:260], y[ok][:260], z[ok][:260]
scatter("algae", algae, np.stack([x, y, z], -1), np.stack([rng.normal(0, 0.15, len(x)), rng.normal(0, 0.15, len(x)), rng.uniform(0, 6.28, len(x))], -1), np.minimum(rng.uniform(0.38, 0.62, len(x)), (SEA - z) * 1.25), rng.integers(0, 3, len(x)))


wa = np.array([[13.9, 12.6], [14.35, 12.2], [13.5, 13.35], [14.7, 13.0]])
scatter("algae_dry", algae, np.stack([wa[:, 0], wa[:, 1], h1(wa[:, 0], wa[:, 1]) + 0.03], -1), [[1.35, 0.2, 0.4], [1.45, -0.1, 2.1], [1.4, 0.1, 4.0], [1.5, 0, 5.2]], np.array([0.62, 0.55, 0.60, 0.5]), [1, 0, 1, 2])


# Small smooth lamp shells (Cryptonella type) and grains on the strand.
def lampshell(name, seed):
    B = Batch()
    t, a = np.meshgrid(np.linspace(0, 1, 22), np.linspace(0, 2 * np.pi, 26, endpoint=False), indexing="ij")
    wd = 0.42 * np.sin(np.pi * t ** 0.62) ** 0.75
    v = np.stack([t - 0.5, wd * np.cos(a), wd * 0.55 * np.sin(a) * (1 + 0.12 * np.sign(np.sin(a))) + 0.05 * (1 - t) ** 3], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(21), np.arange(26), indexing="ij")
    k = (j + 1) % 26
    B.add(v, np.stack([i * 26 + j, i * 26 + k, (i + 1) * 26 + k, (i + 1) * 26 + j], -1).reshape(-1, 4), tone=t.ravel())
    return B.build(name, [SHELL], link=False)


SHELL = material("shell", lambda g: g.bsdf(g.mix(g.step(0.2, 0.8, g.m("FRACT", g.attr("tone") * 7) + (g.rand() - 0.5) * 0.5), (0.36, 0.30, 0.225), (0.62, 0.56, 0.45)), 0.42, Coat_Weight=0.15))
shells = collection("she", [lampshell("shell0", 1)])
x, y = spread(900, 1.3, 14, 0.7, NODE_XY["b"])
s, w = sw(x, y)
z = h1(x, y)
ok = (s - edge(w) > 1.8) & (z > SEA - 0.03) & (fbm(x / 2, y / 2, 2, seed=92) > 0.10)
x, y, z = x[ok][:60], y[ok][:60], z[ok][:60]
scatter("shells", shells, np.stack([x, y, z + 0.015], -1), rng.uniform(-1, 1, (len(x), 3)) * [0.5, 0.3, 3.14], rng.uniform(0.07, 0.17, len(x)), np.zeros(len(x), int))
GR = material("grain", lambda g: g.bsdf(g.mix(g.rand(), (0.40, 0.35, 0.27), (0.82, 0.79, 0.70)), 0.7))
grains = rock_variants(4, GR, seed=15, detail=2, angular=0.5, prefix="grain")
x, y = spread(12000, 0.4, 13, 0.62, NODE_XY["b"])
s, w = sw(x, y)
z = h1(x, y)
ok = (s - edge(w) > 1.3) & (z > SEA - 0.02) & (fbm(x / 1.1, y / 1.1, 3, seed=93) > -0.05)
x, y, z = x[ok], y[ok], z[ok]
scatter("grains", grains, np.stack([x, y, z + 0.004], -1), rng.uniform(0, 6, (len(x), 3)), rng.uniform(0.004, 0.016, len(x)), rng.integers(0, 4, len(x)))
log("shore")

# ─── LIGHT AND CAMERA ───────────────────────────────────────────────────────
HAZE["color"] = (0.63, 0.73, 0.78)
sky_world(SUN_AZ, SUN_EL, strength=arg("sky", 0.19), clouds=0.56, cloud_scale=0.50, seed=5.1, cloud_col=(1.18, 1.14, 1.06), shade_col=(0.58, 0.63, 0.68), dust=2.2, horizon_haze=0.85)
add_sun(SUN_AZ, SUN_EL, arg("sun", 5.4), (1, 0.92, 0.77), 0.8)



def fill(x, y, z, watt, size=1.6, color=(1.0, 0.97, 0.86)):
    """Light that the leaves around a clearing throw back: soft, unseen itself, no mirror image."""
    l = bpy.data.lights.new("fill", "POINT")
    l.energy, l.color, l.shadow_soft_size = watt * arg("fill", 1.0), color, size
    ob = bpy.data.objects.new("fill", l)
    ob.location = (x, y, z)
    ob.visible_camera = ob.visible_glossy = False
    bpy.context.scene.collection.objects.link(ob)


def fleck(x, y, z, watt, wide, far=5.0):
    """A sun fleck: light from the direction of the sun that found a gap in the crowns."""
    from mathutils import Vector
    l = bpy.data.lights.new("fleck", "SPOT")
    l.energy, l.color, l.shadow_soft_size, l.spot_size, l.spot_blend = watt, (1, 0.92, 0.77), 0.05, math.radians(wide), 0.55
    ob = bpy.data.objects.new("fleck", l)
    ob.location = [p + far * d for p, d in zip((x, y, z), SD)]
    ob.rotation_euler = Vector(SD).to_track_quat("Z", "Y").to_euler()
    ob.visible_camera = False
    bpy.context.scene.collection.objects.link(ob)


fleck(0.15, 3.1, 1.3, 520, 48, 3.0)
fleck(3.2, -2.05, 0.3, 230, 62, 1.6)
fill(2.6, -3.2, 2.2, 26, 0.5)
fleck(3.9, 6.1, 2.2, 1100, 46)
fill(0.8, 0.2, 5.6, 170)
fill(-2.4, -2.0, 5.0, 210)
fill(-3.4, 2.6, 4.6, 130)
fill(3.4, -5.6, 5.0, 230)
fill(6.6, 6.7, 3.0, 230)

NODES = {k: (x, y, float(h1([x], [y])[0]) + 1.62, 0) for k, (x, y) in NODE_XY.items()}
log({k: tuple(round(v, 3) for v in n) for k, n in NODES.items()})
if arg("tz", 0.0):   # test camera for close looks at single things
    NODES["a"] = (arg("tx", 0.0), arg("ty", 0.0), arg("tz", 0.0), 0)
render(NODES, "permian", exposure=arg("ev", 0.28), look="AgX - Medium High Contrast", bounces=arg("bo", 3))
