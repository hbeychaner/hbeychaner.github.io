# Changelog

All notable changes to this project will be documented in this file.

## [Unreleased]

### Changed
- Pointed site `base_url` (`sitemap.xml`, `robots.txt`) and CV `\homepage` to custom domain `https://travel-acorn.com`.

### Removed
- Deleted leftover link-only deal stub post `content/posts/2015-01-12-cheap-rt-kc-to-vegas.md` (leaving 130 full travel posts).

### Fixed
- Fixed typo (`istart` -> `isstart`) in `cv/awesome-cv.cls` `\makecvheader` boolean checks that caused Tectonic builds to fail when `\mobile` is omitted.

### Removed
- Deleted leftover link-only deal stub post `content/posts/2015-01-12-cheap-rt-kc-to-vegas.md` (leaving 130 full travel posts).

### Fixed
- Fixed long post titles overflowing `.glass-panel` by overriding Dimension's `width: max-content` on `.major` headings with `max-width: 100%` and proper wrapping across all 130 posts.
- Deduplicated hero images on post pages (`show_hero_image` suppressed whenever `featured_image` already appears in `body_html`, fixing 125/130 posts) and switched `.post-hero` from `object-fit: cover` to `object-fit: contain` so non-duplicated cover images are never cropped.
- Added `[hidden] { display: none !important; }` in `assets/custom/css/site.css` so explicit `display: flex` / `display: grid` rules on `.post-card`, `.card-grid`, `.region-browser`, and `.year-browser` no longer override JavaScript filter visibility.
- Fixed `/photography/` auto-scrolling to the bottom on page load by scrolling thumbnail strips horizontally inside their container only on user interaction.
- Simplified `/blog/` filtering with compact Continent › Country and Year pill chips, a Country dropdown, a clean flat results grid, and smooth scroll-to-results when clicking any map pin or chip.
- Added `Leaflet.markercluster` to the `/blog/` world map so overlapping city pins (e.g., NYC over Philadelphia, Reykjavik over Akureyri) aggregate into accurate total post-count badges at world zoom and expand cleanly on click.
- Cleared `dist/` children in-place during `SiteRenderer.build()` so a running local preview server keeps the same directory inode instead of returning 403 after rebuilds, and raised CSS specificity on `button.photo-trigger` / `button.carousel-btn` / `button.lightbox-close` over Dimension's `main.css` button styles.

### Changed
- Upgraded `/blog/` Continent and Year expanders to display horizontal scroll-snap post-card carousels (with inline Country filter chips inside each Continent and `‹`/`›` controls).
- Reordered `/photography/` albums to **Nature › People › Cities › Animals › Space** in `content/photography.yaml`.
- Converted `/photography/` to inline full-stage carousels per album (one large centered frame with looping `‹`/`›` arrows, keyboard `←`/`→` navigation, and a clickable thumbnail strip below), removing the modal overlay.
- Upgraded `/photography/` to a wide portfolio layout with one horizontal scroll-snap filmstrip slider per album, accessible Previous/Next controls, jump-to-album pills, and an album-scoped full-screen `<dialog>` lightbox.
- Offloaded all 1,967 optimized blog photos and videos (286 MB) to Cloudflare R2 (`https://pub-ad06c6769dff40ff8b0d37dc80778260.r2.dev`), added `R2MediaSyncer` (`make sync-media`), rewrote `SiteRenderer` media URLs via `media_base_url`, and untracked `assets/media/` from Git (`dist/` is now 6.0 MB).
- Tagged `uwc-2012` (Bloomington, Indiana), `life-is-good` (Kuramai, Iwate, Japan), and `salvation-and-returning-heim` (Akureyri, Iceland), deleted `6737` and `rebirth` (131/131 posts now mapped with no General category).
- Stripped legacy inline `style`/`color`/`bgcolor`/`face` attributes from 109 migrated posts and `ContentCleaner`, ensuring all blog post text inherits HTML5 UP Dimension's native typography.
- Organized `/blog/` into collapsible native `<details>` expanders with a toggle between **Continent › Country** and **By Year** (plus Expand/Collapse all and auto-expansion on search or map pin selection).
- Replaced Dimension modal popups with dedicated full pages (`/projects/`, `/cv/`, `/about/`) while preserving the Dimension landing hub on `/`.
- Switched Leaflet world map tiles from CartoDB to API-key-free OpenStreetMap tiles with CSS dark-mode styling.

