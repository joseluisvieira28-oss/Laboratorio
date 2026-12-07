"""SWARM008 historical discovery only; no trading, payments, wallet or live execution.
Attribution: Slink Dev, PumpFun Launch Corpus (2026), derived aggregate analysis.
Never use entry_price_* columns, stale wallet stats, outcome labels or future prices as features.
"""
import pathlib, json, hashlib, urllib.request, time, math
import duckdb
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score, brier_score_loss
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from swarm007_survival import FILES, BASE
OUT=pathlib.Path("swarm008-evidence"); TMP=pathlib.Path("swarm008-input")
FILES=dict(FILES,**{"snapshots.parquet":("41b6a221dca6ea01d68fac2129c3c5cd3966a27839f267e0f6aa4e980b6fc7d8",650_000_000),"postgard_snapshots.parquet":("34a63b8333a41b3cc84d05461febe725cf37842fa0e21d6ea00472dcdcfa1e72",110_000_000)})
REPORT={"source":BASE,"attribution":"Slink Dev (slink21taken), PumpFun Launch Corpus, 2026","sources":{},"results":{},"scientific_verdict":"INCONCLUSIVE","economic_verdict":"NO_GO_REAL_CAPITAL","limitations":["Historical discovery, retrospective collector data; receipt latency and complete source coverage unverified.","No orderbook, marketable fills, complete wallet flow, or executable liquidation; price stress is not actual PnL.","No model feature uses outcome labels, graduation status, future price columns or stale creator reputation.","All thresholds fixed in this file before execution; historical outcome totals already known, so not prospective confirmation."]}
def save():
    (OUT/"report.json").write_text(json.dumps(REPORT,indent=2,default=str,allow_nan=False))
def record(k,v):
    REPORT["results"][k]=v;save()
    print("RESULT",k,json.dumps(v,default=str,allow_nan=False),flush=True)
def dl(name,sha,cap):
    r={"expected_sha256":sha,"status":"SOURCE_BLOCKED"}
    try:
        n=0;h=hashlib.sha256()
        with urllib.request.urlopen(BASE+name,timeout=35) as f,(TMP/name).open("wb") as w:
            r["http"]=f.status
            while True:
                b=f.read(1048576)
                if not b:break
                n+=len(b)
                if n>cap:raise ValueError("size cap")
                h.update(b);w.write(b)
        r.update(bytes=n,sha256=h.hexdigest(),status="HASH_VERIFIED" if h.hexdigest()==sha else "HASH_MISMATCH")
    except Exception as e:r["error"]=str(e)[:240]
    REPORT["sources"][name]=r;save();print("SOURCE",name,json.dumps(r),flush=True)
    return r["status"]=="HASH_VERIFIED"
def rows(c,q):
    z=c.execute(q);return [dict(zip([x[0] for x in z.description],row)) for row in z.fetchall()]
def schema(c,t):
    return {r["column_name"]:r["column_type"] for r in rows(c,"DESCRIBE "+t)}
def timestamp_col(sc,names):
    return next((x for x in names if x in sc and sc[x].upper().startswith("TIMESTAMP")),None)
