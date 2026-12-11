import { useEffect, useRef, useState } from "react";

/**
 * Counts up smoothly when entering the viewport; respects prefers-reduced-motion.
 */
export default function AnimatedCounter({ value, suffix = "", durationMs = 1100 }) {
  const ref = useRef(null);
  const [display, setDisplay] = useState(value);
  const hasAnimated = useRef(false);

  useEffect(() => {
    const el = ref.current;
    if (!el || hasAnimated.current) return undefined;

    const reduced =
      typeof window !== "undefined" &&
      typeof window.matchMedia === "function" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    if (reduced || typeof IntersectionObserver === "undefined") {
      setDisplay(value);
      hasAnimated.current = true;
      return undefined;
    }

    let rafId = 0;
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (!entry.isIntersecting || hasAnimated.current) return;
        hasAnimated.current = true;
        observer.disconnect();
        const start = performance.now();
        const step = (now) => {
          const p = Math.min(1, (now - start) / durationMs);
          const eased = 1 - Math.pow(1 - p, 3);
          setDisplay(Math.round(value * eased));
          if (p < 1) {
            rafId = window.requestAnimationFrame(step);
          } else {
            setDisplay(value);
          }
        };
        rafId = window.requestAnimationFrame(step);
      },
      { threshold: 0.25 }
    );
    observer.observe(el);

    return () => {
      observer.disconnect();
      window.cancelAnimationFrame(rafId);
    };
  }, [value, durationMs]);

  return (
    <span ref={ref} className="dk-stat-value">
      {display}
      {suffix}
    </span>
  );
}
