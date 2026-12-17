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


NAVY = "#1B365D"
TEAL = "#2A7B6F"
TERRA = "#C85A32"
SLATE = "#7A869A"
INK = "#0F172A"
MUTED = "#64748B"
SPINE = "#475569"
GRID = "#E2E8F0"

POLICY_STYLE = {
    "ucb": ("UCB", NAVY, "-", "o", 2.1),
    "stratified": ("Stratified", TEAL, "--", "s", 1.9),
    "uniform": ("Uniform", SLATE, "-.", "^", 1.8),
    "neyman": ("Neyman", TERRA, "-", "D", 2.0),
}


def _apply_style() -> None:
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
        "axes.edgecolor": SPINE,
        "axes.linewidth": 0.85,
        "xtick.color": SPINE,
        "ytick.color": SPINE,
        "xtick.direction": "out",
        "ytick.direction": "out",
        "xtick.major.size": 3.5,
        "ytick.major.size": 3.5,
        "xtick.major.width": 0.8,
        "ytick.major.width": 0.8,
        "text.color": INK,
        "axes.labelcolor": INK,
        "figure.facecolor": "#FFFFFF",
        "axes.facecolor": "#FFFFFF",
    })


def _style_axis(ax: plt.Axes, grid_axis: str = "y") -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(True, axis=grid_axis, color=GRID, linewidth=0.7, zorder=0)
    ax.set_axisbelow(True)


