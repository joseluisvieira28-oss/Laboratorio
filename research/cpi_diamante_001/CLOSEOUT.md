# CPI-DIAMANTE-001 — Fecho automático

Veredito científico e económico: INCONCLUSIVO.
Um evento permite observar a reação e estimar cenários condicionais. A classificação H03/H04 requer dados adicionais e os gates congelados.

## Publicação e surpresa

| Rubrica | Consenso Reuters (%) | BLS extraído (%) | Surpresa (p.p.) |
|---|---:|---:|---:|
| headline_mom_pct | -0.1 | Indisponível | Indisponível |
| headline_yoy_pct | 3.7 | Indisponível | Indisponível |
| core_mom_pct | 0.2 | Indisponível | Indisponível |
| core_yoy_pct | 2.9 | Indisponível | Indisponível |

O coletor macro não confirmou acesso à publicação BLS.
https://www.bls.gov/news.release/archives/cpi_12102026.htm

## Captura e execução

Mensagens capturadas e recontadas com SHA-256: 39,673,496.

- hyperliquid:BTC. Horizontes sem preços válidos. H01=None, H02=None. Sem cenário spot executável calculado.
- binance_um_book:btcusdt. baseline 0.00 pb, T+1 -72.72 pb, T+5 -92.18 pb, T+15 -85.53 pb, T+30 -69.29 pb, T+60 -25.05 pb, T+120 -182.22 pb H01=False, H02=False. Sem cenário spot executável calculado.
- hyperliquid:ETH. Horizontes sem preços válidos. H01=None, H02=None. Sem cenário spot executável calculado.
- binance_um_book:ethusdt. baseline 0.00 pb, T+1 -76.64 pb, T+5 -70.45 pb, T+15 -50.62 pb, T+30 -52.31 pb, T+60 -36.41 pb, T+120 -145.30 pb H01=False, H02=False. Sem cenário spot executável calculado.
- binance_spot:btcusdt. baseline 0.00 pb, T+1 -70.69 pb, T+5 -92.11 pb, T+15 -86.06 pb, T+30 -68.66 pb, T+60 -25.84 pb, T+120 -182.79 pb H01=False, H02=False. Sem cenário spot executável calculado.
- binance_spot:ethusdt. baseline 0.00 pb, T+1 -75.26 pb, T+5 -69.95 pb, T+15 -49.79 pb, T+30 -52.02 pb, T+60 -35.99 pb, T+120 -144.36 pb H01=False, H02=False. Sem cenário spot executável calculado.

## Artefactos

- https://github.com/joseluisvieira28-oss/Laboratorio/actions/runs/48553367000
- https://github.com/joseluisvieira28-oss/Laboratorio/actions/runs/48554004265
- https://github.com/joseluisvieira28-oss/Laboratorio/actions/runs/48553625445
- STATUS.md contém os retornos FOMC verificados e os limites de cobertura.
- closeout_evidence.json contém os valores por mercado, contagens, OI FOMC e a referência original do BLS, quando disponível.
