"""Rebuild the published-incident catalogue using source links only, before opening prices."""
import csv,datetime as dt,hashlib,json,re,subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
cache=Path('/tmp/rekt-info-lag');cache.mkdir(exist_ok=True)
def page(slug):
    p=cache/slug
    if not p.exists():subprocess.run(['curl','-fsSL','--retry','1','--max-time','35','https://rekt.news/'+slug,'-o',str(p)],check=True,stderr=subprocess.DEVNULL)
    s=p.read_bytes()
    return json.loads(re.search(rb'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>',s,re.S)[1])['props']['pageProps'],hashlib.sha256(s).hexdigest()
def date(s):
    for fmt in ('%m/%d/%Y','%m/%d/%y','%Y-%m-%d'):
        try:return dt.datetime.strptime(s.strip(),fmt).replace(tzinfo=dt.timezone.utc)
        except ValueError:pass
    return dt.datetime(1900,1,1,tzinfo=dt.timezone.utc)
allow={'peckshield','peckshieldalert','certikalert','blocksecteam','phalcon_xyz','cyversalerts','slowmist_team','zachxbt','spreekaway'}
def extract(r):
    slug=r['slug'];day=date(r['rekt']['date']);record=dict(slug=slug,date=day.date().isoformat(),url='https://rekt.news/'+slug,sha='',clock='',status_url='',count=0,state='NO_ELIGIBLE_CITATION')
    try:
        data,record['sha']=page(slug)
        refs=set(re.findall(r'https?://(?:www\.)?(?:twitter|x)\.com/(\w+)/status/(\d+)',data['content'],re.I))
        clocks=sorted((((int(i)>>22)+1288834974657)/1000,a,i) for a,i in refs if a.lower() in allow)
        ok=[v for v in clocks if day.timestamp()<=v[0]<day.timestamp()+172800]
        if ok:
            t,a,i=ok[0];record.update(clock=dt.datetime.fromtimestamp(t,dt.timezone.utc).isoformat(),status_url=f'https://x.com/{a}/status/{i}',count=len(ok),state='CITED')
    except Exception as e:record['state']='SOURCE_ERROR_'+type(e).__name__
    return record
if __name__=='__main__':
    catalogue=[r for r in page('leaderboard')[0]['leaderboard'] if r.get('slug') and r['rekt'].get('date') and '2020'<=date(r['rekt']['date']).isoformat()[:10]<='2026-11-30']
    with ThreadPoolExecutor(12) as ex:rows=list(ex.map(extract,catalogue))
    with open('rekt_catalogue.csv','w') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
