# Shared helpers for the code-only 360 scenes (Blender 5.2, run headless).
# Nothing here loads a model file: every surface comes from numpy functions.
import math
import os
import sys
import time

import bpy
import numpy as np

T0 = time.time()
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default):
    for a in ARGV:
        if a.startswith(name + "="):
            raw = a.split("=", 1)[1]
            return raw if isinstance(default, str) else type(default)(float(raw))
    return default


def log(*a):
    print(f"[{time.time() - T0:6.1f}s]", *a, flush=True)


# ─── NOISE ──────────────────────────────────────────────────────────────────
class Perlin:
    def __init__(self, seed):
        rng = np.random.default_rng(seed)
        self.p = np.concatenate([rng.permutation(256)] * 3)
        a = rng.uniform(0, 2 * np.pi, 256)
        self.gx, self.gy = np.cos(a), np.sin(a)

    def __call__(self, x, y):
        xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
        xf, yf = x - xi, y - yi
        xi, yi = xi & 255, yi & 255
        u, v = xf ** 3 * (xf * (xf * 6 - 15) + 10), yf ** 3 * (yf * (yf * 6 - 15) + 10)

        def g(ix, iy, dx, dy):
            h = self.p[self.p[ix] + iy] & 255
            return self.gx[h] * dx + self.gy[h] * dy

        a = g(xi, yi, xf, yf) * (1 - u) + g(xi + 1, yi, xf - 1, yf) * u
        b = g(xi, yi + 1, xf, yf - 1) * (1 - u) + g(xi + 1, yi + 1, xf - 1, yf - 1) * u
        return (a * (1 - v) + b * v) * 1.5


_cache = {}


def perlin(seed):
    if seed not in _cache:
        _cache[seed] = Perlin(seed)
    return _cache[seed]


def fbm(x, y, octaves=6, gain=0.5, lac=2.03, seed=0):
    out, amp, norm = np.zeros_like(x, dtype=float), 1.0, 0.0
    for i in range(octaves):
        out += amp * perlin(seed + i)(x, y)
        norm += amp
        x, y, amp = x * lac + 17.3, y * lac - 9.1, amp * gain
    return out / norm


def ridged(x, y, octaves=6, gain=0.5, lac=2.03, seed=0):
    out, amp, norm, w = np.zeros_like(x, dtype=float), 1.0, 0.0, 1.0
    for i in range(octaves):
        n = 1 - np.abs(perlin(seed + i)(x, y)) * 1.6
        n = np.clip(n, 0, 1) ** 2 * w
        w = np.clip(n * 1.8, 0, 1)
        out += amp * n
        norm += amp
        x, y, amp = x * lac + 31.7, y * lac + 5.3, amp * gain
    return out / norm


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ─── MESHES ─────────────────────────────────────────────────────────────────
def mesh_object(name, verts, faces, mat=None, uv=None, attrs=None, smooth_shade=True, link=True):
    """verts (N,3); faces: (M,3) or (M,4) int array, or a list of such arrays."""
    faces = faces if isinstance(faces, list) else [faces]
    faces = [np.asarray(f, dtype=np.int32) for f in faces if len(f)]
    me = bpy.data.meshes.new(name)
    verts = np.asarray(verts, dtype=np.float32)
    me.vertices.add(len(verts))
    me.vertices.foreach_set("co", verts.ravel())
    loops = np.concatenate([f.ravel() for f in faces])
    sizes = np.concatenate([np.full(len(f), f.shape[1], dtype=np.int32) for f in faces])
    starts = np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype(np.int32)
    me.loops.add(len(loops))
    me.loops.foreach_set("vertex_index", loops)
    me.polygons.add(len(sizes))
    me.polygons.foreach_set("loop_start", starts)
    if uv is not None:
        layer = me.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", np.asarray(uv, dtype=np.float32)[loops].ravel())
    for key, val in (attrs or {}).items():
        a = me.attributes.new(key, "FLOAT", "POINT")
        a.data.foreach_set("value", np.asarray(val, dtype=np.float32).ravel())
    me.update(calc_edges=True)
    me.validate()
    if smooth_shade:
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), dtype=bool))
    if mat:
        me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    if link:
        bpy.context.scene.collection.objects.link(ob)
    return ob


