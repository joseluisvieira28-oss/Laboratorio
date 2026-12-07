"""Anonymous source-only probe. No trading APIs, no credentials, no market outcome calculation."""
import hashlib, json, urllib.request, urllib.error, datetime, pathlib
MAX=32*1024*1024
def probe(url, kind):
    result={"url":url,"kind":kind,"started_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),"bytes":0}
    try:
        with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"TickTransitionResearch/0.1"}),timeout=25) as response:
            result["http"]=response.status
            sha=hashlib.sha256()
            first=b""
            while True:
                chunk=response.read(65536)
                if not chunk: break
                if not first: first=chunk[:8]
                result["bytes"]+=len(chunk)
                if result["bytes"]>MAX:
                    result["status"]="SIZE_LIMIT"; return result
                sha.update(chunk)
            result["sha256"]=sha.hexdigest()
            result["magic_hex"]=first.hex()
            result["status"]="BYTES_MAGIC_PASS" if (kind=="zip" and first.startswith(b"PK\x03\x04")) or (kind=="zstd" and first.startswith(bytes.fromhex("28b52ffd"))) else "UNEXPECTED_BYTES"
    except urllib.error.HTTPError as e:
        result.update(http=e.code,status="HTTP_ERROR")
    except Exception as e:
        result.update(status="TRANSPORT_ERROR",error=str(e))
    return result

def main():
    results=[]
    for symbol in ("CGPTUSDT","CVCUSDT","DOLOUSDT"):
        results.append(probe(f"https://data.binance.vision/data/spot/daily/aggTrades/{symbol}/{symbol}-aggTrades-2025-12-18.zip","zip"))
        for hour in ("03","04","05","06"):
            for kind in ("orderbook","trades"):
                results.append(probe(f"https://api.cryptohftdata.com/download?file=binance_spot/2025-12-18/{hour}/{symbol}_{kind}.parquet.zst","zstd"))
    out={"classification":"SOURCE_BYTES_ONLY_NOT_ECONOMIC","results":results}
    pathlib.Path("tick_source_receipts.json").write_text(json.dumps(out,indent=2))
    print(json.dumps(out,indent=2))
if __name__=="__main__": main()
