"""MFE411TC coursework package: Etch E-SD-Damage driver analysis.

Module map
----------
config    - paths, seeds, column groups, ablation grid
data_io   - loading and schema validation
audit     - data quality, imbalance, collinearity and leakage profiling
features  - gas ratio, cleaning, design-matrix construction
models    - model zoo including a statsmodels negative-binomial wrapper
evaluate  - metrics, out-of-fold predictions, bootstrap intervals
explain   - grouped permutation importance, incremental R^2, PDP, SHAP
plots     - consistent figure generation
"""

__version__ = "1.0.0"
