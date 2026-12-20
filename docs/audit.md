# CreditIQ independent validation | 19 December 2026

**Subsequent workbook release.** The audit below records the earlier pre-authoring state. See [Tableau release QA](../tableau/workbooks/README.md) for the three later packages opened and tested locally.

**PASS WITH LIMITATIONS** for historical demonstration and manual Tableau development. No evidence requiring model retraining. This is not production sign-off. No retraining, publication, deployment, commit or push took place.

## Evidence and reproducibility

The audit inspected the original ZIP/XLS, feature pipeline, split and training code, fitted classifiers, saved evaluation matrix, inference code, tests, executed notebook outputs, SQL, model card and public CSVs. [audit.py](../audit.py) independently reconstructs the eight features, reproduces grouped folds using the pinned sklearn splitter, checks fitted calibrators without fitting, derives ranking metrics using average ranks and tied score groups, and checks confusion counts, SHAP and policy assignments. It uses the same libraries and data as the original project. This is a computational review, not external population validation. Unsigned files cannot establish a complete historical chain of custody.

SHA-256 for this run

* UCI ZIP `56c885f84457f6680f8438f02bfcdac9579323d8a94465ee5f26e32baa727602`
* credit.joblib `E9E6C55C94CF20119E26C7F3EE838C24BC8653F2D5F9E880F7727A4379612EED`
* test.pkl `4EE8DB0043442637EDE9F7A86098D6487D4E00221A895C8EACDD7538418D8A2B`

## Data and leakage

