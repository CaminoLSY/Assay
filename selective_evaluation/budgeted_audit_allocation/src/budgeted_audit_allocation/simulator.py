"""Synthetic multi-group audit queue with cluster-correlated binary errors.

Each group ``g`` has ``M_g`` clusters of ``m`` cases. A cluster's error count is
drawn from a beta-binomial model with mean ``error_rate`` and intra-cluster
correlation ``icc``. Reviewing a cluster costs ``cost_g`` budget units. Every
policy spends a fixed pilot across all groups, then allocates the remaining
budget according to its rule, and finally reports the stratified estimate of
the population error rate with a Wald 95% interval.
"""
from __future__ import annotations

from typing import Any

import numpy as np

POLICIES = ("uniform", "stratified", "neyman", "ucb")


def sample_cluster_means(
    rng: np.random.Generator, n: int, error_rate: float, icc: float, cluster_size: int
) -> np.ndarray:
    """Draw cluster-level mean error rates from a beta-binomial population."""
    if n <= 0:
        return np.empty(0)
    if icc <= 0.0:
        counts = rng.binomial(cluster_size, error_rate, size=n)
    else:
        concentration = 1.0 / icc - 1.0
        alpha = error_rate * concentration
        beta = (1.0 - error_rate) * concentration
        latent = rng.beta(alpha, beta, size=n)
        counts = rng.binomial(cluster_size, latent)
    return counts / float(cluster_size)


def _sample_std(values: list[float], fallback: float = 0.01) -> float:
    if len(values) < 2:
        return fallback
    return max(float(np.std(values, ddof=1)), 1e-4)


def simulate_replication(config: dict[str, Any], policy: str, rng: np.random.Generator) -> dict[str, Any]:
    if policy not in POLICIES:
        raise ValueError(f"Unknown policy: {policy}")
    groups = config["groups"]
    cluster_size = int(config["cluster_size"])
    icc = float(config["icc"])
    pilot = int(config["pilot_per_group"])
    n_groups = len(groups)
    sizes = np.array([int(g["clusters"]) for g in groups])
    costs = np.array([float(g["cost"]) for g in groups])
    rates = np.array([float(g["error_rate"]) for g in groups])
    weights = sizes / sizes.sum()
    true_theta = float(weights @ rates)
    total_error_clusters = float(sizes @ rates)

    sums = np.zeros(n_groups)
    sumsq = np.zeros(n_groups)
    counts = np.zeros(n_groups, dtype=int)
    samples: list[list[float]] = [[] for _ in range(n_groups)]

    def draw(group: int) -> None:
        value = float(sample_cluster_means(rng, 1, rates[group], icc, cluster_size)[0])
        samples[group].append(value)
        sums[group] += value
        sumsq[group] += value * value
        counts[group] += 1

    budget = float(config["budget"])
    for g in range(n_groups):
        k = min(pilot, int(sizes[g]))
        if k > 0:
            for value in sample_cluster_means(rng, k, rates[g], icc, cluster_size):
                samples[g].append(float(value))
                sums[g] += float(value)
                sumsq[g] += float(value) * float(value)
                counts[g] += 1
            budget -= k * costs[g]
    if budget < 0:
        raise ValueError("Budget is smaller than the pilot cost; increase budget or reduce pilot_per_group.")

    pilot_std = np.array([_sample_std(samples[g]) for g in range(n_groups)])
    pilot_scale = max(float(np.mean(pilot_std)), 0.005)
    pulls = int(counts.sum())
    while True:
        affordable = np.where((costs <= budget + 1e-9) & (counts < sizes))[0]
        if len(affordable) == 0:
            break
        totals = counts.sum()
        if policy == "uniform":
            prob = weights[affordable] / weights[affordable].sum()
            group = int(rng.choice(affordable, p=prob))
        elif policy == "stratified":
            shares = weights[affordable] * (totals + 1) - counts[affordable]
            group = int(affordable[int(np.argmax(shares))])
        elif policy == "neyman":
            scores = weights[affordable] ** 2 * pilot_std[affordable] ** 2 / (
                counts[affordable] * (counts[affordable] + 1) * costs[affordable]
            )
            group = int(affordable[int(np.argmax(scores))])
        else:  # ucb-style adaptive variance-reduction allocation
            running_std = np.array([_sample_std(samples[g], fallback=pilot_std[g]) for g in range(n_groups)])
            bonus = pilot_scale * np.sqrt(2.0 * np.log(pulls + 2.0) / np.maximum(counts, 1))
            upper = running_std[affordable] + bonus[affordable]
            scores = weights[affordable] ** 2 * upper**2 / (
                counts[affordable] * (counts[affordable] + 1) * costs[affordable]
            )
            group = int(affordable[int(np.argmax(scores))])
        draw(group)
        budget -= costs[group]
        pulls += 1

    means = np.divide(sums, counts, out=rates.copy(), where=counts > 0)
    variances = np.zeros(n_groups)
    for g in range(n_groups):
        if counts[g] >= 2:
            variances[g] = float(np.var(samples[g], ddof=1))
        else:
            variances[g] = rates[g] * (1.0 - rates[g]) / cluster_size
    variance_hat = float(
        np.sum(weights**2 * (1.0 - counts / sizes) * variances / np.maximum(counts, 1))
    )
    theta_hat = float(weights @ means)
    half_width = 1.96 * float(np.sqrt(max(variance_hat, 0.0)))
    recall = float(np.sum(counts * rates) / total_error_clusters)
    return {
        "policy": policy,
        "theta_hat": theta_hat,
        "true_theta": true_theta,
        "mse": (theta_hat - true_theta) ** 2,
        "ci_half_width": half_width,
        "covered": float(abs(theta_hat - true_theta) <= half_width),
        "recall_at_budget": recall,
        "spent": float(config["budget"]) - budget,
        "total_samples": int(counts.sum()),
        "samples_per_group": counts.tolist(),
    }


def run_policy(config: dict[str, Any], policy: str, replications: int, seed: int) -> list[dict[str, Any]]:
    rng = np.random.default_rng(seed)
    return [simulate_replication(config, policy, rng) for _ in range(replications)]
