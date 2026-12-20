"""Aggregate-only decision scenarios for the public dashboard."""

import math

import numpy as np


def policy(bins, a, d, slots, ead, lgd):
    """Integer percent cutoffs on the released calibration grid."""
    validate_bins(bins)
    lower = (bins.lower_pd * 100).round().astype(int)
    if (
        a not in set(lower)
        or d not in set(lower)
        or not 0 < a < d
        or type(slots) is not int
        or slots < 0
        or not math.isfinite(ead)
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


def validate_bins(bins):
    # The final interval pools all scores from 50% through 100%.
    grid = np.arange(6) / 10
    n, events, total = bins.applicants, bins.defaults, bins.pd_sum
    if (
        not np.array_equal(bins.lower_pd, grid)
        or not np.isfinite(bins[["applicants", "defaults", "pd_sum"]]).all().all()
        or (n <= 0).any()
        or (n % 1 != 0).any()
        or (events % 1 != 0).any()
        or not events.between(0, n).all()
        or (total < grid * n - 1e-10).any()
        or (total.iloc[:-1] >= grid[1:] * n.iloc[:-1]).any()
        or total.iloc[-1] > n.iloc[-1]
    ):
        raise ValueError("Invalid calibration grid")


def outcomes(bins, a, d, slots, ead, lgd):
    """Replay labels after routing. Bound performing declines in a split bin."""
    result = policy(bins, a, d, slots, ead, lgd)
    approved = bins[bins.lower_pd < a / 100]
    remaining = result["review"]
    low = high = 0
    for row in bins[bins.lower_pd >= a / 100].itertuples():
        reviewed = min(remaining, row.applicants)
        remaining -= reviewed
        performing = row.applicants - row.defaults
        low += max(0, performing - reviewed)
        high += min(performing, row.applicants - reviewed)
    return dict(
        approval_rate=result["approved"] / bins.applicants.sum(),
        mean_pd=approved.pd_sum.sum() / result["approved"],
        observed=approved.defaults.sum() / result["approved"],
        false_approvals=int(approved.defaults.sum()),
        false_rejections_min=int(low),
        false_rejections_max=int(high),
        **result,
    )
