#!/usr/bin/env python3
"""Historical Curve 3pool get_dy round-trip quotes at confirmed public blocks.

Read-only only: calls eth_getBlockByNumber and eth_call; no transaction,
wallet, approval, private key, or state mutation. Quotes are block-state
simulations, not fills.
"""
from __future__ import annotations
import argparse, concurrent.futures, csv, hashlib, json, time, urllib.request
from datetime import timedelta
from decimal import Decimal
from pathlib import Path
import pandas as pd
import pyarrow.parquet as pq

RPC="https://eth.drpc.org"
POOL="0xbEbc44782C7dB0a1A60Cb6fe97d0b483032FF1C7"
SELECTOR="5e0d443f"  # get_dy(int128,int128,uint256)
SIGNALS_SHA="9ff22f2b3697165563e9cda3dd62991290e112cfaa52b9867ac4526c0b038a19"
BLOCKS_SHA="ad4da16c31680f94b4ee7b14b61470ffb10d32745f82ca1035a6e909be60660c"

def sha(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for b in iter(lambda:f.read(1<<20),b""):h.update(b)
 return h.hexdigest()
def rpc(method,params):
 body=json.dumps({"jsonrpc":"2.0","id":1,"method":method,"params":params}).encode()
 req=urllib.request.Request(RPC,data=body,headers={"Content-Type":"application/json","User-Agent":"ONCHAIN-FORENSIC-DIAMANTE-004"})
 start=time.time()
 with urllib.request.urlopen(req,timeout=25) as r:
  raw=r.read();obj=json.loads(raw)
 return {"http_status":r.status,"latency_ms":round((time.time()-start)*1000,2),"response":obj,"raw":raw.decode()}
def data_hex(a,b,amount):
 return "0x"+SELECTOR+f"{a:064x}"+f"{b:064x}"+f"{amount:064x}"
def fx_rate(date,usd_csv,chf_csv):
 def read(p):
  with p.open(newline="") as f:
   rows=list(csv.DictReader(f))
  vals={r["TIME_PERIOD"]:Decimal(r["OBS_VALUE"]) for r in rows if r.get("OBS_VALUE")}
  return vals
 usd=read(usd_csv);chf=read(chf_csv)
 eligible=sorted(set(usd)&set(chf))
 d=[x for x in eligible if x<date]
 if not d:raise ValueError("no pre-decision ECB FX observation")
 day=d[-1]
 # These ECB series are USD per EUR and CHF per EUR; CHF per USD = CHF/EUR divided by USD/EUR.
 # Use a strictly prior observation date to avoid release-time lookahead.
 rate=chf[day]/usd[day]
 return day,rate
def main():
 ap=argparse.ArgumentParser()
 ap.add_argument("--signals",type=Path,required=True);ap.add_argument("--blocks",type=Path,required=True)
 ap.add_argument("--fx-usd",type=Path,required=True);ap.add_argument("--fx-chf",type=Path,required=True)
 ap.add_argument("--output",type=Path,required=True)
 a=ap.parse_args()
 if sha(a.signals)!=SIGNALS_SHA:raise SystemExit("frozen signal SHA mismatch")
 if sha(a.blocks)!=BLOCKS_SHA:raise SystemExit("hourly block SHA mismatch")
 check=rpc("eth_chainId",[])
 if check["response"].get("result")!="0x1":raise SystemExit(f"RPC chain mismatch: {check['response']}")
 bs=pq.read_table(a.blocks,columns=["hour_utc","block_number","block_id","block_timestamp"]).to_pandas()
 bs["hour_utc"]=pd.to_datetime(bs.hour_utc,utc=True)
 lookup={r.hour_utc:(int(r.block_number),str(r.block_id),int(r.block_timestamp)) for r in bs.itertuples()}
 frozen=json.loads(a.signals.read_text())
 curve=[x for x in frozen["selected_first_12_per_rule_pool_period"] if x["rule"] in ("O01","O09") and x["pool"]=="Curve 3pool"]
 if not curve:
  raise SystemExit("no selected Curve events")
 work=[]
 for s in curve:
  sig=pd.Timestamp(s["signal_utc"])
  if sig.tzinfo is None:sig=sig.tz_localize("UTC")
  for leg,hour in [("entry",sig+pd.Timedelta(hours=1)),("exit",sig+pd.Timedelta(hours=25))]:
   if hour not in lookup:raise SystemExit(f"hour block not found: {hour}")
   snapnum,snaphash,snapts=lookup[hour]
   blocknum=snapnum+1
   got=rpc("eth_getBlockByNumber",[hex(blocknum),False])
   b=got["response"].get("result")
   if not b:raise RuntimeError(f"missing execution block {blocknum}: {got['response']}")
   if int(b["number"],16)!=blocknum:raise RuntimeError("block number mismatch")
   work.append({"signal":s,"leg":leg,"hour_utc":hour.isoformat(),"snapshot_block":snapnum,"snapshot_block_hash":snaphash,"execution_block":blocknum,"execution_block_hash":b["hash"],"base_fee_wei":int(b["baseFeePerGas"],16),"block_receipt":got})
 # For each signal and capital: quote each direction and reverse with exact output from entry.
 quotes=[]
 sizes_chf=[100,250,500,1000,5000]
 byleg={(x["signal"]["signal_utc"],x["leg"]):x for x in work}
 tasks=[]
 for s in curve:
  sig=s["signal_utc"];entry=byleg[(sig,"entry")];exit_=byleg[(sig,"exit")]
  fx_day,fx=fx_rate(pd.Timestamp(entry["hour_utc"]).date().isoformat(),a.fx_usd,a.fx_chf)
  for capital in sizes_chf:
   usd=Decimal(capital)/fx
   amount0=int((usd*Decimal(10**6)).to_integral_value())
   for direction,(i,j) in {"USDC_to_USDT":(1,2),"USDT_to_USDC":(2,1)}.items():
    tasks.append((s,entry,exit_,capital,usd,amount0,fx_day,fx,direction,i,j))
 def do(task):
  s,en,ex,capital,usd,amount0,fxday,fx,direction,i,j=task
  qin=rpc("eth_call",[{"to":POOL,"data":data_hex(i,j,amount0)},hex(en["execution_block"])])
  if qin["response"].get("error"):return {"signal_utc":s["signal_utc"],"direction":direction,"capital_chf":capital,"status":"ENTRY_CALL_ERROR","entry":qin}
  out0=int(qin["response"]["result"],16)
  # Round-trip quote at the exit block using the exact first-leg output as input.
  qout=rpc("eth_call",[{"to":POOL,"data":data_hex(j,i,out0)},hex(ex["execution_block"])])
  if qout["response"].get("error"):return {"signal_utc":s["signal_utc"],"direction":direction,"capital_chf":capital,"status":"EXIT_CALL_ERROR","entry":qin,"exit":qout}
  out1=int(qout["response"]["result"],16)
  ratio=Decimal(out1)/Decimal(amount0)
  return {"signal_utc":s["signal_utc"],"decision_utc":en["hour_utc"],"exit_utc":ex["hour_utc"],"direction":direction,"capital_chf":capital,"fx_observation_date":fxday,"chf_per_usd":str(fx),"input_amount_base_units":amount0,"entry_output_base_units":out0,"roundtrip_output_base_units":out1,"roundtrip_ratio":str(ratio),"roundtrip_return_pct":str((ratio-1)*100),"entry_block":en["execution_block"],"entry_block_hash":en["execution_block_hash"],"entry_base_fee_wei":en["base_fee_wei"],"exit_block":ex["execution_block"],"exit_block_hash":ex["execution_block_hash"],"exit_base_fee_wei":ex["base_fee_wei"],"entry_call":qin,"exit_call":qout,"status":"QUOTED_AT_CONFIRMED_BLOCK_STATE_NOT_FILL"}
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
  quotes=list(pool.map(do,tasks))
 out={"rpc":RPC,"chain_id":"0x1","pool":POOL,"selector":SELECTOR,"method":"get_dy(int128,int128,uint256)","index_map":{"DAI":0,"USDC":1,"USDT":2},"inputs":{"signals_sha256":sha(a.signals),"hourly_blocks_sha256":sha(a.blocks)},"block_policy":"Use last-block-at-or-before-hour mapping, then query execution block snapshot+1. eth_call uses its exact block number; header hash is separately retained. EIP-1898 blockHash call syntax was not relied on.","selected_curve_signals":len(curve),"quotes":quotes,"limits":["Historical eth_call output is a single-state quotation, not a fill. It omits latency between call and inclusion, MEV, gas payment, wallet eligibility, and failed/reverted transactions.","Only frozen Curve O01/O09 events are covered; O01 sample has one event and O09 has zero.","No transaction was sent and no wallet was used."]}
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(out,indent=2)+"\n");print(json.dumps({"selected_curve_signals":len(curve),"quotes":len(quotes),"statuses":{x["status"]:sum(y["status"]==x["status"] for y in quotes) for x in quotes},"output":str(a.output)},indent=2))
if __name__=="__main__":main()