def polar_terrain(name, height, mat, r0=0.25, r1=6000.0, nr=700, nt=1500, center=(0, 0), attrs=None):
    """A disc whose rings grow with distance: fine under the visitor, coarse far away."""
    r = r0 * (r1 / r0) ** np.linspace(0, 1, nr)
    t = np.linspace(0, 2 * np.pi, nt, endpoint=False)
    R, TH = np.meshgrid(r, t, indexing="ij")
    X, Y = center[0] + R * np.cos(TH), center[1] + R * np.sin(TH)
    out = height(X, Y)
    Z, extra = out if isinstance(out, tuple) else (out, {})
    c = height(np.array([[center[0]]], float), np.array([[center[1]]], float))
    cz, cextra = c if isinstance(c, tuple) else (c, {})
    verts = np.concatenate([np.stack([X, Y, Z], -1).reshape(-1, 3), [[center[0], center[1], float(cz[0, 0])]]])
    i = np.arange(nr - 1)[:, None] * nt
    j = np.arange(nt)[None, :]
    k = (j + 1) % nt
    quads = np.stack([i + j, i + nt + j, i + nt + k, i + k], -1).reshape(-1, 4)
    jj = np.arange(nt)
    tris = np.stack([np.full(nt, nr * nt), jj, (jj + 1) % nt], -1)
    at = {k2: np.concatenate([v.ravel(), cextra[k2].ravel()]) for k2, v in extra.items()}
    return mesh_object(name, verts, [quads, tris], mat, attrs=at)


def tube(path, radii, sides=12, uv_scale=(1, 1), cap=True, squash=None, twist=0.0):
    """Loft circles along a path. Returns verts, [quads, tris], uv."""
    P = np.asarray(path, float)
    n = len(P)
    rad = np.broadcast_to(np.asarray(radii, float), (n,))
    tan = np.gradient(P, axis=0)
    tan /= np.linalg.norm(tan, axis=1, keepdims=True) + 1e-9
    ref = np.array([0, 0, 1.0]) if abs(tan[0][2]) < 0.9 else np.array([1.0, 0, 0])
    N = np.zeros_like(P)
    u = np.cross(tan[0], ref)
    u /= np.linalg.norm(u)
    for i in range(n):
        u = u - tan[i] * np.dot(u, tan[i])
        u /= np.linalg.norm(u) + 1e-9
        N[i] = u
    B = np.cross(tan, N)
    a = np.linspace(0, 2 * np.pi, sides + 1) + twist
    sq = np.ones((n, 2)) if squash is None else np.asarray(squash, float)
    ring = P[:, None] + rad[:, None, None] * (
        np.cos(a)[None, :, None] * N[:, None] * sq[:, 0, None, None] + np.sin(a)[None, :, None] * B[:, None] * sq[:, 1, None, None])
    dist = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    uv = np.stack(np.meshgrid(dist * uv_scale[1], np.linspace(0, 1, sides + 1) * uv_scale[0], indexing="ij")[::-1], -1)
    m = sides + 1
    i, j = np.meshgrid(np.arange(n - 1), np.arange(sides), indexing="ij")
    quads = np.stack([i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j], -1).reshape(-1, 4)
    verts, uvs, tris = ring.reshape(-1, 3), uv.reshape(-1, 2), []
    if cap:
        for end, flip in ((0, True), (n - 1, False)):
            c = len(verts)
            verts = np.concatenate([verts, [P[end]]])
            uvs = np.concatenate([uvs, [[0.5, dist[end] * uv_scale[1]]]])
            jj = np.arange(sides)
            f = np.stack([np.full(sides, c), end * m + jj, end * m + jj + 1], -1)
            tris.append(f[:, ::-1] if flip else f)
    return verts, [quads] + tris, uvs


