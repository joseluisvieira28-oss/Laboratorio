"""Retrieve checksum-authenticated public files from the frozen historical scope."""
import hashlib
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

ROOT = "https://data.binance.vision/data/futures/um/"
GITHUB = "https://raw.githubusercontent.com/joseluisvieira28-oss/Laboratorio/"
PIN = "5ed4860a4582151588e4228f1d61d50e16ef26c8"
PARENT_FILES = {
    "parent.py": (
        "labs/btc-convex-trend-capture-001/h2_third_basket_validation_v0_1.py",
        "74eb146c34103267fbb5b8d1ad96140fc8af9b39c01c36e52c5950976d84a9f0",
    ),
    "engine.py": (
        "research/convex_firstbasket_4r_hist_20261012/replay.py",
        "4e67ea01d19d4df02e0f3476d7d23c3aa779ee00fa3421d38d8827961f37670c",
    ),
}
SYMBOLS = ("ETHUSDT", "SOLUSDT", "BNBUSDT")
DATE = "2024-01-15"


def get(url):
    for attempt in range(3):
        try:
            with urlopen(url, timeout=65) as response:
                return response.read()
        except HTTPError as error:
            if error.code in (403, 404) or attempt == 2:
                raise
        except (URLError, TimeoutError):
            if attempt == 2:
                raise


def store(directory, relative_url):
    basename = relative_url.rsplit("/", 1)[1]
    file = directory / basename
    checksum = directory / (basename + ".CHECKSUM")
    if not checksum.exists():
        checksum.write_bytes(get(ROOT + relative_url + ".CHECKSUM"))
    if not file.exists():
        file.write_bytes(get(ROOT + relative_url))
    digest = hashlib.sha256(file.read_bytes()).hexdigest()
    expected = checksum.read_text().split()
    if expected != [digest, basename]:
        raise ValueError(f"Checksum mismatch: {basename}")
    return file, digest


def main(directory):
    directory.mkdir(parents=True, exist_ok=True)
    months = ["2020-12"] + [f"{y}-{m:02d}" for y in range(2021, 2026) for m in range(1, 13)]

    def fetch(path):
        try:
            _, digest = store(directory, path)
            print(digest, path, flush=True)
        except (HTTPError, URLError, TimeoutError) as error:
            print("source_unavailable", path, error, flush=True)

    files = [f"monthly/klines/{s}/1m/{s}-1m-{month}.zip" for s in SYMBOLS for month in months]
    files += [f"daily/{kind}/{s}/{s}-{kind}-{DATE}.zip" for s in SYMBOLS
              for kind in ("aggTrades", "metrics", "liquidationSnapshot", "bookDepth", "bookTicker")]
    files += [f"daily/klines/SOLUSDT/1m/SOLUSDT-1m-2023-10-{day:02d}.zip"
              for day in range(1, 32)]
    files += [f"daily/klines/SOLUSDT/1m/SOLUSDT-1m-{day}.zip"
              for day in ("2022-04-01", "2022-04-02")]
    with ThreadPoolExecutor(max_workers=15) as workers:
        list(workers.map(fetch, files))
    for filename, (relative, expected) in PARENT_FILES.items():
        body = get(f"{GITHUB}{PIN}/{relative}").replace(b"\r\n", b"\n")
        if hashlib.sha256(body).hexdigest() != expected:
            raise ValueError(f"Wrong pinned implementation: {filename}")
        (directory / filename).write_bytes(body)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
