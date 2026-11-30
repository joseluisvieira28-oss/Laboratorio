"""Fixed-capital sums, leave-best-out, exact sign permutation, price-only classifiers and placebo."""
from audit import *
def metrics(rs):
    values=[float(r['base']) for r in rs];n=len(values);peak=total=dd=0
    for v in values:total+=v;peak=max(peak,total);dd=max(dd,peak-total)
    rng=random.Random(1153);boot=sorted(st.mean(rng.choices(values,k=n)) for _ in range(20000))
    p=sum(abs(sum(a*b for a,b in zip(signs,values)))>=abs(total)-1e-10 for signs in itertools.product([-1,1],repeat=n))/2**n
    return dict(n=n,wins=sum(v>0 for v in values),base=total,adverse=sum(float(r['adverse']) for r in rs),severe=sum(float(r['severe']) for r in rs),expectancy=st.mean(values),drawdown=dd,profit_factor=sum(max(v,0) for v in values)/sum(-min(v,0) for v in values),without_best=total-max(values),without_best3=sum(sorted(values)[:-3]) if n>3 else '',lo=boot[499],hi=boot[19499],p_exact=p,p8=min(1,8*p))
rows=[]
for label,rs in [('alerts',read('alert_execution.csv')),('denials',[r for r in read('denial_execution.csv') if r['delay']=='300'])]:
    for cap in ['100','250','500','1000','5000']:
        rows.append(dict(series=label,capital=cap,**metrics(sorted((r for r in rs if r['cap']==cap),key=lambda r:r['date']))))
save('capital_summary.csv',rows)
px=prices('ETHBTC-1m-*.zip')
rr=[r for r in read('ack_event_returns.csv') if r['minutes']=='60'];panic=[]
for r in rr:
    e=int(dt.datetime.fromisoformat(r['entry']).timestamp());s=e-300
    r['prior']=px[s]/px[s-3600]-1;r['regime']='up' if r['prior']>=0 else 'down';r['bear']=float(r['raw'])>0
    if r['prior']<=-.005:
        gross=px[e+3600]/px[e]-1
        panic.append(dict(id=r['id'],day=r['day'],prior=r['prior'],gross=gross,adverse=gross-.003*(2+gross)))
save('panic_proxy.csv',panic)
test=[r for r in rr if r['day']>='2026-05'];classrows=[]
for r in test:
    train=[x for x in rr if x['day'][:7]<r['day'][:7] and x['regime']==r['regime']]
    pred=(1+sum(x['bear'] for x in train))/(2+len(train))>.5
    classrows.append(dict(id=r['id'],day=r['day'],regime=r['regime'],actual=r['bear'],A=True,B=pred,A_proxy=float(r['raw'])-.002,B_proxy=float(r['raw'])-.002 if pred else 0))
save('classifier_oos.csv',classrows)
