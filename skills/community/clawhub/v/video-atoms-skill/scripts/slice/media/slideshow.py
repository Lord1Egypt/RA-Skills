"""media.slideshow：把多张图片按每张时长合成为 mp4（可选配乐）。"""

from __future__ import annotations

import argparse
import math
from pathlib import Path
from typing import Any

from ..contracts import (
    abs_path,
    check_input_file,
    cleanup_temp,
    ensure_output_absent,
    load_json,
    replace_temp,
    round_time,
    success_envelope,
    temp_output_path,
)
from ..defaults import SLIDESHOW_DURATION_PER_IMAGE, SLIDESHOW_FPS
from ..errors import SegError
from ..ffmpeg import run_ffmpeg
from .common import decode_image_or_die
from .probe import build_probe, probe_summary
from .reframe import _parse_size


def _parse_items(items_value: str | Path) -> list[dict[str, Any]]:
    items_path = check_input_file(items_value)
    data = load_json(items_path)
    if not isinstance(data, list) or not data:
        raise SegError("INPUT_INVALID", "--items 必须是非空 JSON 数组", details={"path": abs_path(items_path)})
    parsed: list[dict[str, Any]] = []
    for index, item in enumerate(data):
        if not isinstance(item, dict):
            raise SegError("INPUT_INVALID", f"items 第 {index + 1} 项必须是对象", details={"index": index})
        unknown = sorted(set(item.keys()) - {"image", "duration"})
        if unknown:
            raise SegError(
                "INPUT_INVALID",
                f"items 第 {index + 1} 项含未知字段：{', '.join(unknown)}",
                details={"index": index, "unknown": unknown},
            )
        image = item.get("image")
        if not isinstance(image, str) or not image.strip():
            raise SegError("INPUT_INVALID", f"items 第 {index + 1} 项缺少合法 image", details={"index": index})
        duration: float | None = None
        if "duration" in item:
            raw = item["duration"]
            if isinstance(raw, bool) or not isinstance(raw, (int, float)) or not math.isfinite(float(raw)):
                raise SegError(
                    "INPUT_INVALID", f"items 第 {index + 1} 项 duration 必须是数字", details={"index": index}
                )
            duration = float(raw)
            if duration <= 0:
                raise SegError(
                    "INPUT_INVALID", f"items 第 {index + 1} 项 duration 必须大于 0", details={"index": index}
                )
        image_path = Path(image.strip())
        if not image_path.is_absolute():
            image_path = items_path.parent / image_path
        image_path = check_input_file(image_path)
        decode_image_or_die(image_path)
        parsed.append({"image": abs_path(image_path), "duration": duration})
    return parsed


def _validate_args(duration_per_image: float, fps: int) -> None:
    if not math.isfinite(duration_per_image) or duration_per_image <= 0:
        raise SegError(
            "USAGE_INVALID",
            f"--duration-per-image 必须大于 0：{duration_per_image}",
            details={"value": duration_per_image},
        )
    if fps < 1 or fps > 120:
        raise SegError("USAGE_INVALID", f"--fps 必须是 1–120 的整数：{fps}", details={"fps": fps})


def _canvas_size(size_value: str | None, items: list[dict[str, Any]]) -> tuple[int, int]:
    if size_value is not None:
        return _parse_size(size_value)
    first = decode_image_or_die(Path(items[0]["image"]))
    width, height = first.size
    return max(2, width - width % 2), max(2, height - height % 2)


