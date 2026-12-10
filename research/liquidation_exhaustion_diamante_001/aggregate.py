import collections
import datetime as dt
import json
from pathlib import Path
import sys

import numpy as np

SIZES = (100, 500, 1000)
BASELINES = ("cash", "long", "dip", "momentum", "reversion", "close_short")
STRATEGIES = ("primary", *BASELINES)
SPLITS = ("discovery", "validation", "holdout")
OUT = Path("aggregate")


def bootstrap(values):
    if len(values) < 2:
        return {}
    array = np.asarray(values)
    rng = np.random.default_rng(20261210)
    samples = array[rng.integers(0, len(array), size=(10_000, len(array)))].mean(axis=1)
    return {"ci95_bps": [float(i) for i in np.percentile(samples, [2.5, 97.5])],
            "family_lower_bps": float(np.percentile(samples, 2.5 / (1 + len(BASELINES)))),
            "one_sided_p": float((1 + np.sum(samples <= 0)) / (1 + len(samples)))}


def distribution(values):
    if not values:
        return {"n": 0}
    array = np.array(values)
    pos = array[array > 0]
    neg = array[array < 0]
    curve = np.concatenate(([1.0], (1 + array / 10000).cumprod()))
    drawdown = curve / np.maximum.accumulate(curve) - 1
    top = sorted(np.flatnonzero(array > 0), key=lambda i: array[i], reverse=True)[:5]
    left = np.delete(array, top)
    return {"n": len(array), "wins": int((array > 0).sum()), "win_rate": float((array > 0).mean()),
            "expectation_bps": float(array.mean()), "profit_factor": float(pos.sum() / -neg.sum()) if len(neg) else None,
            "drawdown_pct": float(drawdown.min() * 100), "worst_bps": float(array.min()),
            "p05_bps": float(np.quantile(array, .05)), "top5_positive_pnl_share": float(array[top].sum() / pos.sum()) if len(pos) else None,
            "without_top5_bps": float(left.mean()) if len(left) else None, **bootstrap(values)}


def common_rows(rows, case, size, floor):
    grouped = collections.defaultdict(list)
    for event in rows:
        replay = event.get("executable", {})
        obj = replay.get("cases", {}).get(case, {})
        execs = obj.get("execution", {})
        if not all(execs.get(side, {}).get(str(size)) for side in ("-1", "1")):
            continue
        flags = replay["flags"]
        gain = {}
        details = {}
        for strat, side in flags.items():
            if side:
                details[strat] = execs[str(side)][str(size)]
                gain[strat] = details[strat]["net"][str(floor)]
            else:
                gain[strat] = 0.0
        grouped[event["cluster"]].append((event, flags, gain, details))
    return grouped


def cell(rows, case, size, floor):
    groups = common_rows(rows, case, size, floor)
    policies = {s: [] for s in STRATEGIES}
    conditional = []
    months = collections.defaultdict(list)
    pairs = {s: [] for s in BASELINES}
    executed_assets = 0
    capital_use = []
    for group in groups.values():
        for strat in STRATEGIES:
            policies[strat].append(float(np.mean([row[2][strat] for row in group])))
        active = [row for row in group if row[1]["primary"]]
        if not active:
            continue
        executed_assets += len(active)
        pnl = float(np.mean([row[2]["primary"] for row in active]))
        conditional.append(pnl)
        month = dt.datetime.fromtimestamp(active[0][0]["time"] / 1000, dt.timezone.utc).strftime("%Y-%m")
        months[month].append(pnl)
        for baseline in BASELINES:
            # Same triggered episodes for the economic choice of entry.
            pairs[baseline].append(float(np.mean([row[2]["primary"] - row[2][baseline] for row in active])))
        for _, _, _, details in active:
            capital_use.extend(details["primary"]["participation"])
    paired_policies = {key: distribution([primary - comparator for primary, comparator
                                          in zip(policies["primary"], policies[key])]) for key in BASELINES}
    stats = distribution(conditional)
    if conditional:
        stats["expectation_usdt"] = stats["expectation_bps"] * size / 10_000
    return {"measurable_clusters": len(groups), "measurable_events": sum(map(len, groups.values())),
            "traded_asset_events": executed_assets,
            "signal_trades": stats, "policies_including_cash": {k: distribution(v) for k, v in policies.items()},
            "paired_policy_common_cohort": paired_policies,
            "paired_on_primary_events": {k: distribution(v) for k, v in pairs.items()},
            "by_month": {k: {"n": len(v), "mean_bps": float(np.mean(v))} for k, v in months.items()},
            "max_depth_participation": max(capital_use, default=None)}


