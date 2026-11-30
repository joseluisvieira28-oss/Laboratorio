#!/usr/bin/env python3
import hashlib, json, time
from urllib.request import Request, urlopen
from urllib.parse import quote, urlsplit
import duckdb

DATASET="Hydromancer/hyperliquid-reservoir"
REV="6b40203b4363771c26d4b1ecfda7dca92263e3d4"
H={"User-Agent":"AGGRESSOR-FLOW-DIAMANTE-008-selective-probe/1.0"}

def get_json(url,cap=4_000_000):
 t=time.monotonic()
 with urlopen(Request(url,headers=H),timeout=30) as r:
  b=r.read(cap+1)
  if len(b)>cap: raise RuntimeError("JSON cap exceeded")
  return r.status,json.loads(b),round((time.monotonic()-t)*1000,1),len(b)

def range_get(url,start,end):
 req=Request(url,headers={**H,"Range":f"bytes={start}-{end}"})
 t=time.monotonic()
 with urlopen(req,timeout=30) as r:
  b=r.read(end-start+2)
  return {"http":r.status,"content_range":r.headers.get("Content-Range"),"bytes":len(b),"elapsed_ms":round((time.monotonic()-t)*1000,1),"final_host":urlsplit(r.geturl()).netloc,"sha256":hashlib.sha256(b).hexdigest(),"magic_ascii":b.decode("ascii","replace")}

out={"revision":REV,"source":"Hydromancer/hyperliquid-reservoir","requester_pays":False}
tree="https://huggingface.co/api/datasets/"+DATASET+"/tree/"+REV+"/fills_perp/hyperliquid?recursive=false&expand=true&limit=100"
status,items,ms,n=get_json(tree)
date_file="fills_perp/hyperliquid/fills_perp_hyperliquid_2025-12-15.parquet"
meta=next((x for x in items if x.get("path")==date_file),None)
out["file_inventory"]={"http":status,"latency_ms":ms,"json_bytes":n,"listed_files":sum(x.get("type")=="file" for x in items),"sample_file":meta}
if not meta: raise RuntimeError("target date file absent from first page")
url="https://huggingface.co/datasets/"+DATASET+"/resolve/"+REV+"/"+quote(date_file,safe="/")+"?download=true"
size=int(meta["size"])
out["range_probe"]={"file_size":size,"start":range_get(url,0,7),"footer":range_get(url,max(0,size-8),size-1)}
con=duckdb.connect(":memory:")
con.execute("INSTALL httpfs; LOAD httpfs; SET http_timeout=30000; SET enable_object_cache=false")
safe=url.replace("'","''")
t=time.monotonic()
schema=con.execute(f"DESCRIBE SELECT * FROM read_parquet('{safe}')").fetchall()
out["schema"]=[{"name":x[0],"type":x[1]} for x in schema]
names={x["name"] for x in out["schema"]}
required=["timestamp","coin","side","direction","price","size","crossed","trade_id","tx_hash","order_id","is_liquidation"]
out["required_field_presence"]={x:x in names for x in required}
if "timestamp" in names and "coin" in names:
 q=(f"SELECT CAST(timestamp AS VARCHAR), coin, side, direction, price, size "
    f"FROM read_parquet('{safe}') WHERE coin IN ('BTC','ETH') "
    f"AND timestamp >= TIMESTAMP '2025-12-15 14:40:00' "
    f"AND timestamp < TIMESTAMP '2025-12-15 15:00:00' LIMIT 10")
 t=time.monotonic();rows=con.execute(q).fetchall()
 out["selective_query"]={"status":"PASS","elapsed_ms":round((time.monotonic()-t)*1000,2),"rows":len(rows),"values":[[str(v) for v in row] for row in rows],"query":q.replace(safe,"<official-resolve-url>")}
con.close()
print(json.dumps(out,sort_keys=True))
