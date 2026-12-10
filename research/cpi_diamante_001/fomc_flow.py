import csv
import datetime as dt
from decimal import Decimal
import json
from pathlib import Path

from closeout import fomc_oi

EVENT = int(dt.datetime.fromisoformat("2026-12-09T19:00:00+00:00").timestamp() * 1000)
PATH = Path("fomc")
CUTS = (-5, 0, 1, 5, 15, 30, 60, 120)


def summarize_volume(path):
    bars = [[0, Decimal(0), Decimal(0)] for _ in range(len(CUTS) - 1)]
    with path.open(newline="") as handle:
        for row in csv.reader(handle):
            if not row[5].isdecimal():
                continue
            ts = int(row[5])
            ts = ts // 1000 if ts >= 10**15 else ts
            for index, (low, high) in enumerate(zip(CUTS, CUTS[1:])):
                if EVENT + 60000 * low <= ts < EVENT + 60000 * high:
                    quantity = Decimal(row[2])
                    bars[index][0] += 1
                    bars[index][1] += quantity
                    bars[index][2] += -quantity if row[6].lower() == "true" else quantity
                    break
    return {f"{a} to {b} minutes": {"agg_records": count, "base_qty": str(qty),
                                          "taker_signed_base_qty": str(signed)}
            for a, b, (count, qty, signed) in zip(CUTS, CUTS[1:], bars)}


def main():
    evidence = {"open_interest": fomc_oi(PATH), "aggregated_volumes_including_any_unlabelled_liquidation": {}}
    for path in PATH.glob("vision_*_aggTrades_*.csv"):
        evidence["aggregated_volumes_including_any_unlabelled_liquidation"][path.stem] = summarize_volume(path)
    evidence["hyperliquid_funding"] = {p.stem: json.loads(p.read_text()) for p in PATH.glob("hyperliquid_funding_*.json")}
    raw = json.dumps(evidence, indent=2)
    Path("fomc-flow.json").write_text(raw, encoding="utf-8")
    print(raw, flush=True)


if __name__ == "__main__":
    main()