def stage(c,schemas):
    st=schemas["t"]; so=schemas["o"]
    record("quality_fixed",rows(c,"SELECT count(*) n,count(*) FILTER (WHERE top10_pct_suspect IS TRUE) suspect,count(*) FILTER (WHERE top10_pct_suspect IS NULL) n_unknown FROM t"))
    record("join_fixed",rows(c,"WITH g AS (SELECT DISTINCT mint FROM t WHERE graduated_at IS NOT NULL), p AS (SELECT DISTINCT mint FROM o) SELECT (SELECT count(*) FROM g JOIN p USING(mint)) n_matched,(SELECT count(*) FROM g ANTI JOIN p USING(mint)) n_unmatched_grad,(SELECT count(*) FROM p ANTI JOIN g USING(mint)) n_orphan"))
    ts=timestamp_col(st,["detected_at"])
    if ts is None or not st.get("graduated_at","").startswith("TIMESTAMP"):
        record("launch_time_gate",{"status":"SCHEMA_BLOCKED","columns":st});return
    # first_seen_at is collector receipt proxy; do not call it chain creation time.
    record("launch_time_gate",{"column":ts,"type":st[ts],"semantics":"exported recorded launch/first-seen time, not independently verified chain clock"})
    c.execute(f"""CREATE TABLE launch AS SELECT t.mint,epoch(t.{ts}) AS t0,epoch(t.graduated_at) AS grad,epoch(t.tracking_expires_at) AS expiry,
       o.outcome_label,CASE WHEN o.mint IS NULL AND t.graduated_at IS NOT NULL THEN NULL WHEN o.outcome_label='sustained' THEN 1 ELSE 0 END AS sustained
       FROM t LEFT JOIN o USING(mint) WHERE t.{ts} IS NOT NULL""")
    record("time_range",rows(c,"SELECT count(*) n,to_timestamp(min(t0)) first_ts,to_timestamp(max(t0)) last_ts,count(*) FILTER(WHERE grad<t0) negative_grad,count(*) FILTER(WHERE expiry>=t0+86400) administrative_24h_coverage FROM launch"))
    # Full historical comparison by outcome, only corrected concentration variables. These are descriptive because capture timing isn't proven.
    for col in ["dev_buy_pct_corrected","initial_top1_pct_corrected","initial_top10_pct_corrected","creator_past_tokens"]:
        if col in st:
            record("descriptive_"+col,rows(c,f"""SELECT CASE WHEN l.sustained=1 THEN 'sustained' WHEN l.grad IS NOT NULL AND l.sustained=0 THEN 'other_graduated' WHEN l.grad IS NULL THEN 'not_graduated_observed' ELSE 'unknown' END AS cohort,count(*) n,count(t.{col}) n_available,median(t.{col}) median_value FROM launch l JOIN t USING(mint) WHERE NOT coalesce(t.top10_pct_suspect,TRUE) GROUP BY 1"""))
    if "s" not in schemas:return
    ss=schemas["s"]
    snap_ts="bucket_start" if timestamp_col(ss,["bucket_start"]) and "bucket_seconds" in ss else None
    endexpr="(epoch(s.bucket_start)+s.bucket_seconds)"
    # Never interpret a bucket start as its end. Require absolute observation timestamp.
    if snap_ts is None or "curve_pct_depleted_eob" not in ss:
        record("early_features",{"status":"SCHEMA_BLOCKED","columns":ss});return
    c.execute(f"""CREATE TABLE early AS SELECT l.mint, l.t0,l.grad,l.expiry,l.sustained,
      count(*) FILTER(WHERE {endexpr}<=l.t0+60) AS n_snapshot60,
      max(s.curve_pct_depleted_eob) FILTER(WHERE {endexpr}<=l.t0+60 AND s.curve_pct_depleted_eob BETWEEN 0 AND 100) AS curve60,
      max(s.curve_pct_depleted_eob) FILTER(WHERE s.curve_pct_depleted_eob BETWEEN 0 AND 100) AS curve300
      FROM launch l JOIN s ON s.mint=l.mint AND epoch(s.bucket_start)>=l.t0 AND s.bucket_seconds BETWEEN 1 AND 60 AND {endexpr}<=l.t0+300
      WHERE (l.grad IS NULL OR l.grad>=l.t0+300)
      AND l.t0>=epoch(TIMESTAMPTZ '2026-06-11 00:00:00+00') AND l.t0<epoch(TIMESTAMPTZ '2026-07-11 00:00:00+00')
      AND (l.t0<epoch(TIMESTAMPTZ '2026-06-24 00:00:00+00') OR l.t0>=epoch(TIMESTAMPTZ '2026-07-05 00:00:00+00'))
      GROUP BY l.mint,l.t0,l.grad,l.expiry,l.sustained""")
    record("early_gate",rows(c,"SELECT count(*) observed,count(*) FILTER(WHERE curve60 IS NOT NULL AND curve300 IS NOT NULL) usable,count(*) FILTER(WHERE sustained=1) observed_sustained FROM early"))
    record("early_population",rows(c,"SELECT count(*) eligible_calendar,count(*) FILTER(WHERE grad<t0+300) graduated_before_decision,count(*) FILTER(WHERE grad IS NULL OR grad>=t0+300) eligible_at_5m FROM launch WHERE t0>=epoch(TIMESTAMPTZ '2026-06-11 00:00:00+00') AND t0<epoch(TIMESTAMPTZ '2026-07-11 00:00:00+00') AND (t0<epoch(TIMESTAMPTZ '2026-06-24 00:00:00+00') OR t0>=epoch(TIMESTAMPTZ '2026-07-05 00:00:00+00'))"))
    # Known regime breaks: train before June 24, independent chronological holdout July 5-10.
    # Presence/absence of observations not a model input. Missing or ambiguous cohorts abstain.
    a=c.execute("""SELECT t0,curve60,curve300,CASE WHEN grad>=t0+300 AND grad<t0+86400 THEN 1 WHEN expiry>=t0+86400 THEN 0 ELSE NULL END y_grad,
       CASE WHEN sustained IS NULL THEN NULL WHEN grad>=t0+300 AND grad<t0+86400 THEN sustained WHEN expiry>=t0+86400 THEN 0 ELSE NULL END y_sustained
       FROM early WHERE curve60 IS NOT NULL AND curve300 IS NOT NULL""").fetchnumpy()
    times=np.asarray(a["t0"]);X=np.column_stack([a["curve60"],a["curve300"]])
    import datetime as dt
    cutoff=dt.datetime(2026,6,24,tzinfo=dt.timezone.utc).timestamp()
    teststart=dt.datetime(2026,7,5,tzinfo=dt.timezone.utc).timestamp()
    for label in ["y_grad","y_sustained"]:
        col=a[label];valid=~np.ma.getmaskarray(col);y=np.asarray(col)
        tr=(times<cutoff)&valid;te=(times>=teststart)&valid
        if len(np.unique(y[tr]))<2 or len(np.unique(y[te]))<2:
            record(label,{"status":"INSUFFICIENT_LABELS","train_n":int(tr.sum()),"test_n":int(te.sum())});continue
        m=make_pipeline(StandardScaler(),LogisticRegression(max_iter=300,random_state=7))
        m.fit(X[tr],y[tr]);pr=m.predict_proba(X[tr])[:,1];pt=m.predict_proba(X[te])[:,1];yy=y[te]
        base=float(yy.mean());p0=float(y[tr].mean());th=float(np.quantile(pr,.99));sel=pt>=th
        hits=int(yy[sel].sum());n=int(sel.sum())
        record(label,{"status":"HISTORICAL_DISCOVERY","train_n":int(tr.sum()),"train_positive":int(y[tr].sum()),"test_n":int(te.sum()),"test_positive":int(yy.sum()),"base_rate":base,"average_precision":float(average_precision_score(yy,pt)),"roc_auc":float(roc_auc_score(yy,pt)),"brier":float(brier_score_loss(yy,pt)),"constant_train_rate_brier":float(np.mean((yy-p0)**2)),"train_top1pct_threshold":th,"selected":n,"true_positive":hits,"false_positive":n-hits,"precision":hits/n if n else None,"recall":hits/int(yy.sum()),"snapshot_time_column":snap_ts,"train_until_exclusive":"2026-06-24","test":"2026-07-05 to 2026-07-11 exclusive","feature_columns":["curve60","curve300"],"snapshot_basis":"bucket_start + bucket_seconds; no bucket ending after landmark; administrative tracking expiry used for negative labels, not independent proof of coverage"})
