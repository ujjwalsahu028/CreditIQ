import os

os.environ["OMP_NUM_THREADS"] = "2"
from pathlib import Path
import joblib
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.frozen import FrozenEstimator
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler, FunctionTransformer
from portfolio import FEATURES, load, reconcile
from risk import evaluate, points_inputs, split


def train():
    f, quality = load()
    print(quality, flush=True)
    segments = reconcile(f)
    part = split(f)
    x = f[FEATURES]
    y = f.outcome
    counts = f.groupby(part).outcome.agg(["size", "sum", "mean"])
    print(counts, flush=True)
    candidates = {
        "Dummy": DummyClassifier(strategy="prior"),
        "Logistic": make_pipeline(StandardScaler(), LogisticRegression(max_iter=500)),
        "Scorecard": make_pipeline(
            FunctionTransformer(points_inputs), LogisticRegression(max_iter=500)
        ),
        "Forest": RandomForestClassifier(
            n_estimators=120, min_samples_leaf=35, random_state=42, n_jobs=2
        ),
        "Boosting": HistGradientBoostingClassifier(
            max_leaf_nodes=12,
            max_iter=100,
            learning_rate=0.055,
            l2_regularization=3,
            early_stopping=False,
            random_state=42,
        ),
    }
    models = {}
    validation = {}
    tr, cal, val, test = [
        part == key for key in ("train", "calibrate", "validate", "test")
    ]
    for name, base in candidates.items():
        base.fit(x[tr], y[tr])
        model = CalibratedClassifierCV(
            FrozenEstimator(base), method="sigmoid", ensemble=False
        )
        model.fit(x[cal], y[cal])
        models[name] = model
        validation[name] = evaluate(y[val], model.predict_proba(x[val])[:, 1])
    validation = pd.DataFrame(validation).T
    winner = validation.brier.idxmin()
    print("Locked", winner, validation, flush=True)
    scores = pd.DataFrame(
        {k: m.predict_proba(x[test])[:, 1] for k, m in models.items()}
    )
    scores["outcome"] = y[test].to_numpy()
    performance = pd.DataFrame(
        {k: evaluate(scores.outcome, scores[k]) for k in models}
    ).T
    print(performance.to_string(), flush=True)
    coefficients = pd.Series(candidates["Logistic"][-1].coef_[0], index=FEATURES)
    card = candidates["Scorecard"][-1]
    points = pd.DataFrame(
        card.coef_[0].reshape(-1, 2), columns=["first", "second"], index=FEATURES
    )
    bundle = dict(
        winner=winner,
        models=models,
        validation=validation,
        performance=performance,
        coefficients=coefficients,
        points=points,
        intercept=card.intercept_[0],
        quality=quality,
        segments=segments,
        counts=counts,
    )
    Path("models").mkdir(exist_ok=True)
    joblib.dump(bundle, "models/credit.joblib")
    pd.concat([x[test].reset_index(drop=True), scores], axis=1).to_pickle(
        "data/test.pkl"
    )
    return bundle


if __name__ == "__main__":
    train()
