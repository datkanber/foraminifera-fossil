import { loadCoast, SCENES } from "../../data/geotime";
import { drawGlobe, facing, readCoast } from "./globe";
import { CARD_ROWS, TEXT } from "./tourText";
import { bearing, createTourWorld, direction } from "./tourWorld";

// ─── THE VISIT ──────────────────────────────────────────────────────────────
// Which period, standpoint and evidence card is open, what was examined so far.
// It lives outside React because the engine and the headset panels need the
// current state between two renders. The page reads it with useSyncExternalStore.

const KEY = "geoknow_vr_geotime";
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
export const evidenceRows = (spot, lang) =>
  ["see", "proof", "infer", "guess"].filter((k) => spot[k]).map((k) => [TEXT[lang][k], spot[k][lang]]);

/** The drawing with its labels in one language. */
export const labelled = (scene, lang) =>
  scene.drawing.replace(/\{(\d+)\}/g, (_, i) =>
    scene.figure.labels[i][lang].replace(/\*([^*]+)\*/g, '<tspan font-style="italic">$1</tspan>')
  );

/** Texts mark scientific names with *asterisks*; labels and buttons cannot show italics. */
export const plain = (text) => text.replaceAll("*", "");

export function createTour(canvas, { lang, sceneId, onScene }) {
  const listeners = new Set();
  let placePins = () => {};
  let state = {
    lang,
    scene: null,
    node: "a",
    spot: null,
    markers: [],
    notice: null, // { scale, how }: which hints to show
    progress: 0, // of the sharp picture, 0–1
    ready: false, // the first picture is on screen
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

  const world = createTourWorld(canvas, {
    frame: () => placePins(),
    leaving: () => set({ moving: true }),
    shown() {
      set({ moving: false, ready: true });
      mark();
    },
    sharp: () => world.prefetch(state.scene.pictures[state.node === "a" ? "b" : "a"]),
    touched: () => { if (state.notice) set({ notice: null }); },
    progress: (progress) => set({ progress }),
    error(e) {
      console.error(e);
      set({ error: true, moving: false });
      if (world.presenting) panelError();
    },
    marker: press,
    action: act,
    xr(presenting) {
      set({ presenting, spot: null });
      if (!presenting) mark();
    },
    xrReady: panelIntro,
  });
  world.setMenuLabel(text().vr.menu);

  const checkSupport = () => world.vrSupport().then((support) => set({ support }));
  checkSupport();
  navigator.xr?.addEventListener?.("devicechange", checkSupport);

  // ── Moving around ──
  function mark() {
    const { scene, node, found } = state;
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
    }));
    const markers = [...paths, ...spots].map((m) => ({ ...m, color: scene.color }));
    world.setMarkers(markers);
    set({ markers });
  }

  // Upright phones see a narrower strip, so some standpoints have a first view of their own for them.
  const firstView = (n) => (n.narrow && !world.presenting && canvas.clientWidth < canvas.clientHeight ? n.narrow : n.start);

  function open(id, node = "a") {
    const scene = SCENES.find((s) => s.id === id) || SCENES[0];
    if (scene === state.scene && node === state.node && !state.error) return;
    set({ scene, node, spot: null, error: false, notice: { scale: !!scene.notice, how: !state.found.length } });
    const [yaw, pitch] = firstView(scene.nodes[node]);
    world.show(scene.pictures[node], { yaw, pitch });
    if (world.presenting) panelIntro();
    onScene?.(scene);
  }

  function walk(to) {
    const { scene, node } = state;
    const [toward] = bearing(fromEye(scene.nodes[node].eye, { at: scene.nodes[to].eye }));
    const [yaw, pitch] = firstView(scene.nodes[to]);
    set({ node: to, spot: null, notice: null });
    world.show(scene.pictures[to], { toward, yaw, pitch });
    if (world.presenting) show(null);
  }

  const retry = () => open(state.scene.id, state.node);

  function press(id) {
    if (id.startsWith("go:")) {
      const to = id.slice(3);
      if (state.error) open(state.scene.id, to);
      else if (to !== state.node) walk(to);
      return;
    }
    // A press can arrive while the old picture still fades.
    const spot = state.scene.spots.find((p) => p.id === id && p.node === state.node);
    if (!spot) return;
    const key = spotKey(state.scene, spot);
    set({ spot, notice: null, found: state.found.includes(key) ? state.found : [...state.found, key] });
    save();
    mark();
    if (world.presenting) panelEvidence(spot);
  }

  const closeSpot = () => { if (state.spot) set({ spot: null }); };

  function answer(index) {
    set({ answers: { ...state.answers, [state.scene.id]: index } });
    save();
  }

  // ── The same content as panels in a headset ──
  let turnOfPanel = 0; // a panel that is still loading its picture must not cover a newer one
  function show(spec, yaw) {
    turnOfPanel++;
    world.setPanel(spec && { color: state.scene.color, ...spec }, yaw);
  }

  let explained = false;
  function panelIntro() {
    const { scene, lang: l } = state;
    const rows = scene.notice ? [["", scene.notice[l]]] : [];
    if (!explained) rows.push(["", text().vr.intro]);
    explained = true;
    show({
      tag: scene.when[l],
      title: scene.title[l],
      sub: scene.where[l],
      rows,
      buttons: [{ text: text().vr.start, act: "close", tone: "main" }],
    });
    cardPicture(0); // so that it is there when the card is opened
  }

  function panelEvidence(spot) {
    const [yaw] = bearing(fromEye(state.scene.nodes[state.node].eye, spot));
    show({
      tag: text().level[spot.level],
      title: spot.title[state.lang],
      sub: spot.sci[state.lang],
      rows: evidenceRows(spot, state.lang),
      buttons: [{ text: text().vr.close, act: "close", tone: "main" }],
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
        { act: "card:0", text: t.card },
        { act: "quiz", text: t.quiz },
        { act: "exit", text: t.exit },
        { act: "close", text: t.close, tone: "main" },
      ],
    });
  }

  const CARD_PAGES = [CARD_ROWS.slice(0, 2), CARD_ROWS.slice(2, 5), CARD_ROWS.slice(5), []]; // the last page is the drawing
  async function panelCard(page, stay) {
    const { scene, lang: l } = state;
    const t = text();
    const mine = ++turnOfPanel;
    const picture = await cardPicture(page);
    if (mine !== turnOfPanel) return;
    const drawing = page === CARD_PAGES.length - 1;
    show({
      tag: `${t.vr.card} ${page + 1}/${CARD_PAGES.length}`,
      title: drawing ? scene.figure.title[l] : scene.title[l],
      picture,
      long: true,
      stay,
      rows: drawing
        ? [["", scene.figure.note[l]]]
        : CARD_PAGES[page].map((k) => [t.card[k], scene.card[k][l], t.level[scene.card[k].level]]),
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
    show({
      tag: t.quizTitle,
      title: t.vr.quizTitle,
      cols: 1,
      stay,
      rows: [["", q[l]], ...(given == null ? [] : [["", given === right ? `${t.right} ${why[l]}` : t.wrong]])],
      buttons: [
        ...options.map((o, i) => ({ text: plain(o[l]), act: `answer:${i}`, tone: given !== i ? "plain" : i === right ? "right" : "wrong" })),
        { text: t.vr.close, act: "close", tone: "main" },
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
    if (what === "retry") retry();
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
      placePins = f;
      world.refresh();
      return () => { placePins = () => {}; };
    },
    project: world.project,
    lookAt: (pos) => world.lookTo(...bearing(pos)),
    bringTo: world.bringTo,
    open,
    press,
    retry,
    closeSpot,
    answer,
    enterVR,
    setLanguage(next) {
      if (next === state.lang) return;
      set({ lang: next });
      world.setMenuLabel(text().vr.menu);
      mark();
    },
    dispose() {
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
