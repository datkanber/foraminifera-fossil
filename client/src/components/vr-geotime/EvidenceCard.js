import { evidenceRows } from "./tourStore";
import { TEXT } from "./tourText";

/** Text in which *scientific names* are marked with asterisks. */
export const Rich = ({ text }) => text.split("*").map((part, i) => (i % 2 ? <i key={i}>{part}</i> : part));

/** How sure we are: evidence, inference, guess or nothing found. */
export const Level = ({ level, lang }) => <span className={`vrg-level is-${level}`}>{TEXT[lang].level[level]}</span>;

/** One point in the picture: what you see, the evidence, what follows, what we made up. Then the button given as children. */
export default function EvidenceCard({ spot, lang, onClose, children }) {
  return (
    <div className="vrg-evidence">
      <Level level={spot.level} lang={lang} />
      <h2><Rich text={spot.title[lang]} /></h2>
      <p className="vrg-sci"><Rich text={spot.sci[lang]} /></p>
      <dl>
        {evidenceRows(spot, lang).map(([name, text]) => (
          <div key={name}>
            <dt>{name}</dt>
            <dd><Rich text={text} /></dd>
          </div>
        ))}
      </dl>
      <div className="vrg-onward">{children}</div>
      <button type="button" className="vrg-close" onClick={onClose} aria-label={TEXT[lang].close}>×</button>
    </div>
  );
}
