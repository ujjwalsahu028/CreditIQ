# CreditIQ | Tableau workbook release

**Ready for local portfolio review.** Three offline, editable packages. No publication, upload or live visualization URL. Open the downloaded TWBX in Tableau Public Desktop. Each workbook has one dashboard, a 1360 × 900 desktop layout and a stacked Phone layout. Click a worksheet tab to inspect its shelves or edit a calculation. There is no need to run Python to view the dashboards.

|Workbook|Sheets|Data from ../exports|Capture|
|---|---:|---|---|
|[Executive portfolio](CreditIQ_Executive_Portfolio.twbx)|12|credit_portfolio, risk_segments, behavior_segments|[PNG](../screenshots/CreditIQ_Executive_Portfolio.png)|
|[Model intelligence](CreditIQ_Model_Intelligence.twbx)|7|model_performance, score_distribution, calibration_data, monitoring_summary, feature_importance|[PNG](../screenshots/CreditIQ_Model_Intelligence.png)|
|[Lending decisions](CreditIQ_Lending_Decisions.twbx)|12|calibration_data, lending_scenarios|[PNG](../screenshots/CreditIQ_Lending_Decisions.png)|

## Architecture and data limits

Each archive contains one Tableau XML workbook and matching Data/*.csv and Data/Extracts/*.hyper pairs. Only the nine audited aggregate CSVs were used. Calibration bins occur in two packages. No physical joins, raw client rows, model binaries, database, credentials or external server connections are required. [Field dictionary](../BUILD.md#connection-and-privacy-contract). Never sum across policy cutoffs or model rows.

These packages use native parameter controls. Select values from the dropdowns or type numbers into the numeric controls. Use Tableau's Revert command or reopen the original unsaved package to reset all controls. Hover over marks for details and select marks for standard Tableau highlighting. No custom URL, cross-dashboard navigation, click-to-filter actions, one-click reset button or dynamic worksheet titles are embedded. The earlier [manual design](../BUILD.md) describes optional action recipes and differs from the shipped parameter implementation.

### Executive portfolio

The four reference KPIs use credit_portfolio only. They stay fixed at 6,024 clients, 1,395 defaults, 23.16% observed and 22.54% predicted. Rates divide summed defaults or summed PD by summed clients.

* **Risk band** selects All, A below 10%, B from 10% to below 30%, or C at least 30%. It filters client volume and observed and predicted rate charts together. C returns 1,356 clients, 54.87% observed and 52.63% predicted.
* **Utilization** and **Months late** filter the two selection KPIs, utilization volume, repayment rate and behavioral heatmap together. Usage is the latest signed statement divided by the credit limit. Cutoffs are ≤30%, (30%,70%] and >70%. Delay counts positive statuses over six months. Above 70% and 2+ late months selects 491 clients with 265 defaults (53.97%).
* These selections cannot be intersected with band membership because the published sources are separate marginals. No unobserved combination is imputed.

### Model intelligence

**Ranking metric** changes the five-model bar comparison across ROC-AUC, Average Precision, Brier, precision, recall and F1. Two adjacent text panels show the six metrics together. F1 is 2PR/(P+R) when recall is positive, otherwise zero for these data. Dummy precision is undefined with no predicted positives. Use lower values for Brier.

HistGradientBoosting was selected before testing using validation Brier. Test AUC .7795, AP .5636, Brier .1389 and F1 .4688. Forest achieved higher test AP (.5657) and F1 (.4753). Threshold metrics use 50%. The gap chart shows 100 × (mean PD − observed fraction) in percentage points.

The distribution and reliability views always represent Boosting. PD intervals are discrete categories with a pooled 50–100% tail. Reliability uses six points with mean PD on X and event rate on Y. Hover to inspect interval and count. Compare the coordinates numerically. There is no fitted line or equality overlay. Global SHAP uses mean absolute contributions to the underlying margin before sigmoid calibration. It does not describe direction or individual decisions.

### Lending decision simulator

All policies and financial values are hypothetical. Input thresholds are percentages, not fractions. All supported cutoffs coincide with published bins.

|Parameter|Values|Default|
|---|---|---:|
|Approve below|10, 20, 30, 40|20|
|Decline from|40, 50|50|
|Review capacity|0–6,024 whole slots|1,000|
|EAD|1–1,000,000 whole NT$|10,000|
|LGD|0–100 whole percent|45|

A client below the low cutoff qualifies for approval. A client at or above the high cutoff is directly declined. The remaining queue is capped at the available slots. Equal cutoffs at 40% explicitly bypass review. This edge case is a Tableau extension. The Python demo requires distinct cutoffs. The bottom row independently compares five approval-only scenarios including 50%, with no manual capacity adjustment. Referrals are all clients outside approval, not final manual reviews.

* Default queue 1,430, direct declines 717, reviews 1,000, overflow 430. Total declined = 717 + 430 = 1,147. Balance = 3,877 + 1,000 + 1,147 = 6,024. Never add overflow again.
* Exposure = 3,877 × NT$10,000 = NT$38,770,000. Approved ECL = 452.94956031442 summed calibrated PD × NT$10,000 × 45% = NT$2,038,273.02. Capacity affects routing only. No ECL is allocated to pending or declined cases.
* The counts agree with lowest-PD-first review. These aggregate bins cannot identify individuals, break ties or value a partially reviewed bin. No intervention savings are claimed.

## Validation record

On Windows, all three local packages opened and rendered in Tableau Public Desktop 2026.3.0 build 20263.26.1022.1645. No connected local authoring API was available. The [official schema repository](https://github.com/tableau/tableau-document-schemas) informed XML development. A modern schema trial passed structural checks but the installed reader rejected it. The delivered files use a compatible legacy workbook dialect (18.1) plus actual [Tableau Hyper API](https://www.tableau.com/developer/tools/hyper-api) extracts. Acceptance relied on the installed Tableau reader and actual renders, not a 26.3 XSD compliance claim. Other releases and hosted rendering remain untested.

Desktop screenshots are actual PrintWindow captures of the workbook canvas. The local display was smaller than the dashboard, so two overlapping viewport captures were aligned at their original pixel coordinates and cropped to the 1360 × 900 canvas. The central overlaps matched pixel for pixel. No charts or data were redrawn. An editor selection handle can appear at the top. The native phone layout was inspected in Desktop, not on a physical phone. Long labels, native axis spacing, mark colors, automatic label suppression and scrolling depend on the device and Tableau preferences.

Changed all nine controls during local testing. Verified C and the behavior slice above. Selecting F1 showed Boosting .4688 and Forest .4753. Raising review capacity to 1,001 moved one decline to review. A second simulator check with 10% / 40%, 1,001 slots, EAD NT$10,001 and LGD 46% returned 1,558 approvals, 1,001 reviews, 3,465 declines including 2,550 overflow, NT$15,581,558 exposure and NT$493,870.75 ECL. These are spot checks, not exhaustive GUI coverage.

The CreditIQ audit and all nine existing tests passed. SHA-256 checks matched the pre-authoring values of the trained artifact, private test matrix, training and simulator code and nine verified CSVs. No models were fitted. The [package verifier](../verify_workbooks.py) checks exact archive members, relative paths, embedded CSV bytes, Hyper names, types of returned values and row equivalence, sheet references, parameter bindings and desktop/phone layouts. It does not emulate Tableau's calculation engine.

## Reproduce without training

Run from the project root. Install the Hyper dependency only for local package verification or authoring.

~~~powershell
.venv312/Scripts/python.exe -m pip install tableauhyperapi==0.0.27579
.venv312/Scripts/python.exe tableau/verify_workbooks.py
.venv312/Scripts/python.exe audit.py
.venv312/Scripts/python.exe -m pytest -q
~~~

Optional rebuilding uses the nine existing CSVs. Run hyperdata.py first, then author.py. Both write only to the ignored data/twbqa staging area. Open new candidates in Tableau and repeat the checks before replacing released packages. Hyper and ZIP timestamps may change binary hashes.

~~~powershell
.venv312/Scripts/python.exe tableau/authoring/hyperdata.py
.venv312/Scripts/python.exe tableau/authoring/author.py
~~~

## Troubleshooting and release checklist

* Download the actual binary from GitHub. Do not open the HTML preview or unpack only the TWB. Use Tableau Public Desktop 2026.3 if a different reader reports compatibility errors.
* If data is missing, run the verifier, download a fresh copy or regenerate from approved exports. Never reconnect to data/test.pkl, credit.sqlite, raw spreadsheets or a personal file share.
* For a small screen select Phone in Device Preview or use presentation mode. A fixed desktop dashboard can scroll in the authoring window. Hover when a bar label is suppressed.
* Before public sharing, inspect workbook data and hidden content, check cell sizes and previous releases for differencing, confirm the aggregate-only file list and retain the credit below. Assume anyone can download all embedded data. Do not include private application artifacts in a release.
* Obtain approval before uploading. After approval, open each reviewed package, choose Server → Tableau Public → Save to Tableau Public, sign in and publish. Inspect all controls and layouts signed out, compare the reference values again, and verify downloadable contents. Only then add verified URLs or use Share → Embed Code in the portfolio. See [Tableau Public publishing guidance](https://help.tableau.com/current/pro/desktop/en-us/publish_workbooks_tableaupublic.htm).

Data credit: I. Yeh (2009), [Default of Credit Card Clients](https://doi.org/10.24432/C55S3H), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Derived behavioral features, calibrated predictions, aggregates and hypothetical scenarios. Historical existing-account analysis only.
