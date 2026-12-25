import { useEffect, useLayoutEffect, useRef } from "react";
import { TEXT } from "./tourText";

/** The points in the picture as real buttons, so that they work with a keyboard and a screen reader. */
export default function Markers({ tour, state }) {
  const box = useRef(null);
  const { markers, spot, aim, lang } = state;

  useEffect(() => tour.share(box.current), [tour]);

  // -jr The engine draws the picture; after each new frame the buttons follow it.
  useLayoutEffect(() => {
    let size = "";
    let top = 0; // points behind the site's menu bar do not count as visible
    let reach = []; // half the width of each label
    const head = box.current.parentElement.querySelector(".vrg-head > div");
    return tour.onFrame(() => {
      const { clientWidth: w, clientHeight: h, children } = box.current;
      const title = head.getBoundingClientRect().bottom - box.current.getBoundingClientRect().top;
      if (size !== `${w} ${h}`) {
        size = `${w} ${h}`;
        top = parseFloat(getComputedStyle(box.current).getPropertyValue("--top")) - 6;
        reach = [...children].map((pin) => pin.lastChild.offsetWidth / 2 + 8);
      }
      markers.forEach((m, i) => {
        const at = tour.project(m.pos);
        const visible = at && at.x > 12 && at.y > top && at.x < w - 12 && at.y < h - 12;
        children[i].toggleAttribute("data-off", !visible);
        children[i].toggleAttribute("data-high", visible && at.y < title + 72); // its label would lie under the title
        if (!at) return;
        // A point out of view waits at the edge: the browser scrolls to a button that gets the focus, however far away it is.
        const x = Math.min(w, Math.max(0, at.x));
        const y = Math.min(h, Math.max(0, at.y));
        children[i].style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px)`;
        const shift = Math.max(0, reach[i] - x) - Math.max(0, x + reach[i] - w); // the whole label stays in the picture
        children[i].lastChild.style.marginLeft = `${shift.toFixed(1)}px`;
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
