# Delayed feedback calibration

Synthetic study of selective exposure and delayed outcome feedback: comparing naive truncation with selection and censoring corrections as follow-up drops.

## Setup

1500 units per replication with a binary channel and a continuous risk score. Selection into the observed log depends on both channel and score; event times are exponential with channel/score-dependent rates; a fraction `delay` of selected units drops out early (uniform censoring before the horizon), while the rest are followed through horizon H=1. Target: population event probability by H. Four estimators:

- `naive`: event fraction among selected units, treating censored units as non-events.
- `ipw`: inverse selection propensity (logistic regression on the full frame) times Kaplan-Meier censoring survival.
- `dr`: AIPW with a weighted linear outcome model on the IPCW pseudo-outcome plus the IPW residual correction.
- `calibrated`: population-weighted binned Kaplan-Meier cumulative incidence, with bins from the estimated selection propensity.

300 replications per delay level across 16 levels from 0.00 to 0.75 in steps of 0.05 (`configs/full.yaml`).

## Results

Anchor levels (full 16-level grid in `results/summary.csv` and the figure):

| delay | naive bias / coverage | ipw bias / coverage | dr bias / coverage | calibrated bias / coverage |
|---:|---:|---:|---:|---:|
| 0.00 | -0.050 / 0.14 | -0.001 / 1.00 | -0.001 / 0.97 | -0.005 / 0.95 |
| 0.25 | -0.109 / 0.00 | 0.000 / 1.00 | 0.000 / 0.98 | -0.004 / 0.95 |
| 0.50 | -0.169 / 0.00 | 0.000 / 0.99 | 0.000 / 0.95 | -0.004 / 0.93 |
| 0.75 | -0.228 / 0.00 | 0.001 / 1.00 | 0.001 / 0.97 | -0.004 / 0.94 |

Naive truncation accumulates bias as follow-up drops and its 95% intervals collapse; the three corrections stay near zero bias (max absolute bias 0.002-0.006 across the full grid). IPW intervals are conservative (mean SE 0.027-0.036 vs DR 0.017-0.028) while empirical coverage stays 0.92-1.00.

![delayed feedback](results/delayed_feedback.png)
*Figure: Estimation bias, RMSE, empirical 95% CI coverage, and mean reported 95% CI half-width across 16 follow-up dropout levels (`0.00-0.75`; `R = 300` replications, `n = 1,500`). Shaded bands are ±1.96 Monte Carlo SE computed from the 300 replications.*

Full table: `results/summary.csv`; replication-level rows: `results/replications.csv`.

## Run

```bash
pip install -e .
python -m delayed_feedback_calibration.cli --config configs/smoke.yaml --output results_smoke
```

Smoke runs in a few seconds on CPU and is covered by `pytest`. Full run: `--config configs/full.yaml --output results` (~25 seconds).

Synthetic exponential/beta-binomial-free design with parametric censoring; estimands and coverage are specific to this simulation. References: Horvitz & Thompson (1952), Kaplan & Meier (1958), Robins, Rotnitzky & Zhao (1994).

## 中文摘要

选择曝光与延迟反馈的合成仿真：随提前流失比例从 0 升到 0.75（16 档），naive 截断估计的偏差从 -0.050 扩大到 -0.228，95% 覆盖率从 0.14 跌到 0；IPW、双重稳健与删失感知校准保持近零偏差（全网格最大绝对偏差 0.002-0.006），覆盖率为 0.92-1.00。
