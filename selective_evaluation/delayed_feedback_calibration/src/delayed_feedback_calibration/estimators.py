"""Simulation and estimators for selective exposure with delayed (censored) feedback.

Target: population event probability by horizon H, theta = P(T <= H).
Frame: all N units have covariates (channel c, risk score z) and exposure S.
Outcome times T are observed only for S = 1 and are right-censored by a random
follow-up time C; delta = 1(T <= C). Censoring increases with the delay level.
"""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

METHODS = ("naive", "ipw", "dr", "calibrated")


def _sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(x, -30.0, 30.0)))


def _event_rate(z: np.ndarray, channel: np.ndarray, config: dict[str, Any]) -> np.ndarray:
    base = np.array([c["base_rate"] for c in config["channels"]])[channel]
    return np.clip(base * np.exp(config["risk_slope"] * z), 0.05, 10.0)


def _select_prob(z: np.ndarray, channel: np.ndarray, config: dict[str, Any]) -> np.ndarray:
    intercept = np.array([c["select_intercept"] for c in config["channels"]])[channel]
    slope = np.array([c["select_slope"] for c in config["channels"]])[channel]
    return _sigmoid(intercept + slope * z)


def true_theta(config: dict[str, Any], n_ref: int = 200_000, seed: int = 12345) -> float:
    rng = np.random.default_rng(seed)
    shares = np.array([c["share"] for c in config["channels"]], dtype=float)
    shares = shares / shares.sum()
    channel = rng.choice(len(shares), size=n_ref, p=shares)
    z = rng.normal(size=n_ref)
    rate = _event_rate(z, channel, config)
    return float(np.mean(1.0 - np.exp(-rate * config["horizon"])))


def km_censoring_survival(times: np.ndarray, events: np.ndarray) -> np.ndarray:
    """Kaplan-Meier estimate of the censoring survival G(t) at each time."""
    times = np.asarray(times, dtype=float)
    events = np.asarray(events, dtype=float)
    order = np.argsort(times, kind="mergesort")
    sorted_times = times[order]
    sorted_events = events[order]
    n = len(times)
    values = np.ones(n)
    g = 1.0
    i = 0
    while i < n:
        j = i
        while j < n and sorted_times[j] == sorted_times[i]:
            j += 1
        censored = int(((sorted_events[i:j] == 0).sum()))
        at_risk = n - i
        if censored > 0 and at_risk > 0:
            g *= 1.0 - censored / at_risk
        values[i:j] = g
        i = j
    out = np.empty(n)
    out[order] = values
    return out


def _km_incidence(times: np.ndarray, events: np.ndarray, horizon: float) -> tuple[float, float]:
    """KM cumulative incidence at horizon and Greenwood variance."""
    times = np.asarray(times, dtype=float)
    events = np.asarray(events, dtype=float)
    order = np.argsort(times, kind="mergesort")
    t, e = times[order], events[order]
    s = 1.0
    var_sum = 0.0
    n = len(t)
    i = 0
    while i < n and t[i] <= horizon:
        j = i
        while j < n and t[j] == t[i]:
            j += 1
        d = int(e[i:j].sum())
        at_risk = n - i
        if d > 0 and at_risk > 0:
            s *= 1.0 - d / at_risk
            if at_risk > d:
                var_sum += d / (at_risk * (at_risk - d))
        i = j
    incidence = 1.0 - s
    variance = (s * s * var_sum) if n > 0 else 0.0
    return float(incidence), float(variance)


def _fit_logistic_propensity(features: np.ndarray, target: np.ndarray) -> np.ndarray:
    """Small Newton logistic regression with L2 regularization."""
    design = np.column_stack([np.ones(len(features)), features])
    beta = np.zeros(design.shape[1])
    reg = 1e-3 * np.eye(design.shape[1])
    reg[0, 0] = 0.0
    for _ in range(25):
        p = _sigmoid(design @ beta)
        w = p * (1.0 - p)
        grad = design.T @ (p - target) + reg @ beta
        hess = design.T @ (design * w[:, None]) + reg
        step = np.linalg.solve(hess, grad)
        beta -= step
        if np.max(np.abs(step)) < 1e-8:
            break
    return _sigmoid(design @ beta)


def _fit_outcome_model(z: np.ndarray, channel: np.ndarray, pseudo: np.ndarray,
                       weights: np.ndarray) -> np.ndarray:
    """Weighted linear probability model on [1, c, z, z^2, c*z]."""
    c = channel.astype(float)
    design = np.column_stack([np.ones(len(z)), c, z, z * z, c * z])
    w = np.sqrt(np.maximum(weights, 1e-8))
    beta, *_ = np.linalg.lstsq(design * w[:, None], pseudo * w, rcond=None)
    return beta


