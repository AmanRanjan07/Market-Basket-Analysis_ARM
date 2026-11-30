"""
Reproducible Training-Only Score Normalization Helpers for Phase 6.
Rejects NaN/Inf, handles constant bounds, and persists parameters safely as JSON.
"""

import math
from typing import Any, Dict, List, Optional
import numpy as np


def ensure_finite(value: Any, label: str = "score") -> float:
    if value is None or isinstance(value, bool):
        raise ValueError(f"{label} cannot be None or boolean")
    fval = float(value)
    if not math.isfinite(fval):
        raise ValueError(f"{label} is non-finite: {value}")
    return fval


def clip01(value: float) -> float:
    return float(max(0.0, min(1.0, ensure_finite(value, "clip01"))))


def fit_minmax_params(values: List[float], use_log1p: bool = False, upper_percentile: Optional[float] = None) -> Dict[str, Any]:
    """
    Fit min/max bounds strictly on training values.
    Optionally applies log1p compression and p-quantile upper cap to curb sparse outliers.
    """
    clean = [ensure_finite(v, "fit_minmax") for v in values if v is not None]
    if not clean:
        return {"min_val": 0.0, "max_val": 1.0, "use_log1p": use_log1p, "constant": True, "count": 0}

    arr = np.asarray(clean, dtype=float)
    if use_log1p:
        arr = np.log1p(np.maximum(0.0, arr))
    min_v = float(np.min(arr))
    max_v = float(np.percentile(arr, upper_percentile)) if upper_percentile is not None else float(np.max(arr))
    if max_v < min_v:
        max_v = min_v
    return {
        "min_val": round(min_v, 8),
        "max_val": round(max_v, 8),
        "use_log1p": bool(use_log1p),
        "upper_percentile": upper_percentile,
        "constant": bool(abs(max_v - min_v) <= 1e-12),
        "count": len(clean),
    }


def apply_minmax(value: Optional[float], params: Dict[str, Any], constant_default: float = 0.5) -> Optional[float]:
    if value is None:
        return None
    v = ensure_finite(value, "apply_minmax")
    if params.get("use_log1p"):
        v = math.log1p(max(0.0, v))
    min_v = float(params["min_val"])
    max_v = float(params["max_val"])
    span = max_v - min_v
    if span <= 1e-12:
        return clip01(constant_default)
    return clip01((v - min_v) / span)
