import concurrent.futures
import csv
import datetime as dt
import decimal
import hashlib
import io
import json
import shutil
import tempfile
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

OUT = Path("historical")
OUT.mkdir(exist_ok=True)
DAY = "2026-12-09"
START = int(dt.datetime.fromisoformat(DAY + "T18:00:00+00:00").timestamp() * 1000)
EVENT = START + 3_600_000
END = START + 12_600_000
POINTS = [("baseline", EVENT - 300_000)] + [(f"T+{i}", EVENT + i * 60_000) for i in (1, 5, 15, 30, 60, 120)]
SYMBOLS = ("BTCUSDT", "ETHUSDT")


def request(url, payload=None):
    headers = {"User-Agent": "Laboratorio research/1"}
    body = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(payload).encode()
    return urllib.request.urlopen(urllib.request.Request(url, headers=headers, data=body), timeout=45)


def digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def ms(value):
    timestamp = int(value)
    return timestamp // 1000 if timestamp >= 10**15 else timestamp


def archive_rows(name, url, kind, market):
    with tempfile.TemporaryDirectory() as directory:
        local = Path(directory) / "source.zip"
        with request(url + ".CHECKSUM") as response:
            expected = response.read(2048).decode().split()[0]
        with request(url) as response, local.open("wb") as handle:
            shutil.copyfileobj(response, handle)
        actual = digest(local)
        if actual != expected:
            raise ValueError(f"checksum mismatch {expected} != {actual}")

        def timestamp(row):
            if kind == "metrics":
                return int(dt.datetime.fromisoformat(row[0]).replace(tzinfo=dt.timezone.utc).timestamp() * 1000)
            if kind == "aggTrades":
                return ms(row[5])
            if kind == "trades":
                return ms(row[4])
            return ms(row[6])

        target = OUT / (name + ".csv")
        samples = {}
        count = 0
        duplicates = 0
        first = last = previous_id = None
        gaps = 0
        with zipfile.ZipFile(local) as zipped:
            with zipped.open(zipped.namelist()[0]) as raw, target.open("w", newline="") as output:
                rows = csv.reader(io.TextIOWrapper(raw))
                writer = csv.writer(output)
                for index, row in enumerate(rows):
                    try:
                        moment = timestamp(row)
                    except (ValueError, IndexError):
                        if index:
                            raise
                        writer.writerow(row)
                        continue
                    if not START <= moment <= END:
                        continue
                    count += 1
                    first = moment if first is None else min(first, moment)
                    last = moment if last is None else max(last, moment)
                    writer.writerow(row)
                    if kind in {"trades", "aggTrades"}:
                        identifier = int(row[0])
                        if previous_id is not None:
                            duplicates += identifier == previous_id
                            gaps += identifier > previous_id + 1
                        previous_id = identifier
                    if kind in {"trades", "aggTrades", "klines"}:
                        price = row[4] if kind == "klines" else row[1]
                        for point, cutoff in POINTS:
                            if moment <= cutoff and (point not in samples or moment >= samples[point]["utc_ms"]):
                                samples[point] = {"utc_ms": moment, "age_ms": cutoff - moment, "price": price}
        return {"url": url, "archive_sha256": actual, "file": target.name, "sha256": digest(target),
                "rows": count, "first_utc_ms": first, "last_utc_ms": last,
                "adjacent_duplicate_ids": duplicates, "id_jumps": gaps, "samples": returns(samples)}


def returns(samples):
    if "baseline" in samples:
        base = decimal.Decimal(samples["baseline"]["price"])
        for row in samples.values():
            row["return_bps"] = str((decimal.Decimal(row["price"]) / base - 1) * 10_000)
    return samples


def api_rows(name, url, payload):
    with request(url, payload) as response:
        raw = response.read()
    target = OUT / (name + ".json")
    target.write_bytes(raw)
    data = json.loads(raw)
    if isinstance(data, dict):
        raise ValueError(f"unexpected API payload: {str(data)[:500]}")
    samples = {}
    if name.startswith("hyperliquid_klines"):
        candles = [(row["T"], row["c"]) for row in data]
    elif "klines" in name:
        candles = [(ms(row[6]), row[4]) for row in data]
    else:
        candles = []
    for point, cutoff in POINTS:
        eligible = [(t, p) for t, p in candles if START <= t <= cutoff]
        if eligible:
            t, p = max(eligible)
            samples[point] = {"utc_ms": t, "age_ms": cutoff - t, "price": p}
    return {"url": url, "request": payload, "file": target.name, "sha256": digest(target),
            "rows": len(data), "samples": returns(samples)}


def main():
    tasks = {}
    for market in ("spot", "um"):
        prefix = "spot" if market == "spot" else "futures/um"
        for symbol in SYMBOLS:
            for kind in ("klines", "aggTrades", "trades", "metrics"):
                if kind == "metrics" and market == "spot":
                    continue
                suffix = "-1m" if kind == "klines" else f"-{kind}"
                directory = f"{symbol}/1m" if kind == "klines" else symbol
                url = f"https://data.binance.vision/data/{prefix}/daily/{kind}/{directory}/{symbol}{suffix}-{DAY}.zip"
                tasks[f"vision_{market}_{kind}_{symbol}"] = (archive_rows, url, kind, market)
            if market == "spot":
                path = "https://data-api.binance.vision/api/v3/klines"
            else:
                path = "https://fapi.binance.com/fapi/v1/klines"
            parameters = {"symbol": symbol, "interval": "1m", "startTime": START, "endTime": END - 1, "limit": 500}
            tasks[f"rest_{market}_klines_{symbol}"] = (api_rows, path + "?" + urllib.parse.urlencode(parameters), None)
            if market == "um":
                for name, endpoint, args in [
                    ("funding", "/fapi/v1/fundingRate", {"startTime": START - 86_400_000, "endTime": END}),
                    ("oi", "/futures/data/openInterestHist", {"period": "5m", "startTime": START, "endTime": END}),
                ]:
                    args["symbol"] = symbol
                    tasks[f"rest_um_{name}_{symbol}"] = (api_rows, "https://fapi.binance.com" + endpoint + "?" + urllib.parse.urlencode(args), None)
    for coin in ("BTC", "ETH"):
        url = "https://api.hyperliquid.xyz/info"
        tasks[f"hyperliquid_klines_{coin}"] = (api_rows, url, {"type": "candleSnapshot", "req": {"coin": coin, "interval": "1m", "startTime": START, "endTime": END - 1}})
        tasks[f"hyperliquid_funding_{coin}"] = (api_rows, url, {"type": "fundingHistory", "coin": coin, "startTime": START, "endTime": END})
    manifest = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        pending = {pool.submit(fn, name, *args): (name, args[0]) for name, (fn, *args) in tasks.items()}
        for future in concurrent.futures.as_completed(pending):
            name, url = pending[future]
            try:
                manifest[name] = future.result()
            except (OSError, ValueError, zipfile.BadZipFile, IndexError) as exc:
                manifest[name] = {"url": url, "error": str(exc), "status": getattr(exc, "code", None)}
            print(json.dumps({name: manifest[name]}, ensure_ascii=False), flush=True)
            (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
