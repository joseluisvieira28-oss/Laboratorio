# ONCHAIN-FORENSIC-DIAMANTE-004 — checkpoint 004 (2026-11-30)

**Branch / draft:** `research/onchain-forensic-diamante-004` / PR #414 (open draft). Reference #412 head `cf478c38f16214507900af42dd137fdab6d1226c`. No payments, trades, wallets, approvals, transfers, production changes or paid data.

## Preserved verdicts

- PR #412 daily strategy and automated capital protection remain NO-GO; no executable profitability proof.
- PR #411 positive post-alert result depended heavily on Humanity Protocol; the ETH/BTC placebo failed.
- No rejected hypothesis was retuned to rescue outcomes.

## F01 evidence

- Pinned QuantLet (commit `1de905cfae2ce6e3963293e0213924d619f981d4`) and HF tick source (revision `adc7b817b19410a7b83c964247d8f81c54580bd0`) persist in Drive; see `source_manifest.json`, `SOURCE_GATE_001.md`, receipts.
- Frozen signal set: O01 one signal (2023-03-11 07:00 UTC); O09 zero; O04 selected first 12 per pool and period, without loading outcome columns.
- O04 outcome replay: 72 selected, 62 complete, 48 matched placebo pairs; zero/62 met the frozen +1% USDC-underperformance label. Mean signal index return -0.386bp, placebo -0.261bp, paired excess +0.119bp. UTC-week bootstrap 95% CI [-1.15,+1.30]bp includes zero. Fixed pool fee plus assumed friction gave mean -5.741/-15.741/-45.741bp in base/adverse/severe cases before gas. This is hourly index diagnostic, not fill/PnL. Verdict: NO-EDGE for frozen O04 rule.
- One single-call historical Curve `get_dy` smoke quote returned 87.26244 USDT for 100 USDC at block 16,803,517. The planned batched quotes failed HTTP 400 before any entry/exit result. No O01 PnL measured; quote failure receipt persisted.

## F02 — Binance executed-print replay

Official Binance monthly USDEUSDT aggTrades October 2025 archive downloaded and checksum verified (4,105,806 bytes; SHA256 matches official SHA256 `0fd1fd5d10524d545ab08a81e05243b73f5bc274e9746bfbdd97f3e2cb96149c`). Raw ZIP and official checksum file saved in Drive; file IDs in `receipts/usde_binance_aggtrades_001.json`. Script and full JSON result persisted in repo and Drive.

- In 20:30–23:00 UTC, 81,055 aggTrade rows, 912.06M USDe base volume, 835.04M USDT quote notional.
- Minimum observed print: 0.65 USDT at 21:54:24.242962 UTC; 55,726 USDe, 36,221.90 USDT. Binance field says buyer was maker (seller aggressor). A print is executed volume already consumed, not remaining depth nor a new buyer's fill.
- Threshold print intervals: <=0.90 from 21:20:58.720615 to 21:58:05.124523; <=0.95 to 22:16:34.553347; <=0.99 to 22:54:44.071816. Not continuous executable quote windows.
- Bybit's official docs describe public historical-trade downloads, but its official history page returned HTTP 403 / “Site Unavailable” in the browser and on a single direct request; one reload did not change it. The access failure is recorded in `receipts/bybit_historical_trades_access_001.json`; no bypass was attempted.
- No synchronized Bybit/DEX book/fills, historical depth, deposit/withdraw status, direct redemption eligibility, or net PnL reconstructed.
- Ethena official governance pages conflict on event redemptions: ~$1.2B in summary vs ~$1.9B across Oct 10–11 and ~$1.6B in one day. Treat as reported aggregate until definitions/flows are reconciled.
- F02 conclusion remains no demonstrated arbitrage edge: the 0.65 transaction is verified, tradeability is not.

## Remaining scope and decision

F01-A/D removal principal and migration reconciliation, tick-depth/full block-time replay, ERC-4626/Yearn/Morpho historical redemption states, synchronized USDe cross-venue execution, and F03 direct-exposure matrix/control are not yet complete. Five capital sizes, latency grid, 30 independent groups, holdout, multiple-testing correction, operation cost, annual capacity and full CHF net PnL remain unavailable, not zero.

**Checkpoint 005. Overall current verdict: NO-GO for deployment/promotion.** O04 tested proxy: NO-EDGE. O01: INEXEQUÍVEL on evidence gathered. F02: no edge demonstrated; A–C inconclusive, D unproven/infeasible on available evidence, E abstention. F03 and remaining F02: INCONCLUSIVE / NOT TESTED to requested economic gate. No hypothesis merits GO prospectivo or Diamond candidate.


## Checkpoint 006 — CryptoHFTData source gate (2026-12-01)

