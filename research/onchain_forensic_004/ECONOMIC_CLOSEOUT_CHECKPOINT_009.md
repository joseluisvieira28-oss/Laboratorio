# ONCHAIN-FORENSIC-DIAMANTE-004 — economic closeout snapshot 009
Date: 2026-12-01 (UTC)
Branch: `research/onchain-forensic-diamante-004`; draft PR #414. No trades, payments, subscriptions, wallets, approvals, transfers, or production changes.

## Final verdict at this checkpoint

**Overall NO-GO for deployment, promotion, or prospective GO. No tested mechanism has demonstrated repeatable, causal, independently validated, executable net positive returns.**

The strongest numerical observation is one retrospective O01 Curve 3pool round-trip quote from March 2023. For USDT→USDC at the entry block and USDC→USDT 24 hours later, the historical state quotes imply +7.54% to +7.56% gross at a stable-parity CHF proxy. It is one known event, the quotes are not fills, and gas/friction diagnostics are negative below CHF 1,000 in base and below CHF 5,000 in adverse/severe cases. It is **INCONCLUSIVE / NOT PROMOTABLE**, not a strategy edge.

The strongest economic finding is that USDe’s direct primary redemption is permissioned. Ethena’s terms dated August 2025 require KYC/AML onboarding and whitelist status before a holder may redeem; a public-market buyer cannot simply buy a discounted USDe and redeem at par. The historical 0.65/0.92 prints do not establish an executable CEX/DEX arbitrage because synchronized L2, transfer status, and user eligibility were not recovered.

## Historical O01 Curve quote diagnostics

One frozen signal: 2023-03-11 07:00 UTC; observe/entry at 08:00; exit 2023-03-12 08:00. 22 individual public read-only RPC calls succeeded, including block headers and 20 amount/direction quotes; quote-block parent hashes match frozen hourly sample blocks. There is no transaction or fill.

| Capital | Quoted gross return, buy USDC | Gross CHF proxy | Net base CHF | Net adverse CHF | Net severe CHF |
|---:|---:|---:|---:|---:|---:|
| 100 | 7.561% | 7.56 | -58.05 | -89.36 | -135.36 |
| 250 | 7.560% | 18.90 | -46.71 | -78.17 | -124.62 |
| 500 | 7.560% | 37.80 | -27.82 | -59.52 | -106.72 |
| 1,000 | 7.558% | 75.58 | +9.96 | -22.24 | -70.94 |
| 5,000 | 7.544% | 377.18 | +311.56 | +275.36 | +214.66 |

Base/adverse/severe are modeled gas and frozen assumed friction scenarios; entry and exit block base fees were 310.403 and 18.048 gwei. The gas proxy uses the preceding ETH/USDT daily close. CHF conversion uses the 2023-03-10 ECB CHF/USD cross-rate and treats USDC/USDT at parity. This is not a live/achievable fill. Cost break-even notional for this one quote event is approximately CHF 868 base, CHF 1,298 adverse and CHF 1,995 severe; these thresholds do not imply opportunity frequency, capacity, fill probability, or annual profitability.

Reverse route (sell USDC at entry, buy back at exit) quote return is approximately −7.07% at all sizes. The episode was already a known stress case and is not an independent holdout. No significance, drawdown, annual frequency or repeatability statistic can be inferred from one event.

## USDe Oct 10–11, 2025

| Venue/source | Minimum | Time UTC | Evidence quality |
|---|---:|---|---|
| Binance Spot USDE/USDT | 0.6500 | 21:54:24.242962 | Raw official monthly aggTrades archive, previously checksum-verified; no repeated download |
| Bybit Spot USDE/USDT | 0.9207 | 21:28:20.515 | CryptoHFTData hour; two fills of 2.18 USDe each |
| Kraken USDE/USD | 0.9496 | 21:23 minute | Independent one-minute report; raw trades not recovered |
| KuCoin USDE/USDT | 0.9404 | 22:47 minute | Independent one-minute report; raw trades not recovered |

The minima are asynchronous. Bybit's minimum precedes Binance's by 26 minutes; KuCoin's follows it by almost 53 minutes. Binance event trades are executed volume, not resting liquidity. Bybit's historical order book could not be seeded or validated: previous-hour files are absent, the hour file has no snapshot/reset, and the provider documents a Bybit REST snapshot/update-ID correction under review. All requested Binance HFT data files and other Bybit hour files returned 404. Thus no contemporaneous L2, bid/ask depth, or five-capital fill replay exists. Deposit/withdraw status, fee tiers by account, withdrawal latency, partial fills, and user-specific exchange access were not verified.

### DEX result audit

The public Dune query #9163795 last ran 2026-11-20 and exposes aggregate `dex.trades` rows for Ethereum, 2025-10-10 20:30 through 2025-10-11 02:00. Its USDe slice reports 780 rows and a minimum row price of 0.744155 at 21:42:35–21:42:59; two rows below 0.90 represent 70,095.72 USDe bought in row units. The aggregate sums 198.281M USDe bought and $252.65K `edge_vs_par`, but those are **not** unique swap counts or PnL. The query filters token symbols, omits contract/pool/transaction IDs, and does not deduplicate route hops. It measures executed activity, not remaining depth. Contract verification and address-level route reconstruction remain SOURCE_BLOCKED.

### Redemptions and access