class Batch:
    """Collects many small pieces into one mesh."""

    def __init__(self):
        self.v, self.f, self.u, self.n = [], {3: [], 4: []}, [], 0
        self.a, self.mi = {}, {3: [], 4: []}

    def add(self, verts, faces, uv=None, mat=0, **attrs):
        verts = np.asarray(verts, float)
        for f in faces if isinstance(faces, list) else [faces]:
            f = np.asarray(f)
            if len(f):
                self.f[f.shape[1]].append(f + self.n)
                self.mi[f.shape[1]].append(np.full(len(f), mat, dtype=np.int32))
        self.v.append(verts)
        self.u.append(np.zeros((len(verts), 2)) if uv is None else np.asarray(uv, float))
        for k in set(self.a) | set(attrs):
            self.a.setdefault(k, [np.zeros(self.n)] if self.n else [])
            self.a[k].append(np.broadcast_to(np.asarray(attrs.get(k, 0.0), float), (len(verts),)))
        self.n += len(verts)

    def build(self, name, mats, **kw):
        mats = mats if isinstance(mats, (list, tuple)) else [mats]
        faces = [np.concatenate(self.f[k]) for k in (4, 3) if self.f[k]]
        ob = mesh_object(name, np.concatenate(self.v), faces, None, uv=np.concatenate(self.u),
                         attrs={k: np.concatenate(v) for k, v in self.a.items()}, **kw)
        for m in mats:
            ob.data.materials.append(m)
        idx = np.concatenate([np.concatenate(self.mi[k]) for k in (4, 3) if self.mi[k]])
        if len(idx) == len(ob.data.polygons):
            ob.data.polygons.foreach_set("material_index", idx)
        else:
            log("WARN material index mismatch", name, len(idx), len(ob.data.polygons))
        return ob


def rot(axis, angle):
    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(angle) * K + (1 - math.cos(angle)) * K @ K


def rock_variants(count, mat, seed=1, detail=4, angular=0.5, prefix="rock"):
    """Displaced icospheres in their own hidden collection, for scatter()."""
    import bmesh
    col = bpy.data.collections.new(prefix)
    rng = np.random.default_rng(seed)
    for i in range(count):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=1)
        co = np.array([v.co[:] for v in bm.verts])
        # Flat cuts make broken faces, low noise keeps them from looking machined.
        for _ in range(int(5 + 9 * angular)):
            nrm = rng.normal(size=3)
            nrm /= np.linalg.norm(nrm)
            lim = rng.uniform(0.62, 0.92)
            d = co @ nrm
            co -= np.outer(np.clip(d - lim, 0, None), nrm) * 0.95
        s = rng.uniform(0, 100, 3)
        for f, amp in ((1.3, 0.16), (3.1, 0.07), (8.0, 0.025)):
            co *= (1 + amp * (perlin(seed + 40)(co[:, 0] * f + s[0], co[:, 1] * f + co[:, 2] * f * 0.7 + s[1])
                              + perlin(seed + 41)(co[:, 2] * f + s[2], co[:, 1] * f - co[:, 0] * f * 0.6)))[:, None]
        co *= np.array([rng.uniform(0.8, 1.25), rng.uniform(0.7, 1.05), rng.uniform(0.5, 0.8)])
        faces = np.array([[v.index for v in f.verts] for f in bm.faces])
        bm.free()
        ob = mesh_object(f"{prefix}{i:02d}", co, faces, mat, link=False)
        col.objects.link(ob)
    return col


def scatter(name, col, pos, rotation, scale, index):
    """Instances the objects of a collection on points (one geometry-nodes modifier)."""
    pos = np.asarray(pos, float)
    n = len(pos)
    me = bpy.data.meshes.new(name)
    me.vertices.add(n)
    me.vertices.foreach_set("co", pos.astype(np.float32).ravel())
    scale = np.asarray(scale, float)
    if scale.ndim == 1:
        scale = np.repeat(scale[:, None], 3, 1)
    for key, val, kind in (("i_rot", rotation, "FLOAT_VECTOR"), ("i_scl", scale, "FLOAT_VECTOR"), ("i_idx", index, "INT")):
        a = me.attributes.new(key, kind, "POINT")
        if kind == "INT":
            a.data.foreach_set("value", np.asarray(val, dtype=np.int32))
        else:
            a.data.foreach_set("vector", np.asarray(val, dtype=np.float32).ravel())
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    gin, gout = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    inst, ci = N.new("GeometryNodeInstanceOnPoints"), N.new("GeometryNodeCollectionInfo")
    ci.inputs["Collection"].default_value = col
    ci.inputs["Separate Children"].default_value = True
    ci.inputs["Reset Children"].default_value = True

    def attr(key, kind):
        a = N.new("GeometryNodeInputNamedAttribute")
        a.data_type = kind
        a.inputs["Name"].default_value = key
        return a.outputs[0]

    L.new(gin.outputs[0], inst.inputs["Points"])
    L.new(ci.outputs[0], inst.inputs["Instance"])
    inst.inputs["Pick Instance"].default_value = True
    L.new(attr("i_idx", "INT"), inst.inputs["Instance Index"])
    L.new(attr("i_rot", "FLOAT_VECTOR"), inst.inputs["Rotation"])
    L.new(attr("i_scl", "FLOAT_VECTOR"), inst.inputs["Scale"])
    L.new(inst.outputs[0], gout.inputs[0])
    ob.modifiers.new("scatter", "NODES").node_group = ng
    return ob


