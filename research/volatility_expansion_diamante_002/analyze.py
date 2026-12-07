"""Run frozen flow diagnostics and portfolio replays against the archived CONVEX engine."""
import argparse
import ast
import csv
import hashlib
import importlib.util
import io
import json
import math
import random
import statistics as st
from collections import defaultdict, deque
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZipFile

from fetch import DATE, PARENT_FILES, ROOT, SYMBOLS

MIN = 60_000
HOUR = 60 * MIN
DAY = 24 * HOUR
RISK = 0.0025
COSTS = {"BASE": 0.0002, "STRESS": 0.0005}
FEATURES = {
    "A01": ("flow5", "flow15", "flow30", "flow60", "intensity"),
    "A02": ("div30", "div60"),
    "A03": ("buy_absorption_proxy", "sell_absorption_proxy"),
    "A04": ("accel5", "accel15"),
}
FEATURES["A07"] = tuple(field for group in FEATURES.values() for field in group)


def stamp(y, m=1, d=1):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp() * 1000)


WINDOWS = ((stamp(2021), stamp(2023)), (stamp(2023) + 60 * DAY, stamp(2024)),
           (stamp(2024) + 60 * DAY, stamp(2026)))


def require(ok, description):
    if not ok:
        raise ValueError(description)


def import_control(path):
    sys_path = __import__("sys").path
    sys_path.insert(0, str(path.parent.resolve()))
    try:
        spec = importlib.util.spec_from_file_location("frozen_001", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys_path.pop(0)


def original(path, filename, expected_names, scope, observe=False):
    source = (path / filename).read_bytes().replace(b"\r\n", b"\n")
    require(hashlib.sha256(source).hexdigest() == PARENT_FILES[filename][1], filename)
    tree = ast.parse(source)
    names = set(expected_names)
    selected = [n for n in tree.body if getattr(n, "name", None) in names
                or (isinstance(n, ast.Assign)
                    and any(getattr(t, "id", None) in names for t in n.targets))]
    require(bool(selected), filename)
    if observe:
        segment = next(n for n in selected if getattr(n, "name", None) == "run")
        body = ast.get_source_segment(source.decode(), segment)
        replacements = {
            "positions[s]=dict(t=t,entry=price,raw=raw,qty=qty,fee=fee,funding=0.)":
                "positions[s]=dict(t=t,entry=price,raw=raw,qty=qty,fee=fee,funding=0.)\n"
                "            record_open(len(positions), capital-used-n*(1+F))",
            "mtm=marked(t,'close'); peak=max(peak,mtm); dd=min(dd,mtm/peak-1)":
                "mtm=marked(t,'close'); peak=max(peak,mtm); dd=min(dd,mtm/peak-1)\n"
                "        record_mtm(t, mtm)",
        }
        for before, after in replacements.items():
            require(body.count(before) == 1, "Pinned observer anchor")
            body = body.replace(before, after)
        selected[selected.index(segment)] = ast.parse(body).body[0]
    exec(compile(ast.Module(body=selected, type_ignores=[]), filename, "exec"), scope)
    return scope


def setup(archive_path, public, control):
    report, hourly, _ = control.load(archive_path)
    parent = original(public, "parent.py",
                      ("sma", "stdev", "rma", "rsi", "build_signals", "year_from_ms"),
                      {"math": math, "deque": deque, "datetime": datetime, "timezone": timezone})
    engine = original(public, "engine.py", ("F", "LOSS", "TARGET", "barrier", "run"),
                      {"SYMBOLS": SYMBOLS, "HOUR": HOUR, "ns": parent}, observe=True)
    data = {}
    with ZipFile(archive_path) as archive:
        for symbol in SYMBOLS:
            raw = json.loads(archive.read(symbol + "_normalized.json"))
            bars = raw["bars"]
            signal, _ = parent["build_signals"](bars, "PARENT")
            data[symbol] = {"by_t": {b["t"]: b for b in bars},
                            "signals": {b["t"]: True for b, flag in zip(bars, signal) if flag},
                            "funding": {int(t): row for t, row in raw["funding"].items()}}
    return report, hourly, data, engine


def verified(directory, relative, manifest):
    name = relative.rsplit("/", 1)[1]
    path = directory / name
    receipt = directory / (name + ".CHECKSUM")
    if not path.exists() or not receipt.exists():
        return None
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    require(receipt.read_text().split() == [digest, name], name)
    manifest[ROOT + relative] = digest
    return path


def rows(path):
    with ZipFile(path) as archive:
        name, = archive.namelist()
        with archive.open(name) as raw:
            yield from csv.reader(io.TextIOWrapper(raw, encoding="utf-8-sig"))


def load_minutes(public, candidates, manifest):
    keys = defaultdict(set)
    for symbol, t in candidates:
        keys[symbol].update(range(t - 65 * MIN, t - MIN, MIN))
    for symbol in SYMBOLS:
        keys[symbol].update(range(stamp(2024, 1, 15) + 11 * HOUR,
                                  stamp(2024, 1, 15) + 12 * HOUR, MIN))
    data = defaultdict(dict)

    def read(symbol, path):
        for row in rows(path):
            if not row[0].isdigit():
                continue
            t = int(row[0])
            if t not in keys[symbol]:
                continue
            o, c, q, b = map(float, (row[1], row[4], row[7], row[10]))
            require(int(row[6]) == t + MIN - 1 and t % MIN == 0 and o > 0 and c > 0
                    and q >= 0 and 0 <= b <= q + 1e-8, f"Invalid minute {symbol} {t}")
            value = (o, c, q, b)
            require(data[symbol].setdefault(t, value) == value, "Conflicting minute")

    for symbol in SYMBOLS:
        months = {datetime.fromtimestamp(t / 1000, timezone.utc).strftime("%Y-%m")
                  for t in keys[symbol]}
        for month in sorted(months):
            path = verified(public, f"monthly/klines/{symbol}/1m/{symbol}-1m-{month}.zip", manifest)
            if path:
                read(symbol, path)
        days = {datetime.fromtimestamp(t / 1000, timezone.utc).strftime("%Y-%m-%d")
                for t in keys[symbol] - data[symbol].keys()}
        for day in sorted(days):
            path = verified(public, f"daily/klines/{symbol}/1m/{symbol}-1m-{day}.zip", manifest)
            if path:
                read(symbol, path)
    return data


def feed_check(public, minutes, manifest):
    start = stamp(2024, 1, 15) + 11 * HOUR
    results = {}
    for symbol in SYMBOLS:
        path = verified(public, f"daily/aggTrades/{symbol}/{symbol}-aggTrades-{DATE}.zip", manifest)
        if not path or any(t not in minutes[symbol] for t in range(start, start + HOUR, MIN)):
            results[symbol] = {"status": "unavailable"}
            continue
        total = buy = count = 0
        for row in rows(path):
            if not row[0].isdigit():
                continue
            t = int(row[5])
            if t < start:
                continue
            if t >= start + HOUR:
                break
            maker = row[6].lower()
            require(maker in ("true", "false"), "Unknown aggressor side")
            quote = float(row[1]) * float(row[2])
            total += quote
            if maker == "false":
                buy += quote
            count += 1
        q, b = (sum(minutes[symbol][t][i] for t in range(start, start + HOUR, MIN))
                for i in (2, 3))
        errors = [abs(total - q) / q, abs(buy - b) / b]
        results[symbol] = {"status": "PASS" if max(errors) <= 1e-4 else "DISAGREEMENT",
                           "count": count, "total_agg": total, "buy_agg": buy,
                           "total_minute": q, "buy_minute": b, "relative_error": errors}
    return results


def micro(market, t, lag):
    bars = [market.get(i) for i in range(t - (lag + 60) * MIN, t - lag * MIN, MIN)]
    if not all(bars):
        return None

    def pressure(window):
        total = sum(bar[2] for bar in window)
        return (2 * sum(bar[3] for bar in window) - total) / total if total > 0 else 0.0

    def response(window):
        o = window[0][0]
        prices = [o] + [bar[1] for bar in window]
        returns = [math.log(b / a) for a, b in zip(prices, prices[1:])]
        variation = sum(map(abs, returns))
        return math.log(prices[-1] / o) / variation if variation else 0.0

    p5, p15, p30, p60 = [pressure(bars[-w:]) for w in (5, 15, 30, 60)]
    r15 = response(bars[-15:])
    return {"flow5": p5, "flow15": p15, "flow30": p30, "flow60": p60,
            "intensity": math.log1p(sum(b[2] for b in bars)),
            "div30": p30 - response(bars[-30:]), "div60": p60 - response(bars),
            "buy_absorption_proxy": max(p15, 0) * (1 - min(1, max(r15, 0))),
            "sell_absorption_proxy": max(-p15, 0) * (1 - min(1, max(-r15, 0))),
            "accel5": p5 - pressure(bars[-15:-5]), "accel15": p15 - pressure(bars[:-15])}


def features(candidates, hourly, minute, control, lag):
    result = {}
    for key in candidates:
        symbol, t = key
        base = control.feature_row(hourly, {"symbol": symbol, "entry_t": t,
                                            "reason": "", "net": 0, "planned_risk": 1})
        flow = micro(minute[symbol], t, lag)
        if base and flow is not None:
            result[key] = dict(base, **flow)
    return result


def replay(engine, data, bounds, slip, allowed=None):
    daily = {}
    concurrent = []
    free = []

    def record_open(n, cash):
        concurrent.append(n)
        free.append(cash)

    engine.update(START=bounds[0], END=bounds[1] - HOUR,
                  record_open=record_open, record_mtm=lambda t, mtm: daily.update({t // DAY: mtm}))
    corpus = {s: dict(d, signals={t: flag for t, flag in d["signals"].items()
                                 if allowed is None or (s, t + HOUR) in allowed})
              for s, d in data.items()}
    result = engine["run"](corpus, slip, RISK)
    require(abs(sum(tr["net"] for tr in result["trades"]) - result["net"]) < 1e-8,
            "Portfolio PnL does not conserve")
    require(all(x >= -1e-8 for x in free), "Negative free capital at admission")
    return result, daily, {"max_positions": max(concurrent, default=0),
                           "min_free_at_admission": min(free, default=500.0)}


def rank(rows, scores, k):
    return sorted(rows, key=lambda key: (-scores[key], key[1], key[0]))[:k]


def economic_summary(result, monitor, selected_signals, feature):
    trades = result["trades"]
    ordered = sorted(x["net"] for x in trades)
    winners = sorted((x for x in ordered if x > 0), reverse=True)
    losses = ordered[:math.ceil(len(ordered) * 0.05)]
    out = {k: v for k, v in result.items() if k != "trades"}
    out.update(monitor, selected_raw_signals=selected_signals,
               net_without_top3=result["net"] - sum(winners[:3]),
               top3_share_positive=sum(winners[:3]) / sum(winners) if winners else None,
               expected_shortfall_5=st.mean(losses) if losses else None,
               funding=sum(row["funding"] for row in trades),
               fees=sum(row["fees"] for row in trades),
               slippage_paid=sum(row["slippage"] for row in trades))
    regimes = defaultdict(lambda: {"n": 0, "net": 0.0})
    for row in trades:
        f = feature.get((row["symbol"], row["entry_t"]))
        regime = ("up" if f["return24"] >= 0 else "down") if f else "missing"
        bucket = regimes[row["symbol"] + ":" + regime]
        bucket["n"] += 1
        bucket["net"] += row["net"]
    out["symbol_regime"] = dict(regimes)
    return out


def portfolio_deltas(a, b):
    prior_a = prior_b = 500.0
    paired = {}
    for day in sorted(a):
        paired[day] = (a[day] - prior_a) - (b[day] - prior_b)
        prior_a, prior_b = a[day], b[day]
    return paired


def bootstrap(rows, a, b, paired, control):
    anchor = stamp(2024) // DAY
    size = 1 + (stamp(2026) // DAY - 1 - anchor) // 90
    blocks = [[] for _ in range(size)]
    pnl = [0.] * size
    for key, trade in rows.items():
        blocks[(key[1] // DAY - anchor) // 90].append((a[key], b[key], trade["reason"] == "TARGET"))
    for day, delta in paired.items():
        pnl[(day - anchor) // 90] += delta
    aps = []
    pnls = []
    generator = random.Random(431)
    for _ in range(2000):
        indices = generator.choices(range(size), k=size)
        draw = [item for index in indices for item in blocks[index]]
        if draw:
            x, y, labels = zip(*draw)
            ap = control.average_precision(x, labels)
            if ap is not None:
                aps.append(ap - control.average_precision(y, labels))
        pnls.append(sum(pnl[index] for index in indices))

    def limits(values):
        values.sort()
        alpha = .05 / 32
        return [values[int(alpha * (len(values) - 1))],
                values[math.ceil((1-alpha) * (len(values) - 1))]]

    return {"delta_ap": limits(aps), "delta_replay_net_usdt": limits(pnls),
            "draws": [len(aps), len(pnls)], "block_trade_counts": list(map(len, blocks))}


def scored(ledger, bound, feature):
    return {(r["symbol"], r["entry_t"]): r for r in ledger
            if bound[0] <= r["entry_t"] <= r["exit_t"] < bound[1]
            and r["reason"] != "FORCED_END" and (r["symbol"], r["entry_t"]) in feature}


def attribution(evaluation, scores, control):
    labels = [r["reason"] == "TARGET" for r in evaluation.values()]
    best = rank(evaluation, scores, len(evaluation) // 2)
    selected = [evaluation[k]["net"] / evaluation[k]["planned_risk"] for k in best]
    targets = sum(evaluation[k]["reason"] == "TARGET" for k in best)
    return {"ap": control.average_precision([scores[k] for k in evaluation], labels),
            "top_k": len(best), "hits": targets, "net_r": sum(selected),
            "net_without_top3_r": sum(selected) - sum(sorted(
                (r for r in selected if r > 0), reverse=True)[:3])}


def main():
    parser = argparse.ArgumentParser()
    for name in ("archive", "public", "control", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    control = import_control(args.control)
    report, hourly, data, engine = setup(args.archive, args.public, control)
    candidates = sorted((s, t + HOUR) for s in SYMBOLS for t in data[s]["signals"]
                        if WINDOWS[0][0] <= t + HOUR < WINDOWS[-1][1])
    manifest = {}
    minute = load_minutes(args.public, candidates, manifest)
    micro_parity = feed_check(args.public, minute, manifest)
    print("AggTrades reconciliation:", micro_parity, flush=True)
    primary = features(candidates, hourly, minute, control, 1)
    lagged = features(candidates, hourly, minute, control, 5)
    start, end = WINDOWS[-1]
    result = {"firstbasket_archive": control.ARCHIVE_SHA, "aggTrade_parity": micro_parity,
              "candidate_count": len(candidates), "features_1m": len(primary),
              "features_5m": len(lagged), "evaluation_raw_opportunities": sum(
                  start < t < end for _, t in candidates),
              "availability_margin_seconds": 60, "arms": {}, "source_blocked": ["A05", "A06"]}
    policy_ledgers = {}
    for cost, slip in COSTS.items():
        reference = report["results"]["0.0025_" + cost]
        reproduced, _, _ = replay(engine, data, (WINDOWS[0][0], end), slip)
        require(reproduced == reference, f"Original ledger parity: {cost}")
        train, validation, evaluate = [scored(reference["trades"], window, primary)
                                       for window in WINDOWS]
        delayed_train = scored(reference["trades"], WINDOWS[0], lagged)
        delayed_evaluate = scored(reference["trades"], WINDOWS[-1], lagged)
        result_arm = {"original_exact_parity": True, "original_trades": len(reference["trades"]),
                      "original_net": reference["net"], "train": len(train),
                      "validation": len(validation), "evaluation": len(evaluate),
                      "targets": sum(r["reason"] == "TARGET" for r in evaluate.values()),
                      "models": {}}
        result["arms"][cost] = result_arm
        v03 = control.BASE + ("pressure", "pressure_return")
        fields = {"baseline": control.BASE, "V03": v03}
        fields.update({key: v03 + value for key, value in FEATURES.items()})
        fields.update({f"A07_without_{key}": v03 + tuple(
            feature for feature in FEATURES["A07"] if feature not in value)
            for key, value in FEATURES.items() if key != "A07"})
        fields["A07_lag5"] = v03 + FEATURES["A07"]
        unfiltered, _, monitor = replay(engine, data, (start, end), slip)
        result_arm["unfiltered"] = economic_summary(unfiltered, monitor,
                                                     result["evaluation_raw_opportunities"], primary)
        all_scores = {}
        dailies = {}

        for name, model_fields in fields.items():
            matrix = lagged if name == "A07_lag5" else primary
            records = delayed_train if name == "A07_lag5" else train
            training = [dict(matrix[k], target=int(row["reason"] == "TARGET"))
                        for k, row in records.items()]
            model, _ = control.fit(training, model_fields)
            scores = {k: model(v) for k, v in matrix.items()}
            all_scores[name] = scores
            eval_rows = delayed_evaluate if name == "A07_lag5" else evaluate
            valid_rows = {k: r for k, r in validation.items() if k in matrix}
            output = {"validation": attribution(valid_rows, scores, control),
                      "evaluation": attribution(eval_rows, scores, control)}
            result_arm["models"][name] = output
            if name.startswith("A07_without"):
                continue
            train_keys = [k for k in scores if WINDOWS[0][0] <= k[1] < WINDOWS[0][1]]
            test_keys = [k for k in scores if start < k[1] < end]
            threshold = st.median(scores[k] for k in train_keys)
            allowed = {k for k in test_keys if scores[k] >= threshold}
            actual, daily, monitor = replay(engine, data, (start, end), slip, allowed)
            dailies[name] = daily
            eq = set(rank(test_keys, scores, len(test_keys) // 2))
            match, _, eq_monitor = replay(engine, data, (start, end), slip, eq)
            output.update(policy=economic_summary(actual, monitor, len(allowed), matrix),
                          equal_candidate_diagnostic=economic_summary(match, eq_monitor, len(eq), matrix),
                          score_threshold=threshold, coverage=len(test_keys))
            if name == "A07":
                policy_ledgers[cost] = actual["trades"]
            if cost == "BASE" and name in FEATURES:
                output["family_adjusted_ci"] = bootstrap(
                    evaluate, scores, all_scores["V03"], portfolio_deltas(daily, dailies["V03"]), control)
            print(cost, name, output["evaluation"]["ap"], output["policy"]["net"], flush=True)

        for name, values in result_arm["models"].items():
            if name == "A07_lag5":
                match = attribution(delayed_evaluate, all_scores["V03"], control)
                values["same_rows_V03"] = match
            if name not in FEATURES:
                continue
            values["by_symbol_regime"] = {}
            for symbol in SYMBOLS:
                for up in (True, False):
                    group = {k: v for k, v in evaluate.items() if k[0] == symbol
                             and (primary[k]["return24"] >= 0) == up}
                    if group:
                        values["by_symbol_regime"][symbol + (":up" if up else ":down")] = {
                            "n": len(group), "model": attribution(group, all_scores[name], control),
                            "V03": attribution(group, all_scores["V03"], control)}
    answers = {"A05": "INCONCLUSIVO", "A06": "INCONCLUSIVO"}
    for name in FEATURES:
        b, s = [result["arms"][cost]["models"][name] for cost in COSTS]
        base, stress = b["policy"], s["policy"]
        enough = (b["coverage"] / result["evaluation_raw_opportunities"] >= 0.95
                  and result["arms"]["BASE"]["evaluation"] >= 100
                  and result["arms"]["BASE"]["targets"] >= 20)
        stress_match = result["arms"]["STRESS"]["models"]["V03"]["equal_candidate_diagnostic"]["net"]
        fail = stress["net"] <= 0 or (
            base["net_without_top3"] <= 0 and stress["net_without_top3"] <= 0
            and s["equal_candidate_diagnostic"]["net"] < stress_match)
        answers[name] = "NO-GO" if enough and fail else "INCONCLUSIVO"
    answers["A08"] = answers["A07"]
    result.update(verdicts=answers, global_verdict=answers["A08"],
                  independent_holdout_read=False)
    for filename, obj in (("results.json", result), ("manifest.json", manifest),
                          ("A07_ledgers.json", policy_ledgers)):
        (args.output / filename).write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n",
                                             encoding="utf-8")


if __name__ == "__main__":
    main()
