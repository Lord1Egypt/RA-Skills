"""media.watermark：给视频叠加图片水印或文字水印。"""

from __future__ import annotations

import argparse
import re
import shutil
import tempfile
from pathlib import Path
from typing import Any

from ..contracts import (
    abs_path,
    check_input_file,
    cleanup_temp,
    ensure_output_absent,
    parse_range,
    replace_temp,
    round_time,
    success_envelope,
    temp_output_path,
)
from ..defaults import (
    WATERMARK_FONT_SIZE_MIN,
    WATERMARK_FONT_SIZE_RATIO,
    WATERMARK_MARGIN,
    WATERMARK_OPACITY,
    WATERMARK_POSITION,
    WATERMARK_WIDTH_RATIO,
)
from ..errors import SegError
from ..ffmpeg import run_ffmpeg
from ..fonts import find_font_path
from .common import decode_image_or_die
from .probe import build_probe, probe_summary

_POSITIONS = ("top-left", "top-right", "bottom-left", "bottom-right", "center")
_OVERLAY_POS = {
    "top-left": "{m}:{m}",
    "top-right": "W-w-{m}:{m}",
    "bottom-left": "{m}:H-h-{m}",
    "bottom-right": "W-w-{m}:H-h-{m}",
    "center": "(W-w)/2:(H-h)/2",
}
_DRAWTEXT_POS = {
    "top-left": "{m}:{m}",
    "top-right": "w-tw-{m}:{m}",
    "bottom-left": "{m}:h-th-{m}",
    "bottom-right": "w-tw-{m}:h-th-{m}",
    "center": "(w-tw)/2:(h-th)/2",
}
_NAMED_COLORS = {
    "white": "white",
    "black": "black",
    "yellow": "yellow",
    "red": "red",
    "green": "green",
    "blue": "blue",
    "cyan": "cyan",
    "magenta": "magenta",
    "gray": "gray",
    "grey": "gray",
}
_HEX_COLOR_RE = re.compile(r"^#([0-9a-fA-F]{6})$")


def _drawtext_color(value: str, opacity: float) -> str:
    lowered = value.strip().lower()
    if lowered in _NAMED_COLORS:
        base = _NAMED_COLORS[lowered]
    else:
        match = _HEX_COLOR_RE.match(value.strip())
        if match is None:
            raise SegError(
                "USAGE_INVALID",
                f"不支持的水印文字颜色：{value}",
                hint="使用颜色名（white/black/yellow/red/green/blue/cyan/magenta/gray）或 #RRGGBB",
                details={"value": value},
            )
        base = f"0x{match.group(1).upper()}"
    return f"{base}@{opacity:g}"


def _validate_common(position: str, margin: int, opacity: float) -> None:
    if position not in _POSITIONS:
        raise SegError("USAGE_INVALID", f"不支持的水印位置：{position}", hint=f"可选：{', '.join(_POSITIONS)}")
    if margin < 0:
        raise SegError("USAGE_INVALID", "--margin 不能为负数")
    if not 0.0 <= opacity <= 1.0:
        raise SegError("USAGE_INVALID", "--opacity 必须在 0 到 1 之间")


def _base_video_args(tmp: Path) -> list[str]:
    return [
        "-c:v",
        "libx264",
        "-crf",
        "20",
        "-preset",
        "medium",
        "-pix_fmt",
        "yuv420p",
        "-sn",
        "-dn",
        "-y",
        str(tmp.resolve()),
    ]


def _image_filter(
    video: Path,
    image: str,
    width: int,
    height: int,
    *,
    position: str,
    margin: int,
    opacity: float,
    width_ratio: float,
    enable: str | None = None,
) -> tuple[list[str], dict[str, Any]]:
    if not 0 < width_ratio <= 1.0:
        raise SegError("USAGE_INVALID", "--width-ratio 必须在 (0, 1] 范围内")
    image_path = check_input_file(image)
    with_image = decode_image_or_die(image_path)
    img_w, img_h = with_image.size
    wm_w = max(2, min(width, int(round(width * width_ratio))))
    wm_h = max(2, int(round(img_h * wm_w / img_w)))
    if wm_h > height:
        wm_h = height
        wm_w = max(2, min(width, int(round(img_w * wm_h / img_h))))
    overlay_xy = _OVERLAY_POS[position].format(m=margin)
    enable_suffix = f":enable='{enable}'" if enable is not None else ""
    filter_complex = (
        f"[1:v:0]format=rgba,scale={wm_w}:{wm_h},colorchannelmixer=aa={opacity:g}[wm];"
        f"[0:v:0][wm]overlay={overlay_xy}{enable_suffix},format=yuv420p[outv]"
    )
    args: list[str] = [
        "-i",
        str(video.resolve()),
        "-i",
        str(image_path.resolve()),
        "-filter_complex",
        filter_complex,
        "-map",
        "[outv]",
    ]
    summary = {
        "kind": "image",
        "image": abs_path(image_path),
        "watermark_size": {"width": wm_w, "height": wm_h},
    }
    return args, summary


