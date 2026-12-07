"""SWARM006: fixed 24h curve reconstruction, not full-wallet PnL. Read-only.
Prior cases/creation time from verified run 47060513200; no new token selection.
"""
import json, hashlib, time, pathlib, collections, urllib.request, urllib.error
from swarm005_ledger import Reader,b58d,CPI,TRADE,SWEEP,CREATE,PUMP
OUT=pathlib.Path("swarm006-evidence")
RPC="https://api.mainnet-beta.solana.com"
CASES=[
("74qPx8AdKTfPorqpaBi3upUVm8P5JGQ6hVnR4jT9pump","BsjUobL6QeENJjvbWbxoSjAQT1ZmXHjozXJJEN1sKAZm","6nKfLFJ3f3MpqLhy7hDAD18ZUrZ5ffNG4PC8PfyqtVKE","3nDwbigWVnEUkAcon838B7V9Y5vSbpwbYp1UTz72uNGmsTh2NrVRoJRrPwa324AfG1TdGbivkyZFXCGNAx6UpbXA",1796238365),
("BnmZRMRPmuRPPx5nLaVWcoWioZjkEeFVZxf2pxyqTUVZ","29zdYUAW8PoeM9Aht32ggqbi3AG7BSBfSTeYdnHG6mQQ","97QH4qf3xkU8McjaRZqoGz1Def8w1edccQSXtcAEaav","59juuW81XCQ45PGUAPCkoLJkLKP2uvGQxfKQfeAfeexdNrZZfNZr6hsbS8cksacsgoUS44BQ76wKtzipLvsBenB7",1796238382)]
DEADLINE=0
RECEIPTS=[]
def rpc(method,params):
    assert method in ("getTransaction","getSignaturesForAddress")
    for attempt in range(2):
        if time.monotonic()>DEADLINE:return None
        time.sleep(1.2)
        r={"method":method,"params":params,"attempt":attempt,"requested_at":time.time()}
        try:
            req=urllib.request.Request(RPC,data=json.dumps({"jsonrpc":"2.0","id":1,"method":method,"params":params}).encode(),headers={"Content-Type":"application/json","User-Agent":"CryptoLab-SWARM006-research"})
            with urllib.request.urlopen(req,timeout=10) as f:
                raw=f.read(5_000_001);r["http"]=f.status
            if len(raw)>5_000_000:raise ValueError("oversize")
            r["sha256"]=hashlib.sha256(raw).hexdigest()
            (OUT/(r["sha256"]+".json")).write_bytes(raw)
            obj=json.loads(raw)
            r["received_at"]=time.time()
            RECEIPTS.append(r)
            if "error" in obj:r["rpc_error"]=obj["error"];return None
            if obj.get("result") is None:r["null_result"]=True;return None
            return obj["result"]
        except urllib.error.HTTPError as e:
            r["http"]=e.code;r["error"]=str(e);RECEIPTS.append(r)
            if e.code!=429 or attempt: return None
            try: delay=max(10,int(e.headers.get("Retry-After","10")))
            except ValueError: return None
            if delay>30 or time.monotonic()+delay>DEADLINE:return None
            time.sleep(delay)
        except Exception as e:
            r["error"]=str(e)[:250];RECEIPTS.append(r);return None
    return None
def history(address,start,end,creation=None,maxpages=4):
    rows={};before=None;boundary=False;error=None
    for _ in range(maxpages):
        cfg={"limit":1000,"commitment":"finalized"}
        if before:cfg["before"]=before
        page=rpc("getSignaturesForAddress",[address,cfg])
        if not isinstance(page,list):error="PAGE_UNAVAILABLE";break
        if not page:boundary=True;break
        for x in page:
            if x.get("signature"): rows[x["signature"]]=x
        if any(isinstance(x.get("blockTime"),int) and x["blockTime"]<start for x in page):boundary=True;break
        if len(page)<1000:boundary=True;break
        nxt=page[-1].get("signature")
        if not nxt or nxt==before:error="CURSOR_STALLED";break
        before=nxt
    selected={s:x for s,x in rows.items() if isinstance(x.get("blockTime"),int) and start<=x["blockTime"]<end}
    return selected,dict(total_unique=len(rows),window_unique=len(selected),unknown_time=sum(not isinstance(x.get("blockTime"),int) for x in rows.values()),boundary_reached=boundary,creation_seen=(creation in rows if creation else None),error=error)
