> Historical pre-remediation audit. See [release verification](RELEASE_SUMMARY.md) for the current package.

# CreditIQ public release audit

20 December 2026 · Windows · Python 3.12.10 · Working tree before the first commit

**Overall verdict — FAIL for a combined public release.** The model results and offline visualization packages are credible. The current Git index cannot deliver the project, and a clean checkout cannot start the Streamlit demo. Hold publication pending approval. This document is the only requested repository change.

|Channel|Verdict|Release decision|
|---|---|---|
|GitHub|FAIL|Do not commit the current index. Prepare a reviewed, licensed release tree and verify it from a fresh checkout.|
|Tableau Public|WARNING|The local packages pass integrity checks. Complete disclosure and attribution review before approving upload. Hosted rendering remains unverified.|
|Streamlit|FAIL|The startup model is absent from Git. The policy section also depends on a private evaluation file. Provide a safe runtime and test it in isolation.|

PASS means the stated local check succeeded. WARNING indicates a release limitation or unresolved decision. FAIL identifies a blocker for the requested release.

## Evidence dates and release gates

On 20 December the review rechecked the working tree, staged blobs, configuration, links, notebook code and output types, PNGs, TWBX contents and artifact hashes. Tests and the package verifier ran against temporary copies. The nine CSVs retain CRLF line endings. Current ranking and loss values were recalculated directly from the hash-checked test matrix using average ranks for tied scores and mean squared probability error. The three workbook hashes matched the packages previously opened in Tableau Public Desktop 2026.3.

The notebook execution comparison, full independent calibration audit and missing-model Streamlit smoke test below were performed on 19 December. The refresh validated all 16 notebook code cells by parsing them, confirmed consecutive execution counts and 19 saved outputs without error cells, and checked relative inputs. It did not execute new notebook kernels or start a hosted app. Current local tests used the existing trusted artifacts. No model fitting occurred.

Before approval, require a reviewed release index, a clean Linux checkout with passing artifact checks, an owner-selected code license for open-source distribution and a deployment design that excludes private test rows. Tableau can be reviewed separately from the blocked Git and Streamlit releases.

## Findings by area

|#|Area|Result|Evidence|
|---|---|---|---|
|1|Git inventory|FAIL|Unborn master, zero commits, no configured remote or upstream. Eight indexed files, 48 untracked candidates including this report. Three indexed files also differ in the working tree.|
|2|README and architecture|WARNING|Working README has Windows setup, a Linux note, architecture, API example, local commands, UCI credit and limitations. Local Markdown links resolved. The indexed README is zero bytes. The working version lacks a concise results table and mixes training with frozen-artifact verification.|
|3|Notebooks|PASS|All three project notebooks validated as nbformat, parsed as Python, had ordered execution counts, aggregate outputs and project-root paths. See reproduction evidence below.|
|4|Tableau assets|PASS|Three genuine packages, 31 sheets, three dashboards, nine parameters, native Phone layouts and three 1360 × 900 PNGs. Local package checks passed.|
|5|Credentials and personal data|PASS|No credential or applicant-level exposure identified in the examined candidate files, Git index, notebook outputs, screenshots or packaged data. This is a scoped review, not a guarantee.|
|6|Git hygiene, licensing, size and dependencies|WARNING|Private runtime files are ignored, but IDE files are indexed. No root code license or dependency lock. Git normalization changes all nine exported CSV byte streams.|
|7|Streamlit runtime|FAIL|Local dependencies resolve. A Git-only deployment lacks models/credit.joblib at startup and data/test.pkl in the simulator.|
|8|Tableau disclosure|WARNING|Aggregate-only sources and visible hypothetical labels. Public workbooks and underlying data must be treated as downloadable. Include durable attribution and scope on each public listing.|
|9|Tests, lint and CI|PASS|Nine tests passed in 115.70 seconds in an isolated copy, including FastAPI, all 12 local Streamlit sections, SQL reconciliation, split isolation and export checks. One Starlette/AnyIO deprecation warning. Ruff lint and format checks passed on 15 Python files. CI trains and regenerates before testing, so it does not certify the checked-in package snapshot.|
|10|Resume and portfolio claims|PASS|The independent frozen-model audit passed for all five estimators, selection, stored predictions, SHAP and policy calculations. The historical metrics and reference simulation below are suitable with the stated qualifiers.|

