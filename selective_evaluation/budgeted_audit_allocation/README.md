# Budgeted Audit Allocation

Synthetic simulation of audit budget allocation across cluster-correlated groups.

## Research Question

With a limited audit budget, heterogeneous error rates, varying review costs, and within-cluster error correlation, how do simple allocation rules compare for estimating the overall population error rate?

## Setup & Method

- **Simulation**: groups of clusters (10 cases each); cluster error counts follow a beta-binomial law with mean `error_rate` and intra-cluster correlation `ICC`. Population groups (clusters, cost, error rate): (1200, 1.0, 0.02), (1000, 1.5, 0.05), (800, 2.0, 0.10), (600, 2.5, 0.15), (400, 3.0, 0.25); population weights 0.30 / 0.25 / 0.20 / 0.15 / 0.10.
- **Estimator**: stratified mean `θ_hat = Σ_g w_g ȳ_g` with Wald 95% interval `1.96 · sqrt(Σ_g w_g² (1 - n_g/M_g) s_g² / n_g)`.
- **Policies**: `uniform` (population-weighted random), `stratified` (largest-remainder proportional), `neyman` (greedy variance reduction with pilot std), `ucb` (adaptive variance reduction with UCB exploration bonus on std).
- **Protocol** (`configs/full.yaml`): ICC=0.15, budget B=400 (pilot 12 per group costs 120), 300 replications, seed 0.
- **Metrics**: estimation MSE, mean 95% CI half-width, empirical coverage, `Recall@B` (expected error mass captured `Σ n_g p_g / Σ M_g p_g`), mean samples.

## Key Results

Main run (ICC=0.15, B=400, 300 replications):

| Policy | MSE | CI half-width | Coverage | Recall@B | Samples |
|---|---:|---:|---:|---:|---:|
| Uniform | 7.97 × 10⁻⁵ | 0.01644 | 0.94 | 0.0599 | 219.8 |
| Stratified | 7.63 × 10⁻⁵ | 0.01648 | 0.94 | 0.0572 | 228.0 |
| Neyman (pilot) | 1.05 × 10⁻⁴ | 0.01560 | **0.85** | 0.0628 | 206.8 |
| UCB adaptive | 7.22 × 10⁻⁵ | 0.01593 | 0.93 | 0.0597 | 219.0 |

MSE differences are small relative to replication noise. Pilot-based Neyman gives slightly shorter intervals and higher captured error mass, but its Wald intervals under-cover (0.85; **0.72 at ICC=0.3**), while stratified stays at 0.94; the UCB rule keeps coverage near nominal across the ICC sweep.

![Main metrics](results/policy_metrics.png)

More: [budget curve](results/budget_curve.png) · [ICC effect](results/icc_effect.png) · [`results/main_summary.csv`](results/main_summary.csv) · [`results/budget_curve.csv`](results/budget_curve.csv) · [`results/icc_sweep.csv`](results/icc_sweep.csv) · [`results/manifest.json`](results/manifest.json).

## Reproduce

```bash
cd selective_evaluation/budgeted_audit_allocation
python -m pip install -e .
python -m budgeted_audit_allocation.cli --config configs/smoke.yaml --output results_smoke
```

Smoke (3 small groups, budget 40, 6 replications) runs in a few seconds on CPU, and `pytest -q` runs it end to end. Full run: `--config configs/full.yaml --output results` (about one minute on CPU).

## Limitations & Citation

- Parametric beta-binomial population with known true rates; `Recall@B` is an expected error-mass share from those rates, not a realized audit detection score.
- Five groups, one fixed cost/rate layout, a shared pilot, and Wald intervals; results illustrate policy behavior rather than optimality. The Neyman coverage drop is consistent with ignoring small-sample variance-estimation error in the Wald interval.

```bibtex
@misc{lu2026budgetedaudit,
  author = {Lu, Shiyuan},
  title  = {Budgeted Audit Allocation: Baseline Policies under Cluster-Correlated Errors},
  year   = {2026},
  howpublished = {\url{https://github.com/CaminoLSY/Assay}}
}
```

References: Neyman (1934); Cochran (1977) *Sampling Techniques*; Auer, Cesa-Bianchi & Fischer (2002).
