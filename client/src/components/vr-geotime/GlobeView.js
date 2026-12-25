import { useEffect, useRef, useState } from "react";
import { loadCoast } from "../../data/geotime";
import { drawGlobe, facing, readCoast } from "./globe";
import { TEXT } from "./tourText";

const SIZE = 148; // CSS pixels, see .vrg-globe canvas

/** Where the place lay then and where it is today, on a globe that can be turned. */
export default function GlobeView({ scene, lang }) {
  const t = TEXT[lang];
  const canvas = useRef(null);
  const turn = useRef(null);
  const grip = useRef(null); // last pointer position while dragging
  const [when, setWhen] = useState("then");
  const [shown, setShown] = useState(null); // coastlines and place belong together

  useEffect(() => {
    let current = true;
    const place = scene.map[when];
    loadCoast(when === "now" ? 0 : scene.map.time)
      .then((coast) => {
        if (!current) return;
        turn.current = facing(place);
        setShown({ coast: readCoast(coast), place });
      })
      .catch(() => {}); // the text beside it still says where the place was
    return () => { current = false; };
  }, [scene, when]);

  const draw = () => {
    if (shown) drawGlobe(canvas.current, shown.coast, { turn: turn.current, place: shown.place, color: scene.color });
  };
  useEffect(draw);

  // The swipe is taken over, as in tourWorld.js (touchmove): otherwise the browser would swallow the next tap.
  useEffect(() => {
    const globe = canvas.current;
    const own = (e) => e.preventDefault();
    globe.addEventListener("touchmove", own, { passive: false });
    return () => globe.removeEventListener("touchmove", own);
  }, []);

  const drag = (e) => {
    if (!grip.current || !shown) return;
    const k = 120 / SIZE;
    turn.current.lon -= (e.clientX - grip.current.x) * k;
    turn.current.lat = Math.max(-85, Math.min(85, turn.current.lat + (e.clientY - grip.current.y) * k));
    grip.current = { x: e.clientX, y: e.clientY };
    draw();
  };

  const pixels = SIZE * Math.min(Math.ceil(window.devicePixelRatio || 1), 2);
  return (
    <div className="vrg-globe">
      <canvas
        ref={canvas}
        width={pixels}
        height={pixels}
        role="img"
        aria-label={t.globeAlt(scene.where[lang])}
        onPointerDown={(e) => {
          e.currentTarget.setPointerCapture(e.pointerId);
          grip.current = { x: e.clientX, y: e.clientY };
        }}
        onPointerMove={drag}
        onLostPointerCapture={() => { grip.current = null; }}
      />
      <div>
        <button type="button" aria-pressed={when === "then"} onClick={() => setWhen("then")}>
          {scene.map.time ? t.then(scene.map.time) : scene.when[lang]}
        </button>
        <button type="button" aria-pressed={when === "now"} onClick={() => setWhen("now")}>{t.now}</button>
        <p>{t.globeHint(scene.where[lang])}</p>
      </div>
    </div>
  );
}
