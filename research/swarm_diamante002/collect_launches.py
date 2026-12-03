"""SWARM002 discovery capture, no paid subscriptions or wallet.
Requires an already installed websockets package. New file per session.
No silent reconnect; partial files are not continuous samples.
"""
import argparse
import asyncio
import datetime as dt
import hashlib
import json
import re
import time
from pathlib import Path

URL = "wss://pumpportal.fun/api/data"
TARGET = 1000
MINT = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")

def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat()

def append(out, kind, **fields):
    rec = dict(kind=kind, received_utc=utc(), **fields)
    out.write(json.dumps(rec, sort_keys=True, ensure_ascii=False)+"\n")
    out.flush()

async def collect(path, seconds):
    import websockets
    seen = set()
    with Path(path).open("x", encoding="utf-8") as out:
        append(out, "start", target=TARGET, source=URL, max_seconds=seconds)
        status = "SOURCE_BLOCKED"
        deadline = time.monotonic()+seconds
        try:
            async with websockets.connect(URL, open_timeout=15, close_timeout=5) as ws:
                await ws.send(json.dumps({"method":"subscribeNewToken"}))
                while len(seen)<TARGET:
                    remaining = deadline-time.monotonic()
                    if remaining<=0:
                        status="TIME_LIMIT_PARTIAL"
                        break
                    try:
                        raw=await asyncio.wait_for(ws.recv(),timeout=remaining)
                    except asyncio.TimeoutError:
                        status="TIME_LIMIT_PARTIAL"
                        break
                    if isinstance(raw,bytes):
                        raw=raw.decode("utf-8")
                    data=json.loads(raw)
                    if not isinstance(data,dict):
                        append(out,"schema_error",raw=raw)
                        status="SCHEMA_BLOCKED"
                        break
                    mint=data.get("mint")
                    if not mint:
                        append(out,"control_message",raw=raw)
                        if data.get("error"):
                            status="SOURCE_BLOCKED"
                            break
                        continue
                    if not isinstance(mint,str) or not MINT.fullmatch(mint) or data.get("txType")!="create" or not data.get("signature"):
                        append(out,"schema_error",raw=raw)
                        status="SCHEMA_BLOCKED"
                        break
                    duplicate=mint in seen
                    if not duplicate:
                        seen.add(mint)
                    append(out,"duplicate" if duplicate else "creation",mint=mint,
                           sequence=len(seen),raw=raw,sha256=hashlib.sha256(raw.encode()).hexdigest())
                else:
                    status="TARGET_OBSERVED_NOT_RECONCILED"
        except Exception as exc:
            append(out,"source_error",error=type(exc).__name__,detail=str(exc)[:250])
            status="SOURCE_BLOCKED" if not seen else "GAP_PARTIAL"
        append(out,"end",status=status,unique_mints=len(seen),onchain_completeness_verified=False)
        return status,len(seen)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("output")
    parser.add_argument("--seconds",type=int,default=1800)
    args=parser.parse_args()
    if not 1<=args.seconds<=3600:
        parser.error("bounded session 1..3600 seconds")
    print(asyncio.run(collect(args.output,args.seconds)))