- Official symbol discovery returned HTTP 200 and includes `USDEUSDT` for both `bybit_spot` and `binance_spot`, for both trades and orderbook data types.
- The exact Bybit 2025-10-10 21:00 UTC sample trade and orderbook file paths returned HTTP 200 with `application/zstd`; published sizes 87,170 and 1,075,701 bytes. Only 1,024 bytes were read as a response probe; the complete files have not yet been downloaded in this gate.
- CryptoHFTData terms permit internal research and keeping downloaded files, but prohibit public redistribution/republication of raw data. Raw data will be stored only in private Drive; GitHub will contain non-reconstructive metadata, scripts and derived results.
- Next stage, before any event replay: fetch the requested 20:00–23:00 UTC hourly files for both exchanges and both data types, upload raw compressed Parquet files to private Drive immediately, verify remote retrieval and SHA-256, then analyze sequence/timestamp integrity and depth. No Binance archive previously downloaded is repeated; this is a distinct provider and L2 source.
- Existing F01/O04 negative diagnostic, O01 RPC failure, prior PR #412/#411 verdicts remain unchanged. No new economic result yet.


### Checkpoint 006 results — Bybit trade file and L2 coverage

- The free-tier CryptoHFTData source gate is verified. Of the 12 requested hourly files (two venues × three hours × trades/orderbook), only the Bybit Spot 21:00 UTC trade and orderbook files returned HTTP 200; the other ten candidate files returned HTTP 404. This includes Bybit hours 20/22 and all three Binance Spot hours. The already-verified Binance monthly archive was not downloaded again.
- The two compressed Bybit files were uploaded to private Drive before parsing, then fetched back; byte counts and SHA-256 matched. Raw files and their checksums remain private; repository artifacts contain only derived statistics, code, hashes and private file IDs.
- Trade file: 4,747 unique rows from 21:00:01.361 to 21:59:56.335 UTC, no duplicate trade IDs and no trade ID/time regressions in file order; 13.104M USDe volume / 12.985M USDT notional. Lowest execution print was 0.9207 at 21:28:20.515 UTC; exactly two prints, total 4.36 USDe, both seller-aggressor. This is a real trade print, not available depth. The minute ranged 0.9207–0.9607.
- Orderbook file: 94,062 rows, all `update`, no snapshot/reset rows. The previous hour files are absent, so the book is unseeded. In published row order the file shows 6,935 receive-time regressions, 6,064 event-time regressions and 8,436 message-level decreases in `final_update_id`; preserve raw order and do not claim these alone prove exchange-side loss. CryptoHFTData's own docs identify a Bybit/bybit_spot REST depth snapshot/update-ID mismatch and say removal of those snapshots from history is Under review.
- **No complete L2 replay, simulated executable depth, capital-size fill, or PnL was computed.** The independent trade tape verifies the Bybit print; it cannot support a 100–5,000 CHF execution simulation.
- Reproducible non-reconstructive result and script: `results/cryptohft_bybit_hour_summary_001.json`, `scripts/cryptohft_bybit_hour_summary.py`; receipt `receipts/cryptohftdata_window_gate_001.json`; manifest includes hashes and Drive refs. No raw market data is in public GitHub.
- No previous verdict changed: old F01/O04 diagnostic remains NO-EDGE for that rule; USDe cross-venue arbitrage remains unproven. Next authorized work: individual Curve O01 RPC reads and remaining F02/F03/DEX source gates, marking data holes explicitly.


## Checkpoint 007 — O01 Curve individual replay (2026-12-01)

- Replaced the failed batch with 22 individual RPC calls (2 headers, 20 `get_dy` calls); 22/22 returned HTTP 200. Both post-observation block parent hashes matched frozen hourly snapshot blocks. Script committed before querying; raw call ledger and full results are in private Drive, while GitHub contains only a compact derived summary and hashes.
- Frozen signal 2023-03-11 07:00 UTC; entry 08:00 UTC; exit 2023-03-12 08:00 UTC. At CHF 100/250/500/1,000/5,000, the USDT→USDC→USDT historical quote gave 7.54–7.56% gross under the stable-parity CHF proxy; reverse path approximately −7.07%. These remain state quotes, not fills.
- Modeled net diagnostics (base/adverse/severe CHF): 100 −58.05/−89.36/−135.36; 250 −46.71/−78.17/−124.62; 500 −27.82/−59.52/−106.72; 1,000 +9.96/−22.24/−70.94; 5,000 +311.56/+275.36/+214.66. Base fee rates at entry/exit quote blocks were 310.403/18.048 gwei. Gas is modeled and 5/20 bp per-side friction is assumed for adverse/severe cases; FX is previous ECB reference day with stable parity.
- One known event cannot prove causality, repeatability, independent holdout, annual frequency or significance. O01 remains **INCONCLUSIVE / NOT PROMOTABLE**. No trade, wallet, approval or transaction.
- Artifacts: `scripts/curve_o01_individual_replay.py`; `results/o01_individual_quote_results_001.json`; `receipts/curve_o01_individual_rpc_001.json`. Drive private IDs: script `1XX-Clogg5wJQmAqqdg4SGXlT9VFe3eY-`, full result `1JcUrkcYbkRPkvy_Rul6VKhuQYCRwnJ1K`, raw calls `1jM_-dyDUcTKIab_cFJWWiuo-QtqZaLL8`.
- Earlier negative verdicts remain. ERC-4626, F03, DEX and redemption-flow reconciliation remain open.


