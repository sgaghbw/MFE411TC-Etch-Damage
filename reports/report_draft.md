# Tool-Stratified Driver Analysis of E-SD-Damage in a Dry-Etch Process

## Abstract

A surge of E-SD-Damage at the dry-etch step masks other inline defects, lowers yield and lengthens manual review. Using 2,358 production runs described by 90 process variables across six tools, this study asks which inputs most influence the damage count and whether that influence transfers between machines. Four protocols were compared: random split, leave-one-tool-out, within-tool K-fold and partial pooling. A random split reports R² = 0.345, but holding out one tool collapses the score to 0.024, showing that most apparent accuracy is machine recognition. Adding the equipment identifier lifts the random-split score to 0.428 while leaving the within-tool score unchanged, isolating the identifier as the leakage channel. Within a tool, process variables explain 32.9% of the variance remaining after removing the tool mean. The CF4 fraction of gas flow is the strongest actionable factor, contributing 20.5% on its own, with a negative effect on three of four identifiable tools and a significantly positive effect on one, so a single global recipe is indefensible. The APC valve position named as the preliminary suspect ranks sixth in held-out permutation importance.

**Keywords** — defect count modelling, dry etching, equipment heterogeneity, grouped cross-validation, data leakage, permutation importance, negative binomial regression

## Introduction

An inline defect count is simultaneously a quality and a workload signal. When E-SD-Damage at the SD-ICP step rises, extra detections mask other defect types, reduce yield and increase the wafers a reviewer must inspect [1], [2]. The engineer's question is which adjustable inputs move that number.

Data-driven answers are common in smart-manufacturing research [3], [4], yet their evaluation usually hides a structural problem. Production data are hierarchical: runs are nested in tools, tools share a recipe but not an identical hardware state, and consecutive runs on one tool resemble each other more than runs on different tools. A random split ignores this. The model learns to recognise the machine from its sensor fingerprint and reports an accuracy that will not survive the installation of a new tool [5], [6].

This study treats that concern as the design constraint. It contributes three things: one model zoo evaluated under four protocols that separate fit, transfer and deployment; per-tool gas-recipe slopes with confidence intervals; and three attribution methods whose disagreement is interpreted rather than suppressed.

## Problem Definition

### Problem statement

Let Y be the E-SD-Damage count of one process run and X the 90 available measurements: six families of sensor statistics (valve position, backflow, bottom temperature, RF bias and source), the CF4 and O2 flows, and the recorded residence time. The task is to learn X → Y and, more importantly, to rank the components of X by influence. A run is NG when Y exceeds 400, the rule used by the process owner, which occurs in 11.5% of runs.

The intended user is a process engineer who can change the gas recipe and residence time before the next lot. The answer must therefore be expressed in adjustable inputs and be trustworthy per tool.

### Objectives and success criteria

Four objectives were set: quantify the explainable share of run-to-run variation on held-out data; identify the leading factors using at least two independent methods; determine whether those relationships are stable across tools and quantify the cost of assuming they are; and separate what can be deployed now from what needs further data.

Success is deliberately not defined as a high R², because the strongest single correlate reaches only |r| = 0.39. It is defined as: performance measured under a protocol matching the intended deployment; agreement between the identified factors and the physical mechanism; reported uncertainty for the headline metric; and limits stated in operational terms.

## Dataset Description

### Structure

The table has 2,358 rows, 93 columns and no missing values. Ninety columns are numeric process variables, two are identifiers (`EQP_ID`, six levels; `Chamber ID`, three) and one is the outcome. Sensor names encode family, statistic (AVE, MAX, MIN) and channel 01–05.

The outcome is right-skewed: mean 202.7, median 140, standard deviation 146.1, skewness 1.57, range 34–995. Its variance is roughly 100 times its mean, which violates both the constant-variance assumption of least squares and the equidispersion assumption of Poisson regression, motivating the negative-binomial model below [7].

### Audit findings

