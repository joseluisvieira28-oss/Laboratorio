#!/usr/bin/env python3
"""One frozen O01 Curve 3pool historical quote round-trip at 5 capital sizes.

Uses only public read-only Ethereum JSON-RPC block headers and eth_call. Batch
requests limit endpoint overhead. Quotes are not fills or trade executions.
"""
import argparse,csv,hashlib,json,time,urllib.request
from decimal import Decimal,ROUND_DOWN
from pathlib import Path
import pandas as pd
import pyarrow.parquet as pq

RPC="https://eth.drpc.org"
POOL="0xbEbc44782C7dB0a1A60Cb6fe97d0b483032FF1C7"
SEL="5e0d443f"
SIG_SHA="9ff22f2b3697165563e9cda3dd62991290e112cfaa52b9867ac4526c0b038a19"
BLOCKS_SHA="ad4da16c31680f94b4ee7b14b61470ffb10d32745f82ca1035a6e909be60660c"
def sha(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for b in iter(lambda:f.read(1<<20),b""):h.update(b)
 return h.hexdigest()
def post(payload):
 body=json.dumps(payload).encode()
 req=urllib.request.Request(RPC,data=body,headers={"Content-Type":"application/json","User-Agent":"ONCHAIN-FORENSIC-DIAMANTE-004"})
 start=time.time()
 with urllib.request.urlopen(req,timeout=40) as r:
  raw=r.read();return {"http_status":r.status,"latency_ms":round((time.time()-start)*1000,2),"body":raw.decode(),"json":json.loads(raw)}
def fx(date,usd_path,chf_path):
 def read(p):
  with p.open(newline="") as f:return {r["TIME_PERIOD"]:Decimal(r["OBS_VALUE"]) for r in csv.DictReader(f) if r.get("OBS_VALUE")}
 usd, chf=read(usd_path),read(chf_path)
 # ECB observations: USD per EUR and CHF per EUR. Their ratio yields CHF per USD.
 days=sorted(x for x in set(usd)&set(chf) if x<date)
 if not days:raise ValueError("Missing pre-decision ECB FX")
 day=days[-1];return day,chf[day]/usd[day]
def word(x):return f"{x:064x}"
def calldata(i,j,amount):return "0x"+SEL+word(i)+word(j)+word(amount)
def batch(calls):
 payload=[{"jsonrpc":"2.0","id":i+1,"method":m,"params":p} for i,(m,p) in enumerate(calls)]
 r=post(payload)
 items=r["json"] if isinstance(r["json"],list) else [r["json"]]
 return r,{int(x["id"]):x for x in items}
def main():
 ap=argparse.ArgumentParser()
 for n in ["signals","blocks","fx_usd","fx_chf","eth_1d_a","eth_1d_b","output"]:ap.add_argument("--"+n.replace("_","-"),required=True,type=Path)
 a=ap.parse_args()
 if sha(a.signals)!=SIG_SHA or sha(a.blocks)!=BLOCKS_SHA:raise SystemExit("frozen input digest mismatch")
 sigs=json.loads(a.signals.read_text())
 cases=[x for x in sigs["selected_first_12_per_rule_pool_period"] if x["rule"]=="O01" and x["pool"]=="Curve 3pool"]
 if len(cases)!=1:raise SystemExit(f"Expected one frozen O01 case, found {len(cases)}")
 sig=pd.Timestamp(cases[0]["signal_utc"])
 if sig.tzinfo is None:sig=sig.tz_localize("UTC")
 entry=sig+pd.Timedelta(hours=1);exit_=sig+pd.Timedelta(hours=25)
 blocks=pq.read_table(a.blocks,columns=["hour_utc","block_number","block_id","block_timestamp"]).to_pandas()
 blocks["hour_utc"]=pd.to_datetime(blocks.hour_utc,utc=True)
 lookup={r.hour_utc:(int(r.block_number),str(r.block_id),int(r.block_timestamp)) for r in blocks.itertuples()}
 entry_snap,entry_snap_hash,_=lookup[entry];exit_snap,exit_snap_hash,_=lookup[exit_]
 eblock, xblock=entry_snap+1,exit_snap+1
 # One batch captures the two post-observation block headers.
 hresp,hmap=batch([("eth_getBlockByNumber",[hex(eblock),False]),("eth_getBlockByNumber",[hex(xblock),False])])
 hb={i:hmap[i+1]["result"] for i in range(2)}
 if not all(hb.values()):raise RuntimeError(f"Historical block header missing: {hresp['body']}")
 if hb[0]["hash"]==hb[1]["hash"]:raise RuntimeError("Entry and exit blocks unexpectedly equal")
 fx_day,fx_rate=fx(entry.date().isoformat(),a.fx_usd,a.fx_chf)
 eth_rows=[]
 for p in [a.eth_1d_a,a.eth_1d_b]:
  eth_rows.extend(json.loads(p.read_text()))
 # Binance daily klines fields: open time, OHLC, volume, close time, ...
 day_ms=int((entry.floor("D")-pd.Timedelta(days=1)).timestamp()*1000)
 k=next((x for x in eth_rows if int(x[0])==day_ms),None)
 if k is None:raise RuntimeError("Previous-UTC-day ETHUSDT candle missing")
 eth_usdt=Decimal(k[4])
 sizes=[100,250,500,1000,5000]
 entry_calls=[];meta=[]
 for cap in sizes:
  usdt=Decimal(cap)/fx_rate
  units=int((usdt*Decimal(10**6)).to_integral_value(rounding=ROUND_DOWN))
  # A: buy discounted USDC with USDT, then sell USDC for USDT.
  entry_calls.append(("eth_call",[{"to":POOL,"data":calldata(2,1,units)},hex(eblock)]));meta.append((cap,units,"USDT_to_USDC"))
  # B: sell USDC for USDT, then buy USDC back with USDT.
  entry_calls.append(("eth_call",[{"to":POOL,"data":calldata(1,2,units)},hex(eblock)]));meta.append((cap,units,"USDC_to_USDT"))
 eresp,emap=batch(entry_calls)
 if not isinstance(eresp["json"],list) or eresp["http_status"]!=200:raise RuntimeError(f"Historical entry batch failed: {eresp['body'][:1000]}")
 entry_outputs=[]
 for idx,(cap,amount,direction) in enumerate(meta,1):
  r=emap[idx]
  if "error" in r:entry_outputs.append({"capital_chf":cap,"amount_in":amount,"direction":direction,"status":"ENTRY_ERROR","response":r})
  else:
   value=int(r["result"],16);entry_outputs.append({"capital_chf":cap,"amount_in":amount,"direction":direction,"entry_output":value,"status":"ENTRY_OK","entry_response":r})
 exit_calls=[];exit_meta=[]
 for e in entry_outputs:
  if e["status"]!="ENTRY_OK":continue
  if e["direction"]=="USDT_to_USDC":i,j=1,2
  else:i,j=2,1
  exit_calls.append(("eth_call",[{"to":POOL,"data":calldata(i,j,e["entry_output"])},hex(xblock)]));exit_meta.append(e)
 xresp,xmap=batch(exit_calls)
 if xresp["http_status"]!=200 or not isinstance(xresp["json"],list):raise RuntimeError(f"Historical exit batch failed: {xresp['body'][:1000]}")
 results=[]
 for i,e in enumerate(exit_meta,1):
  r=xmap[i]
  if "error" in r:
   results.append({**e,"status":"EXIT_ERROR","exit_response":r});continue
  final=int(r["result"],16);initial=e["amount_in"]
  gross_token=Decimal(final-initial)/Decimal(10**6)
  gross_chf=gross_token*fx_rate
  # Approximate swap gas scenarios use the prior-frozen gas units per leg and
  # 1/2/4 gwei tips; historical base fees come from the two execution blocks.
  base_e=int(hb[0]["baseFeePerGas"],16)/1e9;base_x=int(hb[1]["baseFeePerGas"],16)/1e9
  gas=[]
  for units in [150000,220000,320000]:
   for tip in [1,2,4]:
    eth_cost=Decimal(str((units*(base_e+tip)+units*(base_x+tip))/1e9))
    gas_usd=eth_cost*eth_usdt;gas_chf=gas_usd*fx_rate
    gas.append({"gas_units_per_swap":units,"priority_gwei":tip,"entry_base_fee_gwei":base_e,"exit_base_fee_gwei":base_x,"eth_cost":str(eth_cost),"eth_usdt_prior_close":str(eth_usdt),"gas_cost_usd":str(gas_usd),"gas_cost_chf":str(gas_chf),"net_pnl_chf_pre_slippage":str(gross_chf-gas_chf)})
  results.append({**e,"status":"ROUNDTRIP_QUOTED_NOT_FILLED","exit_output":final,"roundtrip_return_pct":str((Decimal(final)/Decimal(initial)-1)*100),"gross_token_pnl":str(gross_token),"fx_date":fx_day,"chf_per_usd":str(fx_rate),"gross_pnl_chf_before_gas":str(gross_chf),"gas_scenarios":gas,"exit_response":r})
 out={"rpc":RPC,"read_only":True,"pool":POOL,"get_dy_selector":SEL,"decision_utc":entry.isoformat(),"exit_utc":exit_.isoformat(),"snapshot_blocks":{"entry":{"number":entry_snap,"hash":entry_snap_hash,"execution_block":eblock,"hash":hb[0]["hash"]},"exit":{"number":exit_snap,"hash":exit_snap_hash,"execution_block":xblock,"hash":hb[1]["hash"]}},"fx_series_units":"USD per EUR and CHF per EUR; CHF/USD is ratio CHF/EUR divided by USD/EUR","fx_observation_date":fx_day,"chf_per_usd":str(fx_rate),"ethusdt_reference":"previous UTC-day Binance close","ethusdt_previous_close":str(eth_usdt),"entry_batch":eresp,"exit_batch":xresp,"results":results,"limitations":["One retrospective event only: O01 has no statistical power and cannot be promoted.","eth_call at a historical block is not a fill; slippage after the call, MEV, and transaction inclusion remain unobserved.","Gas uses frozen scenario units/priority and block base fees; no actual gas receipt exists.","No wallet, order, token approval, transaction, or payment was used."]}
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(out,indent=2)+"\n")
 print(json.dumps({"event":cases[0]["signal_utc"],"entry":entry.isoformat(),"exit":exit_.isoformat(),"entry_block":eblock,"exit_block":xblock,"fx_date":fx_day,"chf_per_usd":str(fx_rate),"eth_close":str(eth_usdt),"quote_results":[{k:v for k,v in r.items() if k in ("capital_chf","direction","status","roundtrip_return_pct","gross_pnl_chf_before_gas")} for r in results],"output":str(a.output)},indent=2))
if __name__=="__main__":main()
