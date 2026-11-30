# AGGRESSOR-FLOW-DIAMANTE-007 — protocolo pré-registado V0.1

Data do freeze: 2026-11-30 UTC  
Estado: **FROZEN / NOT RUN — SOURCE_BLOCKED**  
Âmbito: investigação histórica, read-only, sem ordens ou execução real.

## Pergunta e hipótese principal

Testar se, depois de uma onda objetiva de liquidações vendedoras, a desaceleração do fluxo forçado combinada com compras agressoras que **abrem longs** antecipa recuperação líquida executável. A hipótese é distinta dos estudos de liquidações isoladas: a variável central é a composição do fluxo comprador entre `Open Long` e `Close Short`, condicionada à exaustão do fluxo vendedor.

## Fontes e unidade

- Fonte primária congelada: `Hydromancer/hyperliquid-reservoir`, licença CC BY 4.0 segundo o cartão Hugging Face consultado em 2026-11-30.
- Ativos: BTC e ETH perpétuos Hyperliquid; spot BTC/ETH apenas para divergência cross-market, se o schema e a cobertura forem compatíveis.
- Período elegível: 2025-07-28 a 2026-11-17 para fills/liquidações; L2 apenas a partir de 2025-12-15. Não misturar períodos com/sem L2 como se tivessem igual capacidade de execução.
- Filtrar a duplicação dos fills pelo indicador `crossed` conforme o cartão da fonte. Preservar `market` versus `backstop`; backstop não conta como agressão executada no livro.
- Chaves de deduplicação: venue, coin, tx_hash, trade_id, order_id, timestamp e lado, com regras de auditoria explícitas. Liquidations com várias peças da mesma posição/tx serão agregadas por conta/mercado/episódio; não contar cada fill como um evento independente.
- BTC e ETH no mesmo choque de mercado serão agrupados num único cluster de episódio para inferência e bootstrap.

## Sinais congelados

1. **Episódio forçado:** soma de liquidações `market` de posições long (venda forçada) numa janela móvel de 10 minutos excede o percentil 95 dos 30 dias anteriores do mesmo ativo; mínimo de 3 contas liquidadas. Backstop fica em série separada e não integra a pressão direta no livro.
2. **Exaustão:** nos 5 minutos seguintes, a taxa de notional de venda forçada cai pelo menos 50% face aos 5 minutos anteriores. O sinal só pode ser calculado no fim dessa janela.
3. **Divergência CVD:** durante esses 5 minutos, preço não recuperou mais de 0.25% desde o mínimo passado já observado e CVD não-liquidation deixa de fazer novos mínimos e sobe em pelo menos 2 de 3 barras consecutivas de 1m.
4. **Procura genuína primária:** notional de `Open Long` comprador executado em 2 barras 1m consecutivas é positivo e supera `Close Short` comprador no mesmo intervalo; os fills de liquidação e backstop são excluídos. `Long > Short` é separado e nunca recodificado como abertura pura.
5. **Absorção passiva:** diagnóstico secundário apenas nas datas com L2; medir queda do impacto do notional vendedor por unidade de notional (mid-price move / agressão) e reposição de bids entre snapshots. Não inferir uma ordem passiva individual nem presença de spoofing a partir de snapshots de 1 minuto.
6. **Recuperação de liquidez:** spread e profundidade top-5 regressam ao intervalo interquartil de referência dos 30 dias anteriores; medir persistência por pelo menos 3 snapshots consecutivos. É variável explicativa/execução, não sinal isolado.
7. **Fair value:** VWAP e preço pré-episódio calculados só com dados anteriores ao momento de decisão. Nunca usar extremos futuros para escolher entrada.

## Entradas, saídas, custos e benchmarks

- Timestamp da decisão: conclusão da janela de exaustão e confirmação de fluxo comprador. Entrada no primeiro snapshot L2 posterior disponível, com 1 minuto de atraso mínimo; sem L2 contemporâneo, a observação pode contribuir para retorno descritivo, mas não para alegação de execução verificável.
- Horizonte primário: 15 minutos. Secundários, sem seleção pós-hoc: 1, 5, 30, 60, 120 e 240 minutos. A latência de 1–60 segundos não é alegável com snapshots de livro de 1 minuto; classificar `UNRESOLVABLE_AT_SOURCE_RESOLUTION`.
- Saída por lado executável do snapshot, quando disponível. Aplicar taxas maker/taker publicadas e verificadas à data; reportar separadamente cenários de custo total 10, 19, 30 e 50 bps round-trip. Incluir spread observado e haircut de slippage calibrado apenas com profundidade realmente visível. Sem fill histórico, nomear resultados `quote-proxy`, nunca fills reais.
- Referências: CASH; buy-the-dip no mesmo conjunto de episódios e atraso; reversão simples; momentum 5m; CVD isolado; liquidações isoladas; OI isolado; profundidade isolada; VWAP; combinado. Entradas/saídas e custos idênticos por benchmark.
- Tamanhos: 100, 250, 500 e 1.000 CHF em equivalentes USDC, conversão fixada à data. Reportar participação face à profundidade visível e tamanho mínimo do mercado. Sem conversão ou livro suficiente, tamanho = não executável.

## Amostra, separação e estatística

- Gate de suficiência: pelo menos 500 episódios de mercado independentes, depois de agrupar BTC/ETH simultâneos e colapsar eventos sobrepostos num cooldown de 4 horas. Se não atingir 500, resultado `INSUFFICIENT_EVIDENCE`, sem reduzir o limiar.
- Partição cronológica fixa: Discovery 50%, validação 25%, holdout final 25%; fronteiras por tempo e cluster, jamais por linha. Purging de 240 minutos e embargo de 240 minutos nas fronteiras.
- Walk-forward expanding window dentro de Discovery/validação. O holdout fica fechado até congelar a especificação final e os artefactos.
- Inferência por bootstrap agrupado por cluster de evento, 10.000 réplicas, IC 95%. Corrigir a família de testes por Holm. Placebo: timestamps deslocados 24h no mesmo ativo e regime de volatilidade; negativo: liquidações de shorts/compra forçada não podem explicar a compra genuína pós-venda.
- Relatar todos os horizontes, custos, ativos, meses e regimes. Reportar também resultado sem os cinco melhores clusters e concentração do PnL. Sem promoção por uma única célula vencedora.

## Gate de promoção e rótulos

`SHADOW_CANDIDATE` exige retorno líquido positivo no holdout, limite inferior IC95% corrigido acima de zero, superioridade pareada sobre todos os benchmarks principais, estabilidade mensal/regime, sobrevive ao custo 30bps e latência mínima de 1 minuto, sem dependência excessiva dos cinco melhores episódios e com capacidade demonstrada para os quatro tamanhos.

Usar exclusivamente: `ECONOMIC_NO_GO`, `INSUFFICIENT_EVIDENCE`, `SOURCE_BLOCKED`, `SHADOW_CANDIDATE`. Sem 500 episódios válidos ou sem preço executável para o sinal principal: `INSUFFICIENT_EVIDENCE`; impossibilidade de obter/validar bytes íntegros da fonte no acesso autorizado: `SOURCE_BLOCKED`.

## Limites de segurança

Só dados públicos/read-only. Sem custo de transferência, AWS requester-pays, credenciais de trading, contas, wallets, subscrições, ordens, bots, alavancagem ou alterações a laboratórios ativos. Nenhuma promoção histórica autoriza capital real.
