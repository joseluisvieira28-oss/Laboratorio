"""Run the frozen FirstBasket historical diagnostics with Python 3.10+."""
import csv
import hashlib
import io
import json
import math
import random
import statistics as st
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZipFile

from fetch_btc import ROOT

HOUR = 3_600_000
DAY = 24 * HOUR
SYMBOLS = ("ETHUSDT", "SOLUSDT", "BNBUSDT")
ARCHIVE_SHA = "21615685e41e5ec0ac6f38307a7b15e6713d5fcb955e46c717b4e54c0ce243b8"
ARMS = {
    "V01": (("compression",), ()),
    "V02": (("compression", "compression_volume"), ("compression",)),
    "V03": (("pressure", "pressure_return"), ()),
    "V06": (("breadth",), ()),
    "V08": (
        ("compression", "volume", "pressure", "compression_volume", "triple"),
        ("compression", "volume", "pressure"),
    ),
}
BASE = ("return1", "return24", "range24", "sol", "bnb")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(path):
    require(hashlib.sha256(path.read_bytes()).hexdigest() == ARCHIVE_SHA, "Wrong archive")
    market = defaultdict(dict)
    files = set()
    with ZipFile(path) as archive:
        report = json.loads(archive.read("report.json"))
        for item in json.loads(archive.read("downloads.json")):
            url = item["url"]
            if "/klines/" not in url or "/1h/" not in url:
                continue
            symbol = url.split("/klines/")[1].split("/")[0]
            require(symbol in SYMBOLS, url)
            digest = item["sha256"]
            data = archive.read("raw/" + digest)
            require(hashlib.sha256(data).hexdigest() == digest
                    == item["checksum_text"].split()[0], url)
            files.add(url)
            with ZipFile(io.BytesIO(data)) as source:
                name, = source.namelist()
                rows = csv.reader(io.TextIOWrapper(source.open(name)))
                for row in rows:
                    if row[0] == "open_time":
                        continue
                    stamp, close_time = int(row[0]), int(row[6])
                    high, low, close, volume = map(float, row[2:6])
                    taker = float(row[9])
                    require(stamp % HOUR == 0 and close_time == stamp + HOUR - 1
                            and 0 < low <= close <= high and 0 <= taker <= volume, url)
                    bar = ((high - low) / close, close, volume, taker, close_time)
                    require(market[symbol].setdefault(stamp, bar) == bar, "Conflicting overlap")
        for symbol in SYMBOLS:
            normalized = json.loads(archive.read(symbol + "_normalized.json"))["bars"]
            require(len(market[symbol]) == len(normalized)
                    and set(market[symbol]) == {bar["t"] for bar in normalized}, symbol)
    return report, market, files


def load_btc(directory, market):
    manifest = {}
    btc = {}
    for path in sorted(directory.glob("BTCUSDT-1h-????-??.zip")):
        checksum = path.with_suffix(".zip.CHECKSUM").read_text().split()
        require(len(checksum) == 2 and checksum[1] == path.name, path.name)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        require(digest == checksum[0], path.name)
        manifest[ROOT + path.name] = digest
        with ZipFile(path) as archive:
            name, = archive.namelist()
            for row in csv.reader(io.TextIOWrapper(archive.open(name))):
                if row[0] == "open_time":
                    continue
                stamp, close_time, close = int(row[0]), int(row[6]), float(row[4])
                require(stamp not in btc and stamp % HOUR == 0 and close > 0
                        and close_time == stamp + HOUR - 1, path.name)
                btc[stamp] = (None, close, None, None, close_time)
    require(len(manifest) == 61 and btc.keys() == market["BNBUSDT"].keys(),
            "Incomplete BTC UTC coverage")
    market["BTCUSDT"] = btc
    return manifest


