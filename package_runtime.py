"""Extract the audited numeric scorer and aggregate dashboard statistics. No fitting."""

import hashlib
import io
import json
from pathlib import Path

import joblib
from portfolio import FEATURES

MODEL_HASH = "e9e6c55c94cf20119e26c7f3ee838c24bc8653f2d5f9e880f7727a4379612eed"
TEST_HASH = "4ee8db0043442637ede9f7a86098d6487d4e00221a895c8eacdd7538418d8a2b"


def trusted(path, expected):
    data = Path(path).read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Unverified input: {path}")
    return io.BytesIO(data)


def export():
    bundle = joblib.load(trusted("models/credit.joblib", MODEL_HASH))
    cc = bundle["models"]["Boosting"].calibrated_classifiers_[0]
    base = cc.estimator.estimator
    calibration = cc.calibrators[0]
    trees = []
    for (predictor,) in base._predictors:
        nodes = predictor.nodes
        tree = []
        for n in nodes:
            if n["is_leaf"]:
                tree.append([float(n["value"])])
            else:
                left, right = int(n["left"]), int(n["right"])
                if (
                    n["is_categorical"]
                    or min(nodes[left]["count"], nodes[right]["count"]) < 20
                ):
                    raise ValueError("Review this tree before release")
                tree.append(
                    [
                        int(n["feature_idx"]),
                        float(n["num_threshold"]),
                        left,
                        right,
                        float(nodes[left]["count"] / n["count"]),
                    ]
                )
        trees.append(tree)
    out = {
        "features": FEATURES,
        "trees": trees,
        "offset": float(base._baseline_prediction.item()),
        "sigmoid": [float(calibration.a_), float(calibration.b_)],
        "winner": "Boosting",
        "intercept": float(bundle["intercept"]),
        "quality": bundle["quality"],
        "segments": {},
    }
    for k in ("counts", "coefficients", "points", "validation", "performance"):
        out[k] = json.loads(bundle[k].to_json(double_precision=15))
    for k in ("util_band", "over_limit", "late_months", "active_payments"):
        d = bundle["segments"][k]
        if min(d.clients) < 50 or min(d.events) < 10 or min(d.clients - d.events) < 10:
            raise ValueError("Small cell")
        out["segments"][k] = d[[k, "clients", "events", "rate"]].to_dict("records")
    payload = json.dumps(out, allow_nan=False, separators=(",", ":")).encode()
    Path("scorer.json").write_bytes(payload)
    print(len(payload), hashlib.sha256(payload).hexdigest())


if __name__ == "__main__":
    export()
