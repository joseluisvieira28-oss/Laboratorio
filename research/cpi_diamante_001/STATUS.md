# CPI-DIAMANTE-001 — Estado verificado antes do anúncio

## Gate de captura

Gate das 13:30 CET ultrapassado antes da intervenção. Primeiras mensagens às 14:10:49,873 CET. O primeiro segmento analisado de novo contém 41.907 mensagens de mercado de 14:10:49,873 a 14:11:09,301 CET. A soma conta envelopes, incluindo streams paralelos que podem retratar o mesmo trade.

| Fonte | Mensagens |
|---|---:|
| Binance spot | 11.833 |
| Binance perp, livro | 24.682 |
| Binance perp, agressão agregada e mark/funding | 1.006 |
| Hyperliquid | 95 |
| Bybit spot | 1.690 |
| Bybit perp | 2.601 |

Binance BTC/ETH, spot e perp: trades ou agregados, best bid/ask, L2 parcial de 20 níveis, spread e volume deriváveis. Bybit: trades, L2 de 50 níveis e tickers. Hyperliquid: trades, L2 e contexto de perp. Sem eventos de liquidação no primeiro segmento verificado. O endpoint Binance REST para OI falhou duas vezes por ativo nesse segmento. Os contextos Hyperliquid e tickers Bybit podem fornecer OI e funding indicativo, sujeito a inspeção dos campos e cobertura. Agressão usa o sentido do taker. CVD não-liquidation continua por verificar. O relógio do runner mais transporte deu p95 de 146 ms e 77 ms para trades spot Binance BTC e ETH no segmento. Ainda sem base para lead-lag.

- Captura em execução com fim programado para 17:00 CET: https://github.com/joseluisvieira28-oss/Laboratorio/actions/runs/48553367000
- Primeiro checkpoint persistido, 1.519.746 bytes: https://github.com/joseluisvieira28-oss/Laboratorio/actions/runs/48553367000/artifacts/16408588085
- Contagens reprocessadas a partir do gzip com SHA-256 verificado: https://github.com/joseluisvieira28-oss/Laboratorio/actions/runs/48554004265/artifacts/16410425351

## FOMC de 9 de dezembro

A Fed elevou o intervalo em 25 pb para 4,00–4,25%, por unanimidade. Dot plot, medianas de fim de ano: 4,1% em 2026, 4,6% em 2027, 4,1% em 2028 e 3,6% em 2029. Declaração de abertura da conferência disponível na Fed.

- https://www.federalreserve.gov/newsevents/pressreleases/monetary20261209a.htm?v=2
- https://www.federalreserve.gov/monetarypolicy/fomcprojtabl20261209.htm
- https://www.federalreserve.gov/mediacenter/files/FOMCpresconf20261209.pdf

Retornos sobre a baseline das 19:55 CET, medidos desde o anúncio às 20:00 CET. Último trade em ou antes do corte para a Binance e última vela de um minuto totalmente fechada para a Hyperliquid.

| Mercado | T+1 | T+5 | T+15 | T+30 | T+60 | T+120 |
|---|---:|---:|---:|---:|---:|---:|
| Binance spot BTC | -0,740% | -1,291% | -2,494% | -2,730% | -1,974% | -1,509% |
| Binance spot ETH | -0,857% | -1,173% | -2,206% | -2,598% | -1,288% | -0,617% |
| Binance perp BTC | -0,714% | -1,269% | -2,476% | -2,710% | -1,959% | -1,509% |
| Binance perp ETH | -0,862% | -1,163% | -2,204% | -2,581% | -1,291% | -0,611% |
| Hyperliquid perp BTC | -0,696% | -1,291% | -2,472% | -2,737% | -1,959% | -1,507% |
| Hyperliquid perp ETH | -0,761% | -1,144% | -2,169% | -2,560% | -1,263% | -0,595% |

H01 ocorreu nas seis séries e H02 em nenhuma. São observações de um único evento correlacionado. Sem teste de H03, H04 ou execução no FOMC devido a falta de dados de liquidações classificadas e livros executáveis verificados. A Binance Data Vision forneceu 43 linhas OI/metrics por perp e 8 séries de trades ou agregados. Ficheiros Binance confrontados com os checksums oficiais. Saltos no ID bruto perp: 253 BTC e 77 ETH, sem duplicados adjacentes. Os agregados e as séries spot não tiveram saltos adjacentes. HTTP 451 no REST Binance USD-M para klines, OI e funding. Hyperliquid forneceu 210 velas e 4 registos de funding por ativo.

