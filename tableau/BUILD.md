# CreditIQ | Tableau Public build specification

This is the original manual design specification. For the three implemented workbooks, tested interactions and differences from this design, use the [release guide](workbooks/README.md). The optional action and worksheet recipes below describe manual enhancements.

## Connection and privacy contract

Open Tableau Public Desktop. Connect to each listed CSV under exports via **Text file**, then **Data → New Data Source** for the next file. Keep independent logical sources with no joins, relationships, blending or unions. Use UTF-8, comma, decimal point, first row headers. Rename fields to exact CSV spelling. All nine sources use the same 6,024 held-out UCI clients with 1,395 observed events. Model rows repeat that cohort once per estimator. All other sources refer to calibrated Boosting except SHAP, which describes its underlying uncalibrated tree margin. No dates, direct identifiers, demographic fields or applicant records are exported. Counts are clients, not applications or transactions.

Type codes below are I whole number, R decimal and S string. Use numerical fields as continuous measures except threshold, cutoff and lower_pd, which are discrete decimal dimensions. All S fields are dimensions. Percent fields store fractions. pd_sum is a sum of probabilities, not a rate. NT$ amounts use zero decimal display. Blank precision means undefined. Every row below lists all fields. The filter column identifies only valid within-source selections.

|Source and rows|Grain and columns|Worksheet / filters|Disclosure consideration and missing dimensions|
|---|---|---|---|
|P credit_portfolio.csv · 1|test cohort · I applicants, defaults · R pd_sum|A0 / none|Aggregate reference only. No segments or trend|
|R risk_segments.csv · 3|PD band · S band · I applicants, defaults · R pd_sum|A1–A2 / band|Smallest band 1,356. No utilization or delay intersections|
|M model_performance.csv · 5|estimator · S model · I applicants, defaults · R pd_sum, cutoff, precision, recall, roc_auc, average_precision, brier|B1 / model|Repeated population. No subgroup or alternative cutoffs|
|D score_distribution.csv · 6|PD bin · R lower_pd · I applicants|B2 / lower_pd|Pooled tails. No raw scores or model dimension|
|K calibration_data.csv · 6|PD bin · R lower_pd, pd_sum · I applicants, defaults|B3, C1–C3 / lower_pd only on B3|Smallest bin 198. No within-bin scores or exact percentiles|
|L lending_scenarios.csv · 15|threshold × band · R threshold, approved_pd_sum, ead, lgd, exposure, ecl · S band · I applicants, approved, review|C4–C5 / threshold, band only on C4|Repeated populations and overlapping scenarios. Review includes all referrals. No final decline or capacity field|
|F feature_importance.csv · 8|winner × predictor · S model, feature · R mean_abs_shap|B4 / feature|Aggregate margin magnitude. No direction, local explanations or other model importances|
|G monitoring_summary.csv · 5|estimator snapshot · S model · I applicants, defaults · R pd_sum, calibration_gap, brier|B5 / model|No repeated dates. Cannot estimate drift|
|H behavior_segments.csv · 9|utilization × positive-status months · S util_group, delay_group · I applicants, defaults · R pd_sum|A3–A5 / both dimensions|Minimum 125 clients and 42 events. No band, age or model filter|

H uses the latest signed statement divided by limit, cut at ≤30%, (30%,70%] and >70%, and 0, 1 or ≥2 positive status months among six. Its generator rejects any cell under 50 clients, 10 events or 10 non-events and omits the entire release on failure. Keep H separate from R. Combining those dimensions in source data produces a 17-client cell with two events. Never infer such cells by joining marginals. Review future releases for differencing. These controls do not guarantee anonymity.

## Display system and shared setup

Use tiled containers, 1360 × 900 desktop with range 1100–1600 wide, 24 px margins, 16 px gutters and 12 px padding. Create a separate phone layout, one column, controls followed by cards and charts. Use navy #0B1930 canvas, #142944 cards, #F5FAFF labels, #BDD0E7 secondary text, #69B5FF predictions and #45D5BC observed. Use #FFC278 for overflow and label it directly. Tableau Book 12 pt labels, 16 pt section heads, 28 pt KPIs. Avoid color-only distinctions. Use count labels, line styles, zero-based bars and common percentage scales. Tooltips must show counts and cohort context. No applicant-level drill-through.

Use the following fields independently in each indicated source. Text before = is the field name. Insert Measure Names and Measure Values from Tableau when indicated. Add one KPI worksheet per listed measure in a card group. All cards have empty Columns and Rows, Text marks with the named aggregate on Label, and the specified tooltip. Omit totals across models and thresholds.

~~~text
// P, R, H, K
N = SUM([applicants])
Events = SUM([defaults])
Observed = SUM([defaults])/SUM([applicants])
Predicted = SUM([pd_sum])/SUM([applicants])
// R
Share = SUM([applicants])/WINDOW_SUM(SUM([applicants]))
// D and K, discrete label sorted by lower_pd ascending
Interval = IF [lower_pd]>=0.5 THEN "50–100%" ELSE STR(INT(ROUND(100*[lower_pd],0)))+"–<"+STR(INT(ROUND(100*[lower_pd],0))+10)+"%" END
// K
Ideal = SUM([pd_sum])/SUM([applicants])
// G
Gap pp = 100*MIN([calibration_gap])
~~~