## Prioritized recommendations

### P0 — Before any public Git or app release

1. **Correct the proposed commit.** The indexed files are `.idea/.gitignore`, `.idea/CreditIQ — Credit Risk Scoring & Explainable Lending Decisions.iml`, `.idea/inspectionProfiles/Project_Default.xml`, `.idea/inspectionProfiles/profiles_settings.xml`, `.idea/modules.xml`, `.idea/vcs.xml`, `README.md` and `sample.ipynb`. The module, README and sample have unstaged edits. Remove the six IDE entries and obsolete Python 2.7.6 Hello World notebook from the proposed release without deleting local IDE settings. Include the current README, root ignore rules and the intended application, analysis, tests, documentation, notebooks, workflow and Tableau files. Review the complete staged diff, including binary names, before approval. No branch rename is necessary. Configure the intended remote only once authorized.
2. **Keep private data out of deployment.** In `app.py`, `fitted()` calls `api.py:artifact()`, which loads the ignored model unconditionally. `app.py:probabilities()` reads the entire ignored feature, label and score matrix to use one probability column. Keep `data/test.pkl` private. For a public aggregate demo, use the existing calibrated bins and restrict cutoffs to their edges. Omit individual profiles and partially filled review-loss estimates unless backed by a separately controlled service. Alternatively, use a private deployment with read-only, access-controlled artifacts. Do not publicly stage the runtime files to resolve startup.
3. **Define artifact trust.** `api.py`, `app.py`, `audit.py`, `publish_data.py`, `reports.py`, `test_system.py` and notebooks 02/03 load serialized Python objects. Verify approved hashes against a trusted manifest before deserialization, use trusted storage and restrict write access. The audit hashes documented in `docs/audit.md` are useful evidence but are not runtime enforcement. The app has no authentication. Never expose the FastAPI service as an unrestricted real-client endpoint. See [scikit-learn model persistence](https://scikit-learn.org/stable/model_persistence.html) and [Streamlit deployment files](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/file-organization).

### P1 — Before declaring a reproducible open-source release

* **Licensing.** Add a root `LICENSE` after the owner chooses terms for original code. See [GitHub licensing guidance](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository). Keep source and derivative attribution separate. Add a concise notice in `README.md` and `tableau/workbooks/README.md` for redistribution. I. Yeh (2009), [UCI Default of Credit Card Clients](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients), [DOI](https://doi.org/10.24432/C55S3H), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Describe derived features, splits, calibration, aggregation and simulated policies. Dataset licensing alone does not state terms for project code.
* **Cross-platform package checks.** `core.autocrlf=true` and no matching attributes. All nine `tableau/exports/*.csv` files are CRLF. Read-only Git hashing showed that each prospective blob equals its LF-normalized version and differs from the packaged source bytes. `tableau/verify_workbooks.py` compares raw bytes. An LF checkout can fail even with identical values. Prefer a root `.gitattributes` with `tableau/exports/*.csv -text` before initial staging to preserve these verified bytes. Keep TWBX and PNG binary. Alternatively, define one deterministic serialization in `publish_data.py` and the authoring process, or normalize only line endings in the verifier while retaining content checks. Test Windows and Linux checkouts.
* **Dependency isolation.** `requirements.txt` pins top-level packages but combines application, ML, notebook and test tools. Directly used joblib, SciPy, Pydantic and nbformat rely on transitive installation. Declare these explicitly, keep a tested Python 3.12 lock with hashes and separate runtime, development and Tableau dependencies. Hyper API 0.0.27579 is documented separately and installed locally. `pyproject.toml` sets tool targets only. Do a fresh Linux install, dependency advisory scan, memory and cold-start checks before approval.
* **CI integrity.** `.github/workflows/checks.yml` runs `train.py` and `publish_data.py` on push and pull request, replacing test inputs on the runner before tests. It omits package verification, independent audit and format checking. Separate read-only release checks from deliberate training. Verify the submitted packages against submitted CSVs before regeneration. Use an approved private validation environment for artifact-dependent checks. Keep private files and secrets unavailable to untrusted pull requests. Add a regression check for the released workbook hashes, screen assets and default simulator totals.
* **Public disclosure.** For each `tableau/workbooks/CreditIQ_*.twbx`, inspect View Data, all sheets, embedded files and downloadable metadata. Retain UCI attribution, historical context and the hypothetical label in the public description. Check the nine behavior cells against other releases for inference by differencing. No IDs, individual scores or actual financial amounts should be added. [Tableau Public guidance](https://help.tableau.com/current/pro/desktop/en-us/publish_workbooks_tableaupublic.htm) describes public access. After separate publication approval, verify signed-out calculations, downloads, controls and phone layouts before adding live links.

### P2 — Presentation and maintenance

* In `README.md`, lead with verified holdout results and limitations. Separate viewing the packaged dashboards from running the private application and from training. Explain which commands overwrite local exports, notebooks or SQLite. Point first to the actual release notes instead of calling `tableau/BUILD.md` the final guide. In `tableau/README.md`, reconcile the older manual nine-source wording with three separate shipped packages. Keep `docs/audit.md` labeled as a historical snapshot.
* Extend `.gitignore` for Tableau recovery files (*.twbr), standalone Hyper extracts outside approved locations, private key files and credentials. Keep the three intended TWBX files and screenshots visible to Git. Current tested exclusions cover both virtual environments, data, models, SQLite, joblib, pickle, .env files and Streamlit secrets. Ignore rules do not remove existing index entries.
* No large-file migration is needed for current candidates. Largest is `tableau/screenshots/CreditIQ_Model_Intelligence.png` at 153,170 bytes. Avoid automatic Git LFS tracking of small binaries. Never treat LFS as privacy protection.

## Validation evidence

### Privacy boundary and release contents

The refreshed scan covered 56 candidate paths including this report, including current copies of the eight indexed paths, plus the eight staged blobs and decompressed workbook members. Reviewed source, configuration, notebook cells, saved outputs and packaged aggregate columns. Pattern checks for common tokens, key headers, credential assignments, emails and absolute personal paths produced one false positive in the previous report wording about filenames. No credential values or suspicious credential filenames were found in candidate content. No Git commit history exists to scan. This was not an entropy scan, a complete malware review, a dependency vulnerability assessment or a review of third-party environment internals. Repeat a dedicated secret scan on the final staged tree.

Private local files **do exist**. `data/uci.zip` contains original records, `data/credit.sqlite` contains individual derived rows and `data/test.pkl` contains features, outcomes and predictions. `models/credit.joblib` is a private executable serialization. `data/twbqa/` includes development captures, logs, recovery files and staging copies. These are outside the candidate set. Do not distribute a ZIP of the working directory, local IDE state, service logs or environment folders.

### Notebook checks

On 19 December all three executed in independent kernels with a temporary project root on Python 3.12.10. Stored plain-text output representations matched in order. No notebook was saved. A Windows ZMQ event-loop fallback warning did not affect results.

|File|Code cells|Matched outputs|Required inputs|
|---|---:|---:|---|
|01_credit_risk_eda.ipynb|5|7|portfolio.py, analysis.sql, validated UCI archive. SQLite writes stayed in the temporary copy.|
|02_pd_modeling.ipynb|6|8|risk.py, portfolio.py, local joblib and test pickle, calibration_data.csv. Evaluates saved estimators.|
|03_lending_decisions.ipynb|5|4|risk.py, portfolio.py, same private artifacts, lending_scenarios.csv. Displays aggregate policy comparisons.|

Paths resolve from the project root. A GitHub viewer can read saved aggregate outputs. Rerunning 02 and 03 requires trusted artifacts. Each notebook checks for Python 3.12 in its first code cell. The unrelated `sample.ipynb` has Python 2.7.6 metadata and an unexecuted Hello World cell.

### Tableau package integrity

|TWBX under tableau/workbooks/|Sheets|Controls|CSV / Hyper pairs|PNG|
|---|---:|---:|---:|---|
|CreditIQ_Executive_Portfolio.twbx|12|3|3|[Portfolio](tableau/screenshots/CreditIQ_Executive_Portfolio.png)|
|CreditIQ_Model_Intelligence.twbx|7|1|5|[Models](tableau/screenshots/CreditIQ_Model_Intelligence.png)|
|CreditIQ_Lending_Decisions.twbx|12|5|2|[Policy](tableau/screenshots/CreditIQ_Lending_Decisions.png)|

`tableau/verify_workbooks.py` checked ZIP integrity, expected members, relative paths, embedded CSV bytes, Hyper values, worksheet references, control bindings and layout bounds. The nine unique CSVs contain 58 rows. Calibration bins are reused across two workbooks. Each screenshot decoded with no reported extra PNG metadata. This audit relies on the [earlier local rendering and interaction record](tableau/workbooks/README.md) for Tableau 2026.3. No new GUI session, upload, physical-device or hosted test was performed. Verify final signed-out tooltips and mobile layouts after approval. The executive behavior table ranges from 125 to 2,039 clients per behavior cell. Avoid creating finer intersections or joining aggregate sources.

### Runtime and claim validation

The local Python 3.12.10 environment passed pip check. Installed examples include scikit-learn 1.7.2, Streamlit 1.57.0, SHAP 0.49.1 and joblib 1.6.0. The audit ran tests only against copied inputs after checking hashes of the archive, model and test matrix against the previous audit. No training, republishing, model substitution or regeneration of source exports occurred. On 19 December a separate AppTest run with only the application modules, Streamlit configuration and public CSVs reproduced a startup FileNotFoundError for models/credit.joblib. That failure occurs before the private simulator input is accessed. This was a local checkout simulation, not a hosted deployment.

**Resume-safe wording**

> Compared five calibrated models for next-month default using 30,000 historical Taiwanese credit card clients. Selected histogram gradient boosting by validation Brier loss and measured ROC-AUC 0.7795 and Brier loss 0.1389 on 6,024 held-out clients. Built three editable Tableau dashboards and simulated capacity-limited lending policies.

The original sample had 6,636 events (22.12%). The holdout had 1,395 events (23.16%) and mean PD 22.54%. The unrounded test ROC-AUC was 0.7794527411 and Brier loss 0.1388938027. Validation Brier was 0.131759 versus 0.131797 for the forest. Forest achieved slightly higher test AP and F1. At the 50% cutoff, boosting missed 900 events. Do not report AUC as accuracy, imply temporal validation, claim best performance on all metrics or describe public deployment as complete.

**Hypothetical policy** — At approval below 20% PD and direct decline from 50%, 3,877 qualified for approval. The 1,430 middle cases yielded 1,000 reviews and 430 overflow declines. Those 430 are included in 1,147 total declines alongside 717 direct declines. The final counts sum to 6,024. The two-way extract’s 2,147 referrals cover all cases outside approval. At assumed NT$10,000 EAD and 45% LGD, approved exposure was NT$38,770,000 and modeled approved loss was NT$2,038,273.02 (452.94956031442 summed calibrated PD × 10,000 × 0.45). These are simulated amounts, not measured savings, default prevention, actual decisions or compliance evidence.

## Approval boundary

No fixes, staging, commits, branch or remote changes, retraining, deployment or publication were authorized or performed. Reassess the release after the owner approves the proposed fixes, the intended Git index is reviewed and the clean deployment gates pass.
