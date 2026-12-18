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


NAVY = "#1B365D"
TERRA = "#C85A32"
TEAL = "#2A7B6F"
AMBER = "#D49A2A"
INK = "#0F172A"
MUTED = "#64748B"
SPINE = "#475569"
GRID = "#E2E8F0"

METHOD_STYLE = {
    "naive": ("Naive", TERRA, "-", "D", 2.1),
    "ipw": ("IPW", AMBER, "--", "^", 1.9),
    "dr": ("DR (AIPW)", NAVY, "-", "o", 2.1),
    "calibrated": ("Calibrated KM", TEAL, "-.", "s", 1.9),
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


def _style_axis(ax: plt.Axes) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(True, axis="y", color=GRID, linewidth=0.7, zorder=0)
    ax.set_axisbelow(True)


def _save_figure(summary: pd.DataFrame, out_dir: Path, *, replications: int, population: int) -> None:
    _apply_style()
    fig, axes = plt.subplots(2, 2, figsize=(10.8, 7.4), facecolor="#FFFFFF")
    axes = axes.ravel()
    for ax in axes:
        _style_axis(ax)

    delays = sorted(summary["delay"].unique())
    min_d = min(delays) if delays else 0.0
    max_d = max(delays) if delays else 0.75
    n_delays = len(delays)

    panels = [
        ("bias", "bias_mc_se", "Estimation bias (estimate - truth)", "Bias under selective & delayed feedback"),
        ("rmse", "rmse_mc_se", "RMSE", "Error magnitude (RMSE)"),
        ("coverage", "coverage_mc_se", "95% CI empirical coverage", "95% CI coverage vs. nominal 0.95"),
        ("mean_se", None, "Mean reported 95% CI half-width", "Reported uncertainty (1.96 x mean SE)"),
    ]

    for ax, (column, band_column, ylabel, title) in zip(axes, panels):
        for method in ("dr", "calibrated", "ipw", "naive"):
            group = summary[summary["method"] == method].sort_values("delay")
            if group.empty:
                continue
            label, color, ls, marker, lw = METHOD_STYLE.get(method, (method, NAVY, "-", "o", 1.8))
            values = group[column] * 1.96 if column == "mean_se" else group[column]
            ax.plot(
                group["delay"], values,
                label=label, color=color, linestyle=ls, linewidth=lw,
                marker=marker, markersize=5.0, markeredgecolor="#FFFFFF", markeredgewidth=0.7, zorder=3,
            )
            if band_column is not None:
                band = 1.96 * group[band_column]
                ax.fill_between(
                    group["delay"], values - band, values + band,
                    color=color, alpha=0.15, linewidth=0, zorder=2,
                )
        ax.set_xlabel("Follow-up dropout rate (delay level)", fontsize=9.5, labelpad=5)
        ax.set_ylabel(ylabel, fontsize=9.5, labelpad=6)
        ax.set_title(title, loc="left", fontsize=10.5, fontweight="bold", pad=8)
        ax.set_xticks(delays if n_delays <= 7 else [d for d in delays if round(d * 100) % 15 == 0])
        ax.set_xlim(min_d - 0.03, max_d + 0.04)

    axes[0].axhline(0.0, color=SPINE, linewidth=0.9, zorder=1)
    axes[2].axhspan(0.93, 0.97, color="#F1F5F9", zorder=0)
    axes[2].axhline(0.95, color=SPINE, linestyle="--", linewidth=1.0, zorder=1)
    axes[2].set_ylim(-0.03, 1.06)
    axes[2].text(max_d + 0.01, 0.89, "nominal 0.95", ha="right", fontsize=8.3, color=SPINE)

    naive_grp = summary[summary["method"] == "naive"].sort_values("delay")
    if not naive_grp.empty:
        end_row = naive_grp.iloc[-1]
        axes[0].annotate(
            f"Naive ({end_row['bias']:.3f})",
            xy=(float(end_row["delay"]), float(end_row["bias"])),
            xytext=(-10, -3), textcoords="offset points", ha="right",
            fontsize=8.5, color=TERRA, fontweight="bold", zorder=4,
        )
        axes[1].annotate(
            f"Naive ({end_row['rmse']:.3f})",
            xy=(float(end_row["delay"]), float(end_row["rmse"])),
            xytext=(-10, -3), textcoords="offset points", ha="right",
            fontsize=8.5, color=TERRA, fontweight="bold", zorder=4,
        )
        first_cov = naive_grp.iloc[0]
        if float(first_cov["coverage"]) < 0.5:
            anchor = naive_grp.iloc[min(1, len(naive_grp) - 1)]
            axes[2].annotate(
                f"Naive collapses\n({first_cov['coverage']:.2f} -> {end_row['coverage']:.2f})",
                xy=(float(anchor["delay"]), float(anchor["coverage"])),
                xytext=(0.42, 0.25), textcoords="axes fraction", fontsize=8.5, color=TERRA, fontweight="medium",
                arrowprops={"arrowstyle": "->", "color": TERRA, "lw": 0.9, "shrinkA": 2, "shrinkB": 5},
                zorder=4,
            )

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.955), ncol=4, frameon=False, fontsize=9, columnspacing=1.4)
    fig.suptitle(
        "Selection and censoring bias under delayed outcome feedback",
        x=0.015, ha="left", y=1.025, fontsize=11.5, fontweight="bold", color=INK,
    )
    fig.text(
        0.015, 0.975,
        f"{n_delays} dropout levels (0.00-{max_d:.2f}) · R = {replications} replications, n = {population:,} · bands: ±1.96 Monte Carlo SE",
        ha="left", fontsize=9, color=MUTED,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.91))
    fig.savefig(out_dir / "delayed_feedback.png", dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.14)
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
        _save_figure(
            summary, out_dir,
            replications=int(config["replications"]), population=int(config["population"]),
        )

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
