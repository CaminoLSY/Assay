"""End-to-end smoke test for the budgeted audit allocation CLI."""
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
            sys.executable, "-m", "budgeted_audit_allocation.cli",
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
    for name in (
        "main_replications.csv",
        "main_summary.csv",
        "budget_curve.csv",
        "icc_sweep.csv",
        "summary.json",
        "manifest.json",
        "policy_metrics.png",
        "budget_curve.png",
        "icc_effect.png",
    ):
        assert (tmp_path / name).is_file(), name
    summary = json.loads((tmp_path / "summary.json").read_text(encoding="utf-8"))
    assert summary["study"] == "budgeted_audit_allocation"
    assert {row["policy"] for row in summary["main"]} == {"uniform", "stratified", "neyman", "ucb"}
    main = pd.read_csv(tmp_path / "main_summary.csv")
    assert len(main) == 4
    assert ((main["coverage_mean"] >= 0.0) & (main["coverage_mean"] <= 1.0)).all()
    manifest = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["config"] == "smoke.yaml"
