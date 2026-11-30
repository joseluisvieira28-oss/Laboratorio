# F01 freeze — 2026-11-30

This file operationalizes the already frozen PR #412 `POOL_FREEZE.md`; it does not change its thresholds. It is written before signal-conditioned return/PnL calculations or historical execution quotes.

## Frozen source series

- Curve 3pool hourly balances/weights: QuantLet commit `1de905cfae2ce6e3963293e0213924d619f981d4`, source file `4. Stablecoin liquidity ownership/curve_3pool_hourly.parquet`.
- Uniswap USDC/USDT hourly metrics: same commit, `USDC_USDT_hourly_metrics.parquet`; fee tiers 100 and 500 only as the primary pair, other pool tiers are controls.
- Uniswap tick-level depth: Hugging Face dataset revision `adc7b817b19410a7b83c964247d8f81c54580bd0`, 769 hourly last-block snapshots in 2023-02-28–2023-04-01.
- Curve LP events: same QuantLet commit, `3CRV_lpevents.parquet`.

## Signal rules (unchanged)

- **O01:** cross `w_USDC` upward through 0.55.
- **O04:** cross a 30% or larger decline in active liquidity over the preceding 24 hours in a Uniswap USDC/USDT pool.
- **O09:** after `w_USDC >= 0.55` at least once in the preceding 24 hours, cross below `w_USDC = 0.40`.
- Seven-day cooldown per rule and pool.
- For costly historical quote reconstitution, select the first 12 signals per calendar group (2022–2023, 2024, 2025+) using signal time only. Do not select on outcome.
- Decision clock: first hourly observation after the signal. Exit observation: 24 hours after that decision. Require adjacent, block-identified observations; otherwise exclude with a recorded reason.
- Primary diagnostic outcome for O04: USDC-underperformance return = price_at_entry / price_at_exit - 1, where price is USDT per USDC; economic event label is return >= 1% for the short-USDC / long-USDT direction. Evaluate only the first 12 signals per pool and calendar group already frozen above. Use matched placebo windows starting exactly 7 days before each signal, same hour and 24-hour hold. Report all included and excluded cases. This reuses the PR #412 >1% loss convention and does not claim fills. Reconstruct Curve `get_dy` in both directions and impact for the specified capital sizes where historical archive calls permit. For Uniswap, use historical state/ticks only where a defensible state reconstruction exists.
- Preserve the prior cost scenarios in `POOL_FREEZE.md`: 150k/220k/320k gas per swap; base fee at historical block plus 1/2/4 gwei priority; 0/5/20 bp execution deterioration per side; historical CHF/USD and ETH/USD only when retrieved from a source fixed before the trade time.
- Capital cases: 100, 250, 500, 1,000, 5,000 CHF. No fills from candle highs/lows; no assumed short where borrow/instrument access is unverified.

## Outcome and interpretation rules

- Hourly price/active-liquidity metrics are diagnostics, not executable fills.
- Separate active liquidity changes from tick migration using the tick snapshot and from actual capital removal using Mint/Burn or LP-token event records. Never treat Collect, transfer, swap flow, or a lower active-liquidity observation alone as removal.
- F01-D is reported only as an incremental cross-market confirmation diagnostic; it receives no tuned threshold and cannot be promoted from this retrospective sample.
- The HF 2023 window is a known historical episode and is not an independent holdout.
- No parameter search. Any different rule is exploratory and cannot be promoted on this data.

## Leakage note

The source inventory exposed whole-file coverage and unconditional min/max summaries, not signal-conditioned outcomes. This freeze precedes event selection and conditional outcome/PnL calculations. Any unavoidable prior public knowledge of the March 2023 banking stress remains explicit.
