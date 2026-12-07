"""Bounded public historical descriptive audit; no trading or payment.
Source: Slink Dev (slink21taken), PumpFun Launch Corpus (2026).
Card states CC BY 4.0, metadata says MIT; attribute and avoid redistributing raw data.
Known issues: https://huggingface.co/datasets/Slinky21/Pumpfun_Memecoin_Corpus/blob/main/KNOWN_ISSUES.md
"""
import pathlib, urllib.request, hashlib, json, time
import duckdb
OUT=pathlib.Path("swarm007-evidence"); TMP=pathlib.Path("swarm007-input")
BASE="https://huggingface.co/datasets/Slinky21/Pumpfun_Memecoin_Corpus/resolve/main/"
FILES={"tokens.parquet":("c005d86d424013e5c78701161b025f3d8c3d472afb61466e0ad6fd5afe9e8ea6",250_000_000),
"postgard_outcomes.parquet":("00a9980cb97630e9ea89574742f0e134d448e5566c5d7bda461f59bb02de022b",2_000_000)}
def download(name,expected,cap):
    r={"url":BASE+name,"expected_sha256":expected,"requested":time.time(),"status":"SOURCE_BLOCKED"}
    try:
        h=hashlib.sha256();n=0
        with urllib.request.urlopen(r["url"],timeout=30) as f,(TMP/name).open("wb") as out:
            r["http"]=f.status
            while True:
                b=f.read(1024*1024)
                if not b:break
                n+=len(b)
                if n>cap:raise ValueError("size cap")
                h.update(b);out.write(b)
        r.update(bytes=n,sha256=h.hexdigest(),status="HASH_VERIFIED" if h.hexdigest()==expected else "HASH_MISMATCH")
    except Exception as e:r["error"]=type(e).__name__+":"+str(e)[:250]
    r["received"]=time.time()
    print("SOURCE",json.dumps(r),flush=True);return r
def query(c,q):
    cur=c.execute(q);return [dict(zip([x[0] for x in cur.description],row)) for row in cur.fetchall()]
