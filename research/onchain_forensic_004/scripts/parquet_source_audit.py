#!/usr/bin/env python3
"""Pinned Parquet source structure audit; no strategy/outcome calculations."""
from __future__ import annotations
import argparse, hashlib, json
from pathlib import Path
import pyarrow.parquet as pq

def digest(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("files",nargs="+",type=Path)
    ap.add_argument("--output",type=Path,required=True)
    a=ap.parse_args()
    out=[]
    for p in a.files:
        pf=pq.ParquetFile(p)
        names=pf.schema_arrow.names
        temporal=[n for n in names if n=="__index_level_0__" or any(k in n.lower() for k in ("time","date","block"))]
        tables=pq.read_table(p,columns=temporal)
        cols={}
        for n in temporal:
            s=tables[n]
            vals=s.drop_null().to_pylist()
            cols[n]={"nulls":int(s.null_count),"min":str(min(vals)) if vals else None,
                     "max":str(max(vals)) if vals else None}
        out.append({"path":p.name,"bytes":p.stat().st_size,"sha256":digest(p),
                    "rows":int(pf.metadata.num_rows),"row_groups":int(pf.num_row_groups),
                    "schema":[{"name":f.name,"type":str(f.type)} for f in pf.schema_arrow],
                    "temporal_column_scan":cols})
    result={"sources":out}
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
if __name__=="__main__": main()
