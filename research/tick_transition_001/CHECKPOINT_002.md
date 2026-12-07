# Checkpoint 002 — 2026-12-02
Frozen protocol and 98-row manifest recovered verbatim from PR #415. No 2026 market outcomes opened. Pilot unchanged: CGPTUSDT/CVCUSDT/DOLOUSDT, 2025-12-18, 03–06 UTC.
## Observed transport receipts
- Local GET https://api.cryptohftdata.com/symbols?exchange=binance_spot&data_type=orderbook: curl exit 6, Could not resolve host, HTTP 000, 0 bytes.
- Local GET https://data.binance.vision/data/spot/daily/aggTrades/CGPTUSDT/CGPTUSDT-aggTrades-2025-12-18.zip.CHECKSUM: curl exit 6, Could not resolve host, HTTP 000, 0 bytes.
- Web reader attempts for symbols/trades, symbols/orderbook, CGPT orderbook file, Binance archive index/checksum returned inaccessible; not HTTP status from origin.
- Official documentation confirms endpoint and filename syntax, not file availability.
## Public runner
Commit cdb6dd49b94d80a5b4d08519815d252a461d83f9 adds isolated branch push-only workflow; read-only contents permission, standard ubuntu runner, no credentials, 15-minute limit. Two queries for push runs on this SHA returned an empty array. Execution NOT confirmed. Probe checks only bytes and magic; even success would not prove schema/sequence/snapshot completeness or economic execution. Raw data not retained by current probe.
## Exact fee-only hurdle (illustrative, not price observations)
For quantity q, entry price E, exit price X, quote-denominated entry/exit fees f_e/f_x, net = q[X(1-f_x)-E(1+f_e)]. Break-even X/E-1=(f_e+f_x)/(1-f_x).
Equal fees per side 10/20/40 bps imply minimum gross movement 20.0200/40.0802/80.3213 bps respectively before depth/slippage, inventory, FX and any fixed costs. These are frozen stress scenarios, not verified exchange fee schedules. A one-tick priority improvement is not a guaranteed spread capture.
## Verdict
SOURCE_RUNTIME_BLOCKED / RUN_NOT_CONFIRMED. 0 new market bytes; 0 reconstructed books; 0 valid rule activation timestamps; 0 economic trials; PnL/duration/capacity undefined. No live trading, payments, subscriptions, merge or changes to unrelated workflows. Next evidence must be actual receipt, independently checked L2 and causal rule clock; preserve the date-cluster sample gate.
