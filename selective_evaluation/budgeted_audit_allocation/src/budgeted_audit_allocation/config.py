"""Configuration default and YAML loader for the budgeted audit allocation study."""
from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import yaml

DEFAULT_CONFIG: dict[str, Any] = {
    "groups": [
        {"name": "g1", "clusters": 1200, "cost": 1.0, "error_rate": 0.02},
        {"name": "g2", "clusters": 1000, "cost": 1.5, "error_rate": 0.05},
        {"name": "g3", "clusters": 800, "cost": 2.0, "error_rate": 0.10},
        {"name": "g4", "clusters": 600, "cost": 2.5, "error_rate": 0.15},
        {"name": "g5", "clusters": 400, "cost": 3.0, "error_rate": 0.25},
    ],
    "cluster_size": 10,
    "icc": 0.15,
    "budget": 400,
    "pilot_per_group": 20,
    "replications": 300,
    "policies": ["uniform", "stratified", "neyman", "ucb"],
    "budget_curve": [100, 200, 400, 800],
    "budget_curve_replications": 100,
    "icc_values": [0.0, 0.1, 0.2, 0.3],
    "icc_replications": 100,
    "seed": 0,
    "output_dir": "results",
    "save_figures": True,
}


def _merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _merge(merged[key], value)
        else:
            merged[key] = copy.deepcopy(value)
    return merged


def load_config(path: str | Path) -> dict[str, Any]:
    with open(path, encoding="utf-8") as handle:
        user = yaml.safe_load(handle) or {}
    if not isinstance(user, dict):
        raise ValueError(f"Config root must be a mapping: {path}")
    return _merge(DEFAULT_CONFIG, user)
