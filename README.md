# E-SD-Damage Driver Analysis in a Dry-Etch Process

Reproducible analysis of which process variables drive the inline
`E-SD-Damage` defect count in a panel dry-etch step, built for the MFE411TC
Big Data Analysis for Manufacturing coursework (Case 3, `Production_Etch`).

**Research question.** Among the available process measurements, which factors
have the greatest influence on the damage count `Y`, and does that influence
hold when the model is applied to a machine it has never seen?

## Headline findings

1. **The gas recipe is the strongest actionable lever.** The CF4 fraction of the
   total gas flow explains 20.5% of the run-to-run variance *inside* a tool, and
   its effect is negative on three of four identifiable tools: raising the CF4
   share reduces damage. This agrees with the fluorine-rich regime described in
   the scenario background.
2. **The effect is heterogeneous, not universal.** The same coefficient is
   significantly *positive* on `ANMOR900` (+497, 95% CI 140 to 854) and
   non-significant on `ANMORC00`. A single global setting is therefore not
   defensible; the recipe has to be tuned per tool.
3. **Naive random cross-validation overstates transferability.** A random split
   gives R^2 = 0.345, but when an entire tool is held out the score collapses to
   R^2 = 0.024. Adding the machine identifier lifts the random-split score to
   0.428 while leaving the within-tool score unchanged at 0.396, which isolates
   the identifier as the leakage channel.
4. **Within a tool the process data are genuinely informative.** After removing
   each tool's mean level, the sensor set explains 32.9% of the remaining
   variance (gradient boosting) and 28.2% (ridge). Per-tool R^2 ranges from 0.626
   (`ANMORB00`) to -0.169 (`ANMORE00`, whose gas recipe never changes).
5. **`APC_POS` is not the dominant factor, under any of the three attribution
   methods.** The scenario background names the APC valve opening as the
   preliminary suspect. It ranks third by SHAP (12.2%), sixth by held-out
   permutation importance (7.9%) and third by incremental R^2 gain (+0.033);
   it is never first. The three methods do disagree on the leader (backside
   flow 18.0% by SHAP, RF source 25.0% by permutation, gas recipe +0.205 by
   incremental R^2), and that disagreement is reported as evidence of mediation
   rather than resolved into one ranking.

## Dataset

| Property | Value |
|---|---|
| Records | 2358 process runs |
| Columns | 93 (1 outcome, 90 process variables, 2 identifiers) |
| Outcome | `Y`, E-SD-Damage count, range 34-995, median 140 |
| Operational NG rule | `Y > 400`, prevalence 11.5% |
| Missing values | none |
| Exact duplicates | none (14 rows share a feature vector with different outcomes) |
| Tools | 6 (`EQP_ID`), 3 chambers |
| Gas constraint | `CF4 + O2 = 4000` in every run, so the two flows are perfectly collinear (r = -1.000) |

The data are restricted to this assessment and are **not** included in the
repository. See [`data/README.md`](data/README.md) for the access procedure and
the governance reasoning.

## Repository layout

```
config/                     reserved for future externalised configuration
data/
  raw/                      Etch.csv goes here (git-ignored, see data/README.md)
  processed/                regenerated design matrices (git-ignored)
src/
  config.py                 paths, seeds, column groups, ablation grid
  data_io.py                loading, schema validation, table persistence
  audit.py                  profiling, imbalance, collinearity, leakage checks
  features.py               gas ratio, constant and collinearity filters
  models.py                 model zoo incl. a statsmodels count-GLM wrapper
  models_tool.py            tool fixed effects with tool x gas interactions
  protocols.py              within-tool and partially pooled splitters
  evaluate.py               metrics, out-of-fold predictions, bootstrap CIs
  explain.py                SHAP, grouped permutation importance, incremental R^2
  plots.py                  consistent figure generation
scripts/
  01_audit.py               step 1 - data audit
  02_engineer_features.py   step 2 - design matrix
  03_train_evaluate.py      step 3 - four protocols, seven models + tool-aware variant
  04_explain.py             step 4 - attribution and heterogeneity
  05_robustness.py          step 5 - ablations, seeds, bootstrap
  06_build_report.py        builds the IEEE-format report from the Markdown draft
  docx_to_pdf.ps1           converts the report to PDF using Microsoft Word
  run_all.py                runs steps 1-5 in order
reports/
  report_draft.md           report source (Markdown)
  MFE411TC_Report.pdf       generated submission document
outputs/
  figures/                  PDF (report) and 300 dpi PNG (slides)
  tables/                   every table quoted in the report
  logs/                     one log per step (git-ignored)
```

## Quick start

```bash
# 1. environment
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS / Linux
pip install -r requirements.txt

# 2. data - see data/README.md, then place the file at:
#    data/raw/Etch.csv

# 3. full pipeline (about 8-10 minutes on a laptop)
python scripts/run_all.py

# or run one stage at a time
python scripts/01_audit.py
python scripts/02_engineer_features.py
python scripts/03_train_evaluate.py
python scripts/04_explain.py
python scripts/05_robustness.py
```

The submission report is generated from `reports/report_draft.md`:

