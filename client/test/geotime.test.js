// Checks the texts and pictures of the VR GeoTime page: node --test (npm test)
import assert from "node:assert/strict";
import { existsSync, readFileSync, statSync } from "node:fs";
import { describe, test } from "node:test";
import { BEFORE, ERAS, PERIODS } from "../src/data/geotime/periods.js";
import { CARD_ROWS, TEXT } from "../src/components/vr-geotime/tourText.js";
import { route } from "../src/components/vr-geotime/ways.js";

const data = new URL("../src/data/geotime/", import.meta.url);
const images = new URL("../src/assets/geotime/", import.meta.url);
const LEVELS = ["evidence", "inference", "artistic", "none"];
const NODES = ["a", "b", "c", "d"];

/** Every object with a "tr" key, wherever it is, must be a complete pair of texts. */
function checkTexts(value, path) {
  if (!value || typeof value !== "object") return;
  if ("tr" in value || "en" in value) {
    for (const lang of ["tr", "en"]) {
      assert.ok(typeof value[lang] === "string" && value[lang].trim(), `${path}.${lang} is missing`);
      assert.equal(value[lang].split("*").length % 2, 1, `${path}.${lang}: an italic mark (*) is not closed`);
      assert.doesNotMatch(value[lang], /[<>&]/, `${path}.${lang} contains markup`);
    }
    return;
  }
  for (const [key, child] of Object.entries(value)) checkTexts(child, `${path}.${key}`);
}

const shape = (value) =>
  value && typeof value === "object" ? Object.fromEntries(Object.entries(value).map(([k, v]) => [k, shape(v)])) : typeof value;

test("the periods follow each other without gaps", () => {
  assert.equal(PERIODS.length, 12);
  PERIODS.slice(1).forEach((p, i) => assert.equal(p.from, PERIODS[i].to, p.id));
  assert.equal(PERIODS.at(-1).to, 0);
});

test("the four parts of Earth history follow each other and hold the periods", () => {
  assert.equal(BEFORE.to, ERAS[0].from);
  for (const era of ERAS) {
    const inside = PERIODS.filter((p) => p.era === era.id);
    assert.deepEqual([era.from, era.to], [inside[0].from, inside.at(-1).to], era.id);
  }
  checkTexts([BEFORE, ...ERAS], "parts");
});

test("the page has the same words in both languages", () => {
  assert.deepEqual(shape(TEXT.en), shape(TEXT.tr));
});

test("a walk takes the shortest way through the standpoints", () => {
  const net = { a: { go: { b: 1 } }, b: { go: { a: 1, c: 1, d: 1 } }, c: { go: { b: 1, d: 1 } }, d: { go: { b: 1, c: 1 } }, x: { go: {} } };
  assert.deepEqual(route(net, "a", "d"), ["b", "d"]);
  assert.deepEqual(route(net, "a", "b"), ["b"]);
  assert.deepEqual(route(net, "a", "a"), []);
  assert.deepEqual(route(net, "a", "x"), []);
});

test("the right answers do not always stand in the same place", () => {
  const places = PERIODS.map((p) => JSON.parse(readFileSync(new URL(`scenes/${p.id}.json`, data), "utf8")).quiz.right);
  for (const place of [0, 1, 2]) assert.ok(places.filter((p) => p === place).length >= 3, `answer ${place + 1} is right too rarely: ${places}`);
});

for (const period of PERIODS) {
  describe(period.id, () => {
    const scene = JSON.parse(readFileSync(new URL(`scenes/${period.id}.json`, data), "utf8"));
    const drawing = readFileSync(new URL(`scenes/${period.id}.svg`, data), "utf8");

    test("lies in its period and has complete texts", () => {
      assert.equal(scene.id, period.id);
      assert.ok(scene.age <= period.from && scene.age >= period.to, `${scene.age} is outside the period`);
      for (const key of ["title", "when", "where", "epoch", "task", "goal"]) assert.ok(scene[key], `${key} is missing`);
      checkTexts(scene, period.id);
    });

    test("has ten points around four standpoints that are all within reach", () => {
      assert.deepEqual(Object.keys(scene.nodes), NODES);
      for (const node of NODES) {
        const { eye, start, go } = scene.nodes[node];
        assert.equal(eye.length, 3);
        assert.equal(start.length, 2);
        assert.ok(Object.keys(go).length, `no way out of ${node}`);
        for (const to of Object.keys(go)) assert.ok(scene.nodes[to]?.go[node], `no way back from ${to} to ${node}`);
        if (node !== "a") assert.equal(route(scene.nodes, "a", node).at(-1), node, `${node} cannot be reached`);
        assert.ok(scene.spots.filter((s) => s.node === node).length >= 2, `too few points at ${node}`);
      }
      assert.equal(scene.spots.length, 10);
      assert.equal(new Set(scene.spots.map((s) => s.id)).size, 10);
      for (const spot of scene.spots) {
        assert.ok(LEVELS.includes(spot.level), spot.id);
        assert.ok(spot.at || spot.dir, `${spot.id} has no position`);
        assert.ok(!spot.side || spot.side === "left", `${spot.id}: unknown side`); // of its headset panel
        for (const key of ["title", "sci", "see", "proof", "infer"]) assert.ok(spot[key], `${spot.id}.${key}`);
      }
    });

    test("has a complete card, drawing and question", () => {
      assert.deepEqual(Object.keys(scene.card), CARD_ROWS);
      for (const row of Object.values(scene.card)) assert.ok(LEVELS.includes(row.level));
      const used = [...drawing.matchAll(/\{(\d+)\}/g)].map((m) => Number(m[1]));
      assert.deepEqual([...new Set(used)].sort((a, b) => a - b), scene.figure.labels.map((_, i) => i));
      assert.match(drawing, /^<svg viewBox="0 0 \d+ \d+">/);
      assert.equal(scene.quiz.options.length, 3);
      assert.ok(scene.quiz.options[scene.quiz.right]);
      for (const source of scene.sources) assert.match(source.url, /^https:\/\//);
    });

    test("has its coastlines and pictures", () => {
      assert.ok(existsSync(new URL(`coast/${scene.map.time}.json`, data)));
      const files = NODES.flatMap((n) => [`${n}.webp`, `${n}-s.webp`, `${n}-vr.webp`, `${n}.bin`]).concat("thumb.webp");
      for (const name of files) {
        const file = new URL(`${period.id}-${name}`, images);
        assert.ok(existsSync(file), `${period.id}-${name} is missing`);
        assert.ok(statSync(file).size < 5_000_000, `${period.id}-${name} is too large`);
        if (name.endsWith(".bin")) assert.equal(statSync(file).size, 384 * 192 * 2, `${period.id}-${name} has the wrong size`);
      }
    });
  });
}
