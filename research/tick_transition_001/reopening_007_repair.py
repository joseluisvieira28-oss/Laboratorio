"""D1: scheduled reopening descriptive diagnostics; no orders or claimed execution."""
import csv,datetime as dt,gzip,hashlib,io,json,pathlib,tarfile,urllib.request,urllib.error,zipfile
from decimal import Decimal as D
from collections import Counter
ROOT=pathlib.Path(__file__).parent
CAP=256*1024*1024
EXP=2*1024*1024*1024
def stamp(v):
    n=D(str(v))
    if D("1e9")<=n<D("1e10"): n*=1000
    elif D("1e15")<=n<D("1e16"): n/=1000
    elif not D("1e12")<=n<D("1e13"): raise ValueError("unknown timestamp unit")
    return int(n)
def get(url,receipt):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"MarketRulesResearch/0.7"}),timeout=60) as r:
        receipt["http"]=r.status
        if r.status!=200: raise ValueError("unexpected response")
        b=r.read(CAP+1)
    if len(b)>CAP: raise ValueError("compressed cap")
    receipt.update(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
    return b
def err(o,e):
    o.update(status="ERROR",error=type(e).__name__+": "+str(e))
def choose(row,keys):
    for k in keys:
        if k in row and row[k] not in (None,""): return row[k]
    raise ValueError("missing column "+str(keys))
def tape(raw,venue,sym,h,r,grid):
    out={}; records=[]; count=0; seen=set(); order_errors=0; prev=None
    def read(f):
        nonlocal count,prev,order_errors
        reader=csv.DictReader(io.TextIOWrapper(f,encoding="utf-8-sig",newline=""))
        out["columns"]=reader.fieldnames
        for row in reader:
            t=stamp(choose(row,("ts","timestamp","time","tradeTime","trade_time","created_time")))
            p=D(choose(row,("px","price","trade_price")))
            q=D(choose(row,("sz","size","volume","qty","quantity")))
            if not(p.is_finite() and q.is_finite() and p>0 and q>0): raise ValueError("invalid trade")
            if any(str(v).replace("-","")!=sym.replace("-","") for v in (row.get("instId",sym),row.get("instrument_name",sym))): raise ValueError("instrument mismatch")
            if prev is not None and t<prev: order_errors+=1
            prev=t;count+=1
            if count>5000000: raise ValueError("row cap")
            if h-120000<=t<=r+60000:
                tid=next((row[k] for k in ("tradeId","trade_id","id","trdMatchID") if row.get(k)),None)
                if tid is not None and tid in seen: raise ValueError("duplicate trade id in event window")
                if tid is not None: seen.add(tid)
                records.append((t,p))
    if venue=="OKX":
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            fs=[v for v in z.infolist() if not v.is_dir()]
            if len(fs)!=1 or fs[0].file_size>EXP: raise ValueError("unexpected archive")
            with z.open(fs[0]) as f: read(f)
    else:
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as f: read(f)
    if not count: raise ValueError("empty trades")
    records.sort(key=lambda x:x[0])
    halt=[(t,p) for t,p in records if h<=t<r]
    post=[(t,p) for t,p in records if r<=t<=r+60000]
    quotes={}
    for t in grid:
        m=next(((ts,p) for ts,p in reversed(records) if ts<=t),None)
        if m and t-m[0]<=5000: quotes[str(t)]={"ts":m[0],"price":str(m[1])}
    out.update(rows=count,event_window_rows=len(records),source_time_reversals=order_errors,halt_prints=len(halt),first_post_ms=post[0][0]-r if post else None,halt_first_price=str(halt[0][1]) if halt else None,halt_last_price=str(halt[-1][1]) if halt else None,halt_return_bps=str((halt[-1][1]/halt[0][1]-1)*10000) if halt else None,grid=quotes)
    return out
def book(raw,venue,sym,h,r,depth):
    counts=Counter(); b={}; a={}; seed=False; prev=None; last=None; sample=None; outputs={}; time_reverse=0; gaps=0; absent_seq=0; seeded_post=False
    invalid=Counter(); first_invalid=None
    targets=[h-1000,r+1000,r+5000,r+30000,r+60000]
    i=0
    def save_until(t):
        nonlocal i
        while i<len(targets) and targets[i]<t:
            k=targets[i]
            if sample and 0<=k-sample["ts"]<=1000 and (k<r or sample["ts"]>=r):
                outputs[str(k)]=dict(sample)
            i+=1
    def consume(f):
        nonlocal seed,prev,last,sample,time_reverse,gaps,absent_seq,seeded_post,first_invalid
        used=0
        for line in f:
            used+=len(line)
            if used>EXP or len(line)>8*1024*1024: raise ValueError("expanded cap")
            if not line.strip(): continue
            obj=json.loads(line)
            if not isinstance(obj,dict): raise ValueError("unknown message")
            typ=obj.get("action",obj.get("type"))
            data=obj.get("data",obj)
            if isinstance(data,list):
                if len(data)!=1: raise ValueError("multi message")
                data=data[0]
            if not isinstance(data,dict): raise ValueError("unknown data")
            t=stamp(choose({**obj,**data},("ts","timestamp","time","cts")))
            if any(str(v).replace("-","")!=sym.replace("-","") for v in (data.get("s",sym),data.get("instId",sym),obj.get("arg",{}).get("instId",sym))): raise ValueError("symbol mismatch")
            if last is not None and t<last:
                time_reverse+=1;seed=False;sample=None
            save_until(t)
            last=t
            counts[str(typ)]+=1
            if typ not in ("snapshot","update","delta"): raise ValueError("unknown action")
            seq=data.get("seqId",data.get("u")); ps=data.get("prevSeqId")
            if seq is None or (typ!="snapshot" and ps is None): absent_seq+=1
            if typ=="snapshot":
                b.clear();a.clear();seed=True;prev=None
            elif prev is not None and ps is not None and int(ps)!=prev:
                gaps+=1;seed=False;sample=None
            elif prev is not None and seq is not None and int(seq)<prev:
                gaps+=1;seed=False;sample=None
            if seq is not None: prev=int(seq)
            # Validate whole event before applying any level. Invalid events poison the book until a fresh snapshot.
            validated=[]; reason=None
            for levels,side in ((data.get("bids",data.get("b",[])),b),(data.get("asks",data.get("a",[])),a)):
                for row in levels:
                    try:
                        p,q=D(str(row[0])),D(str(row[1]))
                        if not(p.is_finite() and q.is_finite()): reason="nonfinite"
                        elif p<=0: reason="nonpositive_price_zero_qty" if q==0 else "nonpositive_price_nonzero_qty"
                        elif q<0: reason="negative_quantity"
                        else: validated.append((side,p,q))
                    except Exception: reason="malformed_level"
                    if reason: break
                if reason: break
            if reason:
                invalid[reason]+=1
                if first_invalid is None: first_invalid=t
                seed=False;sample=None;b.clear();a.clear();continue
            if not seed: continue
            for side,p,q in validated:
                if q==0: side.pop(p,None)
                else: side[p]=q
            # trim to advertised published depth, no assumption beyond it
            if len(b)>depth:
                for p in sorted(b,reverse=True)[depth:]: del b[p]
            if len(a)>depth:
                for p in sorted(a)[depth:]: del a[p]
            if t<h-2000 or t>r+61000: continue
            if not b or not a or max(b)>=min(a): sample=None;continue
            if t>=r: seeded_post=True
            bid,ask=max(b),min(a)
            sample={"ts":t,"bid":str(bid),"ask":str(ask),"bid_qty":str(b[bid]),"ask_qty":str(a[ask]),"spread_bps":str((ask-bid)/((ask+bid)/2)*10000),"sequence_certified":False}
    if venue=="OKX":
        with tarfile.open(fileobj=io.BytesIO(raw),mode="r|gz") as z:
            n=0
            for member in z:
                if not member.isfile(): continue
                n+=1
                if n>1 or member.size>EXP: raise ValueError("archive member cap")
                with z.extractfile(member) as f: consume(f)
            if n!=1: raise ValueError("no data member")
    else:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            fs=[v for v in z.infolist() if not v.is_dir()]
            if len(fs)!=1 or fs[0].file_size>EXP: raise ValueError("archive member")
            with z.open(fs[0]) as f: consume(f)
    save_until(10**16)
    return {"messages":dict(counts),"invalid_event_counts":dict(invalid),"first_invalid_event_ms":first_invalid,"missing_sequence_link_messages":absent_seq,"sequence_gap_candidates":gaps,"timestamp_reversals":time_reverse,"post_halt_seeded_message":seeded_post,"samples":outputs,"classification":"INDICATIVE_ONLY_NO_RECEIPT_CLOCK_OR_CERTIFIED_SEQUENCE"}
def main():
    source=json.loads((ROOT/"fronts_receipts_run_47907710477.json").read_text())
    urls={(x["symbol"],x["module"]):x["response"]["data"][0]["details"][0]["groupDetails"][0]["url"] for x in source["results"] if x["front"]=="A02_A04"}
    prior=json.loads((ROOT/"reopening_receipts_run_47910137923.json").read_text())
    prior_by={x["symbol"]:x["sources"] for x in prior["results"]}
    report=[]
    for sym,date,hh,mm in (("OL-USDT","2025-04-30",7,9),("IP-USDT","2025-09-19",7,3)):
        h=int(dt.datetime.fromisoformat(date).replace(hour=hh,minute=mm,tzinfo=dt.timezone.utc).timestamp()*1000);r=h+120000
        grid=list(range(h-60000,r+60001,1000));symbol=sym.replace("-","")
        result={"symbol":sym,"date":date,"scheduled_halt_ms":h,"scheduled_reopen_ms":r,"sources":{}}
        for venue,kind,url,depth in (("OKX","trades",urls[(sym,1)],0),("Bybit","trades",f"https://public.bybit.com/spot/{symbol}/{symbol}_{date}.csv.gz",0),("OKX","book",urls[(sym,4)],400),("Bybit","book",f"https://quote-saver.bycsi.com/orderbook/spot/{symbol}/{date}_{symbol}_ob200.data.zip",200)):
            key=venue+"_"+kind
            original=prior_by[sym][key]
            if key=="Bybit_book":
                result["sources"][key]={**original,"reused_from_run":47910137923};continue
            o={"url":url};result["sources"][key]=o
            try:
                try: raw=get(url,o)
                except urllib.error.HTTPError as e:
                    if venue!="Bybit" or kind!="book" or e.code!=404: raise
                    url=url.replace("ob200","ob500");o["fallback_url"]=url;depth=500;raw=get(url,o)
                if o["sha256"]!=original["sha256"] or o["bytes"]!=original["bytes"]: raise ValueError("original archive hash or size mismatch")
                o["diagnostic"]=tape(raw,venue,sym,h,r,grid) if kind=="trades" else book(raw,venue,sym,h,r,depth)
                o["status"]="PARSED"
            except Exception as e: err(o,e)
        x=result["sources"].get("OKX_trades",{}).get("diagnostic",{}).get("grid",{})
        y=result["sources"].get("Bybit_trades",{}).get("diagnostic",{}).get("grid",{})
        paired=[]
        for t in grid:
            k=str(t)
            if h<=t<r or k not in x or k not in y: continue
            if t>=r and (x[k]["ts"]<r or y[k]["ts"]<r): continue
            paired.append({"offset_ms":t-r,"reference_gap_bps":str((D(x[k]["price"])/D(y[k]["price"])-1)*10000)})
        result["paired_trade_reference_only"]=paired
        ob=result["sources"].get("OKX_book",{}).get("diagnostic",{}).get("samples",{})
        bb=result["sources"].get("Bybit_book",{}).get("diagnostic",{}).get("samples",{})
        both=[]
        for k in sorted(set(ob)&set(bb),key=int):
            x,y=ob[k],bb[k]; pair={"offset_ms":int(k)-r,"quote_only":True,"okx_age_ms":int(k)-x["ts"],"bybit_age_ms":int(k)-y["ts"],"directions":{}}
            for name,buy,sell in (("buy_OKX_sell_Bybit",x,y),("buy_Bybit_sell_OKX",y,x)):
                ask,bid=D(buy["ask"]),D(sell["bid"]);q=min(D(buy["ask_qty"]),D(sell["bid_qty"]))
                pair["directions"][name]={"gross_bbo_gap_bps":str((bid/ask-1)*10000),"best_level_base_qty":str(q),"best_level_buy_notional_usdt":str(q*ask)}
            both.append(pair)
        result["paired_bbo_indicative_only"]=both
        for v in ("OKX_trades","Bybit_trades"):
            result["sources"][v].get("diagnostic",{}).pop("grid",None)
        report.append(result)
    payload={"classification":"D1_FORMAT_REPAIR_DESCRIPTIVE_ONLY_E1_UNTESTED","results":report}
    pathlib.Path("reopening_007_repair_report.json").write_text(json.dumps(payload,indent=2))
    print(json.dumps(payload,indent=2))
if __name__=="__main__":main()
