"""Unit tests for the delayed feedback simulator and estimators."""
import numpy as np
import pandas as pd
from delayed_feedback_calibration.config import DEFAULT_CONFIG
from delayed_feedback_calibration.estimators import (
    METHODS,
    km_censoring_survival,
    simulate_replication,
    summarize_replications,
    true_theta,
)


def _small_config():
    config = dict(DEFAULT_CONFIG)
    config.update({"population": 250, "horizon": 1.0, "n_bins": 4})
    return config


def test_true_theta_is_a_probability():
    theta = true_theta(_small_config(), n_ref=20_000)
    assert 0.0 < theta < 1.0


def test_km_censoring_survival_basic():
    times = np.array([1.0, 2.0, 3.0, 4.0])
    events = np.array([1.0, 0.0, 1.0, 1.0])
    g = km_censoring_survival(times, events)
    assert np.allclose(g, [1.0, 2.0 / 3.0, 2.0 / 3.0, 2.0 / 3.0])


def test_replication_outputs_are_valid_and_deterministic():
    config = _small_config()
    first = simulate_replication(config, 0.5, seed=7)
    second = simulate_replication(config, 0.5, seed=7)
    assert first == second
    for method in METHODS:
        assert 0.0 <= first[f"{method}_est"] <= 1.0
        assert first[f"{method}_se"] > 0.0
        assert first[f"{method}_covered"] in (0.0, 1.0)


def test_summary_has_one_row_per_delay_and_method():
    config = _small_config()
    rows = []
    for delay in (0.0, 0.5):
        for rep in range(3):
            raw = simulate_replication(config, delay, seed=rep)
            for method in METHODS:
                rows.append({
                    "delay": delay, "method": method,
                    "estimate": raw[f"{method}_est"], "se": raw[f"{method}_se"],
                    "theta_true": raw["theta_true"], "covered": raw[f"{method}_covered"],
                })
    summary = summarize_replications(pd.DataFrame(rows))
    assert len(summary) == 2 * len(METHODS)
    assert {"bias", "bias_mc_se", "rmse", "rmse_mc_se", "mean_se", "coverage", "coverage_mc_se"} <= set(summary.columns)