# ─── SHADERS ────────────────────────────────────────────────────────────────
class V:
    """A node socket that can be used in arithmetic."""

    def __init__(self, g, sock):
        self.g, self.s = g, sock

    def __add__(a, b): return a.g.m("ADD", a, b)
    def __radd__(a, b): return a.g.m("ADD", b, a)
    def __sub__(a, b): return a.g.m("SUBTRACT", a, b)
    def __rsub__(a, b): return a.g.m("SUBTRACT", b, a)
    def __mul__(a, b): return a.g.m("MULTIPLY", a, b)
    def __rmul__(a, b): return a.g.m("MULTIPLY", b, a)
    def __truediv__(a, b): return a.g.m("DIVIDE", a, b)
    def __pow__(a, b): return a.g.m("POWER", a, b)


class Graph:
    def __init__(self, tree):
        self.t = tree
        tree.nodes.clear()

    def node(self, kind, **props):
        n = self.t.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def put(self, sock, val):
        if val is None:
            return
        if isinstance(val, V):
            self.t.links.new(val.s, sock)
        elif isinstance(val, bpy.types.NodeSocket):
            self.t.links.new(val, sock)
        elif isinstance(val, (tuple, list)):
            sock.default_value = tuple(val) + ((1.0,) if len(val) == 3 and len(sock.default_value) == 4 else ())
        else:
            sock.default_value = val

    def m(self, op, a, b=None, c=None, clamp=False):
        n = self.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            if v is not None:
                self.put(n.inputs[i], v)
        return V(self, n.outputs[0])

    def vm(self, op, a, b=None, scale=None):
        n = self.node("ShaderNodeVectorMath", operation=op)
        self.put(n.inputs[0], a)
        if b is not None:
            self.put(n.inputs[1], b)
        if scale is not None:
            self.put(n.inputs["Scale"], scale)
        return V(self, n.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else n.outputs[0])

    def xyz(self, v):
        n = self.node("ShaderNodeSeparateXYZ")
        self.put(n.inputs[0], v)
        return [V(self, o) for o in n.outputs]

    def vec(self, x, y, z):
        n = self.node("ShaderNodeCombineXYZ")
        for i, v in enumerate((x, y, z)):
            self.put(n.inputs[i], v)
        return V(self, n.outputs[0])

    def coord(self, which="Object"):
        return V(self, self.node("ShaderNodeTexCoord").outputs[which])

    def pos(self):
        return V(self, self.node("ShaderNodeNewGeometry").outputs["Position"])

    def geo(self, which):
        return V(self, self.node("ShaderNodeNewGeometry").outputs[which])

    def attr(self, name):
        return V(self, self.node("ShaderNodeAttribute", attribute_name=name).outputs["Fac"])

    def rand(self):
        return V(self, self.node("ShaderNodeObjectInfo").outputs["Random"])

    def noise(self, vec, scale=1.0, detail=6.0, rough=0.55, distortion=0.0):
        n = self.node("ShaderNodeTexNoise")
        self.put(n.inputs["Vector"], vec)
        for k, v in (("Scale", scale), ("Detail", detail), ("Roughness", rough), ("Distortion", distortion)):
            self.put(n.inputs[k], v)
        return V(self, n.outputs[0])

    def voronoi(self, vec, scale=1.0, feature="F1", out=0, randomness=1.0):
        n = self.node("ShaderNodeTexVoronoi", feature=feature)
        self.put(n.inputs["Vector"], vec)
        self.put(n.inputs["Scale"], scale)
        self.put(n.inputs["Randomness"], randomness)
        return V(self, n.outputs[out])

    def step(self, a, b, x):
        n = self.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        self.put(n.inputs["Value"], x)
        self.put(n.inputs["From Min"], a)
        self.put(n.inputs["From Max"], b)
        return V(self, n.outputs[0])

    def mix(self, fac, a, b):
        n = self.node("ShaderNodeMix", data_type="RGBA")
        self.put(n.inputs[0], fac)
        self.put(n.inputs[6], a)
        self.put(n.inputs[7], b)
        return V(self, n.outputs[2])

    def ramp(self, fac, *stops):
        n = self.node("ShaderNodeValToRGB")
        self.put(n.inputs[0], fac)
        e = n.color_ramp.elements
        while len(e) < len(stops):
            e.new(0.5)
        for el, (p, c) in zip(e, stops):
            el.position, el.color = p, tuple(c) + (1.0,)
        return V(self, n.outputs[0])

    def bump(self, height, strength=0.5, distance=0.1, normal=None):
        n = self.node("ShaderNodeBump")
        self.put(n.inputs["Strength"], strength)
        self.put(n.inputs["Distance"], distance)
        self.put(n.inputs["Height"], height)
        if normal is not None:
            self.put(n.inputs["Normal"], normal)
        return V(self, n.outputs[0])

    def bsdf(self, color, rough=0.8, normal=None, **kw):
        n = self.node("ShaderNodeBsdfPrincipled")
        self.put(n.inputs["Base Color"], color)
        self.put(n.inputs["Roughness"], rough)
        if normal is not None:
            self.put(n.inputs["Normal"], normal)
        for k, v in kw.items():
            self.put(n.inputs[k.replace("_", " ")], v)
        return n.outputs[0]

    def emission(self, color, strength=1.0):
        n = self.node("ShaderNodeEmission")
        self.put(n.inputs[0], color)
        self.put(n.inputs[1], strength)
        return n.outputs[0]

    def mix_shader(self, fac, a, b):
        n = self.node("ShaderNodeMixShader")
        self.put(n.inputs[0], fac)
        self.t.links.new(a, n.inputs[1])
        self.t.links.new(b, n.inputs[2])
        return n.outputs[0]

    def out(self, shader, kind="ShaderNodeOutputMaterial"):
        self.t.links.new(shader, self.node(kind).inputs[0])


