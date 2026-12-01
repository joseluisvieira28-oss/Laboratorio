# ONCHAIN-FORENSIC-DIAMANTE-004 — economic findings checkpoint (2026-11-30)

## Scope and decision status

This checkpoint records the completed conditional replay for F01 O04, a failed historical RPC quote attempt for the sole frozen O01 signal, and a source-based forensic reconstruction of the public Ethena October 10–11, 2025 account. It is not a full closeout of F02 ERC-4626, F03 direct exposure, or every required event-level gate. Those remain **INCONCLUSIVE / NOT TESTED**; do not interpret missing metrics as zero.

Prior PR #412 and #411 verdicts remain unchanged. This work does not reopen their rejected daily-alert or generic cross-asset contagion claims. No payment, trading, wallet, approval, transfer, or production change occurred.

## F01 O04 — frozen hourly diagnostic

Source: pinned QuantLet USDC/USDT hourly metrics; rules and sample selection in `F01_FREEZE.md`; outcome script `scripts/f01_signal_outcomes.py`; machine result `results/f01_signal_outcomes_002.json`.

- Frozen sample: 72 selected signal rows across two fee tiers; 62 complete entry/exit outcomes; 48 matched placebo pairs. Same USDC/USDT episode clusters are not independent incidents.
- Frozen label: at least 1% 24-hour USDC underperformance relative to USDT, evaluated as a price-index diagnostic.
- Observed qualifying labels: 0/62 (0%). This is not an event-level quote or a fill.
- Mean gross index relative return: -0.00386248% (-0.386 bp). Matched placebo: -0.00261454% (-0.261 bp). Paired excess: +0.00119367% (+0.119 bp).
- UTC-week cluster-bootstrap 95% interval for paired excess: -0.011502% to +0.012965% (-1.15 to +1.30 bp), includes zero. This interval is diagnostic only; 41 occupied weeks do not establish 41 independent economic events.
- Fixed pool fee plus assumed round-trip deterioration, before gas: mean -0.0574109% (base), -0.1574109% (adverse), -0.4574109% (severe). No historical bid/ask fills, gas, or realized CHF PnL are included.
- Ten of 72 selected rows lacked complete endpoints. The hourly index cannot resolve intrahour sequence or fillability.

**Decision:** NO-EDGE for the frozen O04 hourly price-index rule under this diagnostic. The result does not establish that every block-level depth/withdrawal mechanism is false. No incremental edge is demonstrated; no promotion.

## F01 O01 — historical quote execution gate

The frozen O01 rule generated one selected signal (2023-03-11 07:00 UTC). A single read-only historical Curve `get_dy` smoke quote at block 16,803,517 returned 87.26244 USDT for 100 USDC. This is one point-state quote, not a round trip.

The subsequent batch runner for entry/exit quotes at five CHF capital cases failed with HTTP 400 before producing any of the 20 planned quotes. The failure receipt is `receipts/curve_o01_batch_rpc_failure_001.json`. Therefore all capital, latency, slippage, fee-adjusted and gas-adjusted O01 metrics are **unavailable**. O01 is INEXEQUÍVEL on the evidence gathered, not a measured losing trade. O09 had zero frozen qualifying signals.

## F02 — USDe October 10–11, 2025 source reconstruction

Official Ethena governance materials report:

- Binance USDe/USDT reached 0.65; Bybit reached 0.92; major DEX pools remained around 0.99; reported redemptions were about $1.9B over Oct 10–11. These are issuer/governance-reported summary figures, not this investigation's reconstructed trades or simultaneous executable quotes.
- The detailed incident account says Binance was below 0.90 for 23 minutes, below 0.95 for 53 minutes, and below 0.99 for 86 minutes; it attributes the unusually deep Binance print primarily to an internal order-book-only price oracle. It reports about $790M on-chain USDe volume and no material Aave liquidation attributable to USDe/sUSDe, with approximately $19K and $28K respectively.
- There is an unresolved primary-source accounting inconsistency: the same detailed post says ~$1.2B was redeemed in its summary, then ~$1.9B across Oct 10–11 and ~$1.6B in one day. The October governance update repeats ~$1.9B. Until definitions/window/asset denomination are reconciled against transactions, "$1.9B" is a reported aggregate, not a verified cash-flow total.
- Binance's announcement places affected collateral depegs at 21:36–22:16 UTC and says compensation was based on the market price at 00:00 UTC on Oct 11 versus liquidation price. Binance said it would add redemption price to index weights and a minimum price threshold. The broader selloff and market lows began before the severe USDe collateral depeg.

