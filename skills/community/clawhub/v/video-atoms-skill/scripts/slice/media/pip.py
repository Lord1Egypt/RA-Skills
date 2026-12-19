"""media.pip：把视频或图片画中画叠加到主视频。"""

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
    replace_temp,
    success_envelope,
    temp_output_path,
)
from ..defaults import PIP_MARGIN, PIP_OPACITY, PIP_POSITION, PIP_WIDTH_RATIO
from ..errors import SegError
from ..ffmpeg import run_ffmpeg
from .common import decode_image_or_die
from .probe import build_probe, probe_summary
from .watermark import _OVERLAY_POS, _POSITIONS, _base_video_args


def _validate_options(position: str, width_ratio: float, margin: int, opacity: float) -> None:
    if position not in _POSITIONS:
        raise SegError("USAGE_INVALID", f"不支持的画中画位置：{position}", hint=f"可选：{', '.join(_POSITIONS)}")
    if not math.isfinite(width_ratio) or not 0 < width_ratio <= 1.0:
        raise SegError("USAGE_INVALID", "--width-ratio 必须在 (0, 1] 范围内", details={"width_ratio": width_ratio})
    if margin < 0:
        raise SegError("USAGE_INVALID", "--margin 不能为负数", details={"margin": margin})
    if not math.isfinite(opacity) or not 0.0 <= opacity <= 1.0:
        raise SegError("USAGE_INVALID", "--opacity 必须在 0 到 1 之间", details={"opacity": opacity})


def _even(value: int) -> int:
    return max(2, value - value % 2)


def _overlay_size(width: int, height: int, ov_w: int, ov_h: int, width_ratio: float) -> tuple[int, int]:
    target_w = _even(max(2, min(width, int(round(width * width_ratio)))))
    target_h = _even(max(2, int(round(target_w * ov_h / ov_w))))
    if target_h > height:
        target_h = _even(max(2, height))
        target_w = min(width, _even(max(2, int(round(target_h * ov_w / ov_h)))))
    return target_w, target_h


