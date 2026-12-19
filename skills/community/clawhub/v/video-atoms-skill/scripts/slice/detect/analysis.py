"""检测共享视频帧分析：单次解码流式产出逐帧指标与光流运动样本。"""

from __future__ import annotations

import importlib
import math
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import numpy as np

from ..contracts import round_score, round_time
from ..defaults import MOTION_FLOW_WIDTH, MOTION_FPS, VIDEO_ANALYSIS_WIDTH
from ..errors import SegError
from ..ffmpeg import ffmpeg_exe, probe_video_packet_times
from ..process import binary_process_stream
from .common import cfg_float, cfg_int


def _laplacian_var(gray: np.ndarray) -> float:
    if gray.shape[0] < 3 or gray.shape[1] < 3:
        return 0.0
    lap = -4.0 * gray[1:-1, 1:-1] + gray[:-2, 1:-1] + gray[2:, 1:-1] + gray[1:-1, :-2] + gray[1:-1, 2:]
    return float(np.var(lap)) if lap.size else 0.0


def _hist16_l1(prev: np.ndarray, cur: np.ndarray) -> float:
    total = 0.0
    for channel in range(3):
        a = np.bincount((prev[..., channel].astype(np.uint16) >> 4).ravel(), minlength=16).astype(np.float64)
        b = np.bincount((cur[..., channel].astype(np.uint16) >> 4).ravel(), minlength=16).astype(np.float64)
        a /= max(float(a.sum()), 1.0)
        b /= max(float(b.sum()), 1.0)
        total += float(np.abs(a - b).sum())
    return 0.25 * (total / 3.0)


def _frame_metrics(
    rgb: np.ndarray,
    gray: np.ndarray,
    t: float,
    prev_rgb: np.ndarray | None,
    prev_gray: np.ndarray | None,
    prev_profiles: tuple[np.ndarray, np.ndarray] | None,
) -> tuple[dict[str, Any], tuple[np.ndarray, np.ndarray]]:
    luma = float(gray.mean())
    contrast = float(gray.std())
    sharpness = min(_laplacian_var(gray), 1e6)
    q02, q98 = np.quantile(gray, [0.02, 0.98])
    over = float(np.mean(gray >= 245.0))
    under = float(np.mean(gray <= 10.0))
    luma_hist = np.bincount(np.clip(gray, 0, 255).astype(np.uint8).ravel(), minlength=256).astype(np.uint32)
    row_prof = gray.mean(axis=1)
    col_prof = gray.mean(axis=0)

    diff = 0.0
    hist = 0.0
    fingerprint = 0.0
    mad_gray = 0.0
    if prev_rgb is not None and prev_gray is not None and prev_profiles is not None:
        mean_abs_rgb = float(np.abs(rgb.astype(np.float32) - prev_rgb.astype(np.float32)).mean() / 255.0)
        diff = min(1.0, mean_abs_rgb * 8.0)
        hist = _hist16_l1(prev_rgb, rgb)
        prev_row, prev_col = prev_profiles
        fingerprint = float(
            (np.mean(np.abs(row_prof - prev_row)) + np.mean(np.abs(col_prof - prev_col))) / (2.0 * 255.0)
        )
        mad_gray = float(np.mean(np.abs(gray - prev_gray)) / 255.0)

    metrics = {
        "t": round_time(t),
        "luma": luma,
        "contrast": contrast,
        "sharpness": sharpness,
        "q02": float(q02),
        "q98": float(q98),
        "over_ratio": over,
        "under_ratio": under,
        "diff": round_score(diff),
        "hist": round_score(hist),
        "fingerprint": round_score(fingerprint),
        "mad_gray": mad_gray,
        "luma_hist": luma_hist,
    }
    return metrics, (row_prof, col_prof)


def _flow_dims(analysis_w: int, analysis_h: int, flow_width: int) -> tuple[int, int]:
    long_side = max(8, flow_width)
    if analysis_w >= analysis_h:
        width = long_side
        height = max(2, int(round(width * analysis_h / max(analysis_w, 1) / 2.0)) * 2)
        return width, height
    height = long_side
    width = max(2, int(round(height * analysis_w / max(analysis_h, 1) / 2.0)) * 2)
    return width, height


