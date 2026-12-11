# hbeychaner.github.io

Personal hub for **Harold Eychaner**, hosting the restored **Travel Acorn** blog archive, **CV**, and personal projects (**Ubi**, **CongressTracker**, **Czech Grocery Tracking**), built with the [HTML5 UP Dimension](https://html5up.net/dimension) template (CC BY 3.0) and a strongly typed Python 3.13 static site builder.

## Architecture

- **`src/sitebuilder/`**: Object-oriented Python 3.13 migration, media deduplication/optimization, link auditing, and static site generation pipeline using Pydantic v2 models, `pydantic-settings`, and constructor dependency injection.
- **`content/`** *(upcoming)*: Clean, human-editable Markdown posts/pages with YAML frontmatter and structured project metadata.
- **`templates/`** *(upcoming)*: HTML5 UP Dimension Jinja2 templates and assets.
- **`assets/`** *(upcoming)*: Deduplicated, web-optimized media (WebP).
- **`data/`** *(gitignored)*: Raw WordPress WXR XML and media library exports.
- **`dist/`** *(gitignored)*: Built static site deployed automatically to GitHub Pages via GitHub Actions.

## Development Setup

```bash
uv sync
make test
```

`make test` runs Ruff lint & format checks, Pyright strict type checking, and Pytest with Pydantic v2 deprecation warnings promoted to errors.

## Deployment

GitHub Actions automatically runs `make test` on every push and pull request (`.github/workflows/ci.yml`) and will deploy `dist/` to GitHub Pages (`.github/workflows/deploy.yml`) once the static site renderer is implemented.
