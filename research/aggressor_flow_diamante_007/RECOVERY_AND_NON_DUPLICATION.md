# Recuperação complementar e não duplicação — AGGRESSOR-FLOW-007

Data de recuperação: 2026-11-30 UTC.

## Antecedente recuperado no Drive: ARQ-002 / CSP-003

O `CRYPTO LOST EDGE ARCHAEOLOGY — MASTER LEDGER` contém o closeout CSP-003, que não apareceu nos primeiros PRs recuperados e é diretamente relevante para evitar duplicação:

- Pergunta testada: após sweep/reclaim de preço em BTCUSDT, real aggTrade CVD + crowding OI/funding acrescentam força à reversão de 5 minutos?
- Binance Vision; 2024 Discovery. Foram estruturalmente verificados 530,973,404 aggTrades; houve 35,595 eventos base, 23,958 com CVD, 12,059 com OI e 6,065 com confirmação completa.
- Média bruta implícita da condição completa: ~+0.593 bps, insuficiente para custos congelados LOW 10 / BASE 14 / STRESS 20 bps. Retorno médio líquido BASE14: ~−13.41 bps; IC95 bootstrap diário inteiramente negativo; 0/12 meses positivos; remover o melhor 1% não alterou o resultado.
- Fecho exato: `DISCOVERY_FAIL_NO_PROMOTION`; 2025 Confirmation e 2026 Holdout não foram abertos.
- Verificação adicional no ledger: clean-2022 temporal check, 6,661 eventos completos; bruto ~+0.75 bps antes de BASE14, líquido ~−13.25 bps; IC95 inteiramente negativo; 0/12 meses positivos. O 2022 e 2024 não são amostras deste ataque.

**Consequência:** P02 (CVD divergence), sweep/reclaim genérico e confirmação com OI/funding deixam de ser hipóteses de promoção nesta operação. Servem apenas como ablações/controles congelados. Não repetir nem retunar CSP-003.

## O mecanismo que permanece materialmente distinto

O closeout CSP-003 usa aggTrades, que não identifica com fiabilidade se cada compra agressora aumenta exposição long ou reduz short. A hipótese principal AGGRESSOR-FLOW-007 usa o campo de `direction` nos fills Hyperliquid — `Open Long` separado de `Close Short` e fills de liquidação/backstop separados — e exige que compras de abertura persistam depois da desaceleração de liquidações market de longs. A comparação direta entre estas categorias condicionada à exaustão é o incremento científico central.

Isto ainda não é uma afirmação de edge. O protocolo segue sem execução e a classificação atual é `SOURCE_BLOCKED`.

## Limite da recuperação de rótulos pedidos

Pesquisas exatas no GitHub e Google Drive pelos identificadores `LIQUIDITY-CLOCK-DIAMANTE-001..003` e `LIQUIDITY-EXHAUSTION-DIAMANTE-004..006` não devolveram registos com esses nomes. Foram recuperados resultados relacionados e identificáveis: REACTIVE-SHOCK PR #350; LIQMAP PRs #399–#403, especialmente #402; Liquidation Exhaustion PRs #332/#333; auditorias de fiabilidade de fonte #335–#339; e os closeouts de CVD no master ledger. Não atribuir os últimos rótulos numéricos aos PRs relacionados sem prova de identidade.

## Evidência económica preservada

- REACTIVE-SHOCK #350: definição exata não passa o gate de replicação; não é recuperável por retuning.
- LIQMAP-004 #402: previsão com liquidações isoladas ficou abaixo de MOM4 e negativa após custos.
- Liquidation Exhaustion #332/#333: 0 episódios económicos nos pilotos curtos; não é NO-EDGE, é insuficiência de oportunidades observadas.
- CSP-003 2022/2024: CVD+sweep+positioning confirmado falha após custos.

Logo, apenas o teste de composição de intenção de compra `Open Long` versus `Close Short` condicionado à exaustão merece investigação diferenciada; ainda precisa de fonte íntegra, amostra suficiente, referência executável e holdout independente.
