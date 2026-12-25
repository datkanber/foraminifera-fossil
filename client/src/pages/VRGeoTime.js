import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import { useLocation } from "react-router-dom";
import { useLanguage } from "../contexts/LanguageContext";
import EvidenceCard, { Rich } from "../components/vr-geotime/EvidenceCard";
import HelpDialog from "../components/vr-geotime/HelpDialog";
import Markers from "../components/vr-geotime/Markers";
import PeriodDock from "../components/vr-geotime/PeriodDock";
import SceneCard from "../components/vr-geotime/SceneCard";
import WalkPad from "../components/vr-geotime/WalkPad";
import { createTour, examined, plain, years } from "../components/vr-geotime/tourStore";
import { TEXT } from "../components/vr-geotime/tourText";
import "../styles/pages/vr-geotime.css";

// ─── VR GEOTIME ─────────────────────────────────────────────────────────────
// Twelve geological periods as 360° pictures, on a screen or in a headset.
//   components/vr-geotime/tourWorld.js  the engine: pictures, looking, walking, WebXR
//   components/vr-geotime/tourStore.js  the visit: where we are, what is open, headset panels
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
  const { scene, spot, notice, stop, lang } = state;
  const t = TEXT[lang];
  const [cardOpen, setCardOpen] = useState(false);
  const [help, setHelp] = useState(null);
  const [full, setFull] = useState(false);
  const seen = examined(state, scene);
  const all = scene.spots.length;
  const opener = useRef(null); // the button of the scene card
  const wasOpen = useRef(false);
  const [toQuiz, setToQuiz] = useState(0); // counts the presses of "go to the question"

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

  // Keyboard focus follows the scene card: into it where it covers its own button, and back when it closes.
  useEffect(() => {
    if (cardOpen && getComputedStyle(opener.current).visibility === "hidden") {
      stage.querySelector(".vrg-card .vrg-close").focus({ preventScroll: true });
    }
    if (!cardOpen && wasOpen.current && document.activeElement === document.body) opener.current.focus({ preventScroll: true });
    wasOpen.current = cardOpen;
  }, [cardOpen]);

  // The question stands far down in the scene card.
  useEffect(() => {
    if (!toQuiz) return;
    const quiz = stage.querySelector(".vrg-quiz");
    quiz.parentElement.scrollTop += quiz.getBoundingClientRect().top - quiz.parentElement.getBoundingClientRect().top - 12;
    quiz.querySelector("button").focus({ preventScroll: true });
  }, [toQuiz]);

  // An opened card must not lie on the thing it is about: turn the view until it stands beside (or above) it.
  useEffect(() => {
    if (!spot || state.presenting) return;
    const view = stage.getBoundingClientRect();
    const card = stage.querySelector(".vrg-evidence").getBoundingClientRect();
    const { pos } = state.markers.find((m) => m.id === spot.id);
    const at = tour.project(pos);
    if (!at) return;
    const [x, y] = [view.left + at.x, view.top + at.y];
    const near = 40;
    if (x > card.right + near || y < card.top - near || y > card.bottom + near) return;
    const beside = card.width < view.width * 0.6;
    const head = stage.querySelector(".vrg-head > div").getBoundingClientRect().bottom;
    if (beside) tour.bringTo(pos, (card.right + stage.querySelector("canvas").getBoundingClientRect().right) / 2 - view.left, y - view.top);
    else tour.bringTo(pos, view.width / 2, (head + card.top) / 2 - view.top);
  }, [spot]);

  // The card may reach up to the title. The lines that it would cut through are hidden as a whole.
  useEffect(() => {
    const title = stage.querySelector(".vrg-head > div");
    const card = stage.querySelector(".vrg-evidence");
    const makeRoom = () => {
      const top = card?.isConnected ? card.getBoundingClientRect().top : Infinity;
      for (const line of title.children) line.style.visibility = line.getBoundingClientRect().bottom > top ? "hidden" : "";
    };
    makeRoom();
    if (!card) return undefined;
    const watcher = new ResizeObserver(makeRoom);
    watcher.observe(stage);
    watcher.observe(card);
    return () => watcher.disconnect();
  }, [spot]);

  // Who goes from card to card with the keyboard finds the button of the new card under their finger.
  useEffect(() => {
    const at = document.activeElement;
    const free = at === document.body || at.matches(".vrg-view, .vrg-next");
    if (spot && state.led && free && !state.presenting) stage.querySelector(".vrg-evidence .vrg-next").focus({ preventScroll: true });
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
      if (e.key !== "Escape" || e.defaultPrevented || e.target.closest("dialog")) return;
      if (spot) closeSpot();
      else setCardOpen(false);
    };
    stage.addEventListener("keydown", onKey);
    return () => stage.removeEventListener("keydown", onKey);
  });

  function toggleCard() {
    tour.halt();
    setCardOpen(!cardOpen);
  }
  function enterVR() {
    tour.halt();
    tour.enterVR().then(setHelp);
  }
  function goOn() {
    if (seen < all) tour.next();
    else {
      tour.closeSpot();
      setCardOpen(true);
      setToQuiz(toQuiz + 1);
    }
  }
  const onward = (
    <button type="button" className="vrg-next" onClick={goOn}>
      {seen < all ? t.next : t.toQuiz}
    </button>
  );

  const fingers = window.matchMedia?.("(pointer: coarse)").matches;
  const small = window.matchMedia?.("(min-width: 341px) and (max-width: 640px), (max-height: 560px)").matches;
  const task = <span className="vrg-task"><b>{t.task}:</b> {scene.task[lang]}</span>;
  const taskHint = small && notice?.task && task; // larger screens show it below the title, the smallest only in the scene card
  const hints = [
    notice?.scale && scene.notice[lang],
    notice?.how && (fingers ? t.howTouch : t.how),
    notice?.noWay && t.noWay,
    notice?.look && t.look(notice.look),
  ].filter(Boolean);

  return (
    <>
      <Markers tour={tour} state={state} />

      <header className="vrg-head">
        <div>
          <p className="vrg-period-name">{t.period(scene.period.name[lang])}<span>, {years(scene.period, lang)}</span></p>
          <h1><Rich text={scene.title[lang]} /></h1>
          <p className="vrg-when">{scene.when[lang]}, {scene.where[lang]}</p>
          {task}
          <div className="vrg-found">
            {(state.ready || !state.error) && (
              <p className="vrg-count" role="status">
                {!state.ready || state.waiting ? t.loading : seen === all ? t.countDone : t.count(seen, all)}
              </p>
            )}
            {state.ready && onward}
          </div>
        </div>
        <div className="vrg-tools">
          <button type="button" className="vrg-button" ref={opener} aria-expanded={cardOpen} aria-controls="vrg-card" onClick={toggleCard}>
            <Icon name="card" />
            {t.cardButton}
          </button>
          <button type="button" className="vrg-button is-main" onClick={enterVR}>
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

      {state.error && !spot ? (
        <p className="vrg-notice" role="alert">
          {t.failedPicture} <button type="button" onClick={tour.retry}>{t.retry}</button>
        </p>
      ) : (
        !spot && (taskHint || hints.length > 0) && <p className="vrg-notice" role="status">{taskHint}{hints.join(" ")}</p>
      )}

      <p className="vrg-hidden" role="status">{stop && plain(t.stop(stop.label[lang], stop.points))}</p>
      <div aria-live="polite">{spot && <EvidenceCard key={spot.id} spot={spot} lang={lang} onClose={closeSpot}>{onward}</EvidenceCard>}</div>
      {cardOpen && <SceneCard tour={tour} state={state} onClose={() => setCardOpen(false)} />}

      <WalkPad tour={tour} state={state} />
      <PeriodDock state={state} onOpen={(id) => tour.open(id)} />
      <div className="vrg-progress" style={{ transform: `scaleX(${state.progress})`, opacity: state.progress < 1 ? 1 : 0 }} aria-hidden="true" />
      {help && <HelpDialog reason={help} lang={lang} onClose={() => setHelp(null)} />}
    </>
  );
}

