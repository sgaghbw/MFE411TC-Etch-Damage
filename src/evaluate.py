"""Evaluation utilities: metrics, out-of-fold predictions and result tables.

Two design rules are enforced here.

1. **One split, many models.**  Every model is scored on the same
   out-of-fold predictions produced by the same splitter, so differences
   between models cannot be explained by a lucky partition.
2. **Regression and classification share one score vector.**  The operational
   decision is binary ('is this run NG?') while the target is a count.  Both
   views are computed from the same predicted values, which keeps the
   regression and the alarm analysis consistent with each other.
"""

from __future__ import annotations

from typing import Dict, Iterable, List, Tuple

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.base import clone
from sklearn.metrics import (
    average_precision_score,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
)

from . import config


def regression_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    """Compute error, fit and rank metrics for a continuous prediction."""
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    residual = y_true - y_pred

    spearman = stats.spearmanr(y_true, y_pred).statistic
    return {
        "n": int(len(y_true)),
        "rmse": float(np.sqrt(mean_squared_error(y_true, y_pred))),
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "r2": float(r2_score(y_true, y_pred)),
        # Median absolute error is reported alongside the mean because the
        # target is right-skewed and the MAE is dominated by a few large runs.
        "medae": float(np.median(np.abs(residual))),
        "spearman": float(spearman),
        "bias": float(np.mean(y_pred - y_true)),
    }


def classification_metrics(
    y_true: np.ndarray, y_score: np.ndarray, threshold: float | None = None
) -> Dict[str, float]:
    """Alarm quality when the predicted count is thresholded at the NG limit."""
    cut = config.NG_THRESHOLD if threshold is None else threshold
    y_bin = (np.asarray(y_true, dtype=float) > cut).astype(int)
    y_hat = (np.asarray(y_score, dtype=float) > cut).astype(int)
    has_both_classes = len(np.unique(y_bin)) > 1

    metrics = {
        "ng_prevalence": float(y_bin.mean()),
        "roc_auc": float(roc_auc_score(y_bin, y_score)) if has_both_classes else np.nan,
        "pr_auc": float(average_precision_score(y_bin, y_score)) if has_both_classes else np.nan,
        "f1": float(f1_score(y_bin, y_hat, zero_division=0)),
        "precision": float(precision_score(y_bin, y_hat, zero_division=0)),
        "recall": float(recall_score(y_bin, y_hat, zero_division=0)),
    }
    return metrics


def make_splitter(groups: pd.Series, grouped: bool = True):
    """Return a grouped or plain K-fold splitter.

    The grouped splitter keeps every run of one machine in a single fold.  Runs
    from the same tool share unobserved settings, so a random split lets the
    model memorise the machine and overstates generalisation to a new tool.
    """
    from sklearn.model_selection import GroupKFold, KFold

    if grouped:
        return GroupKFold(n_splits=config.N_SPLITS)
    return KFold(n_splits=config.N_SPLITS, shuffle=True, random_state=config.RANDOM_SEED)


def out_of_fold_predictions(
    estimator,
    features: pd.DataFrame,
    target: pd.Series,
    groups: pd.Series,
    splitter,
) -> Tuple[np.ndarray, np.ndarray]:
    """Fit `estimator` on each training fold and collect held-out predictions.

    Returns the prediction vector and the fold index of every observation so
    that fold-level variance can be reported.
    """
    predictions = np.full(len(features), np.nan)
    fold_ids = np.full(len(features), -1, dtype=int)
    values = features.values
    y_values = target.values

    for fold, (train_index, test_index) in enumerate(
        splitter.split(values, y_values, groups.values)
    ):
        model = clone(estimator)
        model.fit(features.iloc[train_index], target.iloc[train_index])
        predictions[test_index] = model.predict(features.iloc[test_index])
        fold_ids[test_index] = fold

    if np.isnan(predictions).any():
        raise RuntimeError("some observations never received an out-of-fold prediction")
    return predictions, fold_ids


def fold_metrics(
    y_true: np.ndarray, y_pred: np.ndarray, fold_ids: np.ndarray
) -> pd.DataFrame:
    """Per-fold metric table, used to report variability across folds."""
    records: List[Dict[str, float]] = []
    for fold in sorted(np.unique(fold_ids)):
        mask = fold_ids == fold
        row = {"fold": int(fold), "n": int(mask.sum())}
        row.update(regression_metrics(y_true[mask], y_pred[mask]))
        records.append(row)
    return pd.DataFrame(records)


