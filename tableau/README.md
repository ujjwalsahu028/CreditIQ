# CreditIQ | Tableau implementation

**Start with the [three packaged dashboards and QA record](workbooks/README.md).** These are local, editable Tableau workbooks. The older manual designs below and in BUILD.md describe additional action options. No dashboard has been published.

**Use [BUILD.md](BUILD.md) for the final nine-source workbook.** It supersedes the earlier worksheet layout below, adds behavior_segments.csv and reconstructs constrained decision counts from calibration bins. The eight-file staging CLI and unlimited-referral scenario remain available as references. Only publish_data.py produces the complete nine-file release.

## Verified build path

Use Python 3.12 from the root. Run python train.py then python publish_data.py then python -m pytest -q. The integrated exporter re-scores the grouped test partition, verifies saved predictions, computes global SHAP, reconciles metrics using SQL and sklearn, and stages all tables before replacing local CSVs. The original export.py CLI remains a generic staging utility. Its aliases are internal. Use publish_data.py for the named CreditIQ extracts. No dashboard has been published.

Source and terms are in [the data dictionary](../docs/data.md). Include I. Yeh (2009), Default of Credit Card Clients, UCI, DOI 10.24432/C55S3H, CC BY 4.0 and a note that these are derived aggregates in dashboard footers. Only existing clients are represented. The applicants field counts held-out client IDs. Label it ?Test clients?. Do not combine the full EDA snapshot with these results.

Financial assumptions are illustrative NT$10,000 EAD and 45% LGD for next-month default. All unapproved cases are referred with unlimited capacity in this two-way comparison. The Streamlit simulator adds decline and capacity constraints. Review intervention does not enter Tableau ECL.

## Generic staging CLI and prepublication review

1. Locate the actual pipeline, original SQL and model versions. Record snapshot date, eligibility, one applicant per observation, outcome definition, horizon, maturity, exclusions, positive class, split and model hashes in a private release log. Compare distinct applicants and event totals to original SQL. Avoid using a loan count as an applicant count.
2. Audit that the same untouched holdout was excluded from fitting, preprocessing, feature selection, calibration and threshold tuning for every model. Check group overlap, temporal cutoff, prediction-time feature availability and absence of labels, collections and post-decision proxies in predictors. Reproduce sample scores using frozen artifacts and confirm class 1 means default. Join labels only after scoring. Stop if any check fails. A CSV alone cannot establish absence of leakage.
3. Outside the repository prepare a private CSV with columns in order `case_key,default,model_1,model_2`. Use unique arbitrary private keys, binary 0/1 observed outcomes and finite default probabilities in [0,1]. Keep model_1 as the selected model in staging and omit model_2 or append sequential model columns as needed. No train scores or missing rows. Preserve a private alias map. Optional importance input uses exactly the feature_importance header and audited aggregate explanations only.
4. Run from the project root with Python 3.10+ and a fresh private output path. The audit flag records operator intent at invocation only. It performs no model audit.

~~~powershell
.venv/Scripts/python.exe -B tableau/test_export.py
.venv/Scripts/python.exe tableau/export.py C:/private/release01 --holdout C:/private/holdout.csv --audited
~~~

Optional arguments include `--importance C:/private/shap.csv` and paired `--ead 1000 --lgd 0.45` (illustrative currency units and loss fraction only). Omit both financial arguments to leave amounts blank. Without --holdout the exporter makes only templates. It refuses existing destinations. Repeat to a new folder and compare file hashes before release.

5. Verify counts against source SQL and confirm all models share exactly the same keys. The exporter checks unique keys, common complete columns and valid values. It requires at least ten events and ten non-events per occupied primary probability bin and overall. This conservative example rule does not guarantee anonymity. Review cross-table differencing, prior releases, rare groups, feature aliases, inference risk and publication rights. Never connect Public to private inputs. Release only approved aggregates. Do not commit inputs or private staging folders.
6. Reconcile every card at full precision with the outputs and the independent in-memory SQLite query in verify.sql. The query runs per model at the classification cutoff and for each primary policy. Check weighted bin and band totals, model counts, gaps, approved + review = N and exposure and loss per policy. Verify no null is rendered as zero, no duplicate keys, and no hidden raw sheets, tooltips or private metadata. Repeat after publishing. Manual disclosure review and Tableau rendering checks remain pending.

## Data dictionary and relationships

