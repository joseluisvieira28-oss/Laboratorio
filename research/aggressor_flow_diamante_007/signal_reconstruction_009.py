#!/usr/bin/env python3
"""Causal P01-P03 reconstruction from the frozen corrected cluster manifest.

No price-outcome or L2 data is read. Only event-window rows from original daily
Hyperliquid fill Parquet files are Range-read. Each batch checkpoint is resumable.
"""
from __future__ import annotations
import hashlib, io, json, os, sys, time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen
import pyarrow.parquet as pq

DATASET='Hydromancer/hyperliquid-reservoir'
REV='6b40203b4363771c26d4b1ecfda7dca92263e3d4'
FEATURE_VERSION=2
ROOT=Path(__file__).resolve().parent
MANIFEST=Path(os.getenv('AF009_MANIFEST',ROOT/'episode_census_receipt.json'))
OUT=Path(os.getenv('AF009_CHECKPOINT_DIR',ROOT/'checkpoints_009'))
MAX_FILE_READ=400_000_000
MAX_TOTAL_READ=30_000_000_000
TIMEOUT=45
USER_AGENT='AGGRESSOR-FLOW-DIAMANTE-009-read-only/1.0'
COLS=['timestamp','coin','side','direction','price','size','crossed','is_liquidation','liquidation_method','trade_id','tx_hash']

class RangeFile(io.RawIOBase):
 def __init__(self,url,size,limit):
  super().__init__();self.url=url;self.size=size;self.pos=0;self.limit=limit;self.n=0;self.receipts=[]
 def readable(self): return True
 def seekable(self): return True
 def tell(self): return self.pos
 def seek(self,offset,whence=0):
  self.pos=offset if whence==0 else self.pos+offset if whence==1 else self.size+offset
  return self.pos
 def read(self,n=-1):
  if n is None or n<0:n=self.size-self.pos
  if n<=0 or self.pos>=self.size:return b''
  end=min(self.size,self.pos+n)-1
  if self.n+end-self.pos+1>self.limit: raise RuntimeError('PER_FILE_RANGE_CAP')
  req=Request(self.url,headers={'User-Agent':USER_AGENT,'Range':f'bytes={self.pos}-{end}'})
  started=time.monotonic()
  with urlopen(req,timeout=TIMEOUT) as r:
   body=r.read(end-self.pos+2);h={k.lower():v for k,v in r.headers.items()}
   if r.status!=206:raise RuntimeError(f'RANGE_HTTP_{r.status}')
   if len(body)!=end-self.pos+1:raise RuntimeError('RANGE_LENGTH_MISMATCH')
   self.receipts.append({'content_range':h.get('content-range'),'etag':h.get('etag'),'bytes':len(body),'sha256':hashlib.sha256(body).hexdigest(),'final_host':urlsplit(r.geturl()).netloc,'elapsed_ms':round((time.monotonic()-started)*1000,2)})
  self.pos+=len(body);self.n+=len(body);return body

def get_size(url):
 req=Request(url,headers={'User-Agent':USER_AGENT,'Range':'bytes=0-0'})
 with urlopen(req,timeout=TIMEOUT) as r:
  h={k.lower():v for k,v in r.headers.items()};cr=h.get('content-range','')
  if r.status!=206 or '/' not in cr:raise RuntimeError(f'SIZE_RANGE_FAILED {r.status} {cr}')
  return int(cr.rsplit('/',1)[1]),h.get('etag'),r.geturl()

def event_dt(e):return datetime.fromisoformat(e['time']).astimezone(timezone.utc)
def file_url(day):
 path=f'fills_perp/hyperliquid/fills_perp_hyperliquid_{day.isoformat()}.parquet'
 return path,f'https://huggingface.co/datasets/{DATASET}/resolve/{REV}/{quote(path,safe="/")}?download=true'
def load_intervals():
 m=json.loads(MANIFEST.read_text());clusters=m.get('clusters')
 if not clusters:raise RuntimeError('Manifest lacks full corrected clusters')
 byday=defaultdict(list)
 for c in clusters:
  for e in c['events']:
   t=event_dt(e);start=t-timedelta(minutes=5);end=t+timedelta(minutes=5)
   d=start.date()
   while d<=end.date():byday[d].append({'cluster_id':c['cluster_id'],'event':e,'start':start,'end':end}) ;d+=timedelta(days=1)
 return m,byday

