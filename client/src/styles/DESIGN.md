# GeoKnow Design System — Layered Grotesk & Paper Architecture

GeoKnow adopts a clean, modern grotesk design language built with plain React + CSS custom properties (no external CSS frameworks or runtime animation libraries). All existing routes, API integrations, Three.js scenes, bilingual copy, and v33 test contracts remain intact.

## Core Tokens (`variables.css`)

- **Surfaces**: `--bg-cream (#FDFCF9)`, `--bg-sand (#F5F4F1)`, `--bg-ink (#111111)`, `--bg-graphite (#1D1D1D)`, dark feature cards `#2A2929 → #3A3A3A` with dot-grid overlay.
- **Accent**: `--primary (#5065F6)` for primary CTAs and the full-width proof section (`--primary-tint: rgba(255,255,255,0.12)`).
- **Micro-Accents (small tags only)**: green `#3FCF8E`, lavender `#C7CCFF`, mint `#BFEBD9`, coral `#E46374`.
- **Typography**: `Geist` (`300–900`, display headings `400–500` thin & tight `-0.025em` to `-0.03em`, marquee `900`) + `Geist Mono` (`11–13px` UPPERCASE, `0.08–0.12em` tracking).
- **Geometry**: `max-width: 1200px`, buttons `4px` radius (`36–40px` height), tags `4px`, cards `14px`, overlapping sheet top corners `48px`. Depth comes from `1px` hairlines and tonal shifts; large soft shadows are reserved for dark elevated cards.

## Page Composition & Interactions

- **Floating Translucent Navbar (`Navbar.js`)**: Inset dark glass bar (`12px` radius, `backdrop-blur`), mega-menus with title + description rows and coral `NEW` badges, `Ctrl/Cmd+K` search, TR/EN & theme toggles, mobile drawer.
- **Overlapping 48px Paper Stack (`Home.js`)**:
  1. Dark Ink Hero (`#111111`) + `<HeroParticleCanvas />` + drifting chips + coral announcement badge + staggered two-tone headline + monochrome standards strip.
  2. Cream Why Us (`#FDFCF9`) + zero-gap 3-column bordered card grid with fading layered window mockups.
  3. Sand Sticky Scroll (`#F5F4F1`) + scroll-synced sticky accordion + stacking dark dot-grid feature cards with live UI demos and background card depth blur.
  4. Full-Width Blue Proof (`#5065F6`) + bento grid (2 hanging-punctuation quotes, 3 `<AnimatedCounter />` stats, 1 archive photo) + certification badges + infinite 900-weight marquee (slows on hover) + mono stats ticker.
  5. Dark Ink Product/API (`#111111`) + mono segmented tabs + copyable `$ curl` snippet + isometric architecture SVG.
  6. Cream Content Carousel (`#FDFCF9`) + gradient visual cards with black mono date badges + bordered progress indicator & square arrows.
  7. Sand Closing CTA (`#F5F4F1`) flowing into the `48px` rounded Graphite 5-column Footer (`#1D1D1D`) with `[data-testid="release-version"]`.
- **Accessibility**: WCAG AA contrast across light/dark/blue surfaces, visible `:focus-visible` states, and full `prefers-reduced-motion: reduce` support.
