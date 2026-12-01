# F02 — Binance USDEUSDT aggregate-trade replay (2025-10-10)

## Source and reproducibility

Downloaded the official Binance public monthly spot `aggTrades` archive for USDEUSDT, October 2025. The archive is 4,105,806 bytes. Its SHA-256 `0fd1fd5d10524d545ab08a81e05243b73f5bc274e9746bfbdd97f3e2cb96149c` matches Binance's published `.CHECKSUM` file. Both files are persisted in Drive and referenced by file IDs in `receipts/usde_binance_aggtrades_001.json`. Reproducible parser: `scripts/usde_binance_aggtrades_event.py`; result: `results/usde_binance_aggtrades_event_001.json`.

The archive has 261,585 aggregate-trade rows for the month. The selected event window, 20:30–23:00 UTC, has 81,055 rows, 912.06 million USDe base volume and 835.04 million USDT quote notional. These are sums of executed prints in that narrow window, not directly comparable to broader reports of event-wide volume and not an executable strategy's capacity.

## Observed print

The lowest trade in this window was exactly 0.65 USDT at 2025-10-10 21:54:24.242962 UTC: aggregate-trade ID 190219, 55,726 USDe, 36,221.90 USDT notional. Binance's `buyer_is_maker=true` indicates the buyer was passive and the seller aggressive for this aggregate print. The observation therefore confirms the reported transaction price and side of flow. It does not imply 55,726 USDe remained available for a new participant; it is already executed volume, and a prospective buyer would have needed to provide/hold a bid and win queue priority.

Observed threshold intervals in this window:
- at or below 0.90: first 21:20:58.720615, last 21:58:05.124523 UTC; 19,157 rows, 266.90M USDe / 210.56M USDT notional.
- at or below 0.95: first 21:20:58.720615, last 22:16:34.553347 UTC; 38,968 rows, 459.99M USDe / 390.39M USDT notional.
- at or below 0.99: first 21:20:58.720615, last 22:54:44.071816 UTC; 69,284 rows, 743.11M USDe / 667.04M USDT notional.

These threshold spans are trade-print observations, not contiguous periods during which an executable bid or ask was available. The standalone 0.65 aggregate trade was one print; prices bounced widely within the same minute (21:54 minute low 0.65, high 0.9154).

## Economic interpretation and limitations

This validates the Binance 0.65 minimum as an executed print, with an exact timestamp and direction. It weakens the idea that the headline minimum itself was a stable, repeatedly accessible quote. It cannot answer whether a $100/$250/$500/$1,000/$5,000 order could have bought USDe at that level or later sold it at a contemporaneous DEX price.

This dataset has no historical L2 book snapshots/updates, no queue positions, and no synchronized Bybit or DEX quotes. AggTrade is spot execution data only; no CEX deposit/withdraw state, direct Ethena redemption eligibility, fees, gas, conversion, or transfer timing is encoded. Do not convert the 0.65 trade into a modeled fill or a positive PnL. A further market-data archive might show additional prints, but without synchronized depth and transfer eligibility, the tradeability gate remains unmet.

**Gate result:** the event price is verified; executable cross-venue arbitrage remains unproven. F02 A–C remain INCONCLUSIVE; post-event transfer strategy D remains unproven/infeasible from available timing evidence; E abstention remains the defensible historical decision. This single known event is not an independent holdout.
