"""Modelling strategies that span more than one estimator.

The central modelling insight of this study is that the outcome level differs
between tools and the sensitivity to the gas recipe differs between tools as
well.  A single global model therefore has to choose between two failure modes:
ignore the tool and miss most of the explainable variance, or learn the tool
identity and fail on a machine it has never seen.

`ToolFixedEffectsRegressor` is the compromise: a linear process effect shared
by all tools, plus a tool-specific intercept and a tool-specific slope for the
gas recipe.  It is fitted with ridge regularisation because the intercept block
is collinear with the process features by construction.
"""

from __future__ import annotations

from typing import List

import numpy as np
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.linear_model import RidgeCV
from sklearn.preprocessing import StandardScaler

from . import config

TOOL_COLUMN = "_tool"


class ToolFixedEffectsRegressor(BaseEstimator, RegressorMixin):
    """Ridge regression with tool fixed effects and tool x CF4-share slopes.

    Design matrix used internally
    -----------------------------
    [ scaled numeric features | one-hot(tool) | one-hot(tool) * cf4_share ]

    Behaviour on unseen tools
    -------------------------
    A tool that did not appear during fitting receives an all-zero intercept
    block and an all-zero interaction block, so the prediction falls back to the
    pooled process effect.  That is exactly the desired semantics for
    leave-one-tool-out validation: the model cannot memorise a machine it has
    never seen, but it can still transfer the process relationship.

    Parameters
    ----------
    alphas:
        Candidate ridge penalties.  The final value is chosen by internal
        cross-validation on the training fold only.
    """

    def __init__(self, alphas: np.ndarray | None = None):
        self.alphas = alphas

    def _split_columns(self, X):
        tool = X[TOOL_COLUMN].astype(str).to_numpy()
        numeric = X.drop(columns=[TOOL_COLUMN])
        return tool, numeric

    def _expand(self, tool: np.ndarray, numeric: np.ndarray) -> np.ndarray:
        indicator = (tool[:, None] == self.categories_[None, :]).astype(float)
        share_position = list(self.numeric_columns_).index(config.CF4_SHARE) if config.CF4_SHARE in self.numeric_columns_ else None
        if share_position is None:
            interaction = np.zeros((len(tool), len(self.categories_)))
        else:
            share = numeric[:, share_position]
            interaction = indicator * share[:, None]
        return np.hstack([numeric, indicator, interaction])

    def fit(self, X, y):
        tool, numeric = self._split_columns(X)
        self.numeric_columns_: List[str] = list(numeric.columns)
        self.categories_ = np.unique(tool)

        self.scaler_ = StandardScaler().fit(numeric.to_numpy())
        design = self._expand(tool, self.scaler_.transform(numeric.to_numpy()))

        grid = self.alphas if self.alphas is not None else np.logspace(-2, 4, 25)
        self.model_ = RidgeCV(alphas=grid).fit(design, y)
        self.n_features_in_ = X.shape[1]
        return self

    def predict(self, X):
        tool, numeric = self._split_columns(X)
        design = self._expand(tool, self.scaler_.transform(numeric.to_numpy()))
        return self.model_.predict(design)

    def coefficients(self):
        """Return a named coefficient table for interpretation."""
        names = (
            [f"scaled::{column}" for column in self.numeric_columns_]
            + [f"tool::{category}" for category in self.categories_]
            + [f"tool_x_{config.CF4_SHARE}::{category}" for category in self.categories_]
        )
        values = self.model_.coef_
        order = np.argsort(-np.abs(values))
        return [(names[index], float(values[index])) for index in order]