def main():
    OUT.mkdir(exist_ok=False);TMP.mkdir(exist_ok=False)
    r={"attribution":"Slink Dev (slink21taken), PumpFun Launch Corpus, 2026","source":BASE,"source_status":{},"results":{},"economic_verdict":"NOT_TESTED","notes":["Graduation is not survival or PnL. No outcome missingness imputed. No outcome-conditioned launch features.","Known July 3 collection outage; no completeness assertion. Creator tiers descriptive, not causal or point-in-time verified.","No trade tables acquired, capital raised and executable returns cannot be computed."] }
    def save():(OUT/"report.json").write_text(json.dumps(r,indent=2,default=str))
    for name,(sha,cap) in FILES.items():
        r["source_status"][name]=download(name,sha,cap);save()
    c=duckdb.connect();c.execute("SET threads=2");c.execute("SET memory_limit='2GB'")
    tables={}
    for n,view in [("tokens.parquet","t"),("postgard_outcomes.parquet","o")]:
        if r["source_status"][n]["status"]!="HASH_VERIFIED":continue
        c.execute(f"CREATE VIEW {view} AS SELECT * FROM read_parquet('swarm007-input/{n}')")
        tables[view]={x["column_name"] for x in query(c,f"DESCRIBE {view}")}
        r["results"][view+"_schema"]=sorted(tables[view])
        r["results"][view+"_counts"]=query(c,f"SELECT count(*) AS rows, count(DISTINCT mint) AS distinct_mints, count(*) FILTER (WHERE mint IS NULL) AS null_mints FROM {view}")
        save()
    def metric(name,required,sql):
        if any(not set(cols)<=tables.get(t,set()) for t,cols in required.items()):
            r["results"][name]={"status":"SCHEMA_BLOCKED"};save();return
        try:r["results"][name]=query(c,sql)
        except Exception as e:r["results"][name]={"status":"QUERY_BLOCKED","error":str(e)[:300]}
        print("RESULT",name,json.dumps(r["results"][name],default=str),flush=True);save()
    metric("graduation",{"t":["mint","graduated_at"]},"SELECT count(*) n, count(*) FILTER (WHERE graduated_at IS NOT NULL) n_graduated FROM t")
    metric("concentration_quality",{"t":["top10_pct_suspect"]},"SELECT count(*) n, count(*) FILTER (WHERE top10_pct_suspect IS TRUE) suspect, count(*) FILTER (WHERE top10_pct_suspect IS NULL) unknown FROM t")
    metric("creator_tiers_descriptive",{"t":["creator_past_tokens","graduated_at"]},"SELECT CASE WHEN creator_past_tokens IS NULL THEN 'unknown' WHEN creator_past_tokens=0 THEN '0' WHEN creator_past_tokens<=10 THEN '1-10' WHEN creator_past_tokens<=100 THEN '11-100' ELSE '101+' END tier,count(*) n,count(*) FILTER (WHERE graduated_at IS NOT NULL) n_graduated FROM t GROUP BY 1 ORDER BY 1")
    metric("postgrad_labels",{"o":["outcome_label","rug_detected","still_liquid_at_24h","price_change_24h_pct"]},"SELECT outcome_label,count(*) n,count(*) FILTER (WHERE rug_detected IS TRUE) rug_flagged,count(*) FILTER (WHERE rug_detected IS NULL) rug_unknown,count(*) FILTER (WHERE still_liquid_at_24h IS TRUE) liquid24,count(*) FILTER (WHERE still_liquid_at_24h IS FALSE) illiquid24,count(*) FILTER (WHERE still_liquid_at_24h IS NULL) unknown24,count(price_change_24h_pct) price24_n,median(price_change_24h_pct) median_price24_proxy_pct FROM o GROUP BY 1 ORDER BY 2 DESC")
    metric("join_coverage",{"t":["mint","graduated_at"],"o":["mint"]},"WITH g AS (SELECT DISTINCT mint FROM t WHERE graduated_at IS NOT NULL), p AS (SELECT DISTINCT mint FROM o) SELECT (SELECT count(*) FROM g) graduated_unique,(SELECT count(*) FROM p) outcomes_unique,(SELECT count(*) FROM g INNER JOIN p USING(mint)) matched,(SELECT count(*) FROM g ANTI JOIN p USING(mint)) unmatched_graduates,(SELECT count(*) FROM p ANTI JOIN g USING(mint)) outcomes_without_grad")
    metric("postgrad_matched_liquidity",{"t":["mint","graduated_at"],"o":["mint","still_liquid_at_24h","outcome_label"]},"WITH g AS (SELECT DISTINCT mint FROM t WHERE graduated_at IS NOT NULL), p AS (SELECT mint,count(*) n,any_value(still_liquid_at_24h) liquid,any_value(outcome_label) outcome FROM o GROUP BY mint) SELECT count(*) graduates,count(*) FILTER (WHERE p.n=1 AND liquid IS TRUE) liquid24,count(*) FILTER (WHERE p.n=1 AND liquid IS FALSE) illiquid24,count(*) FILTER (WHERE p.n=1 AND outcome='dead') dead_label,count(*) FILTER (WHERE p.n IS NULL OR p.n<>1 OR liquid IS NULL) unknown_or_ambiguous24 FROM g LEFT JOIN p USING(mint)")
    # Only temporal duration if exported timestamps have a supported type and exact launch semantics can be inspected.
    r["notes"].append("Duration and launch-time holdout deferred until actual timestamp schema and collector cutoff audited. 24h price proxies never actual returns.")
    save()
    print("FINAL",json.dumps({k:v for k,v in r["results"].items() if not k.endswith("_schema")},default=str),flush=True)
if __name__=="__main__":main()
