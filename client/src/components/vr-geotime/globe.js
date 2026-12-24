const RAD = Math.PI / 180;

function toUnit(lon, lat) {
  const c = Math.cos(lat * RAD);
  return [c * Math.cos(lon * RAD), c * Math.sin(lon * RAD), Math.sin(lat * RAD)];
}

/** Coastline file (flat lists, tenths of a degree) -> polygons of unit vectors. */
export function readCoast(polygons) {
  return polygons.map((flat) => {
    const points = [];
    for (let i = 0; i < flat.length; i += 2) points.push(toUnit(flat[i] / 10, flat[i + 1] / 10));
    return points;
  });
}

/** Where to look from, so that a place is well inside the visible half and north stays up. */
export const facing = ([lon, lat]) => ({ lon, lat: lat * 0.6 });

/** Draw the globe into a square canvas. `turn` is the point that faces the viewer. */
export function drawGlobe(canvas, coast, { turn, place, color }) {
  const ctx = canvas.getContext("2d");
  const size = canvas.width;
  const c = size / 2;
  const R = c - 3;
  const [sl, cl] = [Math.sin(turn.lon * RAD), Math.cos(turn.lon * RAD)];
  const [sp, cp] = [Math.sin(turn.lat * RAD), Math.cos(turn.lat * RAD)];
  // Unit vector -> right, up, toward the viewer.
  const view = ([x, y, z]) => {
    const t = x * cl + y * sl;
    return [y * cl - x * sl, z * cp - t * sp, t * cp + z * sp];
  };

  ctx.clearRect(0, 0, size, size);
  ctx.beginPath();
  ctx.arc(c, c, R, 0, 7);
  ctx.fillStyle = "#1b2a4a";
  ctx.fill();
  ctx.save();
  ctx.clip();

  ctx.beginPath();
  for (const polygon of coast) {
    const points = polygon.map(view);
    if (!points.some((p) => p[2] > 0)) continue;
    points.forEach(([x, y, z], i) => {
      if (z < 0) { // far side: push it out to the rim
        const k = 1.02 / (Math.hypot(x, y) || 1);
        x *= k;
        y *= k;
      }
      ctx[i ? "lineTo" : "moveTo"](c + x * R, c - y * R);
    });
    ctx.closePath();
  }
  ctx.fillStyle = "#b4b7c4";
  ctx.fill();

  const line = (at) => {
    ctx.beginPath();
    let down = false;
    for (let i = 0; i <= 72; i++) {
      const [x, y, z] = view(at(i / 72));
      if (z > 0) ctx[down ? "lineTo" : "moveTo"](c + x * R, c - y * R);
      down = z > 0;
    }
    ctx.stroke();
  };
  ctx.lineWidth = Math.max(1, size / 260);
  ctx.strokeStyle = "rgba(255,255,255,.16)";
  for (let lon = 0; lon < 360; lon += 30) line((t) => toUnit(lon, -90 + 180 * t));
  for (const lat of [-60, -30, 30, 60]) line((t) => toUnit(360 * t, lat));
  ctx.strokeStyle = "rgba(255,255,255,.55)";
  line((t) => toUnit(360 * t, 0)); // equator
  ctx.restore();

  const [x, y, z] = view(toUnit(place[0], place[1]));
  if (z <= 0) return;
  ctx.beginPath();
  ctx.arc(c + x * R, c - y * R, size * 0.036, 0, 7);
  ctx.fillStyle = color;
  ctx.fill();
  ctx.lineWidth = size * 0.014;
  ctx.strokeStyle = "#0b0b0c";
  ctx.stroke();
}