def _text_filter(
    video: Path,
    text: str,
    height: int,
    work: Path,
    *,
    position: str,
    margin: int,
    opacity: float,
    font_size: int | None,
    font_color: str,
    enable: str | None = None,
) -> tuple[list[str], dict[str, Any]]:
    if not text.strip():
        raise SegError("USAGE_INVALID", "--text 不能为空")
    font_path = find_font_path()
    if font_path is None:
        raise SegError(
            "DEPENDENCY_MISSING",
            "未找到可用字体，无法绘制文字水印",
            hint="安装系统字体（如 msyh.ttc / Noto Sans CJK），或改用 --image 图片水印",
        )
    font_copy = work / f"wmfont{font_path.suffix.lower() or '.ttf'}"
    shutil.copyfile(font_path, font_copy)
    (work / "wm.txt").write_text(text, encoding="utf-8")
    size = (
        font_size
        if font_size is not None
        else max(WATERMARK_FONT_SIZE_MIN, int(round(height * WATERMARK_FONT_SIZE_RATIO)))
    )
    if size < 1:
        raise SegError("USAGE_INVALID", "--font-size 必须大于 0")
    x_expr, y_expr = _DRAWTEXT_POS[position].format(m=margin).split(":")
    color = _drawtext_color(font_color, opacity)
    enable_suffix = f":enable='{enable}'" if enable is not None else ""
    filter_complex = (
        f"[0:v:0]drawtext=textfile=wm.txt:expansion=none:fontfile={font_copy.name}:fontsize={size}:"
        f"fontcolor={color}:x={x_expr}:y={y_expr}{enable_suffix},format=yuv420p[outv]"
    )
    args: list[str] = ["-i", str(video.resolve()), "-filter_complex", filter_complex, "-map", "[outv]"]
    summary = {"kind": "text", "text": text, "font_size": size, "font_color": font_color}
    return args, summary


