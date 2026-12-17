# Assay

Selective evaluation, censoring calibration, and budget-constrained auditing simulations.

| Study | Setting | Key Finding |
|---|---|---|
| [delayed_feedback_calibration](selective_evaluation/delayed_feedback_calibration/) | Selective exposure & dropout (`delay 0.00–0.75`, `R=300`) | Naive bias grows from `-0.050` to `-0.229` while coverage collapses; IPW, DR, and Calibrated KM remain calibrated |
| [budgeted_audit_allocation](selective_evaluation/budgeted_audit_allocation/) | 5 cluster-correlated groups (`B=400`, `ICC=0.15`, `R=300`) | Greedy Neyman lowers interval width slightly but Wald CI under-covers (`0.86` vs. nominal `0.95`) |

![Selection and censoring bias under delayed outcome feedback](selective_evaluation/delayed_feedback_calibration/results/delayed_feedback.png)
*Figure: Estimation bias and empirical 95% CI coverage as outcome follow-up drops.*

MIT License.
