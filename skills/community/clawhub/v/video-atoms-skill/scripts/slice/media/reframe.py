"""media.reframe：画幅重构（比例/尺寸、crop/pad/blur、focus、去黑边、旋转、翻转）。"""

from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import Any

from ..contracts import abs_path, cleanup_temp, ensure_output_absent, replace_temp, success_envelope, temp_output_path
from ..defaults import REFRAME_BACKGROUND, REFRAME_BLUR_POWER, REFRAME_BLUR_RADIUS, REFRAME_CROPDETECT, REFRAME_FIT
from ..errors import SegError
from ..ffmpeg import run_ffmpeg
from .probe import build_probe, probe_summary

_FIT_MODES = ("crop", "pad", "blur")
_ROTATES = (90, 180, 270)
_FLIPS = ("h", "v", "hv")
_ASPECT_RE = re.compile(r"^(\d+):(\d+)$")
_SIZE_RE = re.compile(r"^(\d+)x(\d+)$")
_HEX_RE = re.compile(r"^#([0-9a-fA-F]{6})$")
_CROPDETECT_RE = re.compile(r"crop=(\d+):(\d+):(\d+):(\d+)")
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


def _parse_aspect(value: str) -> tuple[int, int]:
    match = _ASPECT_RE.match(value.strip())
    if match is None:
        raise SegError("USAGE_INVALID", f"画幅比例格式无效：{value}", hint="使用 W:H 正整数格式，例如 9:16 或 1:1")
    aw, ah = int(match.group(1)), int(match.group(2))
    if aw <= 0 or ah <= 0:
        raise SegError("USAGE_INVALID", f"画幅比例必须为正整数：{value}", details={"value": value})
    return aw, ah


def _parse_size(value: str) -> tuple[int, int]:
    match = _SIZE_RE.match(value.strip().lower())
    if match is None:
        raise SegError("USAGE_INVALID", f"目标尺寸格式无效：{value}", hint="使用 WxH 格式，例如 1080x1920")
    width, height = int(match.group(1)), int(match.group(2))
    if width < 2 or height < 2 or width % 2 != 0 or height % 2 != 0:
        raise SegError(
            "USAGE_INVALID", f"--size 宽高须为 >=2 的偶数：{value}", details={"width": width, "height": height}
        )
    return width, height


def _parse_focus(value: str) -> tuple[float, float]:
    parts = value.split(",")
    if len(parts) != 2:
        raise SegError("USAGE_INVALID", f"--focus 格式无效：{value}", hint="使用 x,y（各 0 到 1），例如 0.5,0.3")
    try:
        fx, fy = float(parts[0]), float(parts[1])
    except ValueError as exc:
        raise SegError("USAGE_INVALID", f"--focus 格式无效：{value}", details={"value": value}) from exc
    if not (0.0 <= fx <= 1.0 and 0.0 <= fy <= 1.0):
        raise SegError("USAGE_INVALID", f"--focus 必须在 [0,1] 内：{value}", details={"value": value})
    return fx, fy


def _parse_color(value: str) -> str:
    stripped = value.strip()
    lowered = stripped.lower()
    if lowered in _NAMED_COLORS:
        return str(_NAMED_COLORS[lowered])
    match = _HEX_RE.match(stripped)
    if match is None:
        raise SegError(
            "USAGE_INVALID",
            f"不支持的颜色：{value}",
            hint="使用颜色名（white/black/yellow/red/green/blue/cyan/magenta/gray）或 #RRGGBB",
            details={"value": value},
        )
    return f"0x{match.group(1).upper()}"


def _even(value: float) -> int:
    return max(2, int(round(value / 2.0)) * 2)


def _target_from_aspect(width: int, height: int, aspect: tuple[int, int]) -> tuple[int, int]:
    aw, ah = aspect
    long_edge = max(width, height)
    if aw >= ah:
        return long_edge, _even(long_edge * ah / aw)
    return _even(long_edge * aw / ah), long_edge


def _detect_auto_crop(source: Path, src_w: int, src_h: int) -> tuple[dict[str, int] | None, list[str]]:
    cp = run_ffmpeg(
        ["-i", str(source.resolve()), "-vf", f"cropdetect={REFRAME_CROPDETECT}", "-an", "-f", "null", "-"],
        loglevel="info",
    )
    if cp.returncode != 0:
        raise SegError(
            "MEDIA_FAILED",
            "自动去黑边失败（cropdetect）",
            hint="确认 FFmpeg 支持 cropdetect 滤镜且源视频可解码（运行 `ops doctor`）",
            details={"stderr": cp.stderr.strip()[-1000:]},
        )
    matches = _CROPDETECT_RE.findall(cp.stderr)
    if not matches:
        return None, ["cropdetect 未检测到有效裁剪框，视为未裁剪"]
    last_w, last_h, last_x, last_y = (int(value) for value in matches[-1])
    last_w -= last_w % 2
    last_h -= last_h % 2
    if last_w <= 0 or last_h <= 0 or (last_w >= src_w and last_h >= src_h):
        return None, ["cropdetect 检测框与整帧一致，视为无黑边未裁剪"]
    x = max(0, min(last_x, src_w - last_w))
    y = max(0, min(last_y, src_h - last_h))
    return {"width": last_w, "height": last_h, "x": x, "y": y}, []


