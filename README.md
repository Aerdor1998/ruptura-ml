# ruptura-ml

[![CI](https://github.com/Aerdor1998/ruptura-ml/actions/workflows/ci.yml/badge.svg)](https://github.com/Aerdor1998/ruptura-ml/actions/workflows/ci.yml)

Análise preditiva de **ruptura de estoque (stockout)** sobre o dataset M5/Walmart. Uma simulação de inventário por cima da demanda real gera rupturas rotuladas por causa — **falha de previsão de demanda, atraso de fornecedor, erro de inventário, pico sazonal** — e um modelo híbrido em duas camadas (previsão de demanda + classificador de risco multi-causa) estima a probabilidade de ruptura nos próximos 7 dias para cada série SKU × loja.

> **EN** — Predictive stockout analysis on the M5/Walmart dataset. An inventory simulation layered on real demand generates cause-labeled stockouts (forecast error, supplier delay, inventory error, seasonal spike); a two-layer model (demand forecast + multi-cause risk classifier) scores the 7-day stockout risk for every SKU × store. Local-first stack: Python 3.12, DuckDB/Parquet, LightGBM, FastAPI, Streamlit, MLflow.

## Domínio e decisões

- Glossário do domínio: [CONTEXT.md](CONTEXT.md)
- Decisões de arquitetura (ADRs): [docs/adr/](docs/adr/)

## Desenvolvimento

```bash
uv sync      # cria o venv e instala as deps
make lint    # ruff format --check + ruff check
make test    # pytest
```

Dados e artefatos de modelo ficam **fora do git** (`data/`, `mlruns/`); o repo carrega apenas código e uma fixture pequena de testes.

## Status

**F1 — ingestão M5.** Escopos de dados: `sample` (CA_1 × FOODS_3, ~823 séries) · `CA` (~12,2k) · `full` (~30.490). Roadmap: simulação de inventário → camada 1 (demanda) → camada 2 (risco multi-causa) → serving (API + dashboard + relatório batch) → MLOps (MLflow, drift) → retraining semanal.
