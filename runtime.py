"""Read-only inference for the frozen numeric, binary classifier."""

import hashlib
import json
import math
from functools import lru_cache
from pathlib import Path
import numpy as np
import pandas as pd


@lru_cache
def artifact():
    raw = Path(__file__).with_name("scorer.json").read_bytes()
    if (
        hashlib.sha256(raw).hexdigest()
        != "a673afd49b65fe6aa9b60d48e14784b5cf825529f02939ab7fc69f8624313df1"
    ):
        raise ValueError("Unexpected scorer digest")
    b = json.loads(raw)
    for k in ("counts", "performance", "validation", "points"):
        b[k] = pd.DataFrame(b[k])
    b["coefficients"] = pd.Series(b["coefficients"])
    b["segments"] = {k: pd.DataFrame(v) for k, v in b["segments"].items()}
    return b


def probability(b, x):
    margin = b["offset"]
    for tree in b["trees"]:
        node = tree[0]
        while len(node) > 1:
            i, t, left_id, r, _ = node
            node = tree[left_id if x[i] <= t else r]
        margin += node[0]
    a, c = b["sigmoid"]
    return 1 / (1 + math.exp(a * margin + c))


def explain(b, x):
    """Exact path-dependent Shapley values over all eight-feature subsets."""
    n = len(x)
    masks = np.arange(1 << n)

    def visit(tree, index):
        node = tree[index]
        if len(node) == 1:
            return node[0]
        i, t, left_id, r, w = node
        left, right = visit(tree, left_id), visit(tree, r)
        return np.where(
            masks & (1 << i), left if x[i] <= t else right, w * left + (1 - w) * right
        )

    scores = np.full(len(masks), b["offset"])
    for tree in b["trees"]:
        scores += visit(tree, 0)
    values = {}
    for i, name in enumerate(b["features"]):
        bit = 1 << i
        subset = masks[(masks & bit) == 0]
        weights = [1 / (n * math.comb(n - 1, int(m).bit_count())) for m in subset]
        values[name] = float((scores[subset | bit] - scores[subset]) @ weights)
    return probability(b, x), values


def policy(bins, a, d, slots, ead, lgd):
    """Integer percent cutoffs on the released calibration grid."""
    lower = (bins.lower_pd * 100).round().astype(int)
    if (
        a not in set(lower)
        or d not in set(lower)
        or not 0 < a < d
        or slots < 0
        or ead <= 0
        or not 0 <= lgd <= 1
    ):
        raise ValueError("Unsupported policy")
    approved = int(bins.applicants[lower < a].sum())
    queue = int(bins.applicants[(lower >= a) & (lower < d)].sum())
    review = min(queue, slots)
    return dict(
        approved=approved,
        review=review,
        declined=int(bins.applicants.sum()) - approved - review,
        overflow=queue - review,
        exposure=approved * ead,
        ecl=bins.pd_sum[lower < a].sum() * ead * lgd,
    )
