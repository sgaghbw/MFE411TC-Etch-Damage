"""Step 3 - evaluate every model under four cross-validation protocols.

Why four protocols
------------------
The dataset contains repeated runs of six tools whose damage levels and gas
sensitivities differ substantially.  A single random split mixes those runs and
silently rewards a model for recognising the machine.  The four protocols below
separate three genuinely different questions:

===================  ==========================================  ==================
protocol             question answered                           expected outcome
===================  ==========================================  ==================
random_pooled        can the model fit this table at all?         optimistic, leaky
leave_one_tool_out   does it transfer to an unseen tool?          pessimistic
within_tool          can it predict the next run of this tool?    deployment view
within_tool_pooled   does borrowing other tools help?             partial pooling
===================  ==========================================  ==================

Run
---
    python scripts/03_train_evaluate.py
"""

from __future__ import annotations

import logging
import sys
import warnings
from pathlib import Path

import pandas as pd
from sklearn.model_selection import LeaveOneGroupOut

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import config, data_io, evaluate, models, models_tool, plots, protocols  # noqa: E402

warnings.filterwarnings("ignore", category=UserWarning)
warnings.filterwarnings("ignore", category=RuntimeWarning)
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


def load_reference_design():
    path = config.DATA_PROCESSED_DIR / "design_matrix_reference.csv"
    if not path.exists():
        raise FileNotFoundError(f"{path} missing. Run scripts/02_engineer_features.py first.")
    frame = pd.read_csv(path, encoding="utf-8-sig")
    target = frame.pop(config.TARGET).astype(float)
    groups = frame.pop("_group_eqp").astype(str)
    return frame, target, groups


def run_protocol(name, model_zoo, features, target, groups, splitter, logger):
    """Evaluate a model zoo under one protocol and return summary + predictions."""
    summary, predictions, folds = evaluate.summarise_models(
        model_zoo, features, target, groups, splitter
    )
    summary.insert(0, "protocol", name)
    folds.insert(0, "protocol", name)
    logger.info(
        "%s | best = %s | RMSE %.1f | R2 %.3f",
        name,
        summary.iloc[0]["model"],
        summary.iloc[0]["rmse"],
        summary.iloc[0]["r2"],
    )
    return summary, predictions, folds


def persist_predictions(name, predictions, target, groups) -> None:
    frame = pd.DataFrame({"y_true": target.values, "EQP_ID": groups.values})
    for model_name, values in predictions.items():
        frame[model_name] = values
    path = config.DATA_PROCESSED_DIR / f"oof_{name}.csv"
    frame.to_csv(path, index=False, encoding="utf-8-sig")


