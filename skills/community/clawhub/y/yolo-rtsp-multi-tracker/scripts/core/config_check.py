"""启动配置校验：一次性把 settings.json 的常见错误说清楚。

背景
----
以前配置写错（如 cameras 缺 source、topology.links 引用了不存在的摄像头、
mode 拼写错误）往往要等到运行到一半才报错，或者干脆静默用了错误的值。
本模块在启动时统一校验，errors 直接拒绝启动，warnings 提示但继续运行。

用法
----
    from core.config_check import validate_settings
    errors, warnings = validate_settings(settings, HERE)
"""
from __future__ import annotations

import os
from typing import List, Tuple

_VALID_MODES = ("spatial", "tracking")


def validate_settings(settings: dict, base_dir: str) -> Tuple[List[str], List[str]]:
    """校验 settings 字典，返回 (errors, warnings)。

    Parameters
    ----------
    settings : dict
        load_settings() 的产物（CLI 覆盖之后）。
    base_dir : str
        scripts/ 目录（用于解析 floor_plan_image 等相对路径）。
    """
    errors: List[str] = []
    warnings: List[str] = []

    # ---- 通用项 ----
    mode = str(settings.get("mode", "spatial")).lower()
    if mode not in _VALID_MODES:
        errors.append(
            f"mode 配置无效: {settings.get('mode')!r}（可选: spatial 空间检测 | tracking 人员追踪）"
        )
        mode = "spatial"  # 继续按默认模式校验其余字段，尽量一次列全问题

    _check_number_range(settings, "conf_threshold", 0.0, 1.0, errors, exclusive_min=True)
    _check_number_range(settings, "iou_threshold", 0.0, 1.0, errors, exclusive_min=True)

    frame_skip = settings.get("frame_skip")
    if frame_skip is not None and (not isinstance(frame_skip, int) or isinstance(frame_skip, bool) or frame_skip < 0):
        errors.append(f"frame_skip={frame_skip!r} 无效：需为不小于 0 的整数（每 N 帧处理 1 帧）")

    buffer_size = settings.get("buffer_size")
    if buffer_size is not None and (not isinstance(buffer_size, int) or isinstance(buffer_size, bool) or buffer_size < 1):
        warnings.append(f"buffer_size={buffer_size!r} 无效：需为 >=1 的整数，将按默认值 2 使用")

    # ---- 分模式校验 ----
    if mode == "tracking":
        _validate_tracking(settings, base_dir, errors, warnings)
    else:
        _validate_spatial(settings, errors)

    return errors, warnings


# ---------------------------------------------------------------------------
# 内部校验
# ---------------------------------------------------------------------------
def _check_number_range(settings: dict, key: str, lo: float, hi: float,
                        errors: List[str], exclusive_min: bool = False) -> None:
    value = settings.get(key)
    if value is None:
        return
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        errors.append(f"{key}={value!r} 无效：需为数字")
        return
    low_ok = value > lo if exclusive_min else value >= lo
    if not (low_ok and value <= hi):
        kinds = ("(0, 1]" if exclusive_min else f"[{lo}, {hi}]")
        errors.append(f"{key}={value!r} 超出范围：需在 {kinds} 之间")


def _validate_spatial(settings: dict, errors: List[str]) -> None:
    scenarios = settings.get("scenarios")
    if scenarios is not None and (not isinstance(scenarios, list) or not scenarios):
        errors.append("scenarios 为空：spatial 模式至少需要配置 1 个场景（见 settings.json 示例）")


def _validate_tracking(settings: dict, base_dir: str, errors: List[str], warnings: List[str]) -> None:
    cam_ids = _validate_cameras(settings, errors)
    _validate_topology(settings, cam_ids, errors, warnings)
    _validate_tracking_section(settings, errors)
    _validate_trajectory(settings, base_dir, cam_ids, errors, warnings)
    _validate_api_server(settings, errors)


def _validate_cameras(settings: dict, errors: List[str]) -> set:
    cameras = settings.get("cameras")
    cam_ids = set()
    if not isinstance(cameras, list) or not cameras:
        errors.append("cameras 未配置或为空：tracking 模式至少需要 1 路摄像头（见 settings.json 示例）")
        return cam_ids

    for i, cam in enumerate(cameras):
        if not isinstance(cam, dict):
            errors.append(f"cameras[{i}] 不是对象（JSON object）")
            continue
        cid = cam.get("id")
        if not isinstance(cid, str) or not cid.strip():
            errors.append(f"cameras[{i}] 缺少 id：每路摄像头必须有唯一字符串 id")
            continue
        if cid in cam_ids:
            errors.append(f"摄像头 id 重复: {cid!r}（id 必须唯一，轨迹/事件都靠它区分）")
        cam_ids.add(cid)
        if not cam.get("source"):
            errors.append(f"摄像头 {cid!r} 缺少 source（RTSP 地址 / 摄像头索引 / 视频文件）")
    return cam_ids