Four findings shaped the analysis. First, there are no missing values and no exact duplicates, so no imputation was needed. However, 14 rows share a feature vector with different outcomes, defining an irreducible noise floor. Second, two columns are constant and were removed. Third, collinearity is severe: CF4 + O2 = 4000 in every run, giving r = −1.000 exactly; 13 feature pairs exceed |r| = 0.999 and 127 exceed 0.98. Keeping both gas flows would make the design singular and split one degree of freedom across two coefficients with opposite signs. Fourth, the data are not exchangeable: the NG rate ranges from 4.4% to 24.0%, a 19.6-point spread larger than most within-tool variation.

### Leakage risks and governance

Two leakage channels were identified before modelling. The explicit one is the identifier itself, which lets a model memorise a machine's typical level. The subtle one is repeated sampling: because each tool contributes hundreds of runs, a random split places the same tool in training and test data.

The dataset is restricted to this assessment. It is stored only in the approved workspace, excluded from version control and never sent to an external service. No re-identification was attempted. All reported tables are group-level aggregates with sample sizes large enough that an aggregate cannot be inverted to a single run. Identifiers appear only as anonymised codes, and no claim is made about the identity of the organisation.

## Methodology

### Framing

The task is regression on the count, with a secondary classification view obtained by thresholding at 400. Both views use the same out-of-fold predictions, so the alarm analysis cannot contradict the regression analysis. Ranking quality is reported because the operational use is prioritisation for review.

### Feature engineering

Three deterministic transformations were applied. The gas flows were replaced by `cf4_share = CF4 / (CF4 + O2)`, which preserves their information while removing exact collinearity and is directly interpretable as plasma fluorine-richness. Constant columns were removed. A filter removed 14 columns correlated above 0.999 with an already-retained column, keeping the first occurrence so the result is deterministic. The design matrix contains 77 features.

Equipment identifiers were not features in any reported model; they serve as the grouping variable and as the basis of the fixed-effects model.

### Models

Eight estimators were compared: a mean predictor as the lower bound; a single-variable OLS on `cf4_share` formalising the engineering rule; ridge and lasso as regularised linear baselines; a negative-binomial GLM for the over-dispersed count [7], fitted and scored in the same folds; a random forest [8] and a histogram gradient booster for non-linear interactions; and a tool fixed-effects ridge that adds a tool-specific intercept and gas slope, the linear analogue of a random-slope model [9].

### Evaluation protocols

Four protocols were run. Random pooled K-fold is reported as an upper bound and as a leakage demonstration, not as a claim. Leave-one-tool-out holds out every run of one tool and estimates transfer to an unseen machine. Within-tool K-fold performs K-fold inside each tool and trains only on that tool, estimating performance when a tool is monitored against its own history. Within-tool pooled keeps the same test folds but adds all other tools to training, measuring whether partial pooling helps.

The tool-aware model was also scored under leave-one-tool-out. An unseen tool receives a zero intercept and zero interaction block, so its prediction falls back to the pooled process effect, which prevents the model from memorising an unseen machine.

### Metrics, attribution and reproducibility

Root mean squared error, mean absolute error, median absolute error, R² and Spearman correlation are reported for regression; ROC-AUC, PR-AUC, F1, precision and recall for the thresholded alarm. PR-AUC is emphasised because the NG class is only 11.5% of the data and ROC-AUC is optimistic under imbalance. Fold-level standard deviations and 95% percentile bootstrap intervals (1,000 resamples) are reported.

Three attribution methods were used. Grouped permutation importance [11] measures the held-out RMSE increase when all columns of one sensor family are shuffled together, computed on the test fold of every split. Family-level permutation is necessary because the AVE, MAX and MIN statistics of one sensor are near-duplicates, so column-level permutation would assign credit arbitrarily. SHAP allocates the fitted prediction across features and is therefore less sensitive to that duplication. Incremental R² adds blocks of sensors to a linear model and records the cross-validated gain. Partial-dependence curves were computed to check that the learned relationships are monotone and physically plausible.

All seeds are defined in one module and passed explicitly, package versions are pinned and every table is written by a named script.

## Experiments and Results

### Protocol comparison

