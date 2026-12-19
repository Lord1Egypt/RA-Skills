"""media.gif：把视频整段或区间转为循环 GIF。"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from ..contracts import (
    abs_path,
    cleanup_temp,
    ensure_output_absent,
    parse_range,
    replace_temp,
    round_time,
    success_envelope,
    temp_output_path,
)
from ..defaults import GIF_COLORS, GIF_FPS, GIF_WIDTH
from ..errors import SegError
from ..ffmpeg import run_ffmpeg
from .probe import build_probe, probe_summary


def _validate_options(fps: int, width: int, colors: int) -> None:
    if fps < 1 or fps > 50:
        raise SegError("USAGE_INVALID", f"--fps 必须是 1–50 的整数：{fps}", details={"fps": fps})
    if width < 2:
        raise SegError("USAGE_INVALID", f"--width 必须是 >=2 的整数：{width}", details={"width": width})
    if colors < 2 or colors > 256:
        raise SegError("USAGE_INVALID", f"--colors 必须是 2–256 的整数：{colors}", details={"colors": colors})


def _resolve_range(range_text: str | None, duration: float) -> tuple[float, float]:
    if range_text is None:
        return 0.0, round_time(duration)
    start, end = parse_range(range_text)
    if end > duration + 0.001:
        raise SegError(
            "INPUT_RANGE",
            f"请求区间超出视频时长：{range_text}",
            hint=f"确保 0 <= start < end <= {duration:.3f}",
            details={"start": start, "end": end, "duration": duration},
        )
    end = min(end, duration)
    if end <= start:
        raise SegError(
            "INPUT_RANGE",
            f"请求区间为空：{range_text}",
            hint=f"确保 0 <= start < end <= {duration:.3f}",
            details={"start": start, "end": end, "duration": duration},
        )
    return round_time(start), round_time(end)


def video_to_gif(
    video_value: str | Path,
    out_value: str | Path,
    *,
    range_text: str | None = None,
    fps: int = GIF_FPS,
    width: int = GIF_WIDTH,
    colors: int = GIF_COLORS,
    force: bool = False,
) -> dict[str, Any]:
    video = Path(video_value)
    probe = build_probe(video)
    if probe.get("media_type") != "video":
        raise SegError(
            "INPUT_INVALID",
            "仅视频文件可转 GIF",
            hint="传入视频文件",
            details={"source": abs_path(video), "media_type": probe.get("media_type")},
        )
    out = Path(out_value)
    if out.suffix.lower() != ".gif":
        raise SegError("USAGE_INVALID", f"--out 必须以 .gif 结尾：{out.name}", hint="例如 --out demo.gif")
    _validate_options(fps, width, colors)
    raw_duration = probe.get("duration")
    if not isinstance(raw_duration, (int, float)) or float(raw_duration) <= 0:
        raise SegError("INPUT_INVALID", "源视频缺少有效时长，无法转 GIF", details={"source": abs_path(video)})
    duration = float(raw_duration)
    start, end = _resolve_range(range_text, duration)
    ensure_output_absent(out, force)
    tmp = temp_output_path(out)
    vf = (
        f"fps={fps},scale={width}:-1:flags=lanczos,"
        f"split[s0][s1];[s0]palettegen=max_colors={colors}[p];"
        f"[s1][p]paletteuse=dither=bayer:bayer_scale=5"
    )
    args = [
        "-ss",
        f"{start:g}",
        "-t",
        f"{end - start:g}",
        "-i",
        str(video.resolve()),
        "-vf",
        vf,
        "-loop",
        "0",
        "-an",
        "-y",
        str(tmp.resolve()),
    ]
    try:
        cp = run_ffmpeg(args)
        if cp.returncode != 0 or not tmp.exists() or tmp.stat().st_size == 0:
            raise SegError(
                "MEDIA_FAILED",
                "视频转 GIF 失败",
                hint="确认 FFmpeg 支持 palettegen/paletteuse（运行 `ops doctor`）且输出路径可写",
                details={"stderr": cp.stderr.strip()[-1000:]},
            )
        out_probe = build_probe(tmp)
        replace_temp(tmp, out)
    finally:
        cleanup_temp(tmp)
    summary: dict[str, Any] = {
        "range": [round_time(start), round_time(end)],
        "fps": fps,
        "width": width,
        "colors": colors,
        "probe": probe_summary(out_probe),
    }
    return success_envelope(out=abs_path(out), summary=summary)


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("gif", help="把视频整段或区间转为循环 GIF")
    parser.add_argument("source", help="视频文件路径")
    parser.add_argument("--out", required=True, help="输出 GIF 路径（须 .gif）")
    parser.add_argument("--range", dest="range_text", default=None, help="可选区间 start:end（秒，默认整段）")
    parser.add_argument("--fps", type=int, default=GIF_FPS, help="GIF 帧率（1–50）")
    parser.add_argument("--width", type=int, default=GIF_WIDTH, help="GIF 宽度像素（>=2，高度等比）")
    parser.add_argument("--colors", type=int, default=GIF_COLORS, help="调色板颜色数（2–256）")
    parser.add_argument("--force", action="store_true", help="覆盖已有输出")
    parser.add_argument("--config", default=None, help="配置覆盖 JSON 路径")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    return video_to_gif(
        args.source,
        args.out,
        range_text=args.range_text,
        fps=args.fps,
        width=args.width,
        colors=args.colors,
        force=args.force,
    )
