# CreditIQ release verification

**GitHub candidate cleared locally with limitations** - 20 December 2026

Target [ujjwalsahu028/CreditIQ](https://github.com/ujjwalsahu028/CreditIQ). This report records pre-push verification. The initial [release audit](RELEASE_AUDIT.md) describes the earlier index and runtime. The working README replaces an empty staged copy. IDE metadata and the unrelated sample notebook remain local.

## Evidence

| Check | Result |
|---|---|
| Python 3.12.10, Windows | pip check clean. Ruff lint and formatting passed on 17 Python files. |
| Full pytest | 11 passed including grouped splits, SQL, saved metrics, API validation, all 12 Streamlit sections and policy parity. One Starlette/AnyIO deprecation warning. |
| Isolated Git index export | 6 passed, 5 private-data tests skipped by design. Streamlit health returned HTTP 200 on loopback. Same local Python environment, no private data or model directory. |
| Runtime | Numeric model parameters and selected aggregates replace runtime pickle reads. All 6,024 calibrated PDs agree within 1e-12. Path-dependent contributions match TreeExplainer for two test examples within test tolerances. |
| Policy | 30 grid/capacity comparisons passed against the original simulator. Hypothetical 20% / 50%, 1,000 reviews, NT$10,000 EAD and 45% LGD yield 3,877 approvals, 1,147 declines including 430 overflow and NT$2,038,273.02 approved ECL on NT$38,770,000 exposure. |
| Tableau | Three TWBX files passed archive, connection, CSV byte, Hyper value, worksheet and layout checks in the working tree and isolated copy. Executive 12 sheets, intelligence 7, lending 12. Nine CSVs contain 58 aggregate rows. Existing PNGs preserved. |
| Privacy | No Gitleaks findings in the staged application copy. Ignored records, model pickles, databases, secrets, caches and IDE files excluded. No raw clients in the numeric scorer. Public segment tables omit sparse groupings. |
| Reproducibility | Python 3.12 Linux x86-64 wheel resolution passed for locked requirements. Git preserves CSV and binary bytes. CI verifies the checkout without training. |
| Notebooks | All 16 code cells compiled with saved execution counts and no saved errors. Two notebooks gained digest guards. No notebook execution or retraining in this release run. |

The private bundle and evaluation SHA-256 values match [the trusted constants](package_runtime.py). Only load local artifacts from a trusted build. See the [independent validation](docs/audit.md) for the historical study and [README](README.md) for metrics and setup.

## Release boundaries

Original code uses [MIT](LICENSE). UCI data and derived tables retain [CC BY 4.0 attribution](NOTICE.md). Treat all workbook data as downloadable. Carry attribution and hypothetical scope into any future listing. Hosted Tableau rendering, Linux execution and Community Cloud operation require separate verification. No cloud deployment is part of this release. FastAPI has no authentication and is intended for local illustrative inputs only.

## Initial commit inventory

~~~text
.gitattributes
.github/workflows/checks.yml
.gitignore
.streamlit/config.toml
01_credit_risk_eda.ipynb
02_pd_modeling.ipynb
03_lending_decisions.ipynb
LICENSE
NOTICE.md
README.md
RELEASE_AUDIT.md
RELEASE_SUMMARY.md
analysis.sql
api.py
app.py
audit.py
docs/audit.md
docs/data.md
docs/interview.md
docs/model-card.md
package_runtime.py
portfolio.py
publish_data.py
pyproject.toml
reports.py
requirements-dev.txt
requirements-lock.txt
requirements.txt
risk.py
runtime.py
scorer.json
tableau/BUILD.md
tableau/README.md
tableau/__init__.py
tableau/authoring/author.py
tableau/authoring/hyperdata.py
tableau/export.py
tableau/exports/behavior_segments.csv
tableau/exports/calibration_data.csv
tableau/exports/credit_portfolio.csv
tableau/exports/feature_importance.csv
tableau/exports/lending_scenarios.csv
tableau/exports/model_performance.csv
tableau/exports/monitoring_summary.csv
tableau/exports/risk_segments.csv
tableau/exports/score_distribution.csv
tableau/screenshots/CreditIQ_Executive_Portfolio.png
tableau/screenshots/CreditIQ_Lending_Decisions.png
tableau/screenshots/CreditIQ_Model_Intelligence.png
tableau/test_export.py
tableau/verify.sql
tableau/verify_workbooks.py
tableau/workbooks/CreditIQ_Executive_Portfolio.twbx
tableau/workbooks/CreditIQ_Lending_Decisions.twbx
tableau/workbooks/CreditIQ_Model_Intelligence.twbx
tableau/workbooks/README.md
test_system.py
train.py
~~~