def _build_args(
    items: list[dict[str, Any]],
    tmp: Path,
    *,
    width: int,
    height: int,
    fps: int,
    total: float,
    audio: Path | None,
) -> list[str]:
    args: list[str] = []
    for item in items:
        args.extend(
            [
                "-loop",
                "1",
                "-framerate",
                "25",
                "-t",
                f"{float(item['duration']):g}",
                "-i",
                str(Path(item["image"]).resolve()),
            ]
        )
    filters: list[str] = []
    labels: list[str] = []
    for index in range(len(items)):
        filters.append(
            f"[{index}:v]scale={width}:{height}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1,fps={fps},format=yuv420p[v{index}]"
        )
        labels.append(f"[v{index}]")
    filters.append(f"{''.join(labels)}concat=n={len(items)}:v=1:a=0[outv]")
    if audio is not None:
        args.extend(["-i", str(audio.resolve())])
        filters.append(f"[{len(items)}:a:0]apad[aout]")
        args.extend(["-filter_complex", ";".join(filters), "-map", "[outv]", "-map", "[aout]"])
        args.extend(["-t", f"{total:g}", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"])
    else:
        args.extend(["-filter_complex", ";".join(filters), "-map", "[outv]", "-t", f"{total:g}", "-an"])
    args.extend(["-c:v", "libx264", "-crf", "20", "-preset", "medium", "-pix_fmt", "yuv420p", "-sn", "-dn", "-y"])
    args.append(str(tmp.resolve()))
    return args


def slideshow(
    items_value: str | Path,
    out_value: str | Path,
    *,
    duration_per_image: float = SLIDESHOW_DURATION_PER_IMAGE,
    fps: int = SLIDESHOW_FPS,
    size: str | None = None,
    audio: str | None = None,
    force: bool = False,
) -> dict[str, Any]:
    _validate_args(duration_per_image, fps)
    parsed = _parse_items(items_value)
    width, height = _canvas_size(size, parsed)
    resolved: list[dict[str, Any]] = []
    for item in parsed:
        duration = float(item["duration"]) if item["duration"] is not None else float(duration_per_image)
        resolved.append({"image": item["image"], "duration": duration})
    total = round_time(sum(item["duration"] for item in resolved))
    audio_path: Path | None = None
    if audio is not None:
        audio_path = check_input_file(audio)
        audio_probe = build_probe(audio_path)
        if not audio_probe.get("has_audio"):
            raise SegError(
                "NO_AUDIO",
                f"配乐输入没有音轨：{audio_path.name}",
                hint="传入含音轨的音频或视频，或不传 --audio",
                details={"audio": abs_path(audio_path)},
            )
    out = Path(out_value)
    ensure_output_absent(out, force)
    tmp = temp_output_path(out)
    warnings: list[str] = []
    try:
        args = _build_args(resolved, tmp, width=width, height=height, fps=fps, total=total, audio=audio_path)
        cp = run_ffmpeg(args)
        if cp.returncode != 0 or not tmp.exists():
            raise SegError(
                "MEDIA_FAILED",
                "图片幻灯片合成失败",
                hint="确认图片可解码、FFmpeg 支持 concat/fps/pad/scale/apad（运行 `ops doctor`）且输出扩展名受支持",
                details={"stderr": cp.stderr.strip()[-1000:]},
            )
        out_probe = build_probe(tmp)
        out_duration = out_probe.get("duration")
        if isinstance(out_duration, (int, float)) and abs(float(out_duration) - total) > 0.3:
            warnings.append(f"输出时长 {float(out_duration):.3f}s 与请求总时长 {total:.3f}s 不一致，请抽查")
        replace_temp(tmp, out)
    finally:
        cleanup_temp(tmp)
    summary: dict[str, Any] = {
        "item_count": len(resolved),
        "total_duration": total,
        "fps": fps,
        "size": {"width": width, "height": height},
        "audio": abs_path(audio_path) if audio_path is not None else None,
        "images": [
            {"index": index, "image": item["image"], "duration": round_time(item["duration"])}
            for index, item in enumerate(resolved)
        ],
        "probe": probe_summary(out_probe),
    }
    return success_envelope(out=abs_path(out), summary=summary, warnings=warnings)


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("slideshow", help="把多张图片按每张时长合成为 mp4（可选配乐）")
    parser.add_argument("--items", required=True, help="图片列表 items.json（[{image, duration?}]）")
    parser.add_argument("--out", required=True, help="输出视频路径")
    parser.add_argument(
        "--duration-per-image", type=float, default=SLIDESHOW_DURATION_PER_IMAGE, help="默认每张图片显示时长（秒）"
    )
    parser.add_argument("--fps", type=int, default=SLIDESHOW_FPS, help="输出帧率（1–120）")
    parser.add_argument("--size", default=None, help="可选画布尺寸 WxH（偶数，默认取首张图片尺寸）")
    parser.add_argument("--audio", default=None, help="可选配乐（音频或带音轨视频）")
    parser.add_argument("--force", action="store_true", help="覆盖已有输出")
    parser.add_argument("--config", default=None, help="配置覆盖 JSON 路径")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    return slideshow(
        args.items,
        args.out,
        duration_per_image=args.duration_per_image,
        fps=args.fps,
        size=args.size,
        audio=args.audio,
        force=args.force,
    )
