# M5 + simulação de inventário como fonte de labels

Não existe dataset público com rupturas rotuladas por causa. Decidimos usar o M5/Walmart como sinal de demanda real e simular a dinâmica de estoque por cima (política de reposição, lead times estocásticos, erros de inventário, picos promocionais) para gerar ground truth de ruptura **e** de causa dominante. Zeros de venda anômalos no M5 original servem como proxy-label para validação externa da simulação.

## Considered Options

- **Só proxy-labels (zeros de venda)** — rejeitado: ruidoso, sem estoque observável e sem rótulo de causa.
- **Dados 100% sintéticos** — rejeitado: perde o realismo de demanda (sazonalidade, intermitência, promoções) que o M5 dá de graça.

## Consequences

O modelo aprende a dinâmica *da simulação*; qualquer claim sobre dados reais precisa ser qualificado e validado contra o proxy-label. Os parâmetros da simulação (banda de incidência de ruptura, mix de causas) viram hiperparâmetros documentados do projeto.
