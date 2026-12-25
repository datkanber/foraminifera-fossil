import * as THREE from "three";

// ─── 360° TOUR ENGINE ───────────────────────────────────────────────────────
// Plain three.js + WebXR. The visitor stands inside a picture sphere; there are
// no 3D models to load. On a screen both eyes share one picture. In a headset
// each eye gets its own half of a stacked stereo picture.
// Every picture comes with a small file that holds the shape of its scene (how near
// it is in each direction). With it, walking on a screen glides from one picture
// into the next, and a click on the ground is a place in the scene.
// This file knows nothing about periods or texts: tourStore.js tells it what to show.

const RAD = Math.PI / 180;
const RADIUS = 40;
const EYE = 1.6; // height of the visitor's eye above the ground
const FONT = 'Geist, "Segoe UI", system-ui, sans-serif';
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const ease = (t) => t * t * (3 - 2 * t);
const inTime = (job, ms, otherwise) => Promise.race([job, new Promise((done) => { setTimeout(done, ms, otherwise); })]);
/** An angle as a number from -180 to 180. */
export const turn = (a) => ((((a + 180) % 360) + 360) % 360) - 180;
const UP = new THREE.Vector3(0, 1, 0);

/** Unit vector for a direction in the picture (0° = centre, + = right / up). */
export function direction(yaw, pitch = 0) {
  const c = Math.cos(pitch * RAD);
  return new THREE.Vector3(Math.sin(yaw * RAD) * c, Math.sin(pitch * RAD), -Math.cos(yaw * RAD) * c);
}

/** The other way round: [yaw, pitch] of a point seen from the visitor's eye. */
export const bearing = ([x, y, z]) => [Math.atan2(x, -z) / RAD, Math.atan2(y, Math.hypot(x, z)) / RAD];

// Inside-out sphere. "top"/"bottom" pick half of a stacked stereo picture (top = left eye).
function sphere(part, across = 96, down = 56) {
  const g = new THREE.SphereGeometry(RADIUS, across, down);
  g.scale(-1, 1, 1);
  g.rotateY(-Math.PI / 2);
  const uv = g.attributes.uv;
  for (let i = 0; i < uv.count; i++) {
    const v = clamp(1 - uv.getY(i), 0.0004, 0.9996);
    uv.setY(i, part === "top" ? v / 2 : part === "bottom" ? 0.5 + v / 2 : v);
  }
  return g;
}

// ── Walking on a screen ──
// -jr Both pictures are laid over the shape of the scene: every corner of the sphere is
// moved to its real distance, and the visitor's eye moves through that shape. `eye`
// is where the picture was taken, seen from the visitor. Between a near thing and
// what lies behind it the shape is stretched like a rubber sheet, and a surface that
// was seen edge-on is smeared. Such places get a low alpha, so that the other picture
// can fill them. The sheet starts just outside the near thing (`high`), so it has the
// colours of what lies behind.
const SHELL_VERTEX = `
uniform sampler2D nearness;
uniform vec3 eye;
varying vec3 ray;
float cell(ivec2 at) {
  ivec2 size = textureSize(nearness, 0);
  return texelFetch(nearness, ivec2((at.x + size.x) % size.x, clamp(at.y, 0, size.y - 1)), 0).r;
}
void main() {
  ivec2 at = ivec2(uv * vec2(textureSize(nearness, 0)) + 0.5);
  vec4 n = vec4(cell(at), cell(at - ivec2(1, 0)), cell(at - ivec2(0, 1)), cell(at - 1));
  float high = max(max(n.x, n.y), max(n.z, n.w));
  float low = min(min(n.x, n.y), min(n.z, n.w));
  ray = normalize(position) / (high > 1.4 * low ? high : dot(n, vec4(0.25)));
  gl_Position = projectionMatrix * viewMatrix * vec4(ray + eye, 1.0);
}`;
const SHELL_FRAGMENT = `
uniform sampler2D map;
uniform sampler2D nearness;
uniform float fine; // screen pixels per radian
varying vec3 ray;
void main() {
  float z = length(ray);
  vec3 d = ray / z;
  vec2 at = vec2(atan(d.x, -d.z) / 6.283185307 + 0.5, 0.5 - asin(clamp(d.y, -1.0, 1.0)) / 3.141592654);
  float stretch = smoothstep(0.04, 0.12, abs(texture2D(nearness, at).r * z - 1.0));
  // How much of the picture one screen pixel sees in the narrowest direction: 1 = as sharp as taken, 0 = smeared.
  vec3 dx = dFdx(d);
  vec3 dy = dFdy(d);
  float a = dot(dx, dx);
  float b = dot(dx, dy);
  float c = dot(dy, dy);
  float detail = sqrt(max(0.0, 0.5 * (a + c) - sqrt(0.25 * (a - c) * (a - c) + b * b))) * fine;
  gl_FragColor = vec4(sRGBTransferOETF(texture2D(map, at)).rgb, (1.0 - stretch) * smoothstep(0.03, 0.4, detail));
}`;
const MIX_VERTEX = "varying vec2 at; void main() { at = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }";
const MIX_FRAGMENT = `
uniform sampler2D from;
uniform sampler2D to;
uniform float done;
uniform float fill;
varying vec2 at;
void main() {
  vec4 a = texture2D(from, at);
  vec4 b = texture2D(to, at);
  float wa = (1.0 - done + fill) * (a.a + 0.002);
  float wb = (done + fill) * (b.a + 0.002);
  gl_FragColor = vec4((a.rgb * wa + b.rgb * wb) / (wa + wb), 1.0);
}`;

