# CreditIQ | Interview guide

## Data and scope

1. **What does PD mean here?** The estimated chance of the recorded next-month default event for an existing card client.
2. **Why UCI?** It provides a documented binary outcome, six months of history and reusable licensed data.
3. **Why avoid origination claims?** These clients already held credit. Applicants without credit histories are outside the sample.
4. **What is the unit?** One client ID at a single historical snapshot.
5. **How do you prevent accidental data changes?** Verify the archive hash, schema, dimensions and label domain before analysis.
6. **What happens to missing data?** The pinned release should be complete. Unexpected missing values stop ingestion.
7. **Why retain repeated predictors?** Different clients can have identical profiles. Grouping them prevents overlap across partitions.
8. **Why omit demographics?** They are unnecessary for this demonstration. Other inputs may still proxy group membership.
9. **How is utilization measured?** Latest statement divided by credit limit, a proxy that may include credits.
10. **Why allow ratios above one?** Statements can exceed limits. Capping would discard information.
11. **What does a positive payment status indicate?** Reported delay. Nonpositive codes stay distinct in current and worst status.
12. **Why divide payments by limit?** It scales cash flows relative to available credit without dividing by zero balances.

## Modeling

13. **Why a dummy model?** It establishes the quality attainable from a constant risk estimate.
14. **Why scale logistic inputs?** Standardization makes regularization more comparable across different units.
15. **What makes the scorecard readable?** Each crossed threshold adds a fixed coefficient to the base log odds.
16. **Why use a forest?** Averaged trees provide a nonlinear comparator with interactions.
17. **Why boosting?** Sequential trees can refine errors and capture threshold effects.
18. **How is imbalance handled?** Preserve prevalence, stratify grouped folds and evaluate precision-recall behavior.
19. **Why separate calibration?** Fitting a probability map on training predictions can be optimistic.
20. **Why sigmoid calibration?** It fits a low-dimensional mapping with a dedicated calibration sample.
21. **Why Brier selection?** Squared probability error directly rewards useful probability estimates.
22. **Why isolate the test sample?** Comparing models on it to select a winner would bias the final estimate.
23. **Would a temporal test help?** Yes. A later cohort could reveal drift unavailable in this snapshot.
24. **What does ROC-AUC measure?** The chance a positive outranks a negative, with half credit for ties.
25. **What does average precision summarize?** Precision weighted by increments in recall.
26. **What is KS?** The largest TPR minus FPR across score thresholds.
27. **When is precision undefined?** If nobody is predicted positive. CreditIQ leaves it missing.
28. **Why report F1?** It summarizes precision and recall at one threshold while omitting true negatives.
29. **How do you check calibration?** Compare mean predicted and observed rates within common PD bins.
30. **Why inspect confusion counts?** They show the absolute volume of missed events and false alerts.

## Decisions and operations

31. **What is local SHAP?** A decomposition relative to a model baseline for a particular profile.
32. **Why can SHAP and final PD differ?** The sigmoid calibration stage changes the underlying model output.
33. **Can contributions prove causality?** No. Correlation and feature dependence affect attribution.
34. **How is loss estimated?** Sum approved PD times assumed exposure and loss fraction.
35. **Where do overflow reviews go?** To hypothetical decline, explicitly counted in overflow.
36. **What does intervention effectiveness mean?** An assumed proportional reduction in loss if reviewed cases were funded.
37. **Why separate Tableau sources?** Joining threshold and model tables would multiply cohort totals.
38. **How are rates rolled up?** Divide summed numerators by summed denominators.
39. **How is SQL checked?** Compare grouped frames with Pandas and ranking calculations with Python and sklearn.
40. **What is cached?** Trusted fitted models and reusable reporting data, never submitted applicant profiles.
41. **What should drift monitoring include?** Input shifts, score distribution and calibration on matured outcomes.
42. **What would production require?** External validation, policy and fairness reviews, access controls, logging safeguards, monitoring and rollback testing.
