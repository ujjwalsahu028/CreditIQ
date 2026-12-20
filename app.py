import os

os.environ["OMP_NUM_THREADS"] = "2"
import pandas as pd
import streamlit as st
from pydantic import ValidationError
from api import Profile, artifact, predict
from runtime import policy

st.set_page_config(page_title="CreditIQ | Risk intelligence", layout="wide")


@st.cache_resource
def fitted():
    return artifact()


@st.cache_data
def table(name):
    return pd.read_csv(f"tableau/exports/{name}.csv")


def cards(**values):
    for col, (key, value) in zip(st.columns(len(values)), values.items()):
        col.metric(key.replace("_", " "), value, border=True)


def rates(d):
    return d.assign(
        Observed=d.defaults / d.applicants, Predicted=d.pd_sum / d.applicants
    )


b = fitted()
winner = b["winner"]
pages = [
    "Portfolio",
    "Data quality",
    "Utilization",
    "Repayment",
    "Risk bands",
    "Model comparison",
    "Calibration",
    "Model drivers",
    "Scorecard",
    "Profile lab",
    "Policy simulator",
    "Monitoring",
]
st.sidebar.title("CreditIQ")
st.sidebar.caption("CREDIT RISK INTELLIGENCE")
page = st.sidebar.radio("Workspace", pages)
st.sidebar.divider()
st.sidebar.caption("Taiwan · 2005  /  UCI 350\n\nHistorical demonstration only")
st.title(page)
i = pages.index(page)
if i in (1, 2, 3):
    st.caption("Full source snapshot · All recorded outcomes")
elif i == 9:
    st.caption("Illustrative inputs only · Do not enter personal data")
else:
    st.caption(
        f"Evaluation cohort · {winner} selected by validation Brier score · Next-month default"
    )
if i == 0:
    r = table("credit_portfolio").iloc[0]
    cards(
        Clients=f"{r.applicants:,.0f}",
        Defaults=f"{r.defaults:,.0f}",
        Observed=f"{r.defaults / r.applicants:.2%}",
        Mean_PD=f"{r.pd_sum / r.applicants:.2%}",
    )
    left, right = st.columns(2, border=True)
    with left:
        st.subheader("Client count by risk band")
        st.bar_chart(table("risk_segments"), x="band", y="applicants", color="#087F78")
    with right:
        st.subheader("Default rate by risk band")
        st.bar_chart(
            rates(table("risk_segments")),
            x="band",
            y=["Observed", "Predicted"],
            stack=False,
        )
    st.caption(
        "A below 10% · B 10% to below 30% · C 30% and above. Rates shown as fractions."
    )
elif i == 1:
    st.json(b["quality"])
    st.subheader("Partition balance")
    st.dataframe(b["counts"])
    st.caption(
        "Size counts clients. Sum counts defaults. Identical predictor profiles stay together."
    )
elif i in (2, 3):
    key = st.selectbox(
        "Group by",
        ["util_band", "over_limit"] if i == 2 else ["late_months", "active_payments"],
    )
    d = b["segments"][key]
    st.subheader("Observed default fraction")
    st.bar_chart(d, x=key, y="rate")
    st.dataframe(d, hide_index=True)
elif i == 4:
    d = rates(table("risk_segments"))
    bands = st.multiselect("PD bands", list(d.band), default=list(d.band))
    st.dataframe(d[d.band.isin(bands)], hide_index=True)
    st.subheader("Clients by PD interval")
    distribution = table("score_distribution")
    distribution["band"] = pd.cut(
        distribution.lower_pd, [-1, 0.1, 0.3, 1], right=False, labels=["A", "B", "C"]
    )
    if bands:
        st.bar_chart(
            distribution[distribution.band.isin(bands)], x="lower_pd", y="applicants"
        )
    else:
        st.info("Choose a risk band to display client counts.")
    st.caption("Lower bounds shown. Final interval covers 50% to 100%.")
elif i == 5:
    st.subheader("Holdout diagnostics")
    st.dataframe(b["performance"])
    st.caption(
        "Confusion counts use PD ≥ 50%. Blank precision means no positive predictions."
    )
    st.subheader("Validation · lower Brier is better")
    st.bar_chart(b["validation"].brier, horizontal=True)
