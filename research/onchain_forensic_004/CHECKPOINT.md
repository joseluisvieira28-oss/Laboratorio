# ONCHAIN-FORENSIC-DIAMANTE-004 — checkpoint 002

**State:** F01 source gate and signal-only freeze persisted. Conditional outcome replay has not started.
**Reference:** PR #412 head `cf478c38f16214507900af42dd137fdab6d1226c`.
**Branch / draft:** `research/onchain-forensic-diamante-004` / [PR #414](https://github.com/joseluisvieira28-oss/Laboratorio/pull/414).
**Preserved decisions:** PR #412 daily strategy and automated protection NO-GO; no executable profitability proof. PR #411 result concentrated in Humanity Protocol; ETH/BTC placebo failed.

## Persisted data and checks

- HF tick-level Uniswap file: 70,644,015 bytes; local SHA-256 matched upstream LFS SHA-256 `7132307bebad20a694e0cbb6a96cd9eae54871f668b69c6efaa8c3cec0e9575f`; stored in Drive and re-fetched as a remote file reference.
- QuantLet Curve 3pool hourly file: 7,133,178 bytes; SHA-256 `47029b5b21c229fd53a74f071f64a31d769779658500a820584a4d8595afea86`; verified Git object SHA-1; stored/re-fetched from Drive.
- QuantLet Uniswap USDC/USDT metrics: 10,272,611 bytes; SHA-256 `27caf0b6e2929c533213a6e2460a67c747ace5b2df0054e773e146c42c786717`; stored/re-fetched from Drive.
- QuantLet 3CRV LP events: 73,125,215 bytes; SHA-256 `754ffa3bef67adc87567c6c7821b239ef011c77fd3c99989fdb118ee61c53628`; stored/re-fetched from Drive.
- Drive folder: [ONCHAIN-FORENSIC-DIAMANTE-004](https://drive.google.com/drive/folders/1q7TZitjLBcwqBYCcMlGzv7GwO7RVnPdJ).
- Machine-readable checksums and source refs: `source_manifest.json` and `receipts/`. Source findings: `SOURCE_GATE_001.md`.

## Measured source and signal diagnostics

- Curve 3pool series: 49,617 hourly points, 2020-09-06–2026-05-06 UTC. Its source schema contains token weights and balances.
- USDC/USDT 0.01% and 0.05% pools: 38,070 consecutive hourly observations each, 2022-01-01–2026-05-06. Both target addresses match the HF pool catalog.
- 3CRV event dataset: 1,108,218 block/log-identified records, 721,011 blocks, categories mint/burn/transfer. LP-token amounts are not underlying principal amounts.
- HF tick dataset: only 769 hourly blocks across 33 days in 2023. Both target pools have one current tick per snapshot. It cannot on its own establish minute fills or independent event profitability.
- Frozen O01/O04/O09 signal counts after cooldown: O01 one signal (2023-03-11 07:00 UTC), O09 zero; O04 177 signals in the 0.01% pool and 105 in the 0.05% pool across the source window. Only the first 12 per pool and period were selected before conditional outcome review. These pool signals are clustered and are not assumed independent.
- The script did not load price or return columns during signal selection. Freeze: `F01_FREEZE.md`; frozen selections: `results/f01_signals_frozen_001.json`.

## Interpretation / next checkpoint

F01 has adequate public data for a bounded hourly study and event accounting. The mechanism is not established: an active-liquidity fall alone may reflect tick migration or an index metric; Curve LP events still require mapping and reconciliation. The execution gate is unpassed because historical router quotes/fills have not been validated. No conditional returns, get_dy results, costs, or PnL have been calculated.

Next: inspect the exact event semantics and relevant dataset columns; replay frozen signals without changing thresholds; test free read-only historical RPC support before attempting quotes. Any signal without verifiable execution remains diagnostic. F02 and F03 are pending. No financial action was taken.
