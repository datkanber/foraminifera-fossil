import { PERIODS } from "./periods";

// One JSON (texts, positions, quiz) and one SVG (evidence drawing) per period,
// plus seven pictures: two standpoints in three sizes and the small one for the
// period bar. See client/scripts/geotime/README.md for how they are made.
const texts = require.context("./scenes", false, /\.json$/);
const drawings = require.context("./scenes", false, /\.svg$/);
const images = require.context("../../assets/geotime", false, /\.webp$/);

const pictures = (id, node) => ({
  low: images(`./${id}-${node}-s.webp`), // 1024 px, shown at once
  full: images(`./${id}-${node}.webp`), // 6144 px, one picture for both eyes
  vr: images(`./${id}-${node}-vr.webp`), // stereo pair for headsets: left eye above right eye
});

export const SCENES = PERIODS.filter((p) => texts.keys().includes(`./${p.id}.json`)).map((period) => ({
  ...texts(`./${period.id}.json`),
  period,
  drawing: drawings(`./${period.id}.svg`),
  thumbnail: images(`./${period.id}-thumb.webp`),
  pictures: { a: pictures(period.id, "a"), b: pictures(period.id, "b") },
}));

/** Coastlines of one point in time: polygons as flat [lon, lat, …] lists in tenths of a degree. */
export const loadCoast = (time) =>
  import(/* webpackChunkName: "geotime-coast-[request]" */ `./coast/${time}.json`).then((m) => m.default);
