# CONTEXT — ruptura_ml

Glossário do domínio de análise preditiva de ruptura de estoque. Docs em PT-BR; o código usa os termos em inglês indicados entre parênteses.

## Demanda e ruptura

**Demanda (demand)**:
Quantidade que os clientes comprariam se houvesse estoque. Só é observável na simulação; nas vendas reais é censurada.
_Avoid_: vendas (venda é demanda *atendida*)

**Ruptura (stockout)**:
Dia em que a demanda da série excede o estoque físico — houve venda perdida, ainda que parcial (estoque 2, demanda 10 é ruptura). O label do modelo marca se existe ao menos um dia de ruptura dentro do horizonte de risco.
_Avoid_: falta, quebra, OOS por estoque-zero

**Venda perdida (lost sales)**:
Parcela da demanda do dia não atendida por falta de estoque físico (`demanda − vendido`). Não há backorder: venda perdida não é recuperada depois.

**Demanda censurada (censored demand)**:
Em dias de ruptura, a venda observada subestima a demanda real. A camada de previsão de demanda precisa tratar essa censura, não aprender dela.

**Causa de ruptura (stockout cause)**:
Uma das quatro categorias que o projeto decompõe: **falha de previsão de demanda**, **atraso de fornecedor**, **erro de inventário**, **pico sazonal de vendas**.

## Estoque e reposição

**Estoque físico (on-hand)**:
Quantidade realmente disponível para venda na loja. É contra ele que a ruptura acontece.

**Estoque contábil (system on-hand)**:
Quantidade que o sistema de gestão registra. Pode divergir do físico por erro de inventário; decisões de reposição enxergam apenas o contábil.

**Erro de inventário (inventory error / phantom inventory)**:
Divergência entre estoque contábil e físico. *Phantom inventory* é o caso em que o contábil é maior que o físico — o sistema "acha" que tem estoque, deixa de repor e causa ruptura silenciosa.

**Posição de estoque (inventory position)**:
Estoque contábil + quantidade em trânsito (ordens emitidas e ainda não recebidas). É sobre ela que a política de reposição decide.

**Lead time**:
Tempo entre a emissão da ordem de reposição e o recebimento na loja. Estocástico na simulação; o *atraso de fornecedor* é a cauda longa dessa distribuição.
_Avoid_: prazo de entrega

**Ponto de reposição (reorder point)**:
Nível de posição de estoque abaixo do qual uma nova ordem é emitida.

**Dias de cobertura (days of cover)**:
Posição de estoque dividida pela demanda diária prevista: quantos dias o estoque atual sustenta a demanda.

**Nível de serviço (service level)**:
Probabilidade de atravessar um ciclo de reposição sem ruptura.

**Fill rate**:
Fração da demanda efetivamente atendida (`vendido / demanda`). Complementar ao nível de serviço: mede *quanto* faltou, não *se* faltou.

## Previsão e alerta

**Série (series)**:
Unidade básica de previsão: a combinação **SKU × loja**. No dataset M5 são ~30.490 séries com vendas diárias; o subset de desenvolvimento (lojas CA) tem ~12,2k.

**Horizonte de risco (risk horizon)**:
Janela futura sobre a qual o risco de ruptura é avaliado: **7 dias corridos** a partir da data de referência.

**Score de risco (risk score)**:
Probabilidade estimada de a série sofrer ao menos uma ruptura dentro do horizonte de risco.

**Orçamento de alertas (alert budget)**:
Tamanho da lista diária de ação: **top-50 séries por loja**, ranqueadas por score de risco. A métrica operacional correspondente é o recall@50 por loja.

**Champion/Challenger**:
*Champion* é o modelo em produção; *challenger* é o candidato produzido pelo retraining semanal. Promoção de challenger a champion é sempre manual.
