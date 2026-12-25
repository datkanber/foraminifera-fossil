import { useEffect, useRef } from "react";
import GlobeView from "./GlobeView";
import { Level, Rich } from "./EvidenceCard";
import { BEFORE, ERAS } from "../../data/geotime/periods";
import { begun, cardText, following, labelled, partRows, plain, ranks } from "./tourStore";
import { CARD_ROWS, TEXT } from "./tourText";

const SHARED_SOURCES = [
  ["mapSource", "https://gws.gplates.org/"],
  ["timeSource", "https://stratigraphy.org/chart"],
];

/** All of Earth history, drawn to scale, and the place of the scene in it. */
function Parts({ scene, lang }) {
  const parts = [BEFORE, ...ERAS];
  const here = (i) => parts[i].id === scene.period.era;
  return (
    <div className="vrg-parts">
      <div className="vrg-strip" aria-hidden="true">
        {parts.map((p, i) => (
          <span key={p.id} className={here(i) ? "is-now" : undefined} style={{ flexGrow: p.from - p.to, background: p.color }} />
        ))}
        <i style={{ left: `${(1 - scene.age / BEFORE.from) * 100}%` }} />
      </div>
      <dl className="vrg-facts">
        {partRows(lang).map(([name, story, when], i) => (
          <div key={name} aria-current={here(i) ? "true" : undefined}>
            <dt>{name} <span>{when}</span></dt>
            <dd>{story}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}

/** Everything about one period: task, facts, time, globe, evidence drawing, question, sources. */
export default function SceneCard({ tour, state, onClose }) {
  const { scene, lang } = state;
  const t = TEXT[lang];
  const { figure, quiz } = scene;
  const given = state.answers[scene.id];
  const after = given === quiz.right && following(scene);
  const box = useRef(null);
  useEffect(() => { box.current.scrollTop = 0; }, [scene]);

  return (
    <aside className="vrg-card" id="vrg-card" aria-label={t.cardButton}>
      <header>
        <h2><Rich text={scene.title[lang]} /></h2>
        <button type="button" className="vrg-close" onClick={onClose} aria-label={t.close}>×</button>
      </header>
      <div ref={box}>
        <dl className="vrg-facts">
          {[["task", scene.task[lang]], ["goal", scene.goal[lang]], ["time", ranks(scene, lang)]].map(([key, text]) => (
            <div key={key}>
              <dt>{t[key]}</dt>
              <dd>{text}</dd>
            </div>
          ))}
          {CARD_ROWS.map((key) => (
            <div key={key}>
              <dt>
                {t.card[key]}
                <Level level={scene.card[key].level} lang={lang} />
              </dt>
              <dd><Rich text={cardText(scene, key, lang)} /></dd>
            </div>
          ))}
        </dl>

        <h3>{t.partsTitle}</h3>
        <Parts scene={scene} lang={lang} />

        <h3>{t.globeTitle}</h3>
        <GlobeView key={scene.id} scene={scene} lang={lang} />

        <h3>{t.figureTitle}: <Rich text={figure.title[lang]} /></h3>
        <figure>
          <div role="img" aria-label={plain(figure.alt[lang])} dangerouslySetInnerHTML={{ __html: labelled(scene, lang) }} />
          <figcaption><Rich text={figure.note[lang]} /></figcaption>
        </figure>

        <section className="vrg-quiz">
          <h3>{t.quizTitle}</h3>
          <p><Rich text={quiz.q[lang]} /></p>
          {quiz.options.map((option, i) => (
            <button
              key={i}
              type="button"
              className={given !== i ? undefined : i === quiz.right ? "is-right" : "is-wrong"}
              onClick={() => tour.answer(i)}
            >
              <Rich text={option[lang]} />
            </button>
          ))}
          <p role="status">
            {given != null && (given === quiz.right ? <>{t.right} <Rich text={quiz.why[lang]} /></> : t.wrong)}
          </p>
          {after && (
            <button type="button" className="vrg-next" onClick={() => { onClose(); tour.open(after.id); }}>
              {t.onward(after.period.name[lang])}
            </button>
          )}
        </section>

        {begun(state) && (
          <p className="vrg-again">
            <button type="button" onClick={() => { onClose(); tour.restart(); }}>{t.again}</button>
            {t.againNote}
          </p>
        )}

        <h3>{t.sources}</h3>
        <ul className="vrg-sources">
          {scene.sources.map((s) => (
            <li key={s.url}><a href={s.url} target="_blank" rel="noreferrer">{s.title}</a></li>
          ))}
          {SHARED_SOURCES.map(([key, url]) => (
            <li key={key}><a href={url} target="_blank" rel="noreferrer">{t[key]}</a></li>
          ))}
        </ul>
        <p className="vrg-made">{t.madeBy}</p>
      </div>
    </aside>
  );
}
