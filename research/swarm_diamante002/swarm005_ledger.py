"""Read-only bounded discovery: fixed cases, no keys, no orders.
12h interim horizon; frozen 24h gate remains unchanged. Public RPC and CC-BY archive.
"""
import base64, collections, datetime as dt, hashlib, json, pathlib, struct, time, urllib.request
from follow_money_probe import read, RPC
OUT=pathlib.Path("swarm005-evidence")
CASES=[
("74qPx8AdKTfPorqpaBi3upUVm8P5JGQ6hVnR4jT9pump","3nDwbigWVnEUkAcon838B7V9Y5vSbpwbYp1UTz72uNGmsTh2NrVRoJRrPwa324AfG1TdGbivkyZFXCGNAx6UpbXA"),
("BnmZRMRPmuRPPx5nLaVWcoWioZjkEeFVZxf2pxyqTUVZ","59juuW81XCQ45PGUAPCkoLJkLKP2uvGQxfKQfeAfeexdNrZZfNZr6hsbS8cksacsgoUS44BQ76wKtzipLvsBenB7")]
PUMP="6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwF6P"
IDL_BLOB="62c20458667fe0f1e86bebb683ecb39984dd60b0"
ALPH="123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
CPI=bytes.fromhex("e445a52e51cb9a1d")
CREATE=bytes([27,114,169,77,222,235,99,118])
TRADE=bytes([189,219,127,211,78,230,97,238])
SWEEP=bytes([116,43,77,189,17,122,72,43])
def b58d(s):
    n=0
    for c in s:n=n*58+ALPH.index(c)
    return b"\x00"*(len(s)-len(s.lstrip("1")))+n.to_bytes((n.bit_length()+7)//8,"big")
def b58e(b):
    n=int.from_bytes(b,"big");out=""
    while n:n,r=divmod(n,58);out=ALPH[r]+out
    return "1"*(len(b)-len(b.lstrip(b"\x00")))+out
class Reader:
    def __init__(self,b):self.b=b;self.i=0
    def take(self,n):
        if self.i+n>len(self.b):raise ValueError("truncated event")
        r=self.b[self.i:self.i+n];self.i+=n;return r
    def u64(self):return int.from_bytes(self.take(8),"little")
    def i64(self):return int.from_bytes(self.take(8),"little",signed=True)
    def key(self):return b58e(self.take(32))
    def u8(self):return self.take(1)[0]
    def boolean(self):
        v=self.u8()
        if v not in (0,1):raise ValueError("invalid bool")
        return bool(v)
    def string(self):return self.take(int.from_bytes(self.take(4),"little")).decode("utf8")
def decode(raw):
    if not raw.startswith(CPI):return None
    tag=raw[8:16];r=Reader(raw[16:])
    if tag==CREATE:
        name,symbol,uri=r.string(),r.string(),r.string()
        return dict(kind="create",mint=r.key(),curve=r.key(),user=r.key(),creator=r.key(),timestamp=r.i64())
    if tag==TRADE:
        e=dict(kind="trade",mint=r.key(),legacy_sol_amount_raw=r.u64(),token_amount_raw=r.u64(),is_buy=r.boolean(),user=r.key(),timestamp=r.i64())
        for k in ("virtual_sol_reserves","virtual_token_reserves","real_sol_reserves","real_token_reserves"):e[k]=r.u64()
        e.update(fee_recipient=r.key(),fee_bps=r.u64(),protocol_fee_raw=r.u64(),creator=r.key(),creator_fee_bps=r.u64(),creator_fee_raw=r.u64())
        # prefix-only: quote mint, refunds, buyback and v3 accrued state not validated
        return e
    if tag==SWEEP:
        return dict(kind="sweep",timestamp=r.i64(),mint=r.key(),curve=r.key(),quote_mint=r.key(),recipient=r.key(),amount_raw=r.u64(),bucket=r.u8())
    return None
def events(tx):
    out=[];errors=0
    if not isinstance(tx,dict) or not isinstance(tx.get("meta"),dict) or tx["meta"].get("err") is not None:return out,errors
    for group in tx["meta"].get("innerInstructions") or []:
        for i,ix in enumerate(group.get("instructions",[])):
            if ix.get("programId")!=PUMP or not ix.get("data"):continue
            try:
                e=decode(b58d(ix["data"]))
                if e:out.append(dict(e,outer_index=group["index"],inner_index=i))
            except (ValueError,UnicodeError,KeyError):errors+=1
    return out,errors
def rpc(method,params,receipts):
    value,receipt=read(RPC,method,params);receipts.append(receipt)
    time.sleep(.28)
    return value
def txget(sig,receipts):
    return rpc("getTransaction",[sig,{"encoding":"jsonParsed","commitment":"confirmed","maxSupportedTransactionVersion":0}],receipts)
def case(mint,sig):
    rec={"mint":mint,"signature":sig,"receipts":[],"status":"PARTIAL_SOURCE","events":[],"history_complete":False,"economic_verdict":"NOT_TESTED"}
    tx=txget(sig,rec["receipts"])
    if not tx:return rec
    ev,err=events(tx)
    creation=[e for e in ev if e["kind"]=="create" and e["mint"]==mint]
    rec["creation_decode_errors"]=err;rec["creation_events"]=creation
    # persist raw public creation transaction; no off-chain metadata fetched
    (OUT/(mint+"-creation.json")).write_text(json.dumps(tx))
    if len(creation)!=1 or not isinstance(tx.get("blockTime"),int):rec["status"]="VENUE_OR_CREATION_UNVERIFIED";return rec
    c=creation[0];start=tx["blockTime"];cutoff=start+12*3600
    rec.update(start=start,interim_cutoff=cutoff,final_cutoff=start+24*3600,creator=c["creator"],curve=c["curve"])
    if time.time()<cutoff:rec["status"]="INTERIM_NOT_MATURE";return rec
    rows=[];before=None;reached=False
    for _ in range(4):
        cfg={"limit":1000,"commitment":"confirmed"}
        if before:cfg["before"]=before
        page=rpc("getSignaturesForAddress",[c["curve"],cfg],rec["receipts"])
        if not isinstance(page,list) or not page:break
        rows.extend(page)
        if any(x.get("signature")==sig for x in page):reached=True;break
        before=page[-1].get("signature")
        if not before or len(page)<1000:break
    rec["curve_rows_retrieved"]=len(rows);rec["creation_reached"]=reached
    seen=set();eligible=[]
    for x in rows:
        s=x.get("signature");t=x.get("blockTime")
        if s and s not in seen and isinstance(t,int) and start<=t<=cutoff:
            seen.add(s);eligible.append(x)
    rec["window_signatures"]=len(eligible);rec["unknown_block_time"]=sum(not isinstance(x.get("blockTime"),int) for x in rows)
    # chronological order; no random/winner selection; cap calls and flag incomplete
    eligible.sort(key=lambda x:(x["slot"],x.get("signature","")))
    failures=0;decoded=0;errors=0
    for x in eligible[:35]:
        tr=tx if x["signature"]==sig else txget(x["signature"],rec["receipts"])
        if not tr:failures+=1;continue
        decoded+=1;es,er=events(tr);errors+=er
        for e in es:
            if e.get("mint")==mint:rec["events"].append(dict(e,signature=x["signature"],slot=x["slot"]))
    rec.update(transactions_retrieved=decoded,transaction_failures=failures,event_decode_errors=errors,
               capped=len(eligible)>35,curve_only=True,history_complete=False)
    trades=[e for e in rec["events"] if e["kind"]=="trade"]
    rec["trade_events"]=len(trades)
    rec["creator_as_trader_events"]=sum(e["user"]==c["creator"] for e in trades)
    rec["creator_fee_event_raw_sum_unverified_denomination"]=sum(e["creator_fee_raw"] for e in trades)
    rec["creator_fee_sweep_events"]=[e for e in rec["events"] if e["kind"]=="sweep" and e["bucket"]==1]
    rec["limitations"]="Curve only; no migration or transfers reconciliation, prefix-only trade decode, same-slot order unresolved, fee accrual != payout. Raw amounts are not PnL or verified SOL."
    return rec
def archive():
    url="https://huggingface.co/datasets/loopholetape/pumpfun-launches/resolve/main/data/launches/2026-10-10.parquet"
    expected="834a35d9e17c4af0e132da659a33cb9cee40811188353e96630494cd7face360"
    rec={"url":url,"expected_sha256":expected,"license":"CC BY 4.0 (dataset card)","attribution":"loopholetape, pump.fun launches with outcomes, 2026","status":"BLOCKED"}
    try:
        with urllib.request.urlopen(url,timeout=20) as f:raw=f.read(15_000_001)
        rec["bytes"]=len(raw);rec["sha256"]=hashlib.sha256(raw).hexdigest()
        if len(raw)>15_000_000 or rec["sha256"]!=expected:rec["status"]="HASH_OR_SIZE_MISMATCH";return rec
        import pyarrow.parquet as pq,pyarrow as pa
        p=pq.ParquetFile(pa.BufferReader(raw))
        rec.update(status="HASH_VERIFIED",rows=p.metadata.num_rows,columns=p.schema_arrow.names)
        # schema/row count only: never redistribute dataset bytes
    except Exception as e:rec["error"]=type(e).__name__+":"+str(e)[:250]
    return rec
def main():
    OUT.mkdir(exist_ok=False)
    a=archive();(OUT/"archive.json").write_text(json.dumps(a,indent=2));print("ARCHIVE",json.dumps(a),flush=True)
    for m,s in CASES:
        r=case(m,s);(OUT/(m+"-report.json")).write_text(json.dumps(r,indent=2))
        print("CASE",json.dumps({k:v for k,v in r.items() if k not in ("receipts","events","creator_fee_sweep_events")}),flush=True)
    print("ECONOMIC_VERDICT=NOT_TESTED",flush=True)
if __name__=="__main__":main()
