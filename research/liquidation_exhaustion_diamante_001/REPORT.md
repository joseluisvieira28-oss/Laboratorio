# LIQUIDATION-EXHAUSTION-DIAMANTE-001 — Fecho económico

**INCONCLUSIVO pelo gate congelado. A evidência executável observada é negativa.** Foram verificáveis 477 clusters comuns para 1.000 USDT, abaixo do mínimo de 500. O holdout teve 24 clusters executáveis com sinal, abaixo dos 30 exigidos. O intervalo de confiança no holdout inteiro ficou abaixo de zero e as perdas sobreviveram a remover o piso de custo. Os resultados aplicam-se às observações com execução verificável e não generalizam para os episódios excluídos.

## Censo reutilizado e funil

654 clusters e 1.094 eventos únicos BTC/ETH do censo #413, sem o repetir. A leitura independente dos fills cobriu 284 dias UTC. Três eventos foram excluídos por janela cruzar a meia-noite e outros três pelo buffer das partições. Das 1.088 linhas restantes, uma carece de uma vela exata. Nos 1.087 eventos com atributos verificáveis: 610 passaram exaustão, 361 passaram também CVD, 323 passaram também Open Long, e 155 passaram a restrição de preço. Estes 155 são sinais por ativo, dos quais 91 foram executáveis em proxy no cenário base nos três períodos em 1.000 USDT, agrupados em 88 clusters. 
Flow: contraparte do mesmo trade de liquidação retirada do CVD pelo identificador observável. Market long sell, market short buy e backstop são séries separadas. Uma compra Open Long positiva em cada uma de duas barras não foi confundida com Close Short. O filtro temporal e preço usam apenas candles completos antes da decisão. O freeze precedeu a execução dos outcomes independentes.

| Partição | Eventos elegíveis | Clusters comparáveis | Sinais qualificados por ativo | Simulações por ativo | Clusters de sinal | Expectativa 1.000 USDT | IC95 cluster |
|---|---:|---:|---:|---:|---:|---:|---:|
| Discovery | 544 | 234 | 79 | 44 | 42 | −23,05 pb | [−34,03; −12,75] |
| Validação | 273 | 124 | 38 | 22 | 22 | −14,04 pb | [−27,89; −0,64] |
| Holdout | 271 | 119 | 38 | 25 | 24 | −17,20 pb | [−26,22; −8,22] |

## Holdout, 15 minutos, 60 s de atraso mínimo, custo base

| Capital USDT | Clusters positivos | Taxa positiva | Expectativa líquida USDT | Profit factor | Drawdown simulado |
|---|---:|---:|---:|---:|---:|
| 100 | 4/24 | 16,7% | −0,17 | 0,138 | −4,05% |
| 500 | 4/24 | 16,7% | −0,86 | 0,138 | −4,05% |
| 1.000 | 4/24 | 16,7% | −1,72 | 0,138 | −4,05% |

Em 1.000 USDT: pior cluster −81,66 pb, percentil 5 −45,85 pb. Quatro clusters responderam por 100% dos ganhos positivos. Sem esses ganhos, a expectativa foi −23,94 pb. O mid bruto foi +1,80 pb. Depois de comissões e consumo simulado do livro, sem piso de custo, −7,49 pb. Pisos round-trip de 30 e 50 pb deram −28,20 e −48,20 pb. Com atraso mínimo de 120 segundos, −18,03 pb em 20 clusters. 
Entre os sete clusters do holdout com os mesmos três horizontes executáveis a 1, 15 e 30 minutos, três tinham ganho bruto no mid aos 15 minutos e tinham-no perdido aos 30. Nenhum estava positivo nos dois últimos cortes desta pequena subamostra. Close Short dominante sem Open Long ocorreu em dois clusters executáveis no holdout e teve +8,41 pb de média base, com amostra insuficiente para atribuir superioridade. 

### Comparadores pareados na coorte comum do holdout
Diferença política primária menos controlo em pb por cluster elegível, com caixa explícita quando a regra se abstém.

| Controlo | Diferença | IC95 |
|---|---:|---:|
| Caixa | −2,56 | [−4,56; −0,83] |
| Compra após queda | +0,73 | [−2,88; +4,57] |
| Momentum | +15,39 | [+9,26; +21,26] |
| Reversão à média | +16,84 | [+11,38; +22,52] |
| Long incondicional | +15,51 | [+10,40; +20,84] |
| Close Short isolado | −2,54 | [−4,58; −0,76] |

A política perdeu para caixa. O ganho relativo a momentum e reversão decorre do resultado comparado numa coorte em que as estratégias podem ficar em caixa. A comparação condicionada aos mesmos trades consta do JSON e evita confundir escolha de exposição com melhor preço de entrada.

## Cobertura e reservas
Foram excluídos da execução a 15 minutos 247 eventos que atravessavam o funding sem oracle de liquidação verificável e 174 sem snapshots válidos com a tolerância prevista. O funding é horário e os retornos de 60 minutos ou mais ficaram sem resultado económico. O arquivo histórico oficial indicado para contextos de ativos usa requester-pays e ficou fora do âmbito. 
O replay utiliza USD Coin no instrumento e converte as dimensões pelo fecho diário anterior USDCUSDT. O teste aplica 50% de redução à profundidade mostrada e comissões taker de 4,5 pb por lado. É proxy de execução com notional alvo, sem validação de fills, margens e saldo operacional de conta. O drawdown é sobre a curva simulada, ponderada por cluster. Resultados históricos condicionais e sem autorização para operar.

## Memória científica e arquivos
O CPI e o FOMC foram recuperados como exploração, incluindo 39.673.496 mensagens do CPI final. O CPI foi uma recuperação parcial até T+60 seguida de uma nova queda em T+120. As fontes CPI/FOMC não identificaram a composição Open Long/Close Short. News Shock V0.2 é descritivo, V0.3 continua SOURCE_BLOCKED, e os vereditos #107, #332/#333, #350, #402 e CSP-003 foram preservados.
- [Censo, protocolo e checkpoints AF009](https://github.com/joseluisvieira28-oss/Laboratorio/pull/413)
- [CPI e FOMC](https://github.com/joseluisvieira28-oss/Laboratorio/pull/422)
- [Resumo, resultados e benchmarks por horizonte e tamanho](https://github.com/joseluisvieira28-oss/Laboratorio/actions/runs/48610413888/artifacts/16435059163)
- [Release em rascunho com ZIPs e manifestos verificados](https://github.com/joseluisvieira28-oss/Laboratorio/releases/tag/untagged-ac5bb9e1fb7e2f705be1)
- [Relatório no Crypto Lab](https://docs.google.com/document/d/17rSdUVnUToIUQNAY90izlBrDN8mZD4be82rxowCzF_o/edit)
- [Hyperliquid fees](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees)
- [Hyperliquid funding](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/funding)
- [Hyperliquid historical data](https://hyperliquid.gitbook.io/hyperliquid-docs/historical-data)

Código e evidência verificados em GitHub Actions e por cópia local independente. O SHA-256 do ZIP económico final é 0501bbb6fa1b5bf98280cafba04230dc2a204a271690f7295f487d7cc63a588f. ZERO trading, pagamentos e subscrições.
