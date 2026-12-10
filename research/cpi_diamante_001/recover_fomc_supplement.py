import concurrent.futures
import csv
import datetime as dt
import hashlib
import io
import json
from pathlib import Path
import urllib.error
import urllib.request
import zipfile

BASE = "https://data.binance.vision/data/futures/um"
OUT = Path("extra")
OUT.mkdir(exist_ok=True)
DAY = "2026-12-09"
START = DAY + " 18:00:00"
END = DAY + " 21:30:00"
MAX_BYTES = 64_000_000
HEADERS = {"User-Agent": "Laboratorio research/1"}


def read(url, cap, method="GET"):
    if method == "RANGE":
        request = urllib.request.Request(url, headers=HEADERS | {"Range": "bytes=0-7"})
    else:
        request = urllib.request.Request(url, headers=HEADERS, method=method)
    with urllib.request.urlopen(request, timeout=30) as response:
        data = response.read(cap + 1)
        if len(data) > cap:
            raise ValueError("response exceeds cap")
        return response.status, data, dict(response.headers)


def depth(symbol):
    url = f"{BASE}/daily/bookDepth/{symbol}/{symbol}-bookDepth-{DAY}.zip"
    key = "binance_bookDepth_" + symbol
    try:
        _, cert, _ = read(url + ".CHECKSUM", 2048)
        _, raw, _ = read(url, MAX_BYTES)
        actual = hashlib.sha256(raw).hexdigest()
        if actual != cert.decode().split()[0]:
            raise ValueError("checksum mismatch")
        rows = 0
        first = last = None
        with zipfile.ZipFile(io.BytesIO(raw)) as zipped, (OUT / (key + ".csv")).open("w", newline="") as file:
            with zipped.open(zipped.namelist()[0]) as inside:
                reader = csv.reader(io.TextIOWrapper(inside))
                writer = csv.writer(file)
                writer.writerow(next(reader))
                for row in reader:
                    if START <= row[0].replace("T", " ") <= END + ".999":
                        writer.writerow(row)
                        rows += 1
                        first = first or row[0]
                        last = row[0]
        return {"source": url, "exchange_zip_sha256": actual, "window_rows": rows,
                "first_utc": first, "last_utc": last, "feature": "bucketed cumulative depth, unusable as fill prices"}
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        return {"source": url, "status": getattr(exc, "code", None), "error": str(exc)}


def probe(url):
    try:
        status, payload, headers = read(url, 8, method="RANGE")
        return {"url": url, "status": status, "content_range": headers.get("Content-Range"), "initial_bytes_hex": payload.hex()}
    except (OSError, ValueError) as exc:
        return {"url": url, "status": getattr(exc, "code", None), "error": str(exc)}


def main():
    jobs = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        for symbol in ("BTCUSDT", "ETHUSDT"):
            jobs["binance_bookDepth_" + symbol] = pool.submit(depth, symbol)
            for group in ("liquidationSnapshot", "forceOrders", "fundingRate"):
                url = f"{BASE}/daily/{group}/{symbol}/{symbol}-{group}-{DAY}.zip"
                jobs[f"binance_{group}_{symbol}"] = pool.submit(probe, url)
        path = f"fills_perp/hyperliquid/fills_perp_hyperliquid_{DAY}.parquet"
        jobs["hf_hydromancer_daily_fills"] = pool.submit(probe,
            "https://huggingface.co/datasets/Hydromancer/hyperliquid-reservoir/resolve/main/" + path)
        result = {name: future.result() for name, future in jobs.items()}
    for key, value in result.items():
        print(json.dumps({key: value}), flush=True)
    (OUT / "manifest.json").write_text(json.dumps(result, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