Each name below corresponds to one CSV. Use **eight separate data sources**. Never join or union them. One run represents one fixed holdout and horizon. All sources without a model field refer to the validation winner (model_1 during staging). Model is a shared alias across three sources. Band is shared across segments and scenarios. Lower PD is shared across distribution and calibration. These are logical correspondences only. No date series or temporal drift inference is supported.

|Source|One row per|Fields and derivation|
|---|---|---|
|credit_portfolio|whole holdout|applicants, defaults, pd_sum from primary scores and labels|
|risk_segments|occupied primary band|band, applicants, defaults, pd_sum grouped by PD|
|model_performance|model|model, applicants, defaults, pd_sum, cutoff, precision, recall, roc_auc, average_precision, brier from paired scores and labels|
|score_distribution|occupied fixed PD interval|lower_pd, applicants from primary scores|
|calibration_data|same interval|lower_pd, applicants, defaults, pd_sum from paired observations|
|lending_scenarios|threshold × occupied band|threshold, band, applicants, approved, review, approved_pd_sum, ead, lgd, exposure, ecl from primary scores and optional assumptions|
|feature_importance|model × feature|model, feature, mean_abs_shap from the winning tree on test clients, before sigmoid calibration. Boosting uses log odds and Forest uses probability|
|monitoring_summary|model in this snapshot|model, applicants, defaults, pd_sum, calibration_gap, brier from model totals|

* Text dimensions are model (estimator name), feature (derived predictor name) and band (A below 10%, B from 10% to below 30%, C from 30% through 100%). These proposed bands and cutoffs are illustrative. Use reviewed descriptive aliases in Tableau.
* Whole numbers applicants, defaults, approved and review count people, observed events, hypothetical approvals and referrals respectively. All other fields are decimal numbers. Use discrete numeric dimensions for lower_pd (inclusive lower bound of 10 percentage point bins through 50%, with a pooled final bin [50%,100%]), threshold and cutoff. Missing intervals are empty. PD sums are expected event counts, with approved_pd_sum restricted to approvals.
* Precision, recall, average_precision, lgd, cutoff, lower_pd and threshold are fractions. ROC-AUC and Brier are unitless. Calibration gap is mean PD minus event rate, multiply by 100 for percentage points. Show mean_abs_shap as mean absolute base score contribution without direction. Never combine different output scales.
* EAD is constant exposure per approved applicant in a single declared currency, LGD is constant loss given default. Exposure = approved × EAD. ECL = approved_pd_sum × EAD × LGD for the PD horizon. Assume full take-up, no discounting, no timing adjustments and no exposure for pending reviews. No actual decisions, realized losses or accounting estimates. Blank financial fields mean unavailable. Label currency and horizon before display.

## Workbook construction

Connect via Text File to each populated CSV individually using Data → New Data Source. Check comma delimiter, decimal point, headers and types above. Skip empty sources and hide unavailable charts. Tableau may prettify headers. Rename fields to exact CSV spelling for these calculations. Create each calculation separately in its indicated source.

~~~text
// risk_segments, calibration_data and credit_portfolio
Applicants       = SUM([applicants])
Observed rate    = SUM([defaults]) / SUM([applicants])
Mean PD          = SUM([pd_sum]) / SUM([applicants])

// risk_segments, compute down band across displayed rows
Visible share    = SUM([applicants]) / WINDOW_SUM(SUM([applicants]))

// lending_scenarios
Selected policy  = ROUND([threshold],2) = ROUND([PD threshold],2)
Approval rate    = SUM([approved]) / SUM([applicants])
Expected loss    = SUM([ecl])
Approved exposure = SUM([exposure])
~~~

PD threshold is a workbook Float list parameter with values 0.10, 0.20, 0.30, 0.40, 0.50, default 0.20, formatted percent. Show a single-value dropdown. Filter Selected policy to True on C cards and exposure only. Retain threshold on Detail or Rows for policy comparison and turn off totals. Approve strictly below threshold and send all others for review. Do not sum across policies. EAD and LGD are fixed per run. Show ATTR([ead]) and ATTR([lgd]) in captions if supplied.

Model metrics use one mark per model and MIN of each precalculated field. Disable totals. Predicted default means PD ≥ 0.50 independent of the simulator. Precision = TP / predicted positives (blank if none), recall = TP / observed positives. ROC-AUC counts correctly ordered positive-negative pairs with half credit for ties. Average precision sums precision times recall increment over descending unique scores. Brier is mean squared PD error. Both classes are required. Do not average metrics across groups or infer ranking from histogram bins.

