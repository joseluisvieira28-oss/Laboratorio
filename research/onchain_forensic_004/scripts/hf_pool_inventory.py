#!/usr/bin/env python3
"""Reproducible structural inventory of the two HF USDC/USDT Uniswap V3 pools.

No price outcome labels or trading PnL are computed here. Reads only the
pinned dataset; verifies raw SHA-256 before selecting exact pool addresses.
Requires pyarrow and pandas.
"""
from __future__ import annotations
import argparse, hashlib, json
from pathlib import Path
import pyarrow.parquet as pq

EXPECTED_SHA256 = "7132307bebad20a694e0cbb6a96cd9eae54871f668b69c6efaa8c3cec0e9575f"
POOLS = {
    "0x3416cf6c708da44db2624d63ea0aaef7113527c6": {"fee_tier": 100, "fee": "0.01%"},
    "0x7858e59e0c01ea06df3af3d20ac7b0003275d4bf": {"fee_tier": 500, "fee": "0.05%"},
}
COLUMNS = [
    "datetime_utc", "block_number", "pool_address", "trading_pair", "fee_tier",
    "tickIdx", "liquidityActive", "totalValueLockedToken0",
    "totalValueLockedToken1", "isCurrentTick", "cross_tick",
    "sqrt_price_x96", "token0_decimals", "token1_decimals",
]

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("parquet", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    digest = sha256(args.parquet)
    if digest != EXPECTED_SHA256:
        raise SystemExit(f"SHA256 mismatch: got {digest}, expected {EXPECTED_SHA256}")
    pf = pq.ParquetFile(args.parquet)
    table = pq.read_table(
        args.parquet, columns=COLUMNS,
        filters=[("pool_address", "in", list(POOLS))],
    )
    df = table.to_pandas()
    reports = []
    for address, cfg in POOLS.items():
        pool = df[df.pool_address == address].copy()
        if pool.empty:
            reports.append({"pool_address": address, **cfg, "present": False})
            continue
        pool["datetime_utc"] = pool.datetime_utc.astype("datetime64[ns]")
        grouped = pool.groupby(["datetime_utc", "block_number"], sort=True)
        current_counts = grouped.isCurrentTick.sum()
        active_counts = grouped.liquidityActive.apply(
            lambda x: sum(int(v) > 0 for v in x)
        )
        liquidity_at_cross = grouped.apply(
            lambda x: next((int(r.liquidityActive) for r in x.itertuples()
                            if r.isCurrentTick), None),
            include_groups=False,
        )
        times = sorted(pool.datetime_utc.unique())
        blocks = sorted(pool.block_number.unique())
        reports.append({
            "pool_address": address,
            **cfg,
            "present": True,
            "rows": int(len(pool)),
            "snapshots": int(grouped.ngroups),
            "unique_timestamps": int(pool.datetime_utc.nunique()),
            "unique_blocks": int(pool.block_number.nunique()),
            "first_timestamp_utc": str(min(times)),
            "last_timestamp_utc": str(max(times)),
            "first_block": int(min(blocks)),
            "last_block": int(max(blocks)),
            "tick_rows_per_snapshot_min": int(grouped.size().min()),
            "tick_rows_per_snapshot_median": float(grouped.size().median()),
            "tick_rows_per_snapshot_max": int(grouped.size().max()),
            "nonzero_tick_rows_min": int(active_counts.min()),
            "nonzero_tick_rows_median": float(active_counts.median()),
            "nonzero_tick_rows_max": int(active_counts.max()),
            "snapshots_with_exactly_one_current_tick": int((current_counts == 1).sum()),
            "snapshots_with_zero_or_multiple_current_ticks": int((current_counts != 1).sum()),
            "liquidity_at_cross_distinct_values": int(liquidity_at_cross.nunique(dropna=True)),
            "missing_liquidity_at_cross_snapshots": int(liquidity_at_cross.isna().sum()),
            "reported_tvl_token0_sum_min": float(grouped.totalValueLockedToken0.sum().min()),
            "reported_tvl_token0_sum_median": float(grouped.totalValueLockedToken0.sum().median()),
            "reported_tvl_token1_sum_min": float(grouped.totalValueLockedToken1.sum().min()),
            "reported_tvl_token1_sum_median": float(grouped.totalValueLockedToken1.sum().median()),
            "decimals": [int(pool.token0_decimals.iloc[0]), int(pool.token1_decimals.iloc[0])],
            "note": "Reported range-TVL sums and current-tick liquidity are structural diagnostics, not executable depth or a Mint/Burn cash-flow ledger.",
        })
    result = {
        "dataset_sha256": digest,
        "dataset_bytes": args.parquet.stat().st_size,
        "dataset_rows": int(pf.metadata.num_rows),
        "parquet_row_groups": int(pf.num_row_groups),
        "selected_pool_rows": int(len(df)),
        "selected_pool_reports": reports,
        "interpretation_limit": "Hourly last-block snapshots cannot establish minute-level fills, event causality, or independent economic profitability.",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