def main() -> None:
    logger = setup_logging("03_train_evaluate")
    plots.set_style()

    features, target, groups = load_reference_design()
    logger.info("design matrix: %d rows x %d features", *features.shape)

    features_with_tool = features.copy()
    features_with_tool[models_tool.TOOL_COLUMN] = groups.values

    zoo = models.build_models()
    zoo_with_tool = dict(zoo)
    zoo_with_tool["tool_fixed_effects"] = models_tool.ToolFixedEffectsRegressor()

    summaries = []
    prediction_store = {}

    # ------------------------------------------------------------------ #
    # Protocol 1 - random K-fold on the pooled table (leakage upper bound)
    # ------------------------------------------------------------------ #
    random_splitter = evaluate.make_splitter(groups, grouped=False)
    summary, predictions, folds = run_protocol(
        "random_pooled", zoo, features, target, groups, random_splitter, logger
    )
    summaries.append(summary)
    prediction_store["random_pooled"] = predictions
    persist_predictions("random_pooled", predictions, target, groups)

    # ------------------------------------------------------------------ #
    # Protocol 2 - leave one tool out (transfer to an unseen machine)
    # ------------------------------------------------------------------ #
    logo = LeaveOneGroupOut()
    summary, predictions, folds2 = run_protocol(
        "leave_one_tool_out", zoo, features, target, groups, logo, logger
    )
    summaries.append(summary)
    prediction_store["leave_one_tool_out"] = predictions
    persist_predictions("leave_one_tool_out", predictions, target, groups)

    # The tool-aware model is additionally scored under the same protocol; for
    # an unseen tool its fixed effects fall back to zero, so this measures how
    # far a shared process relationship transfers.
    summary_tool, predictions_tool, _ = evaluate.summarise_models(
        {"tool_fixed_effects": zoo_with_tool["tool_fixed_effects"]},
        features_with_tool,
        target,
        groups,
        logo,
    )
    summary_tool.insert(0, "protocol", "leave_one_tool_out")
    summaries.append(summary_tool)
    prediction_store["leave_one_tool_out"]["tool_fixed_effects"] = predictions_tool["tool_fixed_effects"]
    logger.info(
        "leave_one_tool_out | tool_fixed_effects | RMSE %.1f | R2 %.3f",
        summary_tool.iloc[0]["rmse"],
        summary_tool.iloc[0]["r2"],
    )

    # ------------------------------------------------------------------ #
    # Protocol 3 - within-tool K-fold (realistic deployment view)
    # ------------------------------------------------------------------ #
    within = protocols.WithinToolKFold()
    summary, predictions, folds3 = run_protocol(
        "within_tool", zoo, features, target, groups, within, logger
    )
    summaries.append(summary)
    prediction_store["within_tool"] = predictions
    persist_predictions("within_tool", predictions, target, groups)

    # ------------------------------------------------------------------ #
    # Protocol 4 - within-tool test folds, pooled training prior
    # ------------------------------------------------------------------ #
    pooled = protocols.WithinToolKFoldPooled()
    summary_pooled, predictions_pooled, _ = evaluate.summarise_models(
        {"tool_fixed_effects": zoo_with_tool["tool_fixed_effects"]},
        features_with_tool,
        target,
        groups,
        pooled,
    )
    summary_pooled.insert(0, "protocol", "within_tool_pooled")
    summaries.append(summary_pooled)
    prediction_store["within_tool_pooled"] = predictions_pooled
    logger.info(
        "within_tool_pooled | tool_fixed_effects | RMSE %.1f | R2 %.3f",
        summary_pooled.iloc[0]["rmse"],
        summary_pooled.iloc[0]["r2"],
    )

    # ------------------------------------------------------------------ #
    # Consolidated result tables
    # ------------------------------------------------------------------ #
    combined = pd.concat(summaries, ignore_index=True)
    data_io.save_table(combined, "results_all_protocols")

    pivot_rmse = combined.pivot_table(index="model", columns="protocol", values="rmse")
    pivot_r2 = combined.pivot_table(index="model", columns="protocol", values="r2")
    data_io.save_table(pivot_rmse.reset_index(), "results_rmse_by_protocol")
    data_io.save_table(pivot_r2.reset_index(), "results_r2_by_protocol")

    logger.info("RMSE by protocol:\n%s", pivot_rmse.round(1).to_string())
    logger.info("R2 by protocol:\n%s", pivot_r2.round(3).to_string())

    # The headline claim of the study: which model is best *within a tool*.
    within_table = combined[combined["protocol"] == "within_tool"].sort_values("rmse")
    data_io.save_table(within_table, "results_within_tool_best")

    # ------------------------------------------------------------------ #
    # Figures
    # ------------------------------------------------------------------ #
    plots.save_figure(plots.plot_protocol_bars(combined), "results_protocol_comparison")

    best_within = within_table.iloc[0]["model"]
    plots.save_figure(
        plots.plot_predicted_vs_actual(
            target.values, prediction_store["within_tool"][best_within], f"{best_within} (within-tool)"
        ),
        "results_predicted_vs_actual",
    )

    logger.info("best model within a tool: %s", best_within)
    logger.info("evaluation finished")


if __name__ == "__main__":
    main()
