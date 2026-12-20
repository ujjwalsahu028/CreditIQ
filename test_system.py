import os

os.environ["OMP_NUM_THREADS"] = "2"
import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from api import app
import runtime
import policy_simulator
import joblib
from package_runtime import trusted, MODEL_HASH, TEST_HASH


from portfolio import load, reconcile, FEATURES
from risk import split, simulate, evaluate
from tableau.export import HEAD


def artifact():
    return joblib.load(trusted("models/credit.joblib", MODEL_HASH))


EXAMPLE = dict(
    limit_bal=120000,
    status=0,
    worst=1,
    late_months=1,
    utilization=0.4,
    mean_utilization_6m=0.35,
    payment_ratio=0.05,
    active_payments=5,
)


@pytest.fixture(scope="module")
def test_data():
    if not Path("data/test.pkl").exists():
        pytest.skip("Local audit files absent")
    return pd.read_pickle(trusted("data/test.pkl", TEST_HASH))


def test_source_and_leakage(test_data, tmp_path, monkeypatch):
    f, audit = load()
    assert audit["rows"] == 30000 and audit["events"] == 6636
    assert audit["missing"] == audit["duplicate_ids"] == 0
    assert not set(FEATURES) & {"outcome", "ID", "AGE", "SEX", "MARRIAGE", "EDUCATION"}
    part = split(f)
    assert f.assign(part=part).groupby(FEATURES).part.nunique().max() == 1
    (tmp_path / "data").mkdir()
    (tmp_path / "analysis.sql").write_bytes(Path("analysis.sql").read_bytes())
    monkeypatch.chdir(tmp_path)
    assert len(reconcile(f)) == 12
    monkeypatch.undo()
    pd.testing.assert_frame_equal(
        f.loc[part == "test", FEATURES + ["outcome"]].reset_index(drop=True),
        test_data[FEATURES + ["outcome"]],
    )
    b = artifact()
    scaler = b["models"]["Logistic"].calibrated_classifiers_[0].estimator.estimator[0]
    np.testing.assert_allclose(scaler.mean_, f.loc[part == "train", FEATURES].mean())
    assert b["winner"] == b["validation"].brier.idxmin()


def test_models(test_data):
    b = artifact()
    assert len(b["models"]) == 5
    for name, m in b["models"].items():
        p = m.predict_proba(test_data[FEATURES])[:, 1]
        assert ((p >= 0) & (p <= 1)).all()
        np.testing.assert_allclose(test_data[name], p)
        metrics = evaluate(test_data.outcome, p)
        np.testing.assert_allclose(
            list(metrics.values()), b["performance"].loc[name], equal_nan=True
        )
        assert sum(metrics[k] for k in ["tp", "tn", "fp", "fn"]) == len(p)


def test_policy():
    stats, labels = simulate([0.1, 0.2, 0.4, 0.5], capacity=1)
    assert list(labels) == ["Approve", "Review", "Decline", "Decline"]
    assert (
        stats["overflow"] == 1
        and stats["ecl"] == 450
        and stats["review_if_funded_ecl"] == 810
    )
    with pytest.raises(ValueError):
        simulate([0.5], 0.5, 0.4)


def test_api():
    client = TestClient(app)
    assert client.get("/health").status_code == 200
    res = client.post("/predict", json=EXAMPLE)
    assert res.status_code == 200 and 0 <= res.json()["pd"] <= 1
    assert set(res.json()["contributions"]) == set(FEATURES)
    for bad in [
        dict(status=10),
        dict(limit_bal=0),
        dict(outcome=1),
        dict(late_months=0),
    ]:
        assert client.post("/predict", json=EXAMPLE | bad).status_code == 422


