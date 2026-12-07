"""Source-only seed rescue; no 2026 market data, no trading, no raw publication."""
import datetime as dt, hashlib, io, json, pathlib, time, urllib.request
from collections import Counter
import pyarrow.parquet as pq
import zstandard as zstd
LIMIT=32*1024*1024
EXP=128*1024*1024
SYMS=("CGPTUSDT","CVCUSDT","DOLOUSDT")
DAY=dt.datetime(2025,12,18,tzinfo=dt.timezone.utc)
ROOT=pathlib.Path(__file__).parent
ORIG={r["url"]:r["sha256"] for r in json.loads((ROOT/"source_receipts_run_46941762150.json").read_text())["results"]}
def get(url):
    time.sleep(1.1)
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"TickTransitionResearch/0.5"}),timeout=20) as r:
        if r.status!=200: raise ValueError("HTTP "+str(r.status))
        raw=r.read(LIMIT+1)
    if len(raw)>LIMIT: raise ValueError("compressed cap")
    return raw
def inspect(sym,h,modern):
    path=f"binance_spot/{h:%Y-%m-%d}/{h:%H}/{sym}_orderbook.parquet"
    url="https://api.cryptohftdata.com/"+("v1/download?file="+path if modern else "download?file="+path+".zst")
    o={"url":url,"symbol":sym,"hour":h.isoformat()}
    try:
        b=get(url); sha=hashlib.sha256(b).hexdigest()
        o.update(bytes=len(b),sha256=sha,original_match=(sha==ORIG[url]) if url in ORIG else None)
        if url in ORIG and not o["original_match"]: raise ValueError("original hash mismatch")
        if b.startswith(bytes.fromhex("28b52ffd")):
            with zstd.ZstdDecompressor().stream_reader(io.BytesIO(b)) as f: raw=f.read(EXP+1)
        else: raw=b
        if len(raw)>EXP or not raw.startswith(b"PAR1") or not raw.endswith(b"PAR1"): raise ValueError("parquet envelope")
        table=pq.read_table(io.BytesIO(raw),columns=["symbol","event_type","event_time","received_time","first_update_id","final_update_id","last_update_id","side"])
        counts=Counter(); snapshots=set(); msg_count=0; gaps=0; missing_ids=0; previous=None; prev_key=None
        for r in table.to_pylist():
            if r["symbol"]!=sym: raise ValueError("symbol mismatch")
            typ=r["event_type"]; counts[typ]+=1
            if typ=="snapshot":
                snapshots.add((r["event_time"],r["last_update_id"]))
                previous=r["last_update_id"]; prev_key=None
            elif typ=="update":
                u,U=r["final_update_id"],r["first_update_id"]
                key=(r["event_time"],r["received_time"],U,u)
                if key==prev_key: continue
                prev_key=key; msg_count+=1
                if U is None or u is None or U>u: missing_ids+=1; previous=None; continue
                if previous is not None and U>previous+1: gaps+=1
                previous=max(previous,u) if previous is not None else u
        o.update(status="SCHEMA_READ",rows=len(table),counts=dict(counts),snapshot_ids=[list(v) for v in sorted(snapshots,key=str)],messages=msg_count,within_file_forward_gap_candidates=gaps,missing_or_invalid_ids=missing_ids)
    except Exception as e: o.update(status="ERROR",error=type(e).__name__+": "+str(e))
    return o
def main():
    results=[]
    for sym in SYMS:
        # Current documented endpoint: check same frozen 03–06 hours for backfilled seeds.
        for hour in (3,4,5,6):
            results.append(inspect(sym,DAY+dt.timedelta(hours=hour),True))
        # Search prior contiguous hours from 02 backwards to Dec17 03 UTC, stop at seed candidate.
        for hour in range(2,-22,-1):
            r=inspect(sym,DAY+dt.timedelta(hours=hour),False); results.append(r)
            if r.get("snapshot_ids"): break
    report={"classification":"SEED_SEARCH_ONLY_NOT_RECONSTRUCTED_NOT_ECONOMIC","results":results}
    pathlib.Path("tick_seed_005_report.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
if __name__=="__main__": main()
