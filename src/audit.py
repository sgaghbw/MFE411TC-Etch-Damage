"""Data audit: profile the raw table before any modelling decision is taken.

The audit answers the questions that the assessment rubric asks for explicitly:
scale, structure, types, missingness, imbalance, outliers, duplicates, bias,
representativeness and potential leakage.  Nothing here modifies the data; the
functions only measure it and produce tables that are written to
`outputs/tables`.
"""

from __future__ import annotations

from typing import List, Tuple

import numpy as np
import pandas as pd

from . import config


def column_profile(frame: pd.DataFrame) -> pd.DataFrame:
    """Describe every column: type, missingness, cardinality, range, skew."""
    records = []
    n_rows = len(frame)

    for column in frame.columns:
        series = frame[column]
        is_numeric = pd.api.types.is_numeric_dtype(series)
        n_missing = int(series.isna().sum())
        record = {
            "column": column,
            "dtype": str(series.dtype),
            "n_missing": n_missing,
            "missing_pct": round(100 * n_missing / n_rows, 4),
            "n_unique": int(series.nunique(dropna=True)),
            "is_constant": bool(series.nunique(dropna=True) <= 1),
        }
        if is_numeric:
            clean = series.dropna()
            record.update(
                {
                    "min": float(clean.min()) if len(clean) else np.nan,
                    "median": float(clean.median()) if len(clean) else np.nan,
                    "mean": round(float(clean.mean()), 4) if len(clean) else np.nan,
                    "max": float(clean.max()) if len(clean) else np.nan,
                    "std": round(float(clean.std(ddof=1)), 4) if len(clean) > 1 else np.nan,
                    "skew": round(float(clean.skew()), 4) if len(clean) > 2 else np.nan,
                }
            )
        records.append(record)

    return pd.DataFrame(records)


def target_profile(frame: pd.DataFrame) -> pd.DataFrame:
    """Characterise the outcome variable and the operational NG split."""
    target = frame[config.TARGET]
    ng_mask = target > config.NG_THRESHOLD

    summary = pd.DataFrame(
        {
            "statistic": [
                "n", "min", "p25", "median", "mean", "p75", "p95", "max",
                "std", "skew", "kurtosis",
                "n_ng", "n_ok", "ng_rate", "ok_rate",
            ],
            "value": [
                len(target),
                target.min(),
                target.quantile(0.25),
                target.median(),
                round(target.mean(), 4),
                target.quantile(0.75),
                target.quantile(0.95),
                target.max(),
                round(target.std(ddof=1), 4),
                round(target.skew(), 4),
                round(target.kurtosis(), 4),
                int(ng_mask.sum()),
                int((~ng_mask).sum()),
                round(float(ng_mask.mean()), 6),
                round(float((~ng_mask).mean()), 6),
            ],
        }
    )
    return summary


def categorical_profile(frame: pd.DataFrame) -> pd.DataFrame:
    """Summarise the identifier columns and their association with the target.

    The equipment identifiers are the main representativeness and leakage
    concern in this dataset: if NG rates differ strongly between machines, a
    model that receives the equipment identifier can memorise the machine
    instead of learning the process.
    """
    target = frame[config.TARGET]
    records = []

    for column in config.ID_COLUMNS:
        if column not in frame.columns:
            continue
        for level, group in frame.groupby(column, dropna=False):
            values = group[config.TARGET]
            records.append(
                {
                    "column": column,
                    "level": str(level),
                    "n": int(len(group)),
                    "share_pct": round(100 * len(group) / len(frame), 3),
                    "target_mean": round(float(values.mean()), 3),
                    "target_median": float(values.median()),
                    "ng_rate_pct": round(100 * float((values > config.NG_THRESHOLD).mean()), 3),
                }
            )

    return pd.DataFrame(records)


def missingness_table(frame: pd.DataFrame) -> pd.DataFrame:
    """List columns with at least one missing value, sorted by severity."""
    missing = frame.isna().sum()
    missing = missing[missing > 0].sort_values(ascending=False)
    table = pd.DataFrame(
        {
            "column": missing.index,
            "n_missing": missing.values,
            "missing_pct": (100 * missing.values / len(frame)).round(4),
        }
    )
    return table


