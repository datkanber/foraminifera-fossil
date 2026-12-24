import { useEffect, useRef } from "react";
import { TEXT } from "./tourText";

/** Shown when no headset could be started: why, and how to do it. */
export default function HelpDialog({ reason, lang, onClose }) {
  const { title, why, steps, comfort, ok } = TEXT[lang].help;
  const dialog = useRef(null);
  useEffect(() => { dialog.current.showModal(); }, []);
  return (
    <dialog className="vrg-help" ref={dialog} onClose={onClose} aria-labelledby="vrg-help-title">
      <h2 id="vrg-help-title">{title}</h2>
      <p>{why[reason]}</p>
      <ol>{steps.map((step) => <li key={step}>{step}</li>)}</ol>
      <p>{comfort}</p>
      <button type="button" className="vrg-button is-main" onClick={() => dialog.current.close()}>{ok}</button>
    </dialog>
  );
}
