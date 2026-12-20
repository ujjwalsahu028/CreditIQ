# CreditIQ model card and methodology

## Business case

Explore whether a historical risk ranking can prioritize a limited review queue and how policy changes move volume and hypothetical exposure. Compare the queue with available analyst slots before interpreting simulated loss. Lower approved loss can simply mean less lending. There is no revenue, cost or observed policy counterfactual here.

## Scope

The label is UCI's next-month default indicator. These are existing Taiwanese credit card clients in 2005. This demonstration is unsuitable for individual credit decisions. It does not establish current calibration, causal effects, fairness, profitability, jurisdictional compliance or performance on new applicants. Historical payment data would generally be unavailable for a new account. No temporal validation is possible here.

## Experiment

Use the eight fixed predictors in [data.md](data.md). No target, ID, demographic variable or fitted population statistic enters feature construction. Group exact predictor vectors using a stable Pandas hash. StratifiedGroupKFold with seed 42 assigns ten folds. Use folds 0–5 for training, 6 for calibration, 7 for validation and 8–9 for test. Group sizes can shift realized proportions. Preserve observed prevalence and train without synthetic oversampling or class weights. Distinct IDs with identical histories remain distinct clients. Hash collisions can only group additional profiles together.

* Dummy uses the training prior. Its calibrated constant is a prevalence reference.
* Logistic uses training-only z scores. Slopes describe raw log odds per training standard deviation conditional on other inputs.
* Scorecard adds a fitted log-odds increment for each cutoff met, including both for values over the upper cutoff. Add the fitted intercept once. In feature order, cutoffs are (100000, 300000), (1, 2), (1, 3), (1, 2), (0.3, 0.8), (0.3, 0.8), (0.01, 0.05), (2, 5). These transparent choices are illustrative. No monotonicity constraint.
* Random forest uses 120 trees and minimum leaf size 35. Histogram boosting uses 100 iterations, 12 leaves, learning rate 0.055 and L2 penalty 3.

Freeze each fitted estimator and fit a sigmoid calibrator on the calibration partition. Use the lowest validation Brier score, breaking ties in listed order. Lock the winner before scoring test. Every candidate is evaluated on identical test rows. Never retune from these results. Repeated runs on the same snapshot are reproducibility checks.

Report ROC-AUC, non-interpolated average precision, Brier loss, maximum TPR minus FPR (KS) and the confusion matrix at PD ≥ 50%. Precision is blank with no predicted positives. Recall is sensitivity and F1 the harmonic mean. See [test metrics](../tableau/exports/model_performance.csv). Positive SHAP contributions raise the underlying tree score relative to its baseline. Global importance averages absolute contributions across the holdout. Correlated repayment features can share attribution. Local values are descriptive, never adverse-action reasons.

## Measured snapshot

The 30,000 source records have 6,636 events (22.12%), no missing values and no repeated IDs. Removing ID exposes 35 repeated rows including labels. Eight-feature profiles repeat 823 times. Source default rates are 16.93% at positive utilization through 30% and 30.07% above 100%. This difference is descriptive and may reflect other risk factors.

The fitted run used 17,969 training, 2,995 calibration, 3,012 validation and 6,024 test clients. Validation Brier loss was 0.131759 for histogram boosting versus 0.131797 for the forest. This small difference does not establish statistical superiority.

|Test model|ROC-AUC|AP|Brier|Precision|Recall|F1|KS|
|---|---:|---:|---:|---:|---:|---:|---:|
|Dummy|.5000|.2316|.1780|undefined|0|0|0|
|Logistic|.7410|.5133|.1470|.6697|.2660|.3807|.4026|
|Scorecard|.7625|.5390|.1414|.6878|.3505|.4644|.4235|
|Forest|.7784|.5657|.1396|.6918|.3620|.4753|.4314|
|Boosting|.7795|.5636|.1389|.6904|.3548|.4688|.4286|

On the holdout, mean predicted PD was 22.54% against 23.16% observed. At 50%, boosting identified 495 events, missed 900, flagged 222 non-events and correctly classified 4,407 non-events. This threshold misses most defaults. Latest status, number of late months and limit had the largest mean absolute SHAP values on the base log-odds scale.

## Policy assumptions

The final [Tableau build guide](../tableau/BUILD.md) adds capacity-constrained counts from aligned bins. The unlimited-review comparison described below applies to lending_scenarios.csv alone.

The three-way simulator approves below the low threshold, declines at or above the high threshold and reviews the middle range up to capacity, lowest PD first with stable ties. Excess cases are hypothetically declined. Review capacity refers to this cohort, with no time dimension. Base ECL excludes pending reviews. A separate sensitivity assumes all reviewed cases are funded and their PD-weighted loss drops by an assumed proportional intervention effect. Default settings use 20% and 50%, 1,000 slots, NT$10,000 constant EAD, 45% LGD and 10% relative effect. These are arbitrary scenario values. No client credit limit is interpreted as actual exposure. Tableau shows unlimited review and no declines or intervention. All comparisons assume fixed scores and full take-up for approvals.

At the default illustrative settings, 3,877 cases qualify for approval (64.36%), 1,000 enter review and 1,147 are declined, including 430 overflow cases. Hypothetical approved exposure is NT$38,770,000 with NT$2,038,273 modeled ECL. The matching Tableau threshold has 2,147 referrals. No business savings are inferred.

## Monitoring

The test snapshot is a baseline only. For later cohorts, version the population rules, source hash, fitted artifacts and predictions. Compare feature coverage, risk mix, realized gaps, group calibration, review capacity and outcomes after labels mature. Investigate shifts before reuse. Independent validation, fairness analysis with appropriate data, human oversight and governance are outstanding.
