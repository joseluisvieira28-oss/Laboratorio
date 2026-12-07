# VOLATILITY-EXPANSION-DIAMANTE-002 — veredito económico de 7 de dezembro de 2026

**NO-GO económico histórico para A07/A08, a combinação e a política primária congeladas.** O replay da carteira perdeu 10,87 USDT em BASE e 16,32 USDT em STRESS, sobre 500 USDT. A03 ficou **INCONCLUSIVO**. A proxy de resposta reduzida à agressão obteve lucro nos dois cenários, mas os intervalos ajustados de vantagem sobre V03 incluem zero e a contribuição de ETH foi negativa.

## O que este trabalho acrescentou

A experiência anterior comparava triagem dos negócios já aceites. A nova versão recupera o [PR #420](https://github.com/joseluisvieira28-oss/Laboratorio/pull/420), o [freeze 80d24a3](https://github.com/joseluisvieira28-oss/Laboratorio/commit/80d24a34038e6a1c5ba92eb328eb498acead52df) e o [artefacto do FirstBasket](https://github.com/joseluisvieira28-oss/Laboratorio/actions/runs/38294457980). O novo [freeze 44b2325](https://github.com/joseluisvieira28-oss/Laboratorio/commit/44b2325f3fedf82ed94af3209ff21ef3ccef4ac2) foi registado antes de pontuar. O replay recalcula sinais antes bloqueados, admissões, capital, funding e saídas por política.

O [#276](https://github.com/joseluisvieira28-oss/Laboratorio/pull/276) validou a fonte aggTrades de BTC/ETH e não mediu esta economia. O [#413](https://github.com/joseluisvieira28-oss/Laboratorio/pull/413) recuperou 654 clusters BTC/ETH Hyperliquid, sem operações hipotéticas concluídas, e documentou o resultado negativo de sweep/reclaim + CVD + OI/funding do CSP-003. O alvo deste estudo é o TARGET da estratégia 4R existente. Os protocolos de absorção [#85](https://github.com/joseluisvieira28-oss/Laboratorio/pull/85), [#378](https://github.com/joseluisvieira28-oss/Laboratorio/pull/378) e [#384](https://github.com/joseluisvieira28-oss/Laboratorio/pull/384) têm outro mercado, fonte ou unidade de análise. As hipóteses de liquidação isolada dos [#401](https://github.com/joseluisvieira28-oss/Laboratorio/pull/401), [#402](https://github.com/joseluisvieira28-oss/Laboratorio/pull/402) e [#403](https://github.com/joseluisvieira28-oss/Laboratorio/pull/403) não foram reexecutadas. [Inventário histórico de CVD no Drive](https://docs.google.com/document/d/1EJ1ogGsKctHxPuwHnqhUgwkqBwtcMU8E-NRs9_u60lw/edit)

## Resultados

Cada par é BASE/STRESS. Δ AP é a variação da precisão média de prever o TARGET face a V03, em pontos percentuais. Os dois comparadores filtrados a cobertura igual selecionam exatamente 308 dos 616 candidatos brutos. O estado da carteira determina quantos chegam a ser executados. Essa comparação retrospectiva usa o ranking completo da avaliação. A coluna principal usa exclusivamente os limiares aprendidos no treino.

| Modelo | Δ AP vs V03 | PnL da política, USDT | PnL com cobertura igual, USDT | PnL sem top 3, USDT | Decisão histórica |
|---|---:|---:|---:|---:|---|
| Sem filtro | — | −6,73 / −18,54 | — | −21,71 / −33,25 | Referência |
| Baseline original | — | +4,17 / +3,54 | −1,37 / −0,70 | −10,97 / −11,53 | Referência |
| V03 | 0 / 0 | +15,03 / +10,25 | +0,55 / −3,98 | −0,39 / −4,97 | Referência |
| A01 · Agressão 5/15/30/60m | +1,23 / +0,88 | +0,48 / −5,04 | +0,49 / −7,57 | −14,60 / −19,91 | NO-GO |
| A02 · Divergência CVD/preço | −1,83 / −3,87 | −5,72 / −7,78 | +2,94 / −7,93 | −20,68 / −22,66 | NO-GO |
| A03 · Proxy de absorção | +4,75 / +4,26 | +20,27 / +19,51 | +22,82 / +14,33 | +4,65 / +3,94 | INCONCLUSIVO |
| A04 · Aceleração | −2,62 / −3,63 | +2,86 / +0,82 | +1,40 / −5,19 | −12,29 / −14,24 | NO-GO |
| A05 · OI e agressão | — | — | — | — | INCONCLUSIVO |
| A06 · Exaustão de liquidações | — | — | — | — | INCONCLUSIVO |
| A07 · Assinatura combinada | +5,62 / +3,58 | −10,87 / −16,32 | −7,39 / −11,69 | −25,83 / −31,07 | NO-GO |
| A08 · Replay da política primária A07 | — | −10,87 / −16,32 | −7,39 / −11,69 | −25,83 / −31,07 | NO-GO |

A03 teve 105/104 posições encerradas, acerto 24,76%/25,00%, PF 1,240/1,230 e drawdown MTM −4,01%/−4,03%. Risco de cauda, medido pela perda média dos 5% piores negócios, foi −1,46/−1,45 USDT. O PnL por ativo sob STRESS foi ETH −8,29, SOL +12,73 e BNB +15,06 USDT. SOL foi negativo no regime 24h de alta em BASE e STRESS. O IC ajustado de 99,6875% do ganho A03 sobre V03 em BASE foi **−14,34 a +19,66 pp** de AP e **−25,32 a +39,00 USDT** de PnL do replay. Com exatamente a mesma regra aprendida em BASE, usando a execução de STRESS, A03 obteve +18,19 USDT e +2,66 sem os três maiores ganhos. A vantagem é compatível com zero pelos intervalos e a absorção por ordens passivas segue não verificada.

A07 teve 105/104 negócios, acerto 20,95%/20,19%, PF 0,884/0,825, drawdown −4,61%/−5,22% e média dos 5% piores −1,44/−1,44 USDT. O ganho de AP em BASE incluiu zero (−14,82 a +21,76 pp), assim como a diferença em PnL para V03 (−83,99 a +8,42 USDT). Tirar A03 reduziu AP de 33,38% para 27,47% em BASE, a maior redução das quatro ablações. A margem de cinco minutos reduziu AP a 23,11%/22,65% e deu +5,29/−13,79 USDT. Mantendo a regra BASE e mudando apenas custos e execução para STRESS, deu −11,70 USDT. A melhora de ranking a um minuto não se converteu em lucro para a carteira combinada.

O replay iniciou flat após o embargo de 60 dias, com 500 USDT, exposição 1x, risco nominal de 0,25% por entrada e 0,50% agregado. Usou 8 bps por lado, slippage de 2/5 bps, funding original, paragens e alvo 4R, execução horária com stop-first, posições simultâneas e capital não reutilizado antes da saída. Máximo de três posições (o orçamento pode dividir o risco entre elas). O A07 manteve capital livre mínimo de 426,50/422,26 USDT no instante de admissão. Os resultados integram as alterações de estado e de tamanho. Os fills continuam simulados e a latência histórica dos candles é modelada com uma margem de um minuto.

## Cobertura e bloqueios

- **Arquivo e relógio.** O replay sem filtro, antes do recorte, reproduziu todo o ledger original, incluindo linhas, custos e resultados de 459/462 trades e +32,59/+15,95 USDT. O modelo usou 228/231 trades de treino, 64/64 de validação e 132/132 de avaliação, com 27/26 alvos 4R. Baseline original e V03 reproduziram a AP de #420. Reconstruídos 1.785 candidatos entre 2021 e 2025, 616 avaliáveis no replay e 100% de cobertura das janelas. As duas janelas SOL ausentes em ZIPs mensais foram recuperadas de ZIPs diários oficiais, com checksum e sem mudança de modelo. [Binance Public Data](https://github.com/binance/binance-public-data).
- **Validação microestrutural.** 57.389 agregados de trades, em uma hora fixa por cada um dos três contratos. A soma cotada e a soma taker buy concordaram com os candles 1m com maior erro relativo de 2,42e−15. Este teste valida a agregação nessas janelas. Alterar as barras vedadas não mudou as features e remover um minuto obrigatório bloqueou o cálculo. Os hashes e esquemas dos probes constam de `robustness.json`.
- **A05.** `metrics` oficial tem `create_time` e `sum_open_interest`, sem prova de quando essa medição estaria utilizável na decisão. O fornecedor alternativo Tardis documenta timestamps locais e amostras gratuitas do primeiro dia de cada mês. Mesmo com disponibilidade perfeita, esse calendário cobriria no máximo 8/616 candidatos antes de exigir o par de leituras com 24h de diferença. [Cobertura Binance Futures e amostras Tardis](https://docs.tardis.dev/historical-data-details/binance-futures).
- **A06.** Os três arquivos oficiais `liquidationSnapshot` de 15/01/2024 retornaram HTTP 404. A alternativa Tardis gratuita tem a mesma limitação de calendário. Os estudos Hyperliquid têm outra fonte de liquidação e outra amostra. A prova de cobertura Binance USD-M antes das entradas permanece em falta. [Histórico de disponibilidade no repositório da Binance](https://github.com/binance/binance-public-data/issues/420).
- **A03.** O bookTicker traz melhor bid/ask e o bookDepth traz profundidade em bandas percentuais. Ambos foram verificados para os três ativos na data de teste. Esses esquemas não reconstituem o livro por preço. O filtro testado mede agressão comparada com resposta de preço, sem observar diretamente execução contra reposição de liquidez passiva. [Formato de bookDepth](https://github.com/binance/binance-public-data/issues/447).

## Reprodução e custódia

Na raiz do diretório desta investigação, Python 3.10+ e uma cópia de `firstbasket-4r-artifact.zip` do [run original](https://github.com/joseluisvieira28-oss/Laboratorio/actions/runs/38294457980/artifacts/11767976069). O arquivo ZIP local do projeto Crypto foi verificado contra o SHA-256 congelado. A busca pública precisa de rede e só consulta dados anteriores a 2026. Os códigos Parent e FirstBasket são recuperados do checkout fixado e verificados pelos hashes originais. O modelo-base e V03 são importados do diretório irmão já presente na branch do #420.

```sh
python -B fetch.py public
python -B analyze.py /caminho/firstbasket-4r-artifact.zip public ../volatility_expansion_diamante_001/analyze.py .
python -B robustness.py /caminho/firstbasket-4r-artifact.zip public ../volatility_expansion_diamante_001/analyze.py .
```

Duas execuções finais geraram arquivos byte a byte idênticos.

| Arquivo | SHA-256 |
|---|---|
| results.json | 77e4071c9e295a3d3cfe1208833385b6513d089f188f404833438559a5b09119 |
| manifest.json | 8f6d497ac90a21dacd388f4b32add048174f94d77e01a25d720832faeb81d000 |
| A07_ledgers.json | 87e30bef3f2497cb4bac8a8bd2b9e9a2ca85a96b51ef604a9fbf9dde29aa7b14 |

2024–2025 é avaliação histórica já exposta à família CONVEX. O holdout prospetivo de 1 de janeiro de 2027 UTC ficou integralmente reservado. Zero trades reais, pagamentos, alterações de produção ou merges.
