"""Configuration Settings Grid loader for opportunity_workflow_kit."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Mapping, Optional


def resolve_default_grid_path() -> Path:
    pkg_cfg = Path(__file__).resolve().parent / "config" / "workflow_grid.json"
    if pkg_cfg.is_file():
        return pkg_cfg
    return Path(__file__).resolve().parent.parent.parent / "config" / "workflow_grid.json"


def load_grid(grid_path: Optional[str | Path] = None) -> Dict[str, Any]:
    target = Path(grid_path) if grid_path else resolve_default_grid_path()
    payload = json.loads(target.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or "parameters" not in payload:
        raise ValueError("Invalid workflow_grid.json: missing parameters object")
    return payload


def get_axis(grid: Mapping[str, Any], key: str) -> Any:
    params = grid["parameters"]
    if key not in params:
        raise KeyError(f"Unknown workflow grid parameter: {key}")
    spec = params[key]
    val = spec["active"]
    kind = spec.get("type")
    if kind in ("integer_range", "float_range"):
        if val < spec["low"] or val > spec["high"]:
            raise ValueError(f"Grid parameter out of bounds: {key}={val}")
    elif kind == "choice":
        allowed = spec.get("values", [])
        if allowed and val not in allowed:
            raise ValueError(f"Grid choice invalid: {key}={val}")
    return val
