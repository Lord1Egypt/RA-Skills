"""media.burn-subtitles：将 SRT/ASS 字幕硬编码烧录进视频（统一样式，libass 渲染）。"""

from __future__ import annotations

import argparse
import re
import shutil
import tempfile
from pathlib import Path
from typing import Any

from PIL import ImageFont

from ..contracts import (
    abs_path,
    cleanup_temp,
    ensure_output_absent,
    replace_temp,
    success_envelope,
    temp_output_path,
)
from ..defaults import BURN_FONT_SIZE_MIN, BURN_FONT_SIZE_RATIO, BURN_OUTLINE, BURN_POSITION
from ..errors import SegError
from ..ffmpeg import run_ffmpeg
from ..fonts import find_font_path
from .probe import build_probe, probe_summary
from .subtitle_parse import parse_subtitle_file

_NAMED_COLORS = {
    "white": "&H00FFFFFF",
    "black": "&H00000000",
    "yellow": "&H0000FFFF",
    "red": "&H000000FF",
    "green": "&H0000FF00",
    "blue": "&H00FF0000",
    "cyan": "&H00FFFF00",
    "magenta": "&H00FF00FF",
    "gray": "&H00808080",
    "grey": "&H00808080",
}
_HEX_COLOR_RE = re.compile(r"^#([0-9a-fA-F]{6})$")
_POSITIONS = ("bottom", "top")


def _ass_color(value: str) -> str:
    lowered = value.strip().lower()
    if lowered in _NAMED_COLORS:
        return _NAMED_COLORS[lowered]
    match = _HEX_COLOR_RE.match(value.strip())
    if match is None:
        raise SegError(
            "USAGE_INVALID",
            f"不支持的字幕颜色：{value}",
            hint="使用颜色名（white/black/yellow/red/green/blue/cyan/magenta/gray）或 #RRGGBB",
            details={"value": value},
        )
    rgb = match.group(1).upper()
    return f"&H00{rgb[4:6]}{rgb[2:4]}{rgb[0:2]}"


def _ass_time(seconds: float) -> str:
    total_cs = int(round(float(seconds) * 100))
    hours, remainder = divmod(total_cs, 360000)
    minutes, remainder = divmod(remainder, 6000)
    secs, cs = divmod(remainder, 100)
    return f"{hours}:{minutes:02d}:{secs:02d}.{cs:02d}"


def _escape_ass_text(text: str) -> str:
    cleaned = text.replace("\r\n", "\n").replace("\r", "\n").strip()
    return cleaned.replace("\n", "\\N")


def _resolve_font(explicit: str | None) -> tuple[str, str | None]:
    if explicit:
        return explicit, None
    path = find_font_path()
    if path is not None:
        try:
            family = ImageFont.truetype(str(path), 20).getname()
            if family and family[0]:
                return str(family[0]), None
        except OSError:
            pass
    return "Arial", "未找到系统字体，字幕使用 Arial（中文可能无法显示，建议用 --font 指定字体族名）"


