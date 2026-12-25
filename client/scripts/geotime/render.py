"""Makes the pictures of the VR GeoTime page from the scene files in scenes/.

  python render.py <scene> look "a:0,-5,95;b:90,0,60"
      Quick camera views (standpoint:yaw,pitch,field of view) into render/<scene>/, to check a change.
  python render.py <scene> full [a,b,c,d]
      The files of the site, written to client/src/assets/geotime. Takes several minutes per standpoint.
  python render.py <scene> encode [a,b,c,d]
      Only the files again, from pictures that "full" has left in render/<scene>/.
  python render.py <scene> thumb
      Only the small picture of the period bar, cut out of the finished picture of standpoint a.

Needs Blender 5.2, ffmpeg and a Python with numpy (the one inside Blender will do).
The environment variable BLENDER can name another Blender."""
import json
import math
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CLIENT = os.path.dirname(os.path.dirname(HERE))
ASSETS = os.environ.get("GEOTIME_ASSETS", f"{CLIENT}/src/assets/geotime")
TEXTS = os.environ.get("GEOTIME_TEXTS", f"{CLIENT}/src/data/geotime/scenes")
BLENDER = os.environ.get("BLENDER", "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe")
WIDTH, SAMPLES = 6144, 10


def blender(scene, *words):
    out = f"{HERE}/render/{scene}"
    os.makedirs(out, exist_ok=True)
    run = subprocess.run([BLENDER, "-b", "--factory-startup", "-P", f"{HERE}/scenes/{scene}.py", "--", f"out={out}", *words],
                         capture_output=True, text=True, encoding="utf8", errors="replace")
    text = run.stdout + run.stderr
    print("\n".join(line for line in text.splitlines() if line.startswith("[")))
    if run.returncode or "Traceback" in text:
        raise SystemExit(text[-3000:])
    return out


def ffmpeg(*words, data=None):
    run = subprocess.run(["ffmpeg", "-v", "error", "-y", *words], input=data, capture_output=True)
    if run.returncode:
        raise SystemExit(run.stderr.decode(errors="replace"))
    return run.stdout


def read(path, height):
    return np.frombuffer(ffmpeg("-i", path, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"), np.uint8).reshape(height, WIDTH, 3).astype(np.float32)


def write(picture, name, size=None, quality=84):
    path = f"{ASSETS}/{name}.webp"
    scale = ["-vf", f"scale={size}:flags=lanczos"] if size else []
    while True:
        ffmpeg("-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{picture.shape[1]}x{picture.shape[0]}", "-i", "-", *scale,
               "-c:v", "libwebp", "-quality", str(quality), "-compression_level", "4", path, data=picture.tobytes())
        if os.path.getsize(path) < 5e6:  # a wood full of leaves makes large files, and there a lower quality is not visible
            break
        quality -= 8
    print(f"  {name}.webp {os.path.getsize(path) / 1e6:.2f} MB")


def average(values, k):
    """Running mean over 2k + 1 rows, with the end rows repeated."""
    total = np.cumsum(np.concatenate([np.repeat(values[:1], k + 1, 0), values, np.repeat(values[-1:], k, 0)]), 0)
    return (total[2 * k + 1:] - total[:-2 * k - 1]) / (2 * k + 1)


def close_seam(eye):
    """Blender's denoiser does not know that the first column touches the last one."""
    n = WIDTH // 50
    step = eye[:, :3].mean(1) - eye[:, -3:].mean(1)
    smooth = (np.abs(step).max(1, keepdims=True) < 12).astype(np.float32)  # a larger step is the edge of a plant or an animal, not a fault
    half = average(step * smooth, 20) / np.maximum(average(smooth, 20), 0.2) / 2
    fade = (1 - np.arange(n) / n)[None, :, None] ** 2
    eye[:, :n] -= half[:, None] * fade
    eye[:, -n:] += half[:, None] * fade[:, ::-1]


def shape(distances, name):
    """1 / distance on a grid of 384 x 192 directions, as half floats: tourWorld.js needs it for walking."""
    near = 1 / np.minimum(distances, 3000)
    (high, wide), (h, w) = near.shape, (192, 384)
    grid = np.empty((h, w), "<f2")
    for j in range(h):
        rows = near[j * high // h : -(-(j + 1) * high // h)]
        for i in range(w):
            cell = rows[:, i * wide // w : -(-(i + 1) * wide // w)]
            grid[j, i] = cell.max() if cell.max() > 1.25 * cell.min() else cell.mean()  # a thin thing stays in front
    grid.tofile(f"{ASSETS}/{name}.bin")


def full(scene, nodes):
    out = blender(scene, f"w={WIDTH}", f"spp={SAMPLES}", "stereo=1", "depth=1", f"node={nodes}")
    encode(scene, nodes, out)


def encode(scene, nodes, out):
    for node in nodes.split(","):
        both = read(f"{out}/{scene}-{node}.png", WIDTH)  # left eye above, right eye below
        left, right = both[: WIDTH // 2], both[WIDTH // 2:]
        close_seam(left)
        close_seam(right)
        both = np.clip(both + 0.5, 0, 255).astype(np.uint8)
        left = both[: WIDTH // 2]
        write(left, f"{scene}-{node}")  # screens
        write(both, f"{scene}-{node}-vr", "5760:5760", 80)  # headsets
        write(left, f"{scene}-{node}-s", "1024:512", 70)  # shown while the large ones load
        shape(np.load(f"{out}/{scene}-{node}-depth.npy"), f"{scene}-{node}")


def thumb(scene):
    yaw, pitch, fov = json.load(open(f"{TEXTS}/{scene}.json", encoding="utf8"))["thumb"]
    tall = 2 * math.degrees(math.atan(math.tan(math.radians(fov / 2)) * 200 / 336))
    ffmpeg("-i", f"{ASSETS}/{scene}-a.webp", "-vf", f"v360=e:flat:yaw={yaw}:pitch={pitch}:h_fov={fov}:v_fov={tall:.2f}:w=336:h=200:interp=lanczos,unsharp=5:5:0.5",
           "-c:v", "libwebp", "-quality", "82", f"{ASSETS}/{scene}-thumb.webp")


if len(sys.argv) < 3:
    raise SystemExit(__doc__)
scene, what, rest = sys.argv[1], sys.argv[2], sys.argv[3:]
if what == "look":
    blender(scene, "spp=16", f"shots={rest[0]}")
elif what == "full":
    full(scene, rest[0] if rest else "a,b,c,d")
    if not rest or "a" in rest[0]:
        thumb(scene)
elif what == "encode":
    encode(scene, rest[0] if rest else "a,b,c,d", f"{HERE}/render/{scene}")
elif what == "thumb":
    thumb(scene)
else:
    raise SystemExit(__doc__)
