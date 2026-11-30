# ONCHAIN-FORENSIC-DIAMANTE-004 — checkpoint 001

**State:** pinned sources inventoried; first targeted hourly pool inventory completed. No trading/PnL simulation.
**Reference head:** `cf478c38f16214507900af42dd137fdab6d1226c` (PR #412).
**Branch / PR:** `research/onchain-forensic-diamante-004` / [draft #414](https://github.com/joseluisvieira28-oss/Laboratorio/pull/414).
**Previous verdicts preserved:** PR #412 daily strategy and automated capital protection NO-GO; no executable profitability evidence. PR #411 result concentrated in Humanity Protocol; ETH/BTC contagion placebo failed.

## Confirmed persistence

- Pinned source inventory and file sizes are in `source_manifest.json`.
- Exact HF tick Parquet was downloaded; 70,644,015 bytes; local SHA-256 matched upstream LFS SHA-256 `7132307bebad20a694e0cbb6a96cd9eae54871f668b69c6efaa8c3cec0e9575f`.
- HF raw file is in Drive [tick_liquidity_hourly.parquet](https://drive.google.com/file/d/1J9GavGrCZk0ie56wzwuLpnA7kY7vvOFN/view?usp=drivesdk), size re-read as 70,644,015 bytes. The raw-file fetch returned a user-scoped file reference, confirming it is retrievable.
- QuantLet Curve 3pool hourly Parquet downloaded from the pinned commit; 7,133,178 bytes; SHA-256 `47029b5b21c229fd53a74f071f64a31d769779658500a820584a4d8595afea86`; verified Git blob SHA-1 `84857cb856eb94398b8e7ded0b7f64cea976c855`. It is in Drive [curve_3pool_hourly.parquet](https://drive.google.com/file/d/1vdjFqXWLD16vPzqEXrcMnoSGSJQrqz6U/view?usp=drivesdk), and a raw-file fetch returned a retrievable reference.
- Reproducible script `scripts/hf_pool_inventory.py` SHA-256 `b22695847fa22d3f64cc029c8e5aa5b2fe8c5644fc20ff660cff662ef0c7328a`; results `results/hf_pool_inventory_001.json` SHA-256 `51ecdde92a301283d449647a65ba62edbf490420337012853a89ffdfd443e082`.
- Runtime for this inventory: Python 3.12.14, pyarrow 26.0.1, pandas 2.2.3.

## First measured result

The two catalogued USDC/USDT pools each have 769 hourly snapshots, one current tick per snapshot and no missing current-tick liquidity rows. Coverage is 2023-02-28 00:00 through 2023-04-01 00:00 UTC. The second pool's tick rows are structurally usable for hourly diagnostics. The dataset does not supply minute-level quotes or transaction fills, and is too short to support 30 independent event groups or general economic promotion. Reported per-range token balances must not be summed or read as executable depth.

## Current gate

- F01 source: **limited diagnostic source available**, not sufficient alone for economic promotion.
- F01 mechanism/execution: not yet tested. No causal withdrawal or executable quote has been claimed.
- F02/F03: not yet tested.
- No expensive calculations may proceed without their corresponding source bytes, code, and checkpoint persisted first.

## Next step

Acquire and persist the pinned QuantLet event and pool-state tables (plus Curve LP event history), verify SHA-256 and Git object identifiers, then reconstruct actual Mint/Burn vs Collect and frozen Curve balance benchmarks. Keep hourly outputs diagnostic and classify any unverified execution assumptions explicitly.
