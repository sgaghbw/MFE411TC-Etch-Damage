"""Model explanation and ablation analysis.

The research question is not only *how well* damage can be predicted but
*which inputs drive it*.  Two independent lines of evidence are produced:

* **Held-out grouped permutation importance** - how much predictive error
  increases when a whole sensor family is shuffled on data the model has not
  seen.  Model-agnostic, no assumption about functional form.
* **Incremental explained variance** - how much cross-validated R^2 is gained
  when a family of sensors is added to a linear model.  Directly interpretable
  and independent of tree-based heuristics.

Agreement between the two is the strongest defensible claim this dataset
supports; disagreement is reported as a limitation rather than hidden.
"""

from __future__ import annotations

from typing import Dict, List, Sequence, Tuple

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import mean_squared_error, r2_score

from . import config


def _rmse(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(np.sqrt(mean_squared_error(y_true, y_pred)))


def grouped_permutation_importance(
    estimator,
    features: pd.DataFrame,
    target: pd.Series,
    groups: pd.Series,
    splitter,
    family_map: Dict[str, List[int]],
    n_repeats: int = 10,
    seed: int = config.RANDOM_SEED,
) -> pd.DataFrame:
    """Permutation importance of whole sensor families, measured out-of-fold.

    Importance is computed on the held-out fold of every split, then averaged.
    Permuting on training data would reward memorisation; permuting a whole
    family avoids the misleading result where one of three near-duplicate
    statistics absorbs all the credit.
    """
    rng = np.random.default_rng(seed)
    per_repeat_rows: List[Dict[str, object]] = []

    values = features.values
    y_values = target.values

    for train_index, test_index in splitter.split(values, y_values, groups.values):
        model = clone(estimator)
        model.fit(features.iloc[train_index], target.iloc[train_index])

        x_test = features.iloc[test_index].reset_index(drop=True)
        y_test = target.iloc[test_index].to_numpy()
        baseline = _rmse(y_test, model.predict(x_test))

        for family, positions in family_map.items():
            columns = [x_test.columns[position] for position in positions]
            deltas = np.empty(n_repeats)
            for repeat in range(n_repeats):
                shuffled = x_test.copy()
                order = rng.permutation(len(shuffled))
                shuffled[columns] = x_test[columns].to_numpy()[order]
                deltas[repeat] = _rmse(y_test, model.predict(shuffled)) - baseline

            per_repeat_rows.append(
                {
                    "family": family,
                    "n_features": len(columns),
                    "delta_rmse_mean": float(np.mean(deltas)),
                    "delta_rmse_std": float(np.std(deltas, ddof=1)) if n_repeats > 1 else 0.0,
                }
            )

    table = (
        pd.DataFrame(per_repeat_rows)
        .groupby(["family", "n_features"], as_index=False)
        .agg(delta_rmse_mean=("delta_rmse_mean", "mean"), delta_rmse_std=("delta_rmse_std", "mean"))
        .sort_values("delta_rmse_mean", ascending=False)
        .reset_index(drop=True)
    )
    # Normalise to a share of the total positive contribution so the table can
    # be read as a ranking even when absolute RMSE gains are small.
    positive = table["delta_rmse_mean"].clip(lower=0).sum()
    table["relative_pct"] = (
        100 * table["delta_rmse_mean"].clip(lower=0) / positive if positive > 0 else 0.0
    ).round(2)
    return table


def incremental_r2(
    features: pd.DataFrame,
    target: pd.Series,
    groups: pd.Series,
    splitter,
    blocks: Sequence[Tuple[str, List[str]]],
    estimator,
) -> pd.DataFrame:
    """Cross-validated R^2 as feature blocks are added one at a time.

    The order of `blocks` defines the nesting.  At each step the model is
    refitted with the cumulative column set and scored on the same held-out
    folds, so the difference between consecutive rows is the marginal
    contribution of that block.
    """
    rows: List[Dict[str, object]] = []
    cumulative: List[str] = []
    previous_r2 = 0.0

    values = features.values
    for block_name, columns in blocks:
        present = [column for column in columns if column in features.columns]
        if not present:
            continue
        cumulative.extend(column for column in present if column not in cumulative)

        predictions = np.full(len(features), np.nan)
        for train_index, test_index in splitter.split(values, target.values, groups.values):
            model = clone(estimator)
            model.fit(features.iloc[train_index][cumulative], target.iloc[train_index])
            predictions[test_index] = model.predict(features.iloc[test_index][cumulative])

        current_r2 = float(r2_score(target.values, predictions))
        rows.append(
            {
                "added_block": block_name,
                "n_features_total": len(cumulative),
                "oof_r2": round(current_r2, 5),
                "delta_r2": round(current_r2 - previous_r2, 5),
            }
        )
        previous_r2 = current_r2

    return pd.DataFrame(rows)


def partial_dependence_curve(
    estimator,
    features: pd.DataFrame,
    target: pd.Series,
    column: str,
    grid_size: int = 25,
) -> pd.DataFrame:
    """One-dimensional partial dependence computed by hand.

    Implemented directly rather than through a library helper so that the
    returned table can be written to CSV with the exact grid used in the plot.
    """
    model = clone(estimator).fit(features, target)
    grid = np.linspace(features[column].min(), features[column].max(), grid_size)

    rows: List[Dict[str, float]] = []
    for value in grid:
        perturbed = features.copy()
        perturbed[column] = value
        rows.append(
            {
                column: float(value),
                "prediction_mean": float(np.mean(model.predict(perturbed))),
            }
        )
    return pd.DataFrame(rows)