def test_public_tables(test_data):
    tables = {k: pd.read_csv(Path("tableau/exports") / (k + ".csv")) for k in HEAD}
    b = artifact()
    p = test_data[b["winner"]]
    for k, d in tables.items():
        assert list(d) == HEAD[k].split() and len(d)
        assert not d.duplicated().any()
        if k in (
            "credit_portfolio",
            "risk_segments",
            "calibration_data",
            "score_distribution",
        ):
            assert d.applicants.sum() == len(p)
            if "defaults" in d:
                assert d.defaults.sum() == test_data.outcome.sum()
                assert np.isclose(d.pd_sum.sum(), p.sum())
    for k in ["risk_segments", "calibration_data"]:
        d = tables[k]
        assert (d.defaults >= 10).all() and (d.applicants - d.defaults >= 10).all()
    for k in ["model_performance", "monitoring_summary"]:
        d = tables[k].set_index("model")
        assert set(d.index) == set(b["models"]) and (d.applicants == len(p)).all()
        np.testing.assert_allclose(d.brier, b["performance"].loc[d.index].brier)
    with sqlite3.connect(":memory:") as db:
        test_data[["outcome", b["winner"]]].rename(columns={b["winner"]: "p"}).to_sql(
            "holdout", db, index=False
        )
        for t, d in tables["lending_scenarios"].groupby("threshold"):
            a, loss = db.execute(
                "select sum(p<?), sum(case when p<? then p*4500 else 0 end) from holdout",
                (t, t),
            ).fetchone()
            assert d.approved.sum() == a and d.review.sum() == len(p) - a
            assert np.isclose(d.ecl.sum(), loss)
            assert simulate(p, approve=t, decline=0.9)[0]["approved"] == a


def test_dashboard():
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file("app.py", default_timeout=120).run()
    assert not at.exception
    assert len(at.radio[0].options) == 12
    for page in at.radio[0].options:
        at.radio[0].set_value(page).run()
        assert not at.exception, page
        if page in ("Utilization", "Repayment"):
            at.selectbox[0].set_value(at.selectbox[0].options[-1]).run()
            assert at.dataframe[0].value.clients.sum() == 30000
        if page == "Risk bands":
            at.multiselect[0].set_value(["B"]).run()
            assert at.dataframe[0].value.applicants.sum() == 3110
            at.multiselect[0].set_value([]).run()
            assert at.info and at.dataframe[0].value.empty
        if page == "Profile lab":
            at.button[0].click().run()
            response = TestClient(app).post("/predict", json=EXAMPLE).json()
            assert at.metric[0].value == f"{response['pd']:.2%}"
            at.number_input[1].set_value(3)
            at.button[0].click().run()
            assert at.error
        if page == "Policy simulator":
            assert [m.value for m in at.metric] == ["3877", "1000", "1147", "2,038,273"]
            at.number_input[0].set_value(0)
            at.slider[0].set_value(10).run()
            assert [m.value for m in at.metric][:3] == ["1558", "0", "4466"]
            at.slider[2].set_value(0).run()
            assert at.metric[3].value == "0"
        assert not at.exception


def test_behavior(test_data):
    from publish_data import behavior

    data = pd.read_csv("tableau/exports/behavior_segments.csv")
    assert data.shape == (9, 5)
    assert not data.duplicated(["util_group", "delay_group"]).any()
    assert data.applicants.sum() == len(test_data)
    for row in data.itertuples():
        mask = (
            np.searchsorted([0.3, 0.7], test_data.utilization)
            == int(row.util_group[:2]) - 1
        ) & (np.minimum(test_data.late_months, 2) == int(row.delay_group[0]))
        assert (
            row.applicants == mask.sum()
            and row.defaults == test_data.outcome[mask].sum()
        )
        assert np.isclose(row.pd_sum, test_data.Boosting[mask].sum())
    with pytest.raises(ValueError):
        behavior(test_data.iloc[:20], "Boosting")


