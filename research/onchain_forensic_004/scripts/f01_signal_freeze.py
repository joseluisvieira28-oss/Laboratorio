#!/usr/bin/env python3
"""Freeze signal timestamps using only frozen signal variables, not price outcomes."""
from __future__ import annotations
import argparse, hashlib, json
from pathlib import Path
import pyarrow.parquet as pq
import pandas as pd

CURVE_SHA="47029b5b21c229fd53a74f071f64a31d769779658500a820584a4d8595afea86"
METRICS_SHA="27caf0b6e2929c533213a6e2460a67c747ace5b2df0054e773e146c42c786717"
POOLS={"0x3416cf6c708da44db2624d63ea0aaef7113527c6":100,"0x7858e59e0c01ea06df3af3d20ac7b0003275d4bf":500}
COOLDOWN=pd.Timedelta(days=7)
GROUPS=[("2022-2023","2022-01-01","2024-01-01"),("2024","2024-01-01","2025-01-01"),("2025+","2025-01-01","2027-01-01")]
def sha(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for b in iter(lambda:f.read(1<<20),b""):h.update(b)
 return h.hexdigest()
def cooldown(rows):
 out=[];last=None
 for r in rows:
  t=pd.Timestamp(r["signal_utc"])
  if last is None or t-last>=COOLDOWN:
   out.append(r);last=t
 return out
def main():
 ap=argparse.ArgumentParser()
 ap.add_argument("--curve",required=True,type=Path);ap.add_argument("--metrics",required=True,type=Path);ap.add_argument("--output",required=True,type=Path)
 a=ap.parse_args()
 for p,e in [(a.curve,CURVE_SHA),(a.metrics,METRICS_SHA)]:
  got=sha(p)
  if got!=e:raise SystemExit(f"SHA256 mismatch for {p.name}: {got}")
 c=pq.read_table(a.curve,columns=["__index_level_0__","w_USDC"]).to_pandas()
 c=c.reset_index().rename(columns={"index":"datetime"}).sort_values("datetime").set_index("datetime")
 if c.index.has_duplicates:raise SystemExit("duplicate Curve timestamps")
 m=pq.read_table(a.metrics,columns=["datetime","pool","feeTier","liquidity"]).to_pandas()
 signals=[]
 # O01 upward cross of the frozen Curve balance weight.
 s=((c.w_USDC.shift(1)<=.55)&(c.w_USDC>.55)).fillna(False)
 for t in c.index[s]:
  signals.append({"rule":"O01","pool":"Curve 3pool","feeTier":None,"signal_utc":t.isoformat(),"signal_value":float(c.loc[t,"w_USDC"])})
 # O09: prior 24h includes >=55%; current sample crosses downward through 40%.
 prev_high=c.w_USDC.shift(1).rolling(24,min_periods=24).max()
 s=(prev_high>=.55)&(c.w_USDC.shift(1)>=.40)&(c.w_USDC<.40)
 for t in c.index[s.fillna(False)]:
  signals.append({"rule":"O09","pool":"Curve 3pool","feeTier":None,"signal_utc":t.isoformat(),"signal_value":float(c.loc[t,"w_USDC"])})
 # O04: 24h liquidity decline at least 30%, detected as a crossing from above.
 for pool,fee in POOLS.items():
  x=m[m.pool==pool].sort_values("datetime").set_index("datetime")
  if x.index.has_duplicates:raise SystemExit(f"duplicate metrics timestamps: {pool}")
  ratio=x.liquidity/x.liquidity.shift(24)
  s=(ratio<=.70)&(ratio.shift(1)>.70)
  for t in x.index[s.fillna(False)]:
   signals.append({"rule":"O04","pool":pool,"feeTier":fee,"signal_utc":t.isoformat(),"signal_value":float(ratio.loc[t])})
 # Apply seven-day cooldown per frozen rule and pool before selecting first 12 per period.
 selected=[];counts={}
 for rule_pool in sorted(set((r["rule"],r["pool"]) for r in signals)):
  r,pool=rule_pool
  candidates=sorted([x for x in signals if x["rule"]==r and x["pool"]==pool],key=lambda x:x["signal_utc"])
  candidates=cooldown(candidates)
  for label,start,end in GROUPS:
   group=[x for x in candidates if start<=x["signal_utc"][:10]<end]
   counts[f"{r}|{pool}|{label}"]=len(group)
   for i,x in enumerate(group[:12],1):
    selected.append({**x,"group":label,"selection_order":i})
 out={"inputs":{"curve_sha256":CURVE_SHA,"metrics_sha256":METRICS_SHA},
      "rules":{"O01":"w_USDC crosses upward through 0.55","O04":"pool liquidity[t]/liquidity[t-24h] crosses <=0.70","O09":"max prior 24 hours >=0.55 then w_USDC crosses below 0.40"},
      "cooldown_days":7,"selected_first_12_per_rule_pool_period":selected,"eligible_signal_counts_after_cooldown":counts,
      "outcomes_loaded":False,"warning":"Signal timestamps are frozen from signal variables only. This is retrospective and does not prove executable returns."}
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(out,indent=2)+"\n");print(json.dumps(out,indent=2))
if __name__=="__main__":main()
