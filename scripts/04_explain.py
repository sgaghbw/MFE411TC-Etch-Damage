"""Step 4 - explain which inputs drive the damage count.

The research question of the scenario is explicitly about *which X factors have
the greatest influence on Y*, not only about predictive accuracy.  This script
therefore produces four independent lines of evidence:

1. **Per-tool performance** - the same model scored inside each tool, which is
   the only level at which the process relationship is stable.
2. **Effect heterogeneity** - the CF4-share slope estimated separately per tool,
   with a confidence interval, showing that the direction agrees but the
   magnitude does not.
3. **Grouped permutation importance** - held-out error increase when a whole
   sensor family is shuffled.
4. **Incremental explained variance** - how much centred (tool-removed) variance
   each block of sensors adds.

Run
---
    python scripts/04_explain.py
"""

from __future__ import annotations

import logging
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import RidgeCV
from sklearn.metrics import r2_score, mean_squared_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import config, data_io, evaluate, explain, features, plots, protocols  # noqa: E402

warnings.filterwarnings("ignore", category=UserWarning)


def setup_logging(log_name: str) -> logging.Logger:
    config.LOGS_DIR.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger(log_name)
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s", "%H:%M:%S")
    for handler in (
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(config.LOGS_DIR / f"{log_name}.log", encoding="utf-8"),
    ):
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    return logger


def load_design():
    path = config.DATA_PROCESSED_DIR / "design_matrix_reference.csv"
    frame = pd.read_csv(path, encoding="utf-8-sig")
    target = frame.pop(config.TARGET).astype(float)
    groups = frame.pop("_group_eqp").astype(str)
    return frame, target, groups


def per_tool_metrics(
    features: pd.DataFrame,
    target: pd.Series,
    groups: pd.Series,
    model,
    splitter,
) -> pd.DataFrame:
    """Score one model separately inside each tool using within-tool folds."""
    predictions, _ = evaluate.out_of_fold_predictions(model, features, target, groups, splitter)

    rows = []
    for tool in sorted(groups.unique()):
        mask = (groups == tool).to_numpy()
        y_true = target.to_numpy()[mask]
        y_pred = predictions[mask]
        rows.append(
            {
                "EQP_ID": tool,
                "n": int(mask.sum()),
                "rmse": round(float(np.sqrt(mean_squared_error(y_true, y_pred))), 2),
                "mae": round(float(np.mean(np.abs(y_true - y_pred))), 2),
                "r2": round(float(r2_score(y_true, y_pred)), 4),
                "pearson": round(float(np.corrcoef(y_true, y_pred)[0, 1]), 4)
                if np.std(y_pred) > 0
                else np.nan,
            }
        )
    return pd.DataFrame(rows), predictions


def effect_heterogeneity(frame: pd.DataFrame, column: str = config.CF4_SHARE) -> pd.DataFrame:
    """Estimate the linear effect of `column` on damage separately per tool.

    Returns slope, standard error, 95% confidence interval and R^2 for every
    tool.  A tool whose recipe never changes cannot contribute an estimate and
    is reported as such rather than silently dropped.
    """
    rows = []
    for tool, subset in frame.groupby("EQP_ID"):
        x = subset[column].to_numpy(dtype=float)
        y = subset[config.TARGET].to_numpy(dtype=float)

        if np.std(x) < 1e-12:
            rows.append(
                {
                    "EQP_ID": tool,
                    "n": len(subset),
                    "slope": np.nan,
                    "stderr": np.nan,
                    "ci_low": np.nan,
                    "ci_high": np.nan,
                    "r2": np.nan,
                    "pearson_r": np.nan,
                    "note": "recipe constant - effect not identifiable",
                }
            )
            continue

        result = stats.linregress(x, y)
        rows.append(
            {
                "EQP_ID": tool,
                "n": len(subset),
                "slope": round(float(result.slope), 2),
                "stderr": round(float(result.stderr), 2),
                "ci_low": round(float(result.slope - 1.96 * result.stderr), 2),
                "ci_high": round(float(result.slope + 1.96 * result.stderr), 2),
                "r2": round(float(result.rvalue ** 2), 4),
                "pearson_r": round(float(result.rvalue), 4),
                "note": "",
            }
        )
    return pd.DataFrame(rows)


