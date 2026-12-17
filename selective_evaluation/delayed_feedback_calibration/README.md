# Delayed feedback calibration

Synthetic study of selective exposure and delayed outcome feedback: comparing naive truncation with selection and censoring corrections as follow-up drops.

## Setup

1500 units per replication with a binary channel and a continuous risk score. Selection into the observed log depends on both channel and score; event times are exponential with channel/score-dependent rates; a fraction `delay` of selected units drops out early (uniform censoring before the horizon), while the rest are followed through horizon H=1. Target: population event probability by H. Four estimators:

- `naive`: event fraction among selected units, treating censored units as non-events.
- `ipw`: inverse selection propensity (logistic regression on the full frame) times Kaplan-Meier censoring survival.
- `dr`: AIPW with a weighted linear outcome model on the IPCW pseudo-outcome plus the IPW residual correction.
- `calibrated`: population-weighted binned Kaplan-Meier cumulative incidence, with bins from the estimated selection propensity.

300 replications per delay level (`configs/full.yaml`).

## Results

| delay | naive bias / coverage | ipw bias / coverage | dr bias / coverage | calibrated bias / coverage |
|---:|---:|---:|---:|---:|
| 0.00 | -0.050 / 0.14 | -0.001 / 1.00 | -0.001 / 0.97 | -0.005 / 0.95 |
| 0.25 | -0.109 / 0.00 | 0.001 / 1.00 | 0.000 / 0.97 | -0.004 / 0.92 |
| 0.50 | -0.168 / 0.00 | 0.002 / 1.00 | 0.001 / 0.98 | -0.003 / 0.94 |
| 0.75 | -0.229 / 0.00 | 0.000 / 0.99 | 0.000 / 0.98 | -0.005 / 0.95 |

Naive truncation accumulates bias as follow-up drops and its 95% intervals collapse; the three corrections stay near zero bias. IPW intervals are conservative (mean SE 0.027-0.036 vs DR 0.017-0.028) while empirical coverage stays nominal.

![delayed feedback](results/delayed_feedback.png)

Full table: `results/summary.csv`; replication-level rows: `results/replications.csv`.

## Run

```bash
pip install -e .
python -m delayed_feedback_calibration.cli --config configs/smoke.yaml --output results_smoke
```

Smoke runs in a few seconds on CPU and is covered by `pytest`. Full run: `--config configs/full.yaml --output results` (~25 seconds).

Synthetic exponential/beta-binomial-free design with parametric censoring; estimands and coverage are specific to this simulation. References: Horvitz & Thompson (1952), Kaplan & Meier (1958), Robins, Rotnitzky & Zhao (1994).
