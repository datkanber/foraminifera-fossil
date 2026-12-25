import { loadCoast, SCENES } from "../../data/geotime";
import { BEFORE, ERAS } from "../../data/geotime/periods";
import { drawGlobe, facing, readCoast } from "./globe";
import { CARD_ROWS, TEXT } from "./tourText";
import { bearing, createTourWorld, direction, turn } from "./tourWorld";
import { route, SIDES } from "./ways";

// ─── THE VISIT ──────────────────────────────────────────────────────────────
// Which period, standpoint and evidence card is open, what was examined so far.
//
// -jr It lives outside React because the engine and the headset panels need the
// current state between two renders. The page reads it with useSyncExternalStore.

const KEY = "geoknow_vr_geotime";
const RAD = Math.PI / 180;
const EYE_TO_GROUND = 1.35; // the walking arrow stands on the ground of the other standpoint

function readSaved() {
  try {
    const saved = JSON.parse(localStorage.getItem(KEY)) || {};
    return {
      found: Array.isArray(saved.found) ? saved.found : [],
      answers: saved.answers && typeof saved.answers === "object" ? saved.answers : {},
    };
  } catch {
    return { found: [], answers: {} };
  }
}

/** Metres in the picture (x right, y forward, z up) -> three.js metres around the visitor's eye. */
function fromEye(eye, { at, dir }) {
  if (dir) return direction(dir[0], dir[1]).multiplyScalar(dir[2]).toArray();
  return [at[0] - eye[0], at[2] - eye[2], eye[1] - at[1]];
}

const spotKey = (scene, spot) => `${scene.id}/${spot.id}`;
export const examined = (state, scene) => scene.spots.filter((p) => state.found.includes(spotKey(scene, p))).length;
/** Has somebody examined a point or answered a question on this device? */
export const begun = (state) => state.found.length > 0 || Object.keys(state.answers).length > 0;
export const evidenceRows = (spot, lang) =>
  ["see", "proof", "infer", "guess"].filter((k) => spot[k]).map((k) => [TEXT[lang][k], spot[k][lang]]);

/** The scene that comes next in time. After the last one there is none. */
export const following = (scene) => SCENES[SCENES.indexOf(scene) + 1];

/** What the scene card says under one heading. The date also names the place. */
export const cardText = (scene, key, lang) => (key === "date" ? `${scene.where[lang]}. ` : "") + scene.card[key][lang];

/** "143–66 million years ago": start and end of a period or an era, rounded as in textbooks. */
export const years = ({ from, to }, lang) => {
  const t = TEXT[lang];
  const age = (n) => (n < 10 ? n : Math.round(n)).toLocaleString(lang);
  return to ? `${age(from)}–${t.then(age(to))}` : `${t.then(age(from))}–${t.now.toLocaleLowerCase(lang)}`;
};

/** Eon › era › period › epoch: daily speech calls all of them "periods", a geologist does not. */
export const ranks = ({ period, epoch }, lang) => {
  const t = TEXT[lang];
  const era = ERAS.find((e) => e.id === period.era);
  const whole = (name) => name.replaceAll(" ", "\u00a0"); // a line breaks between two ranks, not inside a name
  const names = [t.eon, t.era(era.name[lang]), t.period(period.name[lang]), epoch[lang]].map(whole);
  names[2] += ` (${years(period, lang)})`;
  return names.join(" › ");
};

/** The four big parts of Earth history: name, what happened, years. */
export const partRows = (lang) =>
  [BEFORE, ...ERAS].map((part) => [
    `${part.when ? part.name[lang] : TEXT[lang].era(part.name[lang])}: ${part.life[lang]}`,
    part.story[lang],
    part.when ? part.when[lang] : years(part, lang),
  ]);

/** The drawing with its labels in one language. */
export const labelled = (scene, lang) =>
  scene.drawing.replace(/\{(\d+)\}/g, (_, i) =>
    scene.figure.labels[i][lang].replace(/\*([^*]+)\*/g, '<tspan font-style="italic">$1</tspan>')
  );

