# Stack 100% local: Parquet particionado + DuckDB, sem serviços gerenciados

Todo o projeto roda na máquina local (WSL2): dados em Parquet particionado consultados via DuckDB, MLflow com backend local, serving via Docker Compose. Rejeitamos Postgres/warehouse gerenciado e cloud por custo e atrito sem ganho no escopo (dataset ~58M linhas cabe em Parquet+DuckDB com folga; o objetivo é portfólio reproduzível com `git clone` + `make`).

## Consequences

Paralelismo e memória ficam limitados pela máquina — o desenvolvimento usa o subset CA (~12,2k séries) e só as validações finais rodam o dataset completo. Dados e artefatos de modelo ficam fora do git; o repo público carrega apenas código + fixture pequena.
