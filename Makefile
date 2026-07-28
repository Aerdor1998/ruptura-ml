.PHONY: lint format test data simulate train backtest serve

lint:
	uv run ruff format --check .
	uv run ruff check .

format:
	uv run ruff format .
	uv run ruff check --fix .

test:
	uv run pytest -q

# Placeholders: each target is implemented in its own phase (F1+)
data simulate train backtest serve:
	@echo "make $@: not implemented yet (arrives in its plan phase)" && exit 1
