"""ops.doctor：检查运行环境依赖并给出可执行安装提示。"""

from __future__ import annotations

import argparse
import importlib
import sys
from pathlib import Path
from typing import Any

from .. import __version__
from ..contracts import success_envelope
from ..errors import SegError
from ..ffmpeg import (
    ffmpeg_exe,
    ffmpeg_version_text,
    ffprobe_exe,
    ffprobe_version_text,
    list_encoders,
    list_filters,
)
from ..fonts import find_font_path

REQUIRED_FILTERS = (
    "select",
    "scale",
    "silencedetect",
    "ebur128",
    "astats",
    "blackdetect",
    "freezedetect",
    "ass",
    "overlay",
    "drawtext",
    "concat",
    "amix",
    "apad",
    "anullsrc",
    "volume",
    "fps",
    "pad",
    "atempo",
    "crop",
    "boxblur",
    "cropdetect",
    "transpose",
    "hflip",
    "vflip",
    "setpts",
    "loudnorm",
    "volumedetect",
    "fade",
    "afade",
    "palettegen",
    "paletteuse",
)


def _check(name: str, required: bool, ok: bool, detail: str, hint: str = "") -> dict[str, Any]:
    return {"name": name, "required": required, "ok": ok, "detail": detail, "hint": hint}


def collect_checks() -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []
    py_ok = sys.version_info >= (3, 11)
    checks.append(
        _check(
            "python",
            True,
            py_ok,
            f"Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
            "" if py_ok else "安装 Python 3.11 或更高版本",
        )
    )

    ffmpeg_ok = False
    try:
        ffmpeg_path = ffmpeg_exe()
        version = ffmpeg_version_text()
        ffmpeg_ok = bool(version)
        checks.append(
            _check(
                "ffmpeg",
                True,
                ffmpeg_ok,
                version or ffmpeg_path,
                "" if ffmpeg_ok else "重新安装 FFmpeg 并加入 PATH，或设置 FFMPEG_PATH",
            )
        )
    except SegError as exc:
        checks.append(_check("ffmpeg", True, False, exc.message, exc.hint))

    try:
        probe_path = ffprobe_exe()
        probe_version = ffprobe_version_text()
        probe_ok = bool(probe_version)
        checks.append(
            _check(
                "ffprobe",
                True,
                probe_ok,
                probe_version or probe_path,
                "" if probe_ok else "重新安装 ffprobe 并加入 PATH，或设置 FFPROBE_PATH",
            )
        )
    except SegError as exc:
        checks.append(_check("ffprobe", True, False, exc.message, exc.hint))

    if ffmpeg_ok:
        try:
            filters = list_filters()
            missing = [name for name in REQUIRED_FILTERS if name not in filters]
            ok = not missing
            detail = "全部必需滤镜可用" if ok else f"缺少滤镜：{', '.join(missing)}"
            filters_hint = (
                "安装带完整 libavfilter（含 ass/drawtext）的 FFmpeg 构建；"
                "macOS Homebrew 默认 ffmpeg 为精简版，请改用 `brew install ffmpeg-full` "
                "并把 `$(brew --prefix ffmpeg-full)/bin` 加入 PATH"
                if sys.platform == "darwin"
                else "安装带完整 libavfilter 的 FFmpeg 构建（含 libass 与 libfreetype/drawtext 支持）"
            )
            checks.append(_check("ffmpeg_filters", True, ok, detail, "" if ok else filters_hint))
        except SegError as exc:
            checks.append(_check("ffmpeg_filters", True, False, exc.message, exc.hint))
        try:
            encoders = list_encoders()
            ok = "libx264" in encoders
            checks.append(
                _check(
                    "encoder_libx264",
                    True,
                    ok,
                    "libx264 可用" if ok else "缺少 libx264 编码器",
                    "" if ok else "安装带 libx264 的 FFmpeg 构建（例如 GPL 完整版）",
                )
            )
        except SegError as exc:
            checks.append(_check("encoder_libx264", True, False, exc.message, exc.hint))
    else:
        checks.append(_check("ffmpeg_filters", True, False, "ffmpeg 不可用，跳过滤镜检查", "先安装 FFmpeg"))
        checks.append(_check("encoder_libx264", True, False, "ffmpeg 不可用，跳过编码器检查", "先安装 FFmpeg"))

    requirements = Path(__file__).resolve().parents[3] / "scripts" / "requirements.txt"
    pip_hint = f'执行：python -m pip install -r "{requirements}"'
    for package, module_name in (("numpy", "numpy"), ("opencv-python-headless", "cv2"), ("Pillow", "PIL")):
        try:
            module = importlib.import_module(module_name)
            version = getattr(module, "__version__", "已安装")
            checks.append(_check(f"python_package:{package}", True, True, f"{package} {version}", ""))
        except Exception as exc:  # noqa: BLE001
            checks.append(_check(f"python_package:{package}", True, False, str(exc), pip_hint))

    font_path = find_font_path()
    checks.append(
        _check(
            "cjk_font",
            False,
            font_path is not None,
            str(font_path) if font_path else "未找到中文字体（可选，联系表会退回默认字体）",
            "" if font_path else "可选：安装中文字体以显示联系表 CJK 标签",
        )
    )
    return checks


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("doctor", help="检查运行环境与依赖")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    del args
    checks = collect_checks()
    failed_required = [check for check in checks if check["required"] and not check["ok"]]
    optional_warnings = [check["detail"] for check in checks if not check["required"] and not check["ok"]]
    if failed_required:
        hints: list[str] = []
        for check in failed_required:
            if check["hint"] and check["hint"] not in hints:
                hints.append(check["hint"])
        raise SegError(
            "DEPENDENCY_MISSING",
            "必需依赖检查未通过：" + ", ".join(str(check["name"]) for check in failed_required),
            hint="；".join(hints) if hints else "修复缺失依赖后重试 `ops doctor`",
            details={
                "skill_version": __version__,
                "checks": checks,
                "failed": [check["name"] for check in failed_required],
            },
        )
    return success_envelope(
        summary={
            "skill_version": __version__,
            "required_passed": sum(1 for check in checks if check["required"] and check["ok"]),
            "optional_warnings": len(optional_warnings),
        },
        warnings=optional_warnings,
        data={"skill_version": __version__, "checks": checks},
    )
