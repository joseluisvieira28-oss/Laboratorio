import concurrent.futures
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import urllib.request

OUT = Path("originals")
OUT.mkdir(exist_ok=True)
T0 = dt.datetime.fromisoformat("2026-12-10T13:30:00+00:00")
SOURCES = {
    "bls_schedule.html": "https://www.bls.gov/schedule/2026/12_sched_list.htm",
    "reuters.html": "https://www.reuters.com/business/lower-gasoline-prices-likely-provided-some-relief-us-inflation-november-2026-12-10/",
    "reuters_syndication.html": "https://www.investing.com/news/economy-news/lower-gasoline-prices-likely-provided-some-relief-us-inflation-november-5078156",
    "smbc.pdf": "https://www.smbcgroup.com/americas/getmedia/4c98246b-9e55-4711-9c39-88b6c08d10db/US%20Rates%20Weekly%2020261204.pdf",
    "bloomberg_secondary.html": "https://app.borsa321.com/news/2026/12/10/bloomberg-hotter-cpi-could-put-january-fed-hike-in-focus",
    "fed_statement.html": "https://www.federalreserve.gov/newsevents/pressreleases/monetary20261209a.htm?v=2",
    "fed_projections.html": "https://www.federalreserve.gov/monetarypolicy/fomcprojtabl20261209.htm",
    "fed_opening_statement.pdf": "https://www.federalreserve.gov/mediacenter/files/FOMCpresconf20261209.pdf",
}


def recover(name, url):
    started = dt.datetime.now(dt.timezone.utc)
    data = {"url": url, "request_started_utc": started.isoformat()}
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Laboratorio research)"})
        with urllib.request.urlopen(request, timeout=15) as response:
            raw = response.read()
            received = dt.datetime.now(dt.timezone.utc)
            data.update(http_status=response.status, received_utc=received.isoformat(),
                        received_before_t0=received < T0, sha256=hashlib.sha256(raw).hexdigest(),
                        bytes=len(raw), final_url=response.geturl(),
                        headers=dict((k, v) for k, v in response.headers.items() if k.lower() in {"date", "last-modified", "etag", "content-type"}))
            if name.endswith(".html"):
                text = raw.decode(errors="replace")
                data["reported_timestamp_fields"] = {
                    key: re.findall(r'"' + key + r'"\s*:\s*"([^"]+)"', text)[:8]
                    for key in ("datePublished", "dateModified", "published_time", "updated_time")
                }
            (OUT / name).write_bytes(raw)
    except OSError as exc:
        data.update(http_status=getattr(exc, "code", None), error=str(exc))
    return name, data


if __name__ == "__main__":
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        results = dict(pool.map(lambda item: recover(*item), SOURCES.items()))
    (OUT / "manifest.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps(results, indent=2), flush=True)
