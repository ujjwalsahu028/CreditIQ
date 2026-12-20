import numpy as np
import pandas as pd
from sklearn.metrics import (
    roc_auc_score,
    average_precision_score,
    brier_score_loss,
    precision_score,
    recall_score,
    f1_score,
    roc_curve,
    confusion_matrix,
)
from sklearn.model_selection import StratifiedGroupKFold
from portfolio import FEATURES


def points_inputs(x):
    cutoffs = np.array(
        [
            [100000, 300000],
            [1, 2],
            [1, 3],
            [1, 2],
            [0.3, 0.8],
            [0.3, 0.8],
            [0.01, 0.05],
            [2, 5],
        ]
    )
    return (np.asarray(x)[:, :, None] >= cutoffs).reshape(len(x), -1).astype(float)


def split(f):
    x = f[FEATURES]
    groups = pd.util.hash_pandas_object(x, index=False)
    folds = np.zeros(len(f), int)
    for i, (_, ix) in enumerate(
        StratifiedGroupKFold(10, shuffle=True, random_state=42).split(
            x, f.outcome, groups
        )
    ):
        folds[ix] = i
    return np.select(
        [folds < 6, folds == 6, folds == 7],
        ["train", "calibrate", "validate"],
        default="test",
    )


def evaluate(y, p):
    flag = p >= 0.5
    fpr, tpr, _ = roc_curve(y, p)
    tn, fp, fn, tp = confusion_matrix(y, flag, labels=[0, 1]).ravel()
    return dict(
        roc_auc=roc_auc_score(y, p),
        average_precision=average_precision_score(y, p),
        brier=brier_score_loss(y, p),
        precision=precision_score(y, flag, zero_division=np.nan),
        recall=recall_score(y, flag),
        f1=f1_score(y, flag),
        ks=max(tpr - fpr),
        tn=tn,
        fp=fp,
        fn=fn,
        tp=tp,
    )


def simulate(
    p, approve=0.2, decline=0.5, capacity=1000, ead=10000, lgd=0.45, effect=0.1
):
    p = np.asarray(p, float)
    if (
        not 0 <= approve < decline <= 1
        or not isinstance(capacity, int)
        or capacity < 0
        or not 0 <= lgd <= 1
        or not 0 <= effect <= 1
        or not np.isfinite(ead)
        or ead <= 0
        or p.ndim != 1
        or not p.size
        or not ((p >= 0) & (p <= 1)).all()
    ):
        raise ValueError("Invalid policy or probabilities")
    accepted = p < approve
    queue = np.flatnonzero((p >= approve) & (p < decline))
    reviewed = queue[np.argsort(p[queue], kind="stable")[:capacity]]
    labels = np.full(len(p), "Decline", dtype=object)
    labels[accepted] = "Approve"
    labels[reviewed] = "Review"
    return dict(
        approved=int(accepted.sum()),
        review=len(reviewed),
        overflow=len(queue) - len(reviewed),
        declined=int((labels == "Decline").sum()),
        approval_rate=accepted.mean(),
        exposure=accepted.sum() * ead,
        ecl=p[accepted].sum() * ead * lgd,
        review_if_funded_ecl=p[reviewed].sum() * ead * lgd * (1 - effect),
    ), labels


def explain(bundle, x):
    model = bundle["models"][bundle["winner"]]
    p = model.predict_proba(x)[:, 1][0]
    base = model.calibrated_classifiers_[0].estimator.estimator
    if bundle["winner"] in ("Boosting", "Forest"):
        import shap

        values = shap.TreeExplainer(base).shap_values(x, check_additivity=False)
        if values.ndim == 3:
            values = values[:, :, 1]
        values = values[0]
    elif bundle["winner"] == "Logistic":
        values = base[0].transform(x)[0] * base[-1].coef_[0]
    elif bundle["winner"] == "Scorecard":
        values = (
            (base[0].transform(x)[0] * base[-1].coef_[0])
            .reshape(len(FEATURES), 2)
            .sum(axis=1)
        )
    else:
        values = np.zeros(len(FEATURES))
    return float(p), dict(zip(FEATURES, map(float, values)))
