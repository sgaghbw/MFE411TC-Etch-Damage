"""Run the complete analysis pipeline in the correct order.

Usage
-----
    python scripts/run_all.py

The runner stops on the first failing step so a partial failure cannot be
mistaken for a complete run.  Every step writes its own log under
`outputs/logs`, which makes a failed step easy to locate.
"""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

STEPS = [
    ("01_audit.py", "Profile the raw data and write the audit tables"),
    ("02_engineer_features.py", "Build and persist the design matrix"),
    ("03_train_evaluate.py", "Evaluate every model under four protocols"),
    ("04_explain.py", "Attribute importance and quantify effect heterogeneity"),
    ("05_robustness.py", "Ablations, seed sensitivity and bootstrap intervals"),
]


def main() -> int:
    print(f"project root: {PROJECT_ROOT}")
    for index, (script, description) in enumerate(STEPS, start=1):
        path = PROJECT_ROOT / "scripts" / script
        if not path.exists():
            print(f"[{index}/{len(STEPS)}] MISSING {script}")
            return 1

        print(f"\n[{index}/{len(STEPS)}] {script} - {description}")
        started = time.perf_counter()
        result = subprocess.run([sys.executable, str(path)], cwd=PROJECT_ROOT)
        elapsed = time.perf_counter() - started

        if result.returncode != 0:
            print(f"FAILED after {elapsed:.1f}s - see outputs/logs/{script.replace('.py', '.log')}")
            return result.returncode
        print(f"done in {elapsed:.1f}s")

    print("\nall steps completed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
