#!/usr/bin/env python3
"""Frozen-signal, hourly-index outcome diagnostic for O04; never assumes fills."""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

METRICS_SHA="27caf0b6e2929c533213a6e2460a67c747ace5b2df0054e773e146c42c786717"
def sha(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for b in iter(lambda:f.read(1<<20),b""):h.update(b)
 return h.hexdigest()
def main():
 ap=argparse.ArgumentParser()
 ap.add_argument("--metrics",required=True,type=Path);ap.add_argument("--signals",required=True,type=Path);ap.add_argument("--output",required=True,type=Path)
 a=ap.parse_args()
 if sha(a.metrics)!=METRICS_SHA:raise SystemExit("metrics SHA-256 mismatch")
 frozen=json.loads(a.signals.read_text())
 signals=[s for s in frozen["selected_first_12_per_rule_pool_period"] if s["rule"]=="O04"]
 d=pq.read_table(a.metrics,columns=["datetime","pool","price1_per_0"]).to_pandas()
 d["datetime"]=pd.to_datetime(d.datetime,utc=True)
 d=d.set_index(["pool","datetime"]).sort_index()
 rows=[]
 for s in signals:
  sig=pd.Timestamp(s["signal_utc"])
  entry=sig+pd.Timedelta(hours=1)
  exit_=entry+pd.Timedelta(hours=24)
  placebo_entry=entry-pd.Timedelta(days=7)
  placebo_exit=exit_ -pd.Timedelta(days=7)
  pool=s["pool"]
  def px(t):
   try:
    v=float(d.loc[(pool,t),"price1_per_0"])
    return v if np.isfinite(v) and v>0 else None
   except KeyError:return None
  pe,pxit,pp0,pp1=map(px,[entry,exit_,placebo_entry,placebo_exit])
  fee_bps=1 if int(s["feeTier"])==100 else 5
  row={**s,"decision_utc":entry.isoformat(),"exit_utc":exit_.isoformat(),"price_entry":pe,"price_exit":pxit,"placebo_entry_utc":placebo_entry.isoformat(),"placebo_exit_utc":placebo_exit.isoformat(),"placebo_price_entry":pp0,"placebo_price_exit":pp1,"fee_roundtrip_bps":2*fee_bps}
  row["gross_return_pct"]=100*(pe/pxit-1) if pe and pxit else None
  row["placebo_return_pct"]=100*(pp0/pp1-1) if pp0 and pp1 else None
  row["paired_excess_pct"]=row["gross_return_pct"]-row["placebo_return_pct"] if row["gross_return_pct"] is not None and row["placebo_return_pct"] is not None else None
  row["economic_hit_gt_1pct"]=bool(row["gross_return_pct"]>=1.0) if row["gross_return_pct"] is not None else None
  for label,extra in [("fee_only",0),("base_friction",0),("adverse_friction",10),("severe_friction",40)]:
   row[label+"_pre_gas_pct"]=row["gross_return_pct"]-(2*fee_bps+extra)/100 if row["gross_return_pct"] is not None else None
  rows.append(row)
 valid=[r for r in rows if r["gross_return_pct"] is not None]
 # Cluster by UTC signal week to avoid treating pool observations in one week as independent.
 grouped={}
 for r in rows:
  if r["paired_excess_pct"] is not None:
   wk=pd.Timestamp(r["signal_utc"]).strftime("%G-W%V")
   grouped.setdefault(wk,[]).append(r["paired_excess_pct"])
 diffs=np.array([np.mean(v) for v in grouped.values()])
 rng=np.random.default_rng(20261130);boot=[]
 if len(diffs):
  idx=rng.integers(0,len(diffs),size=(10000,len(diffs)))
  boot=np.mean(diffs[idx],axis=1)
 summary={}
 for key in sorted(set((r["pool"],r["group"]) for r in rows)):
  subset=[r for r in rows if (r["pool"],r["group"])==key]
  vs=[r for r in subset if r["gross_return_pct"] is not None]
  summary[key[0]+"|"+key[1]]={
   "selected":len(subset),"with_complete_hourly_prices":len(vs),"complete_matched_pairs":sum(r["paired_excess_pct"] is not None for r in vs),
   "hits_gt_1pct":sum(r["economic_hit_gt_1pct"] for r in vs),
   "hit_rate":float(np.mean([r["economic_hit_gt_1pct"] for r in vs])) if vs else None,
   "mean_gross_pct":float(np.mean([r["gross_return_pct"] for r in vs])) if vs else None,
   "median_gross_pct":float(np.median([r["gross_return_pct"] for r in vs])) if vs else None,
   "mean_matched_placebo_pct":float(np.mean([r["placebo_return_pct"] for r in vs if r["placebo_return_pct"] is not None])) if vs else None,
   "mean_paired_excess_pct":float(np.mean([r["paired_excess_pct"] for r in vs if r["paired_excess_pct"] is not None])) if vs else None,
   "mean_net_pre_gas_bps":{"fee_only":float(np.mean([r["fee_only_pre_gas_pct"] for r in vs])*100),"base":float(np.mean([r["base_friction_pre_gas_pct"] for r in vs])*100),"adverse":float(np.mean([r["adverse_friction_pre_gas_pct"] for r in vs])*100),"severe":float(np.mean([r["severe_friction_pre_gas_pct"] for r in vs])*100)} if vs else None
  }
 out={"metrics_sha256":METRICS_SHA,"frozen_signal_file_sha256":sha(a.signals),"selected_signal_rows":len(rows),"complete_outcomes":len(valid),"complete_matched_pairs":sum(r["paired_excess_pct"] is not None for r in valid),"outcome_direction":"short USDC / long USDT; gross ratio = price1_per_0(entry) / price1_per_0(exit) - 1","entry_lag_hours":1,"holding_hours":24,"placebo":"same pool, same hour 7 days earlier; same 24-hour hold","event_label":"gross USDC underperformance >=1%, inherited from PR #412 loss threshold","cluster_unit":"UTC signal week across both fee-tier pools","independent_week_clusters":len(grouped),"pooled_mean_gross_pct":float(np.mean([r["gross_return_pct"] for r in valid])) if valid else None,"pooled_mean_placebo_pct":float(np.mean([r["placebo_return_pct"] for r in valid if r["placebo_return_pct"] is not None])) if valid else None,"pooled_mean_paired_excess_pct":float(np.mean([r["paired_excess_pct"] for r in valid if r["paired_excess_pct"] is not None])) if valid else None,"week_cluster_bootstrap_95pct_ci_paired_excess_pct":[float(np.quantile(boot,.025)),float(np.quantile(boot,.975))] if len(boot) else None,"bootstrap_seed":20261130,"bootstrap_reps":10000,"by_pool_period":summary,"observations":rows,"limitations":["Hourly index price is not a bid/ask, quote, or fill; no volume/depth-limited execution is shown.","Gas, historical CHF/USD, financing, short availability, and counterparty constraints are not included.","Signal-only thresholds were frozen before this conditional outcome replay; price index outcomes remain retrospective.","This result is not an executable PnL or a holdout independent from public 2023 stress events."]}
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(out,indent=2)+"\n");print(json.dumps({k:v for k,v in out.items() if k!="observations"},indent=2))
if __name__=="__main__":main()
