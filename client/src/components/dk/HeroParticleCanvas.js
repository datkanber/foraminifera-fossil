import { useEffect, useRef } from "react";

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
 * Draws one of 6 microscopic benthic foraminifera test archetypes (pure Canvas 2D vector art)
 * or a subtle pelagic calcite micro-grain.
 */
function drawMicroFossil(ctx, type, r, strokeColor, fillColor) {
  ctx.strokeStyle = strokeColor;
  ctx.fillStyle = fillColor;
  ctx.lineCap = "round";
  ctx.lineJoin = "round";

  if (type === 0) {
    // Planispiral chambered spiral (Nummulites / Amphistegina / Ammodiscus)
    ctx.lineWidth = 0.95;
    ctx.beginPath();
    const turns = 2.15;
    const steps = 26;
    for (let s = 0; s <= steps; s += 1) {
      const frac = s / steps;
      const theta = frac * Math.PI * 2 * turns;
      const rad = r * (0.14 + 0.86 * frac);
      const px = Math.cos(theta) * rad;
      const py = Math.sin(theta) * rad;
      if (s === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    }
    ctx.stroke();

    // Delicate radial septa along outer whorl
    ctx.lineWidth = 0.7;
    const septaCount = 8;
    for (let k = 0; k < septaCount; k += 1) {
      const ang = (k / septaCount) * Math.PI * 2;
      const rIn = r * 0.54;
      const rOut = r * 0.96;
      ctx.beginPath();
      ctx.moveTo(Math.cos(ang) * rIn, Math.sin(ang) * rIn);
      ctx.quadraticCurveTo(
        Math.cos(ang + 0.22) * (r * 0.76),
        Math.sin(ang + 0.22) * (r * 0.76),
        Math.cos(ang + 0.08) * rOut,
        Math.sin(ang + 0.08) * rOut
      );
      ctx.stroke();
    }
    return;
  }

  if (type === 1) {
    // Biserial alternating chambers (Textularia / Spiroplectammina)
    ctx.lineWidth = 0.9;
    const pairs = 4;
    for (let k = 0; k < pairs; k += 1) {
      const y = -r * 0.95 + k * (r * 0.58);
      const w = r * (0.28 + k * 0.14);
      const h = r * 0.26;
      // Left chamber
      ctx.beginPath();
      ctx.ellipse(-w * 0.58, y, w * 0.62, h, -0.22, 0, Math.PI * 2);
      ctx.stroke();
      // Right offset chamber
      ctx.beginPath();
      ctx.ellipse(w * 0.58, y + r * 0.22, w * 0.62, h, 0.22, 0, Math.PI * 2);
      ctx.stroke();
    }
    return;
  }

  if (type === 2) {
    // Uniserial beaded chamber chain (Nodosaria / Reophax)
    ctx.lineWidth = 0.92;
    const radii = [0.22, 0.3, 0.37, 0.42];
    let cy = -r * 0.95;
    for (let k = 0; k < radii.length; k += 1) {
      const cr = r * radii[k];
      cy += cr;
      ctx.beginPath();
      ctx.arc(0, cy, cr, 0, Math.PI * 2);
      ctx.stroke();
      cy += cr * 0.88;
    }
    return;
  }

  if (type === 3) {
    // Fusiform / miliolid elongated shell with internal chamberlet ribs (Alveolina / Borelis)
    ctx.lineWidth = 0.92;
    ctx.beginPath();
    ctx.moveTo(-r * 1.15, 0);
    ctx.quadraticCurveTo(0, -r * 0.78, r * 1.15, 0);
    ctx.quadraticCurveTo(0, r * 0.78, -r * 1.15, 0);
    ctx.closePath();
    ctx.stroke();

    // Fine internal longitudinal flosculinization ribs
    ctx.lineWidth = 0.65;
    ctx.beginPath();
    ctx.moveTo(-r * 0.96, 0);
    ctx.quadraticCurveTo(0, -r * 0.36, r * 0.96, 0);
    ctx.moveTo(-r * 0.96, 0);
    ctx.quadraticCurveTo(0, r * 0.36, r * 0.96, 0);
    ctx.stroke();
    return;
  }

  if (type === 4) {
    // Discoid concentric equatorial rings (Discocyclina / Orbitoclypeus)
    ctx.lineWidth = 0.85;
    ctx.beginPath();
    ctx.arc(0, 0, r * 0.95, 0, Math.PI * 2);
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(0, 0, r * 0.58, 0, Math.PI * 2);
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(0, 0, r * 0.24, 0, Math.PI * 2);
    ctx.fill();

    // Equatorial chamberlet partitions
    ctx.lineWidth = 0.6;
    for (let k = 0; k < 6; k += 1) {
      const ang = (k / 6) * Math.PI * 2;
      ctx.beginPath();
      ctx.moveTo(Math.cos(ang) * r * 0.58, Math.sin(ang) * r * 0.58);
      ctx.lineTo(Math.cos(ang) * r * 0.95, Math.sin(ang) * r * 0.95);
      ctx.stroke();
    }
    return;
  }

  if (type === 5) {
    // Stellate / radiating micro-test (Asterocyclina / Rhabdammina)
    ctx.lineWidth = 0.9;
    const rays = 5;
    ctx.beginPath();
    for (let k = 0; k < rays * 2; k += 1) {
      const ang = (k / (rays * 2)) * Math.PI * 2 - Math.PI / 2;
      const rad = k % 2 === 0 ? r * 1.04 : r * 0.44;
      const px = Math.cos(ang) * rad;
      const py = Math.sin(ang) * rad;
      if (k === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    }
    ctx.closePath();
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(0, 0, r * 0.2, 0, Math.PI * 2);
    ctx.stroke();
    return;
  }

  // Type 6: Delicate pelagic calcite micro-grain / marine snow speck
  if (r > 1.7) {
    ctx.lineWidth = 0.75;
    ctx.beginPath();
    ctx.arc(0, 0, r * 0.85, 0, Math.PI * 2);
    ctx.stroke();
  } else {
    ctx.beginPath();
    ctx.arc(0, 0, r, 0, Math.PI * 2);
    ctx.fill();
  }
}

/**
 * 3D Microscopic Foraminifera Fossil Current Canvas.
 *
 * - progressRef.current === 0: delicate vector foraminifera shells (planispiral, biserial,
 *   uniserial, fusiform, discoid, stellate) flow smoothly inside a central 3D S-curve stream.
 * - progressRef.current -> 1: specimens disperse gracefully across the obsidian viewport
 *   and re-converge smoothly back into the central fossil stream on scroll-up.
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
    let specimens = [];

    const pointer = { x: -9999, y: -9999, active: false };

    function buildSpecimens() {
      const rect = canvas.getBoundingClientRect();
      width = Math.max(320, Math.round(rect.width));
      height = Math.max(360, Math.round(rect.height));
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.round(width * dpr);
      canvas.height = Math.round(height * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

      const rand = mulberry32(594780);
      // Calm, sparse particle field (~65% lighter than before) for effortless readability
      const count = width < 640 ? 60 : width < 1080 ? 88 : 115;
      const bandWidth = Math.min(width * 0.14, 148);

      specimens = [];
      for (let i = 0; i < count; i += 1) {
        const u = rand();
        const spread = (rand() + rand() + rand()) / 3 - 0.5;
        const depth = rand() * 2 - 1; // -1 (far) .. +1 (near)
        const phase = rand() * Math.PI * 2;
        const driftSpeed = 0.22 + rand() * 0.48;

        // ~28% delicate micro-foraminifera silhouettes, ~72% fine pelagic calcite micro-dots
        const roll = rand();
        let type = 6;
        if (roll < 0.08) type = 0;       // Planispiral spiral
        else if (roll < 0.12) type = 1;  // Biserial alternating
        else if (roll < 0.16) type = 2;  // Uniserial beaded
        else if (roll < 0.20) type = 3;  // Fusiform Alveolina
        else if (roll < 0.24) type = 4;  // Discoid Discocyclina
        else if (roll < 0.28) type = 5;  // Stellate Asterocyclina

        const depthNorm = (depth + 1) * 0.5;
        const radius =
          type === 6
            ? 0.7 + depthNorm * 1.15
            : 3.4 + depthNorm * 4.8;

        const scatterX = (rand() * 1.12 - 0.06) * width;
        const scatterY = (rand() * 1.12 - 0.06) * height;
        const swirl = (rand() - 0.5) * 160;
        const burstDelay = rand() * 0.16;

        specimens.push({
          u,
          spread: spread * bandWidth * (0.72 + Math.sin(u * Math.PI) * 0.36),
          depth,
          depthNorm,
          phase,
          driftSpeed,
          type,
          radius,
          angle: rand() * Math.PI * 2,
          rotSpeed: (rand() - 0.5) * 0.22,
          scatterX,
          scatterY,
          swirl,
          burstDelay,
          isAccent: rand() < 0.14,
          isMint: rand() < 0.06,
          ox: 0,
          oy: 0,
        });
      }
    }

    function ribbonPoint(u, tSec) {
      // Narrow, calm vertical spine centered in the open negative space between headline & right blurb
      const centerRatio = width >= 1080 ? 0.555 : 0.72;
      const spineX =
        width * centerRatio +
        Math.sin(u * Math.PI * 1.3 - 0.35 + tSec * 0.1) * Math.min(width * 0.036, 46);
      const spineY = (u * 0.94 + 0.03) * height;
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

      for (let i = 0; i < specimens.length; i += 1) {
        const s = specimens[i];

        const localP = Math.max(0, Math.min(1, (smoothProgress - s.burstDelay) / (1 - s.burstDelay)));
        const ease = 1 - Math.pow(1 - localP, 2.3);

        // Gentle marine-current flow along central S-ribbon
        const flowU = (s.u + tSec * 0.009 * s.driftSpeed) % 1;
        const spine = ribbonPoint(flowU, tSec);
        const helixX = Math.cos(s.phase + tSec * 0.44 * s.driftSpeed + flowU * 4.8) * s.spread;
        const helixY = Math.sin(s.phase + tSec * 0.35 * s.driftSpeed) * 14;
        const rx = spine.x + helixX;
        const ry = spine.y + helixY;

        // Curved 3D dispersion arc on scroll
        const arc = Math.sin(ease * Math.PI) * s.swirl;
        let x = rx + (s.scatterX - rx) * ease + arc * 0.45;
        let y = ry + (s.scatterY - ry) * ease - Math.abs(arc) * 0.18;

        // Smooth microscope-fluid pointer eddy
        if (!reducedMotion && pointer.active) {
          const dx = x - pointer.x;
          const dy = y - pointer.y;
          const distSq = dx * dx + dy * dy;
          const radius = 136;
          if (distSq < radius * radius && distSq > 1) {
            const dist = Math.sqrt(distSq);
            const push = (1 - dist / radius) * 28;
            s.ox += ((dx / dist) * push - s.ox) * 0.15;
            s.oy += ((dy / dist) * push - s.oy) * 0.15;
          } else {
            s.ox *= 0.9;
            s.oy *= 0.9;
          }
          x += s.ox;
          y += s.oy;
        }

        const pulse = 0.84 + 0.16 * Math.sin(s.phase + tSec * 0.7);
        const burstBoost = 1 + Math.sin(ease * Math.PI) * 0.2;
        // Soft vertical edge fade so particles never collide with the navbar or bottom strip
        const yNorm = y / height;
        const edgeFade =
          Math.min(1, Math.max(0, (yNorm - 0.08) / 0.16)) *
          Math.min(1, Math.max(0, (0.86 - yNorm) / 0.18));
        const baseAlpha = s.type === 6
          ? 0.1 + s.depthNorm * 0.3
          : 0.1 + s.depthNorm * 0.34;
        const alpha = Math.min(0.45, baseAlpha * pulse * burstBoost * edgeFade);
        if (alpha < 0.015) continue;
        const drawR = s.radius * (1 + ease * 0.18 * s.depthNorm);
        const rot = s.angle + tSec * s.rotSpeed + ease * (s.rotSpeed >= 0 ? 1.1 : -1.1);

        let strokeColor;
        let fillColor;
        if (s.isMint) {
          strokeColor = `rgba(191, 235, 217, ${(alpha * 0.82).toFixed(3)})`;
          fillColor = `rgba(191, 235, 217, ${(alpha * 0.55).toFixed(3)})`;
        } else if (s.isAccent) {
          strokeColor = `rgba(199, 204, 255, ${(alpha * 0.86).toFixed(3)})`;
          fillColor = `rgba(199, 204, 255, ${(alpha * 0.58).toFixed(3)})`;
        } else {
          strokeColor = `rgba(246, 244, 238, ${alpha.toFixed(3)})`;
          fillColor = `rgba(246, 244, 238, ${(alpha * 0.62).toFixed(3)})`;
        }

        ctx.save();
        ctx.translate(x, y);
        if (s.type !== 6) {
          ctx.rotate(rot);
        }
        drawMicroFossil(ctx, s.type, drawR, strokeColor, fillColor);
        ctx.restore();
      }
    }

    buildSpecimens();
    draw(0);

    if (reducedMotion) {
      const onResize = () => {
        buildSpecimens();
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

    const onResize = () => buildSpecimens();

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
