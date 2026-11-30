"""Run in the directory containing raw/ from the linked Drive ZIP. Python standard library."""
import csv,datetime as dt,hashlib,io,itertools,json,math,random,re,statistics as st,zipfile,gzip
from collections import defaultdict
from pathlib import Path
U=dt.timezone.utc
def utc(t):return dt.datetime.fromtimestamp(t,U).isoformat()
def read(p):return list(csv.DictReader(open(p)))
def save(p,rs):
    if not rs:raise ValueError('No observations: '+p)
    with open(p,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
def prices(pattern):
    px={}
    for p in Path('raw').glob(pattern):
        with zipfile.ZipFile(p) as z:
            for r in csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))):
                px[int(r[0])//(1000000 if len(r[0])>=16 else 1000)]=float(r[1])
    return px
def impact(levels,quantity):
    filled=value=0.
    for price,size in levels:
        take=min(size,quantity-filled);filled+=take;value+=take*price
        if filled>=quantity:break
    return filled,value
def alert_capital():
    rows=[]
    for p in Path('raw/book_witnesses').glob('*.json'):
        book=json.loads(p.read_text());day=utc(book['entry_ms']/1000)[:10];sym=book['source'].split('/')[-2]
        fx=json.loads(Path(f'raw/CHF-USD-{day}.json').read_text())['rates']['USD']
        funding=json.loads(next(Path('raw').glob('bybit-funding-'+sym+'-*.json')).read_text())['result']['list']
        crossed=[r for r in funding if book['entry_ms']<int(r['fundingRateTimestamp'])<=book['exit_ms']]
        assert funding and not crossed
        for cap in (100,250,500,1000,5000):
            qty=int(cap*.99*fx/book['bids'][0][0]);sold,sale=impact(book['bids'],qty);bought,cost=impact(book['asks'],sold)
            assert abs(sold-bought)<1e-8
            row=dict(id=p.stem,date=day,sym=sym,cap=cap,qty=sold,entry_ms=book['entry_ms'],exit_ms=book['exit_ms'],fx=fx,settlements=len(crossed),sell_usdt=sale,buy_usdt=cost)
            for label,rate in [('base',.00055),('adverse',.0015),('severe',.0035)]:row[label]=(sale-cost-rate*(sale+cost))/fx
            rows.append(row)
    return sorted(rows,key=lambda r:(r['date'],r['cap']))
def normalize():
    rs=[dict(date=utc(x['date'])[:10],name=x['name'],chains='|'.join(x['chain'] or []),amount=x['amount'],id=x['defillamaId']) for x in json.loads(Path('raw/defillama.json').read_text()) if '2020'<=utc(x['date'])[:10]<='2026-11-30']
    save('catalogue.csv',rs)
    events=[]
    for r in read('raw/ack.csv'):
        start=dt.datetime.fromisoformat(r['hack_date']).replace(tzinfo=U).timestamp()
        urls=re.findall(r'https?://(?:x|twitter)\.com/[^/ ;]+/status/(\d+)',r['source_urls'])
        times=sorted((((int(i)>>22)+1288834974657)/1000,i) for i in urls)
        ok=[v for v in times if start<=v[0]<start+172800];t,i=ok[0] if ok else (None,'')
        events.append(dict(id=r['id'],protocol=r['protocol'],date=r['hack_date'],clock=utc(t) if t else '',post=i))
    save('ack_clocks.csv',events)
    return events
def relative(events,px,step,delays,horizons):
    selected={}
    for r in sorted((x for x in events if x['clock']),key=lambda x:x['clock']):selected.setdefault(r['clock'][:10],r)
    rows=[]
    for day,r in selected.items():
        t=dt.datetime.fromisoformat(r['clock']).timestamp()
        for delay in delays:
            entry=(int(t)//step+1)*step+delay
            for h in horizons:
                times=[entry,entry+60*h,entry-604800,entry-604800+60*h]
                if all(i in px for i in times):
                    a,b,c,d=[px[i] for i in times];rows.append(dict(day=day,id=r.get('id',r.get('slug')),clock=r['clock'],entry=utc(entry),delay=delay,minutes=h,raw=1-b/a,placebo=1-d/c,paired=d/c-b/a))
    return rows
def weekstat(rs):
    blocks=defaultdict(list)
    for r in rs:blocks[dt.date.fromisoformat(r['day']).isocalendar()[:2]].append(r['paired'])
    g=list(blocks.values());obs=sum(map(sum,g));rng=random.Random(1153);means=[];exceed=0
    for _ in range(10000):
        draws=rng.choices(g,k=len(g));means.append(sum(map(sum,draws))/sum(map(len,draws)))
        exceed+=abs(sum(rng.choice([-1,1])*sum(x) for x in g))>=abs(obs)
    means.sort();return dict(n=len(rs),weeks=len(g),gross=st.mean(r['raw'] for r in rs),wins=sum(r['raw']>0 for r in rs),placebo=st.mean(r['placebo'] for r in rs),paired=obs/len(rs),ci=[means[249],means[9749]],p_adj=min(1,8*(exceed+1)/10001),without_top3=st.mean(sorted(r['paired'] for r in rs)[:-3]))
def publication_windows():
    events={'Aaronson':'2026-11-27T20:01:14+00:00','Bruckhoff26':'2026-11-26T13:37:51.433+00:00','Bruckhoff28':'2026-11-28T00:26:06.354+00:00','Musk':'2026-11-29T17:40:35.847+00:00','Reuters_BSI':'2026-11-30T14:47:10+00:00','Kroger_Reuters':'2021-11-05T11:58:24+00:00','Walmart_wire':'2021-09-13T15:18:00+00:00'}
    rows=[]
    for name,clock in events.items():
        assets=['BCH'] if name.startswith('Kroger') else ['LTC'] if name.startswith('Walmart') else ['BTC','ETH','SOL']
        for sym in assets:
            px=prices(sym+'USDT-1m-*.zip');venue='Binance'
            if name=='Reuters_BSI':
                px={r[0]:r[3] for r in json.loads(Path(f'raw/coinbase-{sym}-2026-11-30-hourlywindows.json').read_text())};venue='Coinbase'
            t=int(dt.datetime.fromisoformat(clock).timestamp())//60*60
            for h in (-60,-15,1,5,15,30,60,240,1440,4320,10080):
                if t in px and t+h*60 in px:rows.append(dict(publication=name,symbol=sym,venue=venue,clock=clock,minutes=h,anchor=px[t],other=px[t+h*60],change=px[t+h*60]/px[t]-1 if h>0 else px[t]/px[t+h*60]-1))
    save('publication_windows.csv',rows)
def options():
    signal=((2039404931778535427>>22)+1288834974657)/1000;rs=[]
    for p in Path('raw').glob('BTC-*APR26*.csv.gz'):
        for stage,t in [('entry',signal+300),('exit',signal+3900)]:
            prev=None
            with gzip.open(p,'rt') as f:
                for r in csv.DictReader(f):
                    if int(r['local_timestamp'])/1e6>t:break
                    prev=r
            if prev:
                rs.append(dict(file=p.name,stage=stage,age=t-int(prev['timestamp'])/1e6,bid=prev.get('bid_price'),ask=prev.get('ask_price'),bidqty=prev.get('bid_amount'),askqty=prev.get('ask_amount'),bid_iv=prev.get('bid_iv'),ask_iv=prev.get('ask_iv')))
    save('option_surface.csv',rs)
if __name__=='__main__':
    cap=alert_capital();save('alert_execution.csv',cap);events=normalize();publication_windows();options()
    px=prices('ETHBTC-1m-*.zip');ack=relative(events,px,60,[300],[1,5,15,30,60,240,1440,4320,10080]);save('ack_event_returns.csv',ack)
    results={}
    for label,start,end in [('train','2026-01','2026-03'),('validation','2026-03','2026-05'),('test','2026-05','2026-07')]:results['ack_'+label]=weekstat([r for r in ack if r['minutes']==60 and start<=r['day']<end])
    if Path('rekt_catalogue.csv').exists():
        rekt=relative(read('rekt_catalogue.csv'),prices('ETHBTC-1h-*.zip'),3600,[0],[60]);save('rekt_event_returns.csv',rekt)
        for label,start,end in [('train','2020','2024'),('validation','2024','2025'),('test','2025','2027')]:results['rekt_'+label]=weekstat([r for r in rekt if start<=r['day']<end])
    Path('statistics.json').write_text(json.dumps(results,indent=2))
