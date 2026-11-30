# AGGRESSOR-FLOW-DIAMANTE-007 — estado e decisão em 2026-11-30

## Veredito atual

**SOURCE_BLOCKED / hipótese nova não testada / nenhuma decisão económica final sobre existência de edge.** Isto não é evidência de que a estratégia perde; é ausência de medição. Não há 500 episódios avaliados, trades hipotéticos, retornos, drawdown ou intervalo de confiança calculado nesta missão.

## Recuperação dos resultados anteriores

| Linha anterior | Resultado recuperado | Tratamento nesta missão |
|---|---|---|
| News Shock V0.2 | 112 anúncios CPI/NFP, conforme o histórico solicitado | Preservar; não reabrir como nova amostra. |
| REACTIVE-SHOCK PR #350 | Replicação R1 de 14 eventos, 12 resultados resolvidos; média bruta −7.229 bps, −23.229 bps após proxy de fee 16 bps e −33.229 bps com stress; 4/12 positivos após stress; IC95 stress inclui zero; 2/9 gates cumpridos | Encerrar conforme `REPLICATION_FAILS_STRICT_GATE / NO_EDGE_AT_TESTED_DEFINITION`; não retunar. Bybit BBO não equivale a fill MEXC. |
| LIQMAP PR #402 | 200 eventos por ativo BTC/ETH, 100 cada; continuação/reversão líquidas negativas sob custos congelados e abaixo de MOM4; custo base round-trip 30 bps; bootstrap adverso | `ECONOMIC_NO_GO` para hipótese congelada de liquidação isolada. Não extrapolar para procura genuína. |
| LIQUIDATION EXHAUSTION PR #332/#333 | Pilotos de 420s e 4min; zero ou uma liquidação relevante; 0 episódios elegíveis, 0 PnL; fonte não teve potência suficiente para o mínimo congelado | `INSUFFICIENT_EVIDENCE`; preservar protocolo e não repetir shard curto. |
| Source reliability PRs #335–#339 | Cobertura/qualidade de feed e auditorias; nenhuma prova de PnL ou edge; V2.3 parity não reproduziu o ganho relativo de L50; V2.4 submetido com captura então em curso, estado final não verificado nesta recuperação | Prova de fonte apenas. Não classificar como resultado económico. |
| DIAMANTE-006 exploratório | 24/35 BTC e 30/36 ETH corretamente classificados; sem demonstração de rentabilidade | Classificação não é PnL; não reutilizar como confirmação. |

## Fontes consultadas e resultado do acesso

1. Hydromancer Reservoir, cartão Hugging Face: anuncia CC BY 4.0; campos de fills permitem distinguir `Open Long`, `Close Short`, flip e tipos de liquidação; a tabela de liquidações separa `market` (execução no livro) e `backstop` (assunção da posição); candles 1m e snapshots top-20 L2 1m. O snapshot HF observado cobre 18/11/2025–17/11/2026; o arquivo S3 é requester-pays. L2 só começa em 15/12/2025. Fonte: https://huggingface.co/datasets/Hydromancer/hyperliquid-reservoir
2. Hyperliquid Historical Data: arquivo público de L2/asset contexts é requester-pays e a publicação pode ser incompleta; o próprio arquivo não fornece o histórico completo de candles. Fonte: https://hyperliquid.gitbook.io/hyperliquid-docs/historical-data
3. Ironflow trades: cobertura por Parquet, lado agressor, `direction`/campos de trade; licença CC BY-NC 4.0 requer licença adicional para uso comercial. Excluída como fonte base do projeto comercial sem autorização/licença adicional. Fonte: https://huggingface.co/datasets/ironflow/hyperliquid-trades
4. Ironflow liquidations: fonte alternativa identificada, não usada; mesma restrição de licenciamento comercial a verificar antes de qualquer inclusão.

Tentativa de cabeçalho HTTPS ao endpoint Hugging Face pelo terminal de trabalho expirou por timeout DNS em 30/11/2026. Nenhum Parquet foi transferido, nenhum AWS/S3 request-payer foi iniciado e nenhum resultado de mercado novo foi consultado/calculado. O cartão e os schemas públicos foram lidos para validar a viabilidade e congelar o protocolo; nenhum outcome por episódio foi examinado.

## Respostas diretas às dez perguntas

1. Hipóteses efetivamente testadas nesta missão: **0**. O protocolo novo está congelado, ainda não executado.
2. Operações históricas avaliadas nesta missão: **0**.
3. Operações lucrativas após custos nesta missão: **não calculável**.
4. Retorno líquido / drawdown desta missão: **não calculáveis**.
5. Vantagem económica independente: **não demonstrada nem rejeitada** para genuine-demand-after-exhaustion.
6. Janela macro 14h30 Suíça: **sem teste novo**. PR #350 não demonstra vantagem para o scalping macro congelado; não responde à interação de procura genuína após exaustão.
7. Melhor mecanismo: **nenhum sobrevivente**. Prioridade de teste congelada: compras agressoras `Open Long` após queda da venda forçada, separadas de `Close Short` e excluindo backstop.
8. Encerrar: a definição REACTIVE-SHOCK-005 testada no PR #350 e a hipótese isolada LIQMAP-004 testada no PR #402 ficam encerradas nos seus limites originais. Não declarar encerrada toda a hipótese de procura genuína.
9. Próximo ataque prioritário: executar o protocolo V0.1 com bytes Parquet verificáveis em ambiente com acesso Hugging Face gratuito autorizado e sem requester-pays; confirmar cobertura/episódios e somente então abrir o holdout segundo o freeze.
10. Estado de trading: **zero trading; zero pagamentos; zero subscrições; zero credenciais**.
