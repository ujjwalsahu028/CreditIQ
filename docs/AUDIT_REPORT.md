# CreditIQ audit before upgrade
Baseline 6495a78 · Python 3.12 · Windows

## What to keep
The 12 Streamlit views and optional FastAPI routes share a digest-checked numeric scorer. The public app needs neither raw records nor pickle. Three executed research notebooks cover exploration, scoring and queues. Twelve SQLite summaries reconcile with pandas. Nine aggregate CSVs and three Tableau packages separate publication from the local research files. The existing audit, model card and release notes describe the original frozen build.

## Data and evaluation
[I-Cheng Yeh, UCI 350](https://doi.org/10.24432/C55S3H) allows attributed reuse under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Preserve NOTICE and describe transformations. The loader checks the ZIP digest, dimensions, nulls, IDs, history, positive limits and binary target. Demographic fields and IDs are excluded. Retain unusual negative statements and over-limit ratios for inspection. Positive status is an operational indicator, not an independently verified delinquency definition. Repeated rows without IDs need not represent the same person.

Eight predictors use only contemporaneous and prior account data. Seed 42 stratified group folds reserve six folds for fitting, one for sigmoid calibration, one for validation and two for testing. Identical engineered profiles stay together. This is one grouped split, not ten independent performance estimates. Scaling lives inside the logistic pipeline. Fixed candidate settings, natural prevalence and validation Brier selection avoid a test-based parameter search. Full-source EDA includes outcomes, so keep it descriptive. Prior exposure to this snapshot limits claims about future revisions. No temporal or external validation is possible here.

## Priority findings
1. The policy page gives counts and ECL without approved default rates or observed errors. A partial review bin hides which accounts defaulted. Bound declined non-defaults using the known queue order. Do not infer within-bin labels or use outcomes to route people.
2. The runtime accepts fractional slots and non-finite exposure. The API permits one positive month where today's positive code differs from the maximum, which would require a second positive month. Test these boundaries and validate calibration inputs.
3. The original tests compare private scores with exports but skip parts on clean clones. Training and notebook generation write local artifacts. Add an isolated reproduction path and public checks that do not unpickle files. Keep the frozen checksums.
4. The README has damaged mathematical symbols and buries the comparison between model ranking and review capacity. Show an explicit decision example, a counterexample and sensitivity to loss assumptions. Explain PD, error denominators and calibration in the app.
5. CI covers Python 3.12 and workbooks, not hosted uptime. Paths assume a repository-root launch. The API has no authentication. Keep it local. Synthetic inputs only. Excluding demographics cannot establish fairness. Require independent validation, privacy and legal review, appeal and human oversight before any real use.

## Scope
Reviewed tracked tree, CI, dependency pins, theme, SQL, Python workflows, test assertions, notebook source and published tables. The ignored sample notebook is unrelated. Preserve both policy engines because the research path orders individual scores while the public path has aggregates. Tableau's two-way scenario is separate from Streamlit's capacity rule. See [upgrade checks](UPGRADE_REPORT.md) for execution results and outstanding work.
