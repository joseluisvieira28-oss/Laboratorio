"""Marketable BTC perpetual replay. Archive event time, first update within 2s, separate entry and exit."""
import bisect,csv,datetime as dt,hashlib,io,json,math,subprocess,zipfile
from pathlib import Path
from audit import save,utc
cache=Path('/tmp/bookhist');cache.mkdir(exist_ok=True)
def replay(day,clock):
    base=int(dt.datetime.fromisoformat(day+'T'+clock+'+00:00').timestamp())*1000
    delays=(5,30,60,300,900,1800,3600)
    starts=sorted(base+d*1000 for d in delays);ends=[s+900000 for s in starts]
    bids={};asks={s:[] for s in ends};seen={s:set() for s in ends}
    path=cache/(day+'.zip');url='https://data.binance.vision/data/futures/um/daily/bookTicker/BTCUSDT/BTCUSDT-bookTicker-'+day+'.zip'
    if not path.exists():subprocess.run(['curl','-fsSL','--retry','1',url,'-o',str(path)],check=True)
    with zipfile.ZipFile(path) as z,z.open(z.namelist()[0]) as f:
        for line in f:
            v=line.rstrip().split(b',')
            if not v[-1].isdigit():continue
            ts=int(v[-1]);i=bisect.bisect_right(starts,ts)-1
            if i>=0 and ts-starts[i]<=2000 and (starts[i] not in bids or ts<bids[starts[i]][0]):bids[starts[i]]=(ts,float(v[1]),float(v[2]))
            j=bisect.bisect_right(ends,ts)-1
            if j>=0 and ts-ends[j]<=15000:
                k=ends[j];price=float(v[3])
                if price not in seen[k]:asks[k].append((ts,price,float(v[4])));seen[k].add(price)
    (Path('denial_book_'+day+'.json')).write_text(json.dumps(dict(source=url,sha256=hashlib.file_digest(path.open('rb'),'sha256').hexdigest(),bids=bids,asks=asks)))
    fx=json.loads(Path(f'raw/CHF-USD-{day}.json').read_text())['rates']['USD'];rows=[]
    for d in delays:
        s=base+d*1000
        if s not in bids or not asks[s+900000] or asks[s+900000][0][0]>s+902000:continue
        _,bid,size=bids[s]
        for cap in (100,250,500,1000,5000):
            target=int(cap*.99*fx/bid*1000)/1000
            sold=math.floor(min(size,target)*1000+1e-8)/1000;remaining=sold;cost=0
            for ts,price,q in asks[s+900000]:
                take=math.floor(min(remaining,q)*1000+1e-8)/1000;cost+=take*price;remaining-=take
                if remaining<.0005:break
            row=dict(date=day,clock=clock,delay=d,cap=cap,requested=target,sold=sold,remaining=round(remaining,6),bid=bid,ask_vwap=cost/sold if sold else '',entry=utc(s/1000),fx=fx)
            for label,rate in [('base',.0005),('adverse',.0015),('severe',.0035)]:row[label]=(sold*bid-cost-(sold*bid+cost)*rate)/fx if remaining<.0005 else ''
            rows.append(row)
    return rows
if __name__=='__main__':save('denial_execution.csv',replay('2023-10-16','14:32:23')+replay('2024-01-09','21:27:00'))
