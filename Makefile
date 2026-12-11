.PHONY: install lint format typecheck pytest test clean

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

clean:
	rm -rf dist/ .pytest_cache/ .ruff_cache/