Ethena’s forum post reports approximately $1.2B in its executive summary, $1.9B processed Oct 10–11 in the body, and $1.6B for a single day in its conclusion; it publishes no common window or reconciliation. An independent day-end series records a net Oct 11 supply decrease of 1,592.56M USDe, consistent with rounded $1.6B but not equivalent to gross processed redemptions. The $1.2B and $1.9B gross-flow claims remain un-reconciled.

Official Ethena terms (last updated August 2025) require direct redemption users to clear KYC/AML and be whitelisted. Thus protocol redemption parity cannot be imputed to an unapproved secondary-market buyer. No direct-redeem eligibility or request settlement for any specific operator was demonstrated.

## Mechanism verdicts

| Family | Independent events / normal periods | Executable opportunities | Net economics and out-of-sample | Verdict |
|---|---|---|---|---|
| F01-A/C effective withdrawal / migration | Event-level Mint/Burn/Collect attribution and same-token cross-pool migration reconciliation incomplete | Not measured | Precision, FDR, PnL, confidence interval, annual frequency unavailable | INCONCLUSIVE |
| F01-B block/tick depth at 5–100 bp | Not reconstructed from the pinned hourly tick series; no block/minute depth curve or size-specific output in this checkpoint | None verified | Impact/slippage by size, fill rate and PnL unavailable | INCONCLUSIVE / NOT TESTED |\n| Frozen O04 benchmark (Uniswap active-liquidity rule) | 62 complete outcomes, 48 placebo pairs; 0/62 hit +1% USDC-underperformance label | No fill simulation | Mean signal index return -0.386 bp; placebo -0.261 bp; paired excess +0.119 bp; UTC-week bootstrap 95% CI [-1.15,+1.30] bp; assumed cost means -5.74/-15.74/-45.74 bp before gas. Hourly index diagnostic, not PnL. | NO-EDGE for frozen O04 rule |\n| F01-D simultaneous independent-pool confirmation | Not reconstructed; no concurrent multi-pool event cohort | None verified | No incremental precision, PnL or annual frequency | INCONCLUSIVE |
| O01 Curve 3pool signal | 1 event; no independent holdout; no adequate normal control sample | 10 direction/size quotes, 0 actual fills | Per-capital diagnostics above; no statistical significance, drawdown, repeatability, capacity or annual rate | INCONCLUSIVE / NOT PROMOTABLE |
| F02-A/B/C Yearn/Morpho ERC-4626 states | No specific historical vault cohort or block-by-block state series frozen/validated | No shares, secondary depth or eligible withdrawal demonstrated | Accounting-vs-redeemable value, fees, queue times, realized losses and net return unavailable | SOURCE_BLOCKED / NOT TESTED |
| F02-D cross-venue USDe / direct redemption | 1 retrospective incident; normal controls and independent events absent | 0 synchronized L2 executions; direct primary redeem not available without whitelist | No executable price, fill, net PnL, OOS, capacity or significance | INEXEQUÍVEL / NO-GO |
| F03-A/B/C/D direct protocol exposure | No complete pre-event exposure matrix or matched unexposed controls | No trade/hedge instrument with verified rights and timing | Exposure percentages, recovery priority, bad debt, net return and holdout unavailable. Governance report says ~$47K USDe/sUSDe liquidations across Aave/Pendle, not a full loss ledger. | INCONCLUSIVE / NOT TESTED |

## Required statistical/economic gates

The frozen O04 result remains a NO-EDGE for its tested hourly rule. O01 has one event, below the minimum 30 independent groups; leave-one-event-out, event bootstrap, holdout, multiple-test correction, false alert rates, annual frequency and drawdown are not estimable. No capital-size CEX/DEX simulation was valid, and no result survived an execution gate because synchronized executable depth is absent. No IA/model was built.

No metrics marked unavailable are treated as zero. PR #412's 3.31% precision (8 true positives / 242 alerts), 0.61% recall, 234 false positives and prior NO-GO verdicts remain unchanged. PR #411's Humanity Protocol concentration and failed ETH/BTC placebo also remain unchanged.

## Persisted evidence

- PR #414 branch artifacts: checkpoint, source manifest, O01 script/result/receipt, Dune aggregate snapshot, cross-venue minima receipt, F02/F03 source gate.
- Private Drive folder: [investigation folder](https://drive.google.com/drive/folders/1q7TZitjLBcwqBYCcMlGzv7GwO7RVnPdJ)
- Key private raw RPC ledger: `1jM_-dyDUcTKIab_cFJWWiuo-QtqZaLL8`; full O01 quote result: `1JcUrkcYbkRPkvy_Rul6VKhuQYCRwnJ1K`.
- Public source documents: [Dune query #9163795](https://dune.com/queries/9163795), [Ethena volatility analysis](https://gov.ethenafoundation.com/t/usde-analysis-during-the-oct-10th-11th-volatility-event/706), [Ethena USDe terms](https://docs.ethena.fi/resources/usde-terms-and-conditions), [Morpho Vault V2 liquidity docs](https://docs.morpho.org/developers/earn/tutorials/force-deallocate/).

## Final classification

No DIAMANTE CANDIDATO. No GO científico limitado or GO para observação prospetiva. **Overall: NO-GO for strategy deployment/promotion.** F01/O01 is one retrospective quote with a positive large-capital cost diagnostic but no repeatability; F02 market-to-redeem arbitrage is infeasible for an unwhitelisted trader and not reconstructed across CEX books; ERC-4626 and F03 do not have adequate historical samples. The principal discovery is that a protocol's nominal redemption value is not an executable recovery right for all holders. The principal economic result is that none of the tested hypotheses currently proves a causal, repeatable, after-cost return.
