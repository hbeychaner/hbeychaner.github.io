# hbeychaner.github.io

Personal hub for **Brandon Eychaner**, hosting the restored **Travel Acorn** blog archive (with an interactive world map), **CV**, and personal projects (**Ubi**, **CongressTracker**, **Czech Grocery Tracking**), built with the [HTML5 UP Dimension](https://html5up.net/dimension) template (CC BY 3.0) and a strongly typed Python 3.13 static site builder.

## Architecture

- **`src/sitebuilder/`**: Object-oriented Python 3.13 migration, media deduplication/optimization, geocoding, LaTeX CV compilation, and static site generation pipeline using Pydantic v2 models, `pydantic-settings`, and constructor dependency injection.
- **`cv/`**: Awesome-CV LaTeX source (`cv/resume.tex` & `cv/resume/*.tex`); compiled automatically to `/assets/cv.pdf` on every push via GitHub Actions (or locally via `make cv`). See [cv/README.md](cv/README.md) for the IDE workflow.
- **`content/`**: Clean, human-editable Markdown/HTML posts (`content/posts/`) and pages (`content/pages/`) with YAML frontmatter plus structured project metadata (`content/projects.yaml`).
- **`templates/`**: HTML5 UP Dimension Jinja2 templates (`index.html`, `blog_index.html`, `post.html`, `404.html`, `feed.xml`, `sitemap.xml`).
- **`assets/`**: HTML5 UP Dimension upstream assets (CC BY 3.0) and custom styles/JS (`assets/custom/`). Optimized blog media (`assets/media/`, gitignored) is synced to Cloudflare R2 (`make sync-media`) and served via `SiteIdentityConfig.media_base_url`.
- **`data/`** *(gitignored)*: Raw WordPress WXR XML, media library exports, and `media_audit_report.json`.
- **`dist/`** *(gitignored)*: Built static site deployed to GitHub Pages via GitHub Actions.

## Development Setup

```bash
uv sync
make test
make migrate      # Re-run WordPress WXR + media migration from data/raw/
make sync-media   # Upload optimized assets/media/ to Cloudflare R2 (requires .env)
make sync-photos  # Optimize data/photos/<album>/ -> WebP, update photography.yaml, upload to R2
make cv           # Compile cv/resume.tex to assets/custom/cv.pdf locally
make build        # Render dist/
make serve        # Preview locally at http://localhost:8000
```

`make test` runs Ruff lint & format checks, Pyright strict type checking, and Pytest with Pydantic v2 deprecation warnings promoted to errors.

## Deployment

GitHub Actions automatically runs `make test` on every push and pull request (`.github/workflows/ci.yml`) and will deploy `dist/` to GitHub Pages (`.github/workflows/deploy.yml`) once the static site renderer is implemented.