def _validate_options(
    aspect: str | None,
    size: str | None,
    fit: str,
    focus: str,
    background: str,
    rotate: int | None,
    flip: str | None,
    auto_crop: bool,
) -> tuple[tuple[int, int] | None, tuple[int, int] | None, tuple[float, float], str]:
    if aspect is None and size is None and rotate is None and flip is None and not auto_crop:
        raise SegError(
            "USAGE_INVALID",
            "至少需要 --aspect/--size/--rotate/--flip/--auto-crop 之一",
            hint="例如 --aspect 9:16 或 --size 1080x1920 或 --rotate 90",
        )
    if aspect is not None and size is not None:
        raise SegError("USAGE_INVALID", "--aspect 与 --size 互斥，只能指定其一")
    if fit not in _FIT_MODES:
        raise SegError("USAGE_INVALID", f"不支持的 --fit：{fit}", hint=f"可选：{', '.join(_FIT_MODES)}")
    if rotate is not None and rotate not in _ROTATES:
        raise SegError("USAGE_INVALID", f"不支持的 --rotate：{rotate}", hint="可选：90、180、270（顺时针）")
    if flip is not None and flip not in _FLIPS:
        raise SegError("USAGE_INVALID", f"不支持的 --flip：{flip}", hint=f"可选：{', '.join(_FLIPS)}")
    aspect_value = _parse_aspect(aspect) if aspect is not None else None
    size_value = _parse_size(size) if size is not None else None
    fx, fy = _parse_focus(focus)
    bg_color = _parse_color(background)
    return aspect_value, size_value, (fx, fy), bg_color


def _build_media_args(
    source: Path,
    pre_steps: list[str],
    cur_w: int,
    cur_h: int,
    target: tuple[int, int] | None,
    fit: str,
    fx: float,
    fy: float,
    bg_color: str,
) -> tuple[list[str], int, int]:
    src = str(source.resolve())
    if target is None:
        vf = ",".join([*pre_steps, "setsar=1", "format=yuv420p"])
        return ["-i", src, "-vf", vf, "-map", "0:v:0"], cur_w, cur_h
    out_w, out_h = target
    if fit == "crop":
        k = max(out_w / cur_w, out_h / cur_h)
        sw = max(out_w, _even(cur_w * k))
        sh = max(out_h, _even(cur_h * k))
        x = max(0, min(sw - out_w, int(round((sw - out_w) * fx))))
        y = max(0, min(sh - out_h, int(round((sh - out_h) * fy))))
        vf = ",".join([*pre_steps, f"scale={sw}:{sh}", f"crop={out_w}:{out_h}:{x}:{y}", "setsar=1", "format=yuv420p"])
        return ["-i", src, "-vf", vf, "-map", "0:v:0"], out_w, out_h
    if fit == "pad":
        k = min(out_w / cur_w, out_h / cur_h)
        sw = min(out_w, _even(cur_w * k))
        sh = min(out_h, _even(cur_h * k))
        vf = ",".join(
            [
                *pre_steps,
                f"scale={sw}:{sh}",
                f"pad={out_w}:{out_h}:(ow-iw)/2:(oh-ih)/2:color={bg_color}",
                "setsar=1",
                "format=yuv420p",
            ]
        )
        return ["-i", src, "-vf", vf, "-map", "0:v:0"], out_w, out_h
    pre_chain = ",".join(pre_steps) if pre_steps else "null"
    filter_complex = (
        f"[0:v:0]{pre_chain},split=2[bgs][fgs];"
        f"[bgs]scale={out_w}:{out_h}:force_original_aspect_ratio=increase,"
        f"crop={out_w}:{out_h},boxblur={REFRAME_BLUR_RADIUS}:{REFRAME_BLUR_POWER}[bgv];"
        f"[fgs]scale={out_w}:{out_h}:force_original_aspect_ratio=decrease[fgv];"
        f"[bgv][fgv]overlay=(W-w)/2:(H-h)/2,setsar=1,format=yuv420p[outv]"
    )
    return ["-i", src, "-filter_complex", filter_complex, "-map", "[outv]"], out_w, out_h


def _apply_rotation(
    pre_steps: list[str], cur_w: int, cur_h: int, rotate: int | None, flip: str | None
) -> tuple[int, int]:
    if rotate == 90:
        pre_steps.append("transpose=1")
        cur_w, cur_h = cur_h, cur_w
    elif rotate == 270:
        pre_steps.append("transpose=2")
        cur_w, cur_h = cur_h, cur_w
    elif rotate == 180:
        pre_steps.extend(["hflip", "vflip"])
    if flip in ("h", "hv"):
        pre_steps.append("hflip")
    if flip in ("v", "hv"):
        pre_steps.append("vflip")
    return cur_w, cur_h


