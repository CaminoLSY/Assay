"""Command-line entry point for the budgeted audit allocation study."""
from __future__ import annotations

import argparse
import copy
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
from .simulator import run_policy


def _git_commit() -> str:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True
        )
        return out.stdout.strip()
    except Exception:
        return "unknown"


def _summarize(rows: list[dict], keys: list[str]) -> pd.DataFrame:
    frame = pd.DataFrame(rows)
    grouped = frame.groupby(keys, as_index=False).agg(
        n_replications=("mse", "count"),
        mse_mean=("mse", "mean"),
        mse_std=("mse", "std"),
        ci_half_width_mean=("ci_half_width", "mean"),
        ci_half_width_std=("ci_half_width", "std"),
        coverage_mean=("covered", "mean"),
        recall_mean=("recall_at_budget", "mean"),
        recall_std=("recall_at_budget", "std"),
        total_samples_mean=("total_samples", "mean"),
    ).fillna(0.0)
    grouped["mse_se"] = grouped["mse_std"] / np.sqrt(grouped["n_replications"].clip(lower=1))
    return grouped


def _run_main(config: dict, replications: int, policies: list[str], seed: int) -> list[dict]:
    rows: list[dict] = []
    for offset, policy in enumerate(policies):
        for rep in run_policy(config, policy, replications, seed + 101 * offset):
            rows.append({key: value for key, value in rep.items() if key != "samples_per_group"})
    return rows


def _save_figures(main_summary: pd.DataFrame, budget_df: pd.DataFrame, icc_df: pd.DataFrame, out_dir: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    x = np.arange(len(main_summary))
    axes[0].bar(x, main_summary["mse_mean"], yerr=main_summary["mse_se"], capsize=3, color="#4c72b0")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(main_summary["policy"])
    axes[0].set_ylabel("Estimation MSE")
    axes[0].set_title("Estimator MSE (lower is better)")
    axes[0].grid(axis="y", alpha=0.3)
    axes[1].bar(x, main_summary["coverage_mean"], color="#55a868")
    axes[1].axhline(0.95, color="#333333", linestyle="--", linewidth=1, label="nominal 0.95")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(main_summary["policy"])
    axes[1].set_ylim(0, 1.05)
    axes[1].set_ylabel("Empirical coverage")
    axes[1].set_title("95% CI coverage")
    axes[1].legend()
    axes[1].grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_dir / "policy_metrics.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    if not budget_df.empty:
        fig, axes = plt.subplots(1, 2, figsize=(11, 4))
        for policy, group in budget_df.groupby("policy"):
            group = group.sort_values("budget")
            axes[0].plot(group["budget"], group["recall_mean"], marker="o", label=policy)
            axes[1].plot(group["budget"], group["mse_mean"], marker="o", label=policy)
        axes[0].set_xlabel("Budget B")
        axes[0].set_ylabel("Expected error mass captured")
        axes[0].set_title("Recall@B")
        axes[1].set_xlabel("Budget B")
        axes[1].set_ylabel("Estimation MSE")
        axes[1].set_title("MSE vs budget")
        for ax in axes:
            ax.legend()
            ax.grid(alpha=0.3)
        fig.tight_layout()
        fig.savefig(out_dir / "budget_curve.png", dpi=150, bbox_inches="tight")
        plt.close(fig)

    if not icc_df.empty:
        fig, axes = plt.subplots(1, 2, figsize=(11, 4))
        for policy, group in icc_df.groupby("policy"):
            group = group.sort_values("icc")
            axes[0].plot(group["icc"], group["mse_mean"], marker="o", label=policy)
            axes[1].plot(group["icc"], group["ci_half_width_mean"], marker="o", label=policy)
        axes[0].set_xlabel("Intra-cluster correlation (ICC)")
        axes[0].set_ylabel("Estimation MSE")
        axes[0].set_title("MSE vs ICC")
        axes[1].set_xlabel("Intra-cluster correlation (ICC)")
        axes[1].set_ylabel("Mean 95% CI half-width")
        axes[1].set_title("Interval width vs ICC")
        for ax in axes:
            ax.legend()
            ax.grid(alpha=0.3)
        fig.tight_layout()
        fig.savefig(out_dir / "icc_effect.png", dpi=150, bbox_inches="tight")
        plt.close(fig)


def run(config: dict, output_dir: str | None = None, config_path: str | None = None, verbose: bool = True) -> dict:
    out_dir = Path(output_dir or config["output_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)
    policies = list(config["policies"])
    seed = int(config["seed"])

    main_rows = _run_main(config, int(config["replications"]), policies, seed)
    pd.DataFrame(main_rows).to_csv(out_dir / "main_replications.csv", index=False)
    main_summary = _summarize(main_rows, ["policy"])
    main_summary.to_csv(out_dir / "main_summary.csv", index=False)

    budget_rows: list[dict] = []
    for budget in config["budget_curve"]:
        sub = copy.deepcopy(config)
        sub["budget"] = float(budget)
        rows = _run_main(sub, int(config["budget_curve_replications"]), policies, seed + 5000 + int(budget))
        for row in rows:
            row["budget"] = float(budget)
        budget_rows.extend(rows)
    budget_df = _summarize(budget_rows, ["budget", "policy"]).sort_values(["budget", "policy"])
    budget_df.to_csv(out_dir / "budget_curve.csv", index=False)

    icc_rows: list[dict] = []
    for icc in config["icc_values"]:
        sub = copy.deepcopy(config)
        sub["icc"] = float(icc)
        rows = _run_main(sub, int(config["icc_replications"]), policies, seed + 9000 + int(round(float(icc) * 1000)))
        for row in rows:
            row["icc"] = float(icc)
        icc_rows.extend(rows)
    icc_df = _summarize(icc_rows, ["icc", "policy"]).sort_values(["icc", "policy"])
    icc_df.to_csv(out_dir / "icc_sweep.csv", index=False)

    if config.get("save_figures", True):
        _save_figures(main_summary, budget_df, icc_df, out_dir)

    summary = {
        "study": "budgeted_audit_allocation",
        "config": Path(config_path).name if config_path else "default",
        "icc": float(config["icc"]),
        "budget": float(config["budget"]),
        "pilot_per_group": int(config["pilot_per_group"]),
        "replications": int(config["replications"]),
        "main": main_summary.round(5).to_dict(orient="records"),
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    manifest = {
        "study": "budgeted_audit_allocation",
        "config": Path(config_path).name if config_path else "default",
        "command": f"python -m budgeted_audit_allocation.cli --config {config_path or '<default>'}",
        "date_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "git_commit": _git_commit(),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "packages": {"numpy": np.__version__, "pandas": pd.__version__},
        "seed": seed,
        "icc": float(config["icc"]),
        "budget": float(config["budget"]),
        "policies": policies,
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    if verbose:
        print(main_summary.round(5).to_string(index=False))
        print(f"Saved outputs to: {out_dir}")
    return {"main_rows": main_rows, "main_summary": main_summary, "budget": budget_df, "icc": icc_df, "out_dir": out_dir}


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
