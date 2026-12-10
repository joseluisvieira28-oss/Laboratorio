import collections
import datetime as dt
import gzip
import hashlib
import json
from pathlib import Path

EVENT = int(dt.datetime.fromisoformat("2026-12-10T13:30:00+00:00").timestamp()) * 10**9
SECOND = 10**9
ROOT = Path("independent")


def summarize():
    manifest = json.loads((ROOT / "manifest.json").read_text())
    liquidations = collections.Counter()
    context = {}
    statuses = collections.Counter()
    seen = set()
    repeats = collections.Counter()
    for filename, expected in sorted(manifest.items()):
        chunk = ROOT / filename
        with chunk.open("rb") as handle:
            if hashlib.file_digest(handle, "sha256").hexdigest() != expected["sha256"]:
                raise ValueError("Checksum mismatch: " + filename)
        with gzip.open(chunk, "rt", encoding="utf-8") as handle:
            for row in handle:
                source, kind, received, payload = json.loads(row)
                if kind == "status":
                    if "error" in payload or "detail" in payload:
                        statuses[source] += 1
                    continue
                stream = payload.get("stream", payload.get("topic", payload.get("channel", "")))
                data = payload.get("data", payload)
                if source == "bybit_linear" and stream.startswith("allLiquidation."):
                    messages = [(item["s"], {"Buy": "long", "Sell": "short"}.get(item["S"], "unknown"), item)
                                for item in data]
                elif source == "binance_um_events" and stream.endswith("@forceOrder"):
                    item = data["o"]
                    messages = [(item["s"], {"SELL": "long", "BUY": "short"}.get(item["S"], "unknown"), item)]
                else:
                    messages = ()
                for symbol, side, item in messages:
                    moment = int(item["T"]) * 10**6
                    interval = next((label for label, low, high in [("pre_5m", -300, 0), ("post_1m", 0, 60), ("post_1_to_5m", 60, 300)] if EVENT + low * SECOND <= moment < EVENT + high * SECOND), None)
                    if interval and moment <= received:
                        key = f"{source}:{symbol}:{interval}:{side}"
                        liquidations[key] += 1
                        identity = (source, json.dumps(item, sort_keys=True))
                        if identity in seen:
                            repeats[key] += 1
                        seen.add(identity)
                if source == "bybit_linear" and stream.startswith("tickers.") and isinstance(data, dict):
                    fields = data
                    symbol = stream.rsplit(".", 1)[1]
                elif source == "hyperliquid" and stream == "activeAssetCtx":
                    fields = data.get("ctx", {})
                    symbol = data["coin"]
                else:
                    continue
                for field in ("openInterest", "fundingRate", "funding"):
                    if field not in fields:
                        continue
                    for label, offset in [("baseline", -300), ("T+1", 60), ("T+5", 300)]:
                        cutoff = EVENT + offset * SECOND
                        if 0 <= cutoff - received <= 10 * SECOND and fields[field] not in ("", None):
                            key = f"{source}:{symbol}:{field}:{label}"
                            if key not in context or received >= context[key]["received_ns"]:
                                context[key] = {"received_ns": received, "value": fields[field]}
    return {"liquidation_rows_by_exchange_time": liquidations, "exact_repeated_payloads": repeats,
            "oi_and_indicative_funding_observations": context, "feed_failures": statuses}


if __name__ == "__main__":
    text = json.dumps(summarize(), indent=2)
    Path("cpi-announcement-flow.json").write_text(text, encoding="utf-8")
    print(text, flush=True)
