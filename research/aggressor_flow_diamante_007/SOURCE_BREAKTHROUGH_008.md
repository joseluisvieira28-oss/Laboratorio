# AGGRESSOR-FLOW-DIAMANTE-008 — SOURCE BREAKTHROUGH / ECONOMIC EXECUTION
Data: 30-11-2026
Repositório: joseluisvieira28-oss/Laboratorio, PR draft #413
Veredito final desta fase: INSUFFICIENT_EVIDENCE

## Decisão económica

O bloqueio de acesso à fonte foi ultrapassado por HTTPS no runner público gratuito do GitHub Actions. A medição económica completa não foi executada. Não há operações hipotéticas com entrada/saída executáveis, retornos após custos, profit factor, drawdown, intervalos de confiança, nem comparação de benchmarks. Portanto, isto não é ECONOMIC_NO_GO nem evidência de edge.

- Hipóteses de trading economicamente testadas nesta execução: 0.
- Clusters de liquidação de mercado identificados: 654.
- Operações avaliadas, vencedoras após custos ou perdedoras: 0; não há trades/PnL calculáveis.
- Retorno líquido, drawdown, Sharpe e risco de cauda: não calculados.
- Janela macro 14:30: não testada.
- Melhor mecanismo sobrevivente: nenhum determinado. Open Long vs Close Short permanece hipótese não testada.
- DIAMANTE-007 congelado, custos, benchmarks, horizontes, holdout, partições, latência e gate de promoção não foram alterados.
- Nenhum resultado permite promoção a SHADOW_CANDIDATE ou decisão de investir.

## Fonte e integridade verificadas

Fonte primária: https://huggingface.co/datasets/Hydromancer/hyperliquid-reservoir, licença declarada CC BY 4.0, revisão imutável consultada: 6b40203b4363771c26d4b1ecfda7dca92263e3d4.

- Dataset Viewer: HTTP 200; /is-valid, /size e /parquet válidos; 3.887 ficheiros Parquet, sem pendentes ou falhas; total declarado 243.757.474.223 bytes.
- Liquidações: 17 ficheiros mensais, 319.984.459 bytes. Os 17 downloads completos tiveram tamanho e SHA-256 coincidentes com o inventário LFS da revisão fixada. Nenhum AWS/S3 requester-pays.
- Partições de liquidação market, sell, posição long: 606 eventos BTC e 488 ETH após o cooldown por ativo; o agrupamento BTC/ETH e eventos num só cluster de mercado produziu 654 clusters entre 2025-12-15 e 2026-11-17. O limiar congelado de 500 clusters foi satisfeito apenas para o censo de episódios forçados. Não significa 654 sinais Open Long, 654 trades ou 654 resultados independentes por ativo.
- Inventário total: fills_perp 199.050.450.328 bytes em 2.216 shards Viewer; orderbooks_perps 21.117.934.998 bytes em 338 ficheiros diários; candles_1m 1.999.038.684 bytes. Não foi descarregado nenhum dataset completo.
- No ficheiro original diário de fills Hyperliquid de 2025-12-15 (323.855.097 bytes), o endpoint Range devolveu 206; o esquema expõe crossed, coin, side, direction, timestamp, price, size e flags de liquidação. Um ensaio por Range leu 34.089.537 bytes para uma de cinco row groups que intersectava 20 minutos. A row group abrangia aproximadamente 1h49 e continha 1.048.576 linhas antes do filtro BTC/ETH/tempo. Isto prova acesso remoto parcial e resolução limitada da projeção, não reconstrução completa de sinais ou execução.
- O endpoint Dataset Viewer /filter devolveu HTTP 422 para a consulta tentativa. O acesso ao ficheiro original por Range funcionou.
- A documentação da fonte afirma que cada trade aparece duas vezes, uma por conta, e que crossed=true conta cada trade uma vez; as liquidações market são execuções no livro e backstop representa assunção da posição. A fonte contém direction, incluindo Open Long e Close Short, mas essa distinção não foi aplicada em censo económico nesta execução.

## Método e limites do resultado

O censo só processou liquidações market de vendas de posições long, com janela móvel de 10 minutos acima do q95 dos 30 dias anteriores, mínimo de três contas, cooldown de quatro horas e agrupamento dos eventos BTC/ETH simultâneos. O censo não leu fills de estratégia, snapshots de livro, candles de outcome, funding, comissões ou preços de saída e não calculou PnL.

Os 654 clusters superam o mínimo congelado de contagem de episódios, mas o gate económico exige ainda sinais qualificados, entrada no primeiro snapshot L2 posterior com atraso mínimo, saídas executáveis, benchmarks equivalentes, custos e validação OOS. Nada disso foi medido. Para concluir, ainda é necessário processar seletivamente as row groups de fills/L2 dos intervalos relevantes, comprovar o número de sinais que sobrevive aos filtros de exaustão, CVD e Open Long, e executar o protocolo completo sem reabrir ou ajustar o holdout.

## Resultados anteriores preservados

REACTIVE-SHOCK #350, LIQMAP-004 #402, Liquidation Exhaustion #332/#333, source-reliability #335–#339, os 112 anúncios CPI/NFP do News Shock V0.2 e o estudo exploratório DIAMANTE-006 mantêm os veredictos e limitações documentados no PR #413 e no Drive. Este trabalho não reabriu nem alterou essas hipóteses.

## Reproduzibilidade

- PR draft #413, branch research/aggressor-flow-diamante-007-source-blocked-2026-11-30.
- Censo: https://github.com/joseluisvieira28-oss/Laboratorio/actions/runs/46531242757
- Probe de Range e row group: https://github.com/joseluisvieira28-oss/Laboratorio/actions/runs/46533677959
- Probe inicial de API, hash, DuckDB e projeção: https://github.com/joseluisvieira28-oss/Laboratorio/actions/runs/46529822347
- Código reproduzível: research/aggressor_flow_diamante_007/episode_census.py e research/aggressor_flow_diamante_007/selective_fill_probe.py.
- Limites mantidos: zero trading, zero pagamentos/subscrições, zero credenciais, sem S3 requester-pays, sem alterações a laboratórios ativos e sem merge para main.