def at(year):
    return int(datetime(year, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)


def feature_row(market, trade):
    t, symbol = trade["entry_t"], trade["symbol"]
    by_time = market[symbol]
    bars = [by_time.get(t - offset * HOUR) for offset in range(49, 1, -1)]
    if not all(bars):
        return None
    ranges, closes, vol, taker, close_times = zip(*bars)
    require(close_times[-1] < t - HOUR, "Clock violation")
    recent_range = st.mean(ranges[-6:])
    prior_range = st.mean(ranges[-30:-6])
    prior_vol = st.mean(vol[-25:-1])
    if min(recent_range, prior_range, prior_vol, vol[-1]) <= 0:
        return None
    compression = math.log(prior_range / recent_range)
    volume = math.log(vol[-1] / prior_vol)
    pressure = taker[-1] / vol[-1] - 0.5
    ret = math.log(closes[-1] / closes[-2])
    breadth = None
    if "BTCUSDT" in market:
        breadth = min(math.log(market[s][t-2*HOUR][1] / market[s][t-3*HOUR][1])
                      for s in ("BTCUSDT", "SOLUSDT", "BNBUSDT"))
    return dict(trade, modeled_available_at_ms=t - HOUR, return1=ret, breadth=breadth,
                return24=math.log(closes[-1] / closes[-25]),
                range24=math.log(st.mean(ranges[-24:])), sol=int(symbol == "SOLUSDT"),
                bnb=int(symbol == "BNBUSDT"), compression=compression, volume=volume,
                pressure=pressure, pressure_return=pressure * ret,
                compression_volume=compression * volume, triple=compression * pressure * ret,
                target=int(trade["reason"] == "TARGET"), r=trade["net"] / trade["planned_risk"])


def partition(ledger, market):
    trades = [feature_row(market, trade) for trade in ledger]
    windows = [(at(2021), at(2023)), (at(2023) + 60 * DAY, at(2024)),
               (at(2024) + 60 * DAY, at(2026))]
    groups = [
        [t for t in trades if t and t["reason"] != "FORCED_END"
         and start <= t["entry_t"] <= t["exit_t"] < end]
        for start, end in windows
    ]
    return groups, {"missing_features": trades.count(None),
                    "excluded": len(ledger) - sum(map(len, groups))}


def sigmoid(value):
    return 1 / (1 + math.exp(-max(-60, min(60, value))))


def fit(rows, fields):
    means = [st.mean(row[key] for row in rows) for key in fields]
    scales = [st.pstdev(row[key] for row in rows) or 1 for key in fields]

    def vector(row):
        return [1.0] + [(row[key] - mean) / scale
                        for key, mean, scale in zip(fields, means, scales)]

    samples = [(vector(row), row["target"]) for row in rows]
    weights = [0.0] * (len(fields) + 1)
    for _ in range(600):
        gradient = [0.0] * len(weights)
        for values, label in samples:
            error = sigmoid(sum(w * x for w, x in zip(weights, values))) - label
            for i, value in enumerate(values):
                gradient[i] += error * value
        weights = [w - 0.05 * (g / len(samples) + (0.1 * w if i else 0))
                   for i, (w, g) in enumerate(zip(weights, gradient))]

    def score(row):
        return sum(w * x for w, x in zip(weights, vector(row)))

    return score, st.median(map(score, rows))


def average_precision(scores, labels):
    groups = defaultdict(lambda: [0, 0])
    for score, label in zip(scores, labels):
        groups[score][0] += label
        groups[score][1] += 1
    total = sum(labels)
    if not total:
        return None
    hits = seen = ap = 0
    for score in sorted(groups, reverse=True):
        positives, count = groups[score]
        hits += positives
        seen += count
        ap += (positives / total) * (hits / seen)
    return ap


def tail(values):
    positive = sorted((v for v in values if v > 0), reverse=True)
    net = sum(values)
    return {"accepted": len(values), "net_r": net, "without_top1_r": net - sum(positive[:1]),
            "without_top3_r": net - sum(positive[:3]),
            "top3_share_positive": sum(positive[:3]) / sum(positive) if positive else None}


def measure(rows, score, threshold, baseline, base_threshold, details=False):
    labels = [row["target"] for row in rows]
    a = list(map(score, rows))
    b = list(map(baseline, rows))
    ap = average_precision(a, labels)
    base_ap = average_precision(b, labels)
    selected = [row["r"] for value, row in zip(a, rows) if value >= threshold]
    control = [row["r"] for value, row in zip(b, rows) if value >= base_threshold]
    delta = (sum(selected) - sum(control)) / len(rows)
    ap_delta = None if ap is None else ap - base_ap
    if not details:
        return ap_delta, delta
    equal = sorted(zip(b, rows), key=lambda p: (-p[0], p[1]["entry_t"], p[1]["symbol"]))
    return {"n": len(rows), "targets": sum(labels), "ap": ap, "baseline_ap": base_ap,
            "delta_ap": ap_delta, "delta_r_per_opportunity": delta,
            "selected": tail(selected), "baseline": tail(control),
            "unfiltered": tail([row["r"] for row in rows]),
            "baseline_equal_coverage": tail([row["r"] for _, row in equal[:len(selected)]]),
            "net_r_by_symbol": {
                symbol: sum(row["r"] for value, row in zip(a, rows)
                            if value >= threshold and row["symbol"] == symbol)
                for symbol in SYMBOLS
            }}


def interval(rows, score, threshold, baseline, base_threshold):
    blocks = [[] for _ in range(((at(2026) - 1 - at(2024)) // (90 * DAY)) + 1)]
    for row in rows:
        blocks[(row["entry_t"] - at(2024)) // (90 * DAY)].append(row)
    rng = random.Random(431)
    draws = [[], []]
    for _ in range(2000):
        batch = [row for block in rng.choices(blocks, k=len(blocks)) for row in block]
        if not batch:
            continue
        for values, result in zip(draws, measure(batch, score, threshold, baseline, base_threshold)):
            if result is not None:
                values.append(result)
    def bounds(values):
        if not values:
            return None
        values.sort()
        alpha = 0.05 / (8 * 2) / 2
        return [values[int((len(values)-1)*alpha)], values[math.ceil((len(values)-1)*(1-alpha))]]
    return {"delta_ap": bounds(draws[0]), "delta_r": bounds(draws[1]),
            "valid_draws": list(map(len, draws)), "blocks": list(map(len, blocks))}


def main():
    report, market, files = load(Path(sys.argv[1]))
    btc_manifest = load_btc(Path(sys.argv[2]), market) if len(sys.argv) > 2 else {}
    result = {"btc_manifest": btc_manifest, "archive_sha256": ARCHIVE_SHA, "raw_kline_archives": len(files),
              "raw_kline_urls": sorted(files),
              "bars": {s: len(v) for s, v in market.items()}, "cost_arms": {},
              "unscored": {"V04": "OI availability not qualified",
                           "V05": "liquidation feed coverage and availability not qualified",
                           "V07": "matched timestamped L2 books unavailable"},
              "verdict": "INCONCLUSIVO", "independent_holdout_scored": False}
    if not btc_manifest:
        result["unscored"]["V06"] = "matched BTCUSDT file set unavailable"
    for arm in ("BASE", "STRESS"):
        ledger = report["results"]["0.0025_" + arm]["trades"]
        (train, validation, evaluation), exclusions = partition(ledger, market)
        require(all(len({row["target"] for row in group}) == 2
                    for group in (train, validation, evaluation)), "One-class split")
        output = dict(exclusions, ledger_entries=len(ledger), historical_ledger_net=sum(
            row["net"] for row in ledger), train=len(train), validation=len(validation),
            evaluation=len(evaluation), evaluation_targets=sum(r["target"] for r in evaluation),
            hypotheses={})
        result["cost_arms"][arm] = output
        baseline, base_threshold = fit(train, BASE)
        for hypothesis, (extras, ablation) in ARMS.items():
            if hypothesis in result["unscored"]:
                continue
            score, threshold = fit(train, BASE + extras)
            args = score, threshold, baseline, base_threshold
            outcomes = {"validation": measure(validation, *args, details=True),
                        "evaluation": measure(evaluation, *args, details=True)}
            if arm == "BASE":
                outcomes["family_adjusted_ci"] = interval(evaluation, *args)
            if ablation:
                reduced, reduced_threshold = fit(train, BASE + ablation)
                outcomes["ablation"] = measure(evaluation, score, threshold, reduced,
                                               reduced_threshold, details=True)
            output["hypotheses"][hypothesis] = outcomes
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