def centred_target(target: pd.Series, groups: pd.Series) -> pd.Series:
    """Remove each tool's mean level from the target.

    After centring, the remaining variation is the run-to-run fluctuation inside
    a tool.  Explaining that fluctuation with process parameters is the question
    an equipment engineer actually asks; explaining the difference between tools
    is a different, and much easier, question.
    """
    tool_mean = target.groupby(groups).transform("mean")
    return target - tool_mean


def main() -> None:
    logger = setup_logging("04_explain")
    plots.set_style()

    features_matrix, target, groups = load_design()
    raw = data_io.load_raw()
    logger.info("design matrix: %d x %d", *features_matrix.shape)

    within_splitter = protocols.WithinToolKFold()

    # ------------------------------------------------------------------ #
    # 1. Per-tool performance
    # ------------------------------------------------------------------ #
    model = HistGradientBoostingRegressor(
        max_iter=500,
        learning_rate=0.05,
        min_samples_leaf=10,
        l2_regularization=1.0,
        random_state=config.RANDOM_SEED,
    )
    tool_metrics, oof = per_tool_metrics(features_matrix, target, groups, model, within_splitter)
    data_io.save_table(tool_metrics, "within_tool_performance")
    logger.info("within-tool performance:\n%s", tool_metrics.to_string(index=False))

    # ------------------------------------------------------------------ #
    # 2. Effect heterogeneity of the gas recipe
    # ------------------------------------------------------------------ #
    engineered = features.prepare_dataset(raw)
    heterogeneity = effect_heterogeneity(engineered)
    data_io.save_table(heterogeneity, "effect_heterogeneity_gas")
    logger.info("gas effect by tool:\n%s", heterogeneity.to_string(index=False))

    pooled = stats.linregress(engineered[config.CF4_SHARE], engineered[config.TARGET])
    logger.info(
        "pooled gas slope = %.2f (r = %.3f) versus per-tool slopes above",
        pooled.slope,
        pooled.rvalue,
    )

    # ------------------------------------------------------------------ #
    # 3. Variance explained after removing the tool level
    # ------------------------------------------------------------------ #
    y_centred = centred_target(target, groups)
    centred_predictions = {}
    centred_rows = []

    for name, estimator in {
        "ridge_centred": Pipeline([("scale", StandardScaler()), ("model", RidgeCV(alphas=np.logspace(-2, 4, 25)))]),
        "hgb_centred": model,
    }.items():
        predictions, _ = evaluate.out_of_fold_predictions(
            estimator, features_matrix, y_centred, groups, within_splitter
        )
        centred_predictions[name] = predictions
        centred_rows.append(
            {
                "model": name,
                "oof_r2_centred": round(float(r2_score(y_centred, predictions)), 4),
                "oof_rmse_centred": round(float(np.sqrt(mean_squared_error(y_centred, predictions))), 3),
                "target_std_centred": round(float(y_centred.std(ddof=1)), 3),
            }
        )
    centred_table = pd.DataFrame(centred_rows)
    data_io.save_table(centred_table, "centred_variance_explained")
    logger.info("within-tool centred variance explained:\n%s", centred_table.to_string(index=False))

    # ------------------------------------------------------------------ #
    # 4. Grouped permutation importance on the raw target
    # ------------------------------------------------------------------ #
    family_map = features.family_index(features_matrix)
    importance = explain.grouped_permutation_importance(
        model,
        features_matrix,
        target,
        groups,
        within_splitter,
        family_map,
        n_repeats=8,
    )
    data_io.save_table(importance, "importance_permutation_family")
    logger.info("family permutation importance:\n%s", importance.to_string(index=False))

    # ------------------------------------------------------------------ #
    # 4b. SHAP attribution, reported next to permutation importance
    # ------------------------------------------------------------------ #
    # SHAP explains how the fitted prediction is allocated across features,
    # whereas permutation importance measures the loss when a family is
    # destroyed.  Both are model-agnostic in spirit but they treat correlated
    # features differently, which is exactly the disagreement this study wants
    # to expose.
    shap_model = HistGradientBoostingRegressor(
        max_iter=500,
        learning_rate=0.05,
        min_samples_leaf=10,
        l2_regularization=1.0,
        random_state=config.RANDOM_SEED,
    ).fit(features_matrix, target)

    shap_table = explain.shap_family_importance(shap_model, features_matrix, family_map)
    data_io.save_table(shap_table, "importance_shap_family")
    logger.info("SHAP family importance:\n%s", shap_table.to_string(index=False))

    attribution_comparison = explain.compare_attributions(shap_table, importance)
    data_io.save_table(attribution_comparison, "importance_comparison")
    logger.info("SHAP versus permutation:\n%s", attribution_comparison.to_string(index=False))

    # ------------------------------------------------------------------ #
    # 5. Incremental variance explained, on the centred target
    # ------------------------------------------------------------------ #
    blocks = [
        ("gas recipe (CF4 share)", [config.CF4_SHARE]),
        ("gas residence time", ["AT TIMES"]),
        ("APC valve position", [c for c in features_matrix if c.startswith("APC_POS")]),
        ("RF source / bias", [c for c in features_matrix if c.startswith(("RF_SO", "RF_BI"))]),
        ("bottom temperature", [c for c in features_matrix if c.startswith("BTM_TP")]),
        ("backside flow / pressure", [c for c in features_matrix if c.startswith(("BC_FLOW", "BC_PRESSURE"))]),
    ]
    incremental = explain.incremental_r2(
        features_matrix,
        y_centred,
        groups,
        within_splitter,
        blocks,
        Pipeline([("scale", StandardScaler()), ("model", RidgeCV(alphas=np.logspace(-2, 4, 25)))]),
    )
    data_io.save_table(incremental, "incremental_r2_blocks")
    logger.info("incremental R2 on centred target:\n%s", incremental.to_string(index=False))

    # ------------------------------------------------------------------ #
    # 6. Partial dependence of the leading features
    # ------------------------------------------------------------------ #
    curves = {}
    for column in [config.CF4_SHARE, "AT TIMES", "APC_POS_MAX_04", "RF_SO_VPP_AVE_03"]:
        if column in features_matrix.columns:
            curves[column] = explain.partial_dependence_curve(model, features_matrix, target, column)
            data_io.save_table(curves[column], f"pdp_{column}")

    # ------------------------------------------------------------------ #
    # 7. Error decomposition
    # ------------------------------------------------------------------ #
    oof_frame = pd.DataFrame(
        {
            "EQP_ID": groups.values,
            "CF4": raw["CF4"].values,
            "cf4_share": engineered[config.CF4_SHARE].values,
        }
    )
    breakdown_equipment = evaluate.error_breakdown(oof_frame, target.values, oof, by=["EQP_ID"])
    data_io.save_table(breakdown_equipment, "error_by_tool")

    # ------------------------------------------------------------------ #
    # Figures
    # ------------------------------------------------------------------ #
    tools = sorted(groups.unique())
    plots.save_figure(
        plots.plot_tool_heterogeneity(engineered, config.CF4_SHARE, tools),
        "explain_heterogeneity_gas",
    )
    plots.save_figure(
        plots.plot_importance(
            importance,
            "delta_rmse_mean",
            "family",
            "Held-out RMSE increase when a family is shuffled",
            xlabel="RMSE increase (defect count)",
        ),
        "explain_importance_family",
    )
    plots.save_figure(
        plots.plot_importance(
            shap_table,
            "relative_pct",
            "family",
            "Mean |SHAP| share by sensor family",
            xlabel="Share of total attribution (%)",
        ),
        "explain_shap_family",
    )
    plots.save_figure(plots.plot_incremental_r2(incremental), "explain_incremental_r2")
    plots.save_figure(plots.plot_partial_dependence(curves), "explain_partial_dependence")

    logger.info("explanation finished")


if __name__ == "__main__":
    main()