Table I gives the central result. Under a random split the random forest reaches R² = 0.345 and RMSE = 118.3, which would ordinarily be reported as a usable model. Under leave-one-tool-out the best model is the single-variable gas rule at R² = 0.024, and every multi-sensor model is at or below zero. The drop is not a modelling failure: it measures how much of the random-split performance came from recognising a machine.

**TABLE I. Out-of-fold performance by protocol**

| Protocol | Best model | RMSE | R² | Spearman |
|---|---|---|---|---|
| Random K-fold, pooled | Random forest | 118.3 | 0.345 | 0.546 |
| Leave-one-tool-out | Gas rule (OLS) | 144.3 | 0.024 | 0.173 |
| Leave-one-tool-out, tool-aware | Fixed effects | 139.3 | 0.091 | — |
| Within-tool K-fold | Random forest | 109.2 | 0.441 | — |
| Within-tool, pooled prior | Fixed effects | 120.5 | 0.320 | — |

![Fig. 1. Out-of-fold R-squared by protocol. The contrast between protocols is the result.](../outputs/figures/results_protocol_comparison.png)

The tool-aware model is the only one retaining a positive R² under leave-one-tool-out, showing that a structured prior transfers better than a flexible learner when the target machine is unseen. And the within-tool score exceeds the random-split score, which follows from the mechanism: a within-tool model trains on one machine and therefore learns that machine's level, whereas a pooled model must fit one global intercept to six different levels.

### Within-tool performance and effect heterogeneity

Table II decomposes the within-tool result. Performance is strongly tool-dependent, from R² = 0.626 on `ANMORB00` to −0.169 on `ANMORE00`. The latter is not an artefact: its gas recipe never changes, so the strongest predictor is constant.

**TABLE II. Within-tool performance and gas-recipe effect**

| Tool | n | R² | Slope on CF4 share | 95% CI |
|---|---|---|---|---|
| ANMORB00 | 373 | 0.626 | −1631 | [−1805, −1457] |
| ANMORD00 | 151 | 0.448 | −1749 | [−2175, −1322] |
| ANMOR900 | 296 | 0.224 | +497 | [+140, +854] |
| ANMORC00 | 429 | 0.213 | +209 | [−141, +559] |
| ANMORA00 | 954 | 0.170 | −1470 | [−1644, −1295] |
| ANMORE00 | 155 | −0.169 | not identifiable | recipe constant |

![Fig. 2. Damage against CF4 share, split by tool. Direction agrees across most tools; slope and level do not.](../outputs/figures/explain_heterogeneity_gas.png)

The sign disagreement on `ANMOR900` is the most consequential result. Three tools show a strongly negative, precisely estimated effect, consistent with the mechanism in the scenario background, where a fluorine-rich plasma suppresses chlorine-driven aluminium corrosion. One tool shows a significantly positive effect and another a non-significant one. The pooled coefficient of −922, obtained by mixing all tools, describes none of them correctly; it averages over a heterogeneous population.

### Attribution

Three attribution methods were applied to the same model, each answering a different question (Table III, Fig. 3). SHAP allocates the prediction across features, so an upstream variable keeps its share. Permutation importance measures the held-out error increase when a family is destroyed, so a duplicated family looks unimportant. Incremental R² measures the variance a block adds to a linear model.

**TABLE III. Three attribution methods on the same model**

| Family | SHAP | Permutation | Incremental ΔR² |
|---|---|---|---|
| BC_FLOW | 18.0% | 11.3% | +0.003 |
| GAS_RECIPE | 16.4% | 4.5% | **+0.205** |
| APC_POS | 12.2% | 7.9% | +0.033 |
| RF_BI_VPP | 11.8% | 11.4% | +0.038 (RF block) |
| BTM_TP_PT | 11.1% | 19.9% | −0.005 |
| RF_SO_VPP | 6.8% | 25.0% | +0.038 (RF block) |
| RESIDENCE_TIME | 2.4% | 19.5% | +0.007 |

![Fig. 3. Mean absolute SHAP value by sensor family, as a share of the total positive contribution.](../outputs/figures/explain_shap_family.png)

