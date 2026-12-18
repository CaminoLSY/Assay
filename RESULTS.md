# Results

Full numerical tables for the two simulation studies in Assay. Every value is read from the committed `results/` files; commands and environments are in [REPRODUCIBILITY.md](REPRODUCIBILITY.md).

## 1. Delayed feedback calibration

Protocol: 1,500 units per replication with a binary channel and continuous risk score; selection into the observed log depends on channel and score; event times are exponential with channel/score-dependent rates; a fraction `delay` of selected units drops out early (uniform censoring before horizon `H = 1.0`). Target: population event probability by `H`. Four estimators: `naive`, `ipw`, `dr`, and `calibrated`. 16 delay levels from 0.00 to 0.75 in steps of 0.05, 300 replications per level, seed 0. Config: `selective_evaluation/delayed_feedback_calibration/configs/full.yaml`.

### Bias and empirical 95% CI coverage (cell = bias / coverage)

| Delay | Naive | IPW | DR (AIPW) | Calibrated KM |
|---:|---|---|---|---|
| 0.00 | -0.050 / 0.143 | -0.001 / 1.000 | -0.001 / 0.967 | -0.005 / 0.953 |
| 0.05 | -0.060 / 0.063 | 0.001 / 1.000 | 0.001 / 0.963 | -0.003 / 0.943 |
| 0.10 | -0.071 / 0.017 | 0.001 / 1.000 | 0.000 / 0.970 | -0.003 / 0.950 |
| 0.15 | -0.084 / 0.000 | 0.000 / 1.000 | 0.000 / 0.947 | -0.004 / 0.927 |
| 0.20 | -0.096 / 0.000 | 0.000 / 1.000 | 0.000 / 0.967 | -0.004 / 0.937 |
| 0.25 | -0.109 / 0.000 | 0.000 / 0.997 | 0.000 / 0.980 | -0.004 / 0.947 |
| 0.30 | -0.121 / 0.000 | -0.001 / 1.000 | -0.001 / 0.953 | -0.005 / 0.920 |
| 0.35 | -0.133 / 0.000 | -0.001 / 0.997 | -0.001 / 0.967 | -0.005 / 0.927 |
| 0.40 | -0.146 / 0.000 | -0.002 / 0.997 | -0.002 / 0.967 | -0.005 / 0.947 |
| 0.45 | -0.157 / 0.000 | -0.001 / 1.000 | -0.001 / 0.977 | -0.005 / 0.953 |
| 0.50 | -0.169 / 0.000 | -0.000 / 0.993 | -0.000 / 0.950 | -0.004 / 0.933 |
| 0.55 | -0.182 / 0.000 | -0.001 / 0.990 | -0.001 / 0.967 | -0.005 / 0.933 |
| 0.60 | -0.194 / 0.000 | -0.001 / 0.997 | -0.002 / 0.973 | -0.006 / 0.933 |
| 0.65 | -0.204 / 0.000 | 0.001 / 0.990 | 0.000 / 0.983 | -0.003 / 0.927 |
| 0.70 | -0.218 / 0.000 | -0.001 / 0.990 | -0.001 / 0.963 | -0.006 / 0.933 |
| 0.75 | -0.228 / 0.000 | 0.001 / 1.000 | 0.001 / 0.967 | -0.004 / 0.943 |

### RMSE and mean reported 95% CI half-width (cell = RMSE / 1.96 × mean SE)

| Delay | Naive | IPW | DR (AIPW) | Calibrated KM |
|---:|---|---|---|---|
| 0.00 | 0.0520 / 0.0324 | 0.0155 / 0.0532 | 0.0154 / 0.0326 | 0.0162 / 0.0302 |
| 0.05 | 0.0621 / 0.0325 | 0.0172 / 0.0540 | 0.0170 / 0.0336 | 0.0174 / 0.0306 |
| 0.10 | 0.0733 / 0.0326 | 0.0167 / 0.0545 | 0.0165 / 0.0348 | 0.0167 / 0.0312 |
| 0.15 | 0.0860 / 0.0328 | 0.0183 / 0.0555 | 0.0179 / 0.0360 | 0.0178 / 0.0319 |
| 0.20 | 0.0974 / 0.0328 | 0.0178 / 0.0559 | 0.0176 / 0.0370 | 0.0179 / 0.0323 |
| 0.25 | 0.1102 / 0.0330 | 0.0182 / 0.0570 | 0.0180 / 0.0382 | 0.0173 / 0.0327 |
| 0.30 | 0.1224 / 0.0330 | 0.0189 / 0.0577 | 0.0190 / 0.0394 | 0.0185 / 0.0333 |
| 0.35 | 0.1345 / 0.0330 | 0.0202 / 0.0587 | 0.0199 / 0.0409 | 0.0196 / 0.0342 |
| 0.40 | 0.1471 / 0.0330 | 0.0192 / 0.0597 | 0.0189 / 0.0423 | 0.0187 / 0.0349 |
| 0.45 | 0.1582 / 0.0330 | 0.0188 / 0.0607 | 0.0186 / 0.0436 | 0.0193 / 0.0358 |
| 0.50 | 0.1694 / 0.0330 | 0.0217 / 0.0617 | 0.0218 / 0.0453 | 0.0205 / 0.0366 |
| 0.55 | 0.1826 / 0.0330 | 0.0223 / 0.0632 | 0.0223 / 0.0470 | 0.0217 / 0.0378 |
| 0.60 | 0.1947 / 0.0329 | 0.0224 / 0.0644 | 0.0223 / 0.0487 | 0.0216 / 0.0388 |
| 0.65 | 0.2052 / 0.0329 | 0.0233 / 0.0661 | 0.0228 / 0.0509 | 0.0219 / 0.0402 |
| 0.70 | 0.2183 / 0.0327 | 0.0252 / 0.0675 | 0.0249 / 0.0528 | 0.0236 / 0.0414 |
| 0.75 | 0.2290 / 0.0326 | 0.0252 / 0.0698 | 0.0253 / 0.0556 | 0.0230 / 0.0431 |

