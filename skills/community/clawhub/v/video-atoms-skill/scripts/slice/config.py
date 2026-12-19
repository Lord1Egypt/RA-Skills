"""配置覆盖契约（04 §5）：严格校验键名、类型与范围。"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from .contracts import load_json
from .errors import SegError

NumericRule = tuple[float, float | None]

# 配置 schema：<域>.<组>.<参数>（cut 为 <域>.<参数>），键名与 05 §12 附注一致
_SCHEMA: dict[str, dict[str, Any]] = {
    "detect": {
        "hard_cut": {
            "diff": (0.0, 1.0),
            "hist": (0.0, 1.0),
            "merge_gap_seconds": (0.0, None),
        },
        "transitions": {
            "fade_luma_low": (0.0, 255.0),
            "fade_luma_high": (0.0, 255.0),
            "white_quantile_diff": (0.0, 255.0),
            "fade_edge_seconds": (0.0, None),
            "fade_mid_seconds": (0.0, None),
            "dissolve_diff_min": (0.0, 1.0),
            "dissolve_diff_max": (0.0, 1.0),
            "dissolve_hist_min": (0.0, 1.0),
            "dissolve_hist_max": (0.0, 1.0),
            "dissolve_min_seconds": (0.0, None),
        },
        "stability": {
            "window_seconds": (0.0, None),
            "hop_seconds": (0.0, None),
            "jitter_residual_min": (0.0, 1.0),
            "jitter_accel_ratio": (0.0, None),
            "fast_pan_px_s": (0.0, None),
            "fast_zoom_pct_s": (0.0, None),
            "sustain_seconds": (0.0, None),
            "vjerk_zero_cross_min": (0.0, None),
            "vjerk_amp_h_ratio": (0.0, None),
            "handheld_residual_median": (0.0, 1.0),
            "handheld_entropy_min": (0.0, 1.0),
            "merge_gap_seconds": (0.0, None),
        },
        "quality": {
            "bucket_seconds": (0.0, None),
            "low_sharpness_var": (0.0, None),
            "low_sharpness_std_min": (0.0, 255.0),
            "low_brightness": (0.0, 255.0),
            "high_brightness": (0.0, 255.0),
            "low_contrast_std": (0.0, None),
            "bad_exposure_pixel_ratio": (0.0, 1.0),
            "white_luma": (0.0, 255.0),
            "white_quantile_diff": (0.0, 255.0),
            "white_min_seconds": (0.0, None),
        },
        "black": {
            "min_seconds": (0.0, None),
            "pic_th": (0.0, 1.0),
            "pix_th": (0.0, 1.0),
        },
        "freeze": {
            "noise": (0.0, 1.0),
            "min_seconds": (0.0, None),
        },
        "audio": {
            "silence_noise_db": (-120.0, 0.0),
            "silence_min_seconds": (0.0, None),
            "clip_dbfs": (-120.0, 0.0),
        },
        "motion": {
            "motion_fps": (0.0, None),
            "flow_width": (2.0, None),
        },
    },
    "cut": {
        "max_frame_drift": (0.0, None),
    },
}


def _validate_node(data: dict[str, Any], schema: dict[str, Any], prefix: str) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in data.items():
        path = f"{prefix}.{key}" if prefix else str(key)
        if not isinstance(key, str) or key not in schema:
            raise SegError("CONFIG_INVALID", f"未知配置键：{path}", details={"key": path})
        spec = schema[key]
        if isinstance(spec, dict):
            if not isinstance(value, dict):
                raise SegError("CONFIG_INVALID", f"配置项必须是对象：{path}", details={"key": path})
            result[key] = _validate_node(value, spec, path)
            continue
        low, high = spec
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise SegError("CONFIG_INVALID", f"配置值必须是数字：{path}", details={"key": path})
        numeric = float(value)
        if not math.isfinite(numeric):
            raise SegError("CONFIG_INVALID", f"配置值必须有限：{path}", details={"key": path})
        if numeric < low or (high is not None and numeric > high):
            raise SegError(
                "CONFIG_INVALID",
                f"配置值超出范围：{path}",
                details={"key": path, "value": value, "min": low, "max": high},
            )
        result[key] = value
    return result


def load_config(path_value: str | Path | None) -> dict[str, Any]:
    """读取并严格校验 --config；未提供返回空配置。"""
    if path_value is None:
        return {}
    path = Path(path_value)
    data = load_json(path)
    if not isinstance(data, dict):
        raise SegError("CONFIG_INVALID", "配置文件顶层必须是 JSON 对象", details={"path": str(path)})
    return _validate_node(data, _SCHEMA, "")


def config_value(config: dict[str, Any], path: str, default: int | float) -> int | float:
    """按点分路径取配置覆盖值（如 cut.max_frame_drift / detect.hard_cut.diff）。"""
    node: Any = config
    for part in path.split("."):
        if not isinstance(node, dict) or part not in node:
            return default
        node = node[part]
    if isinstance(node, int | float) and not isinstance(node, bool):
        return node
    return default