def watermark_video(
    video_value: str | Path,
    out_value: str | Path,
    *,
    image: str | None = None,
    text: str | None = None,
    position: str = WATERMARK_POSITION,
    margin: int = WATERMARK_MARGIN,
    opacity: float = WATERMARK_OPACITY,
    width_ratio: float = WATERMARK_WIDTH_RATIO,
    font_size: int | None = None,
    font_color: str = "white",
    range_text: str | None = None,
    force: bool = False,
) -> dict[str, Any]:
    if (image is None) == (text is None):
        raise SegError(
            "USAGE_INVALID", "必须且只能提供 --image 或 --text 之一", hint="图片水印用 --image，文字水印用 --text"
        )
    _validate_common(position, margin, opacity)
    video = Path(video_value)
    probe = build_probe(video)
    if probe.get("media_type") != "video":
        raise SegError(
            "INPUT_INVALID",
            "仅视频文件可叠加水印",
            hint="传入视频文件",
            details={"source": abs_path(video), "media_type": probe.get("media_type")},
        )
    width = int(probe.get("display_width") or probe.get("width") or 0)
    height = int(probe.get("display_height") or probe.get("height") or 0)
    if width <= 0 or height <= 0:
        raise SegError("INPUT_INVALID", "源视频宽高无效，无法叠加水印", details={"source": abs_path(video)})
    range_pair: list[float] | None = None
    enable: str | None = None
    if range_text is not None:
        start, end = parse_range(range_text)
        duration = probe.get("duration")
        if isinstance(duration, (int, float)):
            if end > float(duration) + 0.001:
                raise SegError(
                    "INPUT_RANGE",
                    f"请求区间超出视频时长：{range_text}",
                    hint=f"确保 0 <= start < end <= {float(duration):.3f}",
                    details={"start": start, "end": end, "duration": float(duration)},
                )
            end = min(end, float(duration))
        range_pair = [round_time(start), round_time(end)]
        enable = f"between(t,{range_pair[0]:g},{range_pair[1]:g})"
    out = Path(out_value)
    ensure_output_absent(out, force)
    tmp = temp_output_path(out)
    warnings: list[str] = []
    try:
        with tempfile.TemporaryDirectory(prefix="video-atoms-wm-") as work_dir:
            if image is not None:
                args, extra = _image_filter(
                    video,
                    image,
                    width,
                    height,
                    position=position,
                    margin=margin,
                    opacity=opacity,
                    width_ratio=width_ratio,
                    enable=enable,
                )
            else:
                assert text is not None
                args, extra = _text_filter(
                    video,
                    text,
                    height,
                    Path(work_dir),
                    position=position,
                    margin=margin,
                    opacity=opacity,
                    font_size=font_size,
                    font_color=font_color,
                    enable=enable,
                )
            if probe.get("has_audio"):
                args.extend(["-map", "0:a:0", "-c:a", "aac", "-b:a", "192k"])
            else:
                args.append("-an")
            args.extend(_base_video_args(tmp))
            cp = run_ffmpeg(args, cwd=work_dir)
        if cp.returncode != 0 or not tmp.exists():
            raise SegError(
                "MEDIA_FAILED",
                "水印叠加失败",
                hint="确认水印图片/文字有效、FFmpeg 滤镜可用（overlay/drawtext，运行 `ops doctor`）且输出扩展名受支持",
                details={"stderr": cp.stderr.strip()[-1000:]},
            )
        out_probe = build_probe(tmp)
        src_duration = probe.get("duration")
        out_duration = out_probe.get("duration")
        if (
            isinstance(src_duration, (int, float))
            and isinstance(out_duration, (int, float))
            and abs(float(out_duration) - float(src_duration)) > 0.3
        ):
            warnings.append(f"输出时长 {float(out_duration):.3f}s 与源时长 {float(src_duration):.3f}s 不一致，请抽查")
        replace_temp(tmp, out)
    finally:
        cleanup_temp(tmp)
    summary: dict[str, Any] = {"position": position, "margin": margin, "opacity": opacity, "range": range_pair, **extra}
    summary["probe"] = probe_summary(out_probe)
    return success_envelope(out=abs_path(out), summary=summary, warnings=warnings)


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("watermark", help="给视频叠加图片水印或文字水印")
    parser.add_argument("source", help="视频文件路径")
    parser.add_argument("--out", required=True, help="输出视频路径")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--image", help="水印图片路径（png/jpg 等）")
    group.add_argument("--text", help="文字水印内容")
    parser.add_argument("--position", choices=list(_POSITIONS), default=WATERMARK_POSITION, help="水印位置")
    parser.add_argument("--margin", type=int, default=WATERMARK_MARGIN, help="距边缘像素（center 忽略）")
    parser.add_argument("--opacity", type=float, default=WATERMARK_OPACITY, help="不透明度 0-1")
    parser.add_argument("--width-ratio", type=float, default=WATERMARK_WIDTH_RATIO, help="图片水印宽度占视频宽度比例")
    parser.add_argument("--font-size", type=int, default=None, help="文字水印字号（像素；默认按视频高度 4%% 自动）")
    parser.add_argument("--font-color", default="white", help="文字水印颜色：颜色名或 #RRGGBB")
    parser.add_argument("--range", dest="range_text", default=None, help="可选：仅在该时段显示 start:end（秒）")
    parser.add_argument("--force", action="store_true", help="覆盖已有输出")
    parser.add_argument("--config", default=None, help="配置覆盖 JSON 路径")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    return watermark_video(
        args.source,
        args.out,
        image=args.image,
        text=args.text,
        position=args.position,
        margin=args.margin,
        opacity=args.opacity,
        width_ratio=args.width_ratio,
        font_size=args.font_size,
        font_color=args.font_color,
        range_text=args.range_text,
        force=args.force,
    )