[I. Yeh, Default of Credit Card Clients, UCI, DOI 10.24432/C55S3H](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The pinned spreadsheet contains 30,000 distinct client IDs, 25 columns, no missing entries, 6,636 next-month defaults (22.12%) and 23,364 non-events. The title of the binary label is “default payment next month”, 1 indicating default. Thirty-five repeated records excluding ID and 823 repeated predictor profiles are retained as distinct clients. The source lacks a second customer linkage key.

|Partition|Clients|Events|Purpose|
|---|---:|---:|---|
|Training|17,969|3,925|Estimator fitting and scaling|
|Calibration|2,995|673|Sigmoid mapping only|
|Validation|3,012|643|Minimum Brier selection|
|Test|6,024|1,395|Held-out reporting|

Every client was assigned exactly once. No exact predictor vector crossed a fold. The test features and labels reconstructed from XLS matched the private evaluation file. Stratification uses labels for allocation. No target was found in predictor calculations. Standardization matched training-only means. The latest status, worst status, number of positive statuses, payment and bill ratios and active payment count use April–September 2005 history. The credit limit is the snapshot limit. ID, demographics and next-month outcome are excluded. Scoring assumes all six statements, payments and statuses have closed before prediction. Individual posting times and limit-change times cannot be independently verified. This is existing-account risk, not origination scoring. There is no temporal or geographic holdout. Full-population EDA is descriptive, and the history of human feature decisions cannot be reconstructed from code alone.

## Calibration, model selection and results

All five serialized models contain one sigmoid calibrator around a frozen base estimator. The pipeline fits each base on training rows and calibrates on separate rows. The smoothed Platt likelihood gradients on reconstructed calibration data were below 1.4 × 10⁻⁹ in absolute mean for both slope and intercept. Explicit sigmoid reconstruction matched saved and live probabilities. Dummy has a fitted constant mapping, with no discriminatory value. Calibration here describes the fitted method. It does not imply perfect reliability or improvement over an uncalibrated estimator.

|Model|Validation Brier|Test Brier|AUC|AP|Precision|Recall|F1|KS|TN / FP / FN / TP|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
|Dummy|.168032|.177994|.500000|.231574|undefined|0|0|0|4629 / 0 / 1395 / 0|
|Logistic|.138447|.146954|.740981|.513263|.669675|.265950|.380708|.402617|4446 / 183 / 1024 / 371|
|Scorecard|.135142|.141441|.762462|.538991|.687764|.350538|.464387|.423485|4407 / 222 / 906 / 489|
|Forest|.131797|.139606|.778381|.565727|.691781|.362007|.475294|.431381|4404 / 225 / 890 / 505|
|Boosting|.131759|.138894|.779453|.563594|.690377|.354839|.468750|.428611|4407 / 222 / 900 / 495|

Boosting was locked before test scoring. The validation Brier advantage over Forest was only 0.0000379. Avoid superiority claims. The forest had slightly higher test AP and F1. Classification uses calibrated PD ≥50%. Boosting missed 900 of 1,395 events. Observed 23.1574% versus predicted 22.5447% gives a −0.6127 percentage point gap. Risk bands A/B/C contain 1,558 / 3,110 / 1,356 clients and 107 / 544 / 744 events.

The eight SHAP contributions plus expected value reproduced every underlying boosting decision margin. All eight exported mean absolute values matched. Three local explanations were compared elementwise to the batch explainer. SHAP values describe pre-calibration log odds, not additive percentage-point changes in final PD. The leading features were latest status, late months and credit limit. Correlated variables and absent counterfactual evidence preclude causal interpretation.

## Lending reconciliation

The following quantities use the selected calibrated test PD, with hypothetical EAD NT$10,000 and LGD 45%. No realized financial outcome is inferred.

|Exclusive stage or quantity|Verified value|
|---|---:|
|PD <20%, approve|3,877|
|20% ≤ PD <50%, candidates for review|1,430|
|PD ≥50%, direct decline|717|
|First 1,000 candidates by ascending PD, stable input order on ties|1,000|
|Remaining candidates → overflow decline|430|
|Total declines, 717 + 430|1,147|
|Final assignments, 3,877 + 1,000 + 1,147|6,024|
|Approval fraction|64.36%|
|Approved exposure, 3,877 × NT$10,000|NT$38,770,000|
|Approved PD sum|452.94956031442|
|Approved ECL, PD sum × NT$10,000 × 0.45|NT$2,038,273.02|

The queue is an intermediate count. Overflow is a subset of declines. Neither is additive to final assignments. No approved ECL is assigned to reviews or declines. The separately displayed review-if-funded sensitivity assumes a 10% relative intervention effect and all reviewed clients funded, giving NT$1,049,083.33. It is excluded from the main result. The ranking policy favors lower-risk queued cases. Its merits and tie-breaking fairness have not been validated.

## Tableau readiness

The original 49 rows reconciled to private test data across eight separate sources. They support model ranking, marginal bands, reliability and approval scenarios. They cannot recover arbitrary segment combinations, individual queue severity or time trends. The original 20% threshold has 2,147 referrals including 717 direct declines under the three-way rule. Labeling these referrals as final manual reviews would be incorrect.

The ninth source adds nine mutually exclusive utilization × delay groups. It rejects sparse cells, missing coverage and small outcome classes. All nine files have zero duplicate rows. The only null is undefined Dummy precision. All 58 rows are aggregates. Do not sum across sources, models or scenarios. Public extracts omit IDs, demographics, individual scores and raw amounts. Disclosure review remains necessary before release, including comparison against previous extracts. A three-way breakdown was withheld because one cell had only two defaults.

Aggregate policy calculations using the six PD bins matched the individual simulator for 35 threshold/capacity combinations. The bins support only aligned cutoffs. They cannot support exact review-if-funded loss for partially selected bins. See [BUILD.md](../tableau/BUILD.md) for field types, worksheets, filters, actions, parameters, tooltips, privacy limits, design and validation checks. Tableau Public 2026.3 is installed. No connected supported authoring interface was available. There is no verified workbook or live dashboard. Formula emulation is not a Tableau rendering test.

## QA, fixes and gaps

* Fixed a Streamlit control inconsistency. The risk-band selection now filters both the table and chart and handles an empty selection.
* Extended regression tests for utilization and repayment selectors, risk-band selection, profile form success and rejection, capacity, threshold and LGD changes, and independent behavior cell reconstruction. FastAPI TestClient exercised health, inference, bounds, inconsistent history and extra-field rejection. Streamlit AppTest visited all 12 sections. API and UI agreed for the example input. No browser pixel, load or external network tests ran.
* All three notebooks executed from their saved cells in a temporary copy using Python 3.12.10. Their 7, 8 and 4 captured text outputs matched respectively. The modeling notebook evaluates saved models. It does not repeat training. Windows emitted a nonfatal ZMQ event-loop fallback warning.
* Nine tests passed under coverage in 136.15 s. Statement coverage was 383 of 459 (83%) for measured modules. API and app 100%, portfolio 91%, risk 87%, tableau.export 81%, publish_data 29%. train.py was never imported by these tests and is excluded from that percentage. Audit, report generation and workflow execution are not represented either. No branch coverage claim. Starlette raised an AnyIO deprecation warning. Ruff check and format check passed, and pip check found no broken requirements. The existing environment was used. No clean-room installation or hosted CI run was verified.
* Tests for this frozen snapshot assume Boosting, specific cohort counts and a selected band. If a future approved release changes those expectations, revalidate the release contract. Tree SHAP export assumes a tree winner. Model and pickle files require trusted provenance. The current CI workflow trains on push or pull request. Do not use it as a frozen-release audit.

## Exact next steps

1. From the repository root, select .venv312 in PyCharm. Preserve the trusted private artifact files and original data outside public packaging. Verify their hashes above. Recheck with these PowerShell commands, which do not fit models. The tests refresh the local analysis SQLite table.

~~~powershell
.venv312/Scripts/python.exe -m pip check
.venv312/Scripts/python.exe audit.py
.venv312/Scripts/python.exe -m coverage run --source=api,app,risk,portfolio,publish_data,tableau.export,train -m pytest -q
.venv312/Scripts/python.exe -m coverage report -m
.venv312/Scripts/ruff.exe check .
.venv312/Scripts/ruff.exe format --check .
~~~

2. Use the existing nine CSVs. To deliberately regenerate them from the same trusted artifacts, run `.venv312/Scripts/python.exe publish_data.py` and repeat the checks. That command replaces CSVs locally.
3. For private review, launch `.venv312/Scripts/python.exe -m streamlit run app.py --server.address 127.0.0.1` and separately `.venv312/Scripts/python.exe -m uvicorn api:app --host 127.0.0.1 --port 8000`. Review all pages in a browser and verify /health and /docs. These applications have no built-in production authentication.
4. Build the local workbook using BUILD.md. Test all worksheet defaults, action resets, phone layouts, parameter boundaries and downloaded data visibility. Retain an editable local copy. Obtain disclosure and publication approval before any external upload.
5. After approval only, publish via Tableau Public, check all three dashboards signed out and verify the actual URL before embedding. For app deployment first require authentication, TLS, restricted artifact access, input and log minimization, monitoring and a tested rollback. Any real lending use requires separate independent validation on contemporary mature cohorts and policy, fairness and governance review.