- Arquivo FOMC de 84.577.261 bytes: https://github.com/joseluisvieira28-oss/Laboratorio/actions/runs/48553625445/artifacts/16409131943

## CPI de novembro

BLS marcado para 14:30 CET. Consenso Reuters congelado: geral mensal −0,1%, geral anual +3,7%, core mensal +0,2%, core anual +2,9%. Indicação Bloomberg por fonte secundária de −0,1% mensal geral. Ainda sem verificação das três restantes rubricas Bloomberg. BLS e projeções em FREEZE.md.

Veredito até ao fecho da janela: INCONCLUSIVO. A análise automática aguarda o arquivo final. A simulação spot testará 100, 500 e 1.000 USDT se houver sinal positivo a T+5, livros executáveis e observações válidas. Resultados líquidos e cobertura macro sujeitos a verificação.

- Análise automática: https://github.com/joseluisvieira28-oss/Laboratorio/actions/runs/48554004265
- PR draft: https://github.com/joseluisvieira28-oss/Laboratorio/pull/422

## Adenda pré-anúncio

- Reuters, 10/12/2026 05:06:31 UTC, corroborada pela republicação datada das 00:09 EST em MarketScreener. A versão textual verificada antes do anúncio fixa as quatro rubricas. O download direto do runner devolveu 401 e Investing devolveu 403. https://ca.marketscreener.com/news/lower-gasoline-prices-likely-provided-some-relief-from-us-inflation-in-november-ce7850dbdf88f724
- SMBC e o artigo secundário sobre Bloomberg deram HTTP 200 no runner, antes das 13:30 UTC. A metadata original do artigo secundário indica publicação 06:36:53 UTC e atualização 06:39:38 UTC. A pesquisa expõe uma hora de publicação diferente. Ambas antecedem o anúncio e ficam registadas no manifesto. A indicação Bloomberg permanece secundária.
- [Recibos originais, datas de receção e hashes](https://github.com/joseluisvieira28-oss/Laboratorio/actions/runs/48555349894/artifacts/16409991993).
- FOMC: [5.040 observações de profundidade cumulativa por perp e verificação de fontes alternativas](https://github.com/joseluisvieira28-oss/Laboratorio/actions/runs/48554835578/artifacts/16408814778). O caminho diário do Hydromancer e os caminhos Binance testados para liquidações e funding devolveram HTTP 404. Book depth por bandas é informação descritiva.
- [Segunda captura independente em torno do anúncio](https://github.com/joseluisvieira28-oss/Laboratorio/actions/runs/48554981712). [Fecho automático no PR](https://github.com/joseluisvieira28-oss/Laboratorio/actions/runs/48554636184). 
- Reusei do News Shock V0.2 os checksums Binance e a normalização temporal. O V0.3 continua fechado. A captura CPI recolhe consenso contemporâneo e valores BLS da primeira publicação de acordo com a lógica de proveniência do V0.3. O PR #413 separa liquidações market e backstop em fills históricos. Essa classificação depende da fonte e não foi presumida para os feeds públicos correntes.

## FOMC — OI e fluxo verificados

Entre a baseline e T+60, o OI dos perpétuos Binance caiu **0,832% em BTC** e **0,820% em ETH**. Em T+5, as variações foram −0,007% e +0,008%, respetivamente. O OI só é publicado a cada cinco minutos nesta fonte. Para T+1 a observação mais recente é a das 20:00 CET. No primeiro minuto, o saldo das compras menos vendas agressoras em perp foi −800,225 BTC e −14.423,432 ETH. A pressão vendedora é observável, mas a atribuição a liquidações exige labels de execução que faltam neste arquivo. Funding Hyperliquid observado em quatro eventos horários para cada ativo. O detalhe de volume, OI e funding está no artefacto.
https://github.com/joseluisvieira28-oss/Laboratorio/actions/runs/48555726569/artifacts/16409572824

Mercados tradicionais e expectativas de taxas

A UOB confirma os fechos da sessão de 9 de dezembro: DXY 104,583 (−0,15%), Nasdaq Composite 24.063,38 (+0,16%) e Treasury 2Y 4,792% (−3,9 pb). São fechos de sessão; a série intradiária continua a ser verificada no workflow macro.
https://www.uobgroup.com/assets/web-resources/research/pdf/MO_261210.pdf

Reuters, publicado às 05:19:56 UTC de 10 de dezembro, reportou previsões de altas em janeiro e março de UBS e Barclays. O BBVA, em nota pós-Fed de 9 de dezembro, manteve o cenário de pico de 4,25–4,50% em janeiro. São previsões de instituições, com data anterior ao CPI.
https://www.reuters.com/markets/us/barclays-sees-fed-hiking-rates-through-march-2027-after-hawkish-policy-meeting-2026-12-10/
https://www.bbvaresearch.com/wp-content/uploads/2026/12/US_Post-Meeting_Fed_Watch_December_26_ENG.pdf

## CPI publicado às 14:30 CET

Valores oficiais verificados no comunicado **USDL-26-1764** e no Quadro A do BLS. Comparação com as quatro medianas Reuters congeladas antes do anúncio.

| Rubrica | Oficial | Consenso | Surpresa |
|---|---:|---:|---:|
| CPI mensal, ajustado sazonalmente | −0,1% | −0,1% | 0,0 p.p. |
| CPI anual, sem ajuste sazonal | +3,7% | +3,7% | 0,0 p.p. |
| Core mensal, ajustado sazonalmente | +0,2% | +0,2% | 0,0 p.p. |
| Core anual, sem ajuste sazonal | +2,9% | +2,9% | 0,0 p.p. |

A energia caiu 4,6% no mês e a gasolina caiu 8,6%. A componente habitação subiu 0,4% e a alimentação 0,5%. Os quatro dados agregados deram surpresa zero à precisão publicada. Esta observação não identifica o efeito causal da informação mais granular.
https://www.bls.gov/news.release/cpi.nr0.htm

## CPI — primeira reação verificada

A segunda gravação atravessou o anúncio e terminou às 14:36:20 CET. Foram verificadas **4.216.289 mensagens de mercado**, entre 14:19:34 e 14:36:20 CET. Contagem de mensagens, não de trades únicos. Comparação com o último mid do livro recebido até 14:25 CET.

| Mercado | T+1 | T+5 |
|---|---:|---:|
| BTC spot Binance | −0,707% | −0,921% |
| ETH spot Binance | −0,753% | −0,699% |
| BTC perp Binance | −0,727% | −0,922% |
| ETH perp Binance | −0,766% | −0,705% |

A regra spot de entrada a T+5 requeria retorno positivo. Ambos os mercados falharam esse gate nos dados independentes e os cenários de 100, 500 e 1.000 USDT ficaram sem entrada e sem PnL. Não foi aberta uma posição short. H01/H02 continuam dependentes do horizonte T+60. A gravação independente inclui 90 envelopes Binance forceOrder e 70 envelopes Bybit allLiquidation no total da janela. Um envelope pode ter mais de uma liquidação e a Binance amostra a sequência. Os pedidos Binance OI falharam 67 vezes em cada ativo. A fonte alternativa Hyperliquid entregou contexto e livro, mas não havia snapshot dentro da tolerância congelada nos pontos examinados. O livro Binance sustentou os quatro retornos acima.

- Resumo verificado: https://github.com/joseluisvieira28-oss/Laboratorio/actions/runs/48554981712/artifacts/16411440687
- Dados brutos: https://github.com/joseluisvieira28-oss/Laboratorio/actions/runs/48554981712/artifacts/16411345810

## CPI — liquidações, OI e funding na janela inicial

No período T+0 a T+5, a captura independente registou 56 liquidações long e 18 short na Binance, e 92 long e 80 short na Bybit. Nos cinco minutos anteriores foram observadas 8 long e 4 short na Binance, e 1 long na Bybit. Contagens por linhas separadas por venue, de acordo com o timestamp da bolsa. O feed Binance é amostrado. A Bybit agrupa eventos em cada mensagem e o lado refere-se à posição liquidada. Nenhum payload idêntico foi repetido neste recorte. Uma comparação de cinco minutos adjacentes é descritiva e não é suficiente para H03.

Em T+1, o OI observado caiu em BTC e ETH nas duas alternativas: Hyperliquid e Bybit. A T+5, o OI da Hyperliquid já ultrapassava a baseline nos dois ativos. Na Bybit, BTC continuava abaixo e ETH estava acima. A Hyperliquid publicou taxas de funding indicativas nos três cortes observados. O CVD com exclusão verificável de liquidações permanece indisponível.

https://github.com/joseluisvieira28-oss/Laboratorio/actions/runs/48558451631/artifacts/16410359450
