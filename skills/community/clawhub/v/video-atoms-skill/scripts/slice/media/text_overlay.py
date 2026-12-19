"""media.text-overlay：按 9 宫格位置与可选时段叠加标题/重点文字（描边、底框、透明度、行距）。"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import tempfile
from pathlib import Path
from typing import Any

from PIL import ImageFont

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
    TEXT_OVERLAY_BOX_COLOR,
    TEXT_OVERLAY_BOX_OPACITY,
    TEXT_OVERLAY_BOX_PADDING,
    TEXT_OVERLAY_FONT_SIZE_MIN,
    TEXT_OVERLAY_FONT_SIZE_RATIO,
    TEXT_OVERLAY_LINE_SPACING,
    TEXT_OVERLAY_MARGIN,
    TEXT_OVERLAY_OPACITY,
    TEXT_OVERLAY_OUTLINE,
    TEXT_OVERLAY_POSITION,
)
from ..errors import SegError
from ..ffmpeg import run_ffmpeg
from ..fonts import find_font_path
from .probe import build_probe, probe_summary

_POSITIONS = (
    "top-left",
    "top-center",
    "top-right",
    "middle-left",
    "center",
    "middle-right",
    "bottom-left",
    "bottom-center",
    "bottom-right",
)
_POSITION_EXPR = {
    "top-left": ("{m}", "{m}"),
    "top-center": ("(w-text_w)/2", "{m}"),
    "top-right": ("w-text_w-{m}", "{m}"),
    "middle-left": ("{m}", "(h-text_h)/2"),
    "center": ("(w-text_w)/2", "(h-text_h)/2"),
    "middle-right": ("w-text_w-{m}", "(h-text_h)/2"),
    "bottom-left": ("{m}", "h-text_h-{m}"),
    "bottom-center": ("(w-text_w)/2", "h-text_h-{m}"),
    "bottom-right": ("w-text_w-{m}", "h-text_h-{m}"),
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
_HEX_RE = re.compile(r"^#([0-9a-fA-F]{6})$")


def _text_color(value: str, opacity: float) -> str:
    stripped = value.strip()
    lowered = stripped.lower()
    if lowered in _NAMED_COLORS:
        base = _NAMED_COLORS[lowered]
    else:
        match = _HEX_RE.match(stripped)
        if match is None:
            raise SegError(
                "USAGE_INVALID",
                f"不支持的文字颜色：{value}",
                hint="使用颜色名（white/black/yellow/red/green/blue/cyan/magenta/gray）或 #RRGGBB",
                details={"value": value},
            )
        base = f"0x{match.group(1).upper()}"
    return f"{base}@{opacity:g}"


def _font_roots() -> list[Path]:
    roots: list[Path] = []
    for env_key in ("WINDIR", "SystemRoot"):
        windir = os.environ.get(env_key)
        if windir:
            roots.append(Path(windir) / "Fonts")
            break
    roots.extend(
        [
            Path("/System/Library/Fonts"),
            Path("/Library/Fonts"),
            Path("/usr/share/fonts"),
            Path("/usr/local/share/fonts"),
            Path.home() / ".fonts",
        ]
    )
    return roots


def _resolve_font(explicit: str | None) -> Path:
    if explicit:
        candidate = Path(explicit).expanduser()
        if candidate.is_file():
            return candidate
        target = explicit.strip().lower()
        for root in _font_roots():
            if not root.is_dir():
                continue
            files = sorted([*root.glob("*.ttc"), *root.glob("*.ttf")])
            for font_file in files:
                if target in font_file.stem.lower():
                    return font_file
            for font_file in files:
                try:
                    family = ImageFont.truetype(str(font_file), 20).getname()
                except OSError:
                    continue
                if family and family[0] and str(family[0]).lower() == target:
                    return font_file
        raise SegError(
            "DEPENDENCY_MISSING",
            f"找不到字体：{explicit}",
            hint="传入系统已安装的字体族名或字体文件路径；不传则自动使用系统 CJK 字体",
            details={"font": explicit},
        )
    path = find_font_path()
    if path is None:
        raise SegError(
            "DEPENDENCY_MISSING",
            "未找到可用字体，无法叠加文字",
            hint="安装系统字体（如 msyh.ttc / Noto Sans CJK），或用 --font 指定字体文件路径",
        )
    return path


def _validate_style(
    position: str,
    margin: int,
    font_size: int | None,
    outline: int,
    opacity: float,
    box_opacity: float,
    box_padding: int,
    line_spacing: int,
) -> None:
    if position not in _POSITIONS:
        raise SegError("USAGE_INVALID", f"不支持的文字位置：{position}", hint=f"可选：{', '.join(_POSITIONS)}")
    if margin < 0:
        raise SegError("USAGE_INVALID", "--margin 不能为负数")
    if outline < 0 or outline > 10:
        raise SegError("USAGE_INVALID", "--outline 必须在 0 到 10 之间")
    if not 0.0 <= opacity <= 1.0:
        raise SegError("USAGE_INVALID", "--opacity 必须在 0 到 1 之间")
    if not 0.0 <= box_opacity <= 1.0:
        raise SegError("USAGE_INVALID", "--box-opacity 必须在 0 到 1 之间")
    if box_padding < 0:
        raise SegError("USAGE_INVALID", "--box-padding 不能为负数")
    if line_spacing < 0:
        raise SegError("USAGE_INVALID", "--line-spacing 不能为负数")
    if font_size is not None and font_size < 1:
        raise SegError("USAGE_INVALID", "--font-size 必须大于 0")


def _load_text(text: str | None, text_file: str | None) -> tuple[str, str, Path | None]:
    if (text is None) == (text_file is None):
        raise SegError(
            "USAGE_INVALID", "必须且只能提供 --text 或 --text-file 之一", hint="短文本用 --text，长文本用 --text-file"
        )
    if text_file is None:
        assert text is not None
        content, text_source, text_file_path = text, "inline", None
    else:
        text_file_path = check_input_file(text_file)
        try:
            content = text_file_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise SegError(
                "INPUT_INVALID",
                f"无法读取文本文件：{text_file_path}",
                hint="确认文本文件为 UTF-8 编码且可读",
                details={"path": abs_path(text_file_path), "error": str(exc)},
            ) from exc
        text_source = "file"
    if not content.strip():
        raise SegError("USAGE_INVALID", "叠加文字不能为空")
    return content, text_source, text_file_path


def _encode_overlay(
    video: Path,
    probe: dict[str, Any],
    tmp: Path,
    content: str,
    font_path: Path,
    size: int,
    *,
    position: str,
    margin: int,
    font_color: str,
    outline: int,
    outline_color: str,
    opacity: float,
    box: bool,
    box_color: str,
    box_opacity: float,
    box_padding: int,
    line_spacing: int,
    enable: str | None,
) -> None:
    color_value = _text_color(font_color, opacity)
    outline_value = _text_color(outline_color, opacity)
    box_value = _text_color(box_color, box_opacity)
    with tempfile.TemporaryDirectory(prefix="video-atoms-text-") as work_dir:
        work = Path(work_dir)
        font_copy = work / f"ovfont{font_path.suffix.lower() or '.ttf'}"
        shutil.copyfile(font_path, font_copy)
        (work / "overlay.txt").write_text(content, encoding="utf-8")
        x_expr, y_expr = (part.format(m=margin) for part in _POSITION_EXPR[position])
        draw = (
            f"drawtext=textfile=overlay.txt:expansion=none:fontfile={font_copy.name}:fontsize={size}:"
            f"fontcolor={color_value}:borderw={outline}:bordercolor={outline_value}:"
            f"line_spacing={line_spacing}:x={x_expr}:y={y_expr}"
        )
        if box:
            draw += f":box=1:boxcolor={box_value}:boxborderw={box_padding}"
        if enable is not None:
            draw += f":enable='{enable}'"
        args: list[str] = ["-i", str(video.resolve()), "-vf", f"{draw},format=yuv420p", "-map", "0:v:0"]
        if probe.get("has_audio"):
            args.extend(["-map", "0:a:0", "-c:a", "aac", "-b:a", "192k"])
        else:
            args.append("-an")
        args.extend(
            [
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
        )
        cp = run_ffmpeg(args, cwd=work_dir)
    if cp.returncode != 0 or not tmp.exists():
        raise SegError(
            "MEDIA_FAILED",
            "文字叠加失败",
            hint="确认字体可用、FFmpeg 支持 drawtext（运行 `ops doctor`）且输出扩展名受支持",
            details={"stderr": cp.stderr.strip()[-1000:]},
        )


def text_overlay(
    video_value: str | Path,
    out_value: str | Path,
    *,
    text: str | None = None,
    text_file: str | None = None,
    range_text: str | None = None,
    position: str = TEXT_OVERLAY_POSITION,
    margin: int = TEXT_OVERLAY_MARGIN,
    font: str | None = None,
    font_size: int | None = None,
    font_color: str = "white",
    outline: int = TEXT_OVERLAY_OUTLINE,
    outline_color: str = "black",
    opacity: float = TEXT_OVERLAY_OPACITY,
    box: bool = False,
    box_color: str = TEXT_OVERLAY_BOX_COLOR,
    box_opacity: float = TEXT_OVERLAY_BOX_OPACITY,
    box_padding: int = TEXT_OVERLAY_BOX_PADDING,
    line_spacing: int = TEXT_OVERLAY_LINE_SPACING,
    force: bool = False,
) -> dict[str, Any]:
    content, text_source, text_file_path = _load_text(text, text_file)
    _validate_style(position, margin, font_size, outline, opacity, box_opacity, box_padding, line_spacing)
    video = Path(video_value)
    probe = build_probe(video)
    if probe.get("media_type") != "video":
        raise SegError(
            "INPUT_INVALID",
            "仅视频文件可叠加文字",
            hint="传入视频文件",
            details={"source": abs_path(video), "media_type": probe.get("media_type")},
        )
    height = int(probe.get("display_height") or probe.get("height") or 0)
    if height <= 0:
        raise SegError("INPUT_INVALID", "源视频高度无效，无法叠加文字", details={"source": abs_path(video)})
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
    font_path = _resolve_font(font)
    size = (
        font_size
        if font_size is not None
        else max(TEXT_OVERLAY_FONT_SIZE_MIN, int(round(height * TEXT_OVERLAY_FONT_SIZE_RATIO)))
    )
    try:
        font_family = str(ImageFont.truetype(str(font_path), 20).getname()[0] or font_path.stem)
    except OSError:
        font_family = font_path.stem
    out = Path(out_value)
    ensure_output_absent(out, force)
    tmp = temp_output_path(out)
    warnings: list[str] = []
    try:
        _encode_overlay(
            video,
            probe,
            tmp,
            content,
            font_path,
            size,
            position=position,
            margin=margin,
            font_color=font_color,
            outline=outline,
            outline_color=outline_color,
            opacity=opacity,
            box=box,
            box_color=box_color,
            box_opacity=box_opacity,
            box_padding=box_padding,
            line_spacing=line_spacing,
            enable=enable,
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
    summary: dict[str, Any] = {
        "text": content if text_source == "inline" else None,
        "text_file": abs_path(text_file_path) if text_file_path is not None else None,
        "text_source": text_source,
        "range": range_pair,
        "position": position,
        "margin": margin,
        "font": font_family,
        "font_size": size,
        "font_color": font_color,
        "outline": outline,
        "outline_color": outline_color,
        "opacity": opacity,
        "box": box,
        "box_color": box_color,
        "box_opacity": box_opacity,
        "box_padding": box_padding,
        "line_spacing": line_spacing,
        "probe": probe_summary(out_probe),
    }
    return success_envelope(out=abs_path(out), summary=summary, warnings=warnings)


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("text-overlay", help="在视频上叠加标题/重点文字（限时段、9 位置、描边、底框）")
    parser.add_argument("source", help="源视频路径")
    parser.add_argument("--out", required=True, help="输出视频路径")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--text", help="文字内容（内联）")
    group.add_argument("--text-file", help="文字内容文件路径（UTF-8）")
    parser.add_argument("--range", dest="range_text", default=None, help="可选：仅在该时段显示 start:end（秒）")
    parser.add_argument(
        "--position", choices=list(_POSITIONS), default=TEXT_OVERLAY_POSITION, help="9 宫格位置（默认 center）"
    )
    parser.add_argument("--margin", type=int, default=TEXT_OVERLAY_MARGIN, help="距边缘像素（默认 24，居中位置忽略）")
    parser.add_argument("--font", default=None, help="字体族名或字体文件路径（默认系统 CJK 字体）")
    parser.add_argument("--font-size", type=int, default=None, help="字号（像素；默认按显示高度 6%% 自动）")
    parser.add_argument("--font-color", default="white", help="文字颜色：颜色名或 #RRGGBB")
    parser.add_argument("--outline", type=int, default=TEXT_OVERLAY_OUTLINE, help="描边宽度 0-10（默认 2）")
    parser.add_argument("--outline-color", default="black", help="描边颜色：颜色名或 #RRGGBB")
    parser.add_argument("--opacity", type=float, default=TEXT_OVERLAY_OPACITY, help="不透明度 0-1")
    parser.add_argument("--box", action="store_true", help="添加文字底框")
    parser.add_argument("--box-color", default=TEXT_OVERLAY_BOX_COLOR, help="底框颜色")
    parser.add_argument("--box-opacity", type=float, default=TEXT_OVERLAY_BOX_OPACITY, help="底框不透明度 0-1")
    parser.add_argument("--box-padding", type=int, default=TEXT_OVERLAY_BOX_PADDING, help="底框内边距（像素）")
    parser.add_argument("--line-spacing", type=int, default=TEXT_OVERLAY_LINE_SPACING, help="多行行距（像素）")
    parser.add_argument("--force", action="store_true", help="覆盖已有输出")
    parser.add_argument("--config", default=None, help="配置覆盖 JSON 路径")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    return text_overlay(
        args.source,
        args.out,
        text=args.text,
        text_file=args.text_file,
        range_text=args.range_text,
        position=args.position,
        margin=args.margin,
        font=args.font,
        font_size=args.font_size,
        font_color=args.font_color,
        outline=args.outline,
        outline_color=args.outline_color,
        opacity=args.opacity,
        box=args.box,
        box_color=args.box_color,
        box_opacity=args.box_opacity,
        box_padding=args.box_padding,
        line_spacing=args.line_spacing,
        force=args.force,
    )
