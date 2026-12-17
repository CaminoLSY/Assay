# Assay: Selective Evaluation and Statistical Verification

Studies of evaluation, auditing, and estimation under limited review budgets.
Each study is a self-contained package with deterministic smoke runs, tests,
and archived simulation results.

## Studies

| Study | Question | Result | Code |
|---|---|---|---|
| [Budgeted audit allocation](selective_evaluation/budgeted_audit_allocation/README.md) | How should a fixed audit budget be allocated across heterogeneous, cluster-correlated groups? | Adaptive UCB-style allocation matches baseline MSE with 0.93 coverage; pilot-based Neyman narrows intervals slightly but under-covers (0.85; 0.72 at ICC=0.3) | [`selective_evaluation/budgeted_audit_allocation`](selective_evaluation/budgeted_audit_allocation/) |

## Citation

If you use a study, cite its README references and this repository
([`CITATION.cff`](CITATION.cff)).

## License

MIT.
