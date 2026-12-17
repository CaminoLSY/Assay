"""End-to-end smoke test for the delayed feedback calibration CLI."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd

STUDY_ROOT = Path(__file__).resolve().parents[1]


def test_smoke_cli_produces_all_outputs(tmp_path):
    env = {**os.environ, "MPLBACKEND": "Agg"}
    proc = subprocess.run(
        [
            sys.executable, "-m", "delayed_feedback_calibration.cli",
            "--config", "configs/smoke.yaml",
            "--output", str(tmp_path),
            "--quiet",
        ],
        cwd=STUDY_ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    for name in ("replications.csv", "summary.csv", "manifest.json", "delayed_feedback.png"):
        assert (tmp_path / name).is_file(), name
    summary = pd.read_csv(tmp_path / "summary.csv")
    assert len(summary) == 2 * 4
    assert {"delay", "method", "bias", "rmse", "mean_se", "coverage"} <= set(summary.columns)
    manifest = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["config"] == "smoke.yaml"
    assert manifest["study"] == "delayed_feedback_calibration"