def reframe_video(
    source_value: str | Path,
    out_value: str | Path,
    *,
    aspect: str | None = None,
    size: str | None = None,
    fit: str = REFRAME_FIT,
    focus: str = "0.5,0.5",
    background: str = REFRAME_BACKGROUND,
    rotate: int | None = None,
    flip: str | None = None,
    auto_crop: bool = False,
    force: bool = False,
) -> dict[str, Any]:
    aspect_value, size_value, (fx, fy), bg_color = _validate_options(
        aspect, size, fit, focus, background, rotate, flip, auto_crop
    )
    source = Path(source_value)
    probe = build_probe(source)
    if probe.get("media_type") != "video":
        raise SegError(
            "INPUT_INVALID",
            "仅视频文件可做画幅重构",
            hint="传入视频文件",
            details={"source": abs_path(source), "media_type": probe.get("media_type")},
        )
    src_w = int(probe.get("display_width") or probe.get("width") or 0)
    src_h = int(probe.get("display_height") or probe.get("height") or 0)
    if src_w <= 0 or src_h <= 0:
        raise SegError("INPUT_INVALID", "源视频宽高无效，无法做画幅重构", details={"source": abs_path(source)})
    out = Path(out_value)
    ensure_output_absent(out, force)
    warnings: list[str] = []
    pre_steps: list[str] = []
    auto_result: dict[str, Any] = {"applied": False, "box": None}
    cur_w, cur_h = src_w, src_h
    if auto_crop:
        box, crop_warnings = _detect_auto_crop(source, src_w, src_h)
        warnings.extend(crop_warnings)
        if box is not None:
            pre_steps.append(f"crop={box['width']}:{box['height']}:{box['x']}:{box['y']}")
            auto_result = {"applied": True, "box": box}
            cur_w, cur_h = box["width"], box["height"]
    cur_w, cur_h = _apply_rotation(pre_steps, cur_w, cur_h, rotate, flip)
    target: tuple[int, int] | None = None
    if aspect_value is not None:
        target = _target_from_aspect(cur_w, cur_h, aspect_value)
    elif size_value is not None:
        target = size_value
    args, out_w, out_h = _build_media_args(source, pre_steps, cur_w, cur_h, target, fit, fx, fy, bg_color)
    tmp = temp_output_path(out)
    try:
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
        cp = run_ffmpeg(args)
        if cp.returncode != 0 or not tmp.exists():
            raise SegError(
                "MEDIA_FAILED",
                "画幅重构失败",
                hint="确认源视频可解码、FFmpeg 滤镜可用（运行 `ops doctor`）且输出扩展名受支持",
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
    summary: dict[str, Any] = {
        "source_size": {"width": src_w, "height": src_h},
        "target_size": {"width": out_w, "height": out_h},
        "fit": fit,
        "focus": [fx, fy],
        "background": background,
        "rotate": rotate,
        "flip": flip,
        "auto_crop": auto_result,
        "probe": probe_summary(out_probe),
    }
    return success_envelope(out=abs_path(out), summary=summary, warnings=warnings)


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("reframe", help="画幅重构：改比例/尺寸、裁剪/填充/模糊背景、去黑边、旋转、翻转")
    parser.add_argument("source", help="源视频路径")
    parser.add_argument("--out", required=True, help="输出视频路径")
    parser.add_argument("--aspect", default=None, help="目标比例 W:H（如 9:16、1:1），与 --size 互斥")
    parser.add_argument("--size", default=None, help="目标尺寸 WxH（须偶数，如 1080x1920），与 --aspect 互斥")
    parser.add_argument("--fit", choices=list(_FIT_MODES), default=REFRAME_FIT, help="内容适配方式（默认 crop）")
    parser.add_argument("--focus", default="0.5,0.5", help="crop 焦点 x,y（各 0-1，默认 0.5,0.5）")
    parser.add_argument("--background", default=REFRAME_BACKGROUND, help="pad 背景色：颜色名或 #RRGGBB")
    parser.add_argument("--rotate", type=int, choices=list(_ROTATES), default=None, help="顺时针旋转角度")
    parser.add_argument("--flip", choices=list(_FLIPS), default=None, help="翻转方向：h/v/hv")
    parser.add_argument("--auto-crop", action="store_true", help="先用 cropdetect 去黑边")
    parser.add_argument("--force", action="store_true", help="覆盖已有输出")
    parser.add_argument("--config", default=None, help="配置覆盖 JSON 路径")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    return reframe_video(
        args.source,
        args.out,
        aspect=args.aspect,
        size=args.size,
        fit=args.fit,
        focus=args.focus,
        background=args.background,
        rotate=args.rotate,
        flip=args.flip,
        auto_crop=args.auto_crop,
        force=args.force,
    )
