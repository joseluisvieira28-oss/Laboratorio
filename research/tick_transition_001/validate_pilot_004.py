"""Read-only, 2025-only source validation and D0. Never publishes raw market rows."""
import csv, datetime as dt, hashlib, io, json, pathlib, re, urllib.request, zipfile
from decimal import Decimal as D
import pyarrow.parquet as pq
import zstandard as zstd

ROOT=pathlib.Path(__file__).parent
BASE=int(dt.datetime(2025,12,18,tzinfo=dt.timezone.utc).timestamp())*10**6
SEC=10**6
H=3600*SEC
LIMIT=32*1024*1024
EXP=128*1024*1024
def get(url,limit=LIMIT):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"TickTransitionResearch/0.4"}),timeout=30) as r:
        if r.status!=200: raise ValueError(f"HTTP {r.status}")
        b=r.read(limit+1)
    if len(b)>limit: raise ValueError("size cap")
    return b
def digest(b): return hashlib.sha256(b).hexdigest()
def first_after(rows,t):
    return next(((ts,p) for ts,p in rows if t<=ts<=t+5*SEC),None)
def official(b,url):
    checksum=get(url+".CHECKSUM",4096).decode().split()
    if len(checksum)<2 or checksum[0].lower()!=digest(b) or checksum[1].lstrip("*").split("/")[-1]!=url.split("/")[-1]:
        raise ValueError("publisher checksum mismatch")
    rows=[]; last_id=None; last_time=None
    with zipfile.ZipFile(io.BytesIO(b)) as f:
        names=f.infolist()
        if len(names)!=1 or names[0].filename!=url.split("/")[-1].replace(".zip",".csv") or names[0].file_size>EXP:
            raise ValueError("unexpected ZIP member")
        with f.open(names[0]) as stream:
            for r in csv.reader(io.TextIOWrapper(stream,encoding="utf-8",newline="")):
                if len(r)!=8: raise ValueError("unexpected CSV columns")
                i,p,q,first,last,ts,buyer,best=r
                i,first,last,ts=map(int,(i,first,last,ts))
                p,q=D(p),D(q)
                if not (p.is_finite() and q.is_finite() and p>0 and q>0 and first<=last and BASE<=ts<BASE+24*H and buyer.lower() in ("true","false") and best.lower() in ("true","false")):
                    raise ValueError("bad trade fields")
                if last_id is not None and (i!=last_id+1 or ts<last_time): raise ValueError("ID/time continuity fail")
                last_id,last_time=i,ts
                if BASE+3*H<=ts<BASE+7*H: rows.append((ts,p))
    if last_id is None: raise ValueError("empty tape")
    old,new=D(".0001"),D(".00001")
    new_only=[ts for ts,p in rows if p%new==0 and p%old!=0]
    a=first_after(rows,BASE+5*H+SEC)
    b=first_after(rows,a[0]+60*SEC) if a else None
    diag={"scope":"tape diagnostic only, not fill or H1","rows_03_07":len(rows),"old_grid":sum(p%old==0 for ts,p in rows),"new_grid_only":len(new_only),"off_both":sum(p%new!=0 for ts,p in rows),"first_new_only_us":new_only[0] if new_only else None,"deadline_pair_available":bool(a and b)}
    if a and b:
        ratio=b[1]/a[1]
        diag.update(entry_us=a[0],exit_us=b[0],gross_bps=str((ratio-1)*10000),fee_only_bps={str(f):str((ratio*(1-D(f)/10000)/(1+D(f)/10000)-1)*10000) for f in (10,20,40)})
    return diag
def parquet(b):
    with zstd.ZstdDecompressor().stream_reader(io.BytesIO(b)) as r:
        raw=r.read(EXP+1)
    if len(raw)>EXP or not raw.startswith(b"PAR1") or not raw.endswith(b"PAR1"): raise ValueError("invalid or oversized parquet")
    p=pq.ParquetFile(io.BytesIO(raw))
    out={"rows":p.metadata.num_rows,"schema":str(p.schema_arrow)}
    if "event_type" in p.schema_arrow.names:
        from collections import Counter
        out["event_type_counts"]=dict(Counter(map(str,p.read(columns=["event_type"]).column(0).to_pylist())))
    return out
def main():
    manifest=json.loads((ROOT/"source_receipts_run_46941762150.json").read_text())
    results=[]
    assert len(manifest["results"])==27
    for row in manifest["results"]:
        url=row["url"]
        assert "2025-12-18" in url and re.match(r"https://(data\.binance\.vision/|api\.cryptohftdata\.com/download\?file=binance_spot/)",url)
        out={"url":url}
        try:
            raw=get(url)
            out.update(bytes=len(raw),sha256=digest(raw))
            if len(raw)!=row["bytes"] or digest(raw)!=row["sha256"]:
                out["status"]="ORIGINAL_HASH_MISMATCH"
            else:
                out["status"]="ORIGINAL_HASH_MATCH"
                out["diagnostic"]=official(raw,url) if row["kind"]=="zip" else parquet(raw)
                out["status"]="VALIDATED_FORMAT"
        except Exception as e:
            out.update(status="VALIDATION_ERROR",error=type(e).__name__+": "+str(e))
        results.append(out)
    report={"classification":"D0_DESCRIPTIVE_ONLY_NO_EXECUTION_H1_UNTESTED","results":results}
    pathlib.Path("tick_pilot_004_report.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
if __name__=="__main__": main()
