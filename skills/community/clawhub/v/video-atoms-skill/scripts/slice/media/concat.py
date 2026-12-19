"""media.concat：按顺序拼接多个视频（同参流拷贝或归一化重编码）。"""

from __future__ import annotations

import argparse
import tempfile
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
    write_json,
)
from ..defaults import CONCAT_MODE
from ..errors import SegError
from ..ffmpeg import run_ffmpeg
from .probe import build_probe, probe_summary

_MODES = ("auto", "stream_copy", "reencode")


def _as_int(value: Any) -> int:
    return int(value) if isinstance(value, (int, float)) else 0


def _even(value: int) -> int:
    return max(2, int(value) - int(value) % 2)


def _input_entry(path: Path, probe: dict[str, Any]) -> dict[str, Any]:
    audio_streams = (probe.get("audio") or {}).get("streams") or []
    first_audio = audio_streams[0] if audio_streams else {}
    return {
        "source": abs_path(path),
        "duration": probe.get("duration"),
        "width": probe.get("display_width"),
        "height": probe.get("display_height"),
        "fps": probe.get("fps"),
        "video_codec": (probe.get("video") or {}).get("codec"),
        "has_audio": bool(probe.get("has_audio")),
        "audio_codec": first_audio.get("codec"),
        "audio_sample_rate": first_audio.get("sample_rate"),
        "audio_channels": first_audio.get("channels"),
    }


def _copy_incompatibilities(entries: list[dict[str, Any]]) -> list[str]:
    """流拷贝拼接前置条件：编码/显示尺寸/帧率/音轨参数一致且均非 VFR。"""
    problems: list[str] = []
    base = entries[0]
    for entry in entries[1:]:
        name = Path(entry["source"]).name
        if entry["video_codec"] != base["video_codec"]:
            problems.append(f"{name}: 视频编码 {entry['video_codec']} 与首输入 {base['video_codec']} 不一致")
        if (entry["width"], entry["height"]) != (base["width"], base["height"]):
            problems.append(
                f"{name}: 显示尺寸 {entry['width']}x{entry['height']} 与首输入 {base['width']}x{base['height']} 不一致"
            )
        if entry["fps"] is not None and base["fps"] is not None and base["fps"] > 0:
            if abs(float(entry["fps"]) - float(base["fps"])) / float(base["fps"]) > 0.001:
                problems.append(f"{name}: 帧率 {entry['fps']} 与首输入 {base['fps']} 不一致")
        if entry["has_audio"] != base["has_audio"]:
            problems.append(f"{name}: 音轨有无与首输入不一致")
        elif entry["has_audio"]:
            for key, label in (
                ("audio_codec", "音频编码"),
                ("audio_sample_rate", "采样率"),
                ("audio_channels", "声道数"),
            ):
                if entry[key] != base[key]:
                    problems.append(f"{name}: {label} {entry[key]} 与首输入 {base[key]} 不一致")
    return problems


def _copy_args(inputs: list[Path], tmp: Path, work_dir: Path) -> list[str]:
    lines: list[str] = []
    for src in inputs:
        escaped = str(src.resolve()).replace("'", "'\\''")
        lines.append(f"file '{escaped}'")
    list_file = work_dir / "concat_list.txt"
    list_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return ["-f", "concat", "-safe", "0", "-i", str(list_file), "-c", "copy", "-sn", "-dn", "-y", str(tmp)]


def _reencode_args(
    inputs: list[Path],
    entries: list[dict[str, Any]],
    tmp: Path,
    warnings: list[str],
) -> list[str]:
    base = entries[0]
    width = _even(_as_int(base["width"]))
    height = _even(_as_int(base["height"]))
    fps_value = float(base["fps"]) if base["fps"] else 30.0
    fps_text = f"{fps_value:.3f}".rstrip("0").rstrip(".")
    parts: list[str] = []
    labels: list[str] = []
    for index, entry in enumerate(entries):
        dur_text = f"{float(entry['duration']):.3f}"
        parts.append(
            f"[{index}:v:0]scale={width}:{height}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps_text},"
            f"trim=duration={dur_text},setpts=PTS-STARTPTS,format=yuv420p[v{index}]"
        )
        if entry["has_audio"]:
            parts.append(
                f"[{index}:a:0]aformat=sample_rates=48000:channel_layouts=stereo,"
                f"apad,atrim=duration={dur_text},asetpts=PTS-STARTPTS[a{index}]"
            )
        else:
            parts.append(f"anullsrc=r=48000:cl=stereo,atrim=duration={dur_text},asetpts=PTS-STARTPTS[a{index}]")
            warnings.append(f"输入 {Path(entry['source']).name} 无音轨，已用静音补齐")
        labels.append(f"[v{index}][a{index}]")
    parts.append(f"{''.join(labels)}concat=n={len(entries)}:v=1:a=1[outv][outa]")
    args: list[str] = []
    for src in inputs:
        args.extend(["-i", str(src)])
    args.extend(
        [
            "-filter_complex",
            ";".join(parts),
            "-map",
            "[outv]",
            "-map",
            "[outa]",
            "-c:v",
            "libx264",
            "-crf",
            "23",
            "-preset",
            "medium",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            "-sn",
            "-dn",
            "-y",
            str(tmp),
        ]
    )
    return args


