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

out={"revision":REV,"source":"Hydromancer/hyperliquid-reservoir","requester_pays":False}
url="https://huggingface.co/api/datasets/"+DATASET+"/tree/"+REV+"?recursive=false&expand=true&limit=100"
status,root,ms,n=get_json(url)
out["root_tree"]={"http":status,"latency_ms":ms,"json_bytes":n,"entries":[{"path":x.get("path"),"type":x.get("type"),"size":x.get("size")} for x in root]}
viewer="https://datasets-server.huggingface.co/parquet?dataset="+quote(DATASET,safe="/")
status,obj,ms,n=get_json(viewer)
configs={}
for x in obj.get("parquet_files",[]):
 cfg=x.get("config","?")
 a=configs.setdefault(cfg,{"files":0,"bytes":0,"samples":[]})
 a["files"]+=1;a["bytes"]+=int(x.get("size") or 0)
 if len(a["samples"])<4:a["samples"].append({"filename":x.get("filename"),"size":x.get("size"),"url_host":urlsplit(x.get("url","")).netloc,"url_path":urlsplit(x.get("url","")).path})
out["viewer_parquet"]={"http":status,"latency_ms":ms,"json_bytes":n,"partial":obj.get("partial"),"pending":len(obj.get("pending",[])),"failed":len(obj.get("failed",[])),"entries":len(obj.get("parquet_files",[])),"configs":configs}
for config in ("fills_perp","orderbooks_perps","candles_1m"):
 url="https://huggingface.co/api/datasets/"+DATASET+"/tree/"+REV+"/"+config+"?recursive=false&expand=true&limit=100"
 status,items,ms,n=get_json(url)
 out.setdefault("config_trees",{})[config]={"http":status,"latency_ms":ms,"json_bytes":n,"entries":[{"path":x.get("path"),"type":x.get("type"),"size":x.get("size")} for x in items[:20]]}
print(json.dumps(out,sort_keys=True))