This supports a **venue/oracle dislocation**, not a demonstrated deterioration in USDe recoverable value. The retrospective official summary establishes that CEX and DEX levels differed, but no second-by-second historical bid/ask depth, synchronized trade tape, user-specific withdrawal/deposit availability, or direct redemption eligibility has been reconstructed here. There is no defensible simultaneous fill sequence or net PnL for strategies A–D. Ordinary direct Ethena mint/redeem is gated to approved counterparties with KYC/KYB under the protocol's published access terms; public permissionless DEX acquisition is a distinct path.

**Decision:** no arbitrage edge demonstrated. For this known retrospective case, post-event transfer-dependent strategy D is INEXEQUÍVEL on timing evidence; A–C remain INCONCLUSIVE without books, timestamps, eligibility and fills; E (abstention) is the only evidence-safe choice. This is one known event, not a holdout.

## F03 direct protocol exposure

A defensible temporal exposure matrix, pre-event quantities, creditor priority, protocol-shareholder rights, and matched unexposed controls have not been assembled. Ethena's account of only ~$47K combined USDe/sUSDe Aave/Pendle liquidations is an issuer-reported outcome, not a causal F03 trading test. No co-ecosystem inference is used.

**Decision:** INCONCLUSIVE / NOT TESTED; no token-level tradeable claim or incremental edge established.

## Economic metrics by mechanism

| Mechanism | Independent events / normal periods | Executable opportunities, TP, FP, accuracy | Gross/net CHF, expectancy, PF, drawdown, CI, adjusted significance | Annual frequency/capacity, OOS, remove top 3, adverse cost, total capital and annual operating cost | Verdict |
|---|---|---|---|---|---|
| F01-A/D effective removal / simultaneous multi-pool deterioration | Not identified at independent-event level | Not reconstructed from LP principal events and event-level quotes | Unavailable | Unavailable | INCONCLUSIVE |
| F01-B/C depth disappearance / migration | HF tick window is 769 hourly snapshots in 33 days; insufficient for block/minute full period; QuantLet hourly active-liquidity outcome is a proxy | No actual fills; migration unresolved | O04 proxy summary above; no CHF result | Unavailable | NO-EDGE for frozen O04 proxy; mechanism still unresolved |
| F02-A/D recovery / CEX-DEX-rescue fragmentation | One known retrospective case; not holdout | No synchronized fill sequence; direct redemption permissioned | Unavailable; do not treat quoted extrema as fills | Unavailable | No edge demonstrated; A-C inconclusive, D infeasible, E abstain |
| F03-A/D direct financial exposure | No independent groups quantified | Not tested | Unavailable | Unavailable | INCONCLUSIVE |

No values are imputed for unavailable requested statistics. The five capital cases (100/250/500/1,000/5,000 CHF), latency grid, base/adverse/severe net PnL, execution failure rates, annual operations cost, multiple-hypothesis adjustment, >=30 independent-group threshold, and prospective gate have not been passed. No strategy qualifies for GO PROSPETIVO or DIAMANTE CANDIDATO.

## Adversarial conclusion

The clearest evidence so far is negative and bounded: the frozen O04 hourly index signal did not identify a >1% subsequent event in 62 complete rows, paired excess was near zero with a confidence interval spanning zero, and assumed pool/round-trip costs made the average diagnostic negative before gas. This is not proof of no block-level mechanism; it is enough to reject promotion of this tested rule.

The USDe case shows that a dramatic CEX print can reflect venue oracle and liquidation mechanics while DEX and redemption channels stay much closer to par. That difference is scientifically important, but the public summary alone does not establish that a trader could have captured it after costs and constraints.

**Current overall state: NO-GO for deployment or economic promotion.** Tested O04 proxy: NO-EDGE. O01 execution: INEXEQUÍVEL due source endpoint failure. F02 and F03: INCONCLUSIVE / NOT TESTED to economic standards. This checkpoint is an intermediate, source-backed result, not a claim that the full user-specified operation is complete.
