# CreditIQ career assets

## Three resume bullets

- Built a Python and SQL credit risk pipeline for 30,000 historical UCI cardholders, reconciling 12 SQLite summaries against pandas and grouping identical profiles to prevent split overlap.
- Compared five scikit-learn classifiers with separate sigmoid calibration and validation, achieving 0.7795 ROC-AUC, 0.5636 average precision and 0.1389 Brier loss on 6,024 held-out clients with histogram gradient boosting.
- Developed a Streamlit policy simulator with configurable exposure, loss severity and review capacity. Quantified 430 overflow declines under a hypothetical 1,000-slot policy and checked error bounds against individual scores.

## LinkedIn project

What happens when 1,430 accounts qualify for manual review and a team can review only 1,000? I explored that question in CreditIQ, a portfolio study using historical Taiwanese credit card data. I compared five models, separated calibration from selection and used SHAP to explain the underlying scores. The interactive simulation shows how an approval cutoff changes queue size and assumed losses. One useful constraint came from publishing aggregates. When a queue cuts through a risk band, the dashboard reports a range for declined clients who did not default. No real credit decisions or savings are claimed.

## GitHub description

CreditIQ estimates next-month default risk and simulates capacity-limited review using calibrated scikit-learn models, SHAP, SQL, Streamlit, FastAPI and Tableau.

## Portfolio summary

Explore how risk thresholds affect approval volume, expected loss and historical errors across 6,024 held-out cardholders. Compare five models and test a synthetic profile. Loss assumptions are illustrative.

## Recruiter message

I’m interested in junior analytics or data science roles that combine modeling with decision support. My [CreditIQ project](https://github.com/ujjwalsahu028/CreditIQ) shows how I validate SQL reports, compare calibrated models and explain uncertainty to a nontechnical audience. I’d welcome the opportunity to walk through a short example of a review queue with limited capacity.

## Singapore junior data scientist pitch

I’m looking for a junior data scientist role in Singapore where I can bring Python, feature engineering and reproducible evaluation to business questions. In CreditIQ I compared five classifiers, kept calibration separate from testing and checked that the lightweight scorer matched the research model. I would validate on a relevant local population before transferring any findings.

## Singapore risk analyst pitch

My portfolio work focuses on reconciling risk reports and explaining what changes when policy assumptions change. I can walk through the SQL checks, Tableau dashboards and a simulated queue where 430 cases exceed capacity. The source is a historical Taiwan cohort, so I would start a Singapore analysis by confirming the local portfolio definition, reporting horizon and governance requirements.

[Results and assumptions](../README.md) · [Tests](../test_system.py) · [Published aggregates](../tableau/exports)
