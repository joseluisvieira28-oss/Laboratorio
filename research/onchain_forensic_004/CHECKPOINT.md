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
