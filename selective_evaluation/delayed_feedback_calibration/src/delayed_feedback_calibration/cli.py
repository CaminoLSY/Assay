"""Command-line entry point for the delayed feedback calibration study."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import platform
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .config import load_config
from .estimators import METHODS, simulate_replication, summarize_replications


def _git_commit() -> str:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True
        )
        return out.stdout.strip()
    except Exception:
        return "unknown"


def _save_figure(summary: pd.DataFrame, out_dir: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for method in METHODS:
        group = summary[summary["method"] == method].sort_values("delay")
        axes[0].plot(group["delay"], group["bias"], marker="o", label=method)
        axes[1].plot(group["delay"], group["coverage"], marker="o", label=method)
    axes[0].axhline(0.0, color="#333333", linewidth=0.8)
    axes[0].set_xlabel("delay level")
    axes[0].set_ylabel("bias (estimate - truth)")
    axes[0].set_title("Bias under delayed feedback")
    axes[1].axhline(0.95, color="#333333", linestyle="--", linewidth=1, label="nominal 0.95")
    axes[1].set_xlabel("delay level")
    axes[1].set_ylabel("empirical coverage")
    axes[1].set_ylim(0, 1.05)
    axes[1].set_title("95% CI coverage")
    for ax in axes:
        ax.legend(fontsize=8)
        ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_dir / "delayed_feedback.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def run(config: dict, output_dir: str | None = None, config_path: str | None = None, verbose: bool = True) -> dict:
    out_dir = Path(output_dir or config["output_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for delay_index, delay in enumerate(config["delay_values"]):
        for rep in range(int(config["replications"])):
            seed = int(config["seed"]) + 10_000 * delay_index + rep
            raw = simulate_replication(config, float(delay), seed)
            for method in METHODS:
                rows.append({
                    "delay": float(delay),
                    "method": method,
                    "estimate": raw[f"{method}_est"],
                    "se": raw[f"{method}_se"],
                    "theta_true": raw["theta_true"],
                    "covered": raw[f"{method}_covered"],
                })
    frame = pd.DataFrame(rows)
    frame.to_csv(out_dir / "replications.csv", index=False)
    summary = summarize_replications(frame)
    summary.to_csv(out_dir / "summary.csv", index=False)
    if config.get("save_figures", True):
        _save_figure(summary, out_dir)

    manifest = {
        "study": "delayed_feedback_calibration",
        "config": Path(config_path).name if config_path else "default",
        "command": f"python -m delayed_feedback_calibration.cli --config {config_path or '<default>'}",
        "date_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "git_commit": _git_commit(),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "packages": {"numpy": np.__version__, "pandas": pd.__version__},
        "seed": int(config["seed"]),
        "population": int(config["population"]),
        "replications": int(config["replications"]),
        "delay_values": [float(x) for x in config["delay_values"]],
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    if verbose:
        print(summary.round(4).to_string(index=False))
        print(f"Saved outputs to: {out_dir}")
    return {"summary": summary, "replications": frame, "out_dir": out_dir}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True)
    parser.add_argument("--output", default=None)
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)
    config = load_config(args.config)
    run(config, output_dir=args.output, config_path=args.config, verbose=not args.quiet)
    return 0


if __name__ == "__main__":
    sys.exit(main())
