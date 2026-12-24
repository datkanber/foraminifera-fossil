import { useLayoutEffect, useRef } from "react";
import { TEXT } from "./tourText";

/** The points in the picture as real buttons, so that they work with a keyboard and a screen reader. */
export default function Markers({ tour, state }) {
  const box = useRef(null);
  const { markers, spot, aim, lang } = state;

  // -jr The engine draws the picture; after each new frame the buttons follow it.
  useLayoutEffect(() => {
    let size = "";
    let top = 0; // points behind the site's menu bar do not count as visible
    return tour.onFrame(() => {
      const { clientWidth: w, clientHeight: h, children } = box.current;
      if (size !== `${w} ${h}`) {
        size = `${w} ${h}`;
        top = parseFloat(getComputedStyle(box.current).getPropertyValue("--top")) - 6;
      }
      markers.forEach((m, i) => {
        const at = tour.project(m.pos);
        const visible = at && at.x > 12 && at.y > top && at.x < w - 12 && at.y < h - 12;
        children[i].toggleAttribute("data-off", !visible);
        if (at) children[i].style.transform = `translate(${at.x.toFixed(1)}px, ${at.y.toFixed(1)}px)`;
      });
    });
  }, [tour, markers]);

  return (
    <div className={`vrg-pins${state.moving || !state.ready ? " is-moving" : ""}`} ref={box}>
      {markers.map((m) => (
        <button
          key={m.id}
          type="button"
          className={`vrg-pin is-${m.kind}${m.done ? " is-done" : ""}${spot?.id === m.id ? " is-open" : ""}${aim === m.id ? " is-aim" : ""}`}
          data-id={m.id}
          data-off=""
          aria-label={m.kind === "go" ? m.label : TEXT[lang].openEvidence(m.label)}
          onClick={() => tour.press(m.id)}
          onFocus={(e) => {
            if (e.currentTarget.hasAttribute("data-off") && e.currentTarget.matches(":focus-visible")) tour.lookAt(m.pos);
          }}
        >
          <i />
          <span>{m.label}</span>
        </button>
      ))}
    </div>
  );
}
