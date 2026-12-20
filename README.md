# CreditIQ — Credit Risk Decision Intelligence

**What happens when 1,430 cardholders qualify for review but the team has only 1,000 slots?** CreditIQ connects next-month default probabilities to approval volume, queue overflow and expected loss under explicit assumptions.

[Try the existing Streamlit demo](https://creditiq-eutkrayuazimzbsbdrwuam.streamlit.app/) · [Tableau dashboards](#tableau-business-intelligence) · [Reproduce the results](#verification-and-architecture) · [Model card](docs/model-card.md)

## Business problem

A portfolio analyst needs to explain who crosses a risk threshold, what happens when the queue fills and how sensitive the loss estimate is to assumptions. A good ranking alone cannot answer those questions.

## Solution

Compare five calibrated classifiers on existing cardholders. Use the selected model to replay hypothetical approve, review and decline rules. Keep historical outcomes separate from model predictions and scenario assumptions.

## Key results

On 6,024 held-out clients, **histogram gradient boosting scored 0.7795 ROC-AUC, 0.5636 average precision and 0.1389 Brier loss**. Selection used validation Brier loss. At a 50% flag threshold it found 495 of 1,395 defaults, missing 900. A single high cutoff leaves most events unflagged.

The simulated 20% approval policy approved **3,877** clients, reviewed **1,000** and declined **1,147**, including 430 overflow cases. No loans were issued. [Model evidence](tableau/exports/model_performance.csv) · [Policy inputs](tableau/exports/calibration_data.csv)

## Live demo

Start in **Portfolio**, check **Calibration**, then submit the synthetic example in **Profile lab**. In **Policy simulator**, change the approval cutoff from 20% to 30%. Watch both the queue and approved risk. The hosted build may lag local changes.

## Screenshots

![Local Streamlit policy simulation with assumptions, routing counts and historical outcomes](docs/policy.png)

[Three Tableau captures](#dashboard-previews)

## Technical architecture

UCI ZIP → validated workbook → eight behavioral features → SQLite reconciliation → grouped partitions → fitted estimators → sigmoid calibration → validation selection → held-out reporting.

The research build produces private local artifacts. The public app reads a checksum-verified numeric scorer and aggregate CSVs. Streamlit and FastAPI share one inference function. Tableau uses aggregates only.

## Dataset

[UCI 350](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients) contains 30,000 clients and 6,636 defaults. Eight predictors summarize limits, utilization, payments and repayment history. ID, demographics and the next-month outcome are excluded. Identical predictor profiles stay in one partition. Training uses 17,969 clients, sigmoid calibration 2,995 and model selection 3,012. The held-out 6,024 include 1,395 defaults (23.16%). Mean calibrated PD is 22.54%.

## Methodology

Seed 42 assigns ten stratified group folds to four roles (6/1/1/2). This is one fixed evaluation, without repeated cross-validation or a tuning sweep. Standardization fits on training data inside the logistic pipeline. The additive scorecard uses fixed cutoffs. Forest and boosting capture nonlinear relationships. All candidates retain natural prevalence and use frozen base estimators for separate sigmoid calibration.

The validation Brier losses were 0.131759 for boosting and 0.131797 for forest. That small gap does not prove superiority. The test set is descriptive for threshold exploration. A new cohort is needed to assess a policy chosen here.

### Held-out performance

| Test model | ROC-AUC | Average precision | Brier (lower is better) |
|---|---:|---:|---:|
| Dummy | 0.5000 | 0.2316 | 0.1780 |
| Logistic regression | 0.7410 | 0.5133 | 0.1470 |
| Additive scorecard | 0.7625 | 0.5390 | 0.1414 |
| Random forest | 0.7784 | 0.5657 | 0.1396 |
| **HistGradientBoosting** | **0.7795** | **0.5636** | **0.1389** |

HistGradientBoosting won on validation Brier loss. At 50% PD its test precision was 0.6904, recall 0.3548 and F1 0.4688. Random forest scored slightly higher on test average precision and F1. Local path-dependent SHAP values explain the tree margin before sigmoid calibration. Global importance summarizes absolute contributions.

## Business insights

Assume NT$10,000 exposure at default (EAD) per approval and 45% loss given default (LGD). Expected credit loss (ECL) sums **PD × EAD × LGD** for immediate approvals. Neither loss parameter was fitted. The labels below describe examples, not banking standards.

| Approve below | Approval share | Mean approved PD | Observed among approvals | Approved defaults | Simulated ECL (NT$) |
|---|---:|---:|---:|---:|---:|
| Conservative 10% | 25.86% | 6.89% | 6.87% | 107 | 483,086 |
| Balanced 20% | 64.36% | 11.68% | 11.61% | 450 | 2,038,273 |
| Growth 30% | 77.49% | 13.81% | 13.95% | 651 | 2,899,987 |

Moving from 20% to 30% adds 791 approvals, including 201 historical defaults. Modeled loss rises by NT$861,714. Doubling EAD doubles loss with no routing change. There is no estimate of profit or intervention benefit.

With a 50% decline cutoff, the balanced queue takes all 791 cases in the 20–30% interval and 209 of 441 in the next interval, lowest risk first. Among those 441, 289 did not default. Between 80 and 232 of them must be declined. Adding 323 known non-defaults at 40% or higher gives **403–555 false rejections**. These are bounds from grouped data, not confidence intervals. Historical labels cannot reveal what different decisions would have caused.

## Technology stack

Python 3.12, pandas, NumPy, SQLite, scikit-learn, SHAP, Streamlit, FastAPI, Pydantic, Tableau, pytest and Ruff.

## Streamlit Community Cloud

The public demo runs [app.py](app.py) from `main`. To reproduce the deployment, select Python 3.12 in Advanced settings and use the root [requirements.txt](requirements.txt). Keep [scorer.json](scorer.json) and the [aggregate exports](tableau/exports) in their current locations. No secrets, private evaluation files or separate API server are required.

## How to run locally

Use Python 3.12 from the repository root. On Windows create the environment with `py -3.12 -m venv .venv` and activate with `.venv/Scripts/Activate.ps1`. On Linux use `python3.12 -m venv .venv` then `source .venv/bin/activate`.

~~~sh
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.address 127.0.0.1
~~~

To run the optional API in a second activated terminal, use `python -m uvicorn api:app --host 127.0.0.1 --port 8000`. Streamlit calls the same validated predictor directly. Both read the checksum-verified numeric scorer. The public simulator uses exact ten-point PD boundaries through 50%. It omits intervention estimates because partial review queues cannot be priced from grouped data.

## Verification and architecture

~~~sh
python -m pip install -r requirements-lock.txt
python -m pytest -q
python reproduce.py
ruff check .
ruff format --check .
python tableau/verify_workbooks.py
~~~

The lock resolves [development requirements](requirements-dev.txt) for Python 3.12. CI checks the frozen checkout. Tests requiring private files skip on a fresh clone. See [release evidence](RELEASE_SUMMARY.md) and the [independent audit](docs/audit.md) for the pass with limitations.

Run `python reproduce.py` to rebuild in a temporary directory from the cached or downloaded source and compare all validation and test metrics, partition counts and model selection with the frozen release. This leaves the original artifacts in place.

For separate **research artifact generation** use an isolated copy. Run `python train.py`, verify SHA-256 for your own freshly generated models/credit.joblib and data/test.pkl and set MODEL_HASH and TEST_HASH in your isolated package_runtime.py if different, then run `python publish_data.py` and `python reports.py` only to regenerate research artifacts. Training downloads the [original ZIP](https://archive.ics.uci.edu/static/public/350/default+of+credit+card+clients.zip) or reads data/uci.zip. These steps overwrite local results. Notebooks include saved outputs and run from the root. Modeling and policy notebooks require trusted local artifacts. Never unpickle files from third parties. A rebuild can have different serialization hashes. Frozen tests and package_runtime.py intentionally reject unreviewed replacements.

1. portfolio.py validates UCI and derives behavioral features. [SQL](analysis.sql) and Pandas reconcile twelve groupings in data/credit.sqlite.
2. train.py and risk.py fit, calibrate and validate five estimators. models/credit.joblib stores fitted models and summaries. data/test.pkl stores private test features, scores and labels. Both are ignored by Git. Load only trusted artifacts from this build.
3. Check GET /health and try POST /predict at http://127.0.0.1:8000/docs with the illustrative input below. Ratios are decimals. No identifying fields are accepted.

~~~json
{"limit_bal":120000,"status":0,"worst":1,"late_months":1,"utilization":0.4,"mean_utilization_6m":0.35,"payment_ratio":0.05,"active_payments":5}
~~~

For a private deployment, provision matching dependencies, mount trusted artifacts read-only, restrict network access, add authentication and TLS, disable request body logging and verify health and a known prediction before switching traffic. Retain the previous artifact and code together for rollback. The demo includes no authentication. No deployment is performed by CI.

## Tableau business intelligence

[Independent audit](docs/audit.md) · [Final dashboard build guide](tableau/BUILD.md) · [Nine aggregate extracts](tableau/exports) · [Ranking and loss reconciliation](tableau/verify.sql)

Open a dashboard title to explore the live Tableau Public view. Each workbook uses held-out aggregates and includes a 1360 × 900 desktop dashboard and a stacked phone layout. On narrow screens, rotate to landscape if a KPI is clipped. Close Tableau's Explore Vizzes panel if it covers a chart.

| Dashboard | Packaged workbook | Tableau capture |
|---|---|---|
| [Executive credit portfolio](https://public.tableau.com/app/profile/ujjwal.sahu5962/viz/CreditIQ_Executive_Portfolio/Executivecreditportfolio) | [Download TWBX](tableau/workbooks/CreditIQ_Executive_Portfolio.twbx) | [Preview](tableau/screenshots/CreditIQ_Executive_Portfolio.png) |
| [Model intelligence](https://public.tableau.com/app/profile/ujjwal.sahu5962/viz/CreditIQ-CreditRiskModelIntelligence/Modelintelligence) | [Download TWBX](tableau/workbooks/CreditIQ_Model_Intelligence.twbx) | [Preview](tableau/screenshots/CreditIQ_Model_Intelligence.png) |
| [Hypothetical lending decisions](https://public.tableau.com/app/profile/ujjwal.sahu5962/viz/CreditIQ-HypotheticalLendingDecisions/Lendingdecisionsimulator) | [Download TWBX](tableau/workbooks/CreditIQ_Lending_Decisions.twbx) | [Preview](tableau/screenshots/CreditIQ_Lending_Decisions.png) |

Read the [workbook release notes and QA](tableau/workbooks/README.md) for the shipped controls and limitations. Streamlit supports individual demonstrations. Tableau receives only held-out aggregate results. Never upload the project database or model files to Tableau Public. With original private artifacts, run `python audit.py` against the frozen release without retraining.

## Project references

* [Data dictionary and provenance](docs/data.md)
* [Business case, model card and methodology](docs/model-card.md)
* [42 interview questions with answers](docs/interview.md)
* [Exploration](01_credit_risk_eda.ipynb) · [PD evaluation](02_pd_modeling.ipynb) · [Policies](03_lending_decisions.ipynb)

Derived from I. Yeh (2009), [Default of Credit Card Clients](https://doi.org/10.24432/C55S3H), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changes include feature engineering, model fitting and aggregation.

## Dashboard previews

![Executive portfolio](tableau/screenshots/CreditIQ_Executive_Portfolio.png)

![Model intelligence](tableau/screenshots/CreditIQ_Model_Intelligence.png)

![Lending decisions](tableau/screenshots/CreditIQ_Lending_Decisions.png)

## Limitations and responsible use

This is one Taiwan cohort from 2005 with observed repayment histories. It cannot validate new-applicant underwriting, current calibration, fair treatment or compliance. Excluded attributes may have proxies. SHAP describes model behavior, not causes. The loss exercise is a one-month illustration, not an accounting allowance. Use synthetic profiles only.

Before any real use, require a lawful data basis, independent validation, subgroup error and calibration checks, documented human review and appeal, monitoring with matured outcomes and jurisdiction-specific compliance review. Do not automate credit decisions with this demo.

## Future improvements

1. Freeze thresholds on development data and evaluate on a later untouched cohort.
2. Estimate loss severity and exposure from observed recovery and balance histories.
3. Quantify model uncertainty with grouped resampling and evaluate review effects in a controlled study.

[Audit](docs/AUDIT_REPORT.md) · [Upgrade report](docs/UPGRADE_REPORT.md) · [Interview guide](docs/INTERVIEW_PREPARATION.md) · [Project story](docs/PROJECT_STORY.md) · [Career material](docs/CAREER_ASSETS.md)

## Licensing

[MIT](LICENSE) applies to original code. See [attribution and reuse](NOTICE.md) for data and third-party terms.
