# Changelog

All notable changes to this project will be documented in this file.

## [Unreleased]

### Added
- Google Takeout Blogger Atom feed parser (`BloggerParser`) with title-normalized deduplication and multi-directory `MediaCatalog` resolution for local Blogger/Google Photos albums (`Takeout/Blogger/Albums`).
- HTML5 UP Dimension templates (`templates/`), custom styles & client-side blog archive filter (`assets/custom/`), `SiteRenderer` & `ProjectLoader` (`src/sitebuilder/render/`), `sitebuilder build` CLI command, and renderer unit tests (`tests/test_render.py`).
- Migrated 133 Travel Acorn blog posts and 5 pages to `content/`, deduplicated/optimized media to WebP under `assets/media/`, and added `content/projects.yaml` (Ubi, CongressTracker, Czech Grocery Tracking, CV).
- Media deduplication catalog (`MediaCatalog`), Pillow WebP optimizer (`ImageOptimizer`), end-to-end WordPress `MigrationService`, DI `Container`, CLI (`sitebuilder migrate`), and unit tests (`tests/test_media.py`).
- Domain enums and Pydantic v2 models (`src/sitebuilder/domain/`) for WXR exports, normalized content documents, media resolution, audit reports, and project catalogs.
- WordPress WXR 1.2 parser (`WxrParser`), shortcode/HTML cleaner (`ContentCleaner`), YAML-frontmatter content store (`ContentStore`), and unit tests (`tests/test_ingest.py`).
- Initial repository scaffold for `hbeychaner.github.io` with Python 3.13 (`uv`), `Makefile`, `AGENTS.md`, `README.md`, `.gitignore`, and GitHub Actions CI/Pages workflows.
- Centralized `pydantic-settings` configuration foundation (`src/sitebuilder/config/settings.py`) with unit tests (`tests/test_config.py`).
