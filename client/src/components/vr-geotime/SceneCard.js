import { useEffect, useRef } from "react";
import GlobeView from "./GlobeView";
import { Level, Rich } from "./EvidenceCard";
import { labelled, plain } from "./tourStore";
import { CARD_ROWS, TEXT } from "./tourText";

const SHARED_SOURCES = [
  ["mapSource", "https://gws.gplates.org/"],
  ["timeSource", "https://stratigraphy.org/chart"],
];

/** Everything about one period: facts, globe, evidence drawing, question, sources. */
export default function SceneCard({ tour, state, onClose }) {
  const { scene, lang } = state;
  const t = TEXT[lang];
  const { figure, quiz } = scene;
  const given = state.answers[scene.id];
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
          {CARD_ROWS.map((key) => (
            <div key={key}>
              <dt>
                {t.card[key]}
                <Level level={scene.card[key].level} lang={lang} />
              </dt>
              <dd><Rich text={scene.card[key][lang]} /></dd>
            </div>
          ))}
        </dl>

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
        </section>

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
