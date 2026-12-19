"""media.speed：变速（setpts + atempo 链，可选保留或丢弃音轨）。"""

from __future__ import annotations

import argparse
import math
from pathlib import Path
from typing import Any

from ..contracts import (
    abs_path,
    cleanup_temp,
    ensure_output_absent,
    replace_temp,
    round_time,
    success_envelope,
    temp_output_path,
)
from ..defaults import SPEED_AUDIO, SPEED_FACTOR_MAX, SPEED_FACTOR_MIN
from ..errors import SegError
from ..ffmpeg import run_ffmpeg
from .probe import build_probe, probe_summary


def _atempo_stages(factor: float) -> list[float]:
    stages: list[float] = []
    remaining = factor
    while remaining > 2.0 + 1e-9:
        stages.append(2.0)
        remaining /= 2.0
    while remaining < 0.5 - 1e-9:
        stages.append(0.5)
        remaining /= 0.5
    stages.append(remaining)
    return stages


def change_speed(
    source_value: str | Path,
    out_value: str | Path,
    *,
    factor: float,
    audio: str = SPEED_AUDIO,
    force: bool = False,
) -> dict[str, Any]:
    if not math.isfinite(factor) or factor < SPEED_FACTOR_MIN or factor > SPEED_FACTOR_MAX:
        raise SegError(
            "USAGE_INVALID",
            f"--factor 必须在 {SPEED_FACTOR_MIN} 到 {SPEED_FACTOR_MAX} 之间：{factor}",
            details={"factor": factor},
        )
    if audio not in ("keep", "drop"):
        raise SegError("USAGE_INVALID", f"不支持的 --audio：{audio}", hint="可选：keep、drop")
    source = Path(source_value)
    probe = build_probe(source)
    if probe.get("media_type") != "video":
        raise SegError(
            "INPUT_INVALID",
            "仅视频文件可变速",
            hint="传入视频文件",
            details={"source": abs_path(source), "media_type": probe.get("media_type")},
        )
    src_duration = probe.get("duration")
    if src_duration is None or float(src_duration) <= 0:
        raise SegError("INPUT_INVALID", "源视频时长不可用，无法变速", details={"source": abs_path(source)})
    out = Path(out_value)
    ensure_output_absent(out, force)
    warnings: list[str] = []
    args: list[str] = ["-i", str(source.resolve()), "-map", "0:v:0", "-vf", f"setpts=PTS/{factor:g}"]
    if audio == "keep" and probe.get("has_audio"):
        stages = _atempo_stages(factor)
        args.extend(
            [
                "-map",
                "0:a:0",
                "-af",
                ",".join(f"atempo={stage:g}" for stage in stages),
                "-c:a",
                "aac",
                "-b:a",
                "192k",
            ]
        )
    else:
        if audio == "keep":
            warnings.append("源视频无音轨，输出无音轨")
        args.append("-an")
    tmp = temp_output_path(out)
    try:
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
                "变速处理失败",
                hint="确认源视频可解码、FFmpeg 支持 setpts/atempo（运行 `ops doctor`）且输出扩展名受支持",
                details={"stderr": cp.stderr.strip()[-1000:]},
            )
        out_probe = build_probe(tmp)
        expected = float(src_duration) / factor
        out_duration = out_probe.get("duration")
        if isinstance(out_duration, (int, float)) and abs(float(out_duration) - expected) > 0.3:
            warnings.append(f"输出时长 {float(out_duration):.3f}s 与期望时长 {expected:.3f}s 偏差超过 0.3s，请抽查")
        replace_temp(tmp, out)
    finally:
        cleanup_temp(tmp)
    summary: dict[str, Any] = {
        "factor": factor,
        "audio": audio,
        "source_duration": round_time(float(src_duration)),
        "expected_duration": round_time(expected),
        "probe": probe_summary(out_probe),
    }
    return success_envelope(out=abs_path(out), summary=summary, warnings=warnings)


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("speed", help="视频变速（0.25–4 倍，音轨同步变速或丢弃）")
    parser.add_argument("source", help="源视频路径")
    parser.add_argument("--out", required=True, help="输出视频路径")
    parser.add_argument("--factor", required=True, type=float, help="倍速（0.25–4；>1 加速，<1 慢放）")
    parser.add_argument("--audio", choices=["keep", "drop"], default=SPEED_AUDIO, help="音轨处理（默认 keep）")
    parser.add_argument("--force", action="store_true", help="覆盖已有输出")
    parser.add_argument("--config", default=None, help="配置覆盖 JSON 路径")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    return change_speed(args.source, args.out, factor=args.factor, audio=args.audio, force=args.force)
