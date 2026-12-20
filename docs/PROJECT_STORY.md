# The 430 cases that did not fit

Use these scripts as project-owner practice material. Adjust first-person descriptions to match your contribution. All examples use the [held-out results](../README.md) and the [public calibration table](../tableau/exports/calibration_data.csv).

## 30-second recruiter pitch

CreditIQ asks what happens when 1,430 cardholders qualify for review but a team can handle only 1,000. I used historical data to estimate next-month default risk and built a simulator that shows how thresholds change approvals, losses and workload. The example sends 430 additional cases to decline. The dashboard also shows where the data are too coarse to give an exact error count.

## Two-minute interview explanation

Imagine a portfolio analyst presenting a new risk cutoff. The first question is how many people it affects. The next is whether the operations team can handle the queue. I built CreditIQ to answer both.

I used 30,000 existing cardholders in Taiwan in 2005. The target is default in the next month. I derived eight features from the credit limit, balances, payments and repayment codes. Some customers have identical feature histories, so I kept those histories together when I split the data.

I compared five models and calibrated their scores on a separate group. Because the simulator multiplies probabilities by assumed losses, I selected the model on validation Brier loss. Histogram gradient boosting won narrowly. On 6,024 held-out clients it achieved a ROC-AUC of 0.7795 and Brier loss of 0.1389. Forest did slightly better on average precision, which is one reason I would explain the objective before naming a winner.

Then I tested a hypothetical rule. Approve below 20%, decline from 50%, and review the middle from lowest risk upward. With 1,000 slots, 430 people in that middle group overflow to decline. Among 3,877 approvals there were 450 historical defaults. Under assumed exposure and severity, expected loss was about NT$2.04 million.

That figure is a scenario. I cannot say what anyone would have done under a new policy. Before recommending a rule I would need a later cohort, evidence on loss severity and a way to evaluate whether review changes outcomes.

## Five-minute technical walkthrough

### Minute 1 · Establish the population

Open **Data quality**. Start with the fact that these people already had cards. The model uses behavior that a first-time applicant may not have. Show the 30,000 observations and 6,636 defaults. Contrast this 22.12% source event rate with the 23.16% holdout rate.

Explain the source checks in [portfolio.py](../portfolio.py). The ZIP is checked before extraction. IDs are unique and there are no missing fields. Nevertheless, dropping the ID exposes 35 repeat records. Reducing to model features produces 823 repeat profiles. Those are different tests of similarity. The split keeps each profile in one partition without assuming identical histories are duplicate people. Point to the SQL reconciliation if asked how a dashboard total is checked.

### Minute 2 · Separate model fitting from decisions

Open **Model comparison**. Describe the 17,969 training rows, 2,995 calibration rows, 3,012 selection rows and 6,024 test rows. The grouped fold allocator is a partitioning tool. The experiment does not report a cross-validation mean.

Compare the constant predictor with standardized logistic regression, a logistic scorecard using stepped thresholds, a random forest and histogram boosting. Fixed settings keep the experiment interpretable. Natural class proportions preserve the observed training distribution. Scaling is fitted inside the pipeline. No outcome enters the features. Explain that full-source exploration is descriptive and that repeatedly optimizing after viewing this holdout would weaken its credibility.

### Minute 3 · Explain the scoring objective

Show **Calibration**. A probability of 20% should correspond to a frequency near one in five across comparable cases. A ranking metric alone cannot check that. The fitted base estimator is frozen before a sigmoid is learned on the calibration partition. Validation Brier loss for boosting was 0.131759 against 0.131797 for forest. A tiny difference deserves caution.

Point out the last interval. Model probabilities sum to about 473 expected events, while 495 occurred. Good overall performance can coexist with local underprediction. On the test set a 50% threshold produces 495 true positives and 222 false positives. There are 900 missed defaults and 4,407 true negatives. That trade-off motivates a separate policy discussion.

### Minute 4 · Explain an individual prediction

Submit the synthetic **Profile lab** form. Read the PD, then identify the largest visible contribution. Avoid promising a particular change in risk if a person changes behavior. A path-dependent Shapley explanation averages marginal score changes across feature subsets. With eight features the public implementation can evaluate all 256 masks. The tree margin is explained before sigmoid calibration, so a contribution cannot be read as a percentage-point change.

Show **Model drivers** to distinguish global mean absolute magnitude from the sign for one example. Explain that related utilization measures may share information. Comparing the numeric runtime against held-out research predictions checks implementation consistency. It does not validate causality or fairness.

### Minute 5 · Translate scores into operations

Open **Policy simulator**. Keep 1,000 slots and the upper cutoff at 50%. Move approval from 20% to 30%. The extra 791 approvals remove the first queue interval. That leaves 639 review candidates and clears overflow. The additional band contains 201 recorded defaults. Under flat exposure of NT$10,000 and 45% LGD, modeled loss rises by about NT$862,000.

Return to 20%. Only part of the 30–40% interval can be reviewed. The public table can identify how many clients remain, but it cannot identify their labels. Explain the 403–555 performing declines as arithmetic bounds. Close by asking for a later sample, observed recoveries, subgroup audits and evidence of review effects before making a recommendation.

## STAR practice templates

These are repository-based examples to personalize. They do not imply an employer, stakeholder meeting or live deployment.

| Theme | Situation | Task | Action | Result and evidence |
|---|---|---|---|---|
| Difficult technical problem | Public scoring needed explanations without training artifacts | Preserve model behavior | Export numeric trees and compare probabilities plus attribution examples | All 6,024 scores and two explanation checks passed in [parity tests](../test_system.py) |
| Modeling trade-off | Different metrics favored different trees | Choose a probability model | Select using validation Brier loss before test scoring | Boosting won that criterion while forest led test AP in [results](../tableau/exports/model_performance.csv) |
| Limitation discovered | A review cutoff split an aggregate interval | Avoid invented label precision | Compute minimum and maximum possible performing declines | The default range is 403–555, checked against [row-level simulation](../risk.py) |
| Experimental improvement | Linear effects might miss thresholds | Compare a simple nonlinear alternative | Fit a stepped additive scorecard on the same split | Test Brier loss fell from 0.1470 to 0.1414 in [the comparison](../tableau/exports/model_performance.csv) |
| Business decision | A hypothetical queue exceeded capacity | Compare two cutoffs | Hold loss assumptions and review capacity fixed | Raising the cutoff eliminated 430 overflow cases but increased expected loss. [Scenario logic](../runtime.py) |
