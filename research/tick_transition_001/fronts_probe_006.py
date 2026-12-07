"""2025 source and quantity diagnostics only; no orders, credentials or raw publication."""
import csv,datetime as dt,hashlib,io,json,pathlib,time,urllib.request,urllib.parse,zipfile
from decimal import Decimal as D, ROUND_FLOOR
UTC=dt.timezone.utc
CAP=32*1024*1024
EXP=256*1024*1024
def get(url,cap=CAP):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"MarketRulesResearch/0.6"}),timeout=25) as r:
        if r.status!=200: raise ValueError(f"HTTP {r.status}")
        b=r.read(cap+1)
    if len(b)>cap: raise ValueError("size limit")
    return b
def step(symbol):
    url=f"https://data.binance.vision/data/spot/daily/aggTrades/{symbol}/{symbol}-aggTrades-2025-04-17.zip"
    o={"front":"A03","symbol":symbol,"url":url}
    try:
        b=get(url); sha=hashlib.sha256(b).hexdigest()
        o.update(bytes=len(b),sha256=sha)
        c=get(url+".CHECKSUM",4096).decode().split()
        if len(c)<2 or c[0].lower()!=sha or c[1].lstrip("*").split("/")[-1]!=url.split("/")[-1]: raise ValueError("publisher checksum")
        base=int(dt.datetime(2025,4,17,tzinfo=UTC).timestamp())*10**6
        target=base+7*3600*10**6
        count=0; prev=None; prior=None; witness=None
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            members=z.infolist()
            if len(members)!=1 or members[0].filename!=url.split("/")[-1].replace(".zip",".csv") or members[0].file_size>EXP: raise ValueError("archive member")
            with z.open(members[0]) as f:
                for row in csv.reader(io.TextIOWrapper(f,encoding="utf-8",newline="")):
                    if len(row)!=8: raise ValueError("columns")
                    i,p,q,lo,hi,t,side,best=row
                    i,t,lo,hi=map(int,(i,t,lo,hi)); p,q=D(p),D(q)
                    if not(p.is_finite() and q.is_finite() and p>0 and q>0 and lo<=hi and base<=t<base+86400*10**6 and side.lower() in ("true","false") and best.lower() in ("true","false")): raise ValueError("trade fields")
                    if prev is not None and (i!=prev+1 or t<prior): raise ValueError("sequence/time")
                    prev,prior=i,t;count+=1
                    if witness is None and target<=t<=target+5*10**6: witness=(t,p)
        if not count: raise ValueError("empty")
        o.update(status="VALIDATED",daily_aggregate_rows=count,witness_available=witness is not None)
        if witness:
            t,p=witness
            results=[]
            for B in map(D,(100,250,500,1000)):
                old=(B/p).to_integral_value(rounding=ROUND_FLOOR)
                new=(B/p/D(".1")).to_integral_value(rounding=ROUND_FLOOR)*D(".1")
                results.append({"budget_usdt":str(B),"old_unused_usdt":str(B-old*p),"new_unused_usdt":str(B-new*p),"reduced_unused_usdt":str((new-old)*p)})
            o.update(witness_us=t,price_usdt=str(p),rounding_only=results)
    except Exception as e: o.update(status="ERROR",error=type(e).__name__+": "+str(e))
    return o
def catalog(front,symbol,date,module):
    tz=UTC if module==4 else dt.timezone(dt.timedelta(hours=8))
    day=dt.datetime.fromisoformat(date).replace(tzinfo=tz)
    begin=int(day.timestamp()*1000); end=begin+86400000-1
    url="https://www.okx.com/api/v5/public/market-data-history?"+urllib.parse.urlencode(dict(module=module,instType="SPOT",instIdList=symbol,dateAggrType="daily",begin=begin,end=end))
    o={"front":front,"symbol":symbol,"date":date,"module":module,"url":url}
    try:
        b=get(url,1024*1024); response=json.loads(b)
        o.update(status="CATALOG_RESPONSE",bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),response=response)
    except Exception as e: o.update(status="ERROR",error=type(e).__name__+": "+str(e))
    return o
def main():
    out=[step(s) for s in ("OMUSDT","XRPUSDT")]
    cases=[("A02_A04","OL-USDT","2025-04-30"),("A02_A04","IP-USDT","2025-09-19"),("A03_MIN_SIZE","DOGS-USDT","2025-03-10"),("A03_MIN_SIZE","GOAT-USDT","2025-03-10")]
    cases += [("A05",s+"-USDT","2025-12-18") for s in ("ACH","LINEA","MINA","S","WCT","ZEN")]
    for front,symbol,date in cases:
        for m in (1,4):
            time.sleep(.6);out.append(catalog(front,symbol,date,m))
    report={"classification":"SOURCE_CATALOG_AND_ROUNDING_ONLY_NO_TRADING_PNL","results":out}
    pathlib.Path("market_rules_006_report.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
if __name__=="__main__": main()