## Dashboard wireframes and sheet mapping

Use tiled vertical containers, light #F5F8FC canvas, white cards, navy #102640 titles, blue #2463CA forecasts and teal #087F78 observed marks. Tableau Book 12 pt body, 18 pt headings, 28 pt KPI values. Use direct labels, zero-based bars and percentage axes. Set desktop range 1000–1440 px wide and create a phone layout in Device Preview with stacked cards, controls first and full-width charts. Test narrow screens and keyboard navigation. Use tooltips with mark dimension, denominator, value, horizon and source or simulation label.

### A · Executive Credit Portfolio

~~~text
[Snapshot and horizon                              Band filter]
[Applicants] [Observed rate] [Mean PD] [Observed defaults]
[Observed rate by band       ] [Applicant mix by band       ]
[Observed defaults and non-defaults by band                 ]
~~~

Use risk_segments throughout. Cards use the common formulas and SUM(defaults). Rows band, Columns Observed rate for bars. For mix use SUM(applicants) with Visible share on Label. For outcome counts stack Measure Values using SUM(defaults) and SUM(applicants) - SUM(defaults), colored by Measure Names. Show multiple-value band filter on all A sheets. Dashboard → Actions → Filter, Select on mix, target cards and outcomes via band, clearing shows all. Keep mix as context and label filtered cards. Validate unfiltered cards against credit_portfolio. See Streamlit for source-population utilization and repayment history. These are omitted here to avoid crossing cohorts.

### B · Credit Risk Model Intelligence

~~~text
[Model × precision | recall | ROC-AUC | AP | Brier | gap*]
[Primary PD histogram             ] [Primary calibration ]
[Primary band counts              ] [Importance by model ]
~~~

Model rows × Measure Names columns, Measure Values text from model_performance. For gap* create (SUM([pd_sum])-SUM([defaults]))/SUM([applicants]) per model and cross-check monitoring_summary. Histogram uses score_distribution lower_pd ascending × SUM(applicants). Calibration uses calibration_data Mean PD on X and Observed rate on Y with lower_pd on Detail, SUM(applicants) in tooltip. Fix both axes to 0–1 and add equality line using a second Y measure Mean PD on synchronized dual axis, line marks ordered by lower_pd and circles for observations. Label line as ideal over displayed range. Use risk_segments band × SUM(applicants) bars. Importance uses feature rows × MIN(mean_abs_shap) descending, model on Rows. Filter action from comparison to importance using selected model field, clear to all. Primary charts stay fixed and explicitly labeled with the winner's name. No demographic subgroup claims. Band outcomes in A describe stratification only.

### C · Lending Decision Simulator

~~~text
[Hypothetical only | PD threshold | EAD | LGD | horizon]
[Approved] [Review] [Approval rate] [Exposure] [ECL]
[Approved exposure by band] [All policies side by side]
~~~

Use lending_scenarios alone. SUM approved and review plus calculated cards above. Use band rows and Approved exposure bars, falling back to approved counts without assumptions. Comparison uses threshold rows and Measure Values columns for approvals, reviews, approval rate and optional ECL. Color selected row by Selected policy. Dashboard → Actions → Change Parameter on Select from comparison, threshold to PD threshold, keep current value on clear. Test each value and ties. Hide financial cards when unavailable and state why.

## Tableau Public and portfolio

1. Complete release gates. Save a local editable workbook in Tableau Public Desktop with only approved CSV extracts. Inspect View Data and downloaded content as if all fields were public.
2. Build all sheets and device layouts above. Test action resets and numbers against CSVs. Save a local packaged backup.
3. After publication approval, use Server → Tableau Public → Save to Tableau Public, sign in, name the visualization and save. Confirm all intended dashboards are accessible. See [Tableau publishing instructions](https://help.tableau.com/current/pro/desktop/en-us/publish_workbooks_tableaupublic.htm).
4. Open Share → Copy Link in a signed-out browser. Check all dashboards, actions, mobile layout, methodology, counts and assumptions again. Only then add that verified link to the project README.
5. Copy Share → Embed Code into the portfolio page HTML block. Include its loader once, use a full-width container and test height at desktop and phone widths. Add a descriptive heading and accessible fallback link to the verified view. Verify the deployed page signed out. Keep Streamlit separate and never send applicant inputs to Tableau.