def _load_entries(inputs: list[Path]) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for src in inputs:
        probe = build_probe(src)
        if probe.get("media_type") != "video":
            raise SegError(
                "INPUT_INVALID",
                f"仅视频文件可拼接：{src.name}",
                hint="传入视频文件；图片或音频请先转成视频",
                details={"source": abs_path(src), "media_type": probe.get("media_type")},
            )
        entries.append(_input_entry(src, probe))
    if any(entry["duration"] is None for entry in entries):
        missing = [Path(entry["source"]).name for entry in entries if entry["duration"] is None]
        raise SegError(
            "INPUT_INVALID",
            "部分输入缺少时长信息，无法校验拼接结果",
            hint="确认输入视频完整可探测，或先转码后再拼接",
            details={"missing_duration": missing},
        )
    return entries


def _resolve_mode(mode: str, mismatches: list[str], warnings: list[str]) -> str:
    if mode == "stream_copy":
        if mismatches:
            raise SegError(
                "INPUT_INVALID",
                "输入参数不一致，无法流拷贝拼接",
                hint="改用 --mode reencode（或默认 --mode auto）做归一化重编码拼接",
                details={"mismatches": mismatches},
            )
        return "stream_copy"
    if mode == "reencode":
        return "reencode"
    if mismatches:
        warnings.append("输入参数不一致，auto 已切换为 reencode：" + "；".join(mismatches))
        return "reencode"
    return "stream_copy"


def _run_concat(
    inputs: list[Path],
    entries: list[dict[str, Any]],
    effective_mode: str,
    tmp: Path,
    warnings: list[str],
) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="video-atoms-concat-") as work_dir:
        if effective_mode == "stream_copy":
            args = _copy_args(inputs, tmp, Path(work_dir))
        else:
            args = _reencode_args(inputs, entries, tmp, warnings)
        cp = run_ffmpeg(args)
    if cp.returncode != 0 or not tmp.exists():
        raise SegError(
            "MEDIA_FAILED",
            "视频拼接失败",
            hint="检查输入视频可解码、编码参数与输出扩展名是否兼容；不一致时用 --mode reencode",
            details={"stderr": cp.stderr.strip()[-1000:]},
        )
    return build_probe(tmp)


def concat_videos(
    input_values: list[str | Path],
    out_value: str | Path,
    *,
    mode: str = CONCAT_MODE,
    manifest: str | Path | None = None,
    force: bool = False,
) -> dict[str, Any]:
    if mode not in _MODES:
        raise SegError("USAGE_INVALID", f"不支持的拼接模式：{mode}", hint=f"可选：{', '.join(_MODES)}")
    if len(input_values) < 2:
        raise SegError("USAGE_INVALID", "至少需要 2 个输入视频才能拼接", hint="按播放顺序传入多个视频路径")
    inputs = [Path(value) for value in input_values]
    entries = _load_entries(inputs)
    warnings: list[str] = []
    effective_mode = _resolve_mode(mode, _copy_incompatibilities(entries), warnings)
    out = Path(out_value)
    manifest_path = Path(manifest) if manifest is not None else None
    ensure_output_absent(out, force)
    if manifest_path is not None:
        ensure_output_absent(manifest_path, force)
    total_duration = round_time(sum(float(entry["duration"]) for entry in entries))
    tmp = temp_output_path(out)
    try:
        out_probe = _run_concat(inputs, entries, effective_mode, tmp, warnings)
        output_duration = out_probe.get("duration")
        drift = (
            round_time(float(output_duration) - total_duration) if isinstance(output_duration, (int, float)) else None
        )
        if drift is not None and abs(drift) > max(0.3, 0.02 * total_duration):
            warnings.append(f"输出时长与输入时长之和相差 {drift:.3f}s，请抽查拼接结果")
        replace_temp(tmp, out)
    finally:
        cleanup_temp(tmp)
    summary: dict[str, Any] = {
        "mode": effective_mode,
        "requested_mode": mode,
        "input_count": len(inputs),
        "total_duration": total_duration,
        "output_duration": output_duration,
        "drift": drift,
        "probe": probe_summary(out_probe),
    }
    if manifest_path is not None:
        write_json(
            manifest_path,
            {
                "kind": "concat_manifest",
                "version": 1,
                "output": abs_path(out),
                "requested_mode": mode,
                "mode": effective_mode,
                "inputs": entries,
                "total_duration": total_duration,
                "output_duration": output_duration,
                "drift": drift,
                "warnings": list(warnings),
            },
            force=force,
        )
        summary["manifest"] = abs_path(manifest_path)
    return success_envelope(out=abs_path(out), summary=summary, warnings=warnings)


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("concat", help="按顺序拼接多个视频（流拷贝/重编码）")
    parser.add_argument("inputs", nargs="+", help="按顺序拼接的视频文件路径（至少 2 个）")
    parser.add_argument("--out", required=True, help="输出视频路径")
    parser.add_argument("--mode", choices=list(_MODES), default=CONCAT_MODE, help="拼接模式（默认 auto）")
    parser.add_argument("--manifest", default=None, help="可选 concat_manifest.json 输出路径")
    parser.add_argument("--force", action="store_true", help="覆盖已有输出")
    parser.add_argument("--config", default=None, help="配置覆盖 JSON 路径")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    return concat_videos(
        list(args.inputs),
        args.out,
        mode=args.mode,
        manifest=args.manifest,
        force=args.force,
    )