def simulate_replication(config: dict[str, Any], delay: float, seed: int) -> dict[str, float]:
    rng = np.random.default_rng(seed)
    n = int(config["population"])
    horizon = float(config["horizon"])
    shares = np.array([c["share"] for c in config["channels"]], dtype=float)
    shares = shares / shares.sum()
    channel = rng.choice(len(shares), size=n, p=shares)
    z = rng.normal(size=n)
    rate = _event_rate(z, channel, config)
    theta = true_theta(config)

    event_time = rng.exponential(1.0 / rate)
    dropout = rng.random(n) < delay
    censor_time = np.where(dropout, rng.uniform(0.0, horizon, size=n), horizon)
    followup = np.minimum(censor_time, horizon)
    select_prob = _select_prob(z, channel, config)
    selected = rng.random(n) < select_prob
    observed_time = np.minimum(event_time, followup)
    observed_event = ((event_time <= followup) & (event_time <= horizon)).astype(float)
    observed_time = np.where(selected, observed_time, 0.0)
    observed_event = np.where(selected, observed_event, 0.0)

    results: dict[str, float] = {"theta_true": theta}

    # 1) naive truncation: observed event fraction among selected units
    n_sel = max(int(selected.sum()), 1)
    naive = float(observed_event[selected].sum() / n_sel)
    results["naive_est"] = naive
    results["naive_se"] = float(np.sqrt(max(naive * (1.0 - naive), 1e-6) / n_sel))

    # Nuisance estimates on the observed frame
    channel_float = channel.astype(float)
    e_hat = _fit_logistic_propensity(
        np.column_stack([z, channel_float, z * channel_float]), selected.astype(float)
    )
    g_hat = np.ones(n)
    if selected.any():
        g_hat_sel = km_censoring_survival(observed_time[selected], observed_event[selected])
        g_hat[np.where(selected)[0]] = np.clip(g_hat_sel, 0.02, 1.0)
    ipcw = np.where(selected, observed_event / g_hat, 0.0)

    # 2) IPW with selection propensity and KM censoring weights
    weights_ipw = np.where(selected, 1.0 / (e_hat * g_hat), 0.0)
    contrib = weights_ipw * observed_event
    ipw = float(contrib.mean())
    psi = contrib - ipw
    results["ipw_est"] = ipw
    results["ipw_se"] = float(np.std(psi, ddof=1) / np.sqrt(n))

    # 3) Doubly robust: outcome model on IPCW pseudo-outcome + AIPW correction
    if selected.any():
        beta = _fit_outcome_model(
            z[selected], channel[selected], ipcw[selected] / e_hat[selected],
            weights=1.0 / np.maximum(e_hat[selected], 1e-3),
        )
        c = channel.astype(float)
        design_all = np.column_stack([np.ones(n), c, z, z * z, c * z])
        m_hat = np.clip(design_all @ beta, 0.0, 1.0)
    else:
        m_hat = np.full(n, naive)
    dr_terms = m_hat + np.where(selected, ipcw / e_hat, 0.0) - np.where(selected, m_hat / e_hat, 0.0)
    dr = float(dr_terms.mean())
    psi_dr = dr_terms - dr
    results["dr_est"] = dr
    results["dr_se"] = float(np.std(psi_dr, ddof=1) / np.sqrt(n))

    # 4) Censoring-aware calibration: population-weighted binned KM by estimated selection propensity
    score = np.clip(e_hat, 0.0, 1.0)
    bins = np.quantile(score, np.linspace(0.0, 1.0, int(config["n_bins"]) + 1))
    bins[0] -= 1e-9
    bins[-1] += 1e-9
    bin_id = np.clip(np.digitize(score, bins[1:-1]), 0, int(config["n_bins"]) - 1)
    calibrated = 0.0
    variance = 0.0
    for b in range(int(config["n_bins"])):
        in_bin = bin_id == b
        share = float(in_bin.mean())
        if share == 0:
            continue
        sel_bin = selected & in_bin
        if sel_bin.sum() == 0:
            est_b, var_b = naive, 0.0
        else:
            est_b, var_b = _km_incidence(observed_time[sel_bin], observed_event[sel_bin], horizon)
        calibrated += share * est_b
        variance += share * share * var_b
    results["calibrated_est"] = float(calibrated)
    results["calibrated_se"] = float(np.sqrt(max(variance, 1e-12)))

    for method in METHODS:
        est = results[f"{method}_est"]
        se = max(results[f"{method}_se"], 1e-9)
        results[f"{method}_covered"] = float(abs(est - theta) <= 1.96 * se)
    return results


def summarize_replications(frame: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (delay, method), group in frame.groupby(["delay", "method"]):
        err = group["estimate"] - group["theta_true"]
        n = len(group)
        bias = float(err.mean())
        rmse = float(np.sqrt((err**2).mean()))
        coverage = float(group["covered"].mean())
        sq_err = err**2
        rmse_mc_se = float(sq_err.std(ddof=1) / np.sqrt(n) / (2.0 * rmse)) if n > 1 and rmse > 0 else 0.0
        rows.append({
            "delay": float(delay),
            "method": method,
            "bias": bias,
            "bias_mc_se": float(err.std(ddof=1) / np.sqrt(n)) if n > 1 else 0.0,
            "rmse": rmse,
            "rmse_mc_se": rmse_mc_se,
            "mean_se": float(group["se"].mean()),
            "coverage": coverage,
            "coverage_mc_se": float(np.sqrt(coverage * (1.0 - coverage) / n)) if n else 0.0,
        })
    return pd.DataFrame(rows).sort_values(["delay", "method"]).reset_index(drop=True)
