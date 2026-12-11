# GeoKnow Monograph & Observatory Design System

GeoKnow uses an architectural, editorial museum-and-observatory design system built in plain React + CSS custom properties (no external CSS frameworks or runtime animation libraries).

## Architectural Structure

- **Two-Tier Masthead (`Navbar.js` + `navbar.css`)**:
  - Tier 1 obsidian utility strip (`#08121b`) carrying the ESOGÜ archive tag, dismissible STONE notice, search (`Ctrl K`), language (`TR/EN`), theme toggle, and tabular monospace clock.
  - Tier 2 architectural bar featuring logo + `GEOKNOW | MİKROPALEONTOLOJİ` wordmark, centered navigation links, directory drawer (`Dizin`), and a persistent primary `Tanı Başlat ↗` CTA.
- **Full-Bleed Editorial Home (`Home.js` + `home.css`)**:
  1. Full-bleed dark geological cover with slide telemetry dossier (`75` genera, `708` rules, `21` characters) and integrated chapter rail.
  2. Seamless 5-column Swiss hairline index strip (`01`–`05`).
  3. Asymmetric monograph workbench: vertical ruled audience accordion ledger + framed `PLATE A` studio showcase and 4-column metric bar.
  4. Full-bleed obsidian Specimen Atlas (`PL. I`–`PL. VI`) presenting benthic genera inside circular petrographic microscope eyepiece apertures.
  5. Asymmetric magazine field dispatch (`1 + 3` mosaic + vertical bronze editorial column).
  6. Three Swiss-ruled journal columns (`I.`, `II.`, `III.`).
  7. Full-bleed closing band flowing into the monumental dark institutional footer.
- **Laboratory Instrument Diagnosis Console (`Fossils.js` + `fossils.css`)**:
  - Compact dark masthead header + two console instrument cards (`ARAÇ 01 · DİKOTOMİK ANAHTAR`, `ARAÇ 02 · KANIT AĞIRLIKLI MATRİS`), 4-column taxonomic scope ledger, alphabetical key badges (`A`, `B`, `C`) on decision-tree answers, and distinct visual styling for `NOT_OBSERVABLE` and `UNCERTAIN`.
- **Monumental Dark Subpage Mastheads (`enterprise.css` + `news.css`) & Colophon Footer (`footer.css`)**:
  - Unified deep marine slate (`#09141f`) masthead banners across `/tani`, `/jeoloji`, `/vlm`, `/hakkinda`, `/iletisim`, `/haberler`, and `/arama`.

## Typography & Tokens (`variables.css`)

- **Display & italic genus names (`--font-display`)**: `Newsreader` (serif fallback `Georgia`).
- **UI & prose (`--font-base`)**: `IBM Plex Sans` + bundled local `Poppins` WOFF2 (`fonts.css`).
- **Scientific metadata & tabular figures (`--font-mono`)**: `IBM Plex Mono` / `Cascadia Code`.
- **Palette**: Warm archival limestone `#f8f7f3`, specimen white `#ffffff`, deep Oxford maritime blue `#173f5f`, stratigraphic bronze `#8c5e34` / `#cba26c`, and pelagic dark slate `#0a1118`.