R bands are A below 10%, B from 10% to below 30%, C at least 30%. Keep fixed context visible when filters apply locally. Tableau tooltips below use field names as placeholders. Insert them using the Tooltip editor and add missing fields to Detail. Use two decimals for rates and four for model metrics.

## A · Executive Credit Portfolio

~~~text
[ A0 full cohort cards                                 ]
[ A1 risk mix              | A2 observed vs predicted ]
[ H controls and A3 selected behavior cards             ]
[ A4 utilization / delays  | A5 selected behavior rates ]
~~~

|Sheet and source|Columns / Rows / marks|Filters, parameters and actions|Tooltip / default and acceptance test|
|---|---|---|---|
|A0 P|Cards N, Events, Observed, Predicted|None. Always full cohort|Test clients, events, observed, mean PD. Expect 6,024 / 1,395 / 23.16% / 22.54%. Never changes on selection|
|A1 R|SUM(applicants) / band / horizontal Bar, Share on Label computed Table Down|All bands. Select → A2 by band, clear shows all|Band, N, share, events. Counts A 1,558, B 3,110, C 1,356. Shares sum to 100% before rounding|
|A2 R|Measure Values / band then Measure Names / Bar, color by Measure Names|Only Observed and Predicted. A1 target|Band, N, Events, Observed, Predicted. C gives 744 / 1,356 observed and 713.6502 / 1,356 predicted|
|A3 H|Cards N, Events, Observed, Predicted|Both H multiple-value filters and A4 action|Show selected cohort and counts. All match A0. Through 30% with zero late months gives 2,039 and 241|
|A4 H|delay_group / util_group / Square, Observed on Color and N on Label|Both H controls. Select → A3 and A5 on both fields, clear shows all|Utilization, delay months, N, Events, Observed and Predicted. Nine cells. Above 70%, 2+ has 491 clients and 265 events|
|A5 H|Measure Values / util_group then Measure Names / Bar|Only Observed and Predicted. Both controls and A4 action|Utilization, N and both rates. Totals by utilization 2,959 / 1,181 / 1,884. Confirm ratios of sums on multiselect|

No parameters on A. Label A0 and risk charts as full cohort. Apply H controls only to selected H worksheets. Rates cannot be combined across H and R.

## B · Credit Risk Model Intelligence

~~~text
[ B1 model comparison                  | B5 gap       ]
[ B2 PD intervals                      | B3 reliability ]
[ B4 global drivers · Boosting only                    ]
~~~

|Sheet and source|Columns / Rows / marks|Filters, parameters and actions|Tooltip / default and acceptance test|
|---|---|---|---|
|B1 M|Measure Names / model / Text, Measure Values on Label|Use MIN of roc_auc, average_precision, brier, precision, recall. Select → B5 by model, clear all|Estimator, MIN(applicants), cutoff and metrics. Five rows. Boosting .7795 / .5636 / .1389 / .6904 / .3548. Dummy precision blank|
|B2 D|Interval / SUM(applicants) / discrete Bar|All. Highlight B3 on lower_pd via selected fields, add lower_pd to Detail on both|Interval, clients. Expect 1,558 / 2,319 / 791 / 441 / 198 / 717. Last interval spans 50 points, label as counts by category, not density|
|B3 K|Predicted / Observed and Ideal / synchronized dual axis. Circles for Observed, Line for Ideal, lower_pd on line Path|Highlight only, never filter C. Both axes 0–1, same scale|Interval, N, Events, Observed, Predicted. Six circles. Last point x=473.2223/717 and y=495/717. Label equality segment over displayed range|
|B4 F|MIN(mean_abs_shap) / feature / descending Bar|Fixed Boosting, no model action|Feature, model, mean absolute base log odds. Eight bars. status .3516, late_months .2734, limit_bal .2318 lead. No direction claims|
|B5 G|Gap pp / model / diverging Bar with zero line|B1 action only|Estimator, gap in percentage points and MIN(brier). Boosting −0.6127 pp. Five marks when cleared|

No parameters on B. The comparison and gap respond to model selection. All remaining charts explicitly name Boosting. The winning model was chosen using validation Brier, not this test table.

## C · Lending Decision Simulator

~~~text
[ Hypothetical · approval | decline | slots | EAD | LGD ]
[ C1 decisions, overflow and approval rate              ]
[ C2 financial cards        | C3 routing by PD bin     ]
[ C4 approved exposure      | C5 threshold comparison ]
~~~

Create workbook parameters. **Approve at** is Float list .10, .20, .30, .40, default .20. **Decline at** is Float list .40, .50, default .50. Display both as percentages. Equal boundaries mean no middle queue in Tableau. To mirror Streamlit's strict ordering, restrict approval to .10, .20, .30 when decline is .40 or hide results using Valid below. **Slots** is Integer range 0–6024 step 1 default 1000. **EAD input** is Integer range 1–1000000 default 10000 NT$. **LGD input** is Float range 0–1 step .01 default .45. No arbitrary PD slider between bin edges. The last bin is pooled. All calculations are exact on this grid.

