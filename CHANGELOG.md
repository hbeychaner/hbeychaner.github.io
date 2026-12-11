# Changelog

All notable changes to this project will be documented in this file.

## [Unreleased]

### Added
- Domain enums and Pydantic v2 models (`src/sitebuilder/domain/`) for WXR exports, normalized content documents, media resolution, audit reports, and project catalogs.
- WordPress WXR 1.2 parser (`WxrParser`), shortcode/HTML cleaner (`ContentCleaner`), YAML-frontmatter content store (`ContentStore`), and unit tests (`tests/test_ingest.py`).
- Initial repository scaffold for `hbeychaner.github.io` with Python 3.13 (`uv`), `Makefile`, `AGENTS.md`, `README.md`, `.gitignore`, and GitHub Actions CI/Pages workflows.
- Centralized `pydantic-settings` configuration foundation (`src/sitebuilder/config/settings.py`) with unit tests (`tests/test_config.py`).