Across the full 16-level grid, naive bias moves from -0.050 to -0.228 and its coverage drops from 0.143 to 0.000; the three corrected estimators keep maximum absolute bias 0.002-0.006 and coverage 0.92-1.00. Monte Carlo SE columns (`bias_mc_se`, `rmse_mc_se`, `coverage_mc_se`) are in `summary.csv`.

Raw files: `selective_evaluation/delayed_feedback_calibration/results/summary.csv`, `replications.csv`, `manifest.json`.

## 2. Budgeted audit allocation

Protocol: five cluster-correlated groups with population weights 0.30, 0.25, 0.20, 0.15, 0.10; per-cluster costs 1.0 to 3.0; cluster size 10; superpopulation beta-binomial cluster error counts (sampled with replacement, no finite-population correction) with intra-cluster correlation `ICC`. Shared pilot of 12 clusters per group; estimate is a stratified mean with Wald 95% interval. Main setting: `ICC = 0.15`, budget 400, 300 replications, seed 0. Config: `selective_evaluation/budgeted_audit_allocation/configs/full.yaml`.

### Main setting (`B = 400`, `ICC = 0.15`, `R = 300`)

| Policy | Replications | MSE | MSE MC SE | Mean CI half-width | Coverage | Recall@B | Mean samples |
|---|---:|---:|---:|---:|---:|---:|---:|
| uniform | 300 | 7.97e-05 | 6.51e-06 | 0.01694 | 0.940 | 0.0599 | 219.8 |
| stratified | 300 | 7.63e-05 | 5.88e-06 | 0.01697 | 0.950 | 0.0572 | 228.0 |
| neyman | 300 | 1.05e-04 | 8.12e-06 | 0.01609 | 0.857 | 0.0628 | 206.8 |
| ucb | 300 | 7.22e-05 | 5.42e-06 | 0.01644 | 0.940 | 0.0597 | 219.0 |

MSE differences across policies are within replication noise. Pilot Neyman gives slightly narrower intervals but its Wald interval under-covers (0.857; 0.75 at `ICC = 0.30`), while stratified stays at 0.95.

### Budget sweep: empirical 95% CI coverage (100 replications per cell)

| budget | uniform | stratified | neyman | ucb |
|---:|---:|---:|---:|---:|
| 150 | 0.98 | 0.88 | 0.91 | 0.95 |
| 300 | 0.94 | 0.95 | 0.85 | 0.91 |
| 600 | 0.97 | 0.97 | 0.90 | 0.95 |
| 1000 | 0.94 | 0.95 | 0.88 | 0.98 |

### ICC sweep: empirical 95% CI coverage (100 replications per cell)

| icc | uniform | stratified | neyman | ucb |
|---:|---:|---:|---:|---:|
| 0 | 0.96 | 0.93 | 0.93 | 0.95 |
| 0.1 | 0.97 | 0.94 | 0.88 | 0.94 |
| 0.2 | 0.89 | 0.96 | 0.86 | 0.90 |
| 0.3 | 0.94 | 0.94 | 0.75 | 0.90 |

Raw files: `selective_evaluation/budgeted_audit_allocation/results/main_summary.csv`, `main_replications.csv`, `budget_curve.csv`, `icc_sweep.csv`, `summary.json`, `manifest.json`.

## Notes

- Both studies are synthetic simulations with fixed seeds and parametric designs; estimates and coverage describe these setups only.
- Full runs overwrite the tracked CSVs and figures in `results/`; the committed `manifest.json` records the command, seed, package versions, and commit at run time.
