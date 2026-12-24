import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import { useLocation } from "react-router-dom";
import { useLanguage } from "../contexts/LanguageContext";
import EvidenceCard, { Rich } from "../components/vr-geotime/EvidenceCard";
import HelpDialog from "../components/vr-geotime/HelpDialog";
import Markers from "../components/vr-geotime/Markers";
import PeriodDock from "../components/vr-geotime/PeriodDock";
import SceneCard from "../components/vr-geotime/SceneCard";
import { createTour, examined } from "../components/vr-geotime/tourStore";
import { TEXT } from "../components/vr-geotime/tourText";
import "../styles/pages/vr-geotime.css";

// ─── VR GEOTIME ─────────────────────────────────────────────────────────────
// Twelve geological periods as 360° pictures, on a screen or in a headset.
//   components/vr-geotime/tourWorld.js  the engine: pictures, looking, WebXR
//   components/vr-geotime/tourStore.js  the visit: what is open, headset panels
//   data/geotime/                       periods, texts, drawings, coastlines
// This file puts the buttons and cards around the picture.

function Icon({ name }) {
  return (
    <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {name === "card" && <><rect x="4" y="3.5" width="16" height="17" rx="2" /><path d="M8 8.5h8M8 12.5h8M8 16.5h5" /></>}
      {name === "headset" && <path d="M4.5 7h15A1.5 1.5 0 0 1 21 8.5v7a1.5 1.5 0 0 1-1.5 1.5h-3.6a2 2 0 0 1-1.6-.8l-1.1-1.5a1.5 1.5 0 0 0-2.4 0l-1.1 1.5a2 2 0 0 1-1.6.8H4.5A1.5 1.5 0 0 1 3 15.5v-7A1.5 1.5 0 0 1 4.5 7Z" />}
      {name === "full" && <path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5" />}
      {name === "small" && <path d="M9 4v5H4M15 4v5h5M9 20v-5H4M15 20v-5h5" />}
    </svg>
  );
}

function Tour({ tour, stage }) {
  const state = useSyncExternalStore(tour.subscribe, tour.getState);
  const { scene, spot, notice, lang } = state;
  const t = TEXT[lang];
  const [cardOpen, setCardOpen] = useState(false);
  const [help, setHelp] = useState(null);
  const [full, setFull] = useState(false);
  const seen = examined(state, scene);

  useEffect(() => {
    const onChange = () => setFull(!!document.fullscreenElement);
    document.addEventListener("fullscreenchange", onChange);
    return () => document.removeEventListener("fullscreenchange", onChange);
  }, []);

  // The stage carries what the styles need: the period's colour and which cards are open.
  useEffect(() => {
    stage.style.setProperty("--accent", scene.color);
    stage.classList.toggle("has-card", cardOpen);
    stage.classList.toggle("has-evidence", !!spot);
    stage.classList.toggle("is-presenting", state.presenting);
  });

  // An opened card must not lie on the thing it is about: turn the view until it stands beside (or above) it.
  useEffect(() => {
    if (!spot || state.presenting) return;
    const view = stage.getBoundingClientRect();
    const card = stage.querySelector(".vrg-evidence").getBoundingClientRect();
    const pin = stage.querySelector(`[data-id="${spot.id}"]`).getBoundingClientRect();
    const [x, y] = [(pin.left + pin.right) / 2, (pin.top + pin.bottom) / 2];
    const near = 40;
    if (x > card.right + near || y < card.top - near || y > card.bottom + near) return;
    const beside = card.width < view.width * 0.6;
    const { pos } = state.markers.find((m) => m.id === spot.id);
    const head = stage.querySelector(".vrg-head > div").getBoundingClientRect().bottom;
    if (beside) tour.bringTo(pos, (card.right + stage.querySelector("canvas").getBoundingClientRect().right) / 2 - view.left, y - view.top);
    else tour.bringTo(pos, view.width / 2, (head + card.top) / 2 - view.top);
  }, [spot]);

  function closeSpot() {
    // Give a keyboard visitor their place back.
    if (stage.querySelector(".vrg-evidence")?.contains(document.activeElement)) {
      stage.querySelector(`[data-id="${spot.id}"]`)?.focus({ preventScroll: true });
    }
    tour.closeSpot();
  }

  useEffect(() => {
    const onKey = (e) => {
      if (e.key !== "Escape" || e.defaultPrevented) return;
      if (spot) closeSpot();
      else setCardOpen(false);
    };
    stage.addEventListener("keydown", onKey);
    return () => stage.removeEventListener("keydown", onKey);
  });

  const hints = [notice?.scale && scene.notice[lang], notice?.how && t.how].filter(Boolean);

  return (
    <>
      <Markers tour={tour} state={state} />

      <header className="vrg-head">
        <div>
          <p className="vrg-period-name">{scene.period.name[lang]}</p>
          <h1><Rich text={scene.title[lang]} /></h1>
          <p className="vrg-when">{scene.when[lang]}, {scene.where[lang]}</p>
          <p className="vrg-count" role="status">
            {!state.ready ? t.loading : seen === scene.spots.length ? t.countDone : t.count(seen, scene.spots.length)}
          </p>
        </div>
        <div className="vrg-tools">
          <button type="button" className="vrg-button" aria-expanded={cardOpen} aria-controls="vrg-card" onClick={() => setCardOpen(!cardOpen)}>
            <Icon name="card" />
            {t.cardButton}
          </button>
          <button type="button" className="vrg-button is-main" onClick={() => tour.enterVR().then(setHelp)}>
            <Icon name="headset" />
            {t.vrButton}
          </button>
          {document.fullscreenEnabled && (
            <button
              type="button"
              className="vrg-button is-icon"
              aria-label={full ? t.fullOff : t.fullOn}
              title={full ? t.fullOff : t.fullOn}
              onClick={() => (full ? document.exitFullscreen() : stage.requestFullscreen()).catch(() => {})}
            >
              <Icon name={full ? "small" : "full"} />
            </button>
          )}
        </div>
      </header>

      {state.error ? (
        <p className="vrg-notice" role="alert">
          {t.failedPicture} <button type="button" onClick={tour.retry}>{t.retry}</button>
        </p>
      ) : (
        !spot && hints.length > 0 && <p className="vrg-notice" role="status">{hints.join(" ")}</p>
      )}

      <div aria-live="polite">{spot && <EvidenceCard key={spot.id} spot={spot} lang={lang} onClose={closeSpot} />}</div>
      {cardOpen && <SceneCard tour={tour} state={state} onClose={() => setCardOpen(false)} />}

      <PeriodDock state={state} onOpen={(id) => tour.open(id)} />
      <div className="vrg-progress" style={{ transform: `scaleX(${state.progress})`, opacity: state.progress < 1 ? 1 : 0 }} aria-hidden="true" />
      {help && <HelpDialog reason={help} lang={lang} onClose={() => setHelp(null)} />}
    </>
  );
}

export default function VRGeoTime() {
  const { lang } = useLanguage();
  const { hash } = useLocation();
  const stage = useRef(null);
  const canvas = useRef(null);
  const [tour, setTour] = useState(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let made;
    try {
      made = createTour(canvas.current, {
        lang,
        sceneId: hash.slice(1),
        // The address names the period, so that a teacher can send a link to it.
        onScene: (scene) => window.history.replaceState(window.history.state, "", `#${scene.id}`),
      });
    } catch (e) { // no WebGL, or a browser that is too old
      console.error(e);
      setFailed(true);
      return undefined;
    }
    setTour(made);
    if (process.env.NODE_ENV !== "production") window.geotime = made; // for checks in the browser
    return () => made.dispose();
  }, []);

  useEffect(() => { tour?.setLanguage(lang); }, [tour, lang]);
  useEffect(() => { if (hash) tour?.open(hash.slice(1)); }, [tour, hash]);
  useEffect(() => {
    const before = document.title;
    document.title = TEXT[lang].pageTitle;
    return () => { document.title = before; };
  }, [lang]);

  return (
    <section className="vrg-stage" ref={stage} aria-label="VR GeoTime">
      <canvas className="vrg-view" ref={canvas} tabIndex={0} aria-label={TEXT[lang].canvas} />
      {failed && <p className="vrg-failed" role="alert">{TEXT[lang].failedStart}</p>}
      {tour && <Tour tour={tour} stage={stage.current} />}
    </section>
  );
}
