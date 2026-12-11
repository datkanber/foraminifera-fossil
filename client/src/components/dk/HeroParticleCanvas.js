import { useEffect, useRef } from "react";

const GLYPHS = ["·", "·", "·", "+", "×", "·", "∘", "·"];

/**
 * Calm drifting dot / ASCII coordinate particle canvas for the dark Hero band.
 * Scales cleanly to devicePixelRatio, pauses when hidden, and renders a crisp
 * static frame when `prefers-reduced-motion: reduce` is enabled.
 */
export default function HeroParticleCanvas({ className = "" }) {
  const canvasRef = useRef(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return undefined;
    const ctx = canvas.getContext("2d");
    if (!ctx) return undefined;

    const reducedMotion =
      typeof window !== "undefined" &&
      typeof window.matchMedia === "function" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    let width = 0;
    let height = 0;
    let dpr = 1;
    let rafId = 0;
    let isVisible = true;
    let particles = [];

    function buildGrid() {
      const rect = canvas.getBoundingClientRect();
      width = Math.max(320, Math.round(rect.width));
      height = Math.max(320, Math.round(rect.height));
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.round(width * dpr);
      canvas.height = Math.round(height * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

      const step = width < 640 ? 34 : 30;
      const cols = Math.ceil(width / step) + 1;
      const rows = Math.ceil(height / step) + 1;
      particles = [];
      for (let r = 0; r < rows; r += 1) {
        for (let c = 0; c < cols; c += 1) {
          const idx = r * cols + c;
          particles.push({
            x: c * step,
            y: r * step,
            phase: (c * 0.34) + (r * 0.27),
            glyph: GLYPHS[idx % GLYPHS.length],
            isAccent: (c * 7 + r * 13) % 19 === 0,
          });
        }
      }
    }

    function draw(timeMs) {
      ctx.clearRect(0, 0, width, height);
      const t = timeMs * 0.00055;
      ctx.font = '500 11px "Geist Mono", "IBM Plex Mono", Consolas, monospace';
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";

      for (let i = 0; i < particles.length; i += 1) {
        const p = particles[i];
        const wave = Math.sin(p.phase + t) * Math.cos(p.phase * 0.55 - t * 0.7);
        const alpha = 0.07 + ((wave + 1) * 0.5) * (p.isAccent ? 0.38 : 0.16);
        const dx = reducedMotion ? 0 : Math.cos(p.phase + t) * 2.2;
        const dy = reducedMotion ? 0 : Math.sin(p.phase + t * 0.85) * 2.2;

        if (p.isAccent) {
          ctx.fillStyle = `rgba(199, 204, 255, ${alpha.toFixed(3)})`;
        } else {
          ctx.fillStyle = `rgba(255, 255, 255, ${alpha.toFixed(3)})`;
        }
        ctx.fillText(p.glyph, p.x + dx, p.y + dy);
      }
    }

    buildGrid();
    draw(0);

    if (reducedMotion) {
      const onResize = () => {
        buildGrid();
        draw(0);
      };
      window.addEventListener("resize", onResize);
      return () => window.removeEventListener("resize", onResize);
    }

    const observer =
      typeof IntersectionObserver !== "undefined"
        ? new IntersectionObserver(([entry]) => {
            isVisible = entry.isIntersecting;
          })
        : null;
    if (observer) observer.observe(canvas);

    const onResize = () => buildGrid();
    window.addEventListener("resize", onResize);

    const loop = (now) => {
      if (isVisible && !document.hidden) {
        draw(now);
      }
      rafId = window.requestAnimationFrame(loop);
    };
    rafId = window.requestAnimationFrame(loop);

    return () => {
      window.cancelAnimationFrame(rafId);
      window.removeEventListener("resize", onResize);
      if (observer) observer.disconnect();
    };
  }, []);

  return <canvas ref={canvasRef} className={className} aria-hidden="true" />;
}