def _prepare_gray(cv2: Any, gray: np.ndarray, width: int, height: int) -> np.ndarray:
    gray_u8: np.ndarray = np.clip(gray, 0, 255).astype(np.uint8)
    if gray_u8.shape[1] == width and gray_u8.shape[0] == height:
        return gray_u8
    resized = cv2.resize(gray_u8, (width, height), interpolation=cv2.INTER_AREA)
    return np.asarray(resized, dtype=np.uint8)


def _fit_similarity(
    cv2: Any,
    prev_gray: np.ndarray,
    cur_gray: np.ndarray,
    grid_x: np.ndarray,
    grid_y: np.ndarray,
) -> tuple[float, float, float, float, float, float]:
    flow = cv2.calcOpticalFlowFarneback(prev_gray, cur_gray, None, 0.5, 3, 15, 3, 5, 1.2, 0)
    height, width = prev_gray.shape
    fx = flow[grid_y, grid_x, 0].astype(np.float64).ravel()
    fy = flow[grid_y, grid_x, 1].astype(np.float64).ravel()
    x = grid_x.astype(np.float64) - width / 2.0
    y = grid_y.astype(np.float64) - height / 2.0
    count = len(x)
    if count == 0:
        return 0.0, 0.0, 1.0, 0.0, 0.0, 0.0
    matrix = np.zeros((2 * count, 4), dtype=np.float64)
    rhs = np.zeros(2 * count, dtype=np.float64)
    matrix[0::2, 0] = x
    matrix[0::2, 1] = -y
    matrix[0::2, 2] = 1.0
    matrix[1::2, 0] = y
    matrix[1::2, 1] = x
    matrix[1::2, 3] = 1.0
    rhs[0::2] = fx
    rhs[1::2] = fy
    solution, _residuals, _rank, _sv = np.linalg.lstsq(matrix, rhs, rcond=None)
    da, b, tx, ty = (float(v) for v in solution)
    pred_x = x * da - y * b + tx
    pred_y = x * b + y * da + ty
    res = np.sqrt((fx - pred_x) ** 2 + (fy - pred_y) ** 2)
    residual = float(np.mean(res) / max(width, 1)) if res.size else 0.0
    residual_p90 = float(np.percentile(res, 90) / max(width, 1)) if res.size else 0.0
    scale = 1.0 + da
    rotation_deg = math.degrees(math.atan2(b, scale)) if (abs(b) > 1e-9 or abs(scale - 1.0) > 1e-9) else 0.0
    return tx, ty, scale, rotation_deg, residual, residual_p90


def _motion_sample(
    cv2: Any,
    prev_gray: np.ndarray,
    cur_gray: np.ndarray,
    t: float,
    dt: float,
    prev_time: float,
    grid_x: np.ndarray,
    grid_y: np.ndarray,
    flow_width: int,
    flow_height: int,
) -> dict[str, Any]:
    tx, ty, scale, rotation_deg, residual, residual_p90 = _fit_similarity(cv2, prev_gray, cur_gray, grid_x, grid_y)
    safe_dt = dt if dt > 1e-6 else max(prev_time, 1e-3)
    baseline_scale = 1920.0 / max(flow_width, 1)
    tx_px_s = tx * baseline_scale / safe_dt
    ty_px_s = ty * baseline_scale / safe_dt
    scale_pct_s = (scale - 1.0) / safe_dt * 100.0
    rot_deg_s = rotation_deg / safe_dt
    return {
        "t": round_time(t),
        "dt": round_time(safe_dt),
        "tx_px_s": round(tx_px_s, 3),
        "ty_px_s": round(ty_px_s, 3),
        "scale_pct_s": round(scale_pct_s, 3),
        "rot_deg_s": round(rot_deg_s, 3),
        "residual": round_score(residual),
        "residual_p90": round_score(residual_p90),
        "width": int(flow_width),
        "height": int(flow_height),
    }


def _analysis_dims(meta: dict[str, Any]) -> tuple[int, int]:
    long_side = int(VIDEO_ANALYSIS_WIDTH)
    display_w = float(meta.get("display_width") or meta.get("width") or 16)
    display_h = float(meta.get("display_height") or meta.get("height") or 9)
    if display_w >= display_h:
        width = long_side
        height = max(2, int(round(width * display_h / max(display_w, 1.0) / 2.0)) * 2)
        return width, height
    height = long_side
    width = max(2, int(round(height * display_w / max(display_h, 1.0) / 2.0)) * 2)
    return width, height


