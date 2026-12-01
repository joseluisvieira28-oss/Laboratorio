#!/usr/bin/env python3
"""Frozen-parameter liquidation episode census; not an economic verdict.

Downloads only the 17 monthly Hydromancer liquidation Parquets (expected total
~320 MB), verifies each file SHA against the pinned HF LFS tree, then screens
BTC/ETH market sell liquidations. No fills, books, price outcomes or PnL read.
"""
from __future__ import annotations
import hashlib, io, json, math, sys, time
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
from urllib.parse import quote, urlsplit, urlunsplit
from urllib.request import Request, urlopen

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from sortedcontainers import SortedList

DATASET="Hydromancer/hyperliquid-reservoir"
REVISION="6b40203b4363771c26d4b1ecfda7dca92263e3d4"
MONTHLY_TOTAL_EXPECTED=319_984_459
MAX_TOTAL=400_000_000
MAX_ONE=35_000_000
TIMEOUT=60
OUT="episode_census_receipt.json"
GRID_START=datetime(2025,7,1,tzinfo=timezone.utc)
GRID_END=datetime(2026,11,18,tzinfo=timezone.utc)
EXEC_START=datetime(2025,12,15,tzinfo=timezone.utc)
LOOKBACK_MIN=30*24*60
WINDOW_MIN=10
COOLDOWN_MIN=4*60
INTERASSET_CLUSTER_MIN=10


def get_bytes(url, cap):
    req=Request(url,headers={"User-Agent":"AGGRESSOR-FLOW-DIAMANTE-008-census/1.0"})
    start=time.monotonic()
    with urlopen(req,timeout=TIMEOUT) as r:
        status=r.status; headers={k.lower():v for k,v in r.headers.items()}
        data=r.read(cap+1); final=r.geturl()
    elapsed=round((time.monotonic()-start)*1000,2)
    if status!=200:raise RuntimeError(f"HTTP_{status} {url}")
    if len(data)>cap:raise RuntimeError(f"BYTE_CAP {len(data)}>{cap} {url}")
    return data,{"url":url,"final_host":urlsplit(final).netloc,"http":status,
      "bytes":len(data),"elapsed_ms":elapsed,"content_length":headers.get("content-length"),
      "etag":headers.get("etag"),"sha256":hashlib.sha256(data).hexdigest()}


def quantile95_nearest_rank(values):
    # Same nearest-rank q95 convention used by LIQMAP-004's frozen implementation.
    return values[math.ceil(.95*len(values))-1]


