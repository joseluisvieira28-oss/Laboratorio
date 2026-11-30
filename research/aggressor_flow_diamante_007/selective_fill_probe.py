#!/usr/bin/env python3
import json, time
from urllib.request import Request, urlopen
from urllib.parse import quote, urlsplit

DATASET="Hydromancer/hyperliquid-reservoir"
REV="6b40203b4363771c26d4b1ecfda7dca92263e3d4"
H={"User-Agent":"AGGRESSOR-FLOW-DIAMANTE-008-selective-probe/1.0"}

def get_json(url,cap=4_000_000):
 t=time.monotonic()
 with urlopen(Request(url,headers=H),timeout=30) as r:
  b=r.read(cap+1)
  if len(b)>cap: raise RuntimeError("JSON cap exceeded")
  return r.status,json.loads(b),round((time.monotonic()-t)*1000,1),len(b)

out={"revision":REV,"source":"Hydromancer/hyperliquid-reservoir","requester_pays":False,"configs":{}}
for config in ("fills_perp","orderbooks_perps","candles_1m"):
 url="https://huggingface.co/api/datasets/"+DATASET+"/tree/"+REV+"/"+config+"?recursive=false&expand=true&limit=1000"
 status,items,ms,n=get_json(url)
 files=[]
 for x in items:
  if x.get("type")=="file" and x.get("path","").endswith(".parquet"):
   files.append({"path":x["path"],"size":int(x["size"]),"sha256":((x.get("lfs") or {}).get("sha256") or (x.get("lfs") or {}).get("oid","").removeprefix("sha256:"))})
 files.sort(key=lambda x:x["path"])
 out["configs"][config]={"http":status,"metadata_ms":ms,"tree_json_bytes":n,"file_count":len(files),"total_bytes":sum(x["size"] for x in files),"files":files}
 # one representative available partition and one last-byte range request only
 if files:
  f=files[0];u="https://huggingface.co/datasets/"+DATASET+"/resolve/"+REV+"/"+quote(f["path"],safe="/")+"?download=true"
  with urlopen(Request(u,headers={**H,"Range":"bytes=0-7"}),timeout=30) as r:
   first={"http":r.status,"range":r.headers.get("Content-Range"),"bytes":len(r.read(9)),"final_host":urlsplit(r.geturl()).netloc}
  out["configs"][config]["sample_first_range"]={"path":f["path"],"file_size":f["size"],**first}
print(json.dumps(out,sort_keys=True))
