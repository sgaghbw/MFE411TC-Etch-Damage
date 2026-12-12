"""Step 2 - build the reference design matrix and persist it.

The engineered table and the design matrix are written to `data/processed` so
that the modelling scripts can be re-run without repeating the cleaning steps,
and so that a reviewer can inspect exactly which columns entered which model.

Run
---
    python scripts/02_engineer_features.py
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import config, data_io, features  # noqa: E402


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


def main() -> None:
    logger = setup_logging("02_engineer_features")
    frame = data_io.load_raw()
    engineered = features.prepare_dataset(frame)

    engineered.to_csv(config.DATA_PROCESSED_DIR / "etch_engineered.csv", index=False, encoding="utf-8-sig")
    logger.info("engineered table written: %d x %d", *engineered.shape)

    reference = config.ABLATIONS[0]
    matrix, target, groups = features.build_design_matrix(engineered, reference)
    logger.info("reference design matrix: %d x %d", *matrix.shape)
    logger.info("dropped near-duplicate columns via the |r| >= 0.999 filter")

    # The cleaned design matrix is persisted together with the target and the
    # grouping variable so that every downstream script starts from the same
    # bytes, not from a re-computation that could drift.
    export = matrix.copy()
    export[config.TARGET] = target.values
    export["_group_eqp"] = groups.values
    export.to_csv(
        config.DATA_PROCESSED_DIR / "design_matrix_reference.csv",
        index=False,
        encoding="utf-8-sig",
    )

    dictionary = features.describe_feature_set(matrix)
    data_io.save_table(dictionary, "feature_dictionary")

    families = dictionary.groupby("family").size().reset_index(name="n_features")
    data_io.save_table(families, "feature_family_counts")
    logger.info("features per family:\n%s", families.to_string(index=False))

    # Report the collinearity that was removed, for the report appendix.
    _, removed = features.drop_collinear_columns(
        engineered.drop(columns=[config.TARGET]),
        threshold=0.999,
        protected=["EQP_ID", "Chamber ID", "gas_total"],
    )
    if removed:
        import pandas as pd

        table = pd.DataFrame(removed, columns=["retained", "removed", "abs_r"])
        data_io.save_table(table, "collinearity_removed")
        logger.info("removed %d near-duplicate columns", len(table))
    logger.info("feature engineering finished")


if __name__ == "__main__":
    main()
