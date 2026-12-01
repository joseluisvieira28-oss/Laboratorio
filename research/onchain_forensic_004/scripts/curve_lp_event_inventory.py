#!/usr/bin/env python3
"""Descriptive audit of Curve 3pool LP events, preserving block/log identities."""
import argparse, hashlib, json
from pathlib import Path
import pyarrow.parquet as pq

EXPECTED = "754ffa3bef67adc87567c6c7821b239ef011c77fd3c99989fdb118ee61c53628"

def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1<<20),b""): h.update(b)
    return h.hexdigest()

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("parquet",type=Path)
    ap.add_argument("--output",type=Path,required=True)
    a=ap.parse_args()
    digest=sha(a.parquet)
    if digest!=EXPECTED: raise SystemExit(f"SHA256 mismatch: {digest}")
    pf=pq.ParquetFile(a.parquet)
    t=pq.read_table(a.parquet,columns=["block_number","transaction_index","log_index","timestamp","datetime","transaction_hash","block_hash","category","lp_amount"])
    df=t.to_pandas()
    by=df.groupby("category",dropna=False).agg(rows=("category","size"),distinct_blocks=("block_number","nunique"),distinct_transactions=("transaction_hash","nunique"),lp_amount_sum=("lp_amount","sum")).reset_index()
    out={
      "sha256":digest,"bytes":a.parquet.stat().st_size,"rows":int(len(df)),
      "first_utc":str(df.datetime.min()),"last_utc":str(df.datetime.max()),
      "first_block":int(df.block_number.min()),"last_block":int(df.block_number.max()),
      "distinct_blocks":int(df.block_number.nunique()),"distinct_transactions":int(df.transaction_hash.nunique()),
      "distinct_log_ids":int(df[["block_number","transaction_index","log_index"]].drop_duplicates().shape[0]),
      "categories":by.to_dict(orient="records"),
      "caution":"lp_amount is protocol LP-token event quantity. Do not count exchange volume, fee collection, or LP token amounts as removed underlying principal without mapping event semantics and reconciliation."
    }
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(out,indent=2)+"\n")
    print(json.dumps(out,indent=2))
if __name__=="__main__":main()
