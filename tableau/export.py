"""Aggregate an independently audited holdout. No fitting or applicant output."""

import argparse
import csv
import math
import sqlite3
from collections import defaultdict
from itertools import groupby
from pathlib import Path

HEAD = {
    "credit_portfolio": "applicants defaults pd_sum",
    "risk_segments": "band applicants defaults pd_sum",
    "model_performance": "model applicants defaults pd_sum cutoff precision recall roc_auc average_precision brier",
    "score_distribution": "lower_pd applicants",
    "calibration_data": "lower_pd applicants defaults pd_sum",
    "lending_scenarios": "threshold band applicants approved review approved_pd_sum ead lgd exposure ecl",
    "feature_importance": "model feature mean_abs_shap",
    "monitoring_summary": "model applicants defaults pd_sum calibration_gap brier",
}


def require(ok, message="Validation failed"):
    if not ok:
        raise ValueError(message)


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames or []
        require(len(set(fields)) == len(fields), "Duplicate columns")
        rows = list(reader)
        require(
            rows and all(None not in r and all(r.values()) for r in rows),
            "Empty or incomplete input",
        )
        return fields, rows


def metrics(pairs, cutoff):
    n = len(pairs)
    d = sum(y for p, y in pairs)
    require(0 < d < n, "Both outcomes required")
    tp = predicted = hits = seen = 0
    auc = ap = 0.0
    for p, group in groupby(sorted(pairs, reverse=True), lambda row: row[0]):
        block = list(group)
        pos = sum(y for _, y in block)
        neg = len(block) - pos
        auc += neg * (hits + pos / 2)
        seen += len(block)
        hits += pos
        ap += pos * hits / seen
        if p >= cutoff:
            tp += pos
            predicted += len(block)
    return (
        tp / predicted if predicted else None,
        tp / d,
        auc / (d * (n - d)),
        ap / d,
        math.fsum((p - y) ** 2 for p, y in pairs) / n,
    )


def totals(pairs):
    return len(pairs), sum(y for p, y in pairs), math.fsum(p for p, y in pairs)


def build(path, ead=None, lgd=None, importance=None):
    require(
        (ead is None and lgd is None)
        or (
            ead is not None
            and lgd is not None
            and math.isfinite(ead)
            and ead > 0
            and 0 <= lgd <= 1
        ),
        "Provide valid EAD and LGD together",
    )
    fields, rows = read(path)
    models = fields[2:]
    require(
        fields[:2] == ["case_key", "default"]
        and models
        and models == [f"model_{i + 1}" for i in range(len(models))],
        "Unexpected schema",
    )
    require(
        len({r["case_key"].strip() for r in rows}) == len(rows)
        and all(r["case_key"].strip() and r["default"] in ("0", "1") for r in rows),
        "Invalid case or outcome",
    )
    out = {key: [] for key in HEAD}
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE evaluation(p REAL, y INTEGER)")
    sql = Path(__file__).with_name("verify.sql").read_text()
    for model in models:
        pairs = sorted((float(r[model]), int(r["default"])) for r in rows)
        require(all(0 <= p <= 1 for p, y in pairs), "Invalid PD")
        n, d, s = totals(pairs)
        bins = defaultdict(list)
        bands = defaultdict(list)
        for p, y in pairs:
            # Same boundaries for charts and policy, including PD = 1.
            lower = max(i / 10 for i in range(6) if i / 10 <= p)
            bins[lower].append((p, y))
            bands["A" if p < 0.1 else "B" if p < 0.3 else "C"].append((p, y))
        primary = model == models[0]
        for bucket in bins.values() if primary else [pairs]:
            size, events, _ = totals(bucket)
            require(
                min(events, size - events) >= 10, "Small outcome cell. Withhold release"
            )
        perf = metrics(pairs, 0.5)
        out["model_performance"].append((model, n, d, s, 0.5, *perf))
        out["monitoring_summary"].append((model, n, d, s, (s - d) / n, perf[-1]))
        db.execute("DELETE FROM evaluation")
        db.executemany("INSERT INTO evaluation VALUES (?,?)", pairs)
        for t in [0.1, 0.2, 0.3, 0.4, 0.5] if primary else [0.5]:
            approved = [(p, y) for p, y in pairs if p < t]
            a, _, mass = totals(approved)
            pr, rc, auc, ap, bs = metrics(pairs, t)
            actual = (
                n,
                d,
                s / n,
                bs,
                a,
                pr,
                rc,
                auc,
                ap,
                mass * ead * lgd if ead is not None else None,
            )
            expected = db.execute(sql, dict(t=t, ead=ead, lgd=lgd)).fetchone()
            for x, z in zip(actual, expected):
                require(
                    x is z
                    or (
                        x is not None
                        and z is not None
                        and math.isfinite(x)
                        and math.isclose(x, z, abs_tol=1e-10)
                    ),
                    "SQL mismatch",
                )
            if primary:
                scenario = []
                for band, group in sorted(bands.items()):
                    count, _, subtotal = totals([(p, y) for p, y in group if p < t])
                    exposure = count * ead if ead is not None else None
                    loss = subtotal * ead * lgd if ead is not None else None
                    require(exposure is None or math.isfinite(exposure))
                    scenario.append(
                        (
                            t,
                            band,
                            len(group),
                            count,
                            len(group) - count,
                            subtotal,
                            ead,
                            lgd,
                            exposure,
                            loss,
                        )
                    )
                require(
                    sum(r[3] for r in scenario) == a
                    and sum(r[4] for r in scenario) == n - a
                    and math.isclose(sum(r[5] for r in scenario), mass)
                )
                out["lending_scenarios"].extend(scenario)
        if primary:
            out["credit_portfolio"].append((n, d, s))
            for band, group in sorted(bands.items()):
                out["risk_segments"].append((band, *totals(group)))
            for lower, group in sorted(bins.items()):
                out["calibration_data"].append((lower, *totals(group)))
                out["score_distribution"].append((lower, len(group)))
            for key in ("calibration_data", "risk_segments"):
                require(
                    all(
                        math.isclose(sum(col), value)
                        for col, value in zip(list(zip(*out[key]))[1:], (n, d, s))
                    )
                )
    db.close()
    if importance:
        import re

        columns, data = read(importance)
        require(columns == HEAD["feature_importance"].split())
        seen = set()
        for row in data:
            m, f, v = row.values()
            value = float(v)
            require(
                m in models
                and re.fullmatch("feature_[1-9][0-9]*", f)
                and math.isfinite(value)
                and value >= 0
                and (m, f) not in seen
            )
            seen.add((m, f))
            out["feature_importance"].append((m, f, value))
        out["feature_importance"].sort()
    return out


def write(folder, tables):
    folder.mkdir(parents=True, exist_ok=False)
    for key, header in HEAD.items():
        with (folder / (key + ".csv")).open("w", encoding="utf8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(header.split())
            writer.writerows(tables[key])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("destination", type=Path)
    parser.add_argument("--holdout", type=Path)
    parser.add_argument("--importance", type=Path)
    parser.add_argument("--ead", type=float)
    parser.add_argument("--lgd", type=float)
    parser.add_argument("--audited", action="store_true")
    args = parser.parse_args()
    if args.holdout:
        require(args.audited, "Complete the documented holdout audit first")
        tables = build(args.holdout, args.ead, args.lgd, args.importance)
    else:
        require(args.importance is args.ead is args.lgd is None)
        tables = {key: [] for key in HEAD}
    write(args.destination, tables)