/** Texts mark scientific names with *asterisks*; labels and buttons cannot show italics. */
export const plain = (text) => text.replaceAll("*", "");

export function createTour(canvas, { lang, sceneId, onScene }) {
  const listeners = new Set();
  const watchers = new Set(); // run after every new picture on the screen
  let state = {
    lang,
    scene: null,
    node: "a",
    spot: null,
    markers: [],
    aim: null, // the marker a click would choose
    notice: null, // { task, scale, how, noWay, look }: which hints to show
    led: false, // the open point was chosen by "next point", not by the visitor
    stop: null, // { label, points }: said by a screen reader after a walk
    progress: 0, // of the sharp picture, 0–1
    ready: false, // the first picture is on screen
    waiting: false, // another period was chosen, but its picture is not here yet
    moving: false,
    error: false,
    presenting: false,
    support: "none",
    ...readSaved(),
  };
  const set = (patch) => {
    state = { ...state, ...patch };
    listeners.forEach((f) => f());
  };
  const save = () => {
    try {
      localStorage.setItem(KEY, JSON.stringify({ found: state.found, answers: state.answers }));
    } catch {
      // Private windows may refuse storage; progress then lasts one visit.
    }
  };
  const text = () => TEXT[state.lang];

  // Standpoints are a small net. `state.node` is where the visitor is or is going,
  // `standing` is the one whose picture is on show.
  let standing = null;
  let plan = []; // standpoints still to pass on the way to a place that was clicked
  let goal = null; // id of the point the visitor is being taken to
  let wanted = false; // "next point" was pressed during a walk
  /** The visitor does something else: stay at the next standpoint, open nothing. */
  const halt = () => {
    plan = [];
    goal = null;
    wanted = false;
  };
  const atRest = () => !state.moving && standing === state.scene.pictures[state.node];
  let held = null; // the walking key that is down

  const world = createTourWorld(canvas, {
    frame: () => watchers.forEach((f) => f()),
    leaving: () => set({ moving: true, waiting: false }),
    shown(pictures) {
      standing = pictures;
      set({ moving: false, ready: true, waiting: pictures !== state.scene.pictures[state.node] });
      labelMenu();
      mark();
      if (standing !== state.scene.pictures[state.node]) return; // the next picture is on its way
      if (plan.length) onward();
      else if (goal) press(goal, true);
      else if (wanted) next();
      else if (held) step(held, true);
      if (walked && !world.presenting && standing === state.scene.pictures[state.node]) arrive();
    },
    sharp() {
      failures = 0;
      const { pictures, nodes } = state.scene;
      world.prefetch(Object.values(pictures), Object.keys(nodes[state.node].go).map((to) => pictures[to]));
    },
    touched() {
      goal = null; // the visitor looks around: no card opens by itself now
      wanted = false;
      if (state.notice && !state.notice.how) set({ notice: null }); // how to move stays until it was done once
    },
    progress(progress) {
      set({ progress });
      labelMenu();
    },
    error(e) {
      console.error(e);
      halt();
      walked = null;
      failures++;
      missing = state.node;
      // After a walk that failed the visitor still stands at the old place: everything there goes on working.
      const { pictures } = state.scene;
      const node = Object.keys(pictures).find((n) => pictures[n] === standing) || missing;
      set({ error: true, moving: false, waiting: false, node });
      labelMenu();
      if (node !== missing) mark();
      if (world.presenting) panelError();
    },
    marker: (id) => press(id),
    action: act,
    ground: walkTo,
    aim(pos) {
      const free = pos && atRest();
      const spot = free ? spotAt(pos) : null;
      const to = free && !spot ? goalOf(pos) : null;
      const aim = spot || (to && `go:${to}`);
      if (aim !== state.aim) set({ aim });
      return spot ? "look" : to && "walk";
    },
    stride: (side) => stride(side ? "back" : "forward"),
    xr(presenting) {
      halt();
      held = null;
      set({ presenting, spot: null });
      mark();
    },
    xrReady: () => panelIntro(true),
  });
  /** A headset shows no progress bar: there the menu button says that the sharp picture is still on its way. */
  function labelMenu() {
    const loading = (state.waiting || state.progress < 1) && !state.error;
    world.setMenuLabel(loading ? text().vr.loading : text().vr.menu);
  }
  labelMenu();

  const checkSupport = () => world.vrSupport().then((support) => set({ support }));
  checkSupport();
  navigator.xr?.addEventListener?.("devicechange", checkSupport);

  // ── Moving around ──
  function mark() {
    const { scene, node, found } = state;
    if (standing !== scene.pictures[node]) return;
    const { eye, go } = scene.nodes[node];
    const paths = Object.entries(go).map(([to, label]) => {
      const [x, y, z] = scene.nodes[to].eye;
      return { id: `go:${to}`, kind: "go", label: plain(label[state.lang]), pos: fromEye(eye, { at: [x, y, z - EYE_TO_GROUND] }) };
    });
    const spots = scene.spots.filter((p) => p.node === node).map((p) => ({
      id: p.id,
      kind: "look",
      label: plain(p.title[state.lang]),
      pos: fromEye(eye, p),
      done: found.includes(spotKey(scene, p)),
      open: p === state.spot,
    }));
    const markers = [...paths, ...spots].map((m) => ({ ...m, color: scene.color }));
    world.setMarkers(markers);
    set({ markers });
  }

  // Upright phones see a narrower strip, so some standpoints have a first view of their own for them.
  const firstView = (n) => (n.narrow && !world.presenting && canvas.clientWidth < canvas.clientHeight ? n.narrow : n.start);

  function open(id, node = "a", again = false) {
    const scene = SCENES.find((s) => s.id === id) || SCENES[0];
    if (scene === state.scene && node === state.node && !state.error && !again) return;
    if (state.scene) world.setMarkers([]); // they belong to the picture that is leaving
    lesson = { task: true, scale: !!scene.notice, how: !moved };
    set({ scene, node, spot: null, aim: null, stop: null, markers: [], error: false, waiting: state.ready, notice: lesson });
    labelMenu();
    const [yaw, pitch] = firstView(scene.nodes[node]);
    halt();
    walked = null;
    world.show(scene.pictures[node], { yaw, pitch });
    if (world.presenting) panelIntro();
    onScene?.(scene);
  }

  const AHEAD = []; // keep looking where the visitor looks now

  /**
   * Move to another standpoint and turn to a view on the way: to what it is about, unless told otherwise.
   * In a headset only those who are being guided (`ahead`) are turned.
   */
  function walk(to, [yaw, pitch] = firstView(state.scene.nodes[to]), ahead = false) {
    const { scene } = state;
    moved = true;
    walked = scene.nodes[state.node].go[to] || Object.values(scene.nodes).find((n) => n.go[to]).go[to];
    keepFocus();
    set({ node: to, spot: null, notice: null, aim: null, error: false, waiting: true });
    world.show(scene.pictures[to], { walk: true, yaw, pitch, ahead });
    if (world.presenting) show(null);
  }

  let setOff = 0; // when the present leg began
  /** The next leg of a longer way. If it leads to a point, the last leg turns to it. */
  function onward() {
    setOff = performance.now();
    const to = plan.shift();
    const spot = !plan.length && state.scene.spots.find((p) => p.id === goal);
    walk(to, spot ? bearing(fromEye(state.scene.nodes[to].eye, spot)) : AHEAD, !!spot);
  }

  /** Take the visitor to a point that was not opened yet: the nearest one here, else one at the nearest standpoint. */
  function next() {
    const { scene, node, found } = state;
    if (goal) return; // on the way already
    wanted = !atRest();
    if (wanted) return;
    const { eye } = scene.nodes[node];
    const effort = (p) =>
      p.node === node ? Math.abs(turn(bearing(fromEye(eye, p))[0] - world.facing())) / 360 : route(scene.nodes, node, p.node).length;
    const left = scene.spots.filter((p) => !found.includes(spotKey(scene, p)));
    if (!left.length) return;
    const spot = left.reduce((a, b) => (effort(b) < effort(a) ? b : a));
    keepFocus();
    closeSpot();
    if (world.presenting) show(null);
    goal = spot.id;
    plan = route(scene.nodes, node, spot.node);
    if (plan.length) onward();
    else world.lookTo(...bearing(fromEye(eye, spot))).then(() => { if (goal === spot.id) press(goal, true); });
  }

  /** The neighbours of the standpoint on show and the direction in which each lies. */
  function ways() {
    const { nodes, pictures } = state.scene;
    if (standing !== pictures[state.node]) return [];
    const { eye, go } = nodes[state.node];
    return Object.keys(go).map((to) => ({ to, yaw: bearing(fromEye(eye, { at: nodes[to].eye }))[0] }));
  }
  const closest = (yaw, limit) =>
    ways().map((w) => ({ ...w, off: Math.abs(turn(w.yaw - yaw)) })).filter((w) => w.off < limit).sort((a, b) => a.off - b.off)[0]?.to || null;
  const wayTo = (side) => closest(world.facing() + SIDES[side][0], SIDES[side][1]);

  let moved = false; // has walked or opened a point: no more need to explain how
  let lesson = null; // the first hint of a scene
  let walked = null; // label of the way just taken
  let missing = null; // the standpoint whose picture did not arrive
  let failures = 0; // in a row
  let forget = 0;
  /** A hint that goes away by itself. */
  function tell(notice, ms) {
    set({ notice });
    clearTimeout(forget);
    forget = setTimeout(() => { if (state.notice === notice) set({ notice: moved ? null : lesson }); }, ms);
  }

  /** The end of a walk: say what is here, and show a hint when nothing of it is in view. */
  function arrive() {
    const points = state.markers.filter((m) => m.kind === "look");
    const { clientWidth: w, clientHeight: h } = canvas;
    const seen = points.some((m) => {
      const at = world.project(m.pos);
      return at && at.x > 20 && at.x < w - 20 && at.y > h * 0.12 && at.y < h * 0.76;
    });
    set({ stop: { label: walked, points: points.length } });
    walked = null;
    if (!seen && !state.spot) tell({ look: points.length }, 7000);
  }

  /** The point or the card that has the keyboard focus is about to go: the picture takes it. */
  function keepFocus() {
    if (document.activeElement?.closest(".vrg-pins, .vrg-evidence")) canvas.focus({ preventScroll: true });
  }

  /** Nothing to walk to in this direction (degrees from where the visitor looks). */
  function noWay(side) {
    if (world.presenting) return; // no hint can be shown there, and an open panel stays open
    world.nudge(side);
    keepFocus();
    set({ spot: null });
    tell({ noWay: true }, 3000);
  }

  /** One step forward, back, left or right, seen from where the visitor looks. */
  function step(side, quiet = false) {
    if (!atRest()) return;
    const to = wayTo(side);
    if (to) walk(to, AHEAD);
    else if (!quiet) noWay(SIDES[side][0]);
  }
  function stride(side) {
    halt();
    step(side);
  }

  /** A walking key goes down (a side) or up (null). While it is held, the walk goes on. */
  function hold(side) {
    if (side === held) return;
    held = side;
    if (side) stride(side);
  }

  /** The point whose thing is at this place: near it in the scene, and no arrow is nearer on the screen. */
  function spotAt(pos) {
    const here = Math.hypot(...pos);
    let [best, least] = [null, 8]; // degrees
    for (const m of state.markers) {
      const far = Math.hypot(...m.pos);
      const off = Math.acos(Math.min(1, m.pos.reduce((sum, v, i) => sum + v * pos[i], 0) / far / here)) / RAD;
      const gap = Math.hypot(...m.pos.map((v, i) => v - pos[i]));
      if (off < least && (m.kind === "go" || gap < 0.2 * far)) [best, least] = [m, off];
    }
    return best?.kind === "look" ? best.id : null;
  }

  /** The standpoint a click on this place leads to: the one nearest to it, or the neighbour in that direction. */
  function goalOf([x, y, z]) {
    const { nodes } = state.scene;
    const [yaw, pitch] = bearing([x, y, z]);
    if (pitch > 25) return null; // the sky
    const { eye } = nodes[state.node];
    let best = null;
    let gap = Math.hypot(x, z);
    for (const to of Object.keys(nodes)) {
      const [nx, , nz] = fromEye(eye, { at: nodes[to].eye });
      const d = Math.hypot(nx - x, nz - z);
      if (to !== state.node && d < gap) [best, gap] = [to, d];
    }
    return best || closest(yaw, 40);
  }

  function walkTo(pos, pointer) {
    if (!atRest()) {
      if (performance.now() - setOff > 500) halt(); // not the second half of a double click
      return;
    }
    halt();
    if (state.spot && pointer === "touch") { // the first tap beside a card closes it
      closeSpot();
      return;
    }
    const spot = spotAt(pos);
    const to = goalOf(pos);
    if (spot) press(spot);
    else if (!to) {
      const [yaw, pitch] = bearing(pos);
      if (state.spot || world.presenting || pitch > -3) closeSpot();
      else noWay(turn(yaw - world.facing()));
    } else if (world.presenting) walk(to);
    else {
      plan = route(state.scene.nodes, state.node, to);
      if (plan.length) onward();
    }
  }

  function retry() {
    // Twice in vain: perhaps a new version of the site is online and the old pictures are gone.
    if (failures > 1 && navigator.onLine && !world.presenting) window.location.reload();
    else open(state.scene.id, missing);
  }

  function press(id, led = false) {
    halt();
    if (id.startsWith("go:")) {
      const to = id.slice(3);
      if (to !== state.node) walk(to);
      return;
    }
    // A press can arrive while the old picture still fades.
    const spot = state.scene.spots.find((p) => p.id === id && p.node === state.node);
    if (!spot) return;
    const key = spotKey(state.scene, spot);
    moved = true;
    set({ spot, led, notice: null, found: state.found.includes(key) ? state.found : [...state.found, key] });
    save();
    mark();
    if (world.presenting) panelEvidence(spot);
  }

  const closeSpot = () => {
    if (!state.spot) return;
    set({ spot: null });
    if (world.presenting) mark(); // the name above the point goes away
  };

  function answer(index) {
    set({ answers: { ...state.answers, [state.scene.id]: index } });
    save();
  }

  /** For the next student at the same computer or headset: nothing is examined, no question is answered. The period stays. */
  function restart() {
    moved = explained = false;
    set({ found: [], answers: {} });
    save();
    open(state.scene.id, "a", true);
  }

  // ── The same content as panels in a headset ──
  let turnOfPanel = 0; // a panel that is still loading its picture must not cover a newer one
  function show(spec, yaw) {
    turnOfPanel++;
    world.setPanel(spec && { color: state.scene.color, ...spec }, yaw);
  }

  let explained = false;
  /** `arriving`: somebody has just put the headset on, perhaps not the one who wore it before. */
  function panelIntro(arriving = false) {
    const { scene, lang: l } = state;
    const t = text();
    const rows = [[t.task, scene.task[l]], [t.goal, scene.goal[l]]];
    if (scene.notice) rows.push(["", scene.notice[l]]);
    if (arriving || !explained) rows.push(["", t.vr.intro]);
    explained = true;
    show({
      tag: scene.when[l],
      title: scene.title[l],
      sub: scene.where[l],
      rows,
      buttons: arriving && begun(state)
        ? [{ text: t.vr.resume, act: "close", tone: "main" }, { text: t.again, act: "restart" }]
        : [{ text: t.vr.start, act: "close", tone: "main" }],
    });
    cardPicture(0); // so that it is there when the card is opened
  }

  function panelEvidence(spot) {
    const [yaw] = bearing(fromEye(state.scene.nodes[state.node].eye, spot));
    const t = text();
    const all = state.scene.spots.length;
    const seen = examined(state, state.scene);
    show({
      tag: `${t.level[spot.level]}  ·  ${seen < all ? t.count(seen, all) : t.countDone}`,
      title: spot.title[state.lang],
      sub: spot.sci[state.lang],
      rows: evidenceRows(spot, state.lang),
      buttons: seen < all
        ? [{ text: t.next, act: "next", tone: "main" }, { text: t.vr.close, act: "close" }]
        : [{ text: t.toQuiz, act: "quiz", tone: "main" }, { text: t.vr.close, act: "close" }],
      left: spot.side === "left",
    }, yaw);
  }

  function panelMenu() {
    const t = text().vr;
    show({
      title: t.menu,
      cols: 3,
      buttons: SCENES.map((s) => ({
        act: `scene:${s.id}`,
        text: s.period.name[state.lang],
        sub: s.when[state.lang],
        tone: s === state.scene ? "on" : "plain",
      })),
      foot: [
        [
          ...(examined(state, state.scene) < state.scene.spots.length ? [{ act: "next", text: text().next }] : []),
          { act: "card:0", text: t.card },
          { act: "quiz", text: t.quiz },
        ],
        [
          { act: "turn", text: t.turn },
          ...(begun(state) ? [{ act: "again", text: text().again }] : []),
          { act: "exit", text: t.exit },
          { act: "close", text: t.close, tone: "main" },
        ],
      ],
    });
  }

  const CARD_PAGES = [CARD_ROWS.slice(0, 2), CARD_ROWS.slice(2, 5), CARD_ROWS.slice(5), "parts", "drawing"];
  async function panelCard(page, stay) {
    const { scene, lang: l } = state;
    const t = text();
    const mine = ++turnOfPanel;
    const picture = await cardPicture(page);
    if (mine !== turnOfPanel) return;
    const what = CARD_PAGES[page];
    show({
      tag: `${t.vr.card} ${page + 1}/${CARD_PAGES.length}`,
      title: { drawing: scene.figure.title[l], parts: t.partsTitle }[what] || scene.title[l],
      sub: (page === 0 || what === "parts") && ranks(scene, l),
      picture,
      long: true,
      stay,
      rows:
        what === "drawing" ? [["", scene.figure.note[l]]]
        : what === "parts" ? partRows(l)
        : what.map((k) => [t.card[k], cardText(scene, k, l), t.level[scene.card[k].level]]),
      buttons: [
        { text: t.vr.next, act: `card:${(page + 1) % CARD_PAGES.length}`, tone: "main" },
        { text: t.vr.close, act: "close" },
      ],
    });
  }

  // Globe on the first page, drawing on the last one. Without them the card is still complete.
  const drawn = new Map();
  function cardPicture(page) {
    const { scene, lang: l } = state;
    if (page && page !== CARD_PAGES.length - 1) return null;
    const key = page ? `${scene.id}/${l}` : scene.id;
    if (!drawn.has(key)) drawn.set(key, (page ? drawingImage(scene, l) : globeImage(scene)).catch(() => { drawn.delete(key); }));
    return drawn.get(key);
  }
  async function globeImage(scene) {
    const coast = readCoast(await loadCoast(scene.map.time));
    const image = document.createElement("canvas");
    image.width = image.height = 420;
    drawGlobe(image, coast, { turn: facing(scene.map.then), place: scene.map.then, color: scene.color });
    return { image, share: 0.42 };
  }
  async function drawingImage(scene, l) {
    const [, w, h] = scene.drawing.match(/viewBox="0 0 (\d+) (\d+)"/);
    const svg = labelled(scene, l).replace(
      "<svg ",
      `<svg xmlns="http://www.w3.org/2000/svg" width="${w * 3}" height="${h * 3}" font-family="Segoe UI, Roboto, sans-serif" font-size="13.5" font-weight="500" fill="#fff" `
    );
    const picture = new Image();
    picture.src = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
    await picture.decode();
    const image = document.createElement("canvas");
    image.width = w * 3;
    image.height = h * 3;
    const ctx = image.getContext("2d");
    ctx.drawImage(picture, 0, 0, image.width, image.height);
    ctx.getImageData(0, 0, 1, 1); // throws where the browser would not let WebGL use the drawing
    return { image };
  }

  function panelQuiz(stay) {
    const { scene, lang: l } = state;
    const t = text();
    const given = state.answers[scene.id];
    const { q, options, right, why } = scene.quiz;
    const after = given === right && following(scene);
    show({
      tag: t.quizTitle,
      title: t.vr.quizTitle,
      cols: 1,
      stay,
      rows: [["", q[l]], ...(given == null ? [] : [["", given === right ? `${t.right} ${why[l]}` : t.wrong]])],
      buttons: [
        ...options.map((o, i) => ({ text: plain(o[l]), act: `answer:${i}`, tone: given !== i ? "plain" : i === right ? "right" : "wrong" })),
        ...(after ? [{ text: t.onward(after.period.name[l]), act: `scene:${after.id}`, tone: "main" }] : []),
        { text: t.vr.close, act: "close", tone: after ? "plain" : "main" },
      ],
    });
  }

  function panelError() {
    show({
      title: text().failedPicture,
      rows: [],
      buttons: [{ text: text().retry, act: "retry", tone: "main" }],
    });
  }

  function act(name) {
    const [what, arg] = name.split(":");
    if (what !== "answer") closeSpot();
    if (what === "menu") panelMenu();
    if (what === "next") next();
    if (what === "scene") {
      if (arg === state.scene.id && state.node === "a" && !state.error) show(null);
      else open(arg);
    }
    if (what === "card") panelCard(Number(arg), true);
    if (what === "quiz") panelQuiz();
    if (what === "answer") {
      answer(Number(arg));
      panelQuiz(true);
    }
    if (what === "close") show(null);
    if (what === "turn") { // for hands and gaze: only controllers have a stick to turn with
      show(null);
      world.lookTo(world.facing() + 180);
    }
    if (what === "retry") retry();
    if (what === "again") panelIntro(true); // asks once more before anything is cleared
    if (what === "restart") restart();
    if (what === "exit") world.exitVR();
  }

  let entering = false;
  /** Start the headset. Resolves to null, or to the reason why it did not start. */
  async function enterVR() {
    if (entering) return null;
    entering = true;
    try {
      if (state.support !== "yes") await checkSupport();
      if (state.support !== "yes") return state.support;
      await world.enterVR();
      return null;
    } catch (e) {
      return e.name === "SecurityError" ? "blocked" : "denied";
    } finally {
      entering = false;
    }
  }

  // The panels are drawn on canvases, which do not wait for web fonts by themselves.
  for (const weight of [400, 600]) document.fonts?.load(`${weight} 30px Geist`, "aığİşö").catch(() => {});

  open(sceneId);

  return {
    getState: () => state,
    subscribe(f) {
      listeners.add(f);
      return () => listeners.delete(f);
    },
    /** `f` runs after every new picture on the screen: the page moves its buttons then. */
    onFrame(f) {
      watchers.add(f);
      world.refresh();
      return () => watchers.delete(f);
    },
    project: world.project,
    share: world.share,
    lookAt: (pos) => world.lookTo(...bearing(pos)),
    bringTo: world.bringTo,
    open,
    press: (id) => press(id),
    next,
    halt,
    step: stride,
    hold,
    wayTo,
    facing: world.facing,
    retry,
    closeSpot,
    answer,
    restart,
    enterVR,
    setLanguage(next) {
      if (next === state.lang) return;
      set({ lang: next });
      labelMenu();
      mark();
    },
    dispose() {
      clearTimeout(forget);
      navigator.xr?.removeEventListener?.("devicechange", checkSupport);
      listeners.clear();
      world.dispose();
    },
    // For checks in the browser
    world,
    act,
    SCENES,
  };
}
