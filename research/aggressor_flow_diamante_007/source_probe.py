#!/usr/bin/env python3
"""Bounded Hugging Face source probe for AGGRESSOR-FLOW-DIAMANTE-007.

Reads metadata only first, then downloads at most ONE smallest liquidation Parquet
file (<=25 MB) for schema/hash verification. No dataset-wide materialization,
S3 access, credentials, trading, or PnL calculations.
"""
from __future__ import annotations
import hashlib, json, re, sys, time
from collections import Counter
from datetime import datetime, timezone
from pathlib import PurePosixPath
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

DATASET = "Hydromancer/hyperliquid-reservoir"
MAX_JSON = 2_000_000
MAX_FILE = 25_000_000
TIMEOUT = 25
OUT = "source_probe_receipt.json"

class Redirects(HTTPRedirectHandler):
    def __init__(self): self.chain=[]
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        self.chain.append({"status":code,"from":safe_url(req.full_url),"to":safe_url(newurl)})
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def safe_url(url):
    p=urlsplit(url)
    return urlunsplit((p.scheme,p.netloc,p.path,"",""))
def now(): return datetime.now(timezone.utc).isoformat()
def request(url, *, headers=None, method="GET", limit=MAX_JSON, read_body=True):
    h={"User-Agent":"AGGRESSOR-FLOW-DIAMANTE-008-read-only-source-probe/1.0"}
    h.update(headers or {})
    redirs=Redirects(); opener=build_opener(redirs)
    req=Request(url,headers=h,method=method)
    start=now(); t=time.monotonic(); result={"url":safe_url(url),"method":method,"status":None,
      "started_utc":start,"redirects":redirs.chain,"bytes_read":0}
    try:
        with opener.open(req,timeout=TIMEOUT) as r:
            result.update(status=getattr(r,"status",r.getcode()),final_url=safe_url(r.geturl()),
              headers={k.lower():v for k,v in r.headers.items() if k.lower() in
                       ("content-length","content-type","content-range","accept-ranges","etag","last-modified")})
            if read_body:
                body=r.read(limit+1)
                result["bytes_read"]=len(body);result["truncated"]=len(body)>limit
                if result["truncated"]: body=body[:limit]
            else: body=b""
        result["elapsed_ms"]=round((time.monotonic()-t)*1000,2);result["finished_utc"]=now()
        return result,body
    except HTTPError as e:
        result.update(status=e.code,error=f"HTTPError: {e.reason}",final_url=safe_url(e.geturl()),
          headers={k.lower():v for k,v in e.headers.items() if k.lower() in ("content-length","content-type","content-range","accept-ranges")})
    except Exception as e:
        result["error"]=f"{type(e).__name__}: {e}"
    result["elapsed_ms"]=round((time.monotonic()-t)*1000,2);result["finished_utc"]=now()
    return result,b""

def json_get(url):
    rec,body=request(url,limit=MAX_JSON)
    if rec.get("status")!=200 or rec.get("truncated"):
        return rec,None
    try:return rec,json.loads(body)
    except Exception as e:rec["json_error"]=f"{type(e).__name__}: {e}";return rec,None