def _decode_command(meta: dict[str, Any], range_pair: tuple[float, float], width: int, height: int) -> list[str]:
    start, end = range_pair
    cmd = [ffmpeg_exe(), "-hide_banner", "-nostdin", "-loglevel", "error"]
    if start > 1e-9:
        cmd.extend(["-copyts", "-start_at_zero", "-ss", f"{start:.3f}"])
    cmd.extend(
        [
            "-i",
            meta["source"],
            "-map",
            "0:v:0",
            "-an",
            "-vf",
            f"trim=start={start:.6f}:end={end:.6f},scale={width}:{height}:flags=bilinear",
            "-fps_mode",
            "passthrough",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "pipe:1",
        ]
    )
    return cmd


def _iter_frames(
    meta: dict[str, Any],
    range_pair: tuple[float, float],
    width: int,
    height: int,
) -> Iterator[np.ndarray]:
    frame_bytes = width * height * 3
    frame_count = 0
    cmd = _decode_command(meta, range_pair, width, height)
    with binary_process_stream(cmd) as stream:
        while True:
            raw = stream.read_exact(frame_bytes)
            if len(raw) < frame_bytes:
                break
            frame_count += 1
            yield np.frombuffer(raw, dtype=np.uint8).reshape(height, width, 3)
        returncode, stderr_text = stream.finish()
    if returncode != 0:
        raise SegError(
            "DETECT_FAILED",
            f"视频解码失败（退出码 {returncode}）",
            hint="确认源文件可正常解码；可先用 media.probe 或 media.transcode 生成规范代理",
            details={"source": meta["source"], "stderr": stderr_text.strip()[-800:]},
        )
    if frame_count == 0:
        raise SegError(
            "DETECT_FAILED",
            "未解码到任何视频帧",
            hint="检查 --range 是否落在视频有效区间内，并用 media.probe 确认时长",
            details={"source": meta["source"], "range": list(range_pair)},
        )


class _MotionTracker:
    """按固定采样间隔把逐帧灰度转换为全局运动样本。"""

    def __init__(
        self,
        cv2_module: Any,
        flow_w: int,
        flow_h: int,
        grid_x: np.ndarray,
        grid_y: np.ndarray,
        motion_fps: float,
        start: float,
    ) -> None:
        self.cv2 = cv2_module
        self.flow_w = flow_w
        self.flow_h = flow_h
        self.grid_x = grid_x
        self.grid_y = grid_y
        self.step = 1.0 / motion_fps
        self.prev_gray: np.ndarray | None = None
        self.prev_time = start
        self.next_target = start + self.step

    def update(self, gray: np.ndarray, t: float) -> dict[str, Any] | None:
        flow_gray = _prepare_gray(self.cv2, gray, self.flow_w, self.flow_h)
        if self.prev_gray is None:
            self.prev_gray = flow_gray
            self.prev_time = t
            return None
        if t + 1e-6 < self.next_target:
            return None
        dt = t - self.prev_time
        sample: dict[str, Any] | None = None
        if dt > 1e-6:
            sample = _motion_sample(
                self.cv2,
                self.prev_gray,
                flow_gray,
                t,
                dt,
                self.prev_time,
                self.grid_x,
                self.grid_y,
                self.flow_w,
                self.flow_h,
            )
        self.prev_gray = flow_gray
        self.prev_time = t
        while self.next_target <= t + 1e-6:
            self.next_target += self.step
        return sample


def _vfr_frame_times(meta: dict[str, Any], range_pair: tuple[float, float]) -> list[float] | None:
    """读取 VFR 源视频的帧时间戳（按 pts 排序）并截取当前检测区间。"""
    try:
        times = probe_video_packet_times(Path(str(meta["source"])))
    except SegError:
        return None
    if times is None:
        return None
    start, end = range_pair
    selected = [t for t in times if t >= start - 1e-6 and t < end - 1e-6]
    return selected or None


