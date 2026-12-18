# Assay

Selective evaluation, censoring calibration, and budget-constrained auditing simulations.

| Study | Setting | Key Finding |
|---|---|---|
| [delayed_feedback_calibration](selective_evaluation/delayed_feedback_calibration/) | Selective exposure & dropout (`delay 0.00–0.75`, 16 levels, `R=300`) | Naive bias grows from `-0.050` to `-0.228` while coverage collapses; IPW, DR, and Calibrated KM remain calibrated |
| [budgeted_audit_allocation](selective_evaluation/budgeted_audit_allocation/) | 5 cluster-correlated groups (`B=400`, `ICC=0.15`, `R=300`) | Greedy Neyman lowers interval width slightly but Wald CI under-covers (`0.86` vs. nominal `0.95`) |

![Selection and censoring bias under delayed outcome feedback](selective_evaluation/delayed_feedback_calibration/results/delayed_feedback.png)
*Figure: Bias, RMSE, empirical 95% CI coverage, and reported interval width across 16 follow-up dropout levels (`0.00–0.75`; `R=300`, `n=1,500`; bands: ±1.96 Monte Carlo SE).*

MIT License.
## 中文

选择性评测、删失校准与预算约束审计仿真：随延迟流失从 0 升到 0.75（16 档），naive 截断偏差从 -0.050 扩大到 -0.228 且覆盖率崩塌，IPW、双重稳健与校准 KM 保持良好校准；预算分配仿真中 pilot Neyman 的 Wald 区间覆盖不足（0.86，名义 0.95）。
