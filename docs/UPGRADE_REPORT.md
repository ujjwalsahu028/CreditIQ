# CreditIQ upgrade report

Local review of 6495a78 on Windows, Python 3.12.10. Checks below describe the pre-publication review.

## Original findings

[Pre-edit report](AUDIT_REPORT.md). A functioning five-model pipeline, held-out exports, API and 12-view demo already existed. The main gaps were decision error reporting, reproduction without overwriting local artifacts, input consistency and communicating the difference between a score, a simulated decision and an observed outcome.

## Changes

| File | Change |
|---|---|
| [README](../README.md) | Decision example, evidence, scenarios, links and run instructions |
| [app.py](../app.py) | Guided tour, calibration and model interpretation, policy table, error bounds, loss sensitivity and responsible use |
| [policy_simulator.py](../policy_simulator.py) | Validate the six public intervals and exposure, bound errors after routing, preserve original policy return fields |
| [api.py](../api.py) | Reject incompatible positive status histories |
| [portfolio.py](../portfolio.py) | Explicitly close SQLite after transaction to release temporary files on Windows |
| [reproduce.py](../reproduce.py) | Retrain in isolation and compare release tables at 1e-9 absolute and relative tolerance |
| [test_system.py](../test_system.py) | Four new tests covering public calculations, replay parity, API consistency and exact scorecard cutoffs |
| [Policy capture](policy.png) | Actual Chrome screenshot from loopback Streamlit |
| [Audit](AUDIT_REPORT.md), [interview practice](INTERVIEW_PREPARATION.md), [story](PROJECT_STORY.md), [career assets](CAREER_ASSETS.md), this report | Review, 36 questions, timed scripts, STAR examples and application material |

No dependency, model, private record, Tableau file or notebook was replaced.

## Data and model evidence

The cached UCI archive passed its digest. All 25 source columns loaded as int64. Among 30,000 rows, 6,636 were events, no fields were missing and IDs were unique. Excluding ID left 35 duplicate records. The eight-feature view had 823 repeat profiles. Latest utilization ranged from −0.619892 to 6.4553 with 590 negative and 2,115 above one. Preserve these observations, investigate business codes before transfer and avoid interpreting them as verified errors. See the [dictionary](data.md) and [UCI source and reuse terms](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients).

The isolated run reproduced partition counts, validation and test metrics for all five candidates. Boosting won on validation Brier (0.131759 vs forest 0.131797). On 6,024 test accounts with 1,395 events, ROC-AUC was 0.779453, average precision 0.563594 and Brier loss 0.138894. At 50%, precision was 0.690377, recall 0.354839 and F1 0.468750. Counts were 495 TP, 222 FP, 900 FN and 4,407 TN. Forest had slightly higher test AP (0.565727). No test-driven refit or tuning occurred. This reproduces the original holdout, not a new independent cohort.

## Business interpretation

With 20% and 50% cutoffs and 1,000 slots, 3,877 immediate approvals include 450 observed defaults. Their 11.61% observed rate compares with 11.68% mean PD. Of 1,147 declines, 403–555 are historical non-defaults based on aggregate information. Review is unresolved. Expected loss of NT$2,038,273 assumes NT$10,000 exposure per approval and 45% severity. Raising the lower cutoff to 30% clears overflow but adds NT$861,714 modeled loss. No realized profit, savings, fairness or policy effect is established.

## Checks executed

- Original pytest run passed 11 tests. Final run passed 15 with no skips and one Starlette warning about an AnyIO alias. Includes TestClient health, valid and invalid prediction requests, AppTest navigation across 12 views, synthetic inference, policy changes, SQL reconciliation, training-only scaling, score parity, SHAP samples and 50 aggregate versus row-level policy comparisons.
- The first new zero-slot expectation incorrectly used 1,192. Corrected to 4,629 non-defaults minus 3,427 approved non-defaults = 1,202. Repaired initial script indentation and SQLite cleanup before rerunning.
- `python reproduce.py` printed MATCH and exited 0. `python audit.py` passed independent metric, calibration and policy checks. `python tableau/verify_workbooks.py` passed for all three packaged dashboards (31 sheets).
- Ruff lint and formatting passed for the project. Offline locked installation was satisfied in the existing environment and pip check passed. No clean internet install or hosted Linux run was performed.
- Local Streamlit health and Chrome policy rendering succeeded. No document-level horizontal overflow at 390 px in the tested view. Wide tables may scroll internally. No comprehensive accessibility certification.
- Basic security checks covered tracked filenames, common secret patterns, strict request validation and artifact digests. No matching tracked credentials found. This was not an exhaustive vulnerability scan. Never load untrusted pickle or joblib files.
- Reviewed saved notebook code without executing notebooks or rebuilding reports. No IDE notebook execution tool was available. The API was tested in process, without external network exposure.

## Publication and next steps

No blocker for local use. For deployment, use app.py, root requirements.txt and Python 3.12 in the existing Streamlit configuration. Keep scorer.json and tableau/exports together. Test the synthetic profile and default policy against the figures above. Roll back to the prior code and artifact pair if parity fails. The optional API is unauthenticated and should remain on loopback.

Prioritize later-cohort evaluation, group-aware uncertainty, legally authorized fairness review and observed loss data. Keep review and appeal procedures human-led. The portfolio website is managed separately.
