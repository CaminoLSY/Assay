"""Budgeted audit allocation baselines on a synthetic cluster-correlated queue."""
from .config import load_config
from .simulator import POLICIES, run_policy, sample_cluster_means, simulate_replication

__version__ = "0.1.0"

__all__ = ["POLICIES", "load_config", "run_policy", "sample_cluster_means", "simulate_replication"]