def test_parity(test_data):
    from risk import explain

    b = runtime.artifact()
    original = artifact()
    assert b["features"] == list(FEATURES)
    scores = [
        runtime.probability(b, x)
        for x in test_data[FEATURES].itertuples(index=False, name=None)
    ]
    np.testing.assert_allclose(scores, test_data.Boosting, rtol=0, atol=1e-12)
    for i in (0, 200):
        row = test_data[FEATURES].iloc[[i]]
        _, ref = explain(original, row)
        _, actual = runtime.explain(b, row.iloc[0].tolist())
        np.testing.assert_allclose(list(actual.values()), list(ref.values()), atol=1e-8)
    bins = pd.read_csv("tableau/exports/calibration_data.csv")
    for a in range(10, 50, 10):
        for d in range(a + 10, 60, 10):
            for cap in [0, 1000, 6024]:
                ref = simulate(scores, a / 100, d / 100, cap, 10000, 0.45)[0]
                for k, v in runtime.policy(bins, a, d, cap, 10000, 0.45).items():
                    assert v == pytest.approx(ref[k], abs=1e-6)


def test_release():
    b = runtime.artifact()
    assert b["validation"].brier.idxmin() == b["winner"]
    stats = runtime.policy(
        pd.read_csv("tableau/exports/calibration_data.csv"), 20, 50, 1000, 10000, 0.45
    )
    assert stats == pytest.approx(
        dict(
            approved=3877,
            review=1000,
            declined=1147,
            overflow=430,
            exposure=38770000,
            ecl=2038273.02,
        ),
        abs=0.005,
    )


def test_public_outcomes():
    bins = pd.read_csv("tableau/exports/calibration_data.csv")
    result = policy_simulator.outcomes(bins, 20, 50, 1000, 10000, 0.45)
    assert result["false_approvals"] == 450
    assert result["approval_rate"] == pytest.approx(3877 / 6024)
    assert result["observed"] == pytest.approx(450 / 3877)
    assert result["mean_pd"] == pytest.approx(452.94956031442 / 3877)
    assert (result["false_rejections_min"], result["false_rejections_max"]) == (
        403,
        555,
    )
    for cap, expected in [(0, 1202), (6024, 222)]:
        r = policy_simulator.outcomes(bins, 20, 50, cap, 20000, 0.45)
        assert r["false_rejections_min"] == r["false_rejections_max"] == expected
        assert r["ecl"] == pytest.approx(2 * result["ecl"])
    for col, value in [
        ("lower_pd", 0.01),
        ("defaults", 2000),
        ("pd_sum", float("nan")),
        ("pd_sum", 180),
        ("applicants", 0),
    ]:
        bad = bins.copy()
        bad.loc[0, col] = value
        with pytest.raises(ValueError):
            policy_simulator.validate_bins(bad)
    for slots, ead in [(1.2, 1), (1, float("inf"))]:
        with pytest.raises(ValueError):
            runtime.policy(bins, 20, 50, slots, ead, 0.45)


def test_replay_bounds(test_data):
    bins = pd.read_csv("tableau/exports/calibration_data.csv")
    for a in (10, 20, 30, 40):
        for d in range(a + 10, 51, 10):
            for cap in (0, 1, 791, 1000, 6024):
                stats = policy_simulator.outcomes(bins, a, d, cap, 10000, 0.45)
                _, labels = simulate(test_data.Boosting, a / 100, d / 100, cap)
                rejected = ((labels == "Decline") & test_data.outcome.eq(0)).sum()
                assert (
                    stats["false_rejections_min"]
                    <= rejected
                    <= stats["false_rejections_max"]
                )
                assert (
                    stats["false_approvals"]
                    == test_data.outcome[labels == "Approve"].sum()
                )


def test_single_late_month():
    client = TestClient(app)
    assert (
        client.post("/predict", json=EXAMPLE | dict(status=1, worst=2)).status_code
        == 422
    )
    assert (
        client.post("/predict", json=EXAMPLE | dict(status=2, worst=2)).status_code
        == 200
    )


def test_fixed_feature_thresholds():
    from risk import points_inputs

    values = [[100000, 1, 1, 1, 0.3, 0.3, 0.01, 2]]
    np.testing.assert_array_equal(points_inputs(values), [[1.0, 0.0] * 8])
    np.testing.assert_array_equal(
        points_inputs(np.nextafter(values, 0)), np.zeros((1, 16))
    )