The methods disagree on the leader, and that is the finding. SHAP and incremental R² both put the gas recipe on top, at 16.4% and 0.205, while permutation importance puts it seventh at 4.5%. The mechanism is mediation: gas changes the plasma, the plasma changes the RF, temperature and valve readings, so removing the gas column leaves the effect recoverable downstream. Permutation importance rewards RF_SO_VPP (25.0%) and residence time (19.5%) because those columns are the least replaceable, not the strongest cause.

One conclusion is stable: `APC_POS`, the preliminary suspect in the scenario background, is never the leading factor — third by SHAP, sixth by permutation, third by incremental gain. The evidence does not support promoting the valve to primary driver.

Gas composition is therefore the most actionable variable because it is upstream and adjustable; RF, temperature and backside flow are the most observable because they are what the sensors directly see.

### Ablation, leakage and robustness

Adding `EQP_ID` and `Chamber ID` raises the random-split R² from 0.308 to 0.428, a 39% increase, while the within-tool R² is identical to three decimals (0.396 with and without the identifiers). The gain exists only in the protocol that lets the model see the same machine in training and test, which is a quantified demonstration of identifier leakage rather than a theoretical warning. Removing the collinearity filter changes the within-tool score by only 0.01 but makes linear coefficients uninterpretable, confirming that the filter serves interpretation rather than accuracy.

Across five seeds the within-tool random forest varies by less than 0.1 RMSE points, so model ranking is not seed-dependent. The bootstrap 95% interval for the within-tool gradient-boosting R² is [0.344, 0.442] around 0.396, and for RMSE [108.2, 118.5] around 113.5. The intervals are an order of magnitude narrower than the differences between protocols.

## Discussion

### What the evidence supports

Three conclusions are defensible. Process variables carry real information inside a tool: after removing the tool level, 32.9% of the remaining variance is explained on held-out data. The gas recipe is the highest-leverage adjustable input, contributing 20.5% alone and showing the predicted direction on three tools. The effect is tool-specific, so a recipe optimal for `ANMORB00` is not optimal for `ANMOR900`.

### What the evidence does not support

It does not support deploying a pooled model to a newly installed tool. Leave-one-tool-out performance is effectively zero for every flexible learner, so a new machine requires its own history before a model can be trusted. It also does not establish causation: the data are observational, the recipe is confounded with product and chamber, and no randomisation was performed, so the coefficients are associations and a designed experiment is required before a production recipe changes [10].

Fourteen rows share a feature vector with different outcomes and the strongest single correlate is |r| = 0.39, so part of the variation is unmeasured, plausibly driven by upstream steps, chamber condition or queue time. `AT TIMES` is interpreted as residence time; if it is in fact an operator-adjusted queue time its causal reading changes, and the analysis deliberately reports the association rather than assuming a mechanism.

The temperature and RF rankings also need care. Permutation importance credits the variable the model used, not the variable that physically caused the change; a sensor can rank highly because it proxies an unmeasured state. This is why three attribution methods were combined and their disagreement reported.

### Engineering implications and responsible use

The recommendation is two-stage. `cf4_share` should be the primary tuning knob on tools showing the negative effect, with residence time secondary, validated one tool at a time. The per-tool model should then be deployed as a monitoring instrument: each tool accumulates history, the model flags runs whose predicted damage is high relative to that tool's own baseline, and flagged runs are prioritised for review.

The data are anonymised but recipe settings and defect rates are commercially sensitive, so they were kept inside the approved workspace, excluded from the repository and not redistributed; only aggregate statistics are reported.

Three responsible-use risks deserve statement. A model trained on a restricted recipe range can silently extrapolate if the recipe changes, so deployment must include an input-range monitor. A false negative costs a missed review while a false positive costs reviewer time, so the alarm threshold should be set from the cost ratio rather than from the default 400, and PR-AUC is the quantity for that calculation. Finally, the model ranks runs for human review and must not become an automatic disposition tool.

## Conclusions

