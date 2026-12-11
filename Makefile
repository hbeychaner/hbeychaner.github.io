.PHONY: install lint format typecheck pytest test migrate cv sync-media build serve clean

install:
	uv sync

lint:
	uv run ruff check src tests
	uv run ruff format --check src tests

format:
	uv run ruff format src tests

typecheck:
	uv run pyright

pytest:
	uv run pytest -q -W error::pydantic.PydanticDeprecatedSince20

test: lint typecheck pytest

migrate:
	uv run sitebuilder migrate

cv:
	uv run sitebuilder build-cv

sync-media:
	uv run sitebuilder sync-media

build:
	uv run sitebuilder build

serve:
	python3 -m http.server 8000 --directory dist

clean:
	rm -rf dist/ .pytest_cache/ .ruff_cache/