export function createTourWorld(canvas, on = {}) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: "high-performance" });
  const density = () => Math.min(window.devicePixelRatio || 1, 2); // changes with browser zoom and from screen to screen
  renderer.xr.enabled = true;
  renderer.xr.setReferenceSpaceType("local");
  renderer.setClearColor(0x000000, 0); // drawWalk: nothing drawn = nothing seen
  const maxTexture = renderer.capabilities.maxTextureSize;
  const calm = window.matchMedia?.("(prefers-reduced-motion: reduce)");

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x0b0b0c);
  const camera = new THREE.PerspectiveCamera(70, 1, 0.05, 5000);
  camera.layers.enable(1); // screens show the left-eye sphere
  scene.add(camera);
  const rig = new THREE.Group(); // pictures and markers: always centred on the visitor's head
  const panels = new THREE.Group(); // headset panels: stay where they were opened
  scene.add(rig, panels);

  const geometry = { full: sphere("full"), top: sphere("top"), bottom: sphere("bottom") };
  const makeBall = (order) => {
    const material = new THREE.MeshBasicMaterial({ transparent: true, depthTest: false, depthWrite: false, toneMapped: false });
    const eyes = [1, 2].map((layer) => {
      const m = new THREE.Mesh(geometry.full, material);
      m.layers.set(layer);
      m.renderOrder = order;
      m.frustumCulled = false;
      m.visible = false;
      rig.add(m);
      return m;
    });
    return {
      material,
      eyes,
      set(tex, stereo) {
        material.map = tex;
        material.needsUpdate = true;
        eyes[0].geometry = stereo ? geometry.top : geometry.full;
        eyes[1].geometry = stereo ? geometry.bottom : geometry.full;
        eyes.forEach((e) => { e.visible = !!tex; });
      },
      move(v) { eyes.forEach((e) => e.position.copy(v)); },
    };
  };
  let front = makeBall(-10); // what the visitor sees now
  let back = makeBall(-20); // what is coming

  const shellGeometry = sphere("full", 384, 192);
  const makeShell = () => {
    const uniforms = { map: { value: null }, nearness: { value: null }, fine: { value: 1 }, eye: { value: new THREE.Vector3() } };
    const material = new THREE.ShaderMaterial({ uniforms, vertexShader: SHELL_VERTEX, fragmentShader: SHELL_FRAGMENT, side: THREE.DoubleSide, blending: THREE.NoBlending });
    const mesh = new THREE.Mesh(shellGeometry, material);
    mesh.frustumCulled = false;
    const target = new THREE.WebGLRenderTarget(1, 1);
    return { ...uniforms, material, target, stage: new THREE.Scene().add(mesh) };
  };
  const shells = [makeShell(), makeShell()]; // the picture we leave, the picture we come to
  const blend = new THREE.ShaderMaterial({
    uniforms: { from: { value: shells[0].target.texture }, to: { value: shells[1].target.texture }, done: { value: 0 }, fill: { value: 0 } },
    vertexShader: MIX_VERTEX,
    fragmentShader: MIX_FRAGMENT,
    depthTest: false,
    depthWrite: false,
  });
  const screen = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), blend);
  screen.frustumCulled = false;
  let walking = 0; // how many shells are in use

  // ── State ──
  const view = { yaw: 0, pitch: 0, fov: 70 };
  let turnNo = 0; // counts the turns of the view: only the newest one goes on
  let current = null; // { low, full, vr, far, eye }: the standpoint on show: picture addresses and place
  let here = null; // the shape of its scene, once it is loaded
  let ticket = 0;
  let dirty = true;
  let disposed = false;
  let heading = 0; // picture yaw that lies straight ahead in the headset's own space
  const tweens = new Set();
  const xrOn = () => renderer.xr.isPresenting;

  // ── Pictures ──
  const cache = new Map(); // url -> texture, most recent last
  const inflight = new Map();
  const stops = new Map(); // url of a large picture on its way -> what ends its loading
  const reports = new Map(); // url -> who wants to know how much of it is here
  const failed = new Set(); // urls: what the browser kept for them may be the wrong answer

  async function fetchPicture(url, signal) {
    const res = await fetch(url, failed.delete(url) ? { cache: "reload", signal } : { signal });
    if (!res.ok) throw new Error(`${res.status} ${url}`);
    const total = Number(res.headers.get("content-length")) || 0;
    let blob;
    if (total && res.body) {
      const reader = res.body.getReader();
      const parts = [];
      let got = 0;
      for (;;) {
        const { done, value } = await reader.read();
        if (done) break;
        parts.push(value);
        got += value.length;
        reports.get(url)?.(Math.min(got / total, 1));
      }
      blob = new Blob(parts, { type: res.headers.get("content-type") || "image/webp" });
    } else {
      blob = await res.blob();
    }
    let bitmap = await createImageBitmap(blob);
    const limit = Math.min(maxTexture, navigator.deviceMemory && navigator.deviceMemory < 4 ? 4096 : 8192);
    if (bitmap.width > limit) {
      const small = await createImageBitmap(bitmap, {
        resizeWidth: limit,
        resizeHeight: Math.round((bitmap.height * limit) / bitmap.width),
        resizeQuality: "high",
      });
      bitmap.close();
      bitmap = small;
    }
    if (disposed) {
      bitmap.close();
      throw new Error("closed");
    }
    const tex = new THREE.Texture(bitmap);
    tex.colorSpace = THREE.SRGBColorSpace;
    tex.flipY = false;
    tex.generateMipmaps = false;
    tex.minFilter = tex.magFilter = THREE.LinearFilter;
    tex.wrapS = THREE.RepeatWrapping;
    tex.needsUpdate = true;
    tex.userData.big = bitmap.width > 2048;
    renderer.initTexture(tex); // on the graphics card now: the decoded copy can go
    bitmap.close();
    return tex;
  }

  function picture(url, report, large = !!report) {
    if (cache.has(url)) {
      const t = cache.get(url);
      cache.delete(url);
      cache.set(url, t);
      return Promise.resolve(t);
    }
    if (report) reports.set(url, report);
    if (!inflight.has(url)) {
      const stop = new AbortController();
      if (large) stops.set(url, stop);
      inflight.set(url, fetchPicture(url, stop.signal).then((t) => {
        inflight.delete(url);
        stops.delete(url);
        cache.set(url, t);
        const spare = { true: room(), false: 12 }; // large ones, and the small ones of three scenes
        for (const [key, old] of [...cache].reverse()) {
          if (--spare[old.userData.big] >= 0 || old === front.material.map || old === back.material.map) continue;
          cache.delete(key);
          old.dispose();
        }
        return t;
      }, (e) => {
        inflight.delete(url);
        stops.delete(url);
        if (!stop.signal.aborted) failed.add(url);
        throw e;
      }));
    }
    return inflight.get(url);
  }

  // How many large pictures may stay on the graphics card: one for the screen takes 75 MB
  // there, a stereo pair for a headset 133 MB. A computer keeps the neighbours ready; a phone
  // or a headset has little memory to spare.
  const plenty = navigator.deviceMemory >= 8 && !window.matchMedia?.("(pointer: coarse)").matches;
  const room = () => (plenty && !xrOn() ? 4 : 2);

  const shapes = new Map(); // url -> promise of the shape of the scene: 1 / distance in every direction
  function shape(url) {
    if (!shapes.has(url)) {
      shapes.set(url, fetch(url, { signal: AbortSignal.timeout?.(10000) }).then(async (res) => {
        if (!res.ok) throw new Error(`${res.status} ${url}`);
        const data = new Uint16Array(await res.arrayBuffer()); // half floats, twice as wide as high
        const high = Math.sqrt(data.length / 2);
        if (high % 1) throw new Error(`no shape: ${url}`); // the site's start page, sent for a file that is gone
        const tex = new THREE.DataTexture(data, 2 * high, high, THREE.RedFormat, THREE.HalfFloatType);
        tex.minFilter = tex.magFilter = THREE.LinearFilter;
        tex.wrapS = THREE.RepeatWrapping;
        tex.needsUpdate = true;
        return tex;
      }).catch(() => { // without the shape a walk is a simple fade
        shapes.delete(url);
        return null;
      }));
    }
    return shapes.get(url);
  }
  /** How far away the scene is in a direction (unit vector). */
  function reach(dir) {
    if (!here) return dir.y < -0.03 ? EYE / -dir.y : 60;
    const { data, width, height } = here.image;
    const x = Math.floor((Math.atan2(dir.x, -dir.z) / (2 * Math.PI) + 0.5) * width) % width;
    const y = Math.min(height - 1, Math.floor((0.5 - Math.asin(clamp(dir.y, -1, 1)) / Math.PI) * height));
    return 1 / THREE.DataUtils.fromHalfFloat(data[y * width + x]);
  }

  // The graphics card can lose everything (a sleeping phone, a driver reset).
  // The decoded copies are gone too, so the pictures are loaded again.
  async function restore() {
    cache.clear();
    const set = current;
    const low = set && (await picture(set.low).catch(() => null));
    if (!set || set !== current || disposed) return;
    front.set(low, false);
    dirty = true;
    sharpen();
  }
  canvas.addEventListener("webglcontextrestored", restore);

  function tween(ms, step) {
    return new Promise((done) => {
      tweens.add({ start: 0, ms: calm?.matches ? Math.min(ms, 160) : ms, step, done });
      dirty = true;
    });
  }
  const flush = () => {
    tweens.forEach((t) => {
      t.step(1);
      t.done();
    });
    tweens.clear();
  };

  /** Headset: a moment of darkness, in which the picture may change or turn. */
  async function blink(job) {
    await tween(170, (t) => front.material.color.setScalar(1 - t));
    job();
    front.material.color.setScalar(0);
    await tween(240, (t) => front.material.color.setScalar(t));
  }
  /** Headset: turn the picture. The menu button stays in front of the visitor. */
  function turnBy(angle) {
    heading = turn(heading + angle);
    pillYaw = turn(pillYaw + angle);
  }
  /** Headset: turn the picture until this direction lies straight ahead. */
  const turnTo = (yaw) => turnBy(turn(yaw - headYaw()));

  /**
   * Go to a picture. With `walk` the visitor moves there through the scene; without it the pictures dissolve.
   * After a walk in a headset the visitor still faces the same way, unless `ahead` asks for the new view.
   */
  let queue = Promise.resolve();
  function show(set, options) {
    const mine = ++ticket;
    // On a slow line the large pictures of places left behind must not hold up the next one.
    stops.forEach((stop, url) => { if (url !== set.full && url !== set.vr) stop.abort(); });
    flush();
    const fail = (e) => {
      if (mine !== ticket || disposed) return;
      on.error?.(e);
      // The visitor stays at the old place. Its own sharp picture may have been stopped half-way.
      if (current && cache.get(xrOn() ? current.vr : current.full) !== front.material.map) sharpen(mine, true);
    };
    // Only loaded pictures enter the queue: one that hangs must not hold up the next choice.
    return picture(set.low)
      .catch(() => picture(xrOn() ? set.vr : set.full))
      .then(() => (queue = queue.then(() => change(mine, set, options)).catch(fail)), fail);
  }

  async function change(mine, set, { yaw, pitch, walk = false, ahead = false } = {}) {
    if (mine !== ticket || disposed) return;
    const first = !current;
    const way = walk && current ? new THREE.Vector3(...set.eye).sub(tmp.set(...current.eye)) : null;
    const wanted = xrOn() ? set.vr : set.full;
    const low = await picture(set.low).catch(() => picture(wanted)); // the small picture only hides the wait
    const depths = way && !xrOn() && !calm?.matches ? await inTime(Promise.all([shape(current.far), shape(set.far)]), 1200, []) : [];
    if (mine !== ticket || disposed) return;
    const ready = cache.get(xrOn() ? set.vr : set.full); // asked again: a headset may have started during the wait
    current = set;
    here = null;
    shape(set.far).then((t) => { if (set === current) here = t; });
    const apply = () => {
      if (!xrOn()) {
        if (yaw != null) view.yaw = yaw;
        if (pitch != null) view.pitch = pitch;
      } else if (yaw != null && (!way || ahead)) turnTo(yaw);
    };
    if (xrOn()) {
      await blink(() => {
        const pair = cache.get(set.vr); // asked only now: another picture may have pushed it out in the dark
        back.set(pair || low, !!pair);
        back.material.opacity = 1;
        swap();
        apply();
        on.shown?.(set);
      });
    } else if (first) {
      back.set(ready || low, false);
      swap();
      apply();
      on.shown?.(set);
      // A short opening swing. It only adds to the view, so a visitor who drags at once is not fought.
      const mineToTurn = ++turnNo;
      let was = 0;
      tween(2200, (t) => {
        const left = calm?.matches ? 0 : (1 - t) ** 3;
        if (mineToTurn === turnNo) view.yaw -= 16 * (left - was);
        view.fov += 12 * (left - was);
        was = left;
        front.material.color.setScalar(Math.min(1, t * 3));
      });
    } else {
      back.set(ready || low, false);
      back.material.opacity = 1;
      back.material.color.setScalar(1);
      const face = turning(yaw, pitch);
      on.leaving?.();
      if (!way) {
        apply();
        await tween(600, (t) => { front.material.opacity = 1 - ease(t); });
      } else if (depths[0] && depths[1]) {
        dress(shells[0], front.material.map, depths[0]);
        dress(shells[1], back.material.map, depths[1]);
        walking = 2;
        await tween(clamp(500 + 70 * way.length(), 800, 1600), (t) => {
          const k = ease(t);
          poseWalk(way, k);
          face(k);
        });
        walking = 0;
      } else {
        const d = way.normalize();
        await tween(950, (t) => {
          const k = ease(t);
          front.material.opacity = 1 - ease(clamp((t - 0.12) / 0.76, 0, 1));
          if (!calm?.matches) {
            front.move(d.clone().multiplyScalar(-RADIUS * 0.62 * k));
            back.move(d.clone().multiplyScalar(RADIUS * 0.3 * (1 - k)));
          }
          face(k);
        });
      }
      swap();
      on.shown?.(set);
    }
    if (mine === ticket && !disposed) sharpen(mine);
  }

  /** Lay a picture over its shape. */
  function dress(shell, map, nearness) {
    shell.map.value = map;
    shell.nearness.value = nearness;
    shell.target.setSize(canvas.width, canvas.height);
  }
  /** Put the eye at a part (0 to 1) of the way between the two pictures. */
  function poseWalk(way, k) {
    shells[0].eye.value.copy(way).multiplyScalar(-k);
    shells[1].eye.value.copy(way).multiplyScalar(1 - k);
    blend.uniforms.done.value = ease(clamp((k - 0.25) / 0.5, 0, 1));
    blend.uniforms.fill.value = 0.03 * Math.min(1, 8 * k, 8 * (1 - k)); // at both ends one picture is exact
  }
  function drawWalk() {
    for (const { target, stage, fine } of shells.slice(0, walking)) {
      fine.value = target.height / (camera.fov * RAD);
      renderer.setRenderTarget(target);
      renderer.render(stage, camera);
    }
    renderer.setRenderTarget(null);
    renderer.render(screen, camera);
  }
  /** There is no way in this direction: lean over and come back. */
  function nudge(side) {
    if (xrOn() || !here || calm?.matches || tweens.size) return;
    const d = direction(view.yaw + side);
    dress(shells[0], front.material.map, here);
    blend.uniforms.done.value = blend.uniforms.fill.value = 0;
    walking = 1;
    tween(320, (t) => shells[0].eye.value.copy(d).multiplyScalar(-0.22 * Math.sin(Math.PI * t))).then(() => { walking = 0; });
  }

  function swap() {
    [front, back] = [back, front];
    front.eyes.forEach((e) => { e.renderOrder = -10; });
    back.eyes.forEach((e) => { e.renderOrder = -20; });
    const zero = new THREE.Vector3();
    front.move(zero);
    back.move(zero);
    front.material.opacity = 1;
    front.material.color.setScalar(1);
    back.set(null, false);
    dirty = true;
  }

  // Replace the small first picture by the sharp one (or by the stereo pair in a headset).
  async function sharpen(mine = ticket, quiet = false) {
    const set = current;
    if (!set) return;
    const xr = xrOn();
    const url = xr ? set.vr : set.full;
    const stale = () => mine !== ticket || disposed || xr !== xrOn() || set !== current;
    try {
      on.progress?.(cache.has(url) ? 1 : 0);
      const tex = await picture(url, (f) => { if (!stale()) on.progress?.(f); });
      if (stale()) return;
      front.set(tex, xr);
      on.progress?.(1);
      on.sharp?.();
    } catch (e) {
      if (stale()) return;
      on.progress?.(1);
      if (!quiet) on.error?.(e);
    }
    dirty = true;
  }

  /** Get ready for the next steps: small pictures and shapes of the whole scene, large pictures of the neighbours. */
  async function prefetch(all, next) {
    const mine = ticket;
    const stale = () => mine !== ticket || disposed;
    const quietly = (url) => fetch(url, { priority: "low" }).then((r) => r.blob()).catch(() => {});
    if (xrOn()) {
      for (const set of all) if (!cache.has(set.low)) quietly(set.low);
      for (const set of next) if (!cache.has(set.vr)) quietly(set.vr);
      return;
    }
    await Promise.all(all.flatMap((set) => [shape(set.far), picture(set.low).catch(() => {})]));
    if (navigator.connection?.saveData) return;
    for (const set of next) {
      while (plenty && (pointers.size || tweens.size) && !stale()) await new Promise((r) => { setTimeout(r, 200); }); // a large picture would make a turn stutter
      if (stale()) return;
      if (!plenty) await quietly(set.full);
      else if (!cache.has(set.full)) await picture(set.full, null, true).catch(() => {});
    }
  }

  // ── Looking around on a screen ──
  const pointers = new Map();
  let click = null; // a press that has not turned into a drag so far
  let spin = { x: 0, y: 0, t: 0 };
  let pinch = 0;
  const vfov = () => (camera.aspect < 0.8 ? Math.min(view.fov + 12, 95) : view.fov);
  const perPixel = () => vfov() / canvas.clientHeight;

  function look(yaw, pitch) {
    view.yaw = turn(yaw);
    view.pitch = clamp(pitch, -85, 85);
    dirty = true;
  }
  /** A turn in small steps. Each one only adds to the view, so a visitor who drags is not fought. The newest turn ends the one before. */
  function turning(yaw, pitch) {
    const mine = ++turnNo;
    const dy = yaw == null ? 0 : turn(yaw - view.yaw);
    const dp = pitch == null ? 0 : pitch - view.pitch;
    let was = 0;
    return (k) => {
      if (mine !== turnNo) return;
      look(view.yaw + dy * (k - was), view.pitch + dp * (k - was));
      was = k;
    };
  }
  /** Bring a direction into view: smoothly on a screen, in the dark in a headset, where a moving view makes sick. */
  function lookTo(yaw, pitch) {
    if (xrOn()) return blink(() => turnTo(yaw));
    const step = turning(yaw, pitch);
    if (!calm?.matches) return tween(700, (t) => step(ease(t)));
    step(1);
    return Promise.resolve();
  }
  /** Turn so that a point in the picture comes to rest at (x, y) on the screen. */
  function bringTo(pos, x, y) {
    const focal = canvas.clientHeight / 2 / Math.tan((vfov() / 2) * RAD);
    const [yaw, pitch] = bearing(pos);
    const right = Math.atan((x - canvas.clientWidth / 2) / focal) / RAD;
    const up = Math.atan((canvas.clientHeight / 2 - y) / focal) / RAD;
    return lookTo(yaw - right, clamp(pitch - up, -85, 85));
  }
  function zoom(by) {
    view.fov = clamp(view.fov * by, 32, 92);
    dirty = true;
  }
  /** The place in the scene under a point of the screen, seen from the eye. */
  function under(x, y) {
    const dir = new THREE.Vector3((x / canvas.clientWidth) * 2 - 1, 1 - (y / canvas.clientHeight) * 2, 0.5).unproject(camera).normalize();
    return dir.multiplyScalar(Math.min(reach(dir), 200)).toArray();
  }

  // A ring lies on the ground where a click would lead to another standpoint.
  const ring = new THREE.Mesh(
    new THREE.RingGeometry(0.78, 1, 48).rotateX(-Math.PI / 2),
    new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.85, depthTest: false, depthWrite: false, toneMapped: false })
  );
  ring.renderOrder = 20;
  ring.visible = false;
  rig.add(ring);
  let mouse = null; // where it rests on the picture
  /** Show the ring at a place, or hide it (null). */
  function ringAt(pos) {
    const aim = on.aim?.(pos); // "walk", "look" (a thing with a point) or null
    ring.visible = aim === "walk" && pos[1] < -0.45 * EYE && bearing(pos)[1] < -3;
    if (ring.visible) {
      ring.position.set(...pos);
      ring.scale.setScalar(clamp(ring.position.length() * 0.032, 0.09, 3));
    }
    canvas.classList.toggle("is-target", ring.visible || aim === "look");
  }

  const span = () => {
    const [a, b] = [...pointers.values()];
    return Math.hypot(a.x - b.x, a.y - b.y);
  };
  const events = {
    pointerdown(e) {
      canvas.setPointerCapture?.(e.pointerId);
      pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
      spin = { x: 0, y: 0, t: 0 };
      if (pointers.size === 2) pinch = span();
      click = pointers.size === 1 && !e.button ? { x: e.clientX, y: e.clientY, t: e.timeStamp } : null;
      canvas.classList.add("is-grabbing");
      on.touched?.();
    },
    pointermove(e) {
      const p = pointers.get(e.pointerId);
      if (e.pointerType !== "touch") {
        mouse = { x: e.offsetX, y: e.offsetY };
        dirty = true;
      }
      if (!p) return;
      if (e.pointerType === "mouse" && !e.buttons) { // the release was lost, for example outside the window
        events.pointerup(e);
        return;
      }
      if (click && Math.hypot(e.clientX - click.x, e.clientY - click.y) > (e.pointerType === "mouse" ? 5 : 12)) {
        click = null;
      }
      const dx = e.clientX - p.x;
      const dy = e.clientY - p.y;
      p.x = e.clientX;
      p.y = e.clientY;
      if (pointers.size === 2) {
        const s = span();
        if (pinch) zoom(pinch / s);
        pinch = s;
        return;
      }
      const k = perPixel();
      look(view.yaw - dx * k, view.pitch + dy * k);
      spin = { x: -dx * k, y: dy * k, t: e.timeStamp };
    },
    pointerup(e) {
      pointers.delete(e.pointerId);
      pinch = 0;
      if (e.timeStamp - spin.t > 80) spin = { x: 0, y: 0, t: 0 }; // held still before letting go
      if (!pointers.size) canvas.classList.remove("is-grabbing");
      dirty = true;
      if (click && e.type === "pointerup" && e.timeStamp - click.t < 500) on.ground?.(under(e.offsetX, e.offsetY), e.pointerType);
      click = null;
    },
    pointerleave() {
      mouse = null;
      dirty = true;
    },
    // -jr After a quick swipe a phone's browser glides on by itself, even where nothing scrolls, and the next tap only stops that glide.
    // The page would never hear of the tap. With the swipe taken over here, the browser starts no glide.
    touchmove(e) {
      if (pointers.size && !click && e.cancelable) e.preventDefault();
    },
    wheel(e) {
      e.preventDefault();
      zoom(Math.exp(clamp(e.deltaY, -120, 120) * 0.0012));
      on.touched?.();
    },
    keydown(e) {
      if (e.ctrlKey || e.metaKey || e.altKey) return; // the browser's own
      const step = { ArrowLeft: [-6, 0], ArrowRight: [6, 0], ArrowUp: [0, 5], ArrowDown: [0, -5] }[e.key];
      if (step) {
        look(view.yaw + step[0], view.pitch + step[1]);
        on.touched?.();
        e.preventDefault();
      }
      if (e.key === "+" || e.key === "=") zoom(0.9);
      if (e.key === "-") zoom(1.1);
    },
  };
  events.pointercancel = events.pointerup;
  for (const [k, f] of Object.entries(events)) canvas.addEventListener(k, f, k === "wheel" ? { passive: false } : undefined);
  // The keys also work while nothing on the page has the focus, for example before the first click.
  const onBody = (e) => { if (e.target === document.body && !window.scrollY) events.keydown(e); };
  window.addEventListener("keydown", onBody);

  /** Buttons lie over the picture. A drag that begins on one of them turns the view, and the wheel zooms there too. */
  function share(box) {
    let from = null;
    const handlers = {
      pointerdown(e) { from = e; },
      pointermove(e) {
        if (!from || !e.buttons || Math.hypot(e.clientX - from.clientX, e.clientY - from.clientY) <= 12) return;
        events.pointerdown(from); // the picture takes the pointer over, so the button is not pressed
        events.pointermove(e);
        from = null;
      },
      touchmove: events.touchmove,
      wheel: events.wheel,
    };
    for (const [k, f] of Object.entries(handlers)) box.addEventListener(k, f, { passive: false });
    return () => Object.entries(handlers).forEach(([k, f]) => box.removeEventListener(k, f));
  }

  function resize() {
    if (xrOn()) return;
    const w = canvas.clientWidth || 1;
    const h = canvas.clientHeight || 1;
    renderer.setPixelRatio(density());
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    dirty = true;
  }
  let sized = false; // resized inside the next frame, so no empty canvas flashes up
  const watcher = new ResizeObserver(() => { sized = dirty = true; });
  watcher.observe(canvas);

  // ── Markers. On a screen the page draws them as buttons; in a headset they live here. ──
  let markers = [];
  let hotKey = ""; // what the pointing devices touch now
  const markerGroup = new THREE.Group();
  rig.add(markerGroup);

  function board(w, h, px) { // a flat canvas in the air
    const cv = document.createElement("canvas");
    cv.width = px;
    cv.height = Math.round((px * h) / w);
    const tex = new THREE.CanvasTexture(cv);
    tex.colorSpace = THREE.SRGBColorSpace;
    tex.anisotropy = 4;
    const mesh = new THREE.Mesh(
      new THREE.PlaneGeometry(w, h),
      new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthTest: false, depthWrite: false, toneMapped: false })
    );
    mesh.renderOrder = 30;
    return {
      mesh,
      cv,
      ctx: cv.getContext("2d"),
      tall: cv.height,
      zones: [],
      refresh() { tex.needsUpdate = true; },
      fit(used) { // show only the top `used` pixels
        this.tall = used;
        const k = used / cv.height;
        mesh.scale.y = k;
        tex.repeat.y = k;
        tex.offset.y = 1 - k;
      },
      free() {
        tex.dispose();
        mesh.material.dispose();
        mesh.geometry.dispose();
        mesh.removeFromParent();
      },
    };
  }

  function drawMarker(b, m, hot) {
    const { ctx, cv } = b;
    const s = cv.width;
    ctx.clearRect(0, 0, s, s);
    ctx.lineWidth = s * 0.07;
    ctx.beginPath();
    ctx.arc(s / 2, s / 2, s * 0.36, 0, 7);
    if (m.open) { // only a frame: what its panel is about stays visible
      ctx.lineWidth = s * 0.12;
      ctx.strokeStyle = "rgba(11,11,12,.6)";
      ctx.stroke();
      ctx.lineWidth = s * 0.07;
      ctx.strokeStyle = m.color;
      ctx.stroke();
      b.refresh();
      return;
    }
    ctx.fillStyle = hot ? "#fff" : m.done ? m.color : "rgba(11,11,12,.72)";
    ctx.fill();
    ctx.strokeStyle = "#fff";
    ctx.stroke();
    ctx.strokeStyle = ctx.fillStyle = hot || m.done ? "#0B0B0C" : "#fff";
    ctx.lineWidth = s * 0.06;
    ctx.lineCap = ctx.lineJoin = "round";
    ctx.beginPath();
    if (m.kind === "go") {
      ctx.moveTo(s * 0.36, s * 0.56);
      ctx.lineTo(s * 0.5, s * 0.4);
      ctx.lineTo(s * 0.64, s * 0.56);
      ctx.stroke();
    } else if (m.done) {
      ctx.moveTo(s * 0.37, s * 0.51);
      ctx.lineTo(s * 0.47, s * 0.61);
      ctx.lineTo(s * 0.64, s * 0.41);
      ctx.stroke();
    } else {
      ctx.arc(s / 2, s / 2, s * 0.09, 0, 7);
      ctx.fill();
    }
    b.refresh();
  }

  function setMarkers(list) {
    markers.forEach((m) => {
      m.board.free();
      m.tag.free();
    });
    markers = list.map((m) => {
      const pos = new THREE.Vector3(...m.pos);
      const far = pos.length();
      const size = far * Math.tan((m.kind === "go" ? 4.2 : 3.4) * RAD);
      const b = board(size, size, 128);
      b.mesh.position.copy(pos);
      b.mesh.lookAt(0, 0, 0);
      const t = far * Math.tan(2.9 * RAD); // label height: about 3 degrees of view
      const tag = board(t * 6.4, t * 0.95, 640);
      const { ctx, cv } = tag;
      ctx.font = `600 ${cv.height * 0.44}px ${FONT}`;
      const w = Math.min(ctx.measureText(m.label).width + cv.height * 0.9, cv.width);
      ctx.fillStyle = "rgba(11,11,12,.9)";
      ctx.beginPath();
      ctx.roundRect((cv.width - w) / 2, 2, w, cv.height - 4, cv.height * 0.3);
      ctx.fill();
      ctx.fillStyle = "#fff";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(m.label, cv.width / 2, cv.height * 0.53, cv.width - 24);
      tag.refresh();
      tag.mesh.position.copy(pos).addScaledVector(b.mesh.up, size * 0.42 + t * 0.6);
      tag.mesh.lookAt(0, 0, 0);
      tag.mesh.visible = m.kind === "go"; // the others show their name when pointed at, see hover()
      markerGroup.add(b.mesh, tag.mesh);
      drawMarker(b, m, false);
      return { ...m, pos, board: b, tag, reach: size * 0.85, hot: false };
    });
    hotKey = ""; // new marker objects: work out the highlight again
    dirty = true;
  }

  const probe = new THREE.Vector3();
  /** Where a marker sits on the screen, or null when it is behind the visitor. */
  function project(pos) {
    probe.set(...pos).applyMatrix4(camera.matrixWorldInverse);
    if (probe.z > -0.01) return null;
    probe.applyMatrix4(camera.projectionMatrix);
    return { x: ((probe.x + 1) / 2) * canvas.clientWidth, y: ((1 - probe.y) / 2) * canvas.clientHeight };
  }

  // ── Headset panels: tourStore.js describes them, this draws them and finds what was pressed. ──
  const WIDE = 1.02;
  const info = board(WIDE, 1.3, 1100);
  const pill = board(0.34, 0.12, 420); // the menu button, always below the visitor's view
  panels.add(info.mesh, pill.mesh);
  info.mesh.renderOrder = pill.mesh.renderOrder = 35;
  info.mesh.visible = pill.mesh.visible = false;
  let infoSpec = null;
  let pillText = "";

  // Words flow into lines. *Scientific names* are set in italics.
  function wrap(ctx, text, x, y, width, line) {
    const upright = ctx.font;
    const gap = ctx.measureText(" ").width;
    let at = x;
    let italic = false;
    for (const word of text.split(" ")) {
      const parts = word.split("*").map((part, i) => {
        if (i) italic = !italic;
        const font = italic ? `italic ${upright}` : upright;
        ctx.font = font;
        return { part, font, w: ctx.measureText(part).width };
      });
      if (at > x && at + parts.reduce((sum, p) => sum + p.w, 0) > x + width) {
        at = x;
        y += line;
      }
      for (const { part, font, w } of parts) {
        ctx.font = font;
        ctx.fillText(part, at, y);
        at += w;
      }
      at += gap;
    }
    ctx.font = upright;
    return y + line;
  }

  function button(b, act, hot, text, { x, y, w, h, tone = "plain", size = 34, sub }) {
    const { ctx } = b;
    const fill = { right: "#1d7a4c", wrong: "#8a2f3b", main: hot ? "#7083FF" : "#5065F6" }[tone] || (hot ? "#3a3a42" : "#232327");
    ctx.beginPath();
    ctx.roundRect(x, y, w, h, 18);
    ctx.fillStyle = fill;
    ctx.fill();
    ctx.lineWidth = 3;
    ctx.strokeStyle = tone === "on" ? "#fff" : hot ? "#C7CCFF" : "#3d3d45";
    ctx.stroke();
    ctx.fillStyle = "#fff";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.font = `600 ${size}px ${FONT}`;
    ctx.fillText(text, x + w / 2, y + h / 2 - (sub ? size * 0.5 : -2), w - 24);
    if (sub) {
      ctx.font = `400 ${size * 0.76}px ${FONT}`;
      ctx.fillStyle = "#cfcfd6";
      ctx.fillText(sub, x + w / 2, y + h / 2 + size * 0.72, w - 20);
    }
    ctx.textAlign = "left";
    ctx.textBaseline = "alphabetic";
    b.zones.push({ x, y, w, h, act });
  }

  // The panel is laid out once to learn its height, then drawn.
  function drawInfo(hot = -1) {
    info.mesh.visible = !!infoSpec && xrOn();
    if (!infoSpec) return;
    info.fit(Math.min(layInfo(hot, info.cv.height), info.cv.height));
    layInfo(hot, info.tall);
    info.refresh();
  }

  /** spec: { tag, title, sub, color, picture: { image, share }, rows: [[name, text, note]], long, buttons, cols, foot: rows of buttons, stay } */
  function layInfo(hot, H) {
    const { ctx, cv } = info;
    const s = infoSpec;
    const [W, m] = [cv.width, 56];
    ctx.font = `600 34px ${FONT}`;
    const col = 30 + Math.max(...(s.rows || []).map(([name]) => ctx.measureText(name).width)); // for the short names
    ctx.clearRect(0, 0, W, cv.height);
    info.zones = [];
    ctx.beginPath();
    ctx.roundRect(4, 4, W - 8, H - 8, 40);
    ctx.fillStyle = "rgba(20,20,22,.97)";
    ctx.fill();
    ctx.lineWidth = 3;
    ctx.strokeStyle = "#3d3d45";
    ctx.stroke();
    ctx.textAlign = "left";
    ctx.textBaseline = "alphabetic";
    let y = 86;
    if (s.tag) {
      ctx.font = `600 30px ${FONT}`;
      ctx.fillStyle = s.color;
      ctx.fillText(s.tag, m, y, W - 2 * m);
      y += 66;
    }
    ctx.font = `600 54px ${FONT}`;
    ctx.fillStyle = "#fff";
    y = wrap(ctx, s.title, m, y, W - 2 * m, 62) - 8;
    if (s.sub) {
      ctx.font = `400 34px ${FONT}`;
      ctx.fillStyle = "#cfcfd6";
      y = wrap(ctx, s.sub, m, y, W - 2 * m, 46);
    }
    y += 22;
    if (s.picture) {
      const w = (W - 2 * m) * (s.picture.share || 1);
      const h = (w * s.picture.image.height) / s.picture.image.width;
      ctx.drawImage(s.picture.image, (W - w) / 2, y - 32, w, h);
      y += h + 26;
    }
    for (const [name, text, note] of s.rows || []) {
      const short = name && !s.long; // short names sit in a column of their own
      if (name) {
        ctx.font = `600 34px ${FONT}`;
        ctx.fillStyle = s.color;
        ctx.fillText(name, m, y);
        if (note) {
          ctx.font = `400 28px ${FONT}`;
          ctx.fillStyle = "#b9b9c2";
          ctx.textAlign = "right";
          ctx.fillText(note, W - m, y);
          ctx.textAlign = "left";
        }
        if (!short) y += 46;
      }
      ctx.font = `400 35px ${FONT}`;
      ctx.fillStyle = "#f4f4f6";
      y = wrap(ctx, text, short ? m + col : m, y, W - 2 * m - (short ? col : 0), 46) + 18;
    }
    const gap = 16;
    let count = 0;
    const grid = (list, cols) => {
      if (!list?.length) return;
      const w = (W - 2 * m - (cols - 1) * gap) / cols;
      const h = list.some((b) => b.sub) ? 112 : 90;
      list.forEach((b, i) => {
        button(info, b.act, hot === count, b.text, { x: m + (i % cols) * (w + gap), y: y - 6 + Math.floor(i / cols) * (h + gap), w, h, tone: b.tone, sub: b.sub, size: cols > 3 ? 30 : 34 });
        count++;
      });
      y += Math.ceil(list.length / cols) * (h + gap);
    };
    grid(s.buttons, s.cols || s.buttons?.length || 1);
    if (s.foot) y += 14;
    for (const row of s.foot || []) grid(row, row.length);
    return y + (count ? 28 : 10);
  }

  function drawPill(hot = false) {
    pill.ctx.clearRect(0, 0, pill.cv.width, pill.cv.height);
    pill.zones = [];
    button(pill, "menu", hot, pillText, { x: 4, y: 4, w: pill.cv.width - 8, h: pill.cv.height - 8, size: 56 });
    pill.refresh();
  }

  const head = new THREE.Vector3();
  const headQ = new THREE.Quaternion();
  const tmp = new THREE.Vector3();
  function readHead(xrFrame) {
    const pose = xrFrame?.getViewerPose(renderer.xr.getReferenceSpace());
    if (!pose) return false;
    const { position: p, orientation: q } = pose.transform;
    head.set(p.x, p.y, p.z);
    headQ.set(q.x, q.y, q.z, q.w);
    return true;
  }
  /** Direction the head faces, in picture degrees. */
  function headYaw() {
    tmp.set(0, 0, -1).applyQuaternion(headQ);
    return turn(Math.atan2(tmp.x, -tmp.z) / RAD + heading);
  }

  function place(mesh, yaw, pitch, far, tilt = 0) {
    mesh.position.copy(direction(yaw - heading, pitch)).multiplyScalar(far).add(head);
    mesh.lookAt(head.x, mesh.position.y + (head.y - mesh.position.y) * tilt, head.z);
  }

  /**
   * Show a panel beside a direction (yaw), or straight ahead. With `spec.stay` it keeps its place.
   * It opens towards the middle of the visitor's view. Who looks straight at the thing gets it on
   * the right, or on the left with `spec.left`: where it covers less of that thing.
   */
  function setPanel(spec, yaw = null) {
    const stay = spec?.stay && info.mesh.visible;
    infoSpec = spec;
    if (spec && xrOn() && !stay) {
      const off = yaw == null ? 0 : turn(yaw - headYaw());
      const left = Math.abs(off) < 12 ? spec.left : off > 0;
      place(info.mesh, yaw == null ? headYaw() : yaw + (left ? -33 : 33), -3, 1.55);
    }
    drawInfo();
  }

  // ── Pointing in a headset: controllers, hands, gaze and pinch all arrive as a ray. ──
  const ray = new THREE.Raycaster();
  const lineGeo = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), new THREE.Vector3(0, 0, -1)]);
  const lineMat = new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.6, depthTest: false });
  const dotGeo = new THREE.CircleGeometry(0.009, 24);
  const dotMat = new THREE.MeshBasicMaterial({ color: 0xffffff, depthTest: false, transparent: true });
  // Four, not two: when hands are tracked, each pinch arrives as one more input beside them.
  const hands = [0, 1, 2, 3].map((i) => {
    const c = renderer.xr.getController(i);
    c.line = new THREE.Line(lineGeo, lineMat);
    c.line.renderOrder = 40;
    c.line.visible = false;
    c.dot = new THREE.Mesh(dotGeo, dotMat);
    c.dot.renderOrder = 41;
    c.dot.visible = false;
    c.add(c.line);
    scene.add(c, c.dot);
    c.addEventListener("connected", (e) => {
      c.source = e.data;
      c.line.visible = e.data.targetRayMode === "tracked-pointer";
      if (e.data.targetRayMode !== "transient-pointer") return;
      for (const h of hands) { // these hands only point, the pinch presses: hide their rays
        if (!h.source?.hand) continue;
        h.source = null;
        h.line.visible = h.dot.visible = false;
      }
    });
    c.addEventListener("disconnected", () => {
      c.source = null;
      c.line.visible = c.dot.visible = false;
    });
    c.addEventListener("select", () => {
      const h = aim(c);
      if (h) press(h);
      else if (!info.mesh.visible && footing()) on.ground?.(footing(), "headset");
    });
    return c;
  });

  /** Some points lie near the visitor's feet. Is the menu button before one of them, seen from the eye or from a controller? */
  function pillInTheWay() {
    pill.mesh.updateMatrixWorld();
    const places = [head, ...hands.filter((c) => c.source?.targetRayMode === "tracked-pointer").map((c) => c.position)];
    const seen = places.map((v) => pill.mesh.worldToLocal(v.clone())); // on the button: x to the right, y up, z towards the eye
    return markers.some((m) => {
      const to = pill.mesh.worldToLocal(m.board.mesh.getWorldPosition(new THREE.Vector3()));
      return seen.some((from) => {
        const k = from.z / (from.z - to.z); // where the line to the point goes through the plane of the button
        return k > 0 && k < 1 && Math.abs(from.x + (to.x - from.x) * k) < 0.26 && Math.abs(from.y + (to.y - from.y) * k) < 0.13;
      });
    });
  }

  /** Where the ray that was aimed last meets the ground, in picture metres around the head. */
  function footing() {
    const { origin, direction: d } = ray.ray;
    if (d.y > -0.08) return null;
    const p = origin.clone().addScaledVector(d, (origin.y - head.y + EYE) / -d.y).sub(head).applyAxisAngle(UP, -heading * RAD);
    return p.length() < 90 ? p.toArray() : null;
  }

  function aim(c) {
    c.updateMatrixWorld(true);
    ray.setFromXRController(c);
    for (const b of [info, pill]) {
      if (!b.mesh.visible) continue;
      const hit = ray.intersectObject(b.mesh, false)[0];
      if (!hit) continue;
      const x = hit.uv.x * b.cv.width;
      const y = (1 - hit.uv.y) * b.tall;
      return { board: b, index: b.zones.findIndex((z) => x >= z.x && x <= z.x + z.w && y >= z.y && y <= z.y + z.h), far: hit.distance };
    }
    let best = null;
    for (const m of markers) {
      m.board.mesh.getWorldPosition(tmp);
      const along = tmp.clone().sub(ray.ray.origin).dot(ray.ray.direction);
      if (along <= 0) continue;
      const off = ray.ray.distanceToPoint(tmp);
      if (off < m.reach && (!best || off / m.reach < best.score)) best = { marker: m, far: along, score: off / m.reach };
    }
    return best;
  }

  function press(h) {
    if (h.marker) {
      on.marker?.(h.marker.id);
      return;
    }
    const z = h.board.zones[h.index];
    if (z) on.action?.(z.act);
  }

  function hover() {
    let ground = null;
    const hits = hands.map((c) => {
      if (!c.source || c.source.targetRayMode === "transient-pointer") {
        c.dot.visible = false;
        return null;
      }
      const h = aim(c);
      if (!h) ground ||= footing();
      const far = h ? Math.min(h.far, 6) : 2.2;
      c.line.scale.z = far;
      c.dot.visible = !!h || c.source.targetRayMode === "gaze";
      c.dot.position.copy(ray.ray.origin).addScaledVector(ray.ray.direction, far);
      c.dot.lookAt(head);
      c.dot.scale.setScalar(Math.max(far / 1.6, 0.5));
      return h;
    }).filter(Boolean);
    ringAt(hits.length || info.mesh.visible ? null : ground);
    const zone = (b) => hits.find((h) => h.board === b && h.index >= 0)?.index ?? -1;
    const hot = new Set(hits.filter((h) => h.marker).map((h) => h.marker.id));
    const key = `${zone(info)}|${zone(pill)}|${[...hot]}`;
    if (key === hotKey) return;
    hotKey = key;
    if (info.mesh.visible) drawInfo(zone(info));
    drawPill(zone(pill) >= 0);
    for (const m of markers) {
      const h = hot.has(m.id);
      if (h === m.hot) continue;
      m.hot = h;
      m.tag.mesh.visible = m.kind === "go" || (h && !m.open); // an open point has its name on the panel; here it would cover the thing
      m.board.mesh.scale.setScalar(h ? 1.2 : 1);
      drawMarker(m.board, m, h);
    }
  }

  // Pushing a thumbstick sideways turns the visitor by 30°, for those who sit on a fixed chair.
  // Pushing it forward or back is a step to the next standpoint.
  let stick = 0;
  let stride = 0;
  function readSticks() {
    let [x, y] = [0, 0];
    for (const s of renderer.xr.getSession()?.inputSources || []) {
      const [, , sx = 0, sy = 0] = s.gamepad?.axes || [];
      if (Math.abs(sx) > Math.abs(x)) x = sx;
      if (Math.abs(sy) > Math.abs(y)) y = sy;
    }
    if (Math.abs(x) > Math.abs(y)) y = 0;
    else x = 0;
    const pushed = (v, before) => (Math.abs(v) > 0.7 ? Math.sign(v) : Math.abs(v) < 0.35 ? 0 : before);
    const forth = pushed(y, stride);
    if (forth && forth !== stride) on.stride?.(forth < 0 ? 0 : 180);
    stride = forth;
    const now = pushed(x, stick);
    if (now && now !== stick) {
      turnBy(30 * now);
      // An open panel turns with the picture.
      info.mesh.position.sub(head).applyAxisAngle(UP, 30 * now * RAD).add(head);
      info.mesh.rotateOnWorldAxis(UP, 30 * now * RAD);
    }
    stick = now;
  }

  // ── Headset session ──
  async function vrSupport() {
    if (!window.isSecureContext) return "insecure";
    if (!navigator.xr) return "none";
    try {
      return (await navigator.xr.isSessionSupported("immersive-vr")) ? "yes" : "no";
    } catch {
      return "blocked";
    }
  }
  async function enterVR() {
    const session = await navigator.xr.requestSession("immersive-vr", { optionalFeatures: ["hand-tracking", "layers"] });
    const end = () => session.end().catch(() => {});
    if (disposed) return end(); // the visitor left the page before allowing the headset
    // A picture sphere is cheap to draw, so use the panel's real resolution and no edge blur.
    const native = window.XRWebGLLayer?.getNativeFramebufferScaleFactor?.(session) || 1;
    renderer.xr.setFramebufferScaleFactor(clamp(native, 1, 1.5));
    renderer.xr.setFoveation(0);
    await renderer.xr.setSession(session).catch((e) => {
      end();
      throw e;
    });
  }
  let fresh = false;
  let pillYaw = 0;
  let pillPitch = -38;
  renderer.xr.addEventListener("sessionstart", () => {
    fresh = true;
    flush();
    front.material.color.setScalar(1);
    pill.mesh.visible = true;
    drawPill();
    sharpen();
    on.xr?.(true);
  });
  renderer.xr.addEventListener("sessionend", () => {
    if (disposed) return;
    view.yaw = headYaw();
    view.pitch = 0;
    infoSpec = null;
    info.mesh.visible = pill.mesh.visible = false;
    rig.position.set(0, 0, 0);
    rig.rotation.set(0, 0, 0);
    heading = 0;
    front.material.color.setScalar(1);
    if (cache.has(current?.low)) front.set(cache.get(current.low), false); // the stereo pair does not suit a screen
    resize();
    sharpen();
    on.xr?.(false);
  });

  // ── Loop ──
  function runTweens(now) {
    for (const t of tweens) {
      t.start ||= now;
      const k = clamp((now - t.start) / t.ms, 0, 1);
      t.step(k);
      dirty = true;
      if (k === 1) {
        tweens.delete(t);
        t.done();
      }
    }
  }
  function frame(now, xrFrame) {
    if (disposed) return;
    runTweens(now);
    if (xrOn()) {
      const seen = readHead(xrFrame);
      if (fresh && seen) { // what was in the middle of the screen is now straight ahead
        fresh = false;
        heading = 0;
        heading = turn(view.yaw - headYaw());
        pillYaw = headYaw();
        on.xrReady?.();
      }
      readSticks();
      rig.position.copy(head);
      rig.rotation.y = heading * RAD;
      const drift = turn(headYaw() - pillYaw);
      if (Math.abs(drift) > 32) pillYaw = turn(pillYaw + (drift - Math.sign(drift) * 32) * 0.12);
      // The menu button hangs below the view, and lower where it would be before a point.
      const free = [-38, -50, -62].find((pitch) => {
        place(pill.mesh, pillYaw, pitch, 1.25, 1);
        return !pillInTheWay();
      });
      pillPitch += ((free ?? -38) - pillPitch) * 0.12;
      place(pill.mesh, pillYaw, pillPitch, 1.25, 1);
      markerGroup.visible = front.material.color.r > 0.3; // not in the dark of a blink
      hover();
      renderer.render(scene, camera);
      return;
    }
    markerGroup.visible = false;
    if (sized || renderer.getPixelRatio() !== density()) {
      sized = false;
      resize();
    }
    if (!pointers.size && (Math.abs(spin.x) > 0.01 || Math.abs(spin.y) > 0.01) && !calm?.matches) {
      look(view.yaw + spin.x, view.pitch + spin.y);
      spin.x *= 0.92;
      spin.y *= 0.92;
    }
    if (!dirty) return;
    dirty = false;
    camera.fov = vfov();
    camera.position.set(0, 0, 0);
    camera.lookAt(direction(view.yaw, view.pitch));
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld(true);
    ringAt(mouse && !walking && (!pointers.size || click) ? under(mouse.x, mouse.y) : null);
    if (walking) drawWalk();
    else renderer.render(scene, camera);
    on.frame?.(view);
  }
  renderer.setAnimationLoop(frame);
  resize();

  return {
    show,
    prefetch,
    setMarkers,
    project,
    setPanel,
    enterVR,
    vrSupport,
    look,
    lookTo,
    bringTo,
    zoom,
    nudge,
    share,
    view,
    /** The direction the visitor faces, in picture degrees. */
    facing: () => (xrOn() ? headYaw() : view.yaw),
    exitVR: () => renderer.xr.getSession()?.end(),
    get presenting() { return xrOn(); },
    setMenuLabel(text) {
      if (text === pillText) return;
      pillText = text;
      drawPill();
    },
    refresh() { dirty = true; },
    // For checks in the browser
    checkWalk({ maps, shapes: both, way, k }) {
      maps.forEach((map, i) => dress(shells[i], map, both[i]));
      walking = 2;
      poseWalk(new THREE.Vector3(...way), k);
      dirty = true;
    },
    get inside() { return { markers, info, pill, rig, front, back, heading, cache, shapes, here, hands, ring, shells, blend, headYaw: headYaw() }; },
    dispose() {
      disposed = true;
      ticket++;
      stops.forEach((stop) => stop.abort());
      renderer.setAnimationLoop(null);
      renderer.xr.getSession()?.end().catch(() => {});
      watcher.disconnect();
      for (const [k, f] of Object.entries(events)) canvas.removeEventListener(k, f);
      window.removeEventListener("keydown", onBody);
      canvas.removeEventListener("webglcontextrestored", restore);
      markers.forEach((m) => {
        m.board.free();
        m.tag.free();
      });
      [info, pill].forEach((b) => b.free());
      cache.forEach((t) => t.dispose());
      shapes.forEach((s) => s.then((t) => t?.dispose()));
      shells.forEach((s) => {
        s.material.dispose();
        s.target.dispose();
      });
      [...Object.values(geometry), shellGeometry, screen.geometry, blend, ring.geometry, ring.material, lineGeo, dotGeo, lineMat, dotMat, front.material, back.material].forEach((g) => g.dispose());
      renderer.dispose();
      renderer.forceContextLoss(); // free the graphics memory at once; browsers allow only a few contexts
    },
  };
}
