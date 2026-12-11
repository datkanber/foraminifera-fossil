import { useMemo } from "react";

/**
 * Editorial headline reveal. Renders the complete headline immediately for
 * zero layout shift and instant legibility, animating in with a calm upward
 * fade whenever the text or language changes. Respects `prefers-reduced-motion`.
 */
export default function TypewriterText({ text, segments, delayMs = 0 }) {
  const items = useMemo(() => {
    if (Array.isArray(segments) && segments.length > 0) {
      return segments
        .filter((seg) => seg && typeof seg.text === "string" && seg.text.length > 0)
        .map((seg) => ({
          className: seg.className || "",
          text: seg.text,
        }));
    }
    if (typeof text === "string" && text.length > 0) {
      return [{ className: "", text }];
    }
    return [];
  }, [text, segments]);

  if (items.length === 0) return null;

  const signatureKey = items.map((seg) => `${seg.className}\x01${seg.text}`).join("\x02");

  return (
    <span
      key={signatureKey}
      className="ms-editorial-headline"
      style={delayMs ? { animationDelay: `${Math.min(delayMs, 240)}ms` } : undefined}
    >
      {items.map((seg, idx) =>
        seg.className ? (
          <span key={idx} className={seg.className}>
            {seg.text}
          </span>
        ) : (
          <span key={idx}>{seg.text}</span>
        )
      )}
    </span>
  );
}
