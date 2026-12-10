import bisect
import collections
import datetime as dt
import hashlib
import io
import json
import math
import os
from pathlib import Path
import shutil
import sys
import tempfile
import zipfile

import pyarrow.compute as pc
import pyarrow.parquet as pq

from source import RangeReader, request, inventory, BASE, DS, REV

MINUTE = 60_000
COINS = ("BTC", "ETH")
SIZES = (100, 500, 1000)
HORIZONS = (1, 5, 15, 30, 60, 120, 240)
STRATEGIES = ("primary", "close_short", "dip", "momentum", "reversion", "long", "cash")
OUT = Path("results")
COLS = ["timestamp", "coin", "side", "direction", "price", "size", "crossed",
        "is_liquidation", "liquidation_method", "trade_id", "tx_hash", "order_id", "address"]


def timestamp(value):
    return int(value.timestamp() * 1000)


def utc(ms):
    return dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc)


def hash_file(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def stream_file(url, path):
    with request(url) as response, path.open("wb") as handle:
        shutil.copyfileobj(response, handle)


def suffix_index(rows):
    return {x["path"][-18:-8]: x for x in rows}


class MarketSources:
    def __init__(self, root):
        self.index = {name: suffix_index(json.loads((root / f"{name}.json").read_text()))
                      for name in ("candles_1m", "orderbooks_perps", "fills_perp_hyperliquid")}
        self.receipts = {}
        self.dir = tempfile.TemporaryDirectory()
        self.prices = functools_cache(self.prices)
        self.fx_month = functools_cache(self.fx_month)

    def prices(self, name, date):
        item = self.index[name][date]
        path = Path(self.dir.name) / f"{name}-{date}.parquet"
        stream_file(f"{BASE}/datasets/{DS}/resolve/{REV}/{item['path']}?download=true", path)
        digest = hash_file(path)
        expected = item.get("lfs", {}).get("oid") or item.get("lfs", {}).get("sha256")
        if not expected or digest != expected or path.stat().st_size != item["size"]:
            raise ValueError(f"Invalid Parquet integrity {name} {date} expected {expected}")
        self.receipts[f"{name}/{date}"] = {"sha256": digest, "path": item["path"], "bytes": item["size"]}
        if name == "candles_1m":
            cols = ["minute", "coin", "open", "high", "low", "close"]
        else:
            cols = ["time", "block_time_ms", "coin", "bids", "asks"]
        table = pq.read_table(path, columns=cols, filters=[("coin", "in", list(COINS)), ("dex", "=", "hyperliquid")])
        path.unlink()
        records = collections.defaultdict(list)
        key = cols[0]
        for row in table.to_pylist():
            records[row["coin"]].append((timestamp(row[key]), row))
        return {coin: sorted(rows, key=lambda x: x[0]) for coin, rows in records.items()}

    def fx_month(self, month):
        base = "https://data.binance.vision/data/spot/monthly/klines/USDCUSDT/1d/"
        url = base + f"USDCUSDT-1d-{month}.zip"
        with request(url + ".CHECKSUM") as response:
            expected = response.read(2048).decode().split()[0]
        with request(url) as response:
            raw = response.read()
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError("FX archive checksum mismatch")
        self.receipts[f"fx/{month}"] = {"sha256": expected, "bytes": len(raw), "url": url}
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            rows = z.read(z.namelist()[0]).decode().splitlines()
        return {int(r[0]) // (1000 if len(r[0]) > 13 else 1): float(r[4])
                for line in rows if (r := line.split(","))[0].isdigit()}

    def fx(self, t):
        prior = utc(t).replace(hour=0, minute=0, second=0, microsecond=0) - dt.timedelta(days=1)
        return self.fx_month(prior.strftime("%Y-%m"))[timestamp(prior)]

    def fills(self, date, events):
        item = self.index["fills_perp_hyperliquid"][date]
        remote = RangeReader(item["path"], item["size"])
        pf = pq.ParquetFile(remote)
        idx = pf.schema_arrow.get_field_index("timestamp")
        tranges = [(e["time"] - 5 * MINUTE, e["time"] + 5 * MINUTE) for e in events]
        active_groups = []
        for i in range(pf.metadata.num_row_groups):
            stats = pf.metadata.row_group(i).column(idx).statistics
            if not stats or not stats.has_min_max or any(
                timestamp(stats.min) < hi and timestamp(stats.max) >= lo for lo, hi in tranges
            ):
                active_groups.append(i)
        absent = sorted(set(COLS) - set(pf.schema_arrow.names))
        if absent:
            raise ValueError(f"Missing fill fields: {absent}")
        result = {e["id"]: [] for e in events}
        for i in active_groups:
            table = pf.read_row_group(i, columns=COLS, use_threads=False)
            for e in events:
                lo, hi = utc(e["time"] - 5 * MINUTE), utc(e["time"] + 5 * MINUTE)
                use = pc.and_(pc.equal(table["coin"], e["coin"]),
                              pc.and_(pc.greater_equal(table["timestamp"], lo), pc.less(table["timestamp"], hi)))
                result[e["id"]].extend(table.filter(use).to_pylist())
        self.receipts[f"fills/{date}"] = {"path": item["path"], "immutable_revision": REV,
                                         "source_lfs": item.get("lfs"), "row_groups": active_groups,
                                         "range_bytes": remote.read_bytes,
                                         "range_sha256": getattr(remote, "digests", [])}
        return result


def functools_cache(method):
    from functools import lru_cache
    return lru_cache(maxsize=6)(method)


def normalized_fills(rows, t):
    bins = [collections.Counter() for _ in range(10)]
    liqs = {(x["trade_id"], x["tx_hash"]) for x in rows
            if x["is_liquidation"] or x["liquidation_method"] in ("market", "backstop")}
    if any(trade is None or not tx for trade, tx in liqs):
        raise ValueError("Liquidation ID missing")
    seen = set()
    for row in rows:
        trade = row["trade_id"], row["tx_hash"]
        side = row["side"].lower()
        direction = row["direction"].lower()
        actual = row["is_liquidation"] or row["liquidation_method"] in ("market", "backstop")
        if side not in ("buy", "sell") or trade[0] is None or not trade[1]:
            raise ValueError("Fill direction or ID missing")
        key = trade, row["order_id"], row["address"], row["timestamp"], side
        if key in seen:
            continue
        seen.add(key)
        bucket = (timestamp(row["timestamp"]) - t) // MINUTE + 5
        cell = bins[bucket]
        value = float(row["price"] * row["size"])
        if actual and row["liquidation_method"] == "backstop":
            if direction.startswith("liquidated") or direction.startswith("close"):
                cell["backstop_long" if direction.endswith("long") else "backstop_short"] += value
        if not row["crossed"]:
            continue
        if actual and row["liquidation_method"] == "market":
            if side == "sell" and direction.endswith("long"):
                cell["market_long_sell"] += value
            if side == "buy" and direction.endswith("short"):
                cell["market_short_buy"] += value
        if trade in liqs:
            continue
        cell["cvd"] += value if side == "buy" else -value
        if side == "buy" and direction in ("open long", "close short"):
            cell[direction] += value
        if " > " in direction:
            cell["flip"] += value
    pre = sum(x["market_long_sell"] for x in bins[:5])
    post = sum(x["market_long_sell"] for x in bins[5:])
    levels = []
    for bar in bins[5:]:
        levels.append((levels[-1] if levels else 0) + bar["cvd"])
    pairs = list(zip(bins[5:], bins[6:]))
    def dominates(a, b):
        return any(x[a] > 0 and y[a] > 0 and x[a] + y[a] > x[b] + y[b] for x, y in pairs)
    return {"exhaustion": pre > 0 and post <= pre / 2, "cvd_valid": levels[-1] > min(levels[:-1])
            and sum(x["cvd"] > 0 for x in bins[-3:]) >= 2,
            "open_long": dominates("open long", "close short"),
            "close_short": dominates("close short", "open long"),
            "bins": bins, "liquidated_ids_excluded": len(liqs)}


def candle_signals(rows, t):
    minutes = {}
    for ms, r in rows:
        if t - 5 * MINUTE <= ms < t + 5 * MINUTE:
            if ms in minutes:
                raise ValueError("Duplicate venue minute")
            minutes[ms] = r
    if set(minutes) != set(range(t - 5 * MINUTE, t + 5 * MINUTE, MINUTE)):
        raise ValueError("Missing exact candle minutes")
    close = float(minutes[t + 4 * MINUTE]["close"])
    anchor = float(minutes[t - MINUTE]["close"])
    low = float(min(row["low"] for row in minutes.values()))
    impulse = (close / anchor - 1) * 10_000
    return {"price_confirmed": 0 <= (close / low - 1) * 10_000 <= 25,
            "dip": int(impulse <= -25), "momentum": int(impulse > 0) - int(impulse < 0),
            "impulse_bps": impulse}


def checked_book(ms, row):
    if abs(int(row["block_time_ms"]) - ms) > 2000:
        return None
    bids = [(float(lvl["px"]), float(lvl["sz"])) for lvl in row["bids"]]
    asks = [(float(lvl["px"]), float(lvl["sz"])) for lvl in row["asks"]]
    if not bids or not asks or bids[0][0] >= asks[0][0]:
        return None
    for side, sign in ((bids, -1), (asks, 1)):
        if not all(px > 0 and size > 0 and math.isfinite(px) and math.isfinite(size) for px, size in side):
            return None
        if any((y[0] - x[0]) * sign <= 0 for x, y in zip(side, side[1:])):
            return None
    return (ms, bids, asks)


def sweep(levels, amount, quote=False):
    total, qty = 0.0, 0.0
    for px, size in levels:
        take = min(size / 2, amount / px if quote else amount)
        qty += take
        total += take * px
        amount -= take * px if quote else take
        if amount < 1e-8:
            return total, qty
    return None


def trade(side, capital, precision, entry, exit):
    entry_side = entry[2] if side > 0 else entry[1]
    exit_side = exit[1] if side > 0 else exit[2]
    initial = sweep(entry_side, capital, quote=True)
    if not initial:
        return None
    lots = math.floor(initial[1] * precision + 1e-9) / precision
    p0, p1 = sweep(entry_side, lots), sweep(exit_side, lots)
    if not p0 or not p1 or p0[0] < 10 or p1[0] < 10:
        return None
    entry_mid, exit_mid = ((x[1][0][0] + x[2][0][0]) / 2 for x in (entry, exit))
    raw = side * (p1[0] - p0[0]) / capital * 10_000
    reference = side * (exit_mid - entry_mid) * lots / capital * 10_000
    fees = (p0[0] + p1[0]) * 4.5 / capital
    cost = reference - raw + fees
    return {"net": {str(floor): reference - max(floor, cost) for floor in (19, 30, 50)},
            "book_net_bps": raw - fees, "book_and_fee_bps": cost, "mid_bps": reference,
            "participation": [p0[0] / sum(px * size for px, size in entry_side),
                              p1[0] / sum(px * size for px, size in exit_side)]}


def simulate(e, candle, features, source):
    t, coin = e["time"], e["coin"]
    day = utc(t).date()
    candidates = (features["exhaustion"] and features["cvd_valid"] and candle["price_confirmed"])
    flags = {"primary": int(candidates and features["open_long"]),
             "close_short": int(candidates and features["close_short"] and not features["open_long"]),
             "dip": candle["dip"], "momentum": candle["momentum"], "reversion": -candle["momentum"],
             "long": 1, "cash": 0}
    quote = None
    fx_error = None
    try:
        quote = source.fx(t)
    except (OSError, KeyError, ValueError) as error:
        fx_error = str(error)
    book_rows = list(source.prices("orderbooks_perps", day.isoformat()).get(coin, []))
    if utc(t + 249 * MINUTE).date() != day and utc(t + 249 * MINUTE).date().isoformat() in source.index["orderbooks_perps"]:
        next_day = (day + dt.timedelta(days=1)).isoformat()
        if next_day in source.index["orderbooks_perps"]:
            book_rows += source.prices("orderbooks_perps", next_day).get(coin, [])
    times = [x[0] for x in book_rows]
    def observed(cut):
        i = bisect.bisect_left(times, cut)
        if i >= len(times) or times[i] - cut > MINUTE:
            return None
        return next((x for ms, row in book_rows[i:] if ms <= cut + MINUTE and (x := checked_book(ms, row))), None)
    results = {}
    if quote is None or not (0.90 <= quote <= 1.10):
        return {"flags": flags, "fx_error": fx_error, "cases": {}}
    for delay in (60_000, 120_000):
        entry = observed(t + 5 * MINUTE + delay)
        for horizon in HORIZONS if delay == 60_000 else (15,):
            case = f"{delay // 1000}/{horizon}"
            exit = observed(entry[0] + horizon * MINUTE) if entry else None
            if entry is None or exit is None:
                results[case] = {"blocked": "NO_VALID_BOOK"}
            elif entry[0] // 3_600_000 != exit[0] // 3_600_000:
                results[case] = {"blocked": "FUNDING_ORACLE_UNVERIFIED"}
            else:
                direction = {}
                for side in (-1, 1):
                    direction[str(side)] = {str(size): trade(side, size / quote, 100000 if coin == "BTC" else 10000, entry, exit)
                                            for size in SIZES}
                results[case] = {"entry": entry[0], "exit": exit[0], "execution": direction}
    return {"flags": flags, "fx_usdt_per_usdc": quote, "cases": results}


def schedule(manifest):
    clusters = manifest["clusters"]
    expected = [sum(e["asset"] == coin for c in clusters for e in c["events"]) for coin in COINS]
    if len(clusters) != 654 or expected != [606, 488]:
        raise ValueError("Census count mismatch")
    splits = [timestamp(dt.datetime.fromisoformat(clusters[i]["first_time"])) for i in (327, 490)]
    by_day = collections.defaultdict(list)
    exclusions = collections.Counter()
    for index, c in enumerate(clusters):
        split = "discovery" if index < 327 else "validation" if index < 490 else "holdout"
        for e in c["events"]:
            t = timestamp(dt.datetime.fromisoformat(e["time"]))
            if any(abs(t - x) < 240 * MINUTE for x in splits):
                exclusions["split_buffer"] += 1
            elif utc(t - 5 * MINUTE).date() != utc(t + 5 * MINUTE - 1).date():
                exclusions["midnight"] += 1
            else:
                by_day[utc(t).date().isoformat()].append({"id": c["cluster_id"] + "/" + e["asset"],
                   "cluster": c["cluster_id"], "coin": e["asset"], "split": split, "time": t})
    return by_day, exclusions


def main():
    index, total = map(int, sys.argv[1:3])
    inputs = Path("inputs")
    manifest = json.loads((inputs / "census" / "episode_census_receipt.json").read_text())
    dates, exclusions = schedule(manifest)
    source = MarketSources(inputs / "metadata")
    OUT.mkdir(exist_ok=True)
    for date in sorted(dates)[index::total]:
        events = dates[date]
        records = []
        counts = collections.Counter()
        try:
            rows = source.fills(date, events)
            candles = source.prices("candles_1m", date)
            for e in events:
                try:
                    feature = normalized_fills(rows[e["id"]], e["time"])
                    if not rows[e["id"]]:
                        raise ValueError("Empty fill window")
                    confirmation = candle_signals(candles.get(e["coin"], []), e["time"])
                    e.update(features=feature, candle=confirmation,
                             executable=simulate(e, confirmation, feature, source))
                    counts["ok"] += 1
                except (ValueError, OSError, KeyError, TypeError) as exc:
                    e.update(error=str(exc))
                    counts["event_error"] += 1
                records.append(e)
        except (ValueError, OSError, KeyError, RuntimeError) as exc:
            records = [dict(e, error=str(exc)) for e in events]
            counts["source_error"] = len(events)
        (OUT / f"events_{date}.json").write_text(json.dumps(records))
        (OUT / f"receipts_{index}.json").write_text(json.dumps(source.receipts, indent=2))
        (OUT / f"excluded_{index}.json").write_text(json.dumps(exclusions))
        print(date, json.dumps(counts), flush=True)


if __name__ == "__main__":
    main()
