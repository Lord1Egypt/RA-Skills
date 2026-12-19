"""detect 共享基础：媒体元信息、配置读取、evidence 契约构建与区间工具。"""

from __future__ import annotations

import argparse
import copy
from pathlib import Path
from typing import Any

from ..config import config_value
from ..contracts import abs_path, check_input_file, round_score, round_time, write_json
from ..defaults import PRODUCERS
from ..errors import SegError
from ..ffmpeg import parse_fraction, probe_raw

IMAGE_CODECS = {"png", "mjpeg", "jpeg", "webp", "bmp", "tiff", "gif", "pnm", "qoi"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff", ".gif"}


def get_config(args: argparse.Namespace) -> dict[str, Any]:
    config = getattr(args, "config_data", None)
    return config if isinstance(config, dict) else {}


def cfg_float(config: dict[str, Any], path: str, default: float) -> float:
    value = config_value(config, path, default)
    return float(value)


def cfg_int(config: dict[str, Any], path: str, default: int) -> int:
    value = config_value(config, path, default)
    return int(round(float(value)))


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _rotation(stream: dict[str, Any]) -> int:
    for side in _as_list(stream.get("side_data_list")):
        if isinstance(side, dict) and "rotation" in side:
            try:
                return int(round(float(side["rotation"])))
            except (TypeError, ValueError):
                continue
    tags = _as_dict(stream.get("tags"))
    raw = tags.get("rotate")
    if raw is not None:
        try:
            return int(round(float(raw)))
        except (TypeError, ValueError):
            pass
    return 0


def _pick_video_stream(streams: list[dict[str, Any]]) -> dict[str, Any] | None:
    for stream in streams:
        if stream.get("codec_type") != "video":
            continue
        if _as_dict(stream.get("disposition")).get("attached_pic") == 1:
            continue
        return stream
    return None


def _video_fields(video_stream: dict[str, Any], path: Path) -> dict[str, Any]:
    codec_name = str(video_stream.get("codec_name") or "").lower()
    is_image = path.suffix.lower() in IMAGE_EXTS or codec_name in IMAGE_CODECS
    try:
        width = int(video_stream.get("width") or 0) or None
        height = int(video_stream.get("height") or 0) or None
    except (TypeError, ValueError):
        width = None
        height = None
    rotation = _rotation(video_stream)
    display_width: int | None = None
    display_height: int | None = None
    if width and height:
        if abs(rotation) % 180 == 90:
            display_width, display_height = height, width
        else:
            display_width, display_height = width, height
    fps: float | None = None
    vfr = False
    if not is_image:
        avg_fps = parse_fraction(video_stream.get("avg_frame_rate"))
        r_fps = parse_fraction(video_stream.get("r_frame_rate"))
        fps = avg_fps or r_fps
        if avg_fps is not None and r_fps is not None and r_fps > 0:
            vfr = abs(avg_fps - r_fps) / r_fps > 0.005
    return {
        "is_image": is_image,
        "media_type": "image" if is_image else "video",
        "has_video": not is_image,
        "width": width,
        "height": height,
        "display_width": display_width,
        "display_height": display_height,
        "rotation": rotation,
        "fps": round(fps, 3) if fps is not None else None,
        "vfr": vfr,
    }


def build_media_meta(source_value: str | Path) -> dict[str, Any]:
    """轻量探测：只取检测原子所需的媒体元信息（不依赖 media.probe）。"""
    path = check_input_file(source_value)
    raw = probe_raw(path)
    fmt = _as_dict(raw.get("format"))
    streams = [s for s in _as_list(raw.get("streams")) if isinstance(s, dict)]
    video_stream = _pick_video_stream(streams)
    audio_streams = [s for s in streams if s.get("codec_type") == "audio"]
    if video_stream is not None:
        video_fields = _video_fields(video_stream, path)
    elif audio_streams:
        video_fields = {
            "is_image": False,
            "media_type": "audio",
            "has_video": False,
            "width": None,
            "height": None,
            "display_width": None,
            "display_height": None,
            "rotation": 0,
            "fps": None,
            "vfr": False,
        }
    else:
        raise SegError(
            "PROBE_FAILED",
            f"未在文件中找到视频或音频流：{path.name}",
            hint="确认输入是有效的视频或音频文件",
            details={"path": abs_path(path)},
        )

    duration: float | None = None
    raw_duration = fmt.get("duration")
    if raw_duration is not None and not bool(video_fields["is_image"]):
        try:
            duration = round_time(float(raw_duration))
        except (TypeError, ValueError):
            duration = None
    return {
        "source": abs_path(path),
        "path": path,
        "media_type": video_fields["media_type"],
        "duration": duration,
        "fps": video_fields["fps"],
        "width": video_fields["width"],
        "height": video_fields["height"],
        "display_width": video_fields["display_width"],
        "display_height": video_fields["display_height"],
        "rotation": video_fields["rotation"],
        "vfr": video_fields["vfr"],
        "has_video": video_fields["has_video"],
        "has_audio": bool(audio_streams),
    }


def require_video(meta: dict[str, Any]) -> None:
    if not meta["has_video"]:
        raise SegError(
            "INPUT_INVALID",
            f"输入不是可分析的视频：{Path(meta['source']).name}",
            hint="传入视频或代理视频文件（音频事实请用 detect audio，图片请用 media 原子）",
            details={"source": meta["source"], "media_type": meta["media_type"]},
        )


def resolve_range(meta: dict[str, Any], range_text: str | None) -> tuple[float, float]:
    """解析并校验检测范围，返回源绝对秒 [start, end]。"""
    if range_text is None:
        duration = meta.get("duration")
        if duration is None or duration <= 0:
            raise SegError(
                "INPUT_INVALID",
                "无法确定媒体时长，无法进行全量检测",
                hint="显式传入 --range start:end，或使用带完整时长的视频/代理",
                details={"source": meta["source"]},
            )
        return 0.0, round_time(float(duration))
    from ..contracts import parse_range

    start, end = parse_range(range_text)
    duration = meta.get("duration")
    if duration is not None and end > float(duration) + 1e-3:
        raise SegError(
            "INPUT_RANGE",
            f"检测区间超出媒体时长 {duration:.3f}s：{start:.3f}:{end:.3f}",
            hint="确保区间落在 [0, duration] 内",
            details={"range": [start, end], "duration": duration},
        )
    if duration is not None:
        end = min(end, round_time(float(duration)))
    if end <= start:
        raise SegError("INPUT_RANGE", "检测区间为空", details={"range": [start, end]})
    return round_time(start), round_time(end)


def make_point(
    label: str,
    t: float,
    score: float | None,
    data: dict[str, Any],
    severity: str | None = None,
) -> dict[str, Any]:
    time_value = round_time(t)
    return {
        "type": "point",
        "label": label,
        "start": time_value,
        "end": time_value,
        "score": round_score(score) if score is not None else None,
        "severity": severity,
        "data": data,
    }


def make_interval(
    label: str,
    start: float,
    end: float,
    *,
    score: float | None = None,
    severity: str | None = None,
    data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "type": "interval",
        "label": label,
        "start": round_time(start),
        "end": round_time(end),
        "score": round_score(score) if score is not None else None,
        "severity": severity,
        "data": data if data is not None else {},
    }


def sort_items(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(
        items,
        key=lambda item: (
            round_time(item["start"]),
            round_time(item["end"]),
            str(item["type"]),
            str(item["label"]),
            str(item.get("severity") or ""),
            round_score(item["score"]) if item.get("score") is not None else -1.0,
        ),
    )


def clean_warnings(warnings: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for warning in warnings:
        if warning not in seen:
            seen.add(warning)
            result.append(warning)
    return result


def build_evidence(
    meta: dict[str, Any],
    range_pair: tuple[float, float],
    producers: list[str],
    items: list[dict[str, Any]],
    *,
    series: dict[str, Any] | None = None,
    stats_extra: dict[str, Any] | None = None,
    warnings: list[str] | None = None,
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    ordered_producers = [name for name in PRODUCERS if name in set(producers)]
    stats: dict[str, Any] = {
        "duration": round_time(meta["duration"]) if meta.get("duration") is not None else None,
        "fps": meta.get("fps"),
        "width": meta.get("width"),
        "height": meta.get("height"),
        "has_audio": bool(meta.get("has_audio")),
    }
    if stats_extra:
        stats.update(stats_extra)
    if config:
        stats["config_override"] = copy.deepcopy(config)
    return {
        "kind": "evidence",
        "version": 1,
        "source": abs_path(meta["source"]),
        "range": [round_time(range_pair[0]), round_time(range_pair[1])],
        "producers": ordered_producers,
        "items": sort_items(items),
        "series": series if series is not None else {},
        "stats": stats,
        "warnings": clean_warnings(warnings or []),
    }


def save_evidence(
    out_value: str | Path,
    evidence: dict[str, Any],
    *,
    force: bool,
) -> dict[str, Any]:
    out_path = write_json(Path(out_value), evidence, force=force)
    summary = {
        "source": evidence["source"],
        "range": evidence["range"],
        "producers": evidence["producers"],
        "item_count": len(evidence["items"]),
        "warning_count": len(evidence["warnings"]),
    }
    return {
        "ok": True,
        "out": out_path,
        "out_dir": None,
        "summary": summary,
        "warnings": list(evidence["warnings"]),
    }


def add_detect_parser(
    subparsers: argparse._SubParsersAction[argparse.ArgumentParser],
    atom: str,
    help_text: str,
    *,
    allow_audio: bool = False,
) -> argparse.ArgumentParser:
    parser = subparsers.add_parser(atom, help=help_text)
    parser.add_argument("source", help="视频/代理路径" if not allow_audio else "视频/音频路径")
    parser.add_argument("--out", required=True, help="输出 evidence.json 路径")
    parser.add_argument("--range", dest="range_text", default=None, help="检测区间 start:end（源绝对秒）")
    parser.add_argument("--config", default=None, help="配置覆盖 JSON 路径")
    parser.add_argument("--force", action="store_true", help="覆盖已有输出")
    return parser


def runs_from_flags(
    times: list[float],
    flags: list[bool],
    frame_duration: float,
    min_duration: float,
    range_end: float,
) -> list[dict[str, float | int]]:
    """把逐帧布尔标记合并为区间（时间由帧时间与帧时长推出，裁剪到 range_end）。"""
    runs: list[dict[str, float | int]] = []
    start_time: float | None = None
    count = 0
    last_end = 0.0
    for t, flag in zip(times, flags, strict=True):
        if flag:
            if start_time is None:
                start_time = t
            count += 1
            last_end = min(range_end, t + frame_duration)
        elif start_time is not None:
            if last_end - start_time >= min_duration - 1e-6:
                runs.append({"start": round_time(start_time), "end": round_time(last_end), "frames": count})
            start_time = None
            count = 0
    if start_time is not None and last_end - start_time >= min_duration - 1e-6:
        runs.append({"start": round_time(start_time), "end": round_time(last_end), "frames": count})
    return runs