def main():
    receipt={"lab":"AGGRESSOR-FLOW-DIAMANTE-008","phase":"LIQUIDATION_EPISODE_CENSUS_CORRECTED",
      "status":"SOURCE_BLOCKED","revision":REVISION,"license":"cc-by-4.0",
      "no_fills_read":True,"no_orderbooks_read":True,"no_price_outcomes":True,
      "no_pnl":True,"s3_requester_pays":False,"files":[],"filters":{
        "market":"BTC/ETH perps only","forced_side":"long positions liquidated by sells",
        "method":"market only; backstop excluded","rolling_window_minutes":10,
        "threshold":"strictly greater than nearest-rank 95th percentile of previous 30d 10m windows",
        "decision_timestamp":"start of minute immediately after the tenth completed 1m bucket; no incomplete minute used",
        "minimum_distinct_addresses":3,"per_asset_cooldown_minutes":COOLDOWN_MIN,
        "cross_asset_cluster_minutes":COOLDOWN_MIN,
        "cluster_rule":"merge all assets/events within 4h from first event; 500 gate counts market episodes, not asset rows","execution_period_start":"2025-12-15 UTC"}}
    api=f"https://huggingface.co/api/datasets/{DATASET}/tree/{REVISION}/liquidations?recursive=false&expand=true&limit=100"
    raw,rec=get_bytes(api,2_000_000);receipt["tree_receipt"]=rec;items=json.loads(raw)
    monthly=[]
    for x in items:
        path=x.get("path","")
        if x.get("type")=="file" and path.startswith("liquidations/liquidations_") and path.endswith(".parquet"):
            lfs=x.get("lfs") or {}
            monthly.append({"path":path,"size":int(x["size"]),"sha":lfs.get("sha256") or lfs.get("oid","").removeprefix("sha256:")})
    monthly.sort(key=lambda x:x["path"])
    total=sum(x["size"] for x in monthly)
    receipt["month_file_count"]=len(monthly);receipt["expected_total_bytes"]=total
    if len(monthly)!=17 or total!=MONTHLY_TOTAL_EXPECTED or total>MAX_TOTAL:
        receipt["status"]="SOURCE_BLOCKED";receipt["reason"]="monthly inventory mismatch / total cap";return finish(receipt)
    cols=["timestamp","coin","side","direction","liquidation_method","price","size","address"]
    raw_rows={c:[] for c in ("BTC","ETH")}
    distribution={c:{"method":Counter(),"side":Counter(),"direction":Counter(),"selected_rows":0} for c in raw_rows}
    for meta in monthly:
        url=f"https://huggingface.co/datasets/{DATASET}/resolve/{REVISION}/{quote(meta['path'],safe='/')}?download=true"
        data,fr=get_bytes(url,MAX_ONE)
        if len(data)!=meta["size"]:raise RuntimeError(f"SIZE_MISMATCH {meta['path']}")
        if meta["sha"] and fr["sha256"]!=meta["sha"]:raise RuntimeError(f"SHA256_MISMATCH {meta['path']}")
        table=pq.read_table(io.BytesIO(data),columns=cols)
        if table.num_rows<1:raise RuntimeError(f"EMPTY_MONTH {meta['path']}")
        # Keep only relevant assets in memory; wallets are used only in RAM for distinct-account counts.
        t=table.to_pylist()
        for row in t:
            coin=row["coin"]
            if coin not in raw_rows:continue
            dist=distribution[coin]
            dist["method"][str(row["liquidation_method"])]+=1
            dist["side"][str(row["side"])]+=1
            dist["direction"][str(row["direction"])]+=1
            direction=str(row["direction"]).lower()
            # Frozen target is market-executed long liquidation sell flow only.
            if str(row["liquidation_method"]).lower()!="market" or str(row["side"]).lower()!="sell" or "long" not in direction:
                continue
            ts=row["timestamp"]
            if ts.tzinfo is None:ts=ts.replace(tzinfo=timezone.utc)
            ts=ts.astimezone(timezone.utc)
            if not (GRID_START<=ts<GRID_END):continue
            px=float(row["price"]);size=float(row["size"])
            if not math.isfinite(px) or not math.isfinite(size) or px<=0 or size<=0:continue
            minute=int(ts.timestamp()//60)
            raw_rows[coin].append((minute,px*size,str(row["address"] or "")))
            dist["selected_rows"]+=1
        receipt["files"].append({k:fr[k] for k in ("url","final_host","http","bytes","elapsed_ms","etag","sha256")})
        print("MONTH_INTEGRITY",meta["path"],fr["bytes"],fr["sha256"],"rows",table.num_rows,flush=True)
    receipt["monthly_bytes_downloaded"]=sum(x["bytes"] for x in receipt["files"])
    receipt["monthly_sha_all_match"]=True
    receipt["row_distributions"]={coin:{k:dict(v) if isinstance(v,Counter) else v for k,v in d.items()} for coin,d in distribution.items()}

    start_min=int(GRID_START.timestamp()//60);end_min=int(GRID_END.timestamp()//60);n=end_min-start_min
    events_by_asset={}
    for coin,rows in raw_rows.items():
        vols=np.zeros(n,dtype=np.float64);minute_users=defaultdict(set)
        for minute,notional,address in rows:
            i=minute-start_min
            if 0<=i<n:
                vols[i]+=notional
                if address:minute_users[i].add(address)
        cumulative=np.concatenate(([0.0],np.cumsum(vols,dtype=np.float64)))
        w10=cumulative[WINDOW_MIN:]-cumulative[:-WINDOW_MIN]
        events=[];last=None;raw_trigger_count=0
        lo_idx=LOOKBACK_MIN
        eligible_idx=max(lo_idx,int(EXEC_START.timestamp()//60)-start_min-WINDOW_MIN+1)
        prior=SortedList(float(x) for x in w10[eligible_idx-LOOKBACK_MIN:eligible_idx])
        qidx=math.ceil(.95*LOOKBACK_MIN)-1
        for j in range(eligible_idx,len(w10)):
            current=float(w10[j]); threshold=float(prior[qidx]); end_i=j+WINDOW_MIN-1
            t_min=start_min+end_i
            decision_min=t_min+1
            if decision_min*60>=int(EXEC_START.timestamp()) and current>0 and current>threshold:
                accounts=set()
                for k in range(max(0,end_i-WINDOW_MIN+1),end_i+1):accounts.update(minute_users.get(k,()))
                if len(accounts)>=3:
                    raw_trigger_count+=1
                    if last is None or t_min-last>=COOLDOWN_MIN:
                        ts=datetime.fromtimestamp(decision_min*60,tz=timezone.utc)
                        events.append({"asset":coin,"time":ts.isoformat(),"minute":decision_min,"trigger_window_end_minute":t_min,
                          "forced_sell_usd":round(current,6),"past_30d_q95_usd":round(threshold,6),
                          "distinct_accounts":len(accounts)})
                        last=t_min
            if j>=LOOKBACK_MIN:
                prior.remove(float(w10[j-LOOKBACK_MIN]))
            prior.add(current)
        events_by_asset[coin]={"raw_trigger_windows":raw_trigger_count,"events":events,
          "event_count":len(events),"eligible_from_utc":EXEC_START.isoformat()}
        print("ASSET_CENSUS",coin,"selected_rows",distribution[coin]["selected_rows"],
          "raw_windows",raw_trigger_count,"cooldown_events",len(events),flush=True)

    # Freeze requires independent market episodes: merge BTC/ETH events and
    # overlapping signals into a single 4h cluster before counting the 500 gate.
    all_events=sorted([e for es in events_by_asset.values() for e in es["events"]],key=lambda x:x["minute"])
    clusters=[]
    for e in all_events:
        if clusters and e["minute"]-clusters[-1]["first_minute"]<COOLDOWN_MIN:
            cl=clusters[-1];cl["assets"].add(e["asset"]);cl["events"].append(e);cl["last_minute"]=e["minute"]
        else:clusters.append({"first_minute":e["minute"],"last_minute":e["minute"],"assets":{e["asset"]},"events":[e]})
    for c in clusters:c["assets"]=sorted(c["assets"])
    receipt["asset_events"]={k:{z:v for z,v in item.items() if z!="events"} for k,item in events_by_asset.items()}
    receipt["cross_asset_clusters"]=len(clusters)
    receipt["cluster_counts_by_month"]={}
    for c in clusters:
        m=datetime.fromtimestamp(c["first_minute"]*60,tz=timezone.utc).strftime("%Y-%m")
        receipt["cluster_counts_by_month"][m]=receipt["cluster_counts_by_month"].get(m,0)+1
    receipt["status"]="EPISODE_SAMPLE_PASS" if len(clusters)>=500 and all(events_by_asset[c]["event_count"]>0 for c in raw_rows) else "INSUFFICIENT_EVIDENCE"
    receipt["next_action"]="Proceed with frozen fills, L2 execution, benchmarks and holdout." if receipt["status"]=="EPISODE_SAMPLE_PASS" else "Do not lower the 500-cluster gate; no economic promotion."
    receipt["clusters"]=[{"cluster_id":f"AF008-{i+1:04d}","first_time":datetime.fromtimestamp(c["first_minute"]*60,tz=timezone.utc).isoformat(),"last_time":datetime.fromtimestamp(c["last_minute"]*60,tz=timezone.utc).isoformat(),"assets":c["assets"],"events":c["events"]} for i,c in enumerate(clusters)]
    receipt["cluster_sample"]=receipt["clusters"][:20]
    receipt["input_coverage"]={"grid_start":GRID_START.isoformat(),"grid_end_exclusive":GRID_END.isoformat(),"execution_start":EXEC_START.isoformat(),"monthly_files_present":len(receipt["files"]),"expected_monthly_files":17,"monthly_sha_all_match":receipt.get("monthly_sha_all_match",False)}
    return finish(receipt)


def finish(receipt):
    receipt["finished_utc"]=datetime.now(timezone.utc).isoformat()
    with open(OUT,"w",encoding="utf-8") as f:json.dump(receipt,f,indent=2,sort_keys=True)
    print("EPISODE_CENSUS_RECEIPT_BEGIN")
    print(json.dumps(receipt,sort_keys=True))
    print("EPISODE_CENSUS_RECEIPT_END")
    return receipt

if __name__=="__main__":
    r=main()
    print("EPISODE_CENSUS_STATUS",r["status"],flush=True)
    if r["status"]=="SOURCE_BLOCKED":sys.exit(2)
