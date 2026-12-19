"""media.subtitle-extract：提取内嵌字幕流为 SRT 或 ASS。"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from ..contracts import (
    abs_path,
    cleanup_temp,
    ensure_output_absent,
    replace_temp,
    success_envelope,
    temp_output_path,
)
from ..errors import SegError
from ..ffmpeg import run_ffmpeg
from .probe import build_probe


def _output_kind(path: Path) -> tuple[str, str, str]:
    suffix = path.suffix.lower()
    if suffix == ".srt":
        return "srt", "subrip", "srt"
    if suffix == ".ass":
        return "ass", "ass", "ass"
    raise SegError(
        "USAGE_INVALID",
        f"不支持的字幕输出格式：{path.suffix or '(无扩展名)'}",
        hint="输出使用 .srt 或 .ass",
        details={"path": abs_path(path)},
    )


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("subtitle-extract", help="提取内嵌字幕流")
    parser.add_argument("source", help="视频文件路径")
    parser.add_argument("--out", required=True, help="输出 .srt 或 .ass 路径")
    parser.add_argument("--stream", type=int, default=None, help="内嵌字幕流索引（ffprobe stream index）")
    parser.add_argument("--language", default=None, help="按语言标签筛选字幕流")
    parser.add_argument("--force", action="store_true", help="覆盖已有输出")
    parser.add_argument("--config", default=None, help="配置覆盖 JSON 路径")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    source = Path(args.source)
    probe = build_probe(source)
    streams = list(probe.get("subtitles", {}).get("streams", []))
    if not streams:
        sidecar = probe.get("subtitles", {}).get("sidecar")
        hint = "源文件无内嵌字幕流；可检查同名侧车字幕 .srt/.ass，或使用外部 ASR 后调用 media.subtitle-parse"
        if sidecar:
            hint = f"源文件无内嵌字幕流；发现侧车字幕：{sidecar}，可直接用 media.subtitle-parse 解析"
        raise SegError(
            "INPUT_INVALID",
            "源文件没有内嵌字幕流",
            hint=hint,
            details={"source": abs_path(source), "sidecar": sidecar},
        )
    candidates = streams
    if args.stream is not None:
        candidates = [s for s in candidates if s.get("index") == args.stream]
        if not candidates:
            raise SegError(
                "INPUT_INVALID",
                f"找不到指定字幕流索引：{args.stream}",
                hint="用 media.probe 查看 subtitles.streams 中的 index",
                details={"stream": args.stream, "available": [s.get("index") for s in streams]},
            )
    if args.language is not None:
        candidates = [s for s in candidates if (s.get("language") or "").lower() == args.language.lower()]
        if not candidates:
            raise SegError(
                "INPUT_INVALID",
                f"找不到指定语言的字幕流：{args.language}",
                hint="用 media.probe 查看 subtitles.streams 中的 language",
                details={"language": args.language, "available": [s.get("language") for s in streams]},
            )
    selected = candidates[0]
    warnings: list[str] = []
    if len(candidates) > 1:
        warnings.append(f"存在 {len(candidates)} 条匹配字幕流，已选择索引 {selected.get('index')}")
    out = Path(args.out)
    fmt, encoder, muxer = _output_kind(out)
    ensure_output_absent(out, args.force)
    tmp = temp_output_path(out)
    try:
        cp = run_ffmpeg(
            [
                "-i",
                str(source),
                "-map",
                f"0:{selected['index']}",
                "-c:s",
                encoder,
                "-f",
                muxer,
                "-y",
                str(tmp),
            ]
        )
        if cp.returncode != 0 or not tmp.exists() or tmp.stat().st_size == 0:
            raise SegError(
                "INPUT_INVALID",
                "字幕流提取失败",
                hint="确认字幕流可转换为目标格式",
                details={"stderr": cp.stderr.strip()[-1000:], "stream": selected.get("index")},
            )
        replace_temp(tmp, out)
    finally:
        cleanup_temp(tmp)
    return success_envelope(
        out=abs_path(out),
        summary={
            "format": fmt,
            "stream_index": selected.get("index"),
            "codec": selected.get("codec"),
            "language": selected.get("language"),
        },
        warnings=warnings,
    )