def _validate_topology(settings: dict, cam_ids: set, errors: List[str], warnings: List[str]) -> None:
    topology = settings.get("topology", {})
    if not isinstance(topology, dict):
        errors.append("topology 需为对象（如 {\"links\": [...]}）")
        return

    links = topology.get("links", [])
    if not isinstance(links, list):
        errors.append("topology.links 需为数组")
        return

    for i, link in enumerate(links):
        if not isinstance(link, dict):
            errors.append(f"topology.links[{i}] 不是对象")
            continue
        for key in ("from", "to"):
            value = link.get(key)
            if value is None:
                errors.append(f"topology.links[{i}] 缺少 {key!r}（应为摄像头 id）")
            elif cam_ids and value not in cam_ids:
                errors.append(
                    f"topology.links[{i}].{key}={value!r} 不是已配置的摄像头 id（可用: {sorted(cam_ids)}）"
                )
        _validate_transit_sec(link.get("transit_sec", [0, 30]), i, errors)

    if len(cam_ids) >= 2 and not links:
        warnings.append(
            "配置了多路摄像头但 topology.links 为空：跨摄关联将只依赖特征库，"
            "建议按实际走动关系补充 links（可显著减少串人）"
        )


def _validate_transit_sec(value, index: int, errors: List[str]) -> None:
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        errors.append(f"topology.links[{index}].transit_sec 需为 [最小秒, 最大秒]，当前: {value!r}")
        return
    try:
        low, high = float(value[0]), float(value[1])
    except (TypeError, ValueError):
        errors.append(f"topology.links[{index}].transit_sec 含非数字项: {value!r}")
        return
    if low < 0 or high < 0:
        errors.append(f"topology.links[{index}].transit_sec 不能为负: {value!r}")
    elif low > high:
        errors.append(f"topology.links[{index}].transit_sec={list(value)} 顺序反了（应为 [最小, 最大] 秒）")


def _validate_tracking_section(settings: dict, errors: List[str]) -> None:
    tracking = settings.get("tracking", {})
    if not isinstance(tracking, dict):
        errors.append("tracking 需为对象（见 settings.json 示例）")
        return

    threshold = tracking.get("reid_threshold")
    if threshold is not None:
        if isinstance(threshold, bool) or not isinstance(threshold, (int, float)):
            errors.append(f"tracking.reid_threshold={threshold!r} 无效：需为数字")
        elif not (0.0 < float(threshold) <= 1.0):
            errors.append(f"tracking.reid_threshold={threshold!r} 超出范围：需在 (0, 1] 之间")

    classes = tracking.get("track_classes", ["person"])
    if not isinstance(classes, list) or not classes:
        errors.append('tracking.track_classes 需为非空数组（如 ["person"]）')


def _validate_trajectory(settings: dict, base_dir: str, cam_ids: set,
                         errors: List[str], warnings: List[str]) -> None:
    trajectory = settings.get("trajectory", {})
    if not isinstance(trajectory, dict):
        errors.append("trajectory 需为对象（见 settings.json 示例）")
        return

    render_size = trajectory.get("render_size", [1200, 900])
    if not isinstance(render_size, (list, tuple)) or len(render_size) != 2 \
            or not all(isinstance(v, int) and v > 0 for v in render_size):
        errors.append(f"trajectory.render_size 需为 [宽, 高] 正整数，当前: {render_size!r}")

    positions = trajectory.get("camera_positions", {})
    if not isinstance(positions, dict):
        errors.append("trajectory.camera_positions 需为对象（摄像头 id -> 位置配置）")
    elif cam_ids:
        unknown = sorted(k for k in positions if k not in cam_ids)
        if unknown:
            warnings.append(f"trajectory.camera_positions 含未配置的摄像头 id: {unknown}（将被忽略）")
        missing = sorted(c for c in cam_ids if c not in positions)
        if missing:
            warnings.append(
                f"摄像头未标定平面位置: {missing}（轨迹图将按原点估算方向）；"
                "可运行 python scripts/calibrate_positions.py 交互式标定"
            )

    floor = trajectory.get("floor_plan_image", "")
    if floor:
        path = floor if os.path.isabs(str(floor)) else os.path.join(base_dir, str(floor))
        if not os.path.exists(path):
            warnings.append(
                f"平面图不存在: {floor}（将自动使用网格占位图；把平面图放到 scripts/{floor} 更直观）"
            )


def _validate_api_server(settings: dict, errors: List[str]) -> None:
    api_cfg = settings.get("api_server", {})
    if not isinstance(api_cfg, dict):
        errors.append("api_server 需为对象（如 {\"host\": \"127.0.0.1\", \"port\": 8765}）")
        return
    port = api_cfg.get("port", 8765)
    if isinstance(port, bool) or not isinstance(port, int) or not (1 <= port <= 65535):
        errors.append(f"api_server.port={port!r} 无效：需为 1~65535 的整数")
