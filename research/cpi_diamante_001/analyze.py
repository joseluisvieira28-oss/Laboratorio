import bisect
import collections
import gzip
import hashlib
import json
import math
import statistics
import sys
from datetime import datetime
from pathlib import Path

EVENT = int(datetime.fromisoformat("2026-12-10T13:30:00+00:00").timestamp()) * 10**9
SECOND = 10**9
POINTS = {"baseline": -300, **{f"T+{m}": 60 * m for m in (1, 5, 15, 30, 60, 120)}}
NOTIONALS = (100, 500, 1000)
SPOT_TAKER = 0.001
ADDED_SLIPPAGE = 0.0001
MAX_AGE = 2 * SECOND
MIN_DELAY = SECOND // 2


def age_summary(values):
    if not values:
        return None
    values = sorted(values)
    return {"n": len(values), "median_ms": statistics.median(values),
            "p95_ms": values[math.ceil(len(values) * .95) - 1], "minimum_ms": values[0]}


def book(payload, source):
    if source == "binance_spot":
        return payload["bids"], payload["asks"]
    if source == "binance_um_book":
        return payload["b"], payload["a"]
    return tuple([(row["px"], row["sz"]) for row in side] for side in payload["levels"])


def mid(levels):
    return (float(levels[0][0][0]) + float(levels[1][0][0])) / 2


def sweep(levels, amount, by_quote):
    base = quote = 0.0
    for raw_px, raw_qty in levels:
        px, qty = float(raw_px), float(raw_qty)
        take = min(qty, amount / px if by_quote else amount)
        base += take
        quote += take * px
        amount -= take * px if by_quote else take
        if amount <= 1e-8:
            return base, quote
    return None


def last_at(timestamps, observations, cutoff):
    index = bisect.bisect_right(timestamps, cutoff) - 1
    if index >= 0 and cutoff - timestamps[index] <= MAX_AGE:
        return observations[index]


def after(timestamps, observations, cutoff):
    index = bisect.bisect_left(timestamps, cutoff)
    if index < len(timestamps) and timestamps[index] - cutoff <= MAX_AGE:
        return observations[index]


def evaluate(venue, observations, timings):
    observations.sort(key=lambda row: row[0])
    timestamps = [row[0] for row in observations]
    rows = {key: last_at(timestamps, observations, EVENT + offset * SECOND) for key, offset in POINTS.items()}
    baseline = rows["baseline"]
    ref = mid(baseline[1]) if baseline else None
    samples = {}
    for key, data in rows.items():
        if data is not None:
            at, levels = data
            value = mid(levels)
            samples[key] = {"receipt_utc_ns": at, "mid": value, "spread_bps":
                            (float(levels[1][0][0]) - float(levels[0][0][0])) / value * 1e4,
                            "return_bps": (value / ref - 1) * 1e4 if ref else None}
    r5 = samples.get("T+5", {}).get("return_bps")
    r60 = samples.get("T+60", {}).get("return_bps")
    valid = r5 is not None and r60 is not None
    h01 = r5 * r60 > 0 and abs(r60) > abs(r5) if valid else None
    h02 = r5 * r60 < 0 if valid else None
    economics = []
    delay = max(MIN_DELAY, int(max(0, timings["p95_ms"]) * 1e6)) if timings else None
    if venue.startswith("binance_spot:") and r5 is not None and r5 > 0 and delay is not None:
        entry = after(timestamps, observations, EVENT + 300 * SECOND + delay)
        end = after(timestamps, observations, EVENT + 3600 * SECOND + delay)
        if entry and end:
            for capital in NOTIONALS:
                buy = sweep(entry[1][1], capital / (1 + SPOT_TAKER + ADDED_SLIPPAGE), True)
                sell = sweep(end[1][0], buy[0], False) if buy else None
                if sell:
                    proceeds = sell[1] * (1 - SPOT_TAKER - ADDED_SLIPPAGE)
                    economics.append({"capital_usdt": capital, "entry_receipt_ns": entry[0],
                                      "exit_receipt_ns": end[0], "base": buy[0],
                                      "entry_gross": buy[1], "exit_gross": sell[1],
                                      "entry_vwap": buy[1] / buy[0], "exit_vwap": sell[1] / sell[0],
                                      "round_trip_fees": SPOT_TAKER * (buy[1] + sell[1]),
                                      "slippage_reserve": ADDED_SLIPPAGE * (buy[1] + sell[1]),
                                      "net_usdt": proceeds - capital})
    return {"samples": samples, "H01": h01, "H02": h02, "H03": None, "H04": None,
            "delay_ns": delay, "shadow_ioc_spot": economics}


