"""media.thumbnail：图片长边缩略（保留 alpha）或视频抽帧缩略图。"""

from __future__ import annotations

import argparse
import math
from pathlib import Path
from typing import Any

from PIL import Image

from ..contracts import (
    abs_path,
    check_input_file,
    cleanup_temp,
    ensure_output_absent,
    replace_temp,
    round_time,
    success_envelope,
    temp_output_path,
)
from ..defaults import THUMBNAIL_MAX_EDGE, THUMBNAIL_WIDTH
from ..errors import SegError
from .common import decode_image_or_die, extract_frame_image
from .probe import build_probe


def _output_format(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".png":
        return "PNG"
    if suffix in {".jpg", ".jpeg"}:
        return "JPEG"
    raise SegError(
        "USAGE_INVALID",
        f"不支持的缩略图输出格式：{path.suffix or '(无扩展名)'}",
        hint="输出使用 .jpg 或 .png",
        details={"path": abs_path(path)},
    )


def _save_image(img: Image.Image, out: Path, fmt: str, warnings: list[str], force: bool) -> tuple[int, int]:
    ensure_output_absent(out, force)
    tmp = temp_output_path(out)
    try:
        if fmt == "JPEG":
            if img.mode in {"RGBA", "LA"} or "transparency" in img.info:
                warnings.append("输出为 JPEG，alpha 通道已丢弃")
                rgba = img.convert("RGBA")
                background = Image.new("RGB", rgba.size, (255, 255, 255))
                background.paste(rgba, mask=rgba.split()[-1])
                to_save = background
            else:
                to_save = img.convert("RGB")
            to_save.save(tmp, format="JPEG", quality=92)
        else:
            to_save = img if img.mode in {"RGB", "RGBA"} else img.convert("RGBA" if "A" in img.mode else "RGB")
            to_save.save(tmp, format="PNG")
        replace_temp(tmp, out)
    except OSError as exc:
        cleanup_temp(tmp)
        raise SegError(
            "INTERNAL_ERROR",
            f"写入缩略图失败：{out.name}",
            hint="检查输出目录权限",
            details={"path": abs_path(out), "error": str(exc)},
        ) from exc
    with Image.open(out) as saved:
        return int(saved.width), int(saved.height)


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("thumbnail", help="生成图片或视频缩略图")
    parser.add_argument("source", help="图片、视频或已有帧图片路径")
    parser.add_argument("--out", required=True, help="输出 .jpg 或 .png 路径")
    parser.add_argument("--at", help="视频抽帧时间（秒）")
    parser.add_argument("--from-frame", help="复用已有帧图片")
    parser.add_argument("--width", type=int, default=THUMBNAIL_WIDTH, help="视频抽帧宽度")
    parser.add_argument("--max-edge", type=int, default=THUMBNAIL_MAX_EDGE, help="图片长边最大像素")
    parser.add_argument("--force", action="store_true", help="覆盖已有输出")
    parser.add_argument("--config", default=None, help="配置覆盖 JSON 路径")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    if args.at is not None and args.from_frame:
        raise SegError("USAGE_INVALID", "--at 与 --from-frame 不能同时使用")
    if args.width < 2:
        raise SegError("USAGE_INVALID", "--width 必须大于等于 2")
    if args.max_edge < 2:
        raise SegError("USAGE_INVALID", "--max-edge 必须大于等于 2")
    out = Path(args.out)
    fmt = _output_format(out)
    ensure_output_absent(out, args.force)
    warnings: list[str] = []
    media_type: str

    if args.from_frame:
        frame_path = check_input_file(args.from_frame)
        img = decode_image_or_die(frame_path)
        media_type = "image"
        img.thumbnail((args.max_edge, args.max_edge), Image.Resampling.LANCZOS)
    else:
        source = Path(args.source)
        probe = build_probe(source)
        if probe["media_type"] == "image":
            img = decode_image_or_die(source)
            media_type = "image"
            img.thumbnail((args.max_edge, args.max_edge), Image.Resampling.LANCZOS)
        elif probe["media_type"] == "video":
            duration = probe.get("duration")
            if duration is None or duration <= 0:
                raise SegError("INPUT_RANGE", "源视频时长不可用")
            at = 0.0 if args.at is None else float(args.at)
            if not math.isfinite(at) or at < 0 or at >= float(duration):
                raise SegError(
                    "INPUT_RANGE",
                    f"--at 超出视频时长：{args.at}",
                    hint=f"确保 0 <= t < {float(duration):.3f}",
                    details={"at": args.at, "duration": duration},
                )
            img = extract_frame_image(source, round_time(at), width=args.width)
            media_type = "video"
        else:
            raise SegError("INPUT_INVALID", "音频文件无法生成缩略图", hint="传入图片或视频")

    width, height = _save_image(img, out, fmt, warnings, args.force)
    return success_envelope(
        out=abs_path(out),
        summary={"media_type": media_type, "width": width, "height": height, "format": fmt.lower()},
        warnings=warnings,
    )