elif i == 6:
    d = rates(table("calibration_data"))
    st.subheader("Observed rate against mean predicted PD")
    st.line_chart(d.assign(Ideal=d.Predicted), x="Predicted", y=["Observed", "Ideal"])
    st.dataframe(d, hide_index=True)
elif i == 7:
    st.subheader("Mean absolute SHAP · underlying tree score")
    st.bar_chart(
        table("feature_importance"), x="feature", y="mean_abs_shap", horizontal=True
    )
    st.subheader("Standardized logistic slopes")
    st.dataframe(b["coefficients"].rename("Coefficient"))
    st.caption("Contributions describe associations before calibration.")
elif i == 8:
    st.subheader("Additive log-odds increments")
    points = b["points"].copy()
    points["first cutoff"] = [100000, 1, 1, 1, 0.3, 0.3, 0.01, 2]
    points["second cutoff"] = [300000, 2, 3, 2, 0.8, 0.8, 0.05, 5]
    st.dataframe(points)
    st.write(
        f"Start at {b['intercept']:.3f}. Add each increment whose cutoff is met. The fitted sigmoid then calibrates the score."
    )
elif i == 9:
    with st.form("profile"):
        left, right = st.columns(2)
        with left:
            limit = st.number_input("Credit limit · NT$", 10000, 1000000, 120000)
            status = st.number_input("Latest status", -2, 9, 0)
            worst = st.number_input("Worst status", -2, 9, 1)
            late = st.number_input("Months with positive status", 0, 6, 1)
        with right:
            util = st.number_input("Statement / limit", -5.0, 10.0, 0.4)
            mean = st.number_input("Six-month mean utilization", -5.0, 10.0, 0.35)
            paid = st.number_input("Mean payment / limit", 0.0, 10.0, 0.05)
            active = st.number_input("Months with payments", 0, 6, 5)
        submitted = st.form_submit_button("Estimate probability", type="primary")
    if submitted:
        try:
            result = predict(
                Profile(
                    limit_bal=limit,
                    status=status,
                    worst=worst,
                    late_months=late,
                    utilization=util,
                    mean_utilization_6m=mean,
                    payment_ratio=paid,
                    active_payments=active,
                )
            )
            st.metric("Next-month PD", f"{result['pd']:.2%}")
            st.bar_chart(
                pd.Series(result["contributions"], name=result["scale"]),
                horizontal=True,
            )
            st.caption(
                "Positive values increase the underlying score relative to its baseline. Calibration follows."
            )
        except ValidationError:
            st.error(
                "Check that latest and worst statuses agree with late months, and that payments agree with active months."
            )
elif i == 10:
    st.warning(
        "Hypothetical scenarios only · NT$ amounts use assumed exposures and losses."
    )
    bins = table("calibration_data")
    left, right = st.columns(2)
    a = left.slider("Approve below (%)", 10, 40, 20, step=10)
    d = left.slider("Decline from (%)", 20, 50, 50, step=10)
    slots = left.number_input("Review slots", 0, int(bins.applicants.sum()), 1000)
    ead = right.number_input("EAD per approval", 1, 1000000, 10000)
    lgd = right.slider("LGD (%)", 0, 100, 45)
    if d <= a:
        st.info("Choose a decline threshold above approval.")
        st.stop()
    comparison = {
        f"{t}%": policy(bins, t, d, slots, ead, lgd / 100) for t in range(10, d, 10)
    }
    stats = comparison[f"{a}%"]
    cards(
        Approved=stats["approved"],
        Review=stats["review"],
        Declined=stats["declined"],
        Approved_ECL=f"{stats['ecl']:,.0f}",
    )
    st.caption(
        f"{stats['overflow']:,} overflow cases included in declines. Approved exposure NT${stats['exposure']:,}. Only approved losses are estimated."
    )
    st.subheader("Compare approval thresholds")
    st.dataframe(pd.DataFrame(comparison).T)
else:
    st.subheader("Baseline calibration gap · predicted minus observed")
    st.dataframe(table("monitoring_summary"), hide_index=True)
    st.info(
        "One historical snapshot cannot establish drift. Compare with later cohorts only after outcomes mature."
    )
    st.markdown(
        "[I. Yeh · UCI Default of Credit Card Clients · CC BY 4.0](https://doi.org/10.24432/C55S3H)"
    )