def summarise_models(
    models: Dict[str, object],
    features: pd.DataFrame,
    target: pd.Series,
    groups: pd.Series,
    splitter,
) -> Tuple[pd.DataFrame, Dict[str, np.ndarray], pd.DataFrame]:
    """Evaluate every model on the same splits and return a summary table.

    Returns
    -------
    summary : DataFrame
        One row per model with regression and alarm metrics.
    predictions : dict
        Out-of-fold predictions keyed by model name, reused by the error
        analysis and the explanation stage.
    folds : DataFrame
        Fold-level metrics for every model.
    """
    summary_rows: List[Dict[str, object]] = []
    predictions: Dict[str, np.ndarray] = {}
    fold_frames: List[pd.DataFrame] = []

    for name, estimator in models.items():
        oof, fold_ids = out_of_fold_predictions(estimator, features, target, groups, splitter)
        predictions[name] = oof

        row: Dict[str, object] = {"model": name}
        row.update(regression_metrics(target.values, oof))
        row.update(classification_metrics(target.values, oof))

        per_fold = fold_metrics(target.values, oof, fold_ids)
        row["rmse_fold_std"] = float(per_fold["rmse"].std(ddof=1))
        row["r2_fold_std"] = float(per_fold["r2"].std(ddof=1))
        row["n_folds"] = int(len(per_fold))
        summary_rows.append(row)

        per_fold.insert(0, "model", name)
        fold_frames.append(per_fold)

    summary = pd.DataFrame(summary_rows).sort_values("rmse").reset_index(drop=True)
    folds = pd.concat(fold_frames, ignore_index=True)
    return summary, predictions, folds


def bootstrap_metric_interval(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    metric: str = "rmse",
    n_boot: int = config.N_BOOTSTRAP,
    seed: int = config.RANDOM_SEED,
) -> Tuple[float, float, float]:
    """Percentile bootstrap interval for one metric.

    A single point estimate cannot show whether two models differ by more than
    sampling noise; the interval makes that difference interpretable.
    """
    rng = np.random.default_rng(seed)
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    n = len(y_true)
    values = np.empty(n_boot)

    for i in range(n_boot):
        index = rng.integers(0, n, n)
        if metric == "rmse":
            values[i] = np.sqrt(mean_squared_error(y_true[index], y_pred[index]))
        elif metric == "mae":
            values[i] = mean_absolute_error(y_true[index], y_pred[index])
        elif metric == "r2":
            values[i] = r2_score(y_true[index], y_pred[index])
        elif metric == "spearman":
            values[i] = stats.spearmanr(y_true[index], y_pred[index]).statistic
        else:
            raise ValueError(f"unsupported metric: {metric}")

    point = {
        "rmse": lambda: np.sqrt(mean_squared_error(y_true, y_pred)),
        "mae": lambda: mean_absolute_error(y_true, y_pred),
        "r2": lambda: r2_score(y_true, y_pred),
        "spearman": lambda: stats.spearmanr(y_true, y_pred).statistic,
    }[metric]()

    low, high = np.percentile(values, [2.5, 97.5])
    return float(point), float(low), float(high)


def error_breakdown(
    frame: pd.DataFrame,
    y_true: np.ndarray,
    y_pred: np.ndarray,
    by: Iterable[str],
) -> pd.DataFrame:
    """Mean absolute error and bias grouped by a column of the raw table.

    Grouping the residuals by machine and by gas recipe is the error analysis:
    it shows *where* a model fails, which a single global RMSE cannot reveal.
    """
    working = frame.copy()
    working["_residual"] = np.asarray(y_true, dtype=float) - np.asarray(y_pred, dtype=float)
    working["_abs_error"] = working["_residual"].abs()

    rows: List[Dict[str, object]] = []
    for column in by:
        if column not in working.columns:
            continue
        grouped = working.groupby(column, dropna=False).agg(
            n=("_residual", "size"),
            mae=("_abs_error", "mean"),
            bias=("_residual", "mean"),
        )
        grouped = grouped.reset_index().rename(columns={column: "level"})
        grouped.insert(0, "grouped_by", column)
        rows.append(grouped)

    if not rows:
        return pd.DataFrame()
    return pd.concat(rows, ignore_index=True)
