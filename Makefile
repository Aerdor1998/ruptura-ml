.PHONY: lint format test download data simulate train backtest serve

SCOPE ?= sample

lint:
	uv run ruff format --check .
	uv run ruff check .

format:
	uv run ruff format .
	uv run ruff check --fix .

test:
	uv run pytest -q

download: data/raw/m5/sales_train_evaluation.csv

data/raw/m5/sales_train_evaluation.csv:
	uvx kaggle competitions download -c m5-forecasting-accuracy -p data/raw/m5
	cd data/raw/m5 && unzip -o m5-forecasting-accuracy.zip

data: download
	uv run python -m ruptura.ingest --scope $(SCOPE)

# Placeholders: each target is implemented in its own phase (F2+)
simulate train backtest serve:
	@echo "make $@: not implemented yet (arrives in its plan phase)" && exit 1