def _build_ass(
    sentences: list[dict[str, Any]],
    *,
    width: int,
    height: int,
    font: str,
    font_size: int,
    color: str,
    outline: float,
    position: str,
) -> str:
    alignment = 2 if position == "bottom" else 8
    margin_v = max(6, int(round(height * 0.04)))
    margin_h = max(6, int(round(width * 0.03)))
    lines = [
        "[Script Info]",
        "ScriptType: v4.00+",
        f"PlayResX: {width}",
        f"PlayResY: {height}",
        "WrapStyle: 0",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
        "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
        "MarginR, MarginV, Encoding",
        f"Style: Default,{font},{font_size},{color},&H000000FF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,"
        f"{outline:g},1,{alignment},{margin_h},{margin_h},{margin_v},1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    for sentence in sentences:
        start_cs = int(round(float(sentence["start"]) * 100))
        end_cs = int(round(float(sentence["end"]) * 100))
        if end_cs <= start_cs:
            end_cs = start_cs + 1
        start_text = _ass_time(float(sentence["start"]))
        end_text = _ass_time(end_cs / 100.0)
        lines.append(f"Dialogue: 0,{start_text},{end_text},Default,,0,0,0,,{_escape_ass_text(str(sentence['text']))}")
    return "\n".join(lines) + "\n"


def _validate_burn_args(
    subtitle_path: Path,
    *,
    font: str | None,
    font_size: int | None,
    font_color: str,
    outline: float,
    position: str,
    style: str,
) -> None:
    if style not in ("unified", "native"):
        raise SegError("USAGE_INVALID", f"不支持的字幕样式模式：{style}", hint="可选：unified、native")
    if position not in _POSITIONS:
        raise SegError("USAGE_INVALID", f"不支持的字幕位置：{position}", hint=f"可选：{', '.join(_POSITIONS)}")
    if outline < 0 or outline > 10:
        raise SegError("USAGE_INVALID", "--outline 必须在 0 到 10 之间")
    if font_size is not None and font_size < 1:
        raise SegError("USAGE_INVALID", "--font-size 必须大于 0")
    if style != "native":
        return
    if subtitle_path.suffix.lower() != ".ass":
        raise SegError(
            "USAGE_INVALID",
            "--style native 仅支持 .ass 字幕文件",
            hint="保留原生样式需传入 .ass；SRT 请使用默认 --style unified",
            details={"subtitles": abs_path(subtitle_path)},
        )
    custom = (
        font is not None
        or font_size is not None
        or font_color != "white"
        or outline != BURN_OUTLINE
        or position != BURN_POSITION
    )
    if custom:
        raise SegError(
            "USAGE_INVALID",
            "--style native 下不能同时指定自定义样式参数",
            hint="样式以 ASS 文件为准，移除 --font/--font-size/--font-color/--outline/--position",
            details={"style": style},
        )


def burn_subtitles(
    video_value: str | Path,
    subtitle_value: str | Path,
    out_value: str | Path,
    *,
    font: str | None = None,
    font_size: int | None = None,
    font_color: str = "white",
    outline: float = BURN_OUTLINE,
    position: str = BURN_POSITION,
    style: str = "unified",
    force: bool = False,
) -> dict[str, Any]:
    subtitle_path = Path(subtitle_value)
    _validate_burn_args(
        subtitle_path,
        font=font,
        font_size=font_size,
        font_color=font_color,
        outline=outline,
        position=position,
        style=style,
    )
    video = Path(video_value)
    probe = build_probe(video)
    if probe.get("media_type") != "video":
        raise SegError(
            "INPUT_INVALID",
            "仅视频文件可烧录字幕",
            hint="传入视频文件",
            details={"source": abs_path(video), "media_type": probe.get("media_type")},
        )
    transcript, parse_warnings = parse_subtitle_file(subtitle_value)
    sentences = transcript["sentences"]
    width = int(probe.get("display_width") or probe.get("width") or 0)
    height = int(probe.get("display_height") or probe.get("height") or 0)
    if width <= 0 or height <= 0:
        raise SegError("INPUT_INVALID", "源视频宽高无效，无法烧录字幕", details={"source": abs_path(video)})
    resolved_font: str | None
    font_warning: str | None = None
    size: int | None
    color: str
    if style == "native":
        resolved_font, size, color = None, None, ""
        warnings = list(parse_warnings)
        ass_text = None
    else:
        resolved_font, font_warning = _resolve_font(font)
        warnings = list(parse_warnings)
        if font_warning:
            warnings.append(font_warning)
        size = (
            font_size if font_size is not None else max(BURN_FONT_SIZE_MIN, int(round(height * BURN_FONT_SIZE_RATIO)))
        )
        color = _ass_color(font_color)
        ass_text = _build_ass(
            sentences,
            width=width,
            height=height,
            font=resolved_font,
            font_size=size,
            color=color,
            outline=outline,
            position=position,
        )
    out = Path(out_value)
    ensure_output_absent(out, force)
    tmp = temp_output_path(out)
    try:
        with tempfile.TemporaryDirectory(prefix="video-atoms-burn-") as work_dir:
            subs_copy = Path(work_dir) / "subs.ass"
            if style == "native":
                shutil.copyfile(subtitle_path, subs_copy)
            else:
                assert ass_text is not None
                subs_copy.write_text(ass_text, encoding="utf-8")
            args: list[str] = [
                "-i",
                str(video.resolve()),
                "-vf",
                "ass=subs.ass",
                "-c:v",
                "libx264",
                "-crf",
                "20",
                "-preset",
                "medium",
                "-pix_fmt",
                "yuv420p",
            ]
            if probe.get("has_audio"):
                args.extend(["-c:a", "aac", "-b:a", "192k"])
            else:
                args.append("-an")
            args.extend(["-sn", "-dn", "-y", str(tmp.resolve())])
            cp = run_ffmpeg(args, cwd=work_dir)
        if cp.returncode != 0 or not tmp.exists():
            raise SegError(
                "MEDIA_FAILED",
                "字幕烧录失败",
                hint="确认字幕时间码可解析、FFmpeg 带 libass（运行 `ops doctor`）且输出扩展名受支持",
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
    return success_envelope(
        out=abs_path(out),
        summary={
            "subtitles": abs_path(subtitle_value),
            "sentence_count": len(sentences),
            "style": style,
            "font": resolved_font,
            "font_size": size,
            "font_color": font_color if style == "unified" else None,
            "outline": outline if style == "unified" else None,
            "position": position if style == "unified" else None,
            "probe": probe_summary(out_probe),
        },
        warnings=warnings,
    )


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("burn-subtitles", help="把 SRT/ASS 字幕硬编码烧录进视频")
    parser.add_argument("source", help="视频文件路径")
    parser.add_argument("--subtitles", required=True, help="字幕文件路径（.srt 或 .ass）")
    parser.add_argument("--out", required=True, help="输出视频路径")
    parser.add_argument("--font", default=None, help="字幕字体族名（默认自动取系统中文字体）")
    parser.add_argument("--font-size", type=int, default=None, help="字幕字号（像素；默认按视频高度 4.5%% 自动）")
    parser.add_argument("--font-color", default="white", help="字幕颜色：颜色名或 #RRGGBB")
    parser.add_argument("--outline", type=float, default=BURN_OUTLINE, help="描边宽度（0-10）")
    parser.add_argument("--position", choices=list(_POSITIONS), default=BURN_POSITION, help="字幕位置")
    parser.add_argument(
        "--style",
        choices=["unified", "native"],
        default="unified",
        help="unified 统一重写样式（默认）；native 仅限 .ass，保留原 ASS 样式",
    )
    parser.add_argument("--force", action="store_true", help="覆盖已有输出")
    parser.add_argument("--config", default=None, help="配置覆盖 JSON 路径")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    return burn_subtitles(
        args.source,
        args.subtitles,
        args.out,
        font=args.font,
        font_size=args.font_size,
        font_color=args.font_color,
        outline=args.outline,
        position=args.position,
        style=args.style,
        force=args.force,
    )
