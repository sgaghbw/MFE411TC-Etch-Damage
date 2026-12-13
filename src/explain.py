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


def shap_family_importance(
    model,
    features: pd.DataFrame,
    family_map: Dict[str, List[int]],
    max_rows: int = 800,
    seed: int = config.RANDOM_SEED,
) -> pd.DataFrame:
    """Mean absolute SHAP value per sensor family for a fitted tree model.

    SHAP and permutation importance answer different questions and are reported
    side by side on purpose:

    * permutation importance asks how much the *prediction error* degrades when
      a family is destroyed, so a family whose information is duplicated in
      other columns looks unimportant;
    * SHAP asks how the *fitted prediction* is allocated across features, so a
      correlated upstream variable keeps a share of the credit even when its
      effect also reaches the model through downstream sensors.

    A subsample is explained to keep runtime bounded; the seed is fixed so the
    subsample, and therefore the result, is reproducible.

    Parameters
    ----------
    model:
        A fitted tree ensemble. ``shap.TreeExplainer`` is used because it is
        exact for tree models and does not need a background distribution.
    """
    import shap

    rng = np.random.default_rng(seed)
    n_rows = min(max_rows, len(features))
    index = rng.choice(len(features), size=n_rows, replace=False)
    sample = features.iloc[index]

    explainer = shap.TreeExplainer(model)
    values = explainer.shap_values(sample)
    if isinstance(values, list):  # older API returns one array per output
        values = values[0]
    absolute = np.abs(np.asarray(values)).mean(axis=0)

    rows: List[Dict[str, object]] = []
    for family, positions in family_map.items():
        columns = [features.columns[position] for position in positions]
        rows.append(
            {
                "family": family,
                "n_features": len(columns),
                "mean_abs_shap": float(absolute[positions].sum()),
            }
        )

    table = pd.DataFrame(rows).sort_values("mean_abs_shap", ascending=False).reset_index(drop=True)
    total = table["mean_abs_shap"].sum()
    table["relative_pct"] = (100 * table["mean_abs_shap"] / total if total > 0 else 0).round(2)
    return table


def compare_attributions(
    shap_table: pd.DataFrame, permutation_table: pd.DataFrame
) -> pd.DataFrame:
    """Merge SHAP and permutation shares into one comparison table.

    The two shares are expressed on the same scale (percentage of total positive
    contribution) so the disagreement between methods is visible row by row
    instead of being hidden in two separate tables.
    """
    left = shap_table[["family", "n_features", "relative_pct"]].rename(
        columns={"relative_pct": "shap_pct"}
    )
    right = permutation_table[["family", "relative_pct"]].rename(
        columns={"relative_pct": "permutation_pct"}
    )
    merged = left.merge(right, on="family", how="outer")
    merged["n_features"] = merged["n_features"].fillna(0).astype(int)
    merged["shap_pct"] = merged["shap_pct"].fillna(0.0)
    merged["permutation_pct"] = merged["permutation_pct"].fillna(0.0)
    merged["rank_gap"] = (merged["permutation_pct"].rank(ascending=False) - merged["shap_pct"].rank(ascending=False)).astype(int)
    return merged.sort_values("shap_pct", ascending=False).reset_index(drop=True)