### Added
- Populated `/music/` (`content/music.yaml`, `templates/music.html`) with 6 embedded recordings from `@travelacorn` (`Bach Cello Suite No. 1 — Allemande`, `Momentary Glow`, `Wake Me Up When September Ends`, `Autoheart — Agoraphobia`, `Give a Little Love`, `Let It Go — Travel / Multilanguage`) with direct YouTube Music links.
- Synced 5 photography portfolio albums (**Animals**, **Cities**, **Nature**, **People**, **Space** — 80 portfolio-grade WebP photos) to Cloudflare R2 and populated `content/photography.yaml`.
- Dedicated `/music/` page (`content/music.yaml`, `templates/music.html`) linked to YouTube Music (`@travelacorn`) and `/photography/` portfolio (`content/photography.yaml`, `templates/photography.html`, native `<dialog>` lightbox in `photo-lightbox.js`, and `make sync-photos` automated WebP + R2 ingestion pipeline).
- Pure Markdown rendering in `SiteRenderer` for new blog posts and `.pages.yml` for browser-based editing via Pages CMS.
- Reorganized top-level navigation by theme (`Travel`, `Photography`, `Music`, `Software`, `CV`, `About`).
- LaTeX CV module (`cv/` using Awesome-CV, `src/sitebuilder/cv/compiler.py`, `make cv` / `sitebuilder build-cv`, `cv/README.md`, `tests/test_cv.py`) and automatic XeLaTeX compilation in `.github/workflows/deploy.yml` so pushing updates to `cv/resume/*.tex` automatically refreshes the downloadable `/assets/cv.pdf`.
- Interactive dark-themed Leaflet world map (`blog-map.js` + `LocationResolver` + `/blog/map-data.json`) pinning Travel Acorn posts by destination with click-to-filter integration.
- Updated CV page (`content/pages/cv.md` + high-contrast Dimension styling + latest `/assets/cv.pdf`) from the November 2026 CV PDF.
- `robots.txt` policy (`templates/robots.txt`) and `noai, noimageai` meta tags blocking AI/scraper bots and protecting `/assets/cv.pdf`.
- LinkedIn link (`linkedin.com/in/haroldeychaner`) on the About page; updated public branding to **Brandon Eychaner** and removed RSS feed links.
- Google Takeout Blogger Atom feed parser (`BloggerParser`) with title-normalized deduplication and multi-directory `MediaCatalog` resolution for local Blogger/Google Photos albums (`Takeout/Blogger/Albums`).
- HTML5 UP Dimension templates (`templates/`), custom styles & client-side blog archive filter (`assets/custom/`), `SiteRenderer` & `ProjectLoader` (`src/sitebuilder/render/`), `sitebuilder build` CLI command, and renderer unit tests (`tests/test_render.py`).
- Migrated 133 Travel Acorn blog posts and 5 pages to `content/`, deduplicated/optimized media to WebP under `assets/media/`, and added `content/projects.yaml` (Ubi, CongressTracker, Czech Grocery Tracking, CV).
- Media deduplication catalog (`MediaCatalog`), Pillow WebP optimizer (`ImageOptimizer`), end-to-end WordPress `MigrationService`, DI `Container`, CLI (`sitebuilder migrate`), and unit tests (`tests/test_media.py`).
- Domain enums and Pydantic v2 models (`src/sitebuilder/domain/`) for WXR exports, normalized content documents, media resolution, audit reports, and project catalogs.
- WordPress WXR 1.2 parser (`WxrParser`), shortcode/HTML cleaner (`ContentCleaner`), YAML-frontmatter content store (`ContentStore`), and unit tests (`tests/test_ingest.py`).
- Initial repository scaffold for `hbeychaner.github.io` with Python 3.13 (`uv`), `Makefile`, `AGENTS.md`, `README.md`, `.gitignore`, and GitHub Actions CI/Pages workflows.
- Centralized `pydantic-settings` configuration foundation (`src/sitebuilder/config/settings.py`) with unit tests (`tests/test_config.py`).
