"""Build executable report artifacts from reviewed analysis cells."""

import sys
from pathlib import Path
import nbformat as nb
from nbclient import NotebookClient

reports = {
    "01_credit_risk_eda": [
        (
            "Audit the historical UCI snapshot. No individual records are displayed.",
            "from portfolio import load, reconcile\nf, audit = load()\naudit",
        ),
        (
            "Verify every SQLite aggregate against Pandas.",
            "groups = reconcile(f)\nassert len(groups)==12\ngroups['util_band']",
        ),
        (
            "Compare latest status with persistent delay.",
            "display(groups['status'], groups['late_months'])",
        ),
        (
            "Report class balance and over-limit behavior.",
            "display(groups['outcome'], groups['over_limit'])",
        ),
    ],
    "02_pd_modeling": [
        (
            "Inspect disjoint profile groups and frozen model results from train.py.",
            "from package_runtime import trusted, MODEL_HASH, TEST_HASH\nimport joblib, pandas as pd\nfrom risk import evaluate\nb = joblib.load(trusted('models/credit.joblib', MODEL_HASH))\nb['counts']",
        ),
        (
            "Select on validation Brier loss only.",
            "assert b['validation'].brier.idxmin()==b['winner']\nprint(b['winner'])\nb['validation']",
        ),
        (
            "Recompute holdout metrics from fitted artifacts.",
            "from portfolio import FEATURES\nt = pd.read_pickle(trusted('data/test.pkl', TEST_HASH))\ncheck = pd.DataFrame({k:evaluate(t.outcome,m.predict_proba(t[FEATURES])[:,1]) for k,m in b['models'].items()}).T\npd.testing.assert_frame_equal(check,b['performance'])\ncheck",
        ),
        (
            "Compare raw standardized slopes and additive scorecard increments.",
            "display(b['coefficients'],b['points'])",
        ),
        (
            "Inspect aggregate reliability. The last interval includes 100%.",
            "pd.read_csv('tableau/exports/calibration_data.csv').assign(observed=lambda d:d.defaults/d.applicants, predicted=lambda d:d.pd_sum/d.applicants)",
        ),
    ],
    "03_lending_decisions": [
        (
            "Historical holdout. All policies and financial inputs are hypothetical.",
            "from package_runtime import trusted, MODEL_HASH, TEST_HASH\nimport joblib, pandas as pd\nfrom risk import simulate\nb=joblib.load(trusted('models/credit.joblib', MODEL_HASH))\np=pd.read_pickle(trusted('data/test.pkl', TEST_HASH))[b['winner']]",
        ),
        (
            "Compare thresholds with assumed NT$10,000 EAD, 45% LGD, 10% review effectiveness, 1,000 review slots and a 50% decline threshold.",
            "pd.DataFrame({a:simulate(p,approve=a)[0] for a in [.1,.2,.3,.4]}).T",
        ),
        (
            "Break down decisions by PD. Overflow goes to decline.",
            "summary, actions=simulate(p)\nassert sum(summary[k] for k in ['approved','review','declined'])==len(p)\npd.crosstab(pd.cut(p,[0,.1,.3,1.01],right=False),actions)",
        ),
        (
            "Contrast with Tableau's two-way referral scenario, which has unlimited review.",
            "pd.read_csv('tableau/exports/lending_scenarios.csv').groupby('threshold')[['approved','review','ecl']].sum()",
        ),
    ],
}


def build_reports():
    if sys.version_info[:2] != (3, 12):
        raise RuntimeError("Use Python 3.12")
    for name, sections in reports.items():
        book = nb.v4.new_notebook()
        book.cells.append(
            nb.v4.new_markdown_cell(
                "# CreditIQ | "
                + name.replace("_", " ")
                + "\n\nI. Yeh (2009), UCI, DOI 10.24432/C55S3H, CC BY 4.0. Historical analysis only."
            )
        )
        book.cells.append(
            nb.v4.new_code_cell(
                "import sys, os\nassert sys.version_info[:2] == (3,12)\nos.environ['OMP_NUM_THREADS']='2'\nprint(sys.version)"
            )
        )
        for title, source in sections:
            book.cells.extend(
                [nb.v4.new_markdown_cell(title), nb.v4.new_code_cell(source)]
            )
        NotebookClient(book, kernel_name="python3", timeout=300).execute()
        nb.validate(book)
        nb.write(book, Path(name + ".ipynb"))
        print(name, book.cells[1].outputs[0].text, flush=True)


if __name__ == "__main__":
    build_reports()