def run(folder, early):
    counts = collections.Counter()
    failure_counts = collections.Counter()
    books = collections.defaultdict(list)
    offsets = collections.defaultdict(list)
    aggregates = {}
    spans = {}
    hashes = {}
    expected_path = folder / "manifest.json"
    if early:
        early_header = json.loads((folder / "latest.json").read_text())
        expected = {early_header["latest_chunk"]: {"sha256": early_header["latest_sha256"]}}
    else:
        expected = json.loads(expected_path.read_text())
    for path in sorted(folder.glob("*.ndjson.gz")):
        with path.open("rb") as binary:
            digest = hashlib.file_digest(binary, "sha256").hexdigest()
        if digest != expected.get(path.name, {}).get("sha256"):
            raise ValueError("Unverified chunk: " + path.name)
        hashes[path.name] = digest
        with gzip.open(path, "rt") as handle:
            for line in handle:
                source, kind, received, payload = json.loads(line)
                if kind == "status":
                    if "error" in payload or "detail" in payload:
                        failure_counts[source] += 1
                    continue
                data = payload.get("data", payload)
                feed = payload.get("stream", payload.get("topic", payload.get("channel", source)))
                counts[f"{source}:{feed}"] += 1
                span = spans.setdefault(f"{source}:{feed}", [received, received])
                span[1] = received
                if source.startswith("binance") and "@" in feed:
                    coin, feed_name = feed.split("@", 1)
                    venue = f"{source}:{coin}"
                    if "depth20" in feed_name:
                        levels = book(data, source)
                        if all(levels):
                            books[venue].append((received, levels))
                    if feed_name == ("trade" if source == "binance_spot" else "aggTrade"):
                        if received <= EVENT and data.get("T"):
                            offsets[venue].append(received / 1e6 - data["T"])
                        if EVENT <= received <= EVENT + 7200 * SECOND:
                            identifier = data.get("t", data.get("a"))
                            cell = aggregates.setdefault(venue, {"ids": set(), "dup": 0, "minute": {}})
                            if identifier in cell["ids"]:
                                cell["dup"] += 1
                                continue
                            cell["ids"].add(identifier)
                            minute = str((received - EVENT) // (60 * SECOND))
                            bar = cell["minute"].setdefault(minute, {"count": 0, "qty": 0.0, "signed_qty": 0.0})
                            quantity = float(data["q"])
                            bar["count"] += 1
                            bar["qty"] += quantity
                            bar["signed_qty"] += -quantity if data["m"] else quantity
                if source == "hyperliquid" and feed == "l2Book":
                    venue = source + ":" + data["coin"]
                    levels = book(data, source)
                    if all(levels):
                        books[venue].append((received, levels))
                    if received <= EVENT and data.get("time"):
                        offsets[venue].append(received / 1e6 - data["time"])
    if set(hashes) != set(expected):
        raise ValueError("Missing manifest chunks")
    timing = {venue: age_summary(values) for venue, values in offsets.items()}
    summary = {"mode": "early" if early else "final", "counts": counts, "failure_counts": failure_counts,
               "spans_utc_ns": spans, "clock_offset_plus_transport": timing,
               "markets": {venue: evaluate(venue, rows, timing.get(venue)) for venue, rows in books.items()},
               "trade_flow_includes_liquidations": {key: {k: v for k, v in cell.items() if k != "ids"}
                                                    for key, cell in aggregates.items()},
               "verdict": "INCONCLUSIVO", "chunk_sha256": hashes}
    return summary


if __name__ == "__main__":
    result = run(Path(sys.argv[1]), sys.argv[2] == "early")
    Path("cpi-summary.json").write_text(json.dumps(result, indent=2))
    keys = ("mode", "counts", "failure_counts", "spans_utc_ns", "clock_offset_plus_transport", "markets", "verdict")
    print(json.dumps({key: result[key] for key in keys}, indent=2), flush=True)
