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
base="https://huggingface.co/api/datasets/"+DATASET+"/tree/"+REV+"/"
for path in ("fills_perp","fills_perp/hyperliquid","fills_perp/hyperliquid/BTC","fills_perp/hyperliquid/ETH"):
 url=base+quote(path,safe="/")+"?recursive=false&expand=true&limit=100"
 try:
  status,items,ms,n=get_json(url)
  out.setdefault("original_tree",{})[path]={"http":status,"latency_ms":ms,"json_bytes":n,"entries":[{"path":x.get("path"),"type":x.get("type"),"size":x.get("size")} for x in items[:30]]}
 except Exception as e:out.setdefault("original_tree",{})[path]={"error":type(e).__name__+": "+str(e)}
viewer="https://datasets-server.huggingface.co/parquet?dataset="+quote(DATASET,safe="/")
status,obj,ms,n=get_json(viewer)
configs={}
for x in obj.get("parquet_files",[]):
 cfg=x.get("config","?")
 a=configs.setdefault(cfg,{"files":0,"bytes":0,"smallest":None,"largest":None,"samples":[]})
 size=int(x.get("size") or 0);a["files"]+=1;a["bytes"]+=size
 a["smallest"]=size if a["smallest"] is None else min(a["smallest"],size)
 a["largest"]=size if a["largest"] is None else max(a["largest"],size)
 if len(a["samples"])<2:a["samples"].append({"filename":x.get("filename"),"size":size,"url_path":urlsplit(x.get("url","")).path})
out["viewer_parquet"]={"http":status,"latency_ms":ms,"json_bytes":n,"partial":obj.get("partial"),"pending":len(obj.get("pending",[])),"failed":len(obj.get("failed",[])),"entries":len(obj.get("parquet_files",[])),"configs":configs}
# Test server-side filter API with a small bounded row request only.
filter_url="https://datasets-server.huggingface.co/filter?dataset="+quote(DATASET,safe="/")+"&config=fills_perp&split=train&where="+quote("coin='BTC'")+"&offset=0&length=10"
try:
 status,rows,ms,n=get_json(filter_url,1_000_000)
 out["viewer_filter"]={"http":status,"latency_ms":ms,"json_bytes":n,"rows":rows.get("rows"),"num_rows_total":rows.get("num_rows_total"),"features":[x.get("name") for x in rows.get("features",[])]}
except Exception as e:out["viewer_filter"]={"error":type(e).__name__+": "+str(e)}
print(json.dumps(out,sort_keys=True))
