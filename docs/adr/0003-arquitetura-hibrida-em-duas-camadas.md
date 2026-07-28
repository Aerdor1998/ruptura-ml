# Arquitetura híbrida em duas camadas

Camada 1 prevê demanda por série (baselines seasonal-naive/Croston → LightGBM global); camada 2 consome as previsões + estado de estoque/reposição e classifica o risco de ruptura no horizonte de 7 dias, decomposto por causa. Rejeitamos o classificador end-to-end único porque ele mistura sinal de demanda com política de estoque num só modelo, dificulta a atribuição de causa e impede reutilizar a previsão de demanda isoladamente.

## Consequences

Erro da camada 1 propaga para a camada 2 — o backtest precisa medir a camada 2 tanto com previsões reais quanto com demanda oracle para separar as fontes de erro.
