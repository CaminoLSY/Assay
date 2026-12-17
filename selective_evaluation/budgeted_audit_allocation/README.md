# Budgeted audit allocation

Simulation of audit budget allocation for estimating an error rate across five cluster-correlated groups.

Groups differ in size, review cost, and error rate; cluster error counts are beta-binomial with intra-cluster correlation ICC. Population weights: 0.30, 0.25, 0.20, 0.15, 0.10; costs 1.0 to 3.0 per cluster; cluster size 10. Setup: ICC=0.15, budget 400 (shared pilot of 12 clusters per group), 300 replications (`configs/full.yaml`).

Policies: uniform (population-weighted random), stratified (proportional allocation), neyman (greedy variance reduction using pilot std), ucb (adaptive variance reduction with an exploration bonus). Estimate: stratified mean with Wald 95% interval.

| policy | MSE | CI half-width | coverage | recall@B | samples |
|---|---:|---:|---:|---:|---:|
| uniform | 7.97e-5 | 0.01644 | 0.94 | 0.0599 | 219.8 |
| stratified | 7.63e-5 | 0.01648 | 0.94 | 0.0572 | 228.0 |
| neyman | 1.05e-4 | 0.01560 | 0.85 | 0.0628 | 206.8 |
| ucb | 7.22e-5 | 0.01593 | 0.93 | 0.0597 | 219.0 |

![policy metrics](results/policy_metrics.png)

MSE differences are within replication noise. Neyman gives slightly narrower intervals and more captured error mass but the Wald intervals under-cover (0.85; 0.72 at ICC=0.3). Budget and ICC sweeps: `results/budget_curve.csv`, `results/icc_sweep.csv`, figures in `results/`.

## Run

```bash
pip install -e .
python -m budgeted_audit_allocation.cli --config configs/smoke.yaml --output results_smoke
```

Smoke takes a few seconds; `pytest` covers the whole path. Full run about a minute with `--config configs/full.yaml --output results`.

Recall@B is the expected share of error mass captured from the true rates used by the simulator. Single fixed group layout, shared pilot, parametric beta-binomial population; not a claim of optimality. Classic references: Neyman (1934), Cochran (1977), Auer et al. (2002).