HAZE = {"color": (0.55, 0.66, 0.8), "density": 0.0, "sun": (0, 0, 1), "glow": (1.0, 0.9, 0.75), "strength": 1.0}


def material(name, build):
    """build(g) returns a surface shader; distance haze is added to every material."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    g = Graph(mat.node_tree)
    surf = build(g)
    if HAZE["density"] > 0:
        # Air (or water) between the visitor and the surface, without volume noise.
        d = V(g, g.node("ShaderNodeCameraData").outputs["View Distance"])
        fac = 1 - g.m("EXPONENT", d * -HAZE["density"])
        view = g.vm("SCALE", g.geo("Incoming"), scale=-1.0)
        toward = g.m("MAXIMUM", g.vm("DOT_PRODUCT", view, HAZE["sun"]), 0.0) ** 6
        col = HAZE["color"](g, view) if callable(HAZE["color"]) else HAZE["color"]
        surf = g.mix_shader(fac, surf, g.emission(g.mix(toward * 0.55, col, HAZE["glow"]), HAZE["strength"]))
    g.out(surf)
    return mat


def sun_dir(azimuth, elevation):
    a, e = math.radians(azimuth), math.radians(elevation)
    return (math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))


def add_sun(azimuth, elevation, strength=4.0, color=(1, 0.95, 0.88), angle=0.6):
    from mathutils import Vector
    l = bpy.data.lights.new("sun", "SUN")
    l.energy, l.color, l.angle = strength, color, math.radians(angle)
    ob = bpy.data.objects.new("sun", l)
    ob.rotation_euler = Vector(sun_dir(azimuth, elevation)).to_track_quat("Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(ob)
    return ob


def sky_world(azimuth, elevation, strength=0.35, clouds=0.5, cloud_scale=0.35, seed=0.0, cloud_col=(1, 1, 1), shade_col=(0.45, 0.5, 0.6),
              air=1.0, dust=1.0, horizon_haze=0.35, cloud_strength=1.0, streak=1.0):
    """Physical sky plus flat procedural clouds that recede to the horizon."""
    w = bpy.data.worlds.new("sky")
    bpy.context.scene.world = w
    w.use_nodes = True
    g = Graph(w.node_tree)
    sky = g.node("ShaderNodeTexSky", sky_type="MULTIPLE_SCATTERING")
    sky.sun_disc = False
    sky.sun_elevation, sky.sun_rotation = math.radians(elevation), math.radians(azimuth)
    sky.air_density = air
    for p in ("aerosol_density", "dust_density"):
        if hasattr(sky, p):
            setattr(sky, p, dust)
    d = g.coord("Generated")
    x, y, z = g.xyz(d)
    up = g.m("MAXIMUM", z, 0.015)
    p = g.vec(x / (up + 0.12) * streak, y / (up + 0.12), seed)
    s = sun_dir(azimuth, elevation)
    q = g.vm("ADD", p, (s[0] * 0.16, s[1] * 0.16, 0))
    lo = 0.62 - clouds * 0.26

    def density(v):
        big = g.noise(v, cloud_scale, 2.0, 0.5)
        return g.step(lo, lo + 0.2, g.noise(v, cloud_scale * 2.4, 9.0, 0.58, 0.25) * 0.62 + big * 0.42)

    a, b = density(p), density(q)
    light = g.m("ADD", 0.75, (a - b) * 0.9, clamp=True)
    ccol = g.mix(light, shade_col, cloud_col)
    mask = a * g.step(0.02, 0.16, z)
    skyc = g.vm("SCALE", V(g, sky.outputs[0]), scale=strength)
    haze = g.vm("SCALE", g.mix(0.0, HAZE["color"] if not callable(HAZE["color"]) else (0.6, 0.7, 0.8), (0, 0, 0)), scale=HAZE["strength"])
    skyc = g.mix(horizon_haze * (1 - g.step(0.0, 0.22, z)), skyc, haze)
    col = g.mix(mask, skyc, g.vm("SCALE", ccol, scale=cloud_strength))
    bg = g.node("ShaderNodeBackground")
    g.put(bg.inputs[0], col)
    g.out(bg.outputs[0], "ShaderNodeOutputWorld")
    return w


# ─── CAMERA AND RENDER ──────────────────────────────────────────────────────
def save_distance(path, width=1024):
    """How far away the scene is in every direction, as a NumPy file. The page uses it when a visitor walks."""
    import OpenImageIO as oiio
    s = bpy.context.scene
    r, c, form = s.render, s.cycles, s.render.image_settings
    kept = [(r, k, getattr(r, k)) for k in ("resolution_x", "resolution_y", "filepath", "use_multiview")] + [(c, k, getattr(c, k)) for k in ("samples", "use_denoising", "use_adaptive_sampling")]
    views = form.views_format  # Blender forgets it when the file format changes
    layer = bpy.context.view_layer
    layer.use_pass_z = True
    r.resolution_x, r.resolution_y, r.use_multiview = width, width // 2, False
    c.samples, c.use_denoising, c.use_adaptive_sampling = 1, False, False
    if hasattr(form, "media_type"):
        form.media_type = "MULTI_LAYER_IMAGE"
    form.file_format = "OPEN_EXR_MULTILAYER"
    form.color_depth = "32"
    r.filepath = path + ".exr"
    bpy.ops.render.render(write_still=True)
    image = oiio.ImageInput.open(path + ".exr")
    part = 0
    while image.seek_subimage(part, 0):  # every pass is a part of its own
        names = list(image.spec().channelnames)
        z = next((i for i, n in enumerate(names) if "Depth" in n), None)
        if z is not None:
            np.save(path + ".npy", np.asarray(image.read_image(part, 0, z, z + 1, "float"), dtype=np.float32).reshape(width // 2, width))
            break
        part += 1
    image.close()
    os.remove(path + ".exr")
    if hasattr(form, "media_type"):
        form.media_type = "IMAGE"
    form.file_format, form.color_mode, form.color_depth = "PNG", "RGB", "8"
    for thing, key, value in kept:
        setattr(thing, key, value)
    if r.use_multiview:
        form.views_format = views
    layer.use_pass_z = False


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def render(nodes, name, volume=False, exposure=0.0, look="AgX - Base Contrast", bounces=5):
    """nodes: {id: (x, y, z, yaw_degrees)}; yaw 0 looks along +Y."""
    out = arg("out", "render")
    width, samples = arg("w", 1024), arg("spp", 24)
    only, stereo = arg("node", ""), arg("stereo", 0)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "ONEAPI"
    prefs.refresh_devices()
    for d in prefs.devices:
        d.use = d.type == "ONEAPI"
    c = s.cycles
    c.device = "GPU"
    c.samples, c.use_adaptive_sampling, c.adaptive_threshold = samples, True, 0.02
    c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"
    c.denoising_use_gpu = True
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces = bounces, 2, 3
    c.transmission_bounces, c.volume_bounces, c.transparent_max_bounces = 4, 1 if volume else 0, 12
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 4.0
    # The haze is a glow in every material. Without this line Cycles takes each leaf and stone for a lamp.
    for m in bpy.data.materials:
        m.cycles.emission_sampling = "NONE"
    s.render.use_persistent_data = True
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = look
    s.view_settings.exposure = exposure
    r = s.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, width // 2, 100
    r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGB"
    cam = bpy.data.cameras.new("cam")
    cam.type, cam.panorama_type = "PANO", "EQUIRECTANGULAR"
    cam.clip_start, cam.clip_end = 0.02, 50000
    ob = bpy.data.objects.new("cam", cam)
    s.collection.objects.link(ob)
    s.camera = ob
    if stereo:
        r.use_multiview = True
        r.views_format = "STEREO_3D"
        cam.stereo.convergence_mode = "PARALLEL"
        cam.stereo.interocular_distance = 0.064
        cam.stereo.use_spherical_stereo = True
        cam.stereo.use_pole_merge = True
        cam.stereo.pole_merge_angle_from, cam.stereo.pole_merge_angle_to = math.radians(60), math.radians(82)
        r.image_settings.views_format = "STEREO_3D"
        r.image_settings.stereo_3d_format.display_mode = "TOPBOTTOM"
        r.image_settings.stereo_3d_format.use_squeezed_frame = False
    if arg("shots", ""):  # quick close-ups: "a:yaw,pitch,fov;b:yaw,pitch,fov" as an ordinary camera sees them
        cam.type, cam.sensor_fit = "PERSP", "HORIZONTAL"
        r.resolution_x, r.resolution_y = arg("sw", 800), arg("sh", 500)
        for i, item in enumerate(arg("shots", "").split(";")):
            key, rest = item.split(":")
            yaw, pitch, fov = ([float(v) for v in rest.split(",")] + [70.0])[:3]
            x, y, z, base = nodes[key]
            ob.location, cam.angle = (x, y, z), math.radians(fov)
            ob.rotation_euler = (math.radians(90 + pitch), 0, math.radians(-(base + yaw)))
            r.filepath = os.path.join(out, f"{name}-shot{i:02d}.png")
            t = time.time()
            bpy.ops.render.render(write_still=True)
            log(f"shot {i} {item} in {time.time() - t:.1f}s")
        cam.type = "PANO"
        r.resolution_x, r.resolution_y = width, width // 2
        if not only:
            return
    for key, (x, y, z, yaw) in nodes.items():
        if only and key not in only.split(","):
            continue
        ob.location = (x, y, z)
        ob.rotation_euler = (math.radians(90), 0, math.radians(-yaw))
        r.filepath = os.path.join(out, f"{name}-{key}.png")
        t = time.time()
        bpy.ops.render.render(write_still=True)
        log(f"rendered {name}-{key} {width}px {samples}spp stereo={stereo} in {time.time() - t:.1f}s")
        if arg("depth", 0):
            t = time.time()
            save_distance(os.path.join(out, f"{name}-{key}-depth"))
            log(f"distances {name}-{key} in {time.time() - t:.1f}s")
