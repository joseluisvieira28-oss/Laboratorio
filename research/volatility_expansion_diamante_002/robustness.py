"""Verify timestamps and stress the same frozen BASE admissions without re-fitting."""
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import analyze as a
from fetch import DATE, PARENT_FILES


def main(archive, public, control_path, output):
    control = a.import_control(control_path)
    report, hourly, data, engine = a.setup(archive, public, control)
    candidates = sorted((s, t + a.HOUR) for s in a.SYMBOLS for t in data[s]["signals"]
                        if a.WINDOWS[0][0] <= t + a.HOUR < a.WINDOWS[-1][1])
    manifest = {}
    minutes = a.load_minutes(public, candidates, manifest)
    feature = a.features(candidates, hourly, minutes, control, 1)
    ledger = report["results"]["0.0025_BASE"]["trades"]
    start, end = a.WINDOWS[-1]
    train = a.scored(ledger, a.WINDOWS[0], feature)
    training = [dict(feature[k], target=int(row["reason"] == "TARGET"))
                for k, row in train.items()]
    train_keys = [k for k in feature if a.WINDOWS[0][0] <= k[1] < a.WINDOWS[0][1]]
    evaluation = [k for k in feature if start < k[1] < end]
    sample = evaluation[0]
    symbol, t = sample
    observed = dict(minutes[symbol])
    expected = a.micro(observed, t, 1)
    observed[t - a.MIN] = (100.0, 10000.0, 5000.0, 5000.0)
    observed[t] = (100.0, 10000.0, 5000.0, 5000.0)
    a.require(a.micro(observed, t, 1) == expected, "Future bar leakage")
    observed.pop(t - 2 * a.MIN)
    a.require(a.micro(observed, t, 1) is None, "Coverage gap accepted")

    v03 = control.BASE + ("pressure", "pressure_return")
    fields = {"baseline": control.BASE, "V03": v03}
    fields.update({name: v03 + a.FEATURES[name] for name in a.FEATURES})
    stress = {}
    for name, fields_for_model in fields.items():
        model, _ = control.fit(training, fields_for_model)
        threshold = a.st.median(model(feature[k]) for k in train_keys)
        chosen = {k for k in evaluation if model(feature[k]) >= threshold}
        run, _, monitor = a.replay(engine, data, (start, end), a.COSTS["STRESS"], chosen)
        center = {field: a.st.mean(row[field] for row in training) for field in fields_for_model}
        intercept = model(center)
        coefficients = {
            field: model(dict(center, **{field: center[field] +
                         (a.st.pstdev(row[field] for row in training) or 1)})) - intercept
            for field in fields_for_model
        }
        stress[name] = a.economic_summary(run, monitor, len(chosen), feature)
        stress[name]["base_standardized_coefficients"] = coefficients

    receipts = {}
    for symbol in a.SYMBOLS:
        for kind in ("metrics", "liquidationSnapshot", "bookDepth", "bookTicker"):
            relative = f"daily/{kind}/{symbol}/{symbol}-{kind}-{DATE}.zip"
            market = a.verified(public, relative, manifest)
            receipts[a.ROOT + relative] = {"sha256": manifest[a.ROOT + relative],
                                           "header": next(a.rows(market))} if market else None
    to_iso = lambda t: datetime.fromtimestamp(t / 1000, timezone.utc).isoformat()
    missing = []
    for symbol, t in candidates:
        if (symbol, t) in feature:
            continue
        gaps = [to_iso(i) for i in range(t-61*a.MIN, t-a.MIN, a.MIN)
                if i not in minutes[symbol]]
        missing.append({"symbol": symbol, "entry": to_iso(t), "missing_minutes": gaps})
    evidence = {
        "same_BASE_policy_under_STRESS": stress,
        "minute_timestamp_negative_controls": {"ignore_ineligible_candles": True,
                                               "missing_required_minute_blocks": True},
        "missing_candidate_features": missing,
        "free_alternative_day1_candidate_ceiling": sum(to_iso(k[1])[8:10] == "01" for k in evaluation),
        "evaluation_candidates": len(evaluation),
        "source_schemas": receipts,
        "original_source_sha256": {filename: values[1] for filename, values in PARENT_FILES.items()},
        "sha256_artifacts": {name: hashlib.sha256((output / name).read_bytes()).hexdigest()
                             for name in ("results.json", "manifest.json", "A07_ledgers.json")},
    }
    (output / "robustness.json").write_text(json.dumps(evidence, indent=2, allow_nan=False) + "\n",
                                           encoding="utf-8")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
