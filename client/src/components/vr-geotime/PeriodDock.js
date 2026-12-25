import { useEffect, useRef } from "react";
import { SCENES } from "../../data/geotime";
import { ERAS, PERIODS } from "../../data/geotime/periods";
import { examined, plain, years } from "./tourStore";
import { TEXT } from "./tourText";

const START = PERIODS[0].from;

/** The twelve periods as buttons, and below them the same time drawn to scale. */
export default function PeriodDock({ state, onOpen }) {
  const { lang, scene } = state;
  const t = TEXT[lang];
  const list = useRef(null);

  // On a narrow screen the periods scroll sideways: keep the current one in view.
  useEffect(() => {
    const box = list.current;
    const cell = box.querySelector("[aria-current]");
    if (box.scrollWidth <= box.clientWidth) return;
    const left = cell.getBoundingClientRect().left - box.getBoundingClientRect().left + box.scrollLeft;
    const calm = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    box.scrollTo({ left: left - (box.clientWidth - cell.offsetWidth) / 2, behavior: calm ? "auto" : "smooth" });
  }, [scene]);

  return (
    <nav className="vrg-dock" aria-label={t.dock}>
      <div className="vrg-eras" ref={list}>
        {ERAS.map((era) => {
          const scenes = SCENES.filter((s) => s.period.era === era.id);
          return (
            <div className="vrg-era" key={era.id} style={{ flexGrow: scenes.length }}>
              <p>{t.era(era.name[lang])}: {era.life[lang]}</p>
              <div>
                {scenes.map((s) => {
                  const done = examined(state, s) === s.spots.length;
                  return (
                    <button
                      key={s.id}
                      type="button"
                      className={`vrg-period${done ? " is-done" : ""}`}
                      style={{ "--accent": s.color }}
                      aria-current={s === scene ? "true" : undefined}
                      title={`${t.period(s.period.name[lang])}, ${years(s.period, lang)}. ${plain(s.title[lang])}: ${s.when[lang]}`}
                      onClick={() => onOpen(s.id)}
                    >
                      <img src={s.thumbnail} alt="" width="168" height="100" />
                      <span>{s.period.name[lang]}</span>
                      {done && <span className="vrg-hidden">, {t.done}</span>}
                    </button>
                  );
                })}
              </div>
            </div>
          );
        })}
      </div>
      <div className="vrg-strip" aria-hidden="true">
        {PERIODS.map((p) => (
          <span key={p.id} className={p === scene.period ? "is-now" : undefined} style={{ flexGrow: p.from - p.to, background: p.color }} />
        ))}
        <i style={{ left: `${(1 - scene.age / START) * 100}%` }} />
      </div>
      <p className="vrg-ends">
        <span>{t.dockStart}</span>
        <span>{t.dockNote}</span>
        <span>{t.dockEnd}</span>
      </p>
    </nav>
  );
}
