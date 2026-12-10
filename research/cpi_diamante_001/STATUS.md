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
