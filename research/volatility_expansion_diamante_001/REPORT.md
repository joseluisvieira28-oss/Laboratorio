# VOLATILITY-EXPANSION-DIAMANTE-001 — veredito de 7 de dezembro de 2026

**INCONCLUSIVO global.** Cinco hipóteses foram pontuadas com dados históricos reais. Três ficaram bloqueadas na qualificação da fonte. Zero operações reais e zero pagamentos. Nenhuma hipótese satisfez os critérios de GO.

## Linhagem e execução

Protocolo congelado no commit [80d24a3](https://github.com/joseluisvieira28-oss/Laboratorio/commit/80d24a34038e6a1c5ba92eb328eb498acead52df) antes da pontuação incremental. Herança direta do [run FirstBasket 4R](https://github.com/joseluisvieira28-oss/Laboratorio/actions/runs/38294457980), checkout 5ed4860a4582151588e4228f1d61d50e16ef26c8. O artefacto original contém os resultados, preços e funding. O histórico completo do ledger tinha 459/462 entradas aceites e +32,59/+15,95 USDT em BASE/STRESS. O estudo atual compara triagem incremental nessas entradas. [Matriz Parent BTC #211](https://github.com/joseluisvieira28-oss/Laboratorio/pull/211) consultada como histórico metodológico. [LIQMAP #401](https://github.com/joseluisvieira28-oss/Laboratorio/pull/401), [LIQMAP #403](https://github.com/joseluisvieira28-oss/Laboratorio/pull/403) e [AGGRESSOR-FLOW #413](https://github.com/joseluisvieira28-oss/Laboratorio/pull/413) estudaram outros alvos, universos ou feeds. Nenhum foi repetido ou contado como resultado novo. News Shock Lab teve peso probatório zero.

Verificados 188 ZIPs de mercado originais e 61 de BTC contra os checksums publicados. Cada série tem 44.568 horas incluindo warmup. A triagem usa candles terminados mais de uma hora antes da entrada. O instante de disponibilidade é modelado a partir do fecho e da margem contratada, sem recibos históricos de entrega. O arquivo fornece volume taker buy, que mede compras agressoras em agregado horário. [Esquema Binance USD-M](https://github.com/binance/binance-public-data#klines-1).

Treino 2021–2022 (228/231), validação 2023 (64/64), avaliação 2024–2025 (132/132; 27/26 alvos 4R). Em cada arm, 35 entradas ficaram fora dos blocos elegíveis devido a fronteiras, embargo ou fecho forçado. Zero entradas sem candles de features. O baseline teve AP 26,51%/26,35% e atribuição −3,84/−5,31 R. Aceitar tudo produziu −0,22/−6,19 R no subconjunto de avaliação. R normaliza cada resultado pelo risco inicialmente planeado no ledger.

## Números de avaliação e decisões

| Hipótese | Δ AP BASE / STRESS em pp | Δ R por oportunidade BASE / STRESS | R selecionado BASE / STRESS | R sem top 3 BASE / STRESS | Veredito |
|---|---:|---:|---:|---:|---|
| V01 Compressão | −6,09 / −6,43 | +0,099 / +0,054 | +9,24 / +1,86 | −2,88 / −10,23 | INCONCLUSIVO |
| V02 Compressão e volume | −3,27 / −3,43 | +0,033 / +0,041 | +0,54 / +0,10 | −11,58 / −12,00 | INCONCLUSIVO |
| V03 Preço e compras agressoras | +1,25 / +1,78 | +0,062 / +0,084 | +4,30 / +5,74 | −7,83 / −6,37 | INCONCLUSIVO |
| V04 Acumulação de OI | — | — | — | — | INCONCLUSIVO · fonte |
| V05 Exaustão de liquidações | — | — | — | — | INCONCLUSIVO · fonte |
| V06 Sincronia BTC/SOL/BNB | −3,94 / −4,04 | +0,023 / +0,008 | −0,75 / −4,24 | −12,88 / −16,35 | INCONCLUSIVO |
| V07 Distância à liquidez | — | — | — | — | INCONCLUSIVO · fonte |
| V08 Combinação | −0,71 / −0,79 | +0,016 / +0,059 | −1,75 / +2,49 | −13,87 / −9,61 | INCONCLUSIVO |

Os dois intervalos ajustados cruzaram zero em todas as hipóteses pontuadas. Em V03, IC bootstrap de 99,6875% para Δ AP de −4,00 a +11,30 pp e para Δ R por oportunidade de −0,114 a +0,225. V03 reteve 79/77 entradas e ganhou +5,19/+10,13 R contra o baseline a cobertura igual. Na validação de 2023 acertou melhor o ranking (+2,54/+2,82 pp), com Δ R por oportunidade negativo (−0,107/−0,043). Em avaliação, os top 3 representam 18,10%/18,11% do PnL positivo de V03. Sua remoção torna negativo o PnL selecionado em todos os braços.

V01 teve o maior R BASE, mas perdeu −0,24 R perante o baseline a cobertura igual em STRESS. Acrescentar volume a V01 (V02) melhorou AP em 2,83/3,00 pp e reduziu Δ R por oportunidade em 0,066/0,013 R face à ablação. As interações de V08 ficaram −0,037/−0,008 R por oportunidade abaixo da versão aditiva. V06 manteve R absoluto negativo nos dois cenários.

Custos do ledger: 8 bps taker por lado, slippage adverso 2/5 bps por lado e funding histórico oficial. Os números são PnL atribuído a posições previamente simuladas a risco normalizado. Alterar admissões muda as posições concorrentes, o capital e a sequência de sinais elegíveis. Um replay integral da carteira filtrada, prova de fills e evidência histórica de custos MEXC permanecem pendentes. Não foi calculado PnL executável confirmado para a carteira filtrada.

## Fontes bloqueadas

Sondas públicas de 15/01/2024 para ETHUSDT, SOLUSDT e BNBUSDT:

- V04: os três arquivos `metrics` responderam HTTP 200. O ZIP ETH verificado (SHA-256 a411c8774d3173c5a12392983a8d989e4818ad55679bd38db92ff3738f95be23) tem `create_time` e `sum_open_interest`, sem timestamp original de disponibilização ou evidência de atraso máximo de entrega. O critério temporal do protocolo permanece por qualificar.
- V05: as três sondas `liquidationSnapshot` retornaram HTTP 404 naquela data. Os lotes Hyperliquid usados em LIQMAP/AGGRESSOR pertencem a outro feed e não qualificaram cobertura coincidente do universo e do relógio do CONVEX.
- V07: `bookDepth` e `bookTicker` responderam HTTP 200 para os três ativos. Em ETH, `bookDepth` verificado (SHA-256 87ddcb6237f2f9281983acb30986a7759d1839b5773743aaff022c9893ab125d) contém timestamp, faixa percentual, profundidade e nocional. O ticker verificado (SHA-256 c4a8496137bee33fc846ef5a0fa5c0d6880c337f17aac8f0b0e3a92f4da3e6c4) tem apenas o melhor bid/ask. As duas séries não permitem reconstruir o primeiro nível com profundidade acima do percentil definido. [Esquema de bandas](https://github.com/binance/binance-public-data/issues/447).

O Drive devolveu a pasta BTCUSDT com ZIPs 1m e os respectivos checksums, além de handoffs anteriores. Foram usados os ZIPs horários oficiais da Binance para V06. [Pasta BTCUSDT](https://drive.google.com/drive/folders/1cxK2H6r3U9zRj0v2ZuewECM1y64UnMmx).

## Reproduzir

Com Python 3.10+ a partir deste diretório, fornecer o ZIP original `firstbasket-4r-artifact.zip` do run FirstBasket (cópia local recuperada no projeto Crypto). A análise valida seu hash, cada ZIP utilizado e a cobertura dos timestamps. O manifesto de BTC e os URLs das fontes ficam em `results.json`.

```sh
python fetch_btc.py btc
python -B analyze.py /caminho/firstbasket-4r-artifact.zip btc > results.json
```

Duas execuções locais consecutivas produziram saídas byte a byte idênticas com a mesma serialização. O holdout prospectivo previsto começa em 1 de janeiro de 2027 UTC. Exige previsões carimbadas antes da entrada e um período de 12 meses. Nenhum holdout independente foi pontuado neste fecho.
