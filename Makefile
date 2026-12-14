install:
	uv sync --locked
test:
	uv run --frozen ruff check src tests
	uv run --frozen ruff format --check src tests
	uv run --frozen pytest -q
report:
	uv run --frozen supplylens build
live:
	uv run --frozen supplylens live
