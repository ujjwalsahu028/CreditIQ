from contextlib import closing
import hashlib
import io
import sqlite3
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

URL = "https://archive.ics.uci.edu/static/public/350/default+of+credit+card+clients.zip"
DIGEST = "56c885f84457f6680f8438f02bfcdac9579323d8a94465ee5f26e32baa727602"
STATUS = ["PAY_0"] + [f"PAY_{i}" for i in range(2, 7)]
BILLS = [f"BILL_AMT{i}" for i in range(1, 7)]
PAID = [f"PAY_AMT{i}" for i in range(1, 7)]
FEATURES = [
    "limit_bal",
    "status",
    "late_months",
    "worst",
    "utilization",
    "mean_utilization_6m",
    "payment_ratio",
    "active_payments",
]


def load():
    path = Path("data/uci.zip")
    path.parent.mkdir(exist_ok=True)
    if not path.exists():
        with urllib.request.urlopen(URL, timeout=90) as r:
            path.write_bytes(r.read())
    if hashlib.sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Unexpected archive digest")
    with zipfile.ZipFile(path) as z:
        raw = pd.read_excel(
            io.BytesIO(z.read("default of credit card clients.xls")),
            header=1,
            engine="xlrd",
        )
    if (
        raw.shape != (30000, 25)
        or raw.isna().any().any()
        or not raw.ID.is_unique
        or not raw.LIMIT_BAL.gt(0).all()
    ):
        raise ValueError("Invalid UCI data")
    y = raw["default payment next month"]
    if set(y) != {0, 1} or not raw[STATUS].isin(range(-2, 10)).all().all():
        raise ValueError("Invalid labels or history")
    limit = raw.LIMIT_BAL
    util = raw.BILL_AMT1 / limit
    f = pd.DataFrame(
        dict(
            limit_bal=limit,
            status=raw.PAY_0,
            late_months=raw[STATUS].gt(0).sum(axis=1),
            worst=raw[STATUS].max(axis=1),
            utilization=util,
            mean_utilization_6m=raw[BILLS].mean(axis=1) / limit,
            payment_ratio=raw[PAID].mean(axis=1) / limit,
            active_payments=raw[PAID].gt(0).sum(axis=1),
        )
    )
    f["outcome"] = y
    f["util_band"] = pd.cut(
        util,
        [-float("inf"), 0, 0.3, 0.7, 1, float("inf")],
        labels=[
            "01 credit/zero",
            "02 through 30%",
            "03 through 70%",
            "04 through 100%",
            "05 over",
        ],
    ).astype(str)
    f["limit_band"] = limit // 100000
    f["payment_band"] = pd.cut(
        f.payment_ratio,
        [-1, 0, 0.01, 0.05, float("inf")],
        labels=["none", "low", "medium", "high"],
    ).astype(str)
    f["balance_sign"] = raw.BILL_AMT1.gt(0).astype(int)
    f["late_recent"] = raw.PAY_0.gt(0).astype(int)
    f["severe"] = f.worst.ge(2).astype(int)
    f["over_limit"] = util.gt(1).astype(int)
    return f, dict(
        rows=len(f),
        missing=int(raw.isna().sum().sum()),
        duplicate_ids=int(raw.ID.duplicated().sum()),
        duplicate_records_without_id=int(raw.drop(columns="ID").duplicated().sum()),
        repeat_profiles=int(f[FEATURES].duplicated().sum()),
        events=int(y.sum()),
        rate=float(y.mean()),
        mean_utilization=float(util.mean()),
    )


def reconcile(f):
    results = {}
    with closing(sqlite3.connect("data/credit.sqlite")) as db, db:
        f.to_sql("clients", db, index=False, if_exists="replace")
        for query in Path("analysis.sql").read_text().strip().split(";"):
            if not query.strip():
                continue
            key = query.strip().splitlines()[0][3:]
            actual = pd.read_sql_query(query, db)
            expected = (
                f.groupby(key)
                .agg(
                    clients=("outcome", "size"),
                    events=("outcome", "sum"),
                    rate=("outcome", "mean"),
                    mean_limit=("limit_bal", "mean"),
                    mean_utilization=("utilization", "mean"),
                )
                .reset_index()
            )
            pd.testing.assert_frame_equal(
                actual, expected, check_exact=False, rtol=1e-10, atol=1e-10
            )
            results[key] = actual
    return results
