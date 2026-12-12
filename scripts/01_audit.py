"""Step 1 - audit the raw data before any modelling decision.

Outputs
-------
outputs/tables/audit_*.csv     profiling, imbalance, leakage and gas tables
outputs/figures/audit_*.png    target distribution, equipment and gas effects
outputs/logs/01_audit.log      run log with the headline numbers

Run
---
    python scripts/01_audit.py
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import audit, config, data_io, features, plots  # noqa: E402


def setup_logging(log_name: str) -> logging.Logger:
    """Log to both the console and a file so a run can be audited afterwards."""
    config.LOGS_DIR.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger(log_name)
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s", "%H:%M:%S")

    stream = logging.StreamHandler(sys.stdout)
    stream.setFormatter(formatter)
    logger.addHandler(stream)

    file_handler = logging.FileHandler(config.LOGS_DIR / f"{log_name}.log", encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    return logger


def main() -> None:
    logger = setup_logging("01_audit")
    plots.set_style()

    logger.info("loading raw data from %s", config.RAW_DATA_FILE)
    frame = data_io.load_raw()
    summary = data_io.validate_schema(frame)
    data_io.assert_no_missing_target(frame)

    for key, value in summary.items():
        logger.info("schema | %-20s %s", key, value)

    # ------------------------------------------------------------------ #
    # Column-level profiling
    # ------------------------------------------------------------------ #
    profile = audit.column_profile(frame)
    data_io.save_table(profile, "audit_column_profile")
    logger.info("column profile written: %d columns", len(profile))

    constants = audit.constant_columns(frame)
    logger.info("constant columns (%d): %s", len(constants), constants)

    missing = audit.missingness_table(frame)
    data_io.save_table(missing, "audit_missingness")
    logger.info("columns with missing values: %d", len(missing))

    duplicates = audit.duplicate_report(frame)
    data_io.save_table(duplicates, "audit_duplicates")
    logger.info("duplicate report: %s", duplicates.to_dict("records"))

    # ------------------------------------------------------------------ #
    # Outcome and class balance
    # ------------------------------------------------------------------ #
    target_profile = audit.target_profile(frame)
    data_io.save_table(target_profile, "audit_target_profile")
    ng_row = target_profile.loc[target_profile["statistic"] == "ng_rate", "value"].iloc[0]
    logger.info("NG rate at threshold %d: %.3f%%", config.NG_THRESHOLD, 100 * float(ng_row))

    equipment = audit.categorical_profile(frame)
    data_io.save_table(equipment, "audit_equipment_profile")
    spread = (
        equipment.loc[equipment["column"] == "EQP_ID", "ng_rate_pct"].max()
        - equipment.loc[equipment["column"] == "EQP_ID", "ng_rate_pct"].min()
    )
    logger.info("NG-rate spread across tools: %.2f percentage points", spread)

    # ------------------------------------------------------------------ #
    # Independence and collinearity
    # ------------------------------------------------------------------ #
    correlations = audit.numeric_correlations(frame, top_n=25)
    data_io.save_table(correlations, "audit_top_correlations")
    logger.info("top correlated features:\n%s", correlations.head(8).to_string(index=False))

    pairs_999 = audit.collinearity_pairs(frame, threshold=0.999)
    pairs_98 = audit.collinearity_pairs(frame, threshold=0.98)
    pair_table = pd.DataFrame(
        [
            {"feature_a": a, "feature_b": b, "abs_r": r, "threshold": 0.999}
            for a, b, r in pairs_999
        ]
        + [
            {"feature_a": a, "feature_b": b, "abs_r": r, "threshold": 0.98}
            for a, b, r in pairs_98
        ]
    )
    data_io.save_table(pair_table, "audit_collinear_pairs")
    logger.info("near-duplicate pairs at |r|>=0.999: %d ; at |r|>=0.98: %d", len(pairs_999), len(pairs_98))

    outliers = audit.outlier_summary(frame)
    data_io.save_table(outliers, "audit_outliers")
    logger.info("features with 3xIQR extremes: %d", len(outliers))

    # ------------------------------------------------------------------ #
    # Gas recipe
    # ------------------------------------------------------------------ #
    gas_table = audit.gas_setpoint_table(frame)
    data_io.save_table(gas_table, "audit_gas_setpoints")
    logger.info("gas recipe table:\n%s", gas_table.to_string(index=False))

    total_flow_unique = (frame["CF4"] + frame["O2"]).nunique()
    logger.info("unique values of CF4 + O2: %d (1 means perfectly collinear)", total_flow_unique)

    # ------------------------------------------------------------------ #
    # Figures
    # ------------------------------------------------------------------ #
    plots.save_figure(plots.plot_target_distribution(frame[config.TARGET]), "audit_target_distribution")
    plots.save_figure(plots.plot_target_by_group(frame, "EQP_ID"), "audit_target_by_equipment")
    plots.save_figure(plots.plot_target_by_group(frame, "Chamber ID"), "audit_target_by_chamber")
    plots.save_figure(plots.plot_gas_effect(gas_table), "audit_gas_effect")

    leading = correlations["feature"].head(14).tolist()
    plots.save_figure(plots.plot_correlation_heatmap(frame, leading), "audit_correlation_heatmap")

    feature_matrix, _, _ = features.build_design_matrix(
        features.prepare_dataset(frame), config.ABLATIONS[0]
    )
    logger.info("reference design matrix: %d rows x %d columns", *feature_matrix.shape)
    families = feature_matrix.columns.to_series().map(config.family_of).value_counts()
    logger.info("columns per sensor family:\n%s", families.to_string())

    logger.info("audit finished")


if __name__ == "__main__":
    main()
