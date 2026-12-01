#!/usr/bin/env python3
"""Frozen O01 Curve 3pool individual-call replay; read-only, quotes are not fills."""
import argparse,csv,hashlib,json,time,urllib.request
from decimal import Decimal,ROUND_DOWN
from pathlib import Path
import pandas as pd
import pyarrow.parquet as pq
RPC="https://eth.drpc.org"; POOL="0xbEbc44782C7dB0a1A60Cb6fe97d0b483032FF1C7"; SEL="5e0d443f"
SIZES=[100,250,500,1000,5000]; GAS=[150000,220000,320000]; TIPS=[1,2,4]
def sha(p):
 h=hashlib.sha256()
 with open(p,"rb") as f:
  for b in iter(lambda:f.read(1<<20),b""):h.update(b)
 return h.hexdigest()
def rpc(method,params,rid,out):
 payload={"jsonrpc":"2.0","id":rid,"method":method,"params":params}; raw=json.dumps(payload).encode()
 req=urllib.request.Request(RPC,data=raw,headers={"Content-Type":"application/json","User-Agent":"ONCHAIN-FORENSIC-DIAMANTE-004"})
 start=time.time()
 try:
  with urllib.request.urlopen(req,timeout=30) as r:
   body=r.read().decode(); item=json.loads(body); rec={"id":rid,"method":method,"params":params,"http_status":r.status,"latency_ms":round((time.time()-start)*1000,2),"response":item}
 except Exception as e:
  rec={"id":rid,"method":method,"params":params,"latency_ms":round((time.time()-start)*1000,2),"error":repr(e)}
 with open(out,"a") as f:f.write(json.dumps(rec)+"\n");f.flush()
 if rec.get("http_status")!=200 or "result" not in rec.get("response",{}): raise RuntimeError("RPC failed; checkpoint retained: "+json.dumps(rec)[:700])
 time.sleep(.25)
 return rec["response"]["result"],rec