def main():
    folder = Path(sys.argv[1])
    files = sorted(folder.rglob("events_*.json"))
    rows = sorted([e for f in files for e in json.loads(f.read_text())], key=lambda e: (e["time"], e["coin"]))
    if len(set(x["id"] for x in rows)) != len(rows):
        raise ValueError("Duplicate asset-event after merge")
    exclusion_files = list(folder.rglob("excluded_*.json"))
    excluded = json.loads(exclusion_files[0].read_text()) if exclusion_files else {}
    unique_dates = sorted({path.stem for path in files})
    errors = collections.Counter(e["error"] for e in rows if "error" in e)
    coverage = {}
    full = {}
    for split in SPLITS:
        pool = [e for e in rows if e["split"] == split]
        valid = [e for e in pool if "executable" in e]
        coverage[split] = {"asset_events": len(pool), "valid_features": len(valid),
                           "clusters": len({e["cluster"] for e in pool}),
                           **{key: sum(e["features"][key] for e in valid)
                              for key in ("exhaustion", "cvd_valid", "open_long", "close_short")},
                           "exhaustion_then_cvd": sum(e["features"]["exhaustion"] and e["features"]["cvd_valid"] for e in valid),
                           "exhaustion_cvd_openlong": sum(e["features"]["exhaustion"] and e["features"]["cvd_valid"] and e["features"]["open_long"] for e in valid),
                           "fully_qualified_primary": sum(e["executable"]["flags"]["primary"] for e in valid),
                           "overlap_open_long_close_short": sum(e["features"]["open_long"] and e["features"]["close_short"] for e in valid),
                           "primary_execution_blocks": dict(collections.Counter(
                              e["executable"]["cases"].get("60/15", {}).get("blocked", "fx_missing" if "fx_usdt_per_usdc" not in e["executable"] else "price_received")
                              for e in valid))}
        full[split] = {f"{delay}/{horizon}/{size}/{floor}": cell(valid, f"{delay}/{horizon}", size, floor)
                       for delay, horizon in [(60, h) for h in (1, 5, 15, 30, 60, 120, 240)] + [(120, 15)]
                       for size in SIZES for floor in (19, 30, 50)}
    independent = sum(full[k]["60/15/1000/19"]["measurable_clusters"] for k in SPLITS)
    holdout = {size: full["holdout"][f"60/15/{size}/19"] for size in SIZES}
    complete = len(rows) + sum(excluded.values()) == 1094
    adequate = complete and independent >= 500 and all(x["signal_trades"]["n"] >= 30 for x in holdout.values())
    verdict = "INCONCLUSIVO"
    if adequate:
        robust = all(v["signal_trades"].get("family_lower_bps", -1) > 0
                     and (v["signal_trades"]["without_top5_bps"] or 0) > 0
                     and len(v["by_month"]) >= 3
                     and all(x.get("family_lower_bps", -1) > 0 for x in v["paired_policy_common_cohort"].values())
                     and (full["holdout"][f"60/15/{size}/30"]["signal_trades"].get("expectation_bps") or 0) > 0
                     for size, v in holdout.items())
        defeated = all(v["signal_trades"]["ci95_bps"][1] <= 0 or
                       any(x.get("ci95_bps", [-1, 1])[1] <= 0 for key, x in v["paired_policy_common_cohort"].items() if key != "cash")
                       for v in holdout.values())
        if robust:
            verdict = "GO ECONÓMICO"
        elif defeated:
            verdict = "NO-GO ECONÓMICO"
    report = {"verdict": verdict, "all_manifest_events_accounted": complete, "dates": len(unique_dates),
              "asset_events": len(rows), "excluded": excluded, "errors": errors, "coverage": coverage,
              "independent_measurable_clusters_1000": independent, "adequate": adequate, "all_cells": full}
    OUT.mkdir(exist_ok=True)
    (OUT / "economic_results.json").write_text(json.dumps(report, indent=2))
    concise = {key: report[key] for key in report if key != "all_cells"}
    concise["primary_1000_15min_19pb"] = {k: full[k]["60/15/1000/19"] for k in SPLITS}
    concise["holdout_sizes"] = {str(k): v["signal_trades"] for k, v in holdout.items()}
    (OUT / "summary.json").write_text(json.dumps(concise, indent=2))
    print(json.dumps(concise, indent=2), flush=True)


if __name__ == "__main__":
    main()
