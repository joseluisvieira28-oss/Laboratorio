#!/usr/bin/env python3
"""Non-reconstructive integrity and trade-print summary for CryptoHFTData Bybit hour.

Raw compressed files remain private. Parquet is read only after decompressing Zstd.
No orderbook replay or trade PnL is claimed without a validated initial snapshot.
"""
import argparse,collections,hashlib,json
from pathlib import Path
import pyarrow.parquet as pq
import numpy as np
EXPECTED={
 'trades_zst':'86cd55b743e2ef3f94526aa8d4cc16bec65b425ecfa6e59fdf9fb18e57a7f857',
 'orderbook_zst':'6bfed45835daafb9f40e1e4ca9c0ee7c3608b7c34e2425ed354bf57572c931a7'
}
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1<<20),b''):h.update(b)
 return h.hexdigest()
def ms_iso(x):
 import datetime
 return datetime.datetime.fromtimestamp(x/1000,datetime.timezone.utc).isoformat()
def reg(xs):return sum(xs[i]<xs[i-1] for i in range(1,len(xs)))
def main():
 ap=argparse.ArgumentParser()
 for n in ['trades-zst','orderbook-zst','trades-parquet','orderbook-parquet','output']:ap.add_argument('--'+n,required=True,type=Path)
 a=ap.parse_args()
 raw_hash={'trades_zst':sha(a.trades_zst),'orderbook_zst':sha(a.orderbook_zst)}
 if raw_hash!=EXPECTED:raise SystemExit('Compressed source file hash mismatch: '+json.dumps(raw_hash))
 t=pq.read_table(a.trades_parquet).to_pylist();ob=pq.read_table(a.orderbook_parquet).to_pylist()
 prices=[float(x['price']) for x in t];qty=[float(x['quantity']) for x in t]
 min_price=min(prices);mins=[x for x in t if float(x['price'])==min_price]
 under95=[x for x in t if float(x['price'])<=.95];under99=[x for x in t if float(x['price'])<=.99]
 trades_ordered=all(t[i]['trade_time']<=t[i+1]['trade_time'] for i in range(len(t)-1))
 ids=[x['trade_id'] for x in t]
 # Preserve published Parquet row/message order; do not sort by event_time.
 keys=[];seen=set()
 for x in ob:
  k=(x['received_time'],x['event_time'],x['transaction_time'],x['final_update_id'],x['last_update_id'])
  if k not in seen:seen.add(k);keys.append(k)
 uid=[x[3] for x in keys if x[3] is not None];seq=[x[4] for x in keys if x[4] is not None]
 rec=[x['received_time'] for x in ob];evt=[x['event_time'] for x in ob]
 minrow=mins[0];minute=minrow['trade_time']//60000;minute_rows=[x for x in t if x['trade_time']//60000==minute]
 latency=[x['received_time']/1e6-x['trade_time'] for x in t]
 def qtile(xs,p):return float(np.quantile(xs,p)) if xs else None
 out={
  'source':'CryptoHFTData public REST API','exchange':'bybit_spot','symbol':'USDEUSDT','utc_hour':'2025-10-10T21:00:00Z/22:00:00Z',
  'private_file_hashes_sha256':{
   'trades_compressed_zstd':raw_hash['trades_zst'],'trades_decompressed_parquet':sha(a.trades_parquet),
   'orderbook_compressed_zstd':raw_hash['orderbook_zst'],'orderbook_decompressed_parquet':sha(a.orderbook_parquet)},
  'trade_summary':{
   'rows':len(t),'first_trade_utc':ms_iso(min(x['trade_time'] for x in t)),'last_trade_utc':ms_iso(max(x['trade_time'] for x in t)),
   'unique_trade_ids':len(set(ids)),'duplicate_trade_id_rows':len(ids)-len(set(ids)),'trade_id_decreases_in_published_order':reg(ids),'trade_time_regressions_in_published_order':reg([x['trade_time'] for x in t]),
   'base_volume_usde':sum(qty),'quote_notional_usdt':sum(prices[i]*qty[i] for i in range(len(t))),
   'minimum_print':{'price_usdt':min_price,'time_utc':ms_iso(minrow['trade_time']),'rows_at_min':len(mins),'quantity_per_print_range_usde':[min(float(x['quantity']) for x in mins),max(float(x['quantity']) for x in mins)],'total_usde_at_min':sum(float(x['quantity']) for x in mins),'side':'seller_aggressor' if minrow['is_buyer_maker'] else 'buyer_aggressor'},
   'prints_le_0_95':len(under95),'volume_le_0_95_usde':sum(float(x['quantity']) for x in under95),'notional_le_0_95_usdt':sum(float(x['quantity'])*float(x['price']) for x in under95),
   'prints_le_0_99':len(under99),'volume_le_0_99_usde':sum(float(x['quantity']) for x in under99),
   'minimum_print_minute_utc':ms_iso(minute*60000),'minute_low':min(float(x['price']) for x in minute_rows),'minute_high':max(float(x['price']) for x in minute_rows),'minute_volume_usde':sum(float(x['quantity']) for x in minute_rows),
   'receive_minus_trade_latency_ms_p50':qtile(latency,.5),'p95':qtile(latency,.95),'p99':qtile(latency,.99)
  },
  'orderbook_integrity':{
   'rows':len(ob),'event_type_counts':dict(collections.Counter(x['event_type'] for x in ob)),'side_counts':dict(collections.Counter(x['side'] for x in ob)),
   'first_event_utc':ms_iso(min(x['event_time'] for x in ob)),'last_event_utc':ms_iso(max(x['event_time'] for x in ob)),
   'received_time_regressions_in_parquet_order':reg(rec),'event_time_regressions_in_parquet_order':reg(evt),
   'distinct_message_keys':len(keys),'final_update_id_decreases_in_parquet_message_order':reg(uid),'last_update_id_decreases_in_parquet_message_order':reg(seq),
   'snapshot_rows':sum(x['event_type']=='snapshot' for x in ob),'reset_rows':sum(x['event_type']=='reset' for x in ob),
   'replay_status':'UNSEEDED_AND_NOT_VALIDATED',
   'why':['This hour contains only update rows and no snapshot/reset, so complete bid/ask books cannot be reconstructed from this file alone.','The previous hour files (20 UTC) were not published (HTTP 404); no prior orderbook state exists to seed replay.','CryptoHFTData lists a Bybit/bybit_spot historical REST depth snapshot/update-ID mismatch and marks removal of affected snapshots Under review.','Published message order contains timestamp regressions and many final_update_id decreases; do not infer continuity from event_time sorting.']
  },
  'coverage_probe_utc_20_to_23':{
   'available_files':['bybit_spot/2025-10-10/21/USDEUSDT_trades.parquet','bybit_spot/2025-10-10/21/USDEUSDT_orderbook.parquet'],
   'http_404_files':['bybit_spot/2025-10-10/20/USDEUSDT_trades.parquet','bybit_spot/2025-10-10/20/USDEUSDT_orderbook.parquet','bybit_spot/2025-10-10/22/USDEUSDT_trades.parquet','bybit_spot/2025-10-10/22/USDEUSDT_orderbook.parquet','binance_spot/2025-10-10/20/USDEUSDT_trades.parquet','binance_spot/2025-10-10/20/USDEUSDT_orderbook.parquet','binance_spot/2025-10-10/21/USDEUSDT_trades.parquet','binance_spot/2025-10-10/21/USDEUSDT_orderbook.parquet','binance_spot/2025-10-10/22/USDEUSDT_trades.parquet','binance_spot/2025-10-10/22/USDEUSDT_orderbook.parquet']
  },
  'economic_gate':{'synchronized_cross_venue_books':False,'depth_consumption_simulation_valid':False,'net_pnl_computed':False,'decision':'NO EXECUTABLE ARBITRAGE PROVEN'},
  'non_reconstructive':True,'raw_data_is_private':True
 }
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__':main()
