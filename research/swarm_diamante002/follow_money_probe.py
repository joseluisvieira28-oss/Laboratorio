"""One-shot discovery-only source feasibility. Never sends or signs transactions."""
import asyncio, collections, datetime as dt, hashlib, json, pathlib, re, time, urllib.request
from collect_launches import collect
OUT=pathlib.Path("swarm003-pilot")
RPC="https://api.mainnet-beta.solana.com"
DEX="https://api.dexscreener.com/orders/v1/solana/"
METHODS={"getHealth","getTransaction","getSignaturesForAddress"}
def utc(): return dt.datetime.now(dt.timezone.utc).isoformat()
def read(url,method=None,params=None):
    start=utc()
    record={"url":url,"method":method,"start":start}
    try:
        if method is not None:
            assert url==RPC and method in METHODS
        data=None if method is None else json.dumps({"jsonrpc":"2.0","id":1,"method":method,"params":params or []}).encode()
        req=urllib.request.Request(url,data=data,headers={"Content-Type":"application/json","User-Agent":"SWARM003-read-only-research"})
        with urllib.request.urlopen(req,timeout=8) as r:
            raw=r.read(2_000_001);record["http"]=r.status
        if len(raw)>2_000_000: raise ValueError("response bound")
        record["sha256"]=hashlib.sha256(raw).hexdigest()
        obj=json.loads(raw)
        if method and ("error" in obj or "result" not in obj):
            record["error"]=str(obj.get("error","no result"))[:200];obj=None
        else: obj=obj["result"] if method else obj
    except Exception as e:
        record["error"]=type(e).__name__+":"+str(e)[:200];obj=None
    record["received"]=utc()
    return obj,record
def deltas(tx,mint):
    if not isinstance(tx,dict): return None
    meta=tx.get("meta") or {}
    if meta.get("err") is not None: return None
    pre,post=meta.get("preTokenBalances"),meta.get("postTokenBalances")
    if not isinstance(pre,list) or not isinstance(post,list): return None
    totals=collections.Counter()
    for sign,rows in [(-1,pre),(1,post)]:
        for row in rows:
            if row.get("mint")!=mint: continue
            if not row.get("owner"): return None
            totals[row["owner"]]+=sign*int(row["uiTokenAmount"]["amount"])
    return {"positive_owner_count":sum(v>0 for v in totals.values()),"negative_owner_count":sum(v<0 for v in totals.values()),"positive_raw_total":sum(v for v in totals.values() if v>0),"negative_raw_total":sum(-v for v in totals.values() if v<0)}
def main():
    OUT.mkdir(exist_ok=False)
    path=OUT/"temporary.jsonl"
    status,n=asyncio.run(collect(path,35))
    events=[json.loads(s) for s in path.read_text().splitlines()]
    launches=[json.loads(r["raw"]) for r in events if r["kind"]=="creation"]
    report={"capture_status":status,"unique_launches":n,"cohort":"PILOT_ONLY_NOT_1000_COHORT","capture_start":events[0]["received_utc"],"capture_end":events[-1]["received_utc"],"completeness":False,"cases":[]}
    report["capture_sha256"]=hashlib.sha256(path.read_bytes()).hexdigest()
    report["capture_errors"]=[{k:r.get(k) for k in ("kind","error","detail")} for r in events if r["kind"] in ("source_error","schema_error")]
    health,receipt=read(RPC,"getHealth")
    report["rpc_health"]={"value":health,"receipt":receipt}
    for event in launches[:3]:
        mint=event["mint"];sig=event["signature"];curve=event.get("bondingCurveKey")
        case={"mint":mint,"creation_signature":sig,"receipts":[]}
        tx,r=read(RPC,"getTransaction",[sig,{"encoding":"jsonParsed","commitment":"confirmed","maxSupportedTransactionVersion":0}]);case["receipts"].append(r)
        case["creation_balance_delta"]=deltas(tx,mint)
        if isinstance(curve,str) and re.fullmatch(r"[1-9A-HJ-NP-Za-km-z]{32,44}",curve):
            rows,r=read(RPC,"getSignaturesForAddress",[curve,{"limit":10,"commitment":"confirmed"}]);case["receipts"].append(r)
            case["curve_recent_signatures"]=len(rows) if isinstance(rows,list) else None
            case["creation_in_recent_page"]=any(x.get("signature")==sig for x in rows) if isinstance(rows,list) else None
            case["curve_history_complete"]=False
        orders,r=read(DEX+mint);case["receipts"].append(r)
        if isinstance(orders,dict): orders=orders.get("orders")
        case["paid_orders_observed"]=len(orders) if isinstance(orders,list) else None
        case["order_types_and_times"]=[{k:x.get(k) for k in ("type","status","paymentTimestamp")} for x in orders if isinstance(x,dict)] if isinstance(orders,list) else None
        report["cases"].append(case)
        time.sleep(1)
    path.unlink() # do not publish raw third-party feed
    report["economic_verdict"]="NOT_TESTED"
    (OUT/"report.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
if __name__=="__main__": main()
