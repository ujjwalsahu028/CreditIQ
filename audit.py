"""Independent frozen-release audit. No model fitting. Run from repository root."""

import os

os.environ["OMP_NUM_THREADS"] = "2"
import hashlib
import io
import zipfile
from pathlib import Path
from package_runtime import trusted, MODEL_HASH, TEST_HASH
import joblib
import numpy as np
import pandas as pd
import shap
from scipy.special import expit
from scipy.stats import rankdata
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.frozen import FrozenEstimator
from risk import simulate, explain

ROOT = Path("tableau/exports")


def close(a, b):
    np.testing.assert_allclose(a, b, rtol=1e-10, atol=1e-10, equal_nan=True)


def read(key):
    return pd.read_csv(ROOT / (key + ".csv"))


def raw_data():
    z = Path("data/uci.zip")
    assert (
        hashlib.sha256(z.read_bytes()).hexdigest()
        == "56c885f84457f6680f8438f02bfcdac9579323d8a94465ee5f26e32baa727602"
    )
    with zipfile.ZipFile(z) as f:
        r = pd.read_excel(io.BytesIO(f.read(f.namelist()[0])), header=1)
    assert r.shape == (30000, 25) and r.ID.is_unique and not r.isna().any().any()
    y = r["default payment next month"]
    assert y.value_counts().to_dict() == {0: 23364, 1: 6636}
    status = r.loc[:, "PAY_0":"PAY_6"]
    payments = r.loc[:, "PAY_AMT1":"PAY_AMT6"]
    x = pd.DataFrame(
        dict(
            limit_bal=r.LIMIT_BAL,
            status=r.PAY_0,
            late_months=(status > 0).sum(axis=1),
            worst=status.max(axis=1),
            utilization=r.BILL_AMT1 / r.LIMIT_BAL,
            mean_utilization_6m=r.loc[:, "BILL_AMT1":"BILL_AMT6"].sum(axis=1)
            / 6
            / r.LIMIT_BAL,
            payment_ratio=payments.sum(axis=1) / 6 / r.LIMIT_BAL,
            active_payments=(payments > 0).sum(axis=1),
        )
    )
    assert x.duplicated().sum() == 823
    groups = pd.util.hash_pandas_object(x, index=False)
    fold = np.full(len(x), -1)
    for i, (_, ix) in enumerate(
        StratifiedGroupKFold(10, shuffle=True, random_state=42).split(x, y, groups)
    ):
        assert (fold[ix] == -1).all()
        fold[ix] = i
    assert (fold >= 0).all() and x.assign(fold=fold).groupby(
        list(x)
    ).fold.nunique().max() == 1
    print(
        "partitions",
        [
            (int(m.sum()), int(y[m].sum()))
            for m in [fold < 6, fold == 6, fold == 7, fold >= 8]
        ],
        flush=True,
    )
    return x, y, fold


def diagnostics(y, p):
    d = y.sum()
    n = len(y) - d
    auc = (rankdata(p)[y == 1].sum() - d * (d + 1) / 2) / (n * d)
    counts = (
        pd.DataFrame({"y": y, "p": p})
        .groupby("p", sort=True)
        .y.agg(["size", "sum"])
        .iloc[::-1]
    )
    hit = counts["sum"].cumsum()
    flagged = counts["size"].cumsum()
    ap = (counts["sum"] * hit / flagged).sum() / d
    ks = (hit / d - (flagged - hit) / n).max()
    tp = y[p >= 0.5].sum()
    fp = (p >= 0.5).sum() - tp
    return dict(
        roc_auc=auc,
        average_precision=ap,
        brier=np.mean((y - p) ** 2),
        precision=tp / (tp + fp) if tp + fp else np.nan,
        recall=tp / d,
        f1=2 * tp / (d + tp + fp),
        ks=ks,
        tn=n - fp,
        fp=fp,
        fn=d - tp,
        tp=tp,
    )


