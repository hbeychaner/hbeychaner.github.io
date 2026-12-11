# Engineering Guidelines

## Code style

- Professional, strongly typed, object-oriented Python (3.13). Behavior lives in classes with clear single responsibilities; avoid loose module-level functions that pass dicts around.
- Use Pydantic v2 models for every structured value: parsed WXR records, post/page frontmatter, media catalog entries, audit reports, project entries, and configuration. Validate at the boundary and keep typed models inside.
- Avoid string-keyed dicts. Model fields as typed attributes, and use `StrEnum` for closed sets of values (post types, statuses, media resolution states, link outcomes, content kinds). Dicts are fine only when keyed by an enum or a typed identifier.
- Keep string literals to a minimum: constants, enum members, and Pydantic field aliases replace magic strings. Serialize at the edge with `model_dump(mode="json")`.
- Full type annotations on all signatures, including return types; no bare `Any` where a concrete type or `Protocol` exists.
- One-line comments only, and only for what the code cannot show.
- No lazy imports, and centralized configuration when constants are needed. If a constant is added or already exists in a Python file and it is read as part of another task, move it to a configuration class or object.
- Prefer dependency injection anywhere possible instead of procedural code that passes parameters through multiple levels of functional depth.
- Keep code, test, and modularized data files strictly `<= 500` lines by decomposing large modules into cohesive subpackages/sibling files with backward-compatible re-exports.
- Never commit work that still has Pyright, Pydantic, or Ruff issues. Always run `make test` and fix all issues before committing.
- Update `CHANGELOG.md`, `README.md`, and other committed documentation before every commit, then push to the remote after every commit.

## Configuration and dependency injection

- Application settings live in `src/sitebuilder/config/settings.py` (`pydantic-settings` sections, `get_config()`).
- Classes receive collaborators (parsers, catalogs, optimizers, renderers, config sections) through their constructors and never read config or construct external clients themselves.
- `src/sitebuilder/container.py` (`Container`) is the composition root for CLI entrypoints. Tests inject fakes directly or override the container.

## Site & Brand Rules

- **Branding**: Personal hub for **Brandon Eychaner** using the [HTML5 UP Dimension](https://html5up.net/dimension) template (CC BY 3.0 — preserve footer attribution), featuring the **Travel Acorn** blog archive, **CV**, and **Projects**.
- **Product naming**: Never surface the word `"polyglot"` anywhere in user-facing UI, copy, URLs, or metadata; the language-learning project's public name is **Ubi**.
- **GitHub Pages limits**: Keep the built static site (`dist/`) well under the 1 GB GitHub Pages limit by deduplicating media and optimizing images (WebP / bounded dimensions).

## Workflow

- Full check suite (single source of truth shared verbatim with `.github/workflows/ci.yml`): `make test` (runs Ruff lint & format check, Pyright on `src/` and `tests/`, and `pytest -q -W error::pydantic.PydanticDeprecatedSince20`).
- Do not commit `planning/`, `data/`, `dist/`, `logs/`, or one-off local scripts.
- Never force-push; ask before any other push that is not a plain push of committed work.
