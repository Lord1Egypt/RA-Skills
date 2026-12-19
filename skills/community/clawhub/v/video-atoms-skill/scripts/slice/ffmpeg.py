"""FFmpeg / ffprobe 适配层：所有调用都通过 process.py。"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, cast

from .contracts import abs_path
from .errors import SegError
from .process import resolve_tool, run_bytes, run_text


def ffmpeg_exe() -> str:
    return resolve_tool("FFMPEG_PATH", "ffmpeg")


def ffprobe_exe() -> str:
    return resolve_tool("FFPROBE_PATH", "ffprobe")


def run_ffmpeg(
    args: list[str],
    *,
    loglevel: str = "error",
    timeout: float | None = None,
    cwd: str | Path | None = None,
) -> Any:
    """执行 ffmpeg，默认隐藏 banner 与交互输入；cwd 用于避免滤镜参数里的路径转义。"""
    cmd = [ffmpeg_exe(), "-hide_banner", "-nostdin", "-loglevel", loglevel, *args]
    return run_text(cmd, timeout=timeout, cwd=cwd)


def run_ffmpeg_bytes(args: list[str]) -> Any:
    """执行 ffmpeg 并以字节返回 stdout（用于图像管道）。"""
    cmd = [ffmpeg_exe(), "-hide_banner", "-nostdin", "-loglevel", "error", *args]
    return run_bytes(cmd)


def probe_video_packet_times(path: Path) -> list[float] | None:
    """读取视频流全部包时间戳并升序返回（仅解复用、不解码；用于 VFR 帧时间对齐）。"""
    cp = run_text(
        [
            ffprobe_exe(),
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "packet=pts_time,dts_time",
            "-of",
            "csv=p=0",
            str(path),
        ]
    )
    if cp.returncode != 0:
        return None
    times: list[float] = []
    for line in cp.stdout.splitlines():
        for field in line.strip().split(","):
            text = field.strip()
            if not text:
                continue
            try:
                value = float(text)
            except ValueError:
                continue
            if math.isfinite(value):
                times.append(value)
                break
    if not times:
        return None
    return sorted(times)


def probe_raw(path: Path) -> dict[str, Any]:
    """调用 ffprobe 返回原始 JSON 结构。"""
    cp = run_text(
        [
            ffprobe_exe(),
            "-v",
            "error",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            str(path),
        ]
    )
    if cp.returncode != 0:
        raise SegError(
            "PROBE_FAILED",
            f"ffprobe 无法解析媒体：{path.name}",
            hint="确认输入是完整的视频、音频或图片文件",
            details={"path": abs_path(path), "stderr": cp.stderr.strip()[-1000:]},
        )
    try:
        data = json.loads(cp.stdout)
    except json.JSONDecodeError as exc:
        raise SegError(
            "PROBE_FAILED",
            f"ffprobe 输出无法解析：{path.name}",
            hint="确认 ffprobe 工作正常",
            details={"path": abs_path(path), "error": str(exc)},
        ) from exc
    if not isinstance(data, dict):
        raise SegError("PROBE_FAILED", "ffprobe 输出不是 JSON 对象", details={"path": abs_path(path)})
    return cast(dict[str, Any], data)


def parse_fraction(raw: str | None) -> float | None:
    """解析 '30000/1001' 形式帧率或时基，非法返回 None。"""
    if not raw or not isinstance(raw, str):
        return None
    if "/" in raw:
        left, right = raw.split("/", 1)
        try:
            numerator = float(left)
            denominator = float(right)
        except ValueError:
            return None
        if denominator == 0 or numerator <= 0:
            return None
        value = numerator / denominator
    else:
        try:
            value = float(raw)
        except ValueError:
            return None
    if not math.isfinite(value) or value <= 0:
        return None
    return value


_FLAG_CHARS = frozenset(".ABCDEFGHIJKLMNOPQRSTUVWXYZ")


def _parse_flag_list(flag: str) -> set[str]:
    cp = run_text([ffmpeg_exe(), "-hide_banner", flag])
    names: set[str] = set()
    if cp.returncode != 0:
        return names
    for line in cp.stdout.splitlines():
        parts = line.split()
        if len(parts) < 2:
            continue
        token = parts[0]
        # 形如 `..`、`T.`、`TS`、`V....D` 的标记列；图例行的下一列是 `=`，会被 isalnum 排除
        if len(token) >= 2 and set(token) <= _FLAG_CHARS and parts[1][0].isalnum():
            names.add(parts[1])
    return names


def list_filters() -> set[str]:
    return _parse_flag_list("-filters")


def list_encoders() -> set[str]:
    return _parse_flag_list("-encoders")


def ffmpeg_version_text() -> str:
    cp = run_text([ffmpeg_exe(), "-version"])
    if cp.returncode != 0:
        return ""
    lines = cp.stdout.splitlines()
    return lines[0].strip() if lines else ""


def ffprobe_version_text() -> str:
    cp = run_text([ffprobe_exe(), "-version"])
    if cp.returncode != 0:
        return ""
    lines = cp.stdout.splitlines()
    return lines[0].strip() if lines else ""


def find_keyframes(path: Path) -> list[float]:
    """返回源视频关键帧时间（秒，升序）；失败时回退 [0.0]。"""
    cp = run_text(
        [
            ffprobe_exe(),
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-skip_frame",
            "nokey",
            "-show_entries",
            "frame=best_effort_timestamp_time,pts_time",
            "-of",
            "json",
            str(path),
        ]
    )
    if cp.returncode != 0:
        return [0.0]
    try:
        data = json.loads(cp.stdout)
    except json.JSONDecodeError:
        return [0.0]
    frames = data.get("frames") if isinstance(data, dict) else None
    result: list[float] = []
    if isinstance(frames, list):
        for frame in frames:
            if not isinstance(frame, dict):
                continue
            raw = frame.get("best_effort_timestamp_time") or frame.get("pts_time")
            if raw is None:
                continue
            try:
                value = float(raw)
            except (TypeError, ValueError):
                continue
            if math.isfinite(value) and value >= 0:
                result.append(value)
    if not result:
        return [0.0]
    result = sorted(set(result))
    if result[0] > 1e-6:
        result.insert(0, 0.0)
    return result
