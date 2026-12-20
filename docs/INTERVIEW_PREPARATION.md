# CreditIQ interview preparation

Practice answers for the project owner. Personalize first-person wording to reflect your own work. All decisions are historical simulations. For the numerical audit see [verification](UPGRADE_REPORT.md).

## Technical questions

### 1. Why this dataset?

It connects six months of repayment behavior to a next-month event.

**Reasoning** — A defined horizon makes a probability interpretable, but one vintage limits generalization.

**Evidence** — [docs/data.md](../docs/data.md)

**Follow-up** — What would a second vintage add?

### 2. How did you audit quality?

I checked the archive, IDs, missingness and repeated histories before fitting.

**Reasoning** — 35 duplicates without ID and 823 repeat feature vectors describe different kinds of repetition.

**Evidence** — [portfolio.py](../portfolio.py)

**Follow-up** — Would you drop repeats?

### 3. How do you define utilization?

I divide the latest statement by the credit limit and also compute a six-month average.

**Reasoning** — Negative balances and ratios above one carry information. Clipping would change their meaning.

**Evidence** — [portfolio.py](../portfolio.py)

**Follow-up** — How would you investigate extremes?

### 4. What is leakage?

It is using information unavailable at scoring time or allowing test information into fitting.

**Reasoning** — The feature list excludes the target and ID. Only training rows set scaling parameters.

**Evidence** — [test_system.py](../test_system.py)

**Follow-up** — Could a statement arrive late?

### 5. Is this ten-fold cross-validation?

No. Ten grouped folds define a single four-way split.

**Reasoning** — Six train the model, one calibrates, one selects and two evaluate. Repeated profiles stay together.

**Evidence** — [risk.py](../risk.py)

**Follow-up** — How would you estimate uncertainty?

### 6. Why five models?

I wanted a prevalence reference, two interpretable alternatives and two nonlinear models.

**Reasoning** — The scorecard tests step effects while trees capture interactions.

**Evidence** — [train.py](../train.py)

**Follow-up** — Why include a dummy?

### 7. How did you control overfitting?

I fixed settings and separated validation from testing.

**Reasoning** — Boosting uses 12 leaves, L2 regularization and 100 iterations. There was no test-driven search.

**Evidence** — [train.py](../train.py)

**Follow-up** — How would you tune inside training?

### 8. How did you handle imbalance?

I kept the original class proportions.

**Reasoning** — Artificial balancing can change the probability scale. A prevalence baseline helps interpret rare-event performance.

**Evidence** — [train.py](../train.py)

**Follow-up** — When might weighting help?

### 9. Why ROC-AUC?

It summarizes how often a default ranks above a non-default, allowing half credit for ties.

**Reasoning** — The test value of 0.7795 measures ordering independently of a chosen cutoff.

**Evidence** — [tableau/exports/model_performance.csv](../tableau/exports/model_performance.csv)

**Follow-up** — What does it miss?

### 10. Why average precision?

It makes the precision of retrieved defaults visible across recall levels.

**Reasoning** — Boosting achieved 0.5636 against 0.2316 for a constant score. AP weights precision by recall increments.

**Evidence** — [risk.py](../risk.py)

**Follow-up** — How does prevalence affect AP?

### 11. Why calibrate?

A ranking alone cannot support a loss calculation.

**Reasoning** — A separate sigmoid maps frozen model outputs to probabilities without refitting the estimator.

**Evidence** — [train.py](../train.py)

**Follow-up** — When might isotonic calibration help?

### 12. Why Brier loss?

It averages squared differences between PD and the binary outcome.

**Reasoning** — The selection objective rewards useful probability estimates. It combines discrimination and calibration.

**Evidence** — [risk.py](../risk.py)

**Follow-up** — Can the same score hide different calibration curves?

### 13. How do you read the calibration chart?

I compare observed frequency with mean predicted PD in each interval.

**Reasoning** — The top group has 495 events among 717 clients versus about 473 predicted events. Aggregation can hide variation.

**Evidence** — [tableau/exports/calibration_data.csv](../tableau/exports/calibration_data.csv)

**Follow-up** — How would you add uncertainty bars?

### 14. How does SHAP work here?

It allocates the change from a reference score across features by averaging marginal contributions over feature subsets.

**Reasoning** — The public scorer enumerates 256 subsets with tree-path weights. Values explain the margin before calibration.

**Evidence** — [runtime.py](../runtime.py)

**Follow-up** — Why do contributions not sum to PD?

### 15. How do you know the public scorer matches research?

I compare every held-out probability and spot-check explanations.

**Reasoning** — The parity test checks 6,024 predictions and two SHAP examples against the original models.

**Evidence** — [test_system.py](../test_system.py)

**Follow-up** — What else would you test before release?

### 16. How would you monitor drift?

Track input mix and PD bands immediately, then calibration and errors when labels mature.

**Reasoning** — The current snapshot supplies a baseline only. A change in mix alone cannot establish model failure.

**Evidence** — [tableau/exports/monitoring_summary.csv](../tableau/exports/monitoring_summary.csv)

**Follow-up** — What would trigger investigation?

## Business and product questions

### 17. Why predict credit default?

It links a statistical estimate to a decision about scarce review time.

**Reasoning** — At the default settings 1,430 cases compete for 1,000 slots.

**Evidence** — [policy_simulator.py](../policy_simulator.py)

**Follow-up** — Who owns the review rule?

### 18. How would you choose a threshold?

I would start with risk limits and review capacity, then evaluate candidate rules on development data.

**Reasoning** — Public scenarios describe the holdout. Choosing a winner there would require fresh evaluation.

**Evidence** — [app.py](../app.py)

