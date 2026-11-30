from audit import *
import subprocess
def src(p):
    n=p.name
    if p.parent.name=='book_witnesses':return json.loads(p.read_text())['source']
    if n=='defillama.json':return 'https://api.llama.fi/hacks'
    if n=='ack.csv':return 'https://zenodo.org/records/21906487/files/ack3-h1-2026-defi-incidents-v1.0.csv'
    if n.startswith('CHF-USD'):return 'https://api.frankfurter.dev/v1/'+n[8:18]+'?base=CHF&symbols=USD'
    if n.startswith('aaronson'):return 'https://scottaaronson.blog/?rest_route=/wp/v2/posts/10387&_fields=id,date_gmt,link'
    if 'APR26' in n:return 'https://datasets.tardis.dev/v1/deribit/'+('options_chain' if '-chain' in n else 'quotes')+'/2026/04/01/'+n.replace('-chain','')
    if n.startswith('bybit-funding'):
        _,_,sym,ts=n[:-5].split('-');q=int(ts)
        item=next(x for x in read('alert_execution.csv') if x['sym']==sym)
        return f"https://api.bytick.com/v5/market/funding/history?category=linear&symbol={sym}&startTime={q-86400000}&endTime={item['exit_ms']}&limit=200"
    if n.startswith('coinbase'):
        if 'rsa' in n:asset=n[:-5].split('-')[-1];period='start=2026-11-29T16:00:00Z&end=2026-11-29T19:00:00Z'
        else:asset=n.split('-')[1];period='start=2026-11-30T12:00:00Z&end=2026-11-30T16:10:00Z'
        return f'https://api.exchange.coinbase.com/products/{asset}-USD/candles?{period}&granularity=60'
    sym,interval,day=n[:-4].split('-',2)
    if interval=='metrics':return f'https://data.binance.vision/data/futures/um/daily/metrics/{sym}/{n}'
    freq='daily' if len(day)==10 else 'monthly'
    return f'https://data.binance.vision/data/spot/{freq}/klines/{sym}/{interval}/{n}'
save('source_manifest.csv',[dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.file_digest(p.open('rb'),'sha256').hexdigest(),source=src(p)) for p in sorted(Path('raw').rglob('*')) if p.is_file()])
rev='82f20913eb194bb24f8d0f1bcbb703cac7a6961d';repo=Path('/tmp/ilchron')
if not repo.exists():subprocess.run(['git','clone','-q','--depth=1','https://github.com/DeFiHackLabs/DeFi-Hack-Chronicle.git',str(repo)],check=True)
files=subprocess.check_output(['git','-C',repo,'ls-tree','-r','--name-only',rev,'public/data/hacks']).decode().splitlines();rows=[]
for file in files:
    if not file.endswith('.json'):continue
    j=json.loads(subprocess.check_output(['git','-C',repo,'show',rev+':'+file]));clock=j.get('attackTime',{}).get('startTime')
    if not clock or clock<'2020':continue
    t=dt.datetime.fromisoformat(clock).timestamp()
    posts=sorted(((((int(m[1])>>22)+1288834974657)/1000),u) for u in j['references'] if isinstance(u,str) and (m:=re.search(r'/status/(\d+)',u)))
    pts=[(s,u) for s,u in posts if t<=s<t+7*86400];s,u=pts[0] if pts else (None,'');row=dict(protocol=j['protocol'],source='https://github.com/DeFiHackLabs/DeFi-Hack-Chronicle/blob/'+rev+'/'+file,chain_clock=clock,post_clock=utc(s) if s else '',url=u,lag_min=(s-t)/60 if s else '',asset_return='',btc_return='',relative='')
    for protocol,sym in [('Radiant Capital','RDNT'),('Huma Finance','HUMA'),('THORChain','RUNE')]:
        if j['protocol']==protocol and s:
            a=int(t)//60*60;b=int(s)//60*60;px=prices(sym+'USDT-1m-*.zip');btc=prices('BTCUSDT-1m-*.zip')
            if all(k in d for k in (a,b) for d in (px,btc)):row.update(asset_return=px[b]/px[a]-1,btc_return=btc[b]/btc[a]-1,relative=(px[b]/px[a])/(btc[b]/btc[a])-1)
    rows.append(row)
save('chronicle_events.csv',rows)
