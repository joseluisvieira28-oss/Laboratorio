"""Fetch public BTCUSDT hourly ZIPs and official checksums, without credentials."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen
import sys

ROOT = "https://data.binance.vision/data/futures/um/monthly/klines/BTCUSDT/1h/"


def main(directory):
    directory.mkdir(parents=True, exist_ok=True)
    months = ["2020-12"] + [f"{y}-{m:02d}" for y in range(2021, 2026) for m in range(1, 13)]

    def fetch(month):
        name = f"BTCUSDT-1h-{month}.zip"
        for suffix in ("", ".CHECKSUM"):
            filename = name + suffix
            with urlopen(ROOT + filename, timeout=25) as response:
                (directory / filename).write_bytes(response.read())

    with ThreadPoolExecutor(max_workers=8) as workers:
        list(workers.map(fetch, months))
    print(f"Fetched {len(months)} ZIPs and checksums to {directory}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