def decoded(tx,mint):
    out=[];errors=[]
    if not isinstance(tx,dict) or not isinstance(tx.get("meta"),dict):return out,["NO_META"]
    if tx["meta"].get("err") is not None:return out,errors
    for g in tx["meta"].get("innerInstructions") or []:
        for i,ix in enumerate(g.get("instructions",[])):
            if ix.get("programId")!=PUMP or not ix.get("data"):continue
            try:
                b=b58d(ix["data"])
                if not b.startswith(CPI):continue
                tag=b[8:16];r=Reader(b[16:])
                if tag==TRADE:
                    e=dict(kind="trade",mint=r.key(),legacy_sol_amount=r.u64(),token_raw=r.u64(),buy=r.boolean(),user=r.key(),timestamp=r.i64())
                    for k in ("virtual_sol","virtual_token","real_sol","real_token"):e[k]=r.u64()
                    e.update(fee_recipient=r.key(),fee_bps=r.u64(),protocol_fee=r.u64(),creator=r.key(),creator_fee_bps=r.u64(),creator_fee=r.u64())
                    try:
                        r.boolean()
                        for _ in range(3):r.u64()
                        r.i64()
                        e["instruction"]=r.string();r.boolean()
                        for _ in range(4):r.u64()
                        n=int.from_bytes(r.take(4),"little")
                        if n>1000:raise ValueError("shareholders")
                        r.take(n*34)
                        e.update(quote_mint=r.key(),quote_raw=r.u64(),virtual_quote=r.u64(),real_quote=r.u64(),holder_rewards_bps=r.u64(),holder_rewards=r.u64(),creator_fee_unclaimed=r.u64(),quote_transfer_fee=r.u64(),block0_fee=r.u64())
                        e["full_layout"]=(r.i==len(r.b))
                    except ValueError:e["full_layout"]=False
                elif tag==SWEEP:
                    e=dict(kind="sweep",timestamp=r.i64(),mint=r.key(),curve=r.key(),quote_mint=r.key(),recipient=r.key(),amount_raw=r.u64(),bucket=r.u8())
                    e["full_layout"]=(r.i==len(r.b))
                elif tag==CREATE:
                    for _ in range(3):r.string()
                    e=dict(kind="create",mint=r.key(),curve=r.key(),user=r.key(),creator=r.key(),timestamp=r.i64())
                else:continue
                if e["mint"]==mint:out.append(dict(e,outer=g["index"],inner=i))
            except Exception as ex:errors.append(type(ex).__name__+":"+str(ex)[:100])
    return out,errors
def case(data):
    mint,curve,creator,creation,start=data;end=start+86400
    cr,cs=history(curve,start,end,creation)
    # For small curves inspect every returned transaction; for the active curve prioritize creator-address overlap.
    wr,ws=({},{"not_needed":True}) if len(cr)<=20 else history(creator,start,end)
    overlap=set(cr)&set(wr)
    ordered=sorted(cr,key=lambda s:(cr[s]["slot"],s))
    chosen=ordered if len(ordered)<=20 else sorted(set(ordered[:5])|overlap|({creation} if creation in cr else set()),key=lambda s:(cr[s]["slot"],s))[:60]
    res=dict(mint=mint,curve=curve,creator=creator,window_start=start,window_end_exclusive=end,curve_history=cs,creator_history=ws,overlap=len(overlap),selected=len(chosen),curve_transactions_omitted=len(cr)-len(chosen),rpc_unavailable=0,failed_onchain=0,events=[],decode_errors=[])
    for sig in chosen:
        tx=rpc("getTransaction",[sig,{"encoding":"jsonParsed","commitment":"finalized","maxSupportedTransactionVersion":0}])
        if not isinstance(tx,dict):res["rpc_unavailable"]+=1;continue
        if (tx.get("meta") or {}).get("err") is not None:res["failed_onchain"]+=1;continue
        if not isinstance(tx.get("blockTime"),int) or not start<=tx["blockTime"]<end:res["decode_errors"].append("OUTSIDE_OR_UNKNOWN_TIME");continue
        ev,err=decoded(tx,mint);res["decode_errors"].extend(err)
        for e in ev:res["events"].append(dict(e,signature=sig,slot=tx["slot"]))
    tr=[e for e in res["events"] if e["kind"]=="trade"]
    res["trades_observed"]=len(tr)
    res["creator_buys_observed"]=sum(e["buy"] and e["user"]==creator for e in tr)
    res["creator_sells_observed"]=sum(not e["buy"] and e["user"]==creator for e in tr)
    res["trade_full_layout"]=sum(e.get("full_layout",False) for e in tr)
    sums=collections.defaultdict(lambda:collections.Counter())
    for e in tr:
        if not e.get("full_layout"):continue
        s=sums[e["quote_mint"]];s["trade_count"]+=1;s["fee_assigned_to_original_creator_raw"]+=e["creator_fee"] if e["creator"]==creator else 0
        if e["user"]==creator:s["creator_gross_buy_raw" if e["buy"] else "creator_gross_sell_raw"]+=e["quote_raw"]
    res["observed_quote_groups_raw"]={k:dict(v) for k,v in sums.items()}
    res["sweep_events_observed"]=[e for e in res["events"] if e["kind"]=="sweep" and e["bucket"]==1]
    res["curve_page_and_tx_coverage_candidate"]=bool(cs["boundary_reached"] and cs["creation_seen"] and not cs["unknown_time"] and not cs["error"] and not res["curve_transactions_omitted"] and not res["rpc_unavailable"] and not res["decode_errors"])
    res["full_economic_coverage"]=False
    res["limitations"]="Only curve-address history; no migration, complete transfer inventory, fee-vault payouts, cost basis or independent chain reconciliation. Creator address overlap is not ownership proof. Gross trade amount is not PnL."
    (OUT/(mint+"-report.json")).write_text(json.dumps(res,indent=2))
    print("CASE",json.dumps({k:v for k,v in res.items() if k not in ("events","decode_errors","sweep_events_observed")}),flush=True)
def main():
    global DEADLINE
    OUT.mkdir(exist_ok=False);DEADLINE=time.monotonic()+360
    try:
        for x in CASES:case(x)
    finally:
        (OUT/"receipts.json").write_text(json.dumps(RECEIPTS,indent=2))
        print("RPC_RECEIPTS",len(RECEIPTS),"ECONOMIC_VERDICT=INCONCLUSIVE",flush=True)
if __name__=="__main__":main()
