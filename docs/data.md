# Data dictionary and provenance

I. Yeh (2009), [Default of Credit Card Clients](https://doi.org/10.24432/C55S3H), UCI Machine Learning Repository. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). CreditIQ derives historical features, splits, scores and aggregates. Retain attribution, license and change notice with reused extracts. Source covers Taiwan, April through September 2005. The target refers to the following month.

|Source field|Type and unit|Treatment|
|---|---|---|
|ID|integer client key|uniqueness only, discarded|
|SEX, EDUCATION, MARRIAGE, AGE|categorical codes, age in years|excluded from features and reporting|
|LIMIT_BAL|positive integer NT dollars|limit_bal|
|PAY_0, PAY_2 … PAY_6|integer monthly status, September through April|status = September, worst = max, late_months = count > 0. Positive codes indicate delay. Preserve -2, -1 and 0 without imputing undocumented semantics|
|BILL_AMT1 … BILL_AMT6|signed NT dollars, latest first|utilization = latest / limit, mean_utilization_6m = six-month mean / limit|
|PAY_AMT1 … PAY_AMT6|paid NT dollars, latest first|payment_ratio = mean / limit, active_payments = count positive|
|default payment next month|binary|outcome, 1 default, 0 otherwise. Never a predictor|

SQLite clients adds util_band using right-closed cuts at 0, 30%, 70% and 100%, limit_band as floor(limit / 100000), payment_band at 0, 1% and 5% (right closed), balance_sign indicating positive latest statement, late_recent indicating positive latest status, severe indicating worst ≥2 and over_limit indicating utilization >1. Ratios use decimals. Analysis outputs count clients, sum events, event fraction, mean limit and mean latest utilization. These are complete snapshot aggregates. See [Tableau dictionary](../tableau/README.md) for test-only outputs.
