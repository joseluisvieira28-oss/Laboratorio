# CPI-DIAMANTE-001 — Protocolo e consenso pré-anúncio

Evento de 10/12/2026, 13:30 UTC. Baseline: última observação verificável até 13:25 UTC inclusive. Janelas T+1, +5, +15, +30, +60, +120, medidas desde o anúncio. Captura termina às 16:00 UTC. FOMC de 09/12: 19:00 UTC, baseline até 18:55 UTC, janela de recuperação 18:00–21:30 UTC.

## Consenso disponível antes do anúncio

Referência primária para a surpresa: Reuters, US CPI geral mensal −0,1%, anual +3,7%, core mensal +0,2%, anual +2,9%. Preservar o comparador SMBC divulgado a 4 de dezembro (medianas de mercado 0,0%, +3,8%, +0,2%, +2,9%). Bloomberg mensal geral −0,1% segundo republicação BORSA 02:16 EST, atualização 02:19 EST. Os outros valores Bloomberg ficam em falta até prova datada anterior ao anúncio. Se o BLS omitir uma rubrica, a surpresa nessa rubrica fica em falta.

- BLS: https://www.bls.gov/schedule/2026/12_sched_list.htm
- Reuters: https://www.reuters.com/business/lower-gasoline-prices-likely-provided-some-relief-us-inflation-november-2026-12-10/
- SMBC: https://www.smbcgroup.com/americas/getmedia/4c98246b-9e55-4711-9c39-88b6c08d10db/US%20Rates%20Weekly%2020261204.pdf
- BORSA: https://app.borsa321.com/news/2026/12/10/bloomberg-hotter-cpi-could-put-january-fed-hike-in-focus
- Fed: https://www.federalreserve.gov/newsevents/pressreleases/monetary20261209a.htm?v=2
- SEP e conferência: https://www.federalreserve.gov/monetarypolicy/fomcpresconf20261209.htm

Fed a 09/12: alta de 25 pontos base para 4,00–4,25% segundo o comunicado. A mediana de mercado documentada pela SMBC a 04/12 era 4,25% para o limite superior, com cenário publicado de mais 25 pb em janeiro e março. Esse cenário antecede o CPI e não é uma série de probabilidades.

## Critérios congelados pelo operador

- H01 — Sinais dos retornos a 5 e 60 minutos iguais, com magnitude maior aos 60 minutos.
- H02 — Sinais dos retornos a 5 e 60 minutos opostos.
- H03 — Liquidações elevadas face à baseline comparável, queda do OI e direção coerente.
- H04 — Fluxo agressor não-liquidation persistente após o choque e redução das liquidações.
- H03 e H04 ficam sem classificação se faltar o protocolo FOMC para os limiares ou as fontes não identificarem a cobertura necessária.
- Lead-lag exige evidência de sincronização, resolução e latência comparável.
- Só simular a 100, 500 e 1.000 USDT com sinais causalmente disponíveis, livros executáveis, comissões, spread, slippage, funding quando aplicável e latência observada. Nenhum fill presumido. Um evento é descritivo.
- Reutilização: News Shock V0.2 descritivo e V0.3 com fonte bloqueada, sem reabrir os testes. PR #413 documenta aquisição remota Hyperliquid por HTTP Range e separação de fills crossed, market e backstop. O feed público trades da Hyperliquid não oferece a mesma classificação. O forceOrder Binance é amostrado e não prova cobertura integral de liquidações.
