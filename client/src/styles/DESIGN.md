# GeoKnow Institutional & Academic Design System

GeoKnow uses a serious, editorial, museum-grade design language inspired by academic and natural history digital archives (ETH Zurich, Smithsonian NMNH, British Geological Survey). No external CSS frameworks or runtime animation libraries are added; legacy `ms-*` class names and CSS variables are retained for compatibility across all pages and tests.

## Typography

- **Display / Editorial Headings (`--font-display`)**: `Newsreader`, with system serif fallbacks (`Iowan Old Style`, `Palatino Linotype`, `Georgia`, serif). Used for page titles, section headings, metric numerals, and italicized taxonomic genus names.
- **Interface & Body (`--font-base`)**: `IBM Plex Sans`, backed by bundled local `Poppins` WOFF2 weights (`400/500/600/700`, SIL OFL in `assets/fonts/OFL.txt`) and system sans-serif fallbacks.
- **Scientific Metadata & Codes (`--font-mono`)**: `IBM Plex Mono` / `Cascadia Code` / `Consolas` with tabular numerals for character identifiers (`CHR_01`), AphiaIDs, release tags (`GeoKnow v33`), step indices, and live timestamps.

## Color Palette

- **Light theme (Archival Limestone & Oxford Marine)**:
  - Canvas `#f8f7f3`, elevated specimen surfaces `#ffffff`, parchment `#f3f1ea`, travertine section bands `#ece9df`.
  - Primary ink `#12202d`, muted scholarly slate `#4a5968`, hairline borders `#e2ded4` / `#cfc9bc`.
  - Primary accent: Deep Academic Maritime / Oxford Blue (`#173f5f`, hover `#0f2d45`, soft `#e9f0f5`).
  - Secondary accent: Stratigraphic Bronze (`--geo-bronze: #8c5e34`, soft `#f5eee4`) reserved for eyebrow rules, card hover trim, step indices, and archival dividers.
  - Deep marine obsidian (`--ms-navy: #0e1c28`) for the institutional announcement bar, dark spotlight bands, and CTA panel.
- **Dark theme (Pelagic Observatory Slate)**:
  - Canvas `#0a1118`, cards `#101a24`, subtle bands `#121e2a`, alabaster text `#edf1f5`, muted slate `#98a9ba`.
  - Oceanic steel primary `#276791` (accent text `#7cc0e8`) paired with pale stratigraphic ochre `#cba26c`.

## Surfaces, Transitions & Motion

- **Atmospheric Hero Surfaces**: Home and subpage heroes layer a soft mineral radial wash over a faint `36–40px` cartographic hairline grid with subtle gradient seams.
- **Sticky Glassmorphic Header**: Transitions smoothly on scroll to a frosted alabaster/slate surface (`backdrop-filter: blur(14px)`) beneath an obsidian institutional announcement ribbon.
- **Editorial Motion**: Headlines render immediately with a calm `480ms` editorial fade (no distracting typewriter cursor). Home hero slides advance on a relaxed `7000ms` cadence with subtle image drift (`scale 1.0 → 1.045`), pausing on hover, focus, or reduced motion.
- **Interactive Cards**: `1px` architectural borders, `2px` top bronze-to-navy accent bar expanding on hover, `-2px/-3px` lift, layered slate shadows, and `scale(1.035)` media zoom.
- **Accessibility**: `prefers-reduced-motion: reduce` disables non-essential motion, hero drift, and card transforms. All focus states retain high-contrast `:focus-visible` outlines.

## Tokens and File Layout

- `fonts.css`: bundled local `Poppins` WOFF2 declarations.
- `variables.css`: light & dark institutional color tokens, typography scale, architectural radii (`3px / 4px / 6px`), layered slate shadows, and easing curves.
- `global.css`: core layout, grids, buttons, badges, cards, forms, and tabs.
- `enterprise.css`: institutional editorial refinements, atmospheric hero layers, eyebrow rules, and dark-band gradients.
- `components/` & `pages/`: scoped styles per component and route.

## Verification

- From `client/`: `node scripts/check-syntax.cjs` and `npm run build`.
- From root: `npm --prefix api test` (94/94) and `python -m unittest discover -s eval -p test_revision.py` (7/7).
