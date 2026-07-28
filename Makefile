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

# Fonte oficial exige aceite das regras da competição; fallback: espelho público
# byte-idêntico (tamanhos conferidos contra a listagem oficial da competição).
data/raw/m5/sales_train_evaluation.csv:
	uvx kaggle competitions download -c m5-forecasting-accuracy -p data/raw/m5 \
		|| uvx kaggle datasets download aryayadav0513/m5-forecasting-accuracy -p data/raw/m5
	cd data/raw/m5 && unzip -o m5-forecasting-accuracy.zip
	if [ -d data/raw/m5/m5-forecasting-accuracy ]; then \
		mv data/raw/m5/m5-forecasting-accuracy/*.csv data/raw/m5/ && rmdir data/raw/m5/m5-forecasting-accuracy; fi

data: download
	uv run python -m ruptura.ingest --scope $(SCOPE)

# Placeholders: each target is implemented in its own phase (F2+)
simulate train backtest serve:
	@echo "make $@: not implemented yet (arrives in its plan phase)" && exit 1
