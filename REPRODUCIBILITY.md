# Reproducibility

How to recreate every number and figure in Assay. Full result tables are in [RESULTS.md](RESULTS.md); each study's `results/` folder holds the committed raw CSV/JSON files, figures, and a `manifest.json` recording the command, seed, package versions, and git commit at run time.

## Environment

- Python >= 3.10. CI runs Python 3.12 on `ubuntu-latest` with `ruff==0.16.4` and `pytest==9.1.1`; the committed full runs used Python 3.14.6 on Windows 11 (numpy 2.5.1, pandas 3.0.5). Both studies are CPU-only and need only `numpy`, `pandas`, `matplotlib`, and `pyyaml`.
- Install both studies from the repository root:

```bash
for p in $(find . -name pyproject.toml -not -path './.git/*' | sort); do
  python -m pip install -e "$(dirname "$p")"
done
```

- CI runs `ruff check .` and `pytest -q <study-dir>` separately for each study (5 tests per study). Figures are rendered with the non-interactive `Agg` backend.

## 1. Delayed feedback calibration

Directory: `selective_evaluation/delayed_feedback_calibration/`

```bash
cd selective_evaluation/delayed_feedback_calibration
python -m pip install -e .

# Fast CPU smoke test (20 replications, 2 dropout levels)
python -m delayed_feedback_calibration.cli --config configs/smoke.yaml --output results_smoke

# Full run: 16 dropout levels x 300 replications (about 2 minutes on CPU)
python -m delayed_feedback_calibration.cli --config configs/full.yaml --output results
```

- **Design and seeds** (`configs/full.yaml`): `population: 1500`, `replications: 300`, `delay_values: [0.0, 0.05, ..., 0.75]` (16 levels), `horizon: 1.0`, `n_bins: 5`, `seed: 0`. Replication `rep` at delay index `k` uses seed `seed + 10000 * k + rep`.
- **Outputs**: `results/replications.csv` (one row per delay × method × replication), `summary.csv` (bias, RMSE, mean reported SE, coverage, plus `bias_mc_se`, `rmse_mc_se`, `coverage_mc_se`), `manifest.json`, and `delayed_feedback.png` (four panels with ±1.96 Monte Carlo SE bands).
- **Notes**: fully synthetic; no external datasets or models. Monte Carlo standard errors are computed from the 300 replications; the reported-interval panel shows `1.96 × mean_se`.

## 2. Budgeted audit allocation

Directory: `selective_evaluation/budgeted_audit_allocation/`

```bash
cd selective_evaluation/budgeted_audit_allocation
python -m pip install -e .

# Fast CPU smoke test
python -m budgeted_audit_allocation.cli --config configs/smoke.yaml --output results_smoke

# Full run: main setting + budget and ICC sweeps (about 1 minute on CPU)
python -m budgeted_audit_allocation.cli --config configs/full.yaml --output results
```

- **Design and seeds** (`configs/full.yaml`): five groups with population weights `[0.30, 0.25, 0.20, 0.15, 0.10]`, costs `1.0–3.0`, cluster size 10, shared pilot of 12 clusters per group; main setting `ICC = 0.15`, `budget = 400`, 300 replications, `seed = 0`; budget and ICC sweeps use 100 replications per cell.
- **Outputs**: `results/main_summary.csv`, `main_replications.csv`, `budget_curve.csv`, `icc_sweep.csv`, `summary.json`, `manifest.json`, and the figures `policy_metrics.png`, `budget_curve.png`, `icc_effect.png`.
- **Notes**: superpopulation beta-binomial cluster counts sampled with replacement and no finite-population correction; the interval is a Wald interval `theta_hat ± 1.96 * sqrt(sum_g w_g^2 s_g^2 / n_g)`. Fully synthetic; no external datasets or models.

## Verification

```bash
ruff check .
(cd selective_evaluation/delayed_feedback_calibration && pytest -q)
(cd selective_evaluation/budgeted_audit_allocation && pytest -q)
```

CI runs the same steps on every push (Python 3.12, CPU). Re-running a full command rewrites the tracked outputs in `results/`; compare `manifest.json` to see the exact run that produced the committed files.