def pip_video(
    main_value: str | Path,
    out_value: str | Path,
    *,
    overlay: str,
    position: str = PIP_POSITION,
    width_ratio: float = PIP_WIDTH_RATIO,
    margin: int = PIP_MARGIN,
    opacity: float = PIP_OPACITY,
    force: bool = False,
) -> dict[str, Any]:
    _validate_options(position, width_ratio, margin, opacity)
    main_video = Path(main_value)
    main_probe = build_probe(main_video)
    if main_probe.get("media_type") != "video":
        raise SegError(
            "INPUT_INVALID",
            "主输入必须是视频文件",
            hint="传入主视频路径",
            details={"source": abs_path(main_video), "media_type": main_probe.get("media_type")},
        )
    width = int(main_probe.get("display_width") or main_probe.get("width") or 0)
    height = int(main_probe.get("display_height") or main_probe.get("height") or 0)
    if width <= 0 or height <= 0:
        raise SegError("INPUT_INVALID", "主视频宽高无效", details={"source": abs_path(main_video)})
    overlay_path = check_input_file(overlay)
    overlay_probe = build_probe(overlay_path)
    overlay_type = overlay_probe.get("media_type")
    if overlay_type == "image":
        img = decode_image_or_die(overlay_path)
        ov_w, ov_h = img.size
    elif overlay_type == "video":
        ov_w = int(overlay_probe.get("display_width") or overlay_probe.get("width") or 0)
        ov_h = int(overlay_probe.get("display_height") or overlay_probe.get("height") or 0)
    else:
        raise SegError(
            "INPUT_INVALID",
            "--overlay 必须是视频或图片",
            hint="传入可解码的视频或图片文件",
            details={"overlay": abs_path(overlay_path), "media_type": overlay_type},
        )
    if ov_w <= 0 or ov_h <= 0:
        raise SegError("INPUT_INVALID", "叠加素材宽高无效", details={"overlay": abs_path(overlay_path)})
    target_w, target_h = _overlay_size(width, height, ov_w, ov_h, width_ratio)
    overlay_xy = _OVERLAY_POS[position].format(m=margin)
    filter_complex = (
        f"[1:v:0]format=rgba,scale={target_w}:{target_h},colorchannelmixer=aa={opacity:g}[ov];"
        f"[0:v:0][ov]overlay={overlay_xy}:eof_action=pass,format=yuv420p[outv]"
    )
    out = Path(out_value)
    ensure_output_absent(out, force)
    tmp = temp_output_path(out)
    warnings: list[str] = []
    if overlay_type == "video" and overlay_probe.get("has_audio"):
        warnings.append("叠加视频的音轨已忽略，输出仅保留主视频音轨")
    try:
        args: list[str] = ["-i", str(main_video.resolve())]
        if overlay_type == "image":
            args.extend(["-loop", "1", "-framerate", "25", "-i", str(overlay_path.resolve())])
        else:
            args.extend(["-i", str(overlay_path.resolve())])
        args.extend(["-filter_complex", filter_complex, "-map", "[outv]"])
        if main_probe.get("has_audio"):
            args.extend(["-map", "0:a:0", "-c:a", "aac", "-b:a", "192k"])
        else:
            args.append("-an")
        args.extend(_base_video_args(tmp))
        cp = run_ffmpeg(args)
        if cp.returncode != 0 or not tmp.exists():
            raise SegError(
                "MEDIA_FAILED",
                "画中画叠加失败",
                hint="确认叠加素材可解码、FFmpeg 支持 overlay/colorchannelmixer（运行 `ops doctor`）且输出扩展名受支持",
                details={"stderr": cp.stderr.strip()[-1000:]},
            )
        out_probe = build_probe(tmp)
        main_duration = main_probe.get("duration")
        out_duration = out_probe.get("duration")
        if (
            isinstance(main_duration, (int, float))
            and isinstance(out_duration, (int, float))
            and abs(float(out_duration) - float(main_duration)) > 0.3
        ):
            warnings.append(
                f"输出时长 {float(out_duration):.3f}s 与主视频时长 {float(main_duration):.3f}s 不一致，请抽查"
            )
        replace_temp(tmp, out)
    finally:
        cleanup_temp(tmp)
    summary: dict[str, Any] = {
        "overlay": abs_path(overlay_path),
        "overlay_type": overlay_type,
        "overlay_size": {"width": target_w, "height": target_h},
        "position": position,
        "margin": margin,
        "opacity": opacity,
        "width_ratio": width_ratio,
        "probe": probe_summary(out_probe),
    }
    return success_envelope(out=abs_path(out), summary=summary, warnings=warnings)


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("pip", help="把视频或图片画中画叠加到主视频")
    parser.add_argument("main", help="主视频文件路径")
    parser.add_argument("--overlay", required=True, help="叠加素材路径（视频或图片）")
    parser.add_argument("--out", required=True, help="输出视频路径")
    parser.add_argument("--position", choices=list(_POSITIONS), default=PIP_POSITION, help="画中画位置")
    parser.add_argument("--width-ratio", type=float, default=PIP_WIDTH_RATIO, help="画中画宽度占主视频宽度比例（0-1]")
    parser.add_argument("--margin", type=int, default=PIP_MARGIN, help="距边缘像素（center 忽略）")
    parser.add_argument("--opacity", type=float, default=PIP_OPACITY, help="不透明度 0-1")
    parser.add_argument("--force", action="store_true", help="覆盖已有输出")
    parser.add_argument("--config", default=None, help="配置覆盖 JSON 路径")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    return pip_video(
        args.main,
        args.out,
        overlay=args.overlay,
        position=args.position,
        width_ratio=args.width_ratio,
        margin=args.margin,
        opacity=args.opacity,
        force=args.force,
    )