**Follow-up** — What costs would you request?

### 19. What business value can you defend?

I can quantify workload and exposure under competing assumptions.

**Reasoning** — Moving approval from 20% to 30% adds 791 clients and roughly NT$862k modeled loss.

**Evidence** — [tableau/exports/calibration_data.csv](../tableau/exports/calibration_data.csv)

**Follow-up** — Can you claim savings?

### 20. How is loss calculated?

I sum each approved PD times assumed exposure times assumed severity.

**Reasoning** — Fixed NT$10,000 EAD and 45% LGD make the balanced example about NT$2.04 million.

**Evidence** — [policy_simulator.py](../policy_simulator.py)

**Follow-up** — What if severity depends on risk?

### 21. What is a false approval?

It is an immediate approval paired with a historical default.

**Reasoning** — The first two bins contain 107 and 343 defaults. The denominator for observed approved risk is 3,877.

**Evidence** — [tableau/exports/calibration_data.csv](../tableau/exports/calibration_data.csv)

**Follow-up** — Why exclude pending reviews?

### 22. Why give an interval for false rejections?

The public data do not identify which people were reviewed inside a split bin.

**Reasoning** — The 30–40% group leaves 232 declined and between 80 and 232 performing declines.

**Evidence** — [policy_simulator.py](../policy_simulator.py)

**Follow-up** — When do the bounds coincide?

### 23. Why review lower risk first?

It is a transparent queue convention that prioritizes borderline approvals.

**Reasoning** — It has no demonstrated advantage over prioritizing expected recoverable loss.

**Evidence** — [risk.py](../risk.py)

**Follow-up** — How would you compare queue designs?

### 24. What are the biggest limitations?

One older cohort cannot establish transportability or approval effects.

**Reasoning** — These clients already held cards, so the data omit outcomes for rejected applicants.

**Evidence** — [docs/model-card.md](../docs/model-card.md)

**Follow-up** — What population would you validate next?

### 25. What would change with bank data?

I would define an as-of timestamp and reserve later cohorts with complete outcome windows.

**Reasoning** — Timestamped features, recoveries and exposure histories would support temporal validation and better loss estimates.

**Evidence** — [docs/data.md](../docs/data.md)

**Follow-up** — How would you treat immature outcomes?

### 26. How would you deploy responsibly?

Start with restricted shadow scoring and independent review before considering any operational use.

**Reasoning** — Authentication, privacy controls, subgroup audits, human escalation and rollback are missing operational safeguards.

**Evidence** — [api.py](../api.py)

**Follow-up** — How would you handle appeals?

## Project ownership and behavioral questions

### 27. What technical problem can you demonstrate?

I can show how to explain a tree prediction without loading the training environment in the public app.

**Reasoning** — A numeric tree representation preserves splits and branch weights for inference.

**Evidence** — [package_runtime.py](../package_runtime.py)

**Follow-up** — How do you check compatibility?

### 28. What modeling trade-off did you make?

I kept the validation Brier winner even though forest had higher test AP.

**Reasoning** — Switching after seeing the holdout would change the selection rule.

**Evidence** — [tableau/exports/model_performance.csv](../tableau/exports/model_performance.csv)

**Follow-up** — Would a different objective change the choice?

### 29. What issue did the audit uncover?

A profile could claim one late month with two different positive status values.

**Reasoning** — If the latest month is positive and another month is worse, at least two months must be positive.

**Evidence** — [api.py](../api.py)

**Follow-up** — Which valid edge case remains?

### 30. What improvement came from comparison?

The stepped scorecard improved on linear logistic regression in this evaluation.

**Reasoning** — Its test Brier loss was 0.1414 versus 0.1470. This is an observed comparison, not proof of universal superiority.

**Evidence** — [scorer.json](../scorer.json)

**Follow-up** — Which cutoffs would you revisit?

### 31. How did you make the work reproducible?

I added an isolated rebuild that checks both development and test tables.

**Reasoning** — A temporary workspace protects the published artifacts while the program compares numeric results.

**Evidence** — [reproduce.py](../reproduce.py)

**Follow-up** — Why avoid comparing serialized bytes alone?

### 32. How would you explain the result to a manager?

I would show the number of clients the team cannot review before discussing AUC.

**Reasoning** — 430 overflow declines make the cost of the capacity rule concrete without assuming reviewer effectiveness.

**Evidence** — [app.py](../app.py)

**Follow-up** — How would you summarize uncertainty?

### 33. How did you check reporting accuracy?

I reconciled grouped SQL outputs with pandas and checked the packaged extracts.

**Reasoning** — Independent aggregation catches changes in filters, joins or denominators.

**Evidence** — [tableau/verify_workbooks.py](../tableau/verify_workbooks.py)

**Follow-up** — What could still go wrong visually?

### 34. What would you refuse to claim?

I would decline to call simulated loss a saving or a causal benefit.

**Reasoning** — The project observes historical outcomes without a randomized decision intervention.

**Evidence** — [docs/model-card.md](../docs/model-card.md)

**Follow-up** — What evidence would change your answer?

### 35. How did you make it accessible?

I kept synthetic profile scoring alongside an aggregate dashboard and documented a short tour.

**Reasoning** — The public runtime can run without distributing local training files.

**Evidence** — [README.md](../README.md)

**Follow-up** — What would you test with a first-time user?

### 36. What would you prioritize next?

I would seek a later evaluation cohort before adding another algorithm.

**Reasoning** — The validation Brier gap is very small and a newer population could change the ranking.

**Evidence** — [docs/AUDIT_REPORT.md](../docs/AUDIT_REPORT.md)

**Follow-up** — What would make you stop a rollout?