def postgrad(c,schemas):
    if "p" not in schemas:return
    need={"mint","pair_address","dex_id","incomplete_data","seconds_since_graduation","snapshot_time","price_usd","price_native","liquidity_usd"}
    if not need<=set(schemas["p"]):record("postgrad_proxy",{"status":"SCHEMA_BLOCKED"});return
    # Compare the original permissive marks with a strict same-pair, same-DEX reconstruction.
    for mode in ("permissive_audit","strict"):
        strict=mode=="strict"
        extra="AND p.incomplete_data IS FALSE AND regexp_full_match(p.pair_address,'[1-9A-HJ-NP-Za-km-z]{32,44}') AND p.dex_id IS NOT NULL AND p.price_native>0 AND isfinite(p.price_native) AND abs(epoch(p.snapshot_time)-epoch(t.graduated_at)-p.seconds_since_graduation)<=60" if strict else ""
        pair="p.pair_address,p.dex_id" if strict else "'ALL' AS pair_address,'ALL' AS dex_id"
        c.execute("DROP TABLE IF EXISTS ps")
        c.execute(f"""CREATE TABLE ps AS SELECT p.mint,{pair},p.snapshot_time,min(p.seconds_since_graduation) sec,min(p.price_usd) price,min(p.liquidity_usd) liq,
           min(p.price_native) native, count(DISTINCT p.pair_address) pair_count, min(p.pair_address) observed_pair, bool_or(p.incomplete_data) incomplete
           FROM p JOIN t USING(mint) WHERE t.graduated_at IS NOT NULL AND p.seconds_since_graduation>=0 AND p.price_usd>0 AND isfinite(p.price_usd)
           AND p.liquidity_usd>=0 AND isfinite(p.liquidity_usd) AND p.snapshot_time IS NOT NULL {extra}
           GROUP BY 1,2,3,4 HAVING count(DISTINCT p.price_usd)=1 AND count(DISTINCT p.liquidity_usd)=1 AND count(DISTINCT p.seconds_since_graduation)=1""")
        c.execute("DROP TABLE IF EXISTS landmarks")
        c.execute("""CREATE TABLE landmarks AS WITH early AS (SELECT mint,pair_address,dex_id,
          arg_min(price,snapshot_time) FILTER(WHERE sec<=60) p0,arg_max(price,snapshot_time) FILTER(WHERE sec BETWEEN 180 AND 300) p5,
          arg_max(liq,snapshot_time) FILTER(WHERE sec BETWEEN 180 AND 300) l5,max(snapshot_time) FILTER(WHERE sec BETWEEN 180 AND 300) decision_ts
          FROM ps WHERE sec<=300 GROUP BY 1,2,3),
          picked AS (SELECT * FROM early WHERE p0>0 AND p5>0 AND l5>=10000 QUALIFY row_number() OVER(PARTITION BY mint ORDER BY l5 DESC,pair_address,dex_id)=1),
          entry AS (SELECT p.mint,p.pair_address,p.dex_id,p.snapshot_time entry_ts,p.price entry_price,p.liq entry_liq,p.native entry_native,p.observed_pair entry_observed_pair,p.incomplete entry_incomplete,p.sec entry_sec,e.p0,e.p5,e.l5,e.decision_ts
          FROM ps p JOIN picked e USING(mint,pair_address,dex_id) WHERE p.sec BETWEEN 305 AND 420 AND p.snapshot_time>e.decision_ts
          QUALIFY row_number() OVER(PARTITION BY p.mint ORDER BY p.snapshot_time)=1) SELECT * FROM entry""")
        c.execute("DROP TABLE IF EXISTS settled")
        c.execute("""CREATE TABLE settled AS SELECT e.*,x.exit_price,x.exit_liq,x.exit_ts,x.exit_native,x.exit_observed_pair,x.exit_incomplete FROM landmarks e
          LEFT JOIN LATERAL (SELECT p.price exit_price,p.liq exit_liq,p.snapshot_time exit_ts,p.native exit_native,p.observed_pair exit_observed_pair,p.incomplete exit_incomplete FROM ps p
          WHERE p.mint=e.mint AND p.pair_address=e.pair_address AND p.dex_id=e.dex_id AND p.snapshot_time>=e.entry_ts+INTERVAL '24 hours'
          AND p.snapshot_time<=e.entry_ts+INTERVAL '24 hours 30 minutes' ORDER BY p.snapshot_time LIMIT 1) x ON TRUE""")
        record(mode+"_population",rows(c,"SELECT count(*) attempts,count(*) FILTER(WHERE entry_liq>=10000) entry_eligible,count(*) FILTER(WHERE entry_liq>=10000 AND exit_liq>=10000) marked_exit FROM settled"))
        record(mode+"_top_returns",rows(c,"""SELECT mint,entry_ts,entry_price,exit_price,entry_native,exit_native,entry_liq,exit_liq,entry_observed_pair,exit_observed_pair,entry_incomplete,exit_incomplete,p5/p0 AS signal_ratio,exit_price/entry_price AS price_ratio
          FROM settled WHERE entry_ts>=TIMESTAMPTZ '2026-07-05 00:00:00+00' AND entry_ts<TIMESTAMPTZ '2026-07-11 00:00:00+00' AND entry_liq>=10000 AND exit_liq>=10000
          ORDER BY price_ratio DESC LIMIT 10"""))
        for split,start,end in [("train","2026-06-11","2026-06-24"),("test","2026-07-05","2026-07-11")]:
            for policy,pred in [("unconditional","TRUE"),("momentum10","p5/p0>=1.1"),("reversal10","p5/p0<=0.9")]:
                for cost in [.025,.05,.10]:
                    q=f"""WITH a AS (SELECT *,CASE WHEN exit_price IS NOT NULL AND exit_liq>=10000 THEN exit_price/entry_price*(1-{cost})-1 ELSE NULL END ret FROM settled
                    WHERE entry_ts>=TIMESTAMPTZ '{start} 00:00:00+00' AND entry_ts<TIMESTAMPTZ '{end} 00:00:00+00' AND ({pred})),
                    b AS (SELECT *,coalesce(ret,-1) adverse FROM a WHERE entry_liq>=10000),
                    ranked AS (SELECT *,row_number() OVER(ORDER BY adverse DESC,mint) rk FROM b)
                    SELECT (SELECT count(*) FROM a) attempts,count(*) n_entry_marked,count(ret) n_exit_marked,count(*) FILTER(WHERE ret>0) positive_marked,
                    avg(ret)*100 mean_complete_pct,median(ret)*100 median_complete_pct,avg(adverse)*100 mean_adverse_pct,
                    avg(least(adverse,3))*100 adverse_cap300_pct,avg(least(adverse,1))*100 adverse_cap100_pct,
                    avg(adverse) FILTER(WHERE rk>1)*100 adverse_ex_top1_pct,avg(adverse) FILTER(WHERE rk>5)*100 adverse_ex_top5_pct,
                    max(adverse)*100 max_return_pct,count(*) FILTER(WHERE ret IS NULL) missing_exit,avg(adverse) FILTER(WHERE ret IS NOT NULL)*100 exit_only_pct
                    FROM ranked"""
                    record(mode+"_"+split+"_"+policy+"_"+str(cost),rows(c,q))
    REPORT["limitations"].append("Strict same-pair price marks still not executable; missing exits are stress assumptions. Outlier exclusions/caps are sensitivity, not alternative fitted strategies. No independent forward validation.")
def main():
    OUT.mkdir(exist_ok=False);TMP.mkdir(exist_ok=False);save()
    c=duckdb.connect();c.execute("SET TimeZone='UTC'");c.execute("SET threads=2");c.execute("SET memory_limit='3GB'");c.execute("SET preserve_insertion_order=false")
    schemas={}
    for name,v in [("tokens.parquet","t"),("postgard_outcomes.parquet","o"),("snapshots.parquet","s"),("postgard_snapshots.parquet","p")]:
        if dl(name,*FILES[name]):
            c.execute(f"CREATE VIEW {v} AS SELECT * FROM read_parquet('{TMP/name}')");schemas[v]=schema(c,v);record(v+"_schema",schemas[v])
    if "t" in schemas and "o" in schemas:
        for name,fn in [("early",stage),("postgrad",postgrad)]:
            try:fn(c,schemas)
            except Exception as e:record(name+"_error",{"status":"BLOCKED","error":str(e)[:500]})
    save();print("FINAL",json.dumps({k:v for k,v in REPORT.items() if k!="results"},default=str),flush=True)
if __name__=="__main__":main()
