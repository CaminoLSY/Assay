"""Configuration default and YAML loader for the delayed feedback study."""
from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import yaml

DEFAULT_CONFIG: dict[str, Any] = {
    "population": 1500,
    "replications": 300,
    "delay_values": [0.0, 0.25, 0.5, 0.75],
    "horizon": 1.0,
    "channels": [
        {"share": 0.45, "base_rate": 0.7, "select_intercept": 1.5, "select_slope": 0.6},
        {"share": 0.55, "base_rate": 1.5, "select_intercept": -0.4, "select_slope": -0.6},
    ],
    "risk_slope": 0.5,
    "n_bins": 5,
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
