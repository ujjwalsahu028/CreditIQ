"""Build local aggregate extracts only. No network publication."""

import os

os.environ["OMP_NUM_THREADS"] = "2"
import tempfile
from pathlib import Path
from package_runtime import trusted, MODEL_HASH, TEST_HASH
import joblib
import numpy as np
import pandas as pd
from portfolio import FEATURES
from tableau.export import HEAD, build, write


def behavior(test, winner):
    """Disjoint historical segments. Fail the entire release for sparse groups."""
    data = pd.DataFrame(
        {
            "util_group": pd.cut(
                test.utilization,
                [-np.inf, 0.3, 0.7, np.inf],
                labels=["01 Through 30%", "02 Above 30% through 70%", "03 Above 70%"],
            ),
            "delay_group": pd.cut(
                test.late_months,
                [-1, 0, 1, 6],
                labels=["0 months", "1 month", "2+ months"],
            ),
            "events": test.outcome,
            "pd": test[winner],
        }
    )
    grouped = (
        data.groupby(["util_group", "delay_group"], observed=False)
        .agg(
            applicants=("events", "size"),
            defaults=("events", "sum"),
            pd_sum=("pd", "sum"),
        )
        .reset_index()
    )
    if (
        grouped.applicants.sum() != len(test)
        or (grouped.applicants < 50).any()
        or (grouped.defaults < 10).any()
        or ((grouped.applicants - grouped.defaults) < 10).any()
    ):
        raise ValueError("Behavior release withheld: sparse or incomplete segments")
    return grouped


def release():
    import shap

    b = joblib.load(trusted("models/credit.joblib", MODEL_HASH))
    test = pd.read_pickle(trusted("data/test.pkl", TEST_HASH))
    winner = b["winner"]
    order = [winner] + [k for k in b["models"] if k != winner]
    alias = {name: f"model_{i}" for i, name in enumerate(order, 1)}
    scores = test[order].rename(columns=alias)
    scores.insert(0, "default", test.outcome)
    scores.insert(0, "case_key", range(len(test)))
    for name, m in b["models"].items():
        np.testing.assert_allclose(
            m.predict_proba(test[FEATURES])[:, 1], test[name], rtol=1e-12
        )
    tree = b["models"][winner].calibrated_classifiers_[0].estimator.estimator
    values = shap.TreeExplainer(tree).shap_values(
        test[FEATURES], check_additivity=False
    )
    if values.ndim == 3:
        values = values[:, :, 1]
    importance = pd.DataFrame(
        dict(
            model="model_1",
            feature=[f"feature_{i}" for i in range(1, len(FEATURES) + 1)],
            mean_abs_shap=np.abs(values).mean(axis=0),
        )
    )
    print(alias, importance, flush=True)
    with tempfile.TemporaryDirectory(dir="data") as directory:
        root = Path(directory)
        scores.to_csv(root / "scores.csv", index=False)
        importance.to_csv(root / "importance.csv", index=False)
        tables = build(root / "scores.csv", 10000, 0.45, root / "importance.csv")
        for name, row in zip(order, tables["model_performance"]):
            reference = b["performance"].loc[
                name, ["precision", "recall", "roc_auc", "average_precision", "brier"]
            ]
            np.testing.assert_allclose(
                np.array(row[5:], dtype=float),
                reference.to_numpy(float),
                atol=1e-10,
                equal_nan=True,
            )
        staging = root / "verified"
        write(staging, tables)
        for key in HEAD:
            file = staging / (key + ".csv")
            frame = pd.read_csv(file)
            for column in ["model", "feature"]:
                if column in frame:
                    frame[column] = frame[column].replace(
                        dict(zip(alias.values(), alias))
                        if column == "model"
                        else dict(zip(importance.feature, FEATURES))
                    )
            frame.to_csv(file, index=False, float_format="%.15g")
            print(key, len(frame))
        behavior(test, winner).to_csv(
            staging / "behavior_segments.csv", index=False, float_format="%.15g"
        )
        for file in staging.glob("*.csv"):
            file.replace(Path("tableau/exports") / file.name)


if __name__ == "__main__":
    release()
