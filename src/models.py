"""Candidate models and the wrapper that adapts statsmodels GLMs to sklearn.

Model families are chosen to test a specific hypothesis each, not to maximise a
single score:

* `dummy_mean`     - lower bound; any model must beat predicting the mean.
* `gas_rule_ols`   - the single-variable engineering rule implied by the
                     scenario background (CF4 / O2 ratio only).
* `ridge`          - regularised linear model, appropriate for many correlated
                     sensor columns.
* `lasso`          - sparse linear model, performs embedded selection.
* `nb_glm`         - negative-binomial GLM; the outcome is a defect *count*
                     with variance far above its mean, so a Poisson / Gaussian
                     error structure is misspecified.
* `random_forest`  - non-linear, captures interactions without explicit design.
* `hist_gradient_boosting` - strong tabular learner used as the performance
                     upper reference.
"""

from __future__ import annotations

from typing import Dict

import numpy as np
import statsmodels.api as sm
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LassoCV, LinearRegression, RidgeCV
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from . import config


class StatsmodelsGLMRegressor(BaseEstimator, RegressorMixin):
    """Sklearn-compatible wrapper around a statsmodels count GLM.

    The wrapper exists so that a GLM with a proper count likelihood can be
    evaluated through exactly the same cross-validation loop, metrics and
    out-of-fold predictions as the machine-learning models.  Comparing models
    under identical splits is a fairness requirement; comparing a GLM fitted on
    all data against a forest evaluated out-of-fold would not be.

    Parameters
    ----------
    family:
        Either ``"negative_binomial"`` or ``"poisson"``.
    alpha:
        Over-dispersion parameter of the negative-binomial variance function
        ``Var(y) = mu + alpha * mu**2``.  Kept at 1.0 by default because the
        observed variance-to-mean ratio is of the order of 100, so the exact
        value has little influence on the mean prediction.
    max_iter:
        Iteration cap for the IRLS solver.
    """

    def __init__(self, family: str = "negative_binomial", alpha: float = 1.0, max_iter: int = 200):
        self.family = family
        self.alpha = alpha
        self.max_iter = max_iter

    def _build_family(self):
        if self.family == "poisson":
            return sm.families.Poisson()
        return sm.families.NegativeBinomial(alpha=self.alpha)

    def fit(self, X, y):
        self.scaler_ = StandardScaler().fit(X.values)
        design = sm.add_constant(self.scaler_.transform(X.values), has_constant="add")
        self.result_ = sm.GLM(
            np.asarray(y, dtype=float),
            design,
            family=self._build_family(),
        ).fit(maxiter=self.max_iter)
        self.n_features_in_ = X.shape[1]
        return self

    def predict(self, X):
        design = sm.add_constant(self.scaler_.transform(X.values), has_constant="add")
        return np.asarray(self.result_.predict(design), dtype=float)

    # Exposed for reporting rather than for sklearn compatibility.
    def summary(self):
        return self.result_.summary()

    @property
    def params(self):
        return self.result_.params


def build_models() -> Dict[str, object]:
    """Return the model zoo as {name: unfitted estimator}.

    Every estimator is cloned inside the cross-validation loop, so reusing this
    dictionary across experiments cannot leak fitted state.
    """
    from sklearn.compose import ColumnTransformer

    # The single-variable engineering rule from the scenario pack is expressed
    # as a pipeline so that it is scored on exactly the same folds as the
    # multi-sensor models.
    gas_rule = Pipeline(
        [
            ("select", ColumnTransformer([("gas", "passthrough", [config.CF4_SHARE])])),
            ("model", LinearRegression()),
        ]
    )

    return {
        "dummy_mean": DummyRegressor(strategy="mean"),
        "gas_rule_ols": gas_rule,
        "ridges": Pipeline(
            [
                ("scale", StandardScaler()),
                ("model", RidgeCV(alphas=np.logspace(-2, 4, 25))),
            ]
        ),
        "lasso": Pipeline(
            [
                ("scale", StandardScaler()),
                ("model", LassoCV(cv=3, max_iter=20000, random_state=config.RANDOM_SEED)),
            ]
        ),
        "nb_glm": StatsmodelsGLMRegressor(family="negative_binomial", alpha=1.0),
        "random_forest": RandomForestRegressor(
            n_estimators=400,
            min_samples_leaf=5,
            max_features="sqrt",
            n_jobs=-1,
            random_state=config.RANDOM_SEED,
        ),
        "hist_gradient_boosting": HistGradientBoostingRegressor(
            max_depth=None,
            learning_rate=0.05,
            max_iter=500,
            min_samples_leaf=10,
            l2_regularization=1.0,
            random_state=config.RANDOM_SEED,
        ),
    }
