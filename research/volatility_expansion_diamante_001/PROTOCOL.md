# VOLATILITY-EXPANSION-DIAMANTE-001 — protocolo congelado v1

## Pergunta e universo

Entre entradas existentes do CONVEX FirstBasket 4R (ETH, SOL e BNB, Binance USD-M), medir se informação anterior à entrada melhora a previsão de capturar 4R e o valor líquido de uma triagem. Universo primário: entradas efetivamente aceites no ledger original de risco 0,25%, separadamente em BASE e STRESS. Não reconstruir a política de entradas nem tratar oportunidades bloqueadas por capital como trades. BTC é fonte de contexto de V06. O contraste é preditivo e temporal, sem inferência de causalidade estrutural.

Primeira etapa: diagnóstico novo sobre arquivos históricos já expostos ao programa. Treino 2021–2022, validação descritiva 2023, avaliação histórica congelada 2024–2025. Exigir que entrada e saída pertençam ao mesmo bloco e aplicar embargo de 60 dias a contar do início de validação e avaliação. Excluir fechamentos FORCED_END. Holdout confirmatório independente: primeira janela contínua de 12 meses começando no primeiro mês UTC completo posterior ao commit do freeze, com registro imutável das previsões anteriores à entrada e resultados lacrados até o encerramento. Sem crédito confirmatório para 2021–2025 nem para dados protegidos usados em outro estudo.

## Informação e hipóteses

Na entrada horária T, último candle permitido abre em T−2h e termina antes de T−1h. Usar exatamente 48 candles consecutivos, sem imputação. O atraso de uma hora é uma margem modelada para publicação de candles, não medição de latência recebida. Usar timestamps de abertura/fecho nos ZIPs oficiais verificados. Métricas OI, liquidações e livro exigem timestamps de evento e evidência auditável do limite de disponibilidade do feed antes de T. Cada comparação usa o mesmo conjunto elegível para agregado e baseline. Retornos de fonte ausente ou excedendo a margem são indisponíveis.

- V01: log da razão da amplitude relativa média (high−low)/close dos últimos 6 candles contra os 24 anteriores, de sinal invertido.
- V02: V01 e interação com log da razão do volume do último candle contra a média dos 24 anteriores. Ablação V01.
- V03: fração taker buy de volume-base (campo oficial) menos 0,5, e sua interação com o retorno de 1h. Controlar o retorno no baseline.
- V04: variação log em 24h das unidades de OI (não nocional em USD), com as-of anterior a T.
- V05: queda do nocional de liquidações vendedoras nas últimas 6h contra as 6h anteriores e sua interação com o nocional vendedor das 6h anteriores. Exigir cobertura do feed. Zero é observação apenas com cobertura.
- V06: mínimo do retorno log 1h dos três futuros BTCUSDT, SOLUSDT e BNBUSDT, com as três barras completas e o mesmo limite temporal. Controlar expansão local.
- V07: log da razão da distância percentual à primeira zona acima e abaixo (primeiro nível com profundidade de ordem ≥ percentil 95 dos níveis do mesmo lado, dentro de 1% do mid em snapshot anterior). Exigir livro temporal verificável dos dois lados, sem usar preços futuros.
- V08: V01 + volume anômalo + pressão taker + expansão local, com interação tripla compressão × pressão × retorno 1h e termo de compressão × volume. Ablação aditiva sem interações.

## Comparação e veredito

Alvo binário: TARGET no ledger original, antes de qualquer recebimento de desfecho. Baseline logístico ridge (0,1 no gradiente, intercepto livre), controlando retornos 1h e 24h, log da amplitude relativa média 24h e indicadores SOL/BNB, com escala ajustada só no treino, 600 passos de gradiente com taxa 0,05. Adições por hipótese e ablações acima. Métrica primária Δ average precision tie-aware e diferença em R líquido por oportunidade do filtro contra baseline. Limiar de cada modelo é o 50º percentil do escore no treino. Reportar cobertura e comparação descritiva a cobertura igual. Performance econômica é atribuição dos negócios originais a risco fixo (PnL líquido/risco inicial), sem reciclar margem liberada nem inferir preenchimentos alternativos. Reportar filtro e aceitar todas, BASE e STRESS, net sem top1/top3 e concentração. Custos herdados: 8 bps taker cada lado, 2/5 bps slippage por lado, funding oficial; execução é proxy horária, sem prova de fills ou tarifas da MEXC.

Incerteza: bootstrap pareado de 2000 reamostragens de blocos calendário de 90 dias ancorados no início do bloco de avaliação, sincronizados entre símbolos, seed 431. Ajuste Bonferroni pré-fixado para 8 hipóteses e 2 métricas primárias, intervalos bilaterais de 99,6875%. BASE primário, STRESS e ablações como travas, sem seleção de universo, de feature nem de cutoff pós-resultado. Diagnóstico com menos de 100 entradas e 20 alvos no bloco de avaliação é baixa potência. GO requer holdout independente com mínimos, limites inferiores positivos para os dois deltas, deltas econômicos positivos sob STRESS e sem top3, e confirmação por replay integral com sizing/estado/custos executáveis. NO-GO exige holdout bem coberto com limite superior não positivo para pelo menos uma métrica primária. Todo o resto é INCONCLUSIVO, com números históricos explicitamente marcados. Veredito global GO se algum braço cumpre GO, NO-GO se todos cumprem NO-GO, INCONCLUSIVO nos demais casos.

Zero ordens e pagamentos. News Shock Lab é contexto sem peso probatório.
