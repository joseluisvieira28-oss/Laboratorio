#!/usr/bin/env python3
"""Structural inventory for the pinned QuantLet USDC/USDT hourly metric file."""
import argparse, hashlib, json
from pathlib import Path
import pyarrow.parquet as pq

EXPECTED="27caf0b6e2929c533213a6e2460a67c747ace5b2df0054e773e146c42c786717"
def sha(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for b in iter(lambda:f.read(1<<20),b""):h.update(b)
 return h.hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument("parquet",type=Path);ap.add_argument("--output",type=Path,required=True);a=ap.parse_args()
 d=sha(a.parquet)
 if d!=EXPECTED:raise SystemExit(f"SHA256 mismatch: {d}")
 t=pq.read_table(a.parquet,columns=["datetime","pool","feeTier","liquidity","tvlUSD","price1_per_0","depeg_bps","swap_count","volumeUSD"]).to_pandas()
 rows=[]
 for (pool,fee),g in t.groupby(["pool","feeTier"],dropna=False):
  dates=g.datetime.sort_values()
  diffs=dates.diff().dropna().dt.total_seconds()/3600
  rows.append({"pool":str(pool),"feeTier":int(fee),"rows":int(len(g)),"first_utc":str(dates.min()),"last_utc":str(dates.max()),"missing_hour_gaps":int((diffs>1).sum()),"max_gap_hours":float(diffs.max()) if len(diffs) else None,"liquidity_min":float(g.liquidity.min()),"liquidity_median":float(g.liquidity.median()),"liquidity_max":float(g.liquidity.max()),"tvl_usd_median":float(g.tvlUSD.median()),"spot_price_median":float(g.price1_per_0.median()),"depeg_bps_min":float(g.depeg_bps.min()),"depeg_bps_max":float(g.depeg_bps.max())})
 out={"sha256":d,"bytes":a.parquet.stat().st_size,"rows":int(len(t)),"pools":rows,"note":"liquidity and TVL are dataset metrics; only verified against exact contract state when separately reconciled."}
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(out,indent=2)+"\n");print(json.dumps(out,indent=2))
if __name__=="__main__":main()
