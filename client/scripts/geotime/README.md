# How the pictures of VR GeoTime are made

The page `/vr-geotime` shows twelve geological periods as 360° pictures. Nobody can photograph the Cambrian, so the pictures are computed: a Python script describes each scene (ground, water, plants, animals, light), and Blender renders it once. Visitors only download the finished pictures. The site loads no 3D models.

You need this folder only to change a picture. Texts and positions are changed in `src/data/geotime/scenes/`, without Blender.

## Files

| Where | What |
| --- | --- |
| `scripts/geotime/scenes/<period>.py` | the scene of one period |
| `scripts/geotime/scenes/common.py`, `plants.py`, `creatures.py`, `sea.py` | shared parts: terrain, sky, haze, plants, bodies, water |
| `scripts/geotime/render.py` | renders a scene and writes the files of the site |
| `src/data/geotime/scenes/<period>.json` | texts in Turkish and English, positions, quiz, sources |
| `src/data/geotime/scenes/<period>.svg` | the evidence drawing; `{0}`, `{1}` … are filled with its labels |
| `src/assets/geotime/<period>-<standpoint>…` | the pictures, see below |

Every period has four standpoints, `a` to `d`. Each one has four files:

| File | Size | Used for |
| --- | --- | --- |
| `<period>-a-s.webp` | 1024 × 512 | shown at once, until the large one has arrived |
| `<period>-a.webp` | 6144 × 3072 | screens |
| `<period>-a-vr.webp` | 5760 × 5760, stereo pair: left eye above right eye | headsets |
| `<period>-a.bin` | 384 × 192 half floats | 1 / distance in every direction: the page needs it to walk through the scene and to know which place was clicked |

`<period>-thumb.webp` is the small picture in the period bar.

## Change a picture

You need [Blender](https://www.blender.org) 5.2, ffmpeg, and Python with numpy. If Blender is somewhere else than the usual place, set the environment variable `BLENDER`.

```sh
cd client/scripts/geotime

# 1. Quick views while you work: standpoint:yaw,pitch,field of view. They land in render/<period>/.
python render.py jurassic look "a:0,-5,95;b:90,0,60"

# 2. The files of the site. A few minutes per standpoint on a laptop.
python render.py jurassic full        # all four standpoints
python render.py jurassic full b      # only standpoint b
python render.py jurassic encode      # only the files again, after a change of size or quality in render.py
```

Yaw 0 is straight ahead (+y) and grows to the right; pitch grows upwards. One unit is one metre for the visitor. In scenes with very small animals the visitor is "shrunk", and the scene says so in `notice`.

If you move something that has a point on it, change its `at` (x, y, z in the scene) in the JSON file too. In a headset the text of a point opens on its right; `"side": "left"` puts it on the other side, for example where it would lie on the head of the animal.

## Rules for a scene

- One narrow time and one place per period. Only species that lived there together.
- `task` is what a student does in the scene, `goal` is what they learn from it, `epoch` is the epoch of the scene (the page adds eon, era and period).
- Every point says what one sees (`see`), what the evidence is (`proof`), and what follows from it (`infer`). `guess` names what nobody knows, such as colours. `level` is `evidence`, `inference` or `artistic`.
- Each scene ends with one question that fits its `goal`. The right answer stands in a different place from scene to scene.
- Texts mark scientific names with `*asterisks*`.
- Neighbouring standpoints are a short, clear walk apart, and ways lead in both directions.

`npm test` in `client/` checks all of this as far as a program can.

## Try it in a headset

Headsets show VR only on `https` pages and on `localhost`. The published site works as it is. To try a change on a Meta Quest before publishing it, connect the headset with a cable, switch on its developer mode, and run:

```sh
adb reverse tcp:3000 tcp:3000
npm start
```

Then open `http://localhost:3000/vr-geotime` in the browser of the headset and press "Gözlükle gez".