def duplicate_report(frame: pd.DataFrame) -> pd.DataFrame:
    """Count exact duplicates, overall and among feature columns only."""
    features = [c for c in frame.columns if c != config.TARGET]
    return pd.DataFrame(
        {
            "check": ["exact_duplicate_rows", "duplicate_feature_vectors", "n_rows"],
            "value": [
                int(frame.duplicated().sum()),
                int(frame.duplicated(subset=features).sum()),
                int(len(frame)),
            ],
        }
    )


def numeric_correlations(frame: pd.DataFrame, top_n: int = 20) -> pd.DataFrame:
    """Rank numeric features by absolute Pearson correlation with the target."""
    numeric = frame.select_dtypes("number")
    if config.TARGET not in numeric.columns:
        return pd.DataFrame()

    correlations = numeric.corr()[config.TARGET].drop(config.TARGET)
    table = pd.DataFrame(
        {
            "feature": correlations.index,
            "pearson_r": correlations.values.round(4),
        }
    )
    table["abs_r"] = table["pearson_r"].abs()
    return table.sort_values("abs_r", ascending=False).head(top_n).reset_index(drop=True)


def collinearity_pairs(
    frame: pd.DataFrame, threshold: float = 0.95
) -> List[Tuple[str, str, float]]:
    """Return feature pairs whose absolute correlation exceeds `threshold`.

    Perfectly collinear pairs make the design matrix singular and make
    single-coefficient interpretation meaningless.  Detecting them explicitly
    is a data-quality requirement, not an optional diagnostic.
    """
    numeric = frame.select_dtypes("number").drop(columns=[config.TARGET], errors="ignore")
    correlation = numeric.corr().abs()
    upper = correlation.where(np.triu(np.ones(correlation.shape), k=1).astype(bool))

    pairs: List[Tuple[str, str, float]] = []
    for column in upper.columns:
        for row in upper.index:
            value = upper.loc[row, column]
            if pd.notna(value) and value >= threshold:
                pairs.append((row, column, round(float(value), 6)))
    return sorted(pairs, key=lambda item: -item[2])


def constant_columns(frame: pd.DataFrame) -> List[str]:
    """Columns that carry no information because they never change."""
    return [
        column
        for column in frame.columns
        if frame[column].nunique(dropna=True) <= 1
    ]


def outlier_summary(frame: pd.DataFrame, iqr_factor: float = 3.0) -> pd.DataFrame:
    """Count extreme observations per feature using the 3xIQR rule."""
    numeric = frame.select_dtypes("number").drop(columns=[config.TARGET], errors="ignore")
    records = []
    for column in numeric.columns:
        values = numeric[column].dropna()
        if values.empty:
            continue
        q1, q3 = values.quantile(0.25), values.quantile(0.75)
        iqr = q3 - q1
        if iqr == 0:
            continue
        low, high = q1 - iqr_factor * iqr, q3 + iqr_factor * iqr
        n_out = int(((values < low) | (values > high)).sum())
        if n_out:
            records.append(
                {
                    "feature": column,
                    "n_extreme": n_out,
                    "extreme_pct": round(100 * n_out / len(values), 4),
                    "lower_bound": round(float(low), 4),
                    "upper_bound": round(float(high), 4),
                }
            )
    table = pd.DataFrame(records)
    if table.empty:
        return table
    return table.sort_values("n_extreme", ascending=False).reset_index(drop=True)


def gas_setpoint_table(frame: pd.DataFrame) -> pd.DataFrame:
    """Describe the CF4 / O2 set-point combinations and their NG rate.

    The two gases are recorded as absolute flows, but the recipe always keeps
    their sum constant.  Reporting the combination table makes that constraint
    visible before any feature engineering decision is taken.
    """
    if not {"CF4", "O2"}.issubset(frame.columns):
        return pd.DataFrame()

    grouped = (
        frame.groupby(["CF4", "O2"], dropna=False)
        .agg(
            n=(config.TARGET, "size"),
            target_mean=(config.TARGET, "mean"),
            target_median=(config.TARGET, "median"),
            ng_rate=(config.TARGET, lambda values: float((values > config.NG_THRESHOLD).mean())),
        )
        .reset_index()
    )
    grouped["target_mean"] = grouped["target_mean"].round(2)
    grouped["ng_rate_pct"] = (100 * grouped["ng_rate"]).round(2)
    grouped = grouped.drop(columns=["ng_rate"])
    grouped["cf4_share_pct"] = (100 * grouped["CF4"] / (grouped["CF4"] + grouped["O2"])).round(2)
    return grouped.sort_values("CF4").reset_index(drop=True)