~~~text
// K and L. Filter True on C1–C4. Keep parameter panel visible.
Valid = [Approve at] < [Decline at]
// K row fields
Accept n = IF ROUND([lower_pd],2)<[Approve at] THEN [applicants] ELSE 0 END
Queue n = IF ROUND([lower_pd],2)>=[Approve at] AND ROUND([lower_pd],2)<[Decline at] THEN [applicants] ELSE 0 END
Direct n = IF ROUND([lower_pd],2)>=[Decline at] THEN [applicants] ELSE 0 END
Accepted PD = IF ROUND([lower_pd],2)<[Approve at] THEN [pd_sum] ELSE 0 END
Route = IF [Accept n]>0 THEN "Approve" ELSEIF [Queue n]>0 THEN "Queue" ELSE "Direct decline" END
// K aggregate fields
Approved = SUM([Accept n])
Reviewed = MIN(SUM([Queue n]),[Slots])
Overflow = SUM([Queue n])-[Reviewed]
Declined = SUM([Direct n])+[Overflow]
Approval rate = [Approved]/[N]
Exposure = [Approved]*[EAD input]
Approved ECL = SUM([Accepted PD])*[EAD input]*[LGD input]
Balance = [N]-[Approved]-[Reviewed]-[Declined]
// L
Selected = ROUND([threshold],2)=[Approve at]
Eligible = ROUND([threshold],2)<[Decline at]
Scenario exposure = SUM([approved])*[EAD input]
Scenario ECL = SUM([approved_pd_sum])*[EAD input]*[LGD input]
Scenario rate = SUM([approved])/SUM([applicants])
~~~

|Sheet and source|Columns / Rows / marks|Filters, parameters and actions|Tooltip / default and acceptance test|
|---|---|---|---|
|C1 K|Cards Approved, Reviewed, Declined, Overflow, Approval rate|Valid. Both thresholds and Slots. No bin filters|Show N, queue, direct declines, overflow and Balance. Expect 3,877 / 1,000 / 1,147 / 430 / 64.36%. Balance always zero|
|C2 K|Cards Exposure, Approved ECL|Valid. Approve at, EAD input, LGD input|Approved count, assumed NT$ EAD, LGD and accepted PD sum. Expect NT$38,770,000 and NT$2,038,273. LGD zero gives zero ECL|
|C3 K|Interval / SUM(applicants) / Bar, Route on Color|Valid. Thresholds only. Disable Use as Filter|Interval, route, count. First two approve, next three queue (1,430), final 717 direct decline. This is pre-capacity routing|
|C4 L|Scenario exposure / band / Bar|Valid and Selected. Approve at and EAD input|Band, approved, assumed exposure and Scenario ECL. A NT$15,580,000, B NT$23,190,000, C zero. Total matches C2|
|C5 L|Measure Names / threshold / Text with Measure Values|Eligible only. Show SUM(approved), Scenario rate, SUM(review) renamed Referrals, Scenario exposure, Scenario ECL. Selected on Color. Select threshold → change Approve at, keep on clear|Threshold, approved, referrals before capacity and ECL. Default approved totals 1,558 / 3,877 / 4,668 / 5,109. At .20 referrals=2,147. Never sum policies|

Display a permanent instruction to choose approval below decline. If thresholds coincide, C1–C4 are blank and C5 remains available to restore a valid choice. C3 is a pre-capacity chart. Do not allocate final review ECL from a partially filled bin. Streamlit ranks individuals within the queue, which cannot be reproduced from these aggregates. Intervention effectiveness is excluded from approved ECL. Do not add overflow to declines a second time.

## Assembly and release

1. Use worksheet names above. Add tiled containers matching each wireframe. Apply each quick filter using **Selected Worksheets**. Keep measure names, numeric formats and mark labels consistent.
2. Use Dashboard → Actions → Add Action. Set filter actions to Select, Selected Fields, and Show all values on clear. For B2 use Highlight. For C5 use Change Parameter with threshold as a single value, no aggregation. Disable unrelated automatic sheet filters.
3. Validate every table check above, including cleared selections and simultaneous controls. Set Slots to zero at defaults and verify 2,147 declines. Set Slots to 6,024 and verify 1,430 reviews and 717 declines. Restore defaults. Inspect phone layout, tooltips, keyboard access and zero displays. No validation in Tableau has yet occurred.
4. Credit the source on each page. “I. Yeh (2009), UCI Default of Credit Card Clients, DOI 10.24432/C55S3H, CC BY 4.0. Derived features, calibrated models and aggregate analysis. Historical test clients. Hypothetical policies only.”
5. Save an editable local workbook and packaged backup. Inspect all data sources, View Data and hidden sheets before approval. Follow [the publishing section](README.md#tableau-public-and-portfolio) only after approval and review. No public URL should be added until verified signed out.
