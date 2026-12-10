import asyncio
import collections
import datetime as dt
import gzip
import hashlib
import json
import os
from pathlib import Path
import signal
import time
import urllib.request

import websockets


END = dt.datetime.fromisoformat("2026-12-10T16:00:00+00:00").timestamp()
EVENT = dt.datetime.fromisoformat("2026-12-10T13:30:00+00:00").timestamp()
OUT = Path("capture")
OUT.mkdir(exist_ok=True)
SYMBOLS = ("btcusdt", "ethusdt")
COUNTS = collections.Counter()
FIRST = {}
LAST = {}
RUN = str(time.time_ns())
BUFFER = []
SEEN = {}
STOP = asyncio.Event()


def stamp():
    return time.time_ns()


def record(source, kind, body, received=None):
    received = received if received is not None else stamp()
    BUFFER.append(json.dumps([source, kind, received, body], separators=(",", ":")))
    if kind == "status":
        return
    if source.startswith("binance") and isinstance(body, dict) and "stream" in body:
        feed, data = body["stream"], body["data"]
        COUNTS[source + ":" + feed] += 1
        if "trade" in feed.lower():
            key = (source, feed)
            identifier = data.get("t", data.get("a"))
            if identifier is not None:
                recent = SEEN.setdefault(key, collections.OrderedDict())
                if identifier in recent:
                    COUNTS[source + ":duplicate:" + feed] += 1
                recent[identifier] = None
                if len(recent) > 20000:
                    recent.popitem(last=False)
    if source.startswith("hyperliquid") and isinstance(body, dict):
        data = body.get("data")
        coins = {row.get("coin", "?") for row in data} if isinstance(data, list) and all(isinstance(row, dict) for row in data) else {data.get("coin", "?") if isinstance(data, dict) else "?"}
        for coin in coins:
            COUNTS[source + ":" + body.get("channel", "?") + ":" + coin] += 1
    if source.startswith("bybit") and isinstance(body, dict) and body.get("topic"):
        COUNTS[source + ":" + body["topic"]] += 1
    COUNTS[source] += 1
    FIRST.setdefault(source, received)
    LAST[source] = received


def atomic(name, data):
    target = OUT / name
    part = target.with_suffix(target.suffix + ".part")
    with part.open("wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    part.replace(target)


def checkpoint():
    if not BUFFER:
        return
    name = f"{RUN}-{stamp()}.ndjson.gz"
    data = gzip.compress(("\n".join(BUFFER) + "\n").encode(), compresslevel=3)
    atomic(name, data)
    BUFFER.clear()
    status = {"asof_ns": stamp(), "counts": dict(COUNTS), "first_ns": FIRST,
              "last_ns": LAST, "latest_chunk": name, "latest_sha256": hashlib.sha256(data).hexdigest()}
    atomic("latest.json", json.dumps(status, indent=2).encode())
    print(json.dumps(status), flush=True)


def stream_url(base, feeds):
    return base + "/stream?streams=" + "/".join(f"{symbol}@{feed}" for symbol in SYMBOLS for feed in feeds)


async def websocket(source, url, subscriptions=()):
    pause = 1
    while not STOP.is_set():
        started = stamp()
        try:
            async with websockets.connect(url, open_timeout=8, close_timeout=2,
                                          max_size=8_000_000, max_queue=128) as conn:
                record(source, "status", {"connected": url})
                for message in subscriptions:
                    await conn.send(json.dumps(message))
                while not STOP.is_set():
                    message = await asyncio.wait_for(conn.recv(), 35)
                    received = stamp()
                    body = json.loads(message)
                    control = (body.get("channel") in {"subscriptionResponse", "pong", "error"}
                               or "op" in body or "error" in body or "code" in body)
                    record(source, "status" if control else "ws", body, received)
                    pause = 1
        except (OSError, TimeoutError, websockets.WebSocketException, ValueError) as exc:
            COUNTS[source + ":disconnect"] += 1
            record(source, "status", {"error": type(exc).__name__, "detail": str(exc), "started_ns": started})
            await asyncio.sleep(pause)
            pause = min(30, pause * 2)


def get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "Laboratorio research/1"})
    with urllib.request.urlopen(request, timeout=6) as response:
        return json.load(response)


async def open_interest(symbol):
    source = "binance_um_oi:" + symbol
    url = "https://fapi.binance.com/fapi/v1/openInterest?symbol=" + symbol.upper()
    while not STOP.is_set():
        sent = stamp()
        try:
            body = await asyncio.to_thread(get, url)
            record(source, "rest", {"sent_ns": sent, "body": body})
        except (OSError, ValueError) as exc:
            COUNTS[source + ":failure"] += 1
            record(source, "status", {"sent_ns": sent, "detail": str(exc)})
        await asyncio.sleep(15)


async def main():
    if time.time() >= END:
        raise SystemExit("Event capture window has elapsed.")
    loop = asyncio.get_running_loop()
    for signum in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(signum, STOP.set)
    subscriptions = [{"method": "subscribe", "subscription": {"type": feed, "coin": coin}}
                     for coin in ("BTC", "ETH") for feed in ("trades", "l2Book", "activeAssetCtx")]
    bybit = [{"op": "subscribe", "args": [f"{feed}.{coin.upper()}" for coin in SYMBOLS
               for feed in ("publicTrade", "orderbook.50", "tickers", "allLiquidation")]}]
    bybit_spot = [{"op": "subscribe", "args": [f"{feed}.{coin.upper()}" for coin in SYMBOLS
                    for feed in ("publicTrade", "orderbook.50", "tickers")]}]
    tasks = [
        asyncio.create_task(websocket("binance_spot", stream_url("wss://data-stream.binance.vision", ("trade", "aggTrade", "bookTicker", "depth20@100ms")))),
        asyncio.create_task(websocket("binance_um_book", stream_url("wss://fstream.binance.com/public", ("bookTicker", "depth20@100ms")))),
        asyncio.create_task(websocket("binance_um_events", stream_url("wss://fstream.binance.com/market", ("aggTrade", "markPrice@1s", "forceOrder")))),
        asyncio.create_task(websocket("hyperliquid", "wss://api.hyperliquid.xyz/ws", subscriptions)),
        asyncio.create_task(websocket("bybit_linear", "wss://stream.bybit.com/v5/public/linear", bybit)),
        asyncio.create_task(websocket("bybit_spot", "wss://stream.bybit.com/v5/public/spot", bybit_spot)),
        *(asyncio.create_task(open_interest(symbol)) for symbol in SYMBOLS),
    ]
    started = stamp()
    record("collector", "status", {"start_ns": started, "event_ns": int(EVENT * 1e9), "end_ns": int(END * 1e9)})
    try:
        while not STOP.is_set() and time.time() < END:
            try:
                await asyncio.wait_for(STOP.wait(), min(20, max(0.01, END - time.time())))
            except TimeoutError:
                pass
            checkpoint()
            for task in tasks:
                if task.done():
                    task.result()
    finally:
        STOP.set()
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        record("collector", "status", {"stop_ns": stamp()})
        checkpoint()
        manifest = {}
        for chunk in sorted(OUT.glob("*.ndjson.gz")):
            manifest[chunk.name] = {"bytes": chunk.stat().st_size, "sha256": hashlib.sha256(chunk.read_bytes()).hexdigest()}
        atomic("manifest.json", json.dumps(manifest, indent=2).encode())


if __name__ == "__main__":
    asyncio.run(main())