def main():
    receipt={"study":"AGGRESSOR-FLOW-DIAMANTE-008","status":"SOURCE_BLOCKED",
      "source":DATASET,"s3_requester_pays_used":False,"dataset_bytes_downloaded":0,
      "max_single_file_bytes":MAX_FILE,"steps":{},"integrity":{},"started_utc":now()}
    api="https://huggingface.co/api/datasets/"+DATASET
    meta_rec,meta=json_get(api);receipt["steps"]["dataset_metadata"]=meta_rec
    if not isinstance(meta,dict): return finish(receipt)
    revision=meta.get("sha") or meta.get("id")
    receipt["source_revision"]={"sha":revision,"last_modified":meta.get("lastModified"),
      "license":(meta.get("cardData") or {}).get("license"),
      "private":meta.get("private"),"gated":meta.get("gated")}
    if not revision:return finish(receipt)

    viewer_base="https://datasets-server.huggingface.co"
    for key,path in [("viewer_valid","/is-valid?dataset="+quote(DATASET,safe="/")),
                     ("viewer_size","/size?dataset="+quote(DATASET,safe="/")),
                     ("viewer_parquet","/parquet?dataset="+quote(DATASET,safe="/"))]:
        rec,obj=json_get(viewer_base+path);receipt["steps"][key]=rec
        if key=="viewer_valid" and isinstance(obj,dict):
            receipt["viewer_valid_summary"]={"valid":obj.get("valid"),"error":obj.get("error")}
        if key=="viewer_size" and isinstance(obj,dict):
            size=obj.get("size",{}).get("dataset",{})
            receipt["viewer_size_summary"]={"dataset_num_rows":size.get("num_rows"),
              "dataset_parquet_bytes":size.get("num_bytes_parquet_files"),
              "dataset_original_bytes":size.get("num_bytes_original_files"),
              "configs":[{"config":x.get("config"),"rows":x.get("num_rows"),
                         "parquet_bytes":x.get("num_bytes_parquet_files"),
                         "original_bytes":x.get("num_bytes_original_files")}
                        for x in obj.get("size",{}).get("configs",[])]}
        if key=="viewer_parquet" and isinstance(obj,dict):
            entries=obj.get("parquet_files",[])
            by_config={}
            for x in entries:
                cfg=x.get("config","unknown")
                agg=by_config.setdefault(cfg,{"files":0,"bytes":0})
                agg["files"]+=1;agg["bytes"]+=int(x.get("size") or 0)
            receipt["viewer_parquet_summary"]={"partial":obj.get("partial"),
              "pending":len(obj.get("pending",[])),"failed":len(obj.get("failed",[])),
              "parquet_entries":len(entries),"total_parquet_bytes":sum(int(x.get("size") or 0) for x in entries),
              "by_config":by_config,
              "entries":[{"config":x.get("config"),"split":x.get("split"),"filename":x.get("filename"),
                          "size":x.get("size"),"url":safe_url(x.get("url",""))}
                         for x in entries[:8]]}

    tree="https://huggingface.co/api/datasets/"+DATASET+"/tree/"+quote(revision,safe="")+"/liquidations?recursive=false&expand=true&limit=100"
    tree_rec,items=json_get(tree);receipt["steps"]["tree_liquidations"]=tree_rec
    if not isinstance(items,list):return finish(receipt)
    eligible=[]
    for item in items:
        path=item.get("path","");name=PurePosixPath(path).name
        m=re.fullmatch(r"liquidations_(\d{4}-\d{2})\.parquet",name)
        if not m or item.get("type")!="file":continue
        size=item.get("size")
        lfs=item.get("lfs") or {}
        eligible.append({"month":m.group(1),"path":path,"size":size,
          "lfs_sha256":lfs.get("sha256") or (lfs.get("oid","").removeprefix("sha256:")),
          "lfs_oid":lfs.get("oid")})
    receipt["monthly_liquidation_files"]={"count":len(eligible),"files":eligible}
    if not eligible:return finish(receipt)
    eligible.sort(key=lambda x:(x["size"] if isinstance(x["size"],int) else 10**30,x["month"]))
    sample=eligible[0]
    receipt["sample_selected"]={k:sample[k] for k in ("month","path","size","lfs_sha256","lfs_oid")}
    if not isinstance(sample["size"],int) or sample["size"]>MAX_FILE:
        receipt["sample_blocker"]="No single monthly liquidations file under 25,000,000 bytes; no file downloaded."
        return finish(receipt)

    file_url="https://huggingface.co/datasets/"+DATASET+"/resolve/"+quote(revision,safe="")+"/"+quote(sample["path"],safe="/")+"?download=true"
    range_rec,range_body=request(file_url,headers={"Range":"bytes=0-1023"},limit=1024)
    receipt["steps"]["http_range"]=range_rec
    receipt["range_supported"]=range_rec.get("status")==206
    sample_rec,raw=request(file_url,limit=MAX_FILE)
    receipt["steps"]["sample_download"]=sample_rec
    if sample_rec.get("status")!=200 or sample_rec.get("truncated") or not raw:
        return finish(receipt)
    digest=hashlib.sha256(raw).hexdigest()
    receipt["dataset_bytes_downloaded"]=len(raw)
    receipt["integrity"]={"metadata_size":sample["size"],"download_bytes":len(raw),
      "download_sha256":digest,"lfs_sha256":sample["lfs_sha256"],
      "size_match":len(raw)==sample["size"],
      "sha256_match":(digest==sample["lfs_sha256"] if sample["lfs_sha256"] else None)}
    if not receipt["integrity"]["size_match"] or receipt["integrity"]["sha256_match"] is False:
        return finish(receipt)

    try:
        import pyarrow.parquet as pq
        import io
        table=pq.read_table(io.BytesIO(raw))
        cols=table.schema.names
        summary={"rows":table.num_rows,"columns":[{"name":f.name,"type":str(f.type)} for f in table.schema],
          "required_fields_present":all(x in cols for x in ("timestamp","coin","side","direction","liquidation_method","price","size"))}
        if "coin" in cols:
            summary["coin_counts"]={str(k):int(v) for k,v in Counter(table["coin"].to_pylist()).items()}
        receipt["sample_parquet"]=summary
    except Exception as e: receipt["sample_parquet"]={"error":f"{type(e).__name__}: {e}"}

    # DuckDB remote HTTPFS projection/predicate smoke on that same one small file.
    # This is still a source/schema probe; it does not calculate a strategy return.
    try:
        import duckdb
        con=duckdb.connect(database=":memory:")
        con.execute("INSTALL httpfs; LOAD httpfs; SET http_timeout=20000")
        safe=file_url.replace("'","''")
        query=("SELECT CAST(timestamp AS VARCHAR), coin, side, direction, liquidation_method, price, size "
               f"FROM read_parquet('{safe}') WHERE coin IN ('BTC','ETH') LIMIT 5")
        t=time.monotonic();rows=con.execute(query).fetchall()
        receipt["duckdb_remote"]={"status":"PASS","version":duckdb.__version__,
          "elapsed_ms":round((time.monotonic()-t)*1000,2),"projected_columns":["timestamp","coin","side","direction","liquidation_method","price","size"],
          "rows_returned":len(rows),"sample_values":[[str(v) for v in row] for row in rows]}
        con.close()
    except Exception as e:receipt["duckdb_remote"]={"status":"BLOCKED","error":f"{type(e).__name__}: {e}"}

    if receipt.get("sample_parquet",{}).get("required_fields_present") and receipt.get("integrity",{}).get("size_match") and receipt.get("integrity",{}).get("sha256_match") is not False:
        receipt["status"]="SOURCE_SAMPLE_PASS_ONLY"
    return finish(receipt)

def finish(receipt):
    receipt["finished_utc"]=now()
    with open(OUT,"w",encoding="utf-8") as f:json.dump(receipt,f,indent=2,sort_keys=True)
    print("SOURCE_PROBE_RECEIPT_BEGIN")
    print(json.dumps(receipt,sort_keys=True))
    print("SOURCE_PROBE_RECEIPT_END")
    if receipt.get("status") not in ("SOURCE_SAMPLE_PASS_ONLY",):
        print("SOURCE_PROBE_STATUS",receipt.get("status"),flush=True)
    return receipt

if __name__=="__main__":
    r=main()
    if not isinstance(r,dict) or r.get("status")!="SOURCE_SAMPLE_PASS_ONLY":sys.exit(2)
