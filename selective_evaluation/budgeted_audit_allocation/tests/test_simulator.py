"""Unit tests for the cluster-correlated audit simulator and policies."""
import numpy as np
import pytest
from budgeted_audit_allocation.config import DEFAULT_CONFIG
from budgeted_audit_allocation.simulator import POLICIES, run_policy, sample_cluster_means, simulate_replication


def _small_config():
    config = dict(DEFAULT_CONFIG)
    config["groups"] = [
        {"name": "g1", "clusters": 200, "cost": 1.0, "error_rate": 0.03},
        {"name": "g2", "clusters": 150, "cost": 2.0, "error_rate": 0.10},
        {"name": "g3", "clusters": 100, "cost": 3.0, "error_rate": 0.20},
    ]
    config.update({"cluster_size": 8, "icc": 0.1, "budget": 40, "pilot_per_group": 3})
    return config


def test_sample_cluster_means_bounds_and_icc_variance():
    rng = np.random.default_rng(0)
    low = sample_cluster_means(rng, 20000, 0.1, 0.0, 10)
    high = sample_cluster_means(rng, 20000, 0.1, 0.3, 10)
    assert low.min() >= 0.0 and low.max() <= 1.0
    assert abs(low.mean() - 0.1) < 0.01 and abs(high.mean() - 0.1) < 0.02
    assert high.var() > low.var()  # intra-cluster correlation inflates variance


def test_budget_is_respected_and_estimator_valid_for_all_policies():
    config = _small_config()
    for policy in POLICIES:
        result = simulate_replication(config, policy, np.random.default_rng(7))
        assert result["spent"] <= config["budget"] + 1e-6
        assert result["total_samples"] >= 3 * config["pilot_per_group"]
        assert 0.0 <= result["theta_hat"] <= 1.0
        assert result["mse"] >= 0.0
        assert result["ci_half_width"] >= 0.0
        assert 0.0 <= result["recall_at_budget"] <= 1.0
        assert result["covered"] in (0.0, 1.0)


def test_budget_smaller_than_pilot_is_rejected():
    config = _small_config()
    config["budget"] = 1.0
    with pytest.raises(ValueError, match="Budget is smaller than the pilot cost"):
        simulate_replication(config, "uniform", np.random.default_rng(0))


def test_run_policy_replications_are_reproducible():
    config = _small_config()
    first = run_policy(config, "neyman", 4, seed=11)
    second = run_policy(config, "neyman", 4, seed=11)
    assert [r["theta_hat"] for r in first] == [r["theta_hat"] for r in second]
