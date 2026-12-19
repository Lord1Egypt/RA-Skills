"""media.probe：媒体结构元信息探测（不测量响度/静音）。"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from ..contracts import (
    abs_path,
    check_input_file,
    ensure_output_absent,
    round_time,
    success_envelope,
    write_json,
)
from ..errors import SegError
from ..ffmpeg import parse_fraction, probe_raw
from .common import IMAGE_CODECS, IMAGE_EXTS


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _int_or_none(value: Any) -> int | None:
    if value is None:
        return None
    try:
        return int(str(value))
    except (TypeError, ValueError):
        return None


def _extract_rotation(stream: dict[str, Any]) -> int:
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


def _orientation(width: int, height: int) -> str:
    if width > height:
        return "landscape"
    if height > width:
        return "portrait"
    return "square"


def _sidecar_subtitle(path: Path) -> str | None:
    for suffix in (".srt", ".ass"):
        candidate = path.with_suffix(suffix)
        if candidate.is_file():
            return abs_path(candidate)
    return None


def _split_streams(raw: dict[str, Any]) -> tuple[dict[str, Any] | None, list[dict[str, Any]], list[dict[str, Any]]]:
    streams = [s for s in _as_list(raw.get("streams")) if isinstance(s, dict)]
    video_stream: dict[str, Any] | None = None
    for stream in streams:
        if stream.get("codec_type") != "video":
            continue
        if _as_dict(stream.get("disposition")).get("attached_pic") == 1:
            continue
        video_stream = stream
        break
    audio_streams = [s for s in streams if s.get("codec_type") == "audio"]
    subtitle_streams = [s for s in streams if s.get("codec_type") == "subtitle"]
    return video_stream, audio_streams, subtitle_streams


def _classify(path: Path, video_stream: dict[str, Any] | None, audio_streams: list[dict[str, Any]]) -> tuple[str, bool]:
    if video_stream is not None:
        codec_name = str(video_stream.get("codec_name") or "").lower()
        is_image = path.suffix.lower() in IMAGE_EXTS or codec_name in IMAGE_CODECS
        return ("image" if is_image else "video"), is_image
    if audio_streams:
        return "audio", False
    raise SegError(
        "PROBE_FAILED",
        f"未在文件中找到视频或音频流：{path.name}",
        hint="确认输入是有效的视频、音频或图片文件",
        details={"path": abs_path(path)},
    )


def _video_section(
    path: Path, video_stream: dict[str, Any] | None, is_image: bool, warnings: list[str]
) -> dict[str, Any]:
    section: dict[str, Any] = {
        "width": 0,
        "height": 0,
        "display_width": 0,
        "display_height": 0,
        "rotation": 0,
        "orientation": None,
        "fps": None,
        "r_frame_rate": None,
        "vfr": False,
        "video": None,
        "image_fields": {},
    }
    if video_stream is None:
        return section
    width = _int_or_none(video_stream.get("width")) or 0
    height = _int_or_none(video_stream.get("height")) or 0
    rotation = _extract_rotation(video_stream)
    if abs(rotation) % 180 == 90:
        display_width, display_height = height, width
    else:
        display_width, display_height = width, height
    codec_name = str(video_stream.get("codec_name") or "")
    pix_fmt = str(video_stream.get("pix_fmt") or "")
    section.update(
        {
            "width": width,
            "height": height,
            "display_width": display_width,
            "display_height": display_height,
            "rotation": rotation,
            "orientation": _orientation(display_width, display_height),
            "video": {
                "codec": codec_name or None,
                "pix_fmt": pix_fmt or None,
                "bit_rate": _int_or_none(video_stream.get("bit_rate")),
                "frame_count": _int_or_none(video_stream.get("nb_frames")),
                "color_space": video_stream.get("color_space") or None,
            },
        }
    )
    if is_image:
        lowered = pix_fmt.lower()
        section["image_fields"] = {
            "format": codec_name or path.suffix.lstrip(".").lower(),
            "color_space": pix_fmt or None,
            "has_alpha": ("a" in lowered) or ("pal8" in lowered),
            "is_long_image": height >= width * 3 if width > 0 else False,
        }
        return section
    if width <= 0 or height <= 0:
        raise SegError(
            "PROBE_FAILED",
            f"视频流缺少宽高信息：{path.name}",
            hint="确认视频流完整",
            details={"path": abs_path(path)},
        )
    avg_fps = parse_fraction(video_stream.get("avg_frame_rate"))
    r_fps = parse_fraction(video_stream.get("r_frame_rate"))
    fps = avg_fps or r_fps
    section["fps"] = round(fps, 3) if fps is not None else None
    section["r_frame_rate"] = str(video_stream.get("r_frame_rate") or "") or None
    if avg_fps is not None and r_fps is not None and r_fps > 0:
        deviation = abs(avg_fps - r_fps) / r_fps
        if deviation > 0.005:
            section["vfr"] = True
            warnings.append(f"检测到 VFR：avg_frame_rate 与 r_frame_rate 偏差 {deviation * 100:.2f}% 超过 0.5%")
    return section


def _format_duration(fmt: dict[str, Any], is_image: bool, warnings: list[str]) -> float | None:
    if is_image:
        return None
    raw_duration = fmt.get("duration")
    duration: float | None = None
    if raw_duration is not None:
        try:
            duration = round_time(float(raw_duration))
        except (TypeError, ValueError):
            duration = None
    if duration is None:
        warnings.append("ffprobe 未返回时长，相关时间范围操作可能不可用")
    return duration


def _audio_section(audio_streams: list[dict[str, Any]]) -> dict[str, Any]:
    audio_list: list[dict[str, Any]] = []
    for stream in audio_streams:
        tags = _as_dict(stream.get("tags"))
        audio_list.append(
            {
                "index": _int_or_none(stream.get("index")),
                "codec": stream.get("codec_name") or None,
                "channels": _int_or_none(stream.get("channels")),
                "sample_rate": _int_or_none(stream.get("sample_rate")),
                "bit_rate": _int_or_none(stream.get("bit_rate")),
                "language": tags.get("language"),
            }
        )
    audio_list.sort(key=lambda item: item["index"] if item["index"] is not None else 10**9)
    return {"available": bool(audio_list), "streams": audio_list}


def _subtitle_section(path: Path, subtitle_streams: list[dict[str, Any]]) -> dict[str, Any]:
    subtitle_list: list[dict[str, Any]] = []
    for stream in subtitle_streams:
        tags = _as_dict(stream.get("tags"))
        subtitle_list.append(
            {
                "index": _int_or_none(stream.get("index")),
                "codec": stream.get("codec_name") or None,
                "language": tags.get("language"),
            }
        )
    subtitle_list.sort(key=lambda item: item["index"] if item["index"] is not None else 10**9)
    return {"sidecar": _sidecar_subtitle(path), "streams": subtitle_list}


def build_probe(path_value: str | Path) -> dict[str, Any]:
    """构建 probe 契约对象。"""
    path = check_input_file(path_value)
    raw = probe_raw(path)
    fmt = _as_dict(raw.get("format"))
    video_stream, audio_streams, subtitle_streams = _split_streams(raw)
    media_type, is_image = _classify(path, video_stream, audio_streams)
    warnings: list[str] = []
    duration = _format_duration(fmt, is_image, warnings)
    video = _video_section(path, video_stream, is_image, warnings)
    audio = _audio_section(audio_streams)
    subtitles = _subtitle_section(path, subtitle_streams)
    result: dict[str, Any] = {
        "kind": "probe",
        "version": 1,
        "source": abs_path(path),
        "media_type": media_type,
        "container": fmt.get("format_name") or None,
        "duration": duration,
        "fps": video["fps"],
        "r_frame_rate": video["r_frame_rate"],
        "vfr": video["vfr"],
        "width": video["width"] or None,
        "height": video["height"] or None,
        "display_width": video["display_width"] or None,
        "display_height": video["display_height"] or None,
        "rotation": video["rotation"],
        "orientation": video["orientation"],
        "has_audio": audio["available"],
        "video": video["video"],
        "audio": audio,
        "subtitles": subtitles,
    }
    if is_image:
        result.update(video["image_fields"])
    result["warnings"] = warnings
    return result


def probe_summary(probe: dict[str, Any]) -> dict[str, Any]:
    """供上层 summary 使用的精简探测摘要。"""
    keys = (
        "media_type",
        "container",
        "duration",
        "fps",
        "vfr",
        "width",
        "height",
        "display_width",
        "display_height",
        "rotation",
        "orientation",
        "has_audio",
    )
    return {key: probe.get(key) for key in keys}


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("probe", help="探测媒体结构元信息")
    parser.add_argument("source", help="媒体文件路径")
    parser.add_argument("--out", help="可选 probe.json 输出路径")
    parser.add_argument("--config", default=None, help="配置覆盖 JSON 路径")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    probe = build_probe(args.source)
    warnings = list(probe.get("warnings", []))
    out_path: str | None = None
    if args.out:
        out = Path(args.out)
        ensure_output_absent(out, False)
        out_path = write_json(out, probe, force=False)
    summary = probe_summary(probe)
    summary["subtitle_count"] = len(probe["subtitles"]["streams"])
    envelope = success_envelope(
        out=out_path,
        summary=summary,
        warnings=warnings,
        data=None if out_path else probe,
    )
    return envelope
