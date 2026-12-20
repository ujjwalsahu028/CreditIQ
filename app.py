import os

os.environ["OMP_NUM_THREADS"] = "2"
import pandas as pd
import streamlit as st
from pydantic import ValidationError
from api import Profile, artifact, predict
from policy_simulator import outcomes, validate_bins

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
    st.write(
        "How much risk enters the portfolio when a team can review only 1,000 cases?"
    )
    st.caption(
        "PD means probability of default next month. Explore Model comparison, try a synthetic Profile lab example, then change the Policy simulator limits."
    )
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
    st.write(
        "The model uses limits, balances, payments and repayment history. IDs, demographics and the next-month outcome are excluded."
    )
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
    st.caption(
        "Illustrative bands only. A below 10%, B from 10% to below 30%, C at least 30%. These boundaries have no regulatory standing."
    )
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
    st.write(
        "ROC AUC measures ranking. Average precision summarizes precision across recall levels. Brier loss measures squared probability error. Lower is better."
    )
    st.caption(
        "Model selection used validation Brier loss before test scoring. The 50% flag below is a diagnostic threshold."
    )
    st.dataframe(b["performance"])
    st.caption(
        "Confusion counts use PD ≥ 50%. Blank precision means no positive predictions."
    )
    st.subheader("Validation · lower Brier is better")
    st.bar_chart(b["validation"].brier, horizontal=True)
elif i == 6:
    d = rates(table("calibration_data"))
    st.caption(
        "Above the diagonal, more clients defaulted than predicted. Each point averages one PD interval. The last pools scores of 50% or higher."
    )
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
    try:
        validate_bins(bins)
    except ValueError:
        st.error(
            "Calibration intervals failed validation. Restore the release CSV before comparing policies."
        )
        st.stop()
    st.caption(
        "Approve below the first cutoff. Review the middle group from lowest PD up to capacity. Decline overflow and all scores at or above the second cutoff."
    )
    st.caption(
        "EAD is exposure at default per approval. LGD is the fraction lost at default. Expected credit loss (ECL) sums PD x EAD x LGD over approvals."
    )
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
        f"{t}%": outcomes(bins, t, d, slots, ead, lgd / 100) for t in range(10, d, 10)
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
    st.write(
        f"**{stats['approval_rate']:.2%} approved** / Mean approved PD {stats['mean_pd']:.2%} / Historical default rate among approvals {stats['observed']:.2%}"
    )
    st.write(
        f"**False approvals** {stats['false_approvals']:,} / **False rejections** {stats['false_rejections_min']:,} to {stats['false_rejections_max']:,}"
    )
    st.caption(
        "False approvals count approved clients who defaulted. False rejections count declined clients who did not default. A range reflects unknown outcomes inside a partially reviewed interval. Reviews count as neither error. Historical outcomes cannot establish the effect of changing access to credit."
    )
    st.subheader("Compare approval thresholds")
    labels = {10: "Conservative", 20: "Balanced", 30: "Growth", 40: "Extended"}
    rows = []
    for key, row in comparison.items():
        rows.append(
            {
                "Scenario": labels[int(key[:-1])],
                "Approve below": key,
                "Approval": f"{row['approval_rate']:.2%}",
                "Mean PD": f"{row['mean_pd']:.2%}",
                "Observed": f"{row['observed']:.2%}",
                "ECL (NT$)": round(row["ecl"]),
                "Approved": row["approved"],
                "Review": row["review"],
                "Declined": row["declined"],
                "Overflow": row["overflow"],
                "Exposure (NT$)": row["exposure"],
                "False approvals": row["false_approvals"],
                "False rejections (min)": row["false_rejections_min"],
                "False rejections (max)": row["false_rejections_max"],
            }
        )
    st.dataframe(pd.DataFrame(rows), hide_index=True)
    st.caption(
        "Scenario names are illustrative. Only cutoffs below the decline threshold are feasible. Set decline to 50% for all four."
    )
    with st.expander("Loss sensitivity at the selected cutoff"):
        st.write(
            "Routing stays fixed. Doubling assumed exposure doubles expected loss. No revenue or recovery benefit is modeled."
        )
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "LGD": f"{loss}%",
                        "ECL (NT$)": round(
                            stats["mean_pd"] * stats["exposure"] * loss / 100
                        ),
                    }
                    for loss in sorted({25, lgd, 45, 65})
                ]
            ),
            hide_index=True,
        )
else:
    st.subheader("Method and limits")
    st.write(
        "One 2005 cohort of existing cardholders. Separate groups were used for fitting, sigmoid calibration, selection and testing. No later cohort is available."
    )
    st.write(
        "Scores may reflect proxies for sensitive attributes. Explanations show associations. Any real use would require current validation, subgroup testing, legal review and human oversight."
    )
    st.subheader("Baseline calibration gap · predicted minus observed")
    st.dataframe(table("monitoring_summary"), hide_index=True)
    st.info(
        "One historical snapshot cannot establish drift. Compare with later cohorts only after outcomes mature."
    )
    st.markdown(
        "[I. Yeh · UCI Default of Credit Card Clients · CC BY 4.0](https://doi.org/10.24432/C55S3H)"
    )
