"""Data loading, validation and persistence helpers.

The module is deliberately thin: it loads the raw CSV exactly as delivered in
the scenario pack, performs structural validation, and writes derived tables to
`data/processed`.  All data cleaning decisions that change the modelling
matrix live in `features.py` so that the audit stage can inspect the data
before any transformation is applied.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List

import pandas as pd

from . import config


class DataValidationError(RuntimeError):
    """Raised when the raw dataset does not match the expected schema."""


def load_raw(path: Path | None = None) -> pd.DataFrame:
    """Load the raw Etch dataset.

    Parameters
    ----------
    path:
        Optional override of the CSV location.  Defaults to the file declared
        in `config.RAW_DATA_FILE`.

    Returns
    -------
    pandas.DataFrame
        Raw table with the original column names preserved.

    Raises
    ------
    FileNotFoundError
        If the CSV is missing.  The dataset is intentionally not committed to
        the repository (see `data/README.md`), so this is the expected failure
        mode for a fresh clone.
    """
    csv_path = Path(path) if path is not None else config.RAW_DATA_FILE
    if not csv_path.exists():
        raise FileNotFoundError(
            f"Raw data not found at {csv_path}. "
            "See data/README.md for the controlled download instructions."
        )

    # utf-8-sig strips the byte-order mark that the exporter leaves on the
    # first header cell; without it the target column would be named '\ufeffY'.
    frame = pd.read_csv(csv_path, encoding="utf-8-sig")
    frame.columns = [str(column).strip() for column in frame.columns]
    return frame


def validate_schema(frame: pd.DataFrame) -> Dict[str, object]:
    """Check that the loaded table satisfies the assumptions of the study.

    The function returns a small summary dictionary instead of printing so the
    caller can decide how to report the result (console, log file, test).
    """
    problems: List[str] = []

    if config.TARGET not in frame.columns:
        problems.append(f"target column '{config.TARGET}' is missing")

    missing_ids = [column for column in config.ID_COLUMNS if column not in frame.columns]
    if missing_ids:
        problems.append(f"identifier columns missing: {missing_ids}")

    duplicate_rows = int(frame.duplicated().sum())
    if problems:
        raise DataValidationError("; ".join(problems))

    summary: Dict[str, object] = {
        "n_rows": int(frame.shape[0]),
        "n_columns": int(frame.shape[1]),
        "n_numeric": int(frame.select_dtypes("number").shape[1]),
        "n_duplicate_rows": duplicate_rows,
        "target_min": float(frame[config.TARGET].min()),
        "target_max": float(frame[config.TARGET].max()),
        "target_mean": float(frame[config.TARGET].mean()),
        "ng_count": int((frame[config.TARGET] > config.NG_THRESHOLD).sum()),
        "ng_rate": float((frame[config.TARGET] > config.NG_THRESHOLD).mean()),
    }
    return summary


def assert_no_missing_target(frame: pd.DataFrame) -> None:
    """Fail fast when the outcome variable contains missing values."""
    n_missing = int(frame[config.TARGET].isna().sum())
    if n_missing:
        raise DataValidationError(f"{n_missing} rows have a missing target value")


def save_table(frame: pd.DataFrame, name: str, directory: Path | None = None) -> Path:
    """Persist a result table under `outputs/tables` (or a custom directory)."""
    target_dir = Path(directory) if directory is not None else config.TABLES_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    out_path = target_dir / f"{name}.csv"
    frame.to_csv(out_path, index=False, encoding="utf-8-sig")
    return out_path
