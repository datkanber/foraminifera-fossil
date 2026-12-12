import { useEffect, useRef } from "react";

const GLYPHS = [
  "a", "c", "d", "e", "f", "g", "i", "m", "n", "o", "r", "s", "t", "u", "v", "x",
  "0", "1", "2", "3", "7", "8", "·", "·", ":", "+", "×",
];

function mulberry32(seed) {
  let a = seed >>> 0;
  return function next() {
    a |= 0;
    a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/**
 * Organic 3D ASCII particle ribbon with scroll-driven dispersion/reassembly
 * and subtle pointer repulsion.
 *
 * - progressRef.current === 0: particles flow inside a twisting central S-curve ribbon.
 * - progressRef.current -> 1: particles smoothly disperse across the full dark viewport
 *   and gracefully converge back into the ribbon when scrolling back up.
 * - prefers-reduced-motion: renders a single crisp static frame with zero animation loop.
 */
export default function HeroParticleCanvas({ className = "", progressRef }) {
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
    let smoothProgress = 0;
    let particles = [];

    const pointer = { x: -9999, y: -9999, active: false };

    function buildParticles() {
      const rect = canvas.getBoundingClientRect();
      width = Math.max(320, Math.round(rect.width));
      height = Math.max(360, Math.round(rect.height));
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.round(width * dpr);
      canvas.height = Math.round(height * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

      const rand = mulberry32(202633);
      const count = width < 640 ? 220 : width < 1080 ? 320 : 440;
      const bandWidth = Math.min(width * 0.22, 230);

      particles = [];
      for (let i = 0; i < count; i += 1) {
        // Parametric position along the vertical-diagonal S-ribbon
        const u = rand(); // 0 (top) -> 1 (bottom)
        // Gaussian-ish radial concentration (denser core, soft wisps outside)
        const spread = (rand() + rand() + rand()) / 3 - 0.5;
        const depth = rand() * 2 - 1; // -1 (far) .. +1 (near)
        const phase = rand() * Math.PI * 2;
        const driftSpeed = 0.35 + rand() * 0.85;

        // Dispersed full-viewport coordinates for scroll explosion
        const scatterX = (rand() * 1.12 - 0.06) * width;
        const scatterY = (rand() * 1.12 - 0.06) * height;
        const swirl = (rand() - 0.5) * 180;
        const burstDelay = rand() * 0.16;

        const isTint = rand() < 0.14;
        const baseSize = 9 + ((depth + 1) * 0.5) * 4.2;

        particles.push({
          u,
          spread: spread * bandWidth * (0.75 + Math.sin(u * Math.PI) * 0.45),
          depth,
          phase,
          driftSpeed,
          scatterX,
          scatterY,
          swirl,
          burstDelay,
          glyphIdx: Math.floor(rand() * GLYPHS.length),
          shimmerRate: 0.4 + rand() * 1.2,
          isTint,
          baseSize,
          ox: 0,
          oy: 0,
        });
      }
    }

    function ribbonPoint(u, tSec) {
      // Gentle S-curve descending from top-center-right through center to bottom-center-left
      const spineX =
        width * 0.5 +
        Math.sin(u * Math.PI * 1.65 - 0.55 + tSec * 0.16) * Math.min(width * 0.085, 118) +
        (0.5 - u) * Math.min(width * 0.11, 140);
      const spineY = (u * 1.08 - 0.04) * height;
      return { x: spineX, y: spineY };
    }

    function draw(timeMs) {
      ctx.clearRect(0, 0, width, height);

      const targetP = progressRef ? Math.max(0, Math.min(1, progressRef.current || 0)) : 0;
      if (reducedMotion) {
        smoothProgress = 0;
      } else {
        smoothProgress += (targetP - smoothProgress) * 0.11;
      }

      const tSec = reducedMotion ? 0 : timeMs * 0.001;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";

      for (let i = 0; i < particles.length; i += 1) {
        const p = particles[i];

        // Scroll dispersion factor with subtle per-particle stagger
        const localP = Math.max(0, Math.min(1, (smoothProgress - p.burstDelay) / (1 - p.burstDelay)));
        const ease = 1 - Math.pow(1 - localP, 2.35);

        // Animated ribbon base position (organic helical breathing)
        const flowU = (p.u + tSec * 0.012 * p.driftSpeed) % 1;
        const spine = ribbonPoint(flowU, tSec);
        const helixX = Math.cos(p.phase + tSec * 0.55 * p.driftSpeed + flowU * 5.2) * p.spread;
        const helixY = Math.sin(p.phase + tSec * 0.42 * p.driftSpeed) * 14;
        const rx = spine.x + helixX;
        const ry = spine.y + helixY;

        // Curved 3D arc interpolation from ribbon -> scattered full viewport
        const arc = Math.sin(ease * Math.PI) * p.swirl;
        let x = rx + (p.scatterX - rx) * ease + arc * 0.45;
        let y = ry + (p.scatterY - ry) * ease - Math.abs(arc) * 0.18;

        // Subtle pointer eddy/repulsion when hovering over hero
        if (!reducedMotion && pointer.active) {
          const dx = x - pointer.x;
          const dy = y - pointer.y;
          const distSq = dx * dx + dy * dy;
          const radius = 128;
          if (distSq < radius * radius && distSq > 1) {
            const dist = Math.sqrt(distSq);
            const push = (1 - dist / radius) * 26;
            p.ox += ((dx / dist) * push - p.ox) * 0.16;
            p.oy += ((dy / dist) * push - p.oy) * 0.16;
          } else {
            p.ox *= 0.9;
            p.oy *= 0.9;
          }
          x += p.ox;
          y += p.oy;
        }

        // Depth-modulated size & brightness (shimmers gently and expands slightly during burst)
        const depthNorm = (p.depth + 1) * 0.5;
        const pulse = 0.72 + 0.28 * Math.sin(p.phase + tSec * p.shimmerRate * 1.4);
        const burstBoost = 1 + Math.sin(ease * Math.PI) * 0.35;
        const alpha = Math.min(0.92, (0.14 + depthNorm * 0.56) * pulse * burstBoost);
        const size = p.baseSize * (1 + ease * 0.16 * depthNorm);

        // Occasional calm glyph mutation
        const gShift = reducedMotion ? 0 : Math.floor(tSec * p.shimmerRate * 0.45);
        const glyph = GLYPHS[(p.glyphIdx + gShift) % GLYPHS.length];

        ctx.font = `400 ${size.toFixed(1)}px "Geist Mono", "IBM Plex Mono", Consolas, monospace`;
        if (p.isTint) {
          ctx.fillStyle = `rgba(199, 204, 255, ${(alpha * 0.95).toFixed(3)})`;
        } else {
          ctx.fillStyle = `rgba(255, 255, 255, ${alpha.toFixed(3)})`;
        }
        ctx.fillText(glyph, x, y);
      }
    }

    buildParticles();
    draw(0);

    if (reducedMotion) {
      const onResize = () => {
        buildParticles();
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

    const onPointerMove = (e) => {
      const rect = canvas.getBoundingClientRect();
      pointer.x = e.clientX - rect.left;
      pointer.y = e.clientY - rect.top;
      pointer.active = pointer.x >= 0 && pointer.x <= rect.width && pointer.y >= 0 && pointer.y <= rect.height;
    };

    const onPointerLeave = () => {
      pointer.active = false;
    };

    const onResize = () => buildParticles();

    window.addEventListener("resize", onResize);
    window.addEventListener("pointermove", onPointerMove, { passive: true });
    window.addEventListener("pointerleave", onPointerLeave, { passive: true });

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
      window.removeEventListener("pointermove", onPointerMove);
      window.removeEventListener("pointerleave", onPointerLeave);
      if (observer) observer.disconnect();
    };
  }, [progressRef]);

  return <canvas ref={canvasRef} className={className} aria-hidden="true" />;
}
