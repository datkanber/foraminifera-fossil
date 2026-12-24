import { PERIODS } from "./periods";

// -jr One JSON (texts, positions, quiz) and one SVG (evidence drawing) per period,
// plus four files for each standpoint and a small picture for the period bar.
// See client/scripts/geotime/README.md for how they are made.
const texts = require.context("./scenes", false, /\.json$/);
const drawings = require.context("./scenes", false, /\.svg$/);
const images = require.context("../../assets/geotime", false, /\.(webp|bin)$/);

const pictures = (id, node, [x, y, z]) => ({
  low: images(`./${id}-${node}-s.webp`), // 1024 px, shown at once
  full: images(`./${id}-${node}.webp`), // 6144 px, one picture for both eyes
  vr: images(`./${id}-${node}-vr.webp`), // stereo pair for headsets: left eye above right eye
  far: images.keys().includes(`./${id}-${node}.bin`) ? images(`./${id}-${node}.bin`) : null, // shape of the scene: how near it is in every direction
  eye: [x, z, -y], // where it was taken, in three.js coordinates
});

export const SCENES = PERIODS.filter((p) => texts.keys().includes(`./${p.id}.json`)).map((period) => {
  const scene = texts(`./${period.id}.json`);
  return {
    ...scene,
    period,
    drawing: drawings(`./${period.id}.svg`),
    thumbnail: images(`./${period.id}-thumb.webp`),
    pictures: Object.fromEntries(Object.entries(scene.nodes).map(([node, { eye }]) => [node, pictures(period.id, node, eye)])),
  };
});

/** Coastlines of one point in time: polygons as flat [lon, lat, …] lists in tenths of a degree. */
export const loadCoast = (time) =>
  import(/* webpackChunkName: "geotime-coast-[request]" */ `./coast/${time}.json`).then((m) => m.default);