export default function VRGeoTime() {
  const { lang } = useLanguage();
  const location = useLocation();
  const stage = useRef(null);
  const canvas = useRef(null);
  const [tour, setTour] = useState(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let made;
    let first = true;
    try {
      made = createTour(canvas.current, {
        lang,
        sceneId: location.hash.slice(1),
        // The address names the period, so that a teacher can send a link to it and the back button returns to the one before.
        onScene(scene) {
          const hash = `#${scene.id}`;
          if (window.location.hash !== hash) window.history[first ? "replaceState" : "pushState"](window.history.state, "", hash);
          first = false;
        },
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
  // A link to a period, a typed address, the back button. Anything else after the "#" is not
  // for the tour (the site has a link to its main content): the address then names the period again.
  useEffect(() => {
    if (!tour) return undefined;
    const follow = () => {
      if (window.location.pathname !== location.pathname) return; // on the way to another page
      const id = window.location.hash.slice(1);
      const shown = tour.getState().scene.id;
      if (!tour.SCENES.some((s) => s.id === id)) window.history.replaceState(window.history.state, "", `#${shown}`);
      else if (id !== shown) tour.open(id);
    };
    follow();
    // The router does not know the addresses written by the tour, so it can miss a typed one.
    window.addEventListener("popstate", follow);
    return () => window.removeEventListener("popstate", follow);
  }, [tour, location]);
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