```bash
python scripts/06_build_report.py
powershell -ExecutionPolicy Bypass -File scripts/docx_to_pdf.ps1
```

Every stage writes to `outputs/` and appends to `outputs/logs/`. No stage relies
on in-memory state from a previous run, so stages can be executed individually.

## Method summary

**Evaluation protocols.** Four are reported side by side because they answer
different questions and conflating them is the main methodological trap in this
dataset:

| Protocol | Question | Result (best model) |
|---|---|---|
| Random K-fold, pooled | can the model fit this table? | R^2 = 0.345 (random forest) |
| Leave-one-tool-out | does it transfer to a new machine? | R^2 = 0.024 (gas rule only) |
| Leave-one-tool-out, tool-aware | does structure help transfer? | R^2 = 0.091 (fixed effects) |
| Within-tool K-fold | can it predict the next run? | R^2 = 0.441 (random forest) |
| Within-tool, pooled prior | does borrowing other tools help? | R^2 = 0.320 (fixed effects) |

**Models.** Mean predictor, single-variable gas rule (OLS on the CF4 share),
ridge, lasso, negative-binomial GLM, random forest, histogram gradient
boosting, and a tool fixed-effects ridge with tool-specific gas slopes. The
negative-binomial GLM is included because the outcome is a count whose variance
is roughly 100 times its mean, so Gaussian and Poisson error structures are
misspecified.

**Attribution.** Three attribution methods are reported side by side because
each answers a different question:

| Method | Question it answers | Where it is computed |
|---|---|---|
| SHAP (`shap.TreeExplainer`) | how is the fitted prediction allocated across features? | model fitted on all runs, 800-row stratified subsample |
| Grouped permutation importance | how much does held-out error rise when a family is destroyed? | test fold of every within-tool split |
| Incremental cross-validated R^2 | how much variance does a sensor block add? | same folds, tool-centred target |

The methods treat correlated features differently: an upstream variable keeps a
share of the prediction under SHAP but looks unimportant under permutation if its
signal is duplicated downstream. Where they disagree, the disagreement is
reported as a finding rather than resolved by preference.

**Design decisions that are tested, not assumed.** Perfect collinearity in the
gas flows is removed by a ratio feature; near-duplicate sensor statistics are
removed by a deterministic |r| >= 0.999 filter; equipment identity is kept out of
the feature matrix and used only as a grouping variable, except in the ablation
that exists to demonstrate the leakage it causes.

## Reproducibility

* All random seeds are defined once in `src/config.py` (`RANDOM_SEED = 42`) and
  passed explicitly; no code path uses the global NumPy state.
* Exact package versions are pinned in `requirements.txt`.
* Cross-validation folds are deterministic: `GroupKFold` needs no seed, and the
  within-tool splitter uses `KFold(shuffle=True, random_state=42)`.
* Seed sensitivity is measured explicitly over five seeds in step 5.
* Every table in `outputs/tables/` is written by a named script and can be
  regenerated from scratch; nothing is hand-edited.
* Bootstrap 95% intervals are reported for the headline metrics
  (`outputs/tables/robustness_bootstrap_intervals.csv`).

## Limitations

* Only 2358 runs are available and the outcome is noisy: the strongest single
  linear correlate has |r| = 0.39, so a large part of the run-to-run variation is
  not explained by any recorded variable.
* Leave-one-tool-out performance near zero means the model **cannot** be used to
  set a recipe on a newly installed tool without local data. It can be used to
  monitor a tool against its own history.
* `AT TIMES` is interpreted as a residence/wait time following the scenario
  background. If it is actually an operator-adjusted queue time, its causal role
  changes; the analysis reports the association, not a proven mechanism.
* Fourteen rows share an identical feature vector with a different outcome,
  which sets an irreducible noise floor and caps achievable R^2.
* Importance is measured on observational data. No experimental randomisation was
  performed, so the coefficients are associations and a designed experiment is
  required before a recipe change is committed to production.

## Declaration of AI assistance

Generative-AI assistance was used for code scaffolding, English language editing
and consistency checks of this repository. Every generated artefact was executed,
inspected and verified against the raw data before inclusion; all numerical
results in `outputs/tables/` come from running the committed code. No data,
result or citation was fabricated by an AI system, and no restricted data was
submitted to any external service. The analysis design, modelling choices and
interpretation remain the author's responsibility.

## Data use statement

The dataset is used only for this module assessment, is stored only in the
approved local workspace, is excluded from version control, and is not shared
through any public repository or direct link. Aggregated tables in
`outputs/tables/` contain group-level statistics only and do not permit
reconstruction of individual records.

## Publishing this repository

This repository is initialised locally and has no remote yet. To publish it:

```bash
# 1. create an EMPTY public repository on GitHub (no README, no .gitignore)
# 2. connect it and push
git remote add origin https://github.com/<your-account>/<repo-name>.git
git branch -M main
git push -u origin main
```

Two constraints matter for the assessment:

* The repository must stay **public**, because the marker has to open the link.
* Do **not** add the scenario data. `.gitignore` already blocks `data/raw/` and
  `data/processed/`; if the raw CSV ever appears in `git status`, the ignore
  rule has been broken and the push must be stopped.
