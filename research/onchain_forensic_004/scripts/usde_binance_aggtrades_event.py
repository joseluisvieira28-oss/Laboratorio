#!/usr/bin/env python3
"""Reproduce Binance USDEUSDT October 2025 aggregate-trade event summary.

Read-only archive analysis. Aggregated executed prints are not orderbook depth,
queue position, or evidence that a new participant could fill at that price.
Spot timestamps from 2025 onward are interpreted as microseconds.
"""
import argparse,csv,datetime,hashlib,json,zipfile
from collections import defaultdict
from pathlib import Path
EXPECTED="0fd1fd5d10524d545ab08a81e05243b73f5bc274e9746bfbdd97f3e2cb96149c"
UTC=datetime.timezone.utc
def sha(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for b in iter(lambda:f.read(1<<20),b""):h.update(b)
 return h.hexdigest()
def iso(us):return datetime.datetime.fromtimestamp(us/1e6,UTC).isoformat()
def main():
 ap=argparse.ArgumentParser()
 ap.add_argument("--zip",type=Path,required=True)
 ap.add_argument("--output",type=Path,required=True)
 a=ap.parse_args()
 got=sha(a.zip)
 if got!=EXPECTED:raise SystemExit(f"archive SHA mismatch: {got}")
 start=int(datetime.datetime(2025,10,10,20,30,tzinfo=UTC).timestamp()*1e6)
 end=int(datetime.datetime(2025,10,10,23,0,tzinfo=UTC).timestamp()*1e6)
 rows=[];all_count=0;first=None;last=None
 with zipfile.ZipFile(a.zip) as z:
  member=z.namelist()
  if len(member)!=1:raise SystemExit(f"unexpected zip members: {member}")
  with z.open(member[0]) as f:
   for x in csv.reader(line.decode("utf-8") for line in f):
    if not x:continue
    all_count+=1
    if len(x)!=8:raise SystemExit(f"unexpected row width: {len(x)}")
    first=first or x;last=x
    t=int(x[5])
    if start<=t<=end:
     rows.append({"agg_trade_id":int(x[0]),"price":float(x[1]),"quantity_usde":float(x[2]),"first_trade_id":int(x[3]),"last_trade_id":int(x[4]),"timestamp_us":t,"buyer_is_maker":x[6]=="True","best_match":x[7]=="True"})
 mins=defaultdict(list)
 for r in rows:mins[r["timestamp_us"]//60_000_000].append(r)
 minute=[]
 for k,v in sorted(mins.items()):
  minute.append({"minute_utc":iso(k*60_000_000),"low":min(x["price"] for x in v),"high":max(x["price"] for x in v),"base_volume_usde":sum(x["quantity_usde"] for x in v),"quote_volume_usdt":sum(x["quantity_usde"]*x["price"] for x in v),"agg_trade_rows":len(v)})
 minrow=min(rows,key=lambda x:x["price"])
 thresholds={}
 for threshold in [0.65,0.7,0.9,0.95,0.99]:
  v=[x for x in rows if x["price"]<=threshold]
  thresholds[str(threshold)]={"rows":len(v),"first_utc":iso(v[0]["timestamp_us"]) if v else None,"last_utc":iso(v[-1]["timestamp_us"]) if v else None,"usde_quantity":sum(x["quantity_usde"] for x in v),"usdt_notional":sum(x["quantity_usde"]*x["price"] for x in v)}
 out={"source_url":"https://data.binance.vision/data/spot/monthly/aggTrades/USDEUSDT/USDEUSDT-aggTrades-2025-10.zip","window_utc":{"start":"2025-10-10T20:30:00Z","end":"2025-10-10T23:00:00Z","inclusive_end":True},"archive_sha256":got,"all_archive_rows":all_count,"first_raw_row":first,"last_raw_row":last,"window_rows":len(rows),"window_base_volume_usde":sum(x["quantity_usde"] for x in rows),"window_quote_notional_usdt":sum(x["quantity_usde"]*x["price"] for x in rows),"window_min_trade":{**minrow,"timestamp_utc":iso(minrow["timestamp_us"]),"quote_notional_usdt":minrow["price"]*minrow["quantity_usde"]},"threshold_summary":thresholds,"lowest_12_minute_bars":sorted(minute,key=lambda x:x["low"])[:12],"interpretation":["The 0.65 USDT price is an observed executed aggregate trade, not a quote or a new participant's fill.","The aggregated trade quantity is executed volume, not residual liquidity available after that print.","This spot archive does not provide synchronized historical orderbook depth, Bybit trade/depth, DEX state, withdrawal/deposit status, direct redemption eligibility, or total costs.","No PnL or arbitrage return is calculated from this archive."],"read_only":True}
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(out,indent=2)+"\n")
 print(json.dumps({"archive_sha256":got,"all_archive_rows":all_count,"window_rows":len(rows),"window_quote_notional_usdt":out["window_quote_notional_usdt"],"min_trade":out["window_min_trade"],"threshold_summary":thresholds,"lowest_12_minute_bars":out["lowest_12_minute_bars"],"output":str(a.output)},indent=2))
if __name__=="__main__":main()
