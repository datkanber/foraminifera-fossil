import { useEffect, useLayoutEffect, useRef } from "react";
import { TEXT } from "./tourText";
import { bearing } from "./tourWorld";

const KEYS = { W: "forward", A: "left", S: "back", D: "right" };
/** By place on the keyboard first, so that it also works where these four letters are elsewhere. */
const sideOf = (e) => KEYS[/^Key([WASD])$/.exec(e.code)?.[1]] || KEYS[e.key?.toUpperCase()];
const spoken = "input, textarea, select, [contenteditable], [role=dialog]"; // letters belong to the text there

/** The W A S D keys around a compass that shows where the other standpoints and the points lie. */
export default function WalkPad({ tour, state }) {
  const dial = useRef(null);
  const keys = useRef({});
  const { markers, lang } = state;
  const t = TEXT[lang].walk;

  useLayoutEffect(() => tour.onFrame(() => {
    dial.current.setAttribute("transform", `rotate(${(-tour.facing()).toFixed(1)})`);
    for (const [side, key] of Object.entries(keys.current)) key?.toggleAttribute("data-off", !tour.wayTo(side));
  }), [tour, markers]);

  useEffect(() => {
    const down = new Set(); // the key pressed last decides
    const tell = () => tour.hold([...down].at(-1) || null);
    const onDown = (e) => {
      const side = sideOf(e);
      if (!side || e.repeat || e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.target.closest?.(spoken) || document.querySelector("dialog[open]")) return;
      down.delete(side);
      down.add(side);
      tell();
    };
    const onUp = (e) => { if (down.delete(sideOf(e))) tell(); };
    const onBlur = () => {
      down.clear();
      tell();
    };
    window.addEventListener("keydown", onDown);
    window.addEventListener("keyup", onUp);
    window.addEventListener("blur", onBlur);
    return () => {
      window.removeEventListener("keydown", onDown);
      window.removeEventListener("keyup", onUp);
      window.removeEventListener("blur", onBlur);
    };
  }, [tour]);

  return (
    <div className="vrg-pad" role="group" aria-label={t.title}>
      <svg viewBox="-40 -40 80 80" aria-hidden="true">
        <circle r="39" />
        <path className="vrg-pad-view" d="M0 0 -20.5 -33.2A39 39 0 0 1 20.5 -33.2Z" />
        <g ref={dial}>
          {markers.map((m) => (
            <g key={m.id} transform={`rotate(${bearing(m.pos)[0].toFixed(1)})`} className={m.kind === "go" ? "is-go" : m.done ? "is-done" : ""}>
              {m.kind === "go" ? <path d="M-6 -26 0 -33 6 -26" /> : <circle cy="-17" r="3" />}
            </g>
          ))}
        </g>
      </svg>
      {Object.entries(KEYS).map(([letter, side]) => (
        <button key={side} type="button" className={`is-${side}`} ref={(el) => { keys.current[side] = el; }} aria-label={t[side]} title={`${t[side]} (${letter})`} onClick={() => tour.step(side)}>
          {letter}
        </button>
      ))}
    </div>
  );
}
