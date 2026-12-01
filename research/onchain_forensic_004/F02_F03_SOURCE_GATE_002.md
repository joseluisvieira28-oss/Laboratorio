# F02 / F03 source and execution gate — 1 Dec 2026

## F02 — USDe market price versus protocol redemption

The official Ethena terms and FAQ state that direct mint/redeem access is restricted to addresses whitelisted after KYC/AML (and in the current product overview, KYC/KYB for approved market-making counterparties). Holding USDe or buying it on a secondary venue does not itself confer direct redemption rights. Therefore, a retail operator cannot assume protocol redemption is an available exit leg; pre-existing eligibility and accepted asset/custody rails are required.

The Oct 10–11 governance analysis says DEX prices stayed around $0.99 on average across monitored pools, while centralized venues printed deeper outliers. It also states ~$0.79B onchain volume versus $2.6B on CEX. Those are analyst aggregates, not an executable bid/ask history, and they do not establish that an individual could cross the markets.

The public Dune query result #9163795 provides six aggregate bucket rows. Its USDe slice comprises 780 `dex.trades` records; summed row-level bought amount is 198,280,891.17 USDe and summed `edge_vs_par` is 252,650.40. These are **not** a deduplicated trade count or profit estimate. It filters by symbols, does not select contract/pool/transaction IDs, and reports executed trades, not resting depth. Two rows below $0.90 total 70,095.72 USDe bought, with a minimum row price 0.744155 during 21:42:35–21:42:59 UTC. The Dune result and SQL cannot establish the token contract or remove route hops from the published aggregate. No raw transaction table was recovered.

CryptoHFTData independently provided only one hour of Bybit trades and an unseeded orderbook. Bybit had 4,747 unique trades and the 0.9207 minimum consisted of two 2.18-USDe executions at 21:28:20.515. The book has no snapshot/reset and lacks prior-hour files; its published update sequencing is not safe to replay. The other ten requested venue/hour/type files returned 404, including Binance Spot. Existing Binance aggTrades independently verify its 0.65 print at 21:54:24.242962, but prints are already executed volume. These lows are not contemporaneous: Bybit’s print minimum precedes Binance’s by 26m03.7s; the Dune aggregate’s 0.744 row precedes Binance’s minimum by about 11m49s. No synchronized bid/ask depth exists for a five-capital simulation.

### F02 conclusion

- A/B/C (market inventory distributed or prefunded): **INEXEQUÍVEL on validated depth evidence**; no reliable synchronized CEX books. The observed trade tape cannot substitute for book depth.
- D (transfer after signal and protocol redemption): **INEXEQUÍVEL for a non-whitelisted holder**; direct Ethena redemption requires onboarding/KYC and cannot be assumed to settle during a flash window. Withdrawal/deposit status and user-level route were not historically reconstructed.
- E (abstention): is the only defensible action in this retrospective data set.
- F02-D execution edge: **NO-GO / no demonstrated executable arbitrage**. A historical print spread is not PnL.

## Redemption number reconciliation

Ethena governance’s BlockworksAdvisory post itself reports ~$1.2B in the executive summary, ~$1.9B in the Oct 10–11 body, and ~$1.6B for a single day in the conclusion, without a common definition or published bridge. A separate day-end supply reconstruction reports a net fall of 1,592.56M USDe on Oct 11 (11.14%), which is consistent with rounding to ~$1.6B but measures **net supply change**, not gross redemptions processed. Gross redemptions can differ when mints offset burns or when the chosen time window differs. Hence $1.2B and $1.9B remain un-reconciled reported gross-flow estimates; no exact onchain gross redemption total is asserted.

## ERC-4626 and Morpho source gate

Morpho’s official Vault V2 documentation says the ERC-4626 `maxDeposit/maxMint/maxWithdraw/maxRedeem` functions return zero by design; current withdrawable amounts instead depend on idle assets and liquidity-adapter capacity, and some exits may require force-deallocation. A generic `previewRedeem` or `maxRedeem` output is not sufficient evidence of instantly recoverable value.

Yearn V3 exposes ERC-4626 preview/convert interfaces, while actual withdraw limits can depend on strategy queues and loss handling. No specific eligible vault contract, historically observed secondary market, or block-by-block redemption series was frozen and validated in this checkpoint. Therefore F02-A/B for Yearn/Morpho remain **SOURCE_BLOCKED / NOT TESTED economically**, rather than a positive or negative strategy result.

## F03 direct financial exposure

The governance analysis reports approximately $47K in USDe/sUSDe liquidations across Aave/Pendle during a much larger reported liquidation event, and says DEX prices remained near $0.99 on average. This is evidence against a large observed liquidation cascade through those reported venues in that window, but it is not a complete protocol exposure matrix: no pre-event per-market collateral/debt snapshots, ownership rights, recovery priority, or matched no-exposure control were obtained. F03-A/D remains **INCONCLUSIVE / NOT TESTED economically**.

## Scope discipline and decision

No address-verified DEX swap replay, CEX book replay, direct redemption eligibility, ERC-4626 event sample, or F03 holdout exists. The Oct 2025 episode is retrospective and cannot serve as an independent holdout. Keep all pre-existing NO-GO verdicts. No promotion, prospective GO or “diamond candidate” is justified.