def word(n):return f"{n:064x}"
def call(i,j,amt,b):return "0x"+SEL+word(i)+word(j)+word(amt)
def main():
 p=argparse.ArgumentParser()
 for n in ["blocks","fx_usd","fx_chf","eth_1d_a","eth_1d_b","out"]:p.add_argument("--"+n.replace("_","-"),required=True,type=Path)
 a=p.parse_args(); a.out.mkdir(parents=True,exist_ok=True)
 blocks=pq.read_table(a.blocks,columns=["hour_utc","block_number","block_id","block_timestamp"]).to_pandas();blocks["hour_utc"]=pd.to_datetime(blocks.hour_utc,utc=True)
 lookup={r.hour_utc:(int(r.block_number),str(r.block_id),int(r.block_timestamp)) for r in blocks.itertuples()}
 entry=pd.Timestamp("2023-03-11T08:00:00Z"); exit_=pd.Timestamp("2023-03-12T08:00:00Z")
 es,eh,_=lookup[entry]; xs,xh,_=lookup[exit_]; eb=es+1; xb=xs+1
 def fx(path): 
  with open(path,newline="") as f:return {r["TIME_PERIOD"]:Decimal(r["OBS_VALUE"]) for r in csv.DictReader(f) if r.get("OBS_VALUE")}
 us,cf=fx(a.fx_usd),fx(a.fx_chf); day=max(d for d in us.keys()&cf.keys() if d<entry.date().isoformat()); rate=cf[day]/us[day]
 kl=[]
 for fp in [a.eth_1d_a,a.eth_1d_b]:kl+=json.loads(fp.read_text())
 prev=int((entry.floor("D")-pd.Timedelta(days=1)).timestamp()*1000); candle=next(k for k in kl if int(k[0])==prev); eth=Decimal(candle[4])
 ledger=a.out/"rpc_calls.jsonl";ledger.write_text("")
 base={}
 for n,b in [("entry",eb),("exit",xb)]:
  v,r=rpc("eth_getBlockByNumber",[hex(b),False],len(base)+1,ledger);base[n]=v
 if base["entry"].get("parentHash","").lower()!=eh.lower() or base["exit"].get("parentHash","").lower()!=xh.lower():
  raise RuntimeError("post-observation block parent hash does not match frozen hourly canonical block")
 rows=[]; rid=3
 for cap in SIZES:
  amount=int((Decimal(cap)/rate*Decimal(10**6)).to_integral_value(rounding=ROUND_DOWN))
  for direction,ij in [("buy_USDC_with_USDT",(2,1)),("sell_USDC_for_USDT",(1,2))]:
   val,r=rpc("eth_call",[{"to":POOL,"data":call(*ij,amount,eb)},hex(eb)],rid,ledger);rid+=1
   out=int(val,16);rows.append({"capital_chf":cap,"direction":direction,"amount_in_units":amount,"entry_out_units":out,"entry_indices":ij})
 results=[]
 for row in rows:
  ij=(1,2) if row["direction"]=="buy_USDC_with_USDT" else (2,1)
  val,r=rpc("eth_call",[{"to":POOL,"data":call(*ij,row["entry_out_units"],xb)},hex(xb)],rid,ledger);rid+=1
  final=int(val,16); gross=Decimal(final-row["amount_in_units"])/Decimal(10**6); pnl=gross*rate
  basee=int(base["entry"]["baseFeePerGas"],16)/1e9; basex=int(base["exit"]["baseFeePerGas"],16)/1e9
  gs=[]
  for gu in GAS:
   for tip in TIPS:
    ec=Decimal(str((gu*(basee+tip)+gu*(basex+tip))/1e9)); gchf=ec*eth*rate
    for friction in [0,5,20]:
     fchf=Decimal(row["capital_chf"])*Decimal(friction)*2/Decimal(10000)
     gs.append({"gas_units_per_swap":gu,"tip_gwei":tip,"friction_bp_per_side":friction,"gas_chf":str(gchf),"gross_quote_pnl_chf":str(pnl),"net_diagnostic_chf":str(pnl-gchf-fchf)})
  results.append({**row,"exit_indices":ij,"final_units":final,"quoted_roundtrip_return_pct":str((Decimal(final)/Decimal(row["amount_in_units"])-1)*100),"gross_parity_chf_before_gas":str(pnl),"cost_grid":gs})
 output={"study":"O01 single historical signal; block-specific individual eth_calls","frozen_signal":"2023-03-11T07:00:00Z","entry":"2023-03-11T08:00:00Z","exit":"2023-03-12T08:00:00Z","snapshot_blocks":{"entry":{"n":es,"hash":eh,"quoted_at":eb,"hash":base["entry"]["hash"]},"exit":{"n":xs,"hash":xh,"quoted_at":xb,"hash":base["exit"]["hash"]}},"fx_date":day,"CHF_per_USD":str(rate),"previous_day_ETHUSDT_close":str(eth),"quote_call_count":rid-3,"results":results,"limitations":["Historical get_dy is a state quote, not a fill or proof of available inventory.","Single known event is not independent/OOS evidence; CHF valuation treats stable units at parity.","No transfer, transaction, wallet, approval or trading; excludes MEV, inclusion risk, custody and financing.","Only frozen 24h hold timing tested; outputs are diagnostic, not executable PnL."]}
 f=a.out/"o01_individual_quote_results.json";f.write_text(json.dumps(output,indent=2)+"\n")
 print(json.dumps({"calls":rid-3,"fx":str(rate),"ETH":str(eth),"summary":[{"capital":x["capital_chf"],"direction":x["direction"],"return_pct":x["quoted_roundtrip_return_pct"],"gross_chf":x["gross_parity_chf_before_gas"]} for x in results],"sha256":sha(f),"output":str(f)},indent=2))
if __name__=="__main__":main()