def _resolve_vfr_frame_times(
    meta: dict[str, Any],
    range_pair: tuple[float, float],
    warnings: list[str],
) -> list[float] | None:
    if not bool(meta.get("vfr")):
        return None
    times = _vfr_frame_times(meta, range_pair)
    if times is None:
        warnings.append("VFR 帧时间戳不可用，检测时间按平均帧率估算")
    return times


def _frame_time(
    frame_index: int,
    vfr_frame_times: list[float] | None,
    first_time: float,
    fps_value: float,
) -> float:
    if vfr_frame_times is None:
        return first_time + frame_index / fps_value
    if frame_index < len(vfr_frame_times):
        return vfr_frame_times[frame_index]
    fallback_step = vfr_frame_times[-1] - vfr_frame_times[-2] if len(vfr_frame_times) >= 2 else 1.0 / fps_value
    return vfr_frame_times[-1] + (frame_index - len(vfr_frame_times) + 1) * max(fallback_step, 1e-6)


def analyze_video(
    meta: dict[str, Any],
    range_pair: tuple[float, float],
    config: dict[str, Any],
    *,
    need_frames: bool,
    need_motion: bool,
) -> dict[str, Any]:
    """单次解码流式计算逐帧指标；按需抽样计算光流运动。"""
    start, end = range_pair
    fps = meta.get("fps")
    if fps is None or float(fps) <= 0:
        raise SegError(
            "DETECT_FAILED",
            "视频缺少有效帧率，无法按帧分析",
            hint="先用 media.probe 检查源文件，或转码为恒定帧率代理后再检测",
            details={"source": meta["source"]},
        )
    fps_value = float(fps)
    analysis_w, analysis_h = _analysis_dims(meta)
    motion_fps = max(0.1, cfg_float(config, "detect.motion.motion_fps", MOTION_FPS))
    flow_width_cfg = max(8, cfg_int(config, "detect.motion.flow_width", MOTION_FLOW_WIDTH))
    flow_w, flow_h = _flow_dims(analysis_w, analysis_h, flow_width_cfg)

    warnings: list[str] = []
    vfr_frame_times = _resolve_vfr_frame_times(meta, range_pair, warnings)
    tracker: _MotionTracker | None = None
    if need_motion:
        try:
            cv2_module = importlib.import_module("cv2")
        except ImportError:
            warnings.append("未安装 opencv-python-headless，motion/stability 运动分析返回空结果")
        else:
            xs = np.arange(0, flow_w, 8, dtype=np.int64)
            ys = np.arange(0, flow_h, 8, dtype=np.int64)
            mesh_x, mesh_y = np.meshgrid(xs, ys)
            tracker = _MotionTracker(cv2_module, flow_w, flow_h, mesh_x.ravel(), mesh_y.ravel(), motion_fps, start)

    metrics_list: list[dict[str, Any]] = []
    motion_samples: list[dict[str, Any]] = []
    prev_rgb: np.ndarray | None = None
    prev_gray: np.ndarray | None = None
    prev_profiles: tuple[np.ndarray, np.ndarray] | None = None
    first_time = (math.ceil(start * fps_value - 1e-6) / fps_value) if start > 1e-9 else 0.0
    frame_index = 0
    decoded_frames = 0
    for pixels in _iter_frames(meta, range_pair, analysis_w, analysis_h):
        decoded_frames += 1
        rgb = pixels.astype(np.float32)
        gray = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
        t = _frame_time(frame_index, vfr_frame_times, first_time, fps_value)
        frame_index += 1
        if t >= end - 1e-6:
            continue
        if need_frames:
            metrics, prev_profiles = _frame_metrics(pixels, gray, t, prev_rgb, prev_gray, prev_profiles)
            metrics_list.append(metrics)
        if tracker is not None:
            sample = tracker.update(gray, t)
            if sample is not None:
                motion_samples.append(sample)
        prev_rgb = pixels.copy()
        prev_gray = gray.copy()

    if vfr_frame_times is not None and len(vfr_frame_times) != decoded_frames:
        warnings.append(
            f"VFR 帧时间戳数量（{len(vfr_frame_times)}）与解码帧数（{decoded_frames}）不一致，检测时间按已有时间戳对齐"
        )

    return {
        "metrics": metrics_list,
        "motion_samples": motion_samples,
        "warnings": warnings,
        "fps": fps_value,
        "frame_duration": 1.0 / fps_value,
    }
