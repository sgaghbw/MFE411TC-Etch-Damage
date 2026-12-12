"""Central configuration for the MFE411TC Etch E-SD-Damage study.

Why a single configuration module
---------------------------------
Every script in this repository imports its paths, random seeds, column-group
definitions and modelling constants from here.  A single source of truth is
what allows another user to reproduce the reported numbers exactly, which is
an explicit requirement of the assessment (reproducibility criterion).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List

# --------------------------------------------------------------------------- #
# Paths
# --------------------------------------------------------------------------- #
PROJECT_ROOT: Path = Path(__file__).resolve().parents[1]
DATA_RAW_DIR: Path = PROJECT_ROOT / "data" / "raw"
DATA_PROCESSED_DIR: Path = PROJECT_ROOT / "data" / "processed"
OUTPUT_DIR: Path = PROJECT_ROOT / "outputs"
FIGURES_DIR: Path = OUTPUT_DIR / "figures"
TABLES_DIR: Path = OUTPUT_DIR / "tables"
LOGS_DIR: Path = OUTPUT_DIR / "logs"

RAW_DATA_FILE: Path = DATA_RAW_DIR / "Etch.csv"

for _directory in (DATA_PROCESSED_DIR, FIGURES_DIR, TABLES_DIR, LOGS_DIR):
    _directory.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------------------------------- #
# Reproducibility
# --------------------------------------------------------------------------- #
RANDOM_SEED: int = 42
N_SPLITS: int = 5          # folds used by every cross-validation routine
N_REPEATS: int = 5         # repeats used by the seed-sensitivity experiment
N_BOOTSTRAP: int = 1000    # resamples used for confidence intervals

# --------------------------------------------------------------------------- #
# Problem definition
# --------------------------------------------------------------------------- #
TARGET: str = "Y"
# The scenario pack defines an inspection result as NG when the defect count
# exceeds 400.  The threshold turns the regression task into a secondary
# classification task with the same operational meaning.
NG_THRESHOLD: int = 400

# Columns that identify the equipment rather than describe the process.
ID_COLUMNS: List[str] = ["EQP_ID", "Chamber ID"]
# Process set-points that are recorded per run.
SETPOINT_COLUMNS: List[str] = ["CF4", "O2", "AT TIMES"]

# Engineered gas feature: CF4 fraction of the total gas flow.  Because
# CF4 + O2 is constant in every run, this single ratio carries all the
# information of the two raw flows without the perfect collinearity.
CF4_SHARE: str = "cf4_share"

# --------------------------------------------------------------------------- #
# Sensor families
# --------------------------------------------------------------------------- #
# Column names follow the pattern <FAMILY>_<STATISTIC>_<CHANNEL>, e.g.
# APC_POS_AVE_03.  Grouping by family is required because the AVE / MAX / MIN
# statistics of the same sensor are almost perfectly collinear; importance must
# therefore be attributed to a whole family rather than to single columns.
SENSOR_FAMILIES: List[str] = [
    "APC_POS",
    "BC_FLOW",
    "BTM_TP_BUS",
    "BTM_TP_PT",
    "RF_BI_M",
    "RF_BI_F",
    "RF_BI_R",
    "RF_BI_T",
    "RF_BI_VPP",
    "RF_SO_T",
    "RF_SO_VPP",
    "BC_PRESSURE",
]


def family_of(column: str) -> str:
    """Return the sensor family of a column, or 'OTHER' when not matched.

    The match is done on the longest family prefix so that e.g.
    'BTM_TP_BUS_AVE_01' is not mistaken for 'BTM_TP'.  Engineered and set-point
    columns are mapped explicitly because lumping the gas recipe into 'OTHER'
    would hide the single most important driver behind a generic label.
    """
    special = {
        CF4_SHARE: "GAS_RECIPE",
        "AT TIMES": "RESIDENCE_TIME",
        "gas_total": "GAS_TOTAL",
    }
    if column in special:
        return special[column]

    for family in sorted(SENSOR_FAMILIES, key=len, reverse=True):
        if column.startswith(family):
            return family
    return "OTHER"


@dataclass(frozen=True)
class ExperimentConfig:
    """Container for the settings of one modelling experiment."""

    name: str
    use_equipment_ids: bool = False
    use_gas_features: bool = True
    drop_collinear: bool = True
    notes: str = ""


# Ablation grid: each entry removes or adds one design decision so that its
# marginal effect on predictive performance can be measured in isolation.
ABLATIONS: List[ExperimentConfig] = [
    ExperimentConfig(
        name="full",
        use_equipment_ids=False,
        use_gas_features=True,
        drop_collinear=True,
        notes="Reference design: gas ratio features, collinearity handled.",
    ),
    ExperimentConfig(
        name="with_equipment_ids",
        use_equipment_ids=True,
        use_gas_features=True,
        drop_collinear=True,
        notes="Adds EQP_ID / Chamber ID to expose equipment leakage.",
    ),
    ExperimentConfig(
        name="no_gas_features",
        use_gas_features=False,
        drop_collinear=True,
        notes="Removes CF4 / O2 so the gas chemistry contribution can be sized.",
    ),
    ExperimentConfig(
        name="no_collinear_filter",
        drop_collinear=False,
        notes="Keeps every raw sensor column, including near-duplicates.",
    ),
]
