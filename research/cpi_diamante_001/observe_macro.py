import concurrent.futures
import datetime as dt
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

CPI = dt.datetime.fromisoformat("2026-12-10T13:30:00+00:00").timestamp()
FOMC = dt.datetime.fromisoformat("2026-12-09T19:00:00+00:00").timestamp()
END = CPI + 9000
OUT = Path("macro")
OUT.mkdir(exist_ok=True)
SERIES = {"dxy": "DX-Y.NYB", "nasdaq_futures": "NQ=F", "treasury_2y_candidate": "^UST2Y"}
BLS = "https://www.bls.gov/news.release/archives/cpi_12102026.htm"


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Laboratorio Research)"})
    with urllib.request.urlopen(request, timeout=12) as response:
        return response.read()


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def series(label, symbol, name, event, last):
    query = urllib.parse.urlencode({"period1": int(event - 3600), "period2": int(last), "interval": "1m", "includePrePost": "true"})
    urls = [f"https://query{i}.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol, safe='')}?{query}" for i in (1, 2)]
    with (OUT / f"{name}-{label}.ndjson").open("a", encoding="utf-8") as handle:
        for url in urls:
            try:
                data = json.loads(fetch(url))
                row = {"received_utc": now(), "url": url, "body": data}
                handle.write(json.dumps(row) + "\n")
                results = data["chart"]["result"]
                if results:
                    result = results[0]
                    points = list(zip(result.get("timestamp", []), result["indicators"]["quote"][0]["close"]))
                    reference = {}
                    for label, seconds in [("baseline", -300)] + [(f"T+{m}", 60 * m) for m in (1, 5, 15, 30, 60, 120)]:
                        cutoff = int(event) + seconds
                        values = [(t + 60, close) for t, close in points if close is not None and t + 60 <= cutoff]
                        if values and cutoff - values[-1][0] <= 60:
                            reference[label] = values[-1]
                    return {"symbol": symbol, "url": url, "rows": len(points), "source_meta": result["meta"],
                            "observable_1m_close_utc_epoch_and_value": reference}
            except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
                handle.write(json.dumps({"received_utc": now(), "url": url, "error": str(exc)}) + "\n")
    return {"symbol": symbol, "coverage": "unverified"}


def all_series(name, event, last):
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        results = {label: pool.submit(series, label, symbol, name, event, last) for label, symbol in SERIES.items()}
        return {label: result.result() for label, result in results.items()}


def official():
    for url in (BLS, BLS.replace("www.bls.gov", "blsmon1.bls.gov"),
                "https://www.bls.gov/news.release/cpi.nr0.htm"):
        try:
            raw = fetch(url)
            cleaned = re.sub(r"<[^>]*>", " ", raw.decode(errors="replace"))
            cleaned = re.sub(r"\s+", " ", cleaned)
            date_match = re.search(r"December\s+10,?\s+2026", cleaned, flags=re.I)
            title_match = re.search(r"Consumer Price Index\s*[-–—]?\s*November 2026", cleaned, flags=re.I)
            if not date_match or not title_match:
                raise ValueError("Release date or reference month mismatch")
            (OUT / "bls-original.html").write_bytes(raw)
            return {"url": url, "received_utc": now(), "release_excerpt": cleaned[title_match.start():title_match.end()+4500],
                    "consensus_reuters": {"headline_mom_pct": -.1, "headline_yoy_pct": 3.7,
                                         "core_mom_pct": .2, "core_yoy_pct": 2.9}}
        except (OSError, ValueError) as exc:
            print(json.dumps({"url": url, "error": str(exc), "utc": now()}), flush=True)
    return None


def main():
    summary = {"fomc": all_series("fomc", FOMC, FOMC + 9000)}
    print(json.dumps(summary), flush=True)
    cpi = {}
    bls = None
    while time.time() < END - 20:
        cpi = all_series("cpi", CPI, min(time.time(), END))
        if time.time() >= CPI and bls is None:
            bls = official()
        (OUT / "summary.json").write_text(json.dumps(summary | {"cpi": cpi, "bls": bls}, indent=2))
        time.sleep(min(45, max(0, END - 20 - time.time())))
    cpi = all_series("cpi", CPI, min(time.time(), END))
    summary.update(cpi=cpi, bls=bls or official())
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary), flush=True)


if __name__ == "__main__":
    main()