## Checkpoint 008 — Dune USDe result and redemption-flow reconciliation (2026-12-01)

- Public Dune query #9163795 had a saved results table last run 20 Nov 2026. Its USDe buckets show 780 `dex.trades` rows: 764 at ≥0.995, 12 at 0.9903–0.995, one at 0.98767, one at 0.96497 and two below 0.90; minimum row price 0.744155 at 21:42:35–21:42:59 UTC. The two >10% rows total 70,095.72 USDe bought in the dataset’s row units. This does not prove 780 unique swaps: query uses symbols only, exposes no address/pool/tx identifiers in its saved table, and does not deduplicate route hops. It is executed activity, not available depth. See `results/dune_usde_public_query_snapshot_001.json`.
- The requested token/pool-address verification and route-level dedup could not be performed from this public aggregate. The query page is logged out for Run/Fork; no login, signup, paid query or alternate restricted access was attempted. DEX reconstruction is **SOURCE_BLOCKED** at transaction detail and remains non-executable.
- Governance reconciliation: the BlockworksAdvisory post in Ethena’s forum itself contains three different figures: its executive summary says ~$1.2B “through the stress period” from an $8.6B market cap; the body says ~$1.9B processed Oct 10–11 against $14.6B initial market cap; the conclusion describes $1.6B in a single day and $1.9B in two days. No definitions/calculation window accompany these figures in the post. A separate day-end-supply reconstruction reports a 1,592.56M USDe net supply drop on Oct 11 (11.14%), which is consistent with a rounded ~$1.6B net contraction but is not gross processed redemptions. Thus $1.2B and $1.9B remain reported gross flow claims with un-reconciled windows; $1.6B can be reconciled to day-end net supply reduction, not to gross redemption count. No claim of exact on-chain gross redemption flow is made.
- CEX trough timing is asynchronous: Binance actual aggTrade minimum 0.6500 at 21:54:24.242962 UTC (previously verified); Bybit HFT trade minimum 0.9207 at 21:28:20.515, exactly two 2.18-USDe prints; external 1-minute control reports Kraken 0.9496 at 21:23, KuCoin 0.9404 at 22:47. The minima are not simultaneous, and the Kraken/KuCoin values are independent one-minute reporting, not raw trades recovered in this checkpoint. A cross-venue buy-low/sell-high simulation is not available: Bybit book is unseeded/invalid, Binance depth files return 404, and there is no contemporaneous book at all four venues. F02-D remains INEXEQUÍVEL on this evidence.
- Prior verdicts preserved. Dune’s low print is a hypothesis to audit, not an executable market edge; O01 remains one-event/inconclusive. ERC-4626 and F03 remain untested at the requested economic gate.


## Checkpoint 009 — F02 permissioning and economic source gate (2026-12-01)

- Ethena's terms last updated August 2025 (before the event) say a holder cannot directly redeem unless onboarded as a KYC/AML-cleared whitelisted Mint User; the official FAQ states addresses must be whitelisted. Thus protocol redemption parity was not a universally executable route for an ordinary secondary-market buyer. No claim is made that a specific user could redeem during the event.
- Morpho Vault V2's ERC-4626 `max*` view functions return zero by design; current withdrawable capacity must be estimated from idle assets plus adapter liquidity, sometimes with a force-deallocation action. This reinforces the frozen rule that preview/max interfaces alone do not prove immediate recoverability.
- Dune aggregate snapshot, redemption-number audit, source-gate report and venue-minima receipt are now persisted in the PR and Drive. The $1.6B report aligns to rounded Oct 11 net supply decline (~$1.59256B), while ~$1.2B vs ~$1.9B gross redemption claims lack a published common-window bridge.
- F02 direct redemption leg: **INEXEQUÍVEL for a non-whitelisted operator**. Market-to-market arbitrage remains unproven because synchronized orderbook state is missing. F02-A/B for specific historical ERC-4626 vaults and F03 direct exposure remain **INCONCLUSIVE / NOT TESTED economically**; no exposure matrix or independent controls were reconstructed.


## Checkpoint 010 — economic closeout snapshot 009 (2026-12-01)

- Overall **NO-GO for deployment or promotion**. O01 recovered through 22 individual RPC calls: one event quotes 7.54–7.56% gross. Modeled net is negative at CHF 100–500 in base, CHF 1,000 positive only base, and CHF 5,000 positive in base/adverse/severe; no fill or independent event.
- F02 direct USDe redemption requires KYC/AML whitelist; no synchronized CEX book exists. The Dune low price is an aggregate executed row, not verified executable depth. F02-D is INEXEQUÍVEL on evidence; ERC-4626 cohort and F03 exposure matrix remain inconclusive/not tested.
- Frozen O04 remains NO-EDGE (0/62 complete outcomes hit the +1% label; paired excess +0.119bp, CI crosses zero; assumed costs negative before gas). F01-A/C/D unresolved; F01-B event depth source-blocked.
- Full economic table and caveats are in `ECONOMIC_CLOSEOUT_CHECKPOINT_009.md`; raw call ledger stays private in Drive.
