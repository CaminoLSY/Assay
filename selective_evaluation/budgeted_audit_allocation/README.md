# Budgeted Audit Allocation

Synthetic simulation of audit budget allocation across cluster-correlated groups.

## Research Question

When an evaluation or audit budget is limited, error rates differ across
groups, review costs vary, and errors are correlated within clusters, how do
simple allocation rules compare on estimating the overall population error
rate? We compare uniform random sampling, proportional stratified sampling,
pilot-based Neyman allocation, and a UCB-style adaptive variance-reduction
rule on estimation MSE, 95% interval width, empirical coverage, and captured
error mass (`Recall@B`).

## Setup & Method

**Simulation** (`src/budgeted_audit_allocation/simulator.py`). Each group has
`M_g` clusters of `m=10` cases; each cluster's error count is drawn from a
beta-binomial population with mean `error_rate` and intra-cluster correlation
`ICC`. Reviewing one cluster costs `cost_g` budget units. The estimand is the
population case-weighted error rate `θ = Σ_g w_g p_g` with `w_g = M_g / Σ M`.

| Group | Clusters `M_g` | Cost per cluster | Error rate `p_g` | Population weight |
|---|---:|---:|---:|---:|
| g1 | 1,200 | 1.0 | 0.02 | 0.30 |
| g2 | 1,000 | 1.5 | 0.05 | 0.25 |
| g3 | 800 | 2.0 | 0.10 | 0.20 |
| g4 | 600 | 2.5 | 0.15 | 0.15 |
| g5 | 400 | 3.0 | 0.25 | 0.10 |

**Protocol** (`configs/full.yaml`): ICC = 0.15, total budget B = 400 (pilot
cost 120, leaving 280 adaptive), shared pilot of 12 clusters per group,
300 replications, seed 0. After allocation, the stratified estimator
`θ_hat = Σ_g w_g ȳ_g` is reported with the Wald 95% interval
`1.96 · sqrt(Σ_g w_g² (1 - n_g/M_g) s_g² / n_g)`.

**Policies.**
- `uniform`: draw affordable groups with probability proportional to `w_g`.
- `stratified`: largest-remainder proportional allocation to `w_g`.
- `neyman`: greedy marginal variance reduction per cost using pilot standard
  deviations: `n_g ∝ w_g s_g / sqrt(c_g)`.
- `ucb`: adaptive variance-reduction allocation with an exploration bonus on
  the running sample standard deviation (`s_g + pilot_scale * sqrt(2 ln(t+2)/n_g)`).

**Metrics.** MSE of `θ_hat` over replications; mean 95% CI half-width; empirical
coverage of the 95% interval; `Recall@B` = expected error mass captured
`Σ_g n_g p_g / Σ_g M_g p_g`; mean total samples reviewed.

## Key Results

Main run (ICC = 0.15, B = 400, 300 replications):

| Policy | MSE | 95% CI half-width | Coverage | Recall@B | Mean samples |
|---|---:|---:|---:|---:|---:|
| Uniform | 7.97 × 10⁻⁵ | 0.01644 | 0.94 | 0.0599 | 219.8 |
| Stratified | 7.63 × 10⁻⁵ | 0.01648 | 0.94 | 0.0572 | 228.0 |
| Neyman (pilot) | 1.05 × 10⁻⁴ | 0.01560 | **0.85** | 0.0628 | 206.8 |
| UCB adaptive | 7.22 × 10⁻⁵ | 0.01593 | 0.93 | 0.0597 | 219.0 |

At this budget the MSE differences are small relative to replication noise.
Pilot-based Neyman gives slightly shorter intervals and slightly higher
captured error mass, but its Wald intervals under-cover (0.85), and in the ICC
sweep coverage falls to **0.72 at ICC = 0.3**, while stratified stays at 0.94.
The adaptive UCB rule matches baseline MSE while keeping coverage near nominal
across the ICC sweep.

![Main metrics](results/policy_metrics.png)

More figures and tables: [budget curve](results/budget_curve.png) ·
[ICC effect](results/icc_effect.png) ·
[`results/main_summary.csv`](results/main_summary.csv) ·
[`results/budget_curve.csv`](results/budget_curve.csv) ·
[`results/icc_sweep.csv`](results/icc_sweep.csv) · [`results/manifest.json`](results/manifest.json).

## Reproduce

Requires Python 3.10+.

```bash
cd selective_evaluation/budgeted_audit_allocation
python -m pip install -e .
python -m budgeted_audit_allocation.cli --config configs/smoke.yaml --output results_smoke
```

The smoke config (3 small groups, budget 40, 6 replications) runs in a few
seconds on CPU, and `pytest -q` runs it end to end. The full simulation:

```bash
python -m budgeted_audit_allocation.cli --config configs/full.yaml --output results
```

The archived full run took about one minute on CPU.

## Limitations & Citation

- The population is parametric (beta-binomial clusters) with known true rates;
  `Recall@B` is an expected error-mass share computed from those true rates,
  not a realized audit detection score.
- Results cover five groups, one fixed cost/rate layout, a shared pilot, and
  a Wald interval. They illustrate behavior of the four policies rather than
  claiming optimality; the Neyman coverage drop is consistent with ignoring
  small-sample variance-estimation error in the Wald interval.
- Budgets smaller than the pilot cost are rejected; the budget curve starts at
  150 (pilot cost 120).

```bibtex
@misc{lu2026budgetedaudit,
  author       = {Lu, Shiyuan},
  title        = {Budgeted Audit Allocation: Baseline Policies under Cluster-Correlated Errors},
  year         = {2026},
  howpublished = {\url{https://github.com/CaminoLSY/Assay}}
}
```

Background references: Neyman (1934) optimal allocation; Cochran (1977)
*Sampling Techniques*; Auer, Cesa-Bianchi & Fischer (2002) UCB. Code: MIT
License. Citation metadata: [`CITATION.cff`](../../CITATION.cff).
