"""Feature engineering and design-matrix construction.

Three decisions in this module are the technical core of the study and are
documented here rather than buried in the scripts:

1. **Gas set-points are not independent.**  CF4 + O2 is constant across every
   run, so the two flows have a Pearson correlation of -1.  Keeping both would
   make the design matrix singular and would split one physical degree of
   freedom across two coefficients.  They are replaced by a single `cf4_share`
   feature: the CF4 fraction of the total gas flow.
2. **Sensor statistics are near-duplicates.**  Each sensor is exported as
   AVE / MAX / MIN over channels 01-05.  These statistics are highly correlated,
   so a deterministic collinearity filter keeps one representative per highly
   correlated cluster.
3. **Equipment identity is not a process feature.**  EQP_ID and Chamber ID are
   kept aside as grouping variables for cross-validation and are only injected
   into the design matrix in the `with_equipment_ids` ablation, which exists to
   demonstrate the leakage effect rather than to improve the model.
"""

from __future__ import annotations

from typing import Dict, List, Sequence, Tuple

import numpy as np
import pandas as pd

from . import config


# --------------------------------------------------------------------------- #
# Gas chemistry
# --------------------------------------------------------------------------- #
def add_gas_features(frame: pd.DataFrame) -> pd.DataFrame:
    """Replace the two collinear gas flows by one interpretable ratio.

    `cf4_share = CF4 / (CF4 + O2)` is the CF4 fraction of the total flow.  It is
    monotonically increasing in CF4 because the total is constant, but it is
    bounded in [0, 1] and directly expresses the chemistry discussed in the
    scenario background: more CF4 and less O2 shifts the plasma towards the
    fluorine-rich regime that suppresses AlOx / AlF deposition.
    """
    result = frame.copy()
    if not {"CF4", "O2"}.issubset(result.columns):
        return result

    total = result["CF4"] + result["O2"]
    # Guard against a zero denominator even though the delivered data never
    # contains one; a silent divide-by-zero would propagate NaN into the model.
    result["gas_total"] = total
    result["cf4_share"] = np.where(total > 0, result["CF4"] / total, np.nan)
    return result


# --------------------------------------------------------------------------- #
# Cleaning steps
# --------------------------------------------------------------------------- #
def drop_constant_columns(
    frame: pd.DataFrame, protected: Sequence[str] = ()
) -> Tuple[pd.DataFrame, List[str]]:
    """Remove columns whose value never changes, returning the dropped names."""
    dropped = [
        column
        for column in frame.columns
        if column not in protected and frame[column].nunique(dropna=True) <= 1
    ]
    return frame.drop(columns=dropped), dropped


def drop_collinear_columns(
    frame: pd.DataFrame,
    threshold: float = 0.999,
    protected: Sequence[str] = (),
) -> Tuple[pd.DataFrame, List[Tuple[str, str, float]]]:
    """Greedily remove near-duplicate columns above an absolute correlation.

    Columns are visited in the order they appear so that the retained
    representative is deterministic.  Protected columns (target, identifiers,
    engineered features) are never removed.
    """
    numeric_columns = [
        column
        for column in frame.select_dtypes("number").columns
        if column not in protected
    ]
    correlation = frame[numeric_columns].corr().abs()

    to_drop: List[str] = []
    removed_pairs: List[Tuple[str, str, float]] = []
    for i, left in enumerate(numeric_columns):
        if left in to_drop:
            continue
        for right in numeric_columns[i + 1:]:
            if right in to_drop:
                continue
            value = correlation.loc[left, right]
            if pd.notna(value) and value >= threshold:
                to_drop.append(right)
                removed_pairs.append((left, right, round(float(value), 6)))

    return frame.drop(columns=to_drop), removed_pairs


# --------------------------------------------------------------------------- #
# Design matrix
# --------------------------------------------------------------------------- #
def build_design_matrix(
    frame: pd.DataFrame,
    experiment: config.ExperimentConfig,
) -> Tuple[pd.DataFrame, pd.Series, pd.Series]:
    """Return (X, y, groups) for one experimental configuration.

    Parameters
    ----------
    frame:
        Engineered table produced by `prepare_dataset`.
    experiment:
        Ablation settings that control which design decisions are applied.

    Notes
    -----
    `groups` always carries the equipment identifier so that grouped
    cross-validation can be applied to every configuration.  It is returned
    separately from X precisely because it must not be a model input in the
    reference design.
    """
    working = frame.copy()

    if experiment.use_gas_features:
        working = add_gas_features(working)
        # The raw flows are replaced by their ratio to avoid perfect
        # collinearity; the ratio carries the same information in one column.
        working = working.drop(columns=["CF4", "O2"], errors="ignore")
    else:
        working = working.drop(columns=["CF4", "O2", "gas_total", "cf4_share"], errors="ignore")

    protected = [config.TARGET, "EQP_ID", "Chamber ID", "gas_total"]
    keep_protected = [column for column in protected if column in working.columns]

    working, _ = drop_constant_columns(working, protected=keep_protected)

    if experiment.drop_collinear:
        working, _ = drop_collinear_columns(
            working, threshold=0.999, protected=keep_protected
        )

    target = working[config.TARGET].astype(float)
    groups = working["EQP_ID"].astype(str)

    feature_columns = [
        column
        for column in working.select_dtypes("number").columns
        if column != config.TARGET
    ]

    if experiment.use_equipment_ids:
        # Ordinal encoding is sufficient here: the ablation only needs to show
        # that the identifier is exploitable, not to build a production model.
        for column in config.ID_COLUMNS:
            if column in working.columns:
                working[f"{column}_code"] = working[column].astype("category").cat.codes
                feature_columns.append(f"{column}_code")

    features = working[feature_columns].astype(float)

    # Median imputation is computed on the full table here because the audit
    # shows this dataset has no missing values.  Should the pipeline be reused
    # on a table with gaps, the imputer must be fitted inside each CV fold.
    if features.isna().any().any():
        features = features.fillna(features.median(numeric_only=True))

    return features, target, groups


def prepare_dataset(frame: pd.DataFrame) -> pd.DataFrame:
    """Apply the transformations that are independent of the experiment grid."""
    working = frame.copy()
    working = add_gas_features(working)
    return working


def describe_feature_set(features: pd.DataFrame) -> pd.DataFrame:
    """Summarise the composition of the design matrix by sensor family.

    This table is what makes the 90-column matrix auditable: it states how many
    columns of each family survive the collinearity filter.
    """
    records: List[Dict[str, object]] = []
    for column in features.columns:
        records.append(
            {
                "feature": column,
                "family": config.family_of(column),
                "dtype": str(features[column].dtype),
                "mean": round(float(features[column].mean()), 4),
                "std": round(float(features[column].std(ddof=1)), 4),
                "min": round(float(features[column].min()), 4),
                "max": round(float(features[column].max()), 4),
            }
        )
    table = pd.DataFrame(records)
    return table


def family_index(features: pd.DataFrame) -> Dict[str, List[int]]:
    """Map every sensor family to the column positions it occupies.

    The mapping is used for grouped permutation importance: permuting all
    columns of a family together measures the contribution of the physical
    sensor instead of the contribution of one arbitrary statistic of it.
    """
    mapping: Dict[str, List[int]] = {}
    for position, column in enumerate(features.columns):
        mapping.setdefault(config.family_of(column), []).append(position)
    return mapping
