# CreditIQ | Credit risk scoring and explainable lending decisions

**[Open the Streamlit app](https://creditiq-eutkrayuazimzbsbdrwuam.streamlit.app/)** | **[Explore the Tableau dashboards](#tableau-business-intelligence)**

Start with **Portfolio** for the test cohort, try the synthetic example in **Profile lab**, then explore review capacity in **Policy simulator**. On a phone, close the sidebar after selecting a section.

How many existing cardholders would fall into manual review under a proposed risk policy? CreditIQ estimates next-month default probability (PD), compares five models and measures how limited review capacity affects hypothetical decisions.

**Scope** ? One Taiwan credit card cohort from 2005. This historical study cannot establish current performance, fair treatment, causal effects or suitability for underwriting. Use synthetic examples only.

## Evidence

[UCI 350](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients) contains 30,000 clients and 6,636 defaults. Eight predictors summarize limits, utilization, payments and repayment history. ID, demographics and the next-month outcome are excluded. Identical predictor profiles stay in one partition. Training uses 17,969 clients, sigmoid calibration 2,995 and model selection 3,012. The held-out 6,024 include 1,395 defaults (23.16%). Mean calibrated PD is 22.54%.

| Test model | ROC-AUC | Average precision | Brier ? |
|---|---:|---:|---:|
| Dummy | 0.5000 | 0.2316 | 0.1780 |
| Logistic regression | 0.7410 | 0.5133 | 0.1470 |
| Additive scorecard | 0.7625 | 0.5390 | 0.1414 |
| Random forest | 0.7784 | 0.5657 | 0.1396 |
| **HistGradientBoosting** | **0.7795** | **0.5636** | **0.1389** |

HistGradientBoosting won on validation Brier loss. At 50% PD its test precision was 0.6904, recall 0.3548 and F1 0.4688. Random forest scored slightly higher on test average precision and F1. Local path-dependent SHAP values explain the tree margin before sigmoid calibration. Global importance summarizes absolute contributions.

## Hypothetical lending policy

Approve below 20% PD. Route 20% to below 50% to review, lowest risk first. Decline at 50% or above. With 1,000 slots the result is **3,877 approvals, 1,000 reviews and 1,147 declines**. Declines include 717 direct and 430 overflow cases. At NT$10,000 assumed exposure per approval and 45% loss given default, exposure totals NT$38,770,000. Summed approved PD ? exposure per account ? loss fraction gives **NT$2,038,273.02** expected loss. No realized savings or review benefit is claimed.

## Streamlit Community Cloud

The public demo runs [app.py](app.py) from `main`. To reproduce the deployment, select Python 3.12 in Advanced settings and use the root [requirements.txt](requirements.txt). Keep [scorer.json](scorer.json) and the [aggregate exports](tableau/exports) in their current locations. No secrets, private evaluation files or separate API server are required.

## Run the frozen demo locally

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
ruff check .
ruff format --check .
python tableau/verify_workbooks.py
~~~

The lock resolves [development requirements](requirements-dev.txt) for Python 3.12. CI checks the frozen checkout. Tests requiring private files skip on a fresh clone. See [release evidence](RELEASE_SUMMARY.md) and the [independent audit](docs/audit.md) for the pass with limitations.

For separate **research reproduction** use an isolated copy. Run `python train.py`, verify SHA-256 for your own freshly generated models/credit.joblib and data/test.pkl and set MODEL_HASH and TEST_HASH in your isolated package_runtime.py if different, then run `python publish_data.py` and `python reports.py` only to regenerate research artifacts. Training downloads the [original ZIP](https://archive.ics.uci.edu/static/public/350/default+of+credit+card+clients.zip) or reads data/uci.zip. These steps overwrite local results. Notebooks include saved outputs and run from the root. Modeling and policy notebooks require trusted local artifacts. Never unpickle files from third parties. A rebuild can have different serialization hashes. Frozen tests and package_runtime.py intentionally reject unreviewed replacements.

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

## Licensing

[MIT](LICENSE) applies to original code. See [attribution and reuse](NOTICE.md) for data and third-party terms.
