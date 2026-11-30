# ONCHAIN-FORENSIC-DIAMANTE-004 — checkpoint 003 (2026-11-30)

**Branch / draft:** `research/onchain-forensic-diamante-004` / [PR #414](https://github.com/joseluisvieira28-oss/Laboratorio/pull/414). Reference #412 head `cf478c38f16214507900af42dd137fdab6d1226c`. No financial action occurred.

## Preserved prior decisions

- PR #412 daily strategy and automated protection remain NO-GO; no executable profitability proof.
- PR #411's positive result was concentrated in Humanity Protocol; ETH/BTC placebo failed.
- No rejected hypothesis was retuned or promoted.

## Persisted data/source checkpoint

Raw pinned HF Uniswap tick Parquet (70,644,015 bytes; SHA256 `7132307bebad20a694e0cbb6a96cd9eae54871f668b69c6efaa8c3cec0e9575f`), QuantLet Curve hourly (7,133,178 bytes; SHA256 `47029b5b21c229fd53a74f071f64a31d769779658500a820584a4d8595afea86`), USDC/USDT metrics (10,272,611 bytes; SHA256 `27caf0b6e2929c533213a6e2460a67c747ace5b2df0054e773e146c42c786717`), 3CRV events (73,125,215 bytes; SHA256 `754ffa3bef67adc87567c6c7821b239ef011c77fd3c99989fdb118ee61c53628`), FX series, Binance daily ETHUSDT references, manifests and source receipts are in the repo/Drive folder [ONCHAIN-FORENSIC-DIAMANTE-004](https://drive.google.com/drive/folders/1q7TZitjLBcwqBYCcMlGzv7GwO7RVnPdJ). QuantLet pinned commit `1de905cfae2ce6e3963293e0213924d619f981d4`; HF revision `adc7b817b19410a7b83c964247d8f81c54580bd0`.

## Completed since checkpoint 002

- Frozen F01 signal selection, without loading conditional returns: O01 one signal (2023-03-11 07:00Z), O09 zero; O04 selected first 12 per period and pool.
- O04 hourly replay: 72 selected, 62 complete, 48 matched placebo pairs; 0/62 met the frozen +1% label. Mean signal diagnostic -0.386bp, placebo -0.261bp, paired excess +0.119bp; UTC-week cluster-bootstrap 95% interval [-1.15,+1.30]bp includes zero. With fixed fee plus assumed friction, mean base/adverse/severe diagnostics were -5.741/-15.741/-45.741bp before gas. This is hourly index analysis, not fills.
- Historical Curve RPC test: one single-call block-state `get_dy` smoke quote succeeded (100 USDC -> 87.26244 USDT at block 16,803,517); the subsequent quote batch failed HTTP 400 before any entry/exit case. Failure receipt persisted. No retry storm.
- Ethena governance primary sources reviewed for Oct 10–11, 2025: CEX/DEX dislocation and reported redemptions; issuer pages contain unresolved ~$1.2B vs ~$1.9B aggregate reporting. Binance states compensation window 21:36–22:16 UTC. These are official summaries, not our reconstructed books/fills.

## Current bounded interpretation

- Frozen F01 O04 hourly proxy: **NO-EDGE for this rule**, not proof every block-level mechanism is false.
- F01-A/D event principal reconciliation, block/minute executable depth, and migration remain incomplete.
- F01 O01: **INEXEQUÍVEL on gathered evidence**; no economic PnL measured.
- F02: the USDe episode is consistent with venue/oracle dislocation; no simultaneous executable arbitrage was proven. A–C lack synchronized books/fills; post-event transfer strategy D is not established as feasible; E abstention remains safest in the retrospective case. ERC-4626/Yearn/Morpho states not yet tested.
- F03: no quantified pre-event direct exposure matrix or matched control was tested.
- Required five-capital net CHF results, latency grid, 30 independent groups, holdout, corrected significance, and operating economics are unavailable. Do not report them as zero.

**Overall: NO-GO for deployment/promotion today.** F01 O04 tested rule NO-EDGE; F01 quote gate INEXEQUÍVEL; F02/F03 INCONCLUSIVO/NOT TESTED. This remains an intermediate checkpoint, not a false claim of full-operation completion. No GO prospective or Diamond candidate.
