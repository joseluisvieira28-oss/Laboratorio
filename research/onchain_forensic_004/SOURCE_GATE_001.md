# Source gate 001 — F01 inventory

## Pinned files and verification

| Source | Coverage and size | Integrity / remote persistence |
|---|---:|---|
| HF Uniswap tick distribution | 10,827,997 rows; 220 pools; 769 hourly block snapshots, 2023-02-28 00:00–2023-04-01 00:00 UTC; 70,644,015 bytes | Local SHA-256 matched upstream LFS SHA-256. Raw Parquet is in Drive and a raw-file fetch returned a user-scoped file reference. |
| QuantLet Curve 3pool hourly | 49,617 hourly rows, 2020-09-06 21:00–2026-05-06 05:00 UTC; 7,133,178 bytes | Downloaded from pinned commit; SHA-256 and Git blob SHA-1 verified. Raw Parquet is in Drive and remotely retrievable. |
| QuantLet Uniswap USDC/USDT metrics | 149,346 rows. Each primary pool has 38,070 consecutive hourly observations, 2022-01-01–2026-05-06; 10,272,611 bytes | Downloaded from pinned commit; SHA-256 and Git blob SHA-1 verified. Raw Parquet is in Drive and remotely retrievable. |
| QuantLet 3CRV LP events | 1,108,218 records; 721,011 distinct blocks; 802,177 transactions; 2020-09-06–2026-05-06; 73,125,215 bytes | Downloaded from pinned commit; SHA-256 and Git blob SHA-1 verified. Distinct (block, transaction index, log index) count equals row count. Raw Parquet is in Drive and remotely retrievable. |

The QuantLet tree also confirms the requested hourly pool state, active-liquidity, position, non-NFPM Mint/Burn, and block tables at the same commit. Their payloads have not yet been downloaded or analyzed. Git tree object IDs are SHA-1 identifiers, not byte-level SHA-256.

## Exact pool identity

The HF catalog has two Uniswap V3 USDC/USDT pools, both with 6/6 decimals:
- `0x3416cf6c708da44db2624d63ea0aaef7113527c6`, fee tier 100 (0.01%).
- `0x7858e59e0c01ea06df3af3d20ac7b0003275d4bf`, fee tier 500 (0.05%).

The HF release excludes both from the paper's DiD estimation sample. The QuantLet hourly metrics file contains both same addresses with no hourly gaps in its span, plus two thinner fee-tier controls.

## F01 signal freeze, before conditional outcome analysis

The frozen script uses only `w_USDC` for Curve and `liquidity` for the two Uniswap pools. It does not load price, volume, or return columns:
- O01: one eligible Curve crossing above 55% after cooldown, at 2023-03-11 07:00 UTC.
- O09: zero eligible normalizations below 40% after the required prior 55% condition.
- O04: after seven-day cooldown, 177 eligible signals in the 0.01% pool and 105 in the 0.05% pool over 2022-2026. The freeze selected the first 12 per calendar group and pool (up to 72 cases) using only signal time.

O01 therefore has one known stress episode and O09 has no event in this source sample. Neither can meet the 30 independent group requirement. O04's many timestamps are not presumed independent; both pools share one asset pair and many signals may represent the same underlying period.

## Gate status

- F01 raw source gate: **PASS for hourly signal and LP-event diagnostics**.
- Block execution gate: **not passed**. The hourly metric table is not a router quote or fill; raw Uniswap tick-depth reconstruction is limited to the 2023 HF window.
- Causal mechanism gate: **not passed**. Curve LP event quantities are LP-token amounts; the Mint/Burn/transfer categories need semantic mapping and amount reconciliation before they can be labeled principal removed. Uniswap active-liquidity decline can be price-induced.
- Economic gate: **not yet evaluated**. No signal-conditioned returns, trade fills, or net PnL are in this checkpoint.
- F02/F03: not yet source-gated.

No full-universe data download occurred. The selected Parquets are the exact source files needed for this bounded F01 pass; checksums, receipts, scripts, and outputs are persisted in this PR and Drive.
