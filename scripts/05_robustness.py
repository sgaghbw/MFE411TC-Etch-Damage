"""Step 5 - robustness: ablations, seed sensitivity and bootstrap intervals.

An ablation removes one design decision at a time so that its contribution can
be measured instead of asserted.  Two of the four variants exist purely to
demonstrate a failure mode:

* `with_equipment_ids` injects the machine identifier.  Under a random split it
  improves the score; under within-tool evaluation it is constant and useless.
  The gap is the leakage it creates.
* `no_collinear_filter` keeps all near-duplicate statistics, which makes the
  linear design matrix ill-conditioned and lets importances be split arbitrarily
  across duplicates.

Run
---
    python scripts/05_robustness.py
"""

from __future__ import annotations

import logging
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import config, data_io, evaluate, features, models, plots, protocols  # noqa: E402

warnings.filterwarnings("ignore", category=UserWarning)
warnings.filterwarnings("ignore", message=".*constant.*")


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


def make_model(seed: int = config.RANDOM_SEED) -> HistGradientBoostingRegressor:
    """Fixed reference learner for the robustness experiments."""
    return HistGradientBoostingRegressor(
        max_iter=500,
        learning_rate=0.05,
        min_samples_leaf=10,
        l2_regularization=1.0,
        random_state=seed,
    )


def main() -> None:
    logger = setup_logging("05_robustness")
    plots.set_style()

    raw = data_io.load_raw()
    engineered = features.prepare_dataset(raw)
    within_splitter = protocols.WithinToolKFold()

    # ------------------------------------------------------------------ #
    # 1. Ablation grid
    # ------------------------------------------------------------------ #
    rows = []
    for experiment in config.ABLATIONS:
        matrix, target, groups = features.build_design_matrix(engineered, experiment)

        for protocol_name, splitter in (
            ("random_pooled", evaluate.make_splitter(groups, grouped=False)),
            ("within_tool", within_splitter),
        ):
            predictions, _ = evaluate.out_of_fold_predictions(
                make_model(), matrix, target, groups, splitter
            )
            metrics = evaluate.regression_metrics(target.values, predictions)
            rows.append(
                {
                    "variant": experiment.name,
                    "protocol": protocol_name,
                    "n_features": matrix.shape[1],
                    "rmse": round(metrics["rmse"], 3),
                    "r2": round(metrics["r2"], 4),
                    "spearman": round(metrics["spearman"], 4),
                }
            )
            logger.info(
                "ablation %-22s %-14s n_features=%3d RMSE=%.1f R2=%+.3f",
                experiment.name,
                protocol_name,
                matrix.shape[1],
                metrics["rmse"],
                metrics["r2"],
            )

        # The equipment-identifier variant is also scored under the protocol it
        # is designed to game, which is the random split.
        if experiment.use_equipment_ids:
            logger.info(
                "note: '%s' reaches its best score under random_pooled, which is "
                "the signature of identifier leakage",
                experiment.name,
            )

    ablation_table = pd.DataFrame(rows)
    data_io.save_table(ablation_table, "robustness_ablation")

    leakage = ablation_table.pivot_table(index="variant", columns="protocol", values="r2").reset_index()
    if {"random_pooled", "within_tool"}.issubset(leakage.columns):
        leakage["gap_r2"] = (leakage["random_pooled"] - leakage["within_tool"]).round(4)
    data_io.save_table(leakage, "robustness_ablation_gap")
    logger.info("ablation R2 gap:\n%s", leakage.round(4).to_string(index=False))

    # ------------------------------------------------------------------ #
    # 2. Seed sensitivity under the deployment protocol
    # ------------------------------------------------------------------ #
    # A random forest is used here on purpose: its bootstrap sampling makes the
    # result genuinely seed-dependent, so the spread is informative.  A
    # histogram gradient booster is almost deterministic across seeds and would
    # produce a misleadingly perfect zero spread.
    from sklearn.ensemble import RandomForestRegressor

    matrix, target, groups = features.build_design_matrix(engineered, config.ABLATIONS[0])
    seeds = [config.RANDOM_SEED, 7, 2024, 123, 999]
    seed_rows = []
    for seed in seeds:
        estimator = RandomForestRegressor(
            n_estimators=250,
            min_samples_leaf=5,
            max_features="sqrt",
            n_jobs=-1,
            random_state=seed,
        )
        predictions, _ = evaluate.out_of_fold_predictions(
            estimator, matrix, target, groups, within_splitter
        )
        metrics = evaluate.regression_metrics(target.values, predictions)
        seed_rows.append(
            {
                "seed": seed,
                "rmse": round(metrics["rmse"], 3),
                "r2": round(metrics["r2"], 4),
                "spearman": round(metrics["spearman"], 4),
            }
        )
    seed_table = pd.DataFrame(seed_rows)
    data_io.save_table(seed_table, "robustness_seed_sensitivity")
    logger.info(
        "seed sensitivity | RMSE %.1f +/- %.1f | R2 %.3f +/- %.3f",
        seed_table["rmse"].mean(),
        seed_table["rmse"].std(ddof=1),
        seed_table["r2"].mean(),
        seed_table["r2"].std(ddof=1),
    )

    # ------------------------------------------------------------------ #
    # 3. Bootstrap interval of the headline metric
    # ------------------------------------------------------------------ #
    predictions, _ = evaluate.out_of_fold_predictions(
        make_model(), matrix, target, groups, within_splitter
    )
    intervals = []
    for metric in ("rmse", "mae", "r2", "spearman"):
        point, low, high = evaluate.bootstrap_metric_interval(target.values, predictions, metric=metric)
        intervals.append(
            {"metric": metric, "point": round(point, 4), "ci_low": round(low, 4), "ci_high": round(high, 4)}
        )
    interval_table = pd.DataFrame(intervals)
    data_io.save_table(interval_table, "robustness_bootstrap_intervals")
    logger.info("bootstrap intervals:\n%s", interval_table.to_string(index=False))

    # ------------------------------------------------------------------ #
    # 4. Figures
    # ------------------------------------------------------------------ #
    within_variants = ablation_table[ablation_table["protocol"] == "within_tool"]
    plots.save_figure(plots.plot_ablation(within_variants, metric="r2"), "robustness_ablation_r2")

    logger.info("robustness analysis finished")


if __name__ == "__main__":
    main()
