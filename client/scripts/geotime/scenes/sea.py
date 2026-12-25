# Under water: colour of the distance, sunlight rippled by the surface, the bright window overhead, drifting particles.
# Order in a scene file: from common import *; reset(); from sea import *; water_haze(...); from plants/creatures import *;
# build things with material(...); at the end sea_light(...); drifting(...); render(...).
from common import *  # noqa

CLEAR_TROPICAL = ((0.010, 0.060, 0.110), (0.022, 0.150, 0.260), (0.045, 0.270, 0.420), (0.14, 0.52, 0.66), (0.34, 0.80, 0.86))
GREEN_SHELF = ((0.020, 0.075, 0.080), (0.035, 0.165, 0.190), (0.060, 0.260, 0.290), (0.17, 0.52, 0.53), (0.34, 0.76, 0.74))
COLD_GREY = ((0.012, 0.035, 0.042), (0.026, 0.085, 0.100), (0.050, 0.150, 0.170), (0.13, 0.31, 0.33), (0.28, 0.50, 0.50))
OPEN_BLUE = ((0.004, 0.018, 0.050), (0.010, 0.050, 0.125), (0.022, 0.110, 0.240), (0.070, 0.270, 0.440), (0.22, 0.56, 0.72))


def water_haze(palette=GREEN_SHELF, visibility=34.0, sun=(24, 64), glow=(0.42, 0.86, 0.80), strength=1.0):
    """Call before any material is made. palette: colour seen straight down, below the horizon, at the horizon, above it, straight up."""
    def colour(g, view):
        z = g.xyz(view)[2]
        return g.ramp(z * 0.5 + 0.5, *zip((0.0, 0.44, 0.56, 0.80, 1.0), palette))
    HAZE.update(color=colour, density=1 / visibility, sun=sun_dir(*sun), glow=glow, strength=strength)
    HAZE["sun_angles"] = sun


def sea_light(depth=26.0, strength=5.2, color=(0.78, 1.0, 0.90), caustics=1.0, scale=0.42, window=((0.42, 0.88, 0.85), (1.25, 1.45, 1.30)), window_size=0.60, softness=0.5):
    """Sun through a rippled surface plus the world around the scene. caustics 0..1: how strongly the light net shows on the floor."""
    az, el = HAZE["sun_angles"]
    colour = HAZE["color"]

    def gobo(g):  # a sheet high above that only tints the shadow rays
        p = g.pos()
        q = g.vm("ADD", p, g.vm("SCALE", g.vec(g.noise(p, 0.35, 3), g.noise(g.vm("ADD", p, (7, 2, 5)), 0.35, 3), 0), scale=2.4))
        e = g.voronoi(q, scale, "DISTANCE_TO_EDGE")
        e2 = g.voronoi(g.vm("ADD", q, (3.3, 1.7, 0)), scale * 1.8, "DISTANCE_TO_EDGE")
        line = g.step(0.17, 0.0, e) ** 2.2 + (g.step(0.12, 0.0, e2) ** 2.0) * 0.5
        t = g.node("ShaderNodeBsdfTransparent")
        g.put(t.inputs[0], g.vm("SCALE", g.vec(1, 1, 1), scale=(0.62 - 0.32 * caustics) + line * 1.9 * caustics))
        clear = g.node("ShaderNodeBsdfTransparent")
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
    up = g.m("MAXIMUM", z, 0.05)
    s = g.vec(x / up, y / up, 0)
    win = g.step(window_size, window_size + 0.20, z + (g.noise(s, 2.6, 5, 0.6) - 0.5) * 0.24)
    glint = g.step(0.50, 0.75, g.noise(s, 5.5, 4, 0.6, 0.8))
    col = g.mix(win * 0.9, colour(g, d), g.mix(glint * 0.7, *window))
    sg = g.m("MAXIMUM", g.vm("DOT_PRODUCT", d, HAZE["sun"]), 0.0) ** 14
    col = g.mix(sg * 0.8, col, tuple(1.7 * v for v in window[1]))
    bg = g.node("ShaderNodeBackground")
    g.put(bg.inputs[0], col)
    g.out(bg.outputs[0], "ShaderNodeOutputWorld")
    add_sun(az, el, strength, color, softness)


def drifting(n=2600, reach=15.0, size=(0.0025, 0.0065), color=(0.55, 0.85, 0.80), glow=0.75, center=(0, 0, 1.4), seed=6, clear=0.9):
    """Fine particles in the water around one standpoint; call once per node."""
    rng = np.random.default_rng(seed)
    snow = rock_variants(2, material(f"snow{seed}", lambda g: g.emission(color, glow)), seed=seed, detail=1, prefix=f"snow{seed}")
    r, a, e = clear + reach * rng.uniform(0, 1, n) ** 0.55, rng.uniform(0, 6.283, n), rng.uniform(-0.1, 1, n)
    P = np.stack([r * np.cos(a) * np.sqrt(1 - e ** 2), r * np.sin(a) * np.sqrt(1 - e ** 2), r * e], -1) + np.asarray(center, float)
    scatter(f"snow{seed}", snow, P, rng.uniform(0, 6, (n, 3)), rng.uniform(*size, n), rng.integers(0, 2, n))