def _save_figures(main_summary: pd.DataFrame, budget_df: pd.DataFrame, icc_df: pd.DataFrame, out_dir: Path) -> None:
    _apply_style()
    order_rank = {"ucb": 0, "stratified": 1, "uniform": 2, "neyman": 3}
    ordered = main_summary.assign(_rank=main_summary["policy"].map(lambda p: order_rank.get(p, 9))).sort_values("_rank").reset_index(drop=True)
    x = np.arange(len(ordered))
    labels = [POLICY_STYLE.get(p, (p, NAVY, "-", "o", 1.8))[0] for p in ordered["policy"]]
    colors = [POLICY_STYLE.get(p, (p, NAVY, "-", "o", 1.8))[1] for p in ordered["policy"]]

    fig, axes = plt.subplots(1, 2, figsize=(10.4, 3.9), facecolor="#FFFFFF")
    for ax in axes:
        _style_axis(ax, grid_axis="y")

    mse_scaled = ordered["mse_mean"].to_numpy(dtype=float) * 1e4
    se_scaled = ordered["mse_se"].to_numpy(dtype=float) * 1e4
    for xi, mv, sv, col in zip(x, mse_scaled, se_scaled, colors):
        axes[0].errorbar(
            xi, mv, yerr=sv, fmt="o", markersize=7.5, color=col,
            markeredgecolor="#FFFFFF", markeredgewidth=0.9,
            ecolor=col, elinewidth=1.7, capsize=4, capthick=1.2, zorder=3,
        )
        axes[0].annotate(
            f"{mv:.2f}", (xi, mv + sv), xytext=(0, 6), textcoords="offset points",
            ha="center", fontsize=8.7, color=col, fontweight="bold",
        )
    ymax_mse = max(float((mse_scaled + se_scaled).max()), 1.0)
    ymin_mse = max(0.0, float((mse_scaled - se_scaled).min()) - 0.14 * ymax_mse)
    axes[0].set_ylim(ymin_mse, ymax_mse * 1.18)
    axes[0].set_xlim(-0.55, len(ordered) - 0.45)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(labels, fontsize=9.5)
    axes[0].set_ylabel(r"Estimation MSE ($\times 10^{-4}$)", fontsize=9.5, labelpad=6)
    axes[0].set_title("Estimation MSE (mean +/- MC SE)", loc="left", fontsize=10.5, fontweight="bold", pad=8)

    axes[1].axhspan(0.93, 0.97, color="#F1F5F9", zorder=0)
    axes[1].axhline(0.95, color=SPINE, linestyle="--", linewidth=1.0, zorder=1)
    cov_colors = [TERRA if p == "neyman" else TEAL for p in ordered["policy"]]
    axes[1].bar(x, ordered["coverage_mean"], width=0.52, color=cov_colors, alpha=0.90, zorder=3)
    for xi, cv, p in zip(x, ordered["coverage_mean"], ordered["policy"]):
        axes[1].text(
            xi, float(cv) + 0.018, f"{cv:.2f}",
            ha="center", va="bottom", fontsize=8.8,
            color=TERRA if p == "neyman" else INK, fontweight="bold" if p == "neyman" else "normal",
        )
    axes[1].text(len(ordered) - 0.42, 0.975, "nominal 0.95", ha="right", fontsize=8.2, color=SPINE)
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(labels, fontsize=9.5)
    axes[1].set_ylim(0.0, 1.09)
    axes[1].set_xlim(-0.55, len(ordered) - 0.45)
    axes[1].set_ylabel("95% CI empirical coverage", fontsize=9.5, labelpad=6)
    axes[1].set_title("Empirical interval coverage", loc="left", fontsize=10.5, fontweight="bold", pad=8)

    n_reps = int(ordered["n_replications"].max()) if not ordered.empty else 300
    fig.suptitle(
        "Audit budget allocation: MSE vs. Wald interval coverage",
        x=0.015, ha="left", y=1.03, fontsize=11.5, fontweight="bold", color=INK,
    )
    fig.text(
        0.015, 0.96,
        f"5 cluster-correlated groups · budget B = 400 · ICC = 0.15 · R = {n_reps} replications",
        ha="left", fontsize=9, color=MUTED,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(out_dir / "policy_metrics.png", dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.14)
    plt.close(fig)

    if not budget_df.empty:
        fig, axes = plt.subplots(1, 2, figsize=(10.4, 3.9), facecolor="#FFFFFF")
        for ax in axes:
            _style_axis(ax, grid_axis="y")
        for policy in ("ucb", "stratified", "uniform", "neyman"):
            group = budget_df[budget_df["policy"] == policy].sort_values("budget")
            if group.empty:
                continue
            label, color, ls, marker, lw = POLICY_STYLE.get(policy, (policy, NAVY, "-", "o", 1.8))
            axes[0].plot(
                group["budget"], group["recall_mean"],
                label=label, color=color, linestyle=ls, linewidth=lw,
                marker=marker, markersize=5.5, markeredgecolor="#FFFFFF", markeredgewidth=0.7, zorder=3,
            )
            axes[1].plot(
                group["budget"], group["mse_mean"] * 1e4,
                label=label, color=color, linestyle=ls, linewidth=lw,
                marker=marker, markersize=5.5, markeredgecolor="#FFFFFF", markeredgewidth=0.7, zorder=3,
            )
        axes[0].set_xlabel("Audit budget B", fontsize=9.5, labelpad=6)
        axes[0].set_ylabel("Expected error mass captured (Recall@B)", fontsize=9.5, labelpad=6)
        axes[0].set_title("Recall@B across budgets", loc="left", fontsize=10.5, fontweight="bold", pad=8)
        axes[1].set_xlabel("Audit budget B", fontsize=9.5, labelpad=6)
        axes[1].set_ylabel(r"Estimation MSE ($\times 10^{-4}$)", fontsize=9.5, labelpad=6)
        axes[1].set_title("MSE convergence with budget", loc="left", fontsize=10.5, fontweight="bold", pad=8)
        handles, leg_labels = axes[0].get_legend_handles_labels()
        fig.legend(handles, leg_labels, loc="upper center", bbox_to_anchor=(0.5, 0.96), ncol=4, frameon=False, fontsize=9, columnspacing=1.4)
        fig.suptitle(
            "Budget scaling curves across allocation policies",
            x=0.015, ha="left", y=1.03, fontsize=11.5, fontweight="bold", color=INK,
        )
        fig.tight_layout(rect=(0, 0, 1, 0.89))
        fig.savefig(out_dir / "budget_curve.png", dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.14)
        plt.close(fig)

    if not icc_df.empty:
        fig, axes = plt.subplots(1, 2, figsize=(10.4, 3.9), facecolor="#FFFFFF")
        for ax in axes:
            _style_axis(ax, grid_axis="y")
        for policy in ("ucb", "stratified", "uniform", "neyman"):
            group = icc_df[icc_df["policy"] == policy].sort_values("icc")
            if group.empty:
                continue
            label, color, ls, marker, lw = POLICY_STYLE.get(policy, (policy, NAVY, "-", "o", 1.8))
            axes[0].plot(
                group["icc"], group["mse_mean"] * 1e4,
                label=label, color=color, linestyle=ls, linewidth=lw,
                marker=marker, markersize=5.5, markeredgecolor="#FFFFFF", markeredgewidth=0.7, zorder=3,
            )
            axes[1].plot(
                group["icc"], group["ci_half_width_mean"],
                label=label, color=color, linestyle=ls, linewidth=lw,
                marker=marker, markersize=5.5, markeredgecolor="#FFFFFF", markeredgewidth=0.7, zorder=3,
            )
        axes[0].set_xlabel("Intra-cluster correlation (ICC)", fontsize=9.5, labelpad=6)
        axes[0].set_ylabel(r"Estimation MSE ($\times 10^{-4}$)", fontsize=9.5, labelpad=6)
        axes[0].set_title("Estimation MSE vs. ICC", loc="left", fontsize=10.5, fontweight="bold", pad=8)
        axes[1].set_xlabel("Intra-cluster correlation (ICC)", fontsize=9.5, labelpad=6)
        axes[1].set_ylabel("Mean 95% CI half-width", fontsize=9.5, labelpad=6)
        axes[1].set_title("Interval width vs. ICC", loc="left", fontsize=10.5, fontweight="bold", pad=8)
        handles, leg_labels = axes[0].get_legend_handles_labels()
        fig.legend(handles, leg_labels, loc="upper center", bbox_to_anchor=(0.5, 0.96), ncol=4, frameon=False, fontsize=9, columnspacing=1.4)
        fig.suptitle(
            "Sensitivity to intra-cluster error correlation (ICC)",
            x=0.015, ha="left", y=1.03, fontsize=11.5, fontweight="bold", color=INK,
        )
        fig.tight_layout(rect=(0, 0, 1, 0.89))
        fig.savefig(out_dir / "icc_effect.png", dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.14)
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