def selected_groups(pf,intervals):
 idx=pf.schema_arrow.get_field_index('timestamp');chosen=[]
 for i in range(pf.metadata.num_row_groups):
  st=pf.metadata.row_group(i).column(idx).statistics
  if not st or not st.has_min_max:chosen.append(i);continue
  lo=st.min if st.min.tzinfo else st.min.replace(tzinfo=timezone.utc)
  hi=st.max if st.max.tzinfo else st.max.replace(tzinfo=timezone.utc)
  if any(lo<=x['end'] and hi>=x['start'] for x in intervals):chosen.append(i)
 return chosen

def minute_rows(table, intervals):
 rows=table.to_pylist(); out=defaultdict(lambda:defaultdict(lambda:defaultdict(float)))
 seen=set();dup=0
 for r in rows:
  t=r['timestamp'];t=t.replace(tzinfo=timezone.utc) if t.tzinfo is None else t.astimezone(timezone.utc)
  coin=r['coin'];
  if coin not in ('BTC','ETH') or not any(x['start']<=t<=x['end'] for x in intervals):continue
  side=str(r['side']).lower();direction=str(r['direction']).lower();px=float(r['price']);sz=float(r['size']);notional=px*sz
  key=(coin,r['tx_hash'],r['trade_id'],int(t.timestamp()*1000),side)
  minute=datetime.fromtimestamp(int(t.timestamp()//60)*60,tz=timezone.utc)
  method=str(r['liquidation_method'] or '').lower()
  isliq=bool(r['is_liquidation']) or method in ('market','backstop')
  if r['crossed'] is not True:
   if isliq and method=='backstop' and side=='sell' and 'long' in direction:
    out[coin][minute]['backstop_sell_liquidation_usd']+=notional
   continue
  if key in seen:dup+=1;continue
  seen.add(key)
  b=out[coin][minute]
  if isliq and method=='market' and side=='sell' and ('long' in direction): b['forced_sell_market']+=notional
  if isliq:continue
  b['cvd']+=notional if side=='buy' else -notional
  if side=='buy' and direction=='open long':b['open_long_buy']+=notional
  elif side=='buy' and direction=='close short':b['close_short_buy']+=notional
  elif direction in ('long > short','short > long'):b['flip_notional']+=notional
  b['voluntary_buy' if side=='buy' else 'voluntary_sell']+=notional
 return out,dup

def process_day(day,items,total):
 path,url=file_url(day);size,etag,final=get_size(url)
 rf=RangeFile(url,size,MAX_FILE_READ);pf=pq.ParquetFile(rf)
 groups=selected_groups(pf,items)
 if not groups:return {'feature_version':FEATURE_VERSION,'date':str(day),'status':'NO_OVERLAPPING_ROWGROUP','file_size':size,'etag':etag,'row_groups':pf.metadata.num_row_groups,'selected_groups':[],'bytes_range':0,'signals':[]}
 proj=[x for x in COLS if x in pf.schema_arrow.names]
 table=pf.read_row_groups(groups,columns=proj)
 all_intervals=[x for x in items]
 rows,dup=minute_rows(table,all_intervals)
 signals=[]
 # Candidate checks per asset event. Flow windows use only completed 1m bars.
 for item in items:
  e=item['event'];coin=e['asset'];t=event_dt(e); mins=rows.get(coin,{})
  def agg(a,b,key):return sum(v.get(key,0.0) for tm,v in mins.items() if a<=tm<b)
  pre=agg(t-timedelta(minutes=5),t,'forced_sell_market')
  post=agg(t,t+timedelta(minutes=5),'forced_sell_market')
  exhaustion=pre>0 and post<=0.5*pre
  bars=[]
  for k in range(5):
   tm=t+timedelta(minutes=k);bars.append((tm,mins.get(tm,{})))
  cvd=[x[1].get('cvd',0) for x in bars]
  cvd_level=[];running=0
  for x in cvd:running+=x;cvd_level.append(running)
  last3=cvd[-3:];nonnewlow=bool(cvd_level) and cvd_level[-1]>=min(cvd_level)
  rises=sum(x>0 for x in last3)
  cvd_ok=nonnewlow and rises>=2
  pair=None;close_pair=None
  for k in range(4):
   op=sum(bars[j][1].get('open_long_buy',0) for j in (k,k+1))
   cs=sum(bars[j][1].get('close_short_buy',0) for j in (k,k+1))
   if pair is None and op>0 and op>cs:pair={'first_minute':bars[k][0].isoformat(),'open_long_usd':op,'close_short_usd':cs}
   if close_pair is None and cs>0 and cs>op:close_pair={'first_minute':bars[k][0].isoformat(),'close_short_usd':cs,'open_long_usd':op}
  # Price condition is audited later from 1m candles; never silently approximate from one fill.
  backstop=agg(t,t+timedelta(minutes=5),'backstop_sell_liquidation_usd')
  signals.append({'cluster_id':item['cluster_id'],'asset':coin,'event_time':t.isoformat(),'forced_pre5_usd':pre,'forced_post5_usd':post,'backstop_post5_usd':backstop,'exhaustion_ge50':exhaustion,'cvd_levels_5m':cvd_level,'cvd_2of3_and_no_new_low':cvd_ok,'open_long_pair':pair,'close_short_dominant_pair':close_pair,'price_confirmation':'NOT_YET_TESTED','eligible_p03_preprice':bool(exhaustion and cvd_ok and pair)})
 total['bytes']+=rf.n
 if total['bytes']>MAX_TOTAL_READ:raise RuntimeError('TOTAL_RANGE_BUDGET_EXCEEDED')
 return {'feature_version':FEATURE_VERSION,'date':str(day),'status':'OK','path':path,'file_size':size,'file_etag':etag,'final_host':urlsplit(final).netloc,'row_groups':pf.metadata.num_row_groups,'selected_groups':groups,'rows_read':table.num_rows,'bytes_range':rf.n,'range_receipts':rf.receipts,'exact_duplicate_rows_dropped':dup,'signals':signals}

def main():
 OUT.mkdir(parents=True,exist_ok=True)
 m,byday=load_intervals();total={'bytes':0}
 done={p.stem for p in OUT.glob('fills_*.json')}
 dates=sorted(byday)
 print('MANIFEST',len(m['clusters']),'cluster rows',sum(len(c['events']) for c in m['clusters']),'fill dates',len(dates),flush=True)
 for day in dates:
  outpath=OUT/f'fills_{day.isoformat()}.json'
  if outpath.exists():
   old=json.loads(outpath.read_text())
   if old.get('feature_version')==FEATURE_VERSION and old.get('status') in ('OK','NO_OVERLAPPING_ROWGROUP'):
    total['bytes']+=old.get('bytes_range',0);continue
  try:receipt=process_day(day,byday[day],total)
  except Exception as e:receipt={'date':str(day),'status':'ERROR','error':type(e).__name__+': '+str(e)}
  outpath.write_text(json.dumps(receipt,sort_keys=True))
  print('CHECKPOINT',day,receipt['status'],'bytes',receipt.get('bytes_range',0),'signals',len(receipt.get('signals',[])),flush=True)
  if receipt['status']=='ERROR':break
  if total['bytes']>MAX_TOTAL_READ:break
 sums=defaultdict(lambda:defaultdict(int));nvalid=0
 for f in sorted(OUT.glob('fills_*.json')):
  x=json.loads(f.read_text())
  for s in x.get('signals',[]):
   z=sums[s['asset']];z['asset_event_rows']+=1;z['exhaustion']+=int(s['exhaustion_ge50']);z['cvd']+=int(s['cvd_2of3_and_no_new_low']);z['open_long']+=int(bool(s['open_long_pair']));z['close_short_dominant']+=int(bool(s.get('close_short_dominant_pair')));z['preprice_p03']+=int(s['eligible_p03_preprice']);z['exhaustion_cvd']+=int(s['exhaustion_ge50'] and s['cvd_2of3_and_no_new_low']);z['exhaustion_openlong']+=int(s['exhaustion_ge50'] and bool(s['open_long_pair']))
 errors=[json.loads(f.read_text()) for f in OUT.glob('fills_*.json') if json.loads(f.read_text()).get('status')=='ERROR']
 receipt={'revision':REV,'manifest_clusters':len(m['clusters']),'date_batches_requested':len(dates),'date_checkpoints_present':sum(1 for f in OUT.glob('fills_*.json') if json.loads(f.read_text()).get('status')=='OK'),'bytes_total_range':total['bytes'],'signal_funnel_preprice':{k:dict(v) for k,v in sums.items()},'price_confirmation':'not evaluated','L2':'not read','PnL':'not calculated','errors':errors,'status':'SIGNAL_SOURCE_BATCH_COMPLETE' if not errors and sum(1 for f in OUT.glob('fills_*.json') if json.loads(f.read_text()).get('status')=='OK')>=len(dates) else 'INSUFFICIENT_EVIDENCE'}
 (OUT/'signal_summary.json').write_text(json.dumps(receipt,indent=2,sort_keys=True));print('SIGNAL_SUMMARY',json.dumps(receipt,sort_keys=True))
 if errors:sys.exit(2)
if __name__=='__main__': main()