This study asked which process inputs drive the E-SD-Damage count and whether that influence transfers between machines. The process data are informative but the information is local. Within a tool, 32.9% of run-to-run variance is explained on held-out data, and the CF4 fraction of gas flow is the leading actionable factor with a negative effect on three of four identifiable tools. Across tools the same model explains essentially nothing, and the distance between a random-split score of 0.345 and a leave-one-tool-out score of 0.024 measures the error a naive protocol would have caused.

The methodological contribution is that protocol choice is not a technical detail but the difference between a usable and an unusable conclusion. The practical contribution is a deployment recommendation matching the evidence: per-tool monitoring now, per-tool recipe tuning with experimental validation next, and no pooled model on new equipment.

Future work should add upstream and queue-time variables, test the gas-ratio effect causally on one tool, and replace per-tool fixed effects with a hierarchical model that borrows strength across tools.

## References

[1] G. S. May and C. J. Spanos, *Fundamentals of Semiconductor Manufacturing and Process Control*. Hoboken, NJ, USA: Wiley-IEEE Press, 2006.

[2] D. C. Montgomery, *Introduction to Statistical Quality Control*, 8th ed. Hoboken, NJ, USA: Wiley, 2019.

[3] F. Tao, Q. Qi, A. Liu, and A. Kusiak, "Data-driven smart manufacturing," *J. Manuf. Syst.*, vol. 48, pp. 157–169, Jul. 2018.

[4] J. Wang, Y. Ma, L. Zhang, R. X. Gao, and D. Wu, "Deep learning for smart manufacturing: Methods and applications," *J. Manuf. Syst.*, vol. 48, pp. 144–156, Jul. 2018.

[5] S. Kaufman, S. Rosset, C. Perlich, and O. Stitelman, "Leakage in data mining: Formulation, detection, and avoidance," *ACM Trans. Knowl. Discov. Data*, vol. 6, no. 4, Art. 15, pp. 1–21, Dec. 2012.

[6] D. R. Roberts, V. Bahn, S. Ciuti, M. S. Boyce, J. Elith, G. Guillera-Arroita, S. Hauenstein, J. J. Lahoz-Monfort, B. Schröder, W. Thuiller, D. I. Warton, B. A. Wintle, F. Hartig, and C. F. Dormann, "Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure," *Ecography*, vol. 40, no. 8, pp. 913–929, Aug. 2017.

[7] A. C. Cameron and P. K. Trivedi, *Regression Analysis of Count Data*, 2nd ed. Cambridge, U.K.: Cambridge University Press, 2013.

[8] L. Breiman, "Random forests," *Mach. Learn.*, vol. 45, no. 1, pp. 5–32, Oct. 2001.

[9] D. Bates, M. Mächler, B. Bolker, and S. Walker, "Fitting linear mixed-effects models using lme4," *J. Stat. Softw.*, vol. 67, no. 1, pp. 1–48, Oct. 2015.

[10] D. C. Montgomery, *Design and Analysis of Experiments*, 10th ed. Hoboken, NJ, USA: Wiley, 2019.

[11] A. Fisher, C. Rudin, and F. Dominici, "All models are wrong, but many are useful: Learning a variable's importance by studying an entire class of prediction models simultaneously," *J. Mach. Learn. Res.*, vol. 20, no. 177, pp. 1–81, 2019.

## Appendix

**A. Declaration of AI assistance**

Generative-AI assistance (an AI coding assistant) was used for three purposes: scaffolding the analysis code, drafting English prose from the author's own analytical notes, and cross-checking that the numbers quoted in this report match the generated result tables. All generated code was executed and inspected by the author. Every numerical result reported here was produced by running the committed scripts on the provided dataset, and every figure was regenerated from those scripts rather than supplied by the assistant. All references were selected and verified by the author. No data, experiment, result or citation was fabricated by an AI system, no restricted data was submitted to any external service, and the analytical design, model choices and interpretation remain the author's own.

**B. Source code repository**

`<GitHub repository link to be inserted before submission>`

The repository contains all scripts, configuration, pinned dependencies, execution instructions and the aggregated result tables quoted in this report.