def run():
    if not __debug__:
        raise RuntimeError("Run without -O")
    x, y, fold = raw_data()
    test = fold >= 8
    xt = x[test].reset_index(drop=True)
    yt = y[test].to_numpy()
    b = joblib.load(trusted("models/credit.joblib", MODEL_HASH))
    saved = pd.read_pickle(trusted("data/test.pkl", TEST_HASH))
    pd.testing.assert_frame_equal(xt, saved[list(x)])
    close(yt, saved.outcome)
    validation = {}
    perf = read("model_performance").set_index("model")
    monitor = read("monitoring_summary").set_index("model")
    assert len(perf) == len(monitor) == len(b["models"]) == 5
    for name, m in b["models"].items():
        assert m.method == "sigmoid" and len(m.calibrated_classifiers_) == 1
        cc = m.calibrated_classifiers_[0]
        assert isinstance(cc.estimator, FrozenEstimator) and list(m.classes_) == [0, 1]
        base = cc.estimator.estimator
        cal = cc.calibrators[0]

        def score(z, model=base):
            return (
                model.decision_function(z)
                if hasattr(model, "decision_function")
                else model.predict_proba(z)[:, 1]
            )

        z = score(x[fold == 6])
        labels = y[fold == 6].to_numpy()
        # Platt-smoothed targets. Check both likelihood score equations without refitting.
        d = labels.sum()
        smooth = np.where(labels == 1, (d + 1) / (d + 2), 1 / (len(labels) - d + 2))
        residual = expit(-cal.a_ * z - cal.b_) - smooth
        gradient = max(abs(residual.mean()), abs((z * residual).mean()))
        print(name, "sigmoid", cal.a_, cal.b_, "gradient", gradient, flush=True)
        assert gradient < 1e-5
        validation[name] = np.mean(
            (m.predict_proba(x[fold == 7])[:, 1] - y[fold == 7]) ** 2
        )
        close(validation[name], b["validation"].loc[name, "brier"])
        p = m.predict_proba(xt)[:, 1]
        close(p, saved[name])
        close(p, expit(-cal.a_ * score(xt) - cal.b_))
        result = diagnostics(yt, p)
        for key, value in result.items():
            close(value, b["performance"].loc[name, key])
            if key in perf:
                close(value, perf.loc[name, key])
        for df in [perf, monitor]:
            close(
                df.loc[name, ["applicants", "defaults", "pd_sum", "brier"]],
                [len(p), yt.sum(), p.sum(), result["brier"]],
            )
        close(monitor.loc[name, "calibration_gap"], p.mean() - yt.mean())
        close(perf.loc[name, "cutoff"], 0.5)
    assert min(validation, key=validation.get) == b["winner"] == "Boosting"
    p = saved.Boosting.to_numpy()
    base = b["models"]["Boosting"].calibrated_classifiers_[0].estimator.estimator
    explainer = shap.TreeExplainer(base)
    values = explainer.shap_values(xt)
    close(values.sum(axis=1) + explainer.expected_value, base.decision_function(xt))
    imp = read("feature_importance")
    assert len(imp) == 8 and set(imp.model) == {"Boosting"}
    close(
        imp.set_index("feature").loc[list(x), "mean_abs_shap"],
        np.abs(values).mean(axis=0),
    )
    for i in [0, 1234, len(p) - 1]:
        prob, local = explain(b, xt.iloc[[i]])
        close(prob, p[i])
        close(list(local.values()), values[i])
    portfolio = read("credit_portfolio")
    close(portfolio.values, [[len(p), yt.sum(), p.sum()]])
    bands = np.select([p < 0.1, p < 0.3], ["A", "B"], default="C")
    bins = np.minimum(np.floor(10 * p), 5) / 10
    for file, key, arr in [
        ("risk_segments", "band", bands),
        ("calibration_data", "lower_pd", bins),
        ("score_distribution", "lower_pd", bins),
    ]:
        table = read(file)
        assert table[key].is_unique and set(table[key]) == set(arr)
        for row in table.itertuples():
            mask = arr == getattr(row, key)
            assert row.applicants == mask.sum()
            if hasattr(row, "defaults"):
                close([row.defaults, row.pd_sum], [yt[mask].sum(), p[mask].sum()])
    scenarios = read("lending_scenarios")
    assert (
        len(scenarios) == 15 and not scenarios.duplicated(["threshold", "band"]).any()
    )
    for row in scenarios.itertuples():
        group = bands == row.band
        approved = group & (p < row.threshold)
        close(
            list(row)[3:],
            [
                group.sum(),
                approved.sum(),
                group.sum() - approved.sum(),
                p[approved].sum(),
                10000,
                0.45,
                10000 * approved.sum(),
                4500 * p[approved].sum(),
            ],
        )
    for low in [0.1, 0.2, 0.3, 0.4]:
        for high in [0.4, 0.5]:
            if low >= high:
                continue
            for cap in [0, 500, 1000, 1500, 6024]:
                counts, labels = simulate(p, low, high, cap)
                queue = np.flatnonzero((p >= low) & (p < high))
                selected = sorted(queue, key=p.__getitem__)[:cap]
                expected = np.where(p < low, "Approve", "Decline")
                expected[selected] = "Review"
                assert np.array_equal(expected, labels)
                close(
                    [
                        counts[k]
                        for k in [
                            "approved",
                            "review",
                            "overflow",
                            "declined",
                            "exposure",
                            "ecl",
                            "review_if_funded_ecl",
                        ]
                    ],
                    [
                        (p < low).sum(),
                        len(selected),
                        len(queue) - len(selected),
                        (p >= high).sum() + len(queue) - len(selected),
                        10000 * (p < low).sum(),
                        4500 * p[p < low].sum(),
                        4050 * p[selected].sum(),
                    ],
                )
    print(simulate(p)[0], flush=True)
    print("PASS", validation, flush=True)


if __name__ == "__main__":
    run()
