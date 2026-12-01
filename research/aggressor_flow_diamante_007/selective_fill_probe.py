#!/usr/bin/env python3
import hashlib, io, json, time
from datetime import datetime
from urllib.request import Request, urlopen
from urllib.parse import quote, urlsplit
import pyarrow.parquet as pq

DATASET="Hydromancer/hyperliquid-reservoir"
REV="6b40203b4363771c26d4b1ecfda7dca92263e3d4"
H={"User-Agent":"AGGRESSOR-FLOW-DIAMANTE-008-selective-probe/1.0"}
PATH="fills_perp/hyperliquid/fills_perp_hyperliquid_2025-12-15.parquet"
EVENT_START=datetime.fromisoformat("2025-12-15T14:40:00+00:00")
EVENT_END=datetime.fromisoformat("2025-12-15T15:00:00+00:00")

def get_json(url,cap=2_000_000):
 with urlopen(Request(url,headers=H),timeout=30) as r:
  b=r.read(cap+1)
  if len(b)>cap: raise RuntimeError("JSON cap exceeded")
  return json.loads(b),r.status,r.headers

class RangeReader(io.RawIOBase):
 def __init__(self,url,size,max_bytes=180_000_000):
  self.url=url;self.size=size;self.pos=0;self.max_bytes=max_bytes;self.bytes=0;self.requests=[]
 def readable(self):return True
 def seekable(self):return True
 def tell(self):return self.pos
 def seek(self,offset,whence=io.SEEK_SET):
  self.pos={io.SEEK_SET:offset,io.SEEK_CUR:self.pos+offset,io.SEEK_END:self.size+offset}[whence]
  if self.pos<0:raise ValueError("negative seek")
  return self.pos
 def read(self,n=-1):
  if n is None or n<0:n=self.size-self.pos
  if n==0 or self.pos>=self.size:return b""
  end=min(self.size,self.pos+n)-1
  if self.bytes+(end-self.pos+1)>self.max_bytes:raise RuntimeError("RANGE_BYTE_CAP")
  req=Request(self.url,headers={**H,"Range":f"bytes={self.pos}-{end}"})
  start=time.monotonic()
  with urlopen(req,timeout=45) as r:
   b=r.read(end-self.pos+2);headers={k.lower():v for k,v in r.headers.items()}
   if r.status!=206:raise RuntimeError("RANGE_HTTP_"+str(r.status))
   if len(b)!=end-self.pos+1:raise RuntimeError("RANGE_LENGTH_MISMATCH")
   self.requests.append({"start":self.pos,"end":end,"bytes":len(b),"etag":headers.get("etag"),"content_range":headers.get("content-range"),"host":urlsplit(r.geturl()).netloc,"ms":round((time.monotonic()-start)*1000,1)})
  self.pos+=len(b);self.bytes+=len(b)
  return b

out={"revision":REV,"path":PATH,"event_start_utc":EVENT_START.isoformat(),"event_end_utc":EVENT_END.isoformat(),"requester_pays":False}
tree="https://huggingface.co/api/datasets/"+DATASET+"/tree/"+REV+"/fills_perp/hyperliquid?recursive=false&expand=true&limit=100"
items,code,headers=get_json(tree)
m=next(x for x in items if x.get("path")==PATH)
out["file"]={"http":code,"size":m["size"],"sha256":(m.get("lfs") or {}).get("sha256") or (m.get("lfs") or {}).get("oid","").removeprefix("sha256:")}
url="https://huggingface.co/datasets/"+DATASET+"/resolve/"+REV+"/"+quote(PATH,safe="/")+"?download=true"
rr=RangeReader(url,int(m["size"]))
pf=pq.ParquetFile(rr)
names=pf.schema_arrow.names
out["range_metadata"]={"schema":names,"row_groups":pf.metadata.num_row_groups,"rows":pf.metadata.num_rows,"bytes_fetched":rr.bytes,"requests":rr.requests}
if "timestamp" not in names:raise RuntimeError("timestamp field missing")
idx=names.index("timestamp")
selected=[]
for i in range(pf.metadata.num_row_groups):
 col=pf.metadata.row_group(i).column(idx)
 st=col.statistics
 if not st or not st.has_min_max:
  selected.append(i);continue
 lo=datetime.fromisoformat(str(st.min).replace('Z','+00:00'));hi=datetime.fromisoformat(str(st.max).replace('Z','+00:00'))
 if lo<=EVENT_END and hi>=EVENT_START:
  selected.append(i)
out["time_pruning"]={"selected_row_groups":selected,"selected_count":len(selected),"fraction":len(selected)/pf.metadata.num_row_groups if pf.metadata.num_row_groups else None,"sample_group_ranges":[]}
for i in range(min(pf.metadata.num_row_groups,4)):
 st=pf.metadata.row_group(i).column(idx).statistics
 out["time_pruning"]["sample_group_ranges"].append({"group":i,"min":str(st.min) if st and st.has_min_max else None,"max":str(st.max) if st and st.has_min_max else None})
if selected:
 table=pf.read_row_groups(selected,columns=["timestamp","coin","side","direction","price","size","crossed","trade_id","tx_hash","order_id","is_liquidation"])
 out["event_slice"]={"rows_fetched":table.num_rows,"bytes_fetched_including_footer":rr.bytes,"schema_columns":table.schema.names,"sample_rows":table.slice(0,8).to_pylist()}
 out["range_metadata"]["bytes_fetched"]=rr.bytes;out["range_metadata"]["requests"]=rr.requests
print(json.dumps(out,sort_keys=True,default=str))
