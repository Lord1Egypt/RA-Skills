"""media.extract-range：stream_copy 关键帧覆盖或 reencode 帧精确裁切。"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from ..config import config_value, load_config
from ..contracts import (
    abs_path,
    cleanup_temp,
    ensure_output_absent,
    parse_range,
    replace_temp,
    round_time,
    success_envelope,
    temp_output_path,
    write_json,
)
from ..defaults import EXTRACT_MODE, MAX_FRAME_DRIFT
from ..errors import SegError
from ..ffmpeg import find_keyframes, run_ffmpeg
from .probe import build_probe


def _nearest_keyframe_before(keyframes: list[float], start: float) -> float:
    candidates = [value for value in keyframes if value <= start + 1e-4]
    return max(candidates) if candidates else 0.0


def _nearest_keyframe_after(keyframes: list[float], end: float, duration: float) -> float:
    candidates = [value for value in keyframes if value >= end - 1e-4]
    return min(candidates) if candidates else duration


def _stream_copy_args(
    source: Path, tmp: Path, coverage_start: float, coverage_end: float, has_audio: bool
) -> list[str]:
    args = [
        "-ss",
        f"{coverage_start:.6f}",
        "-i",
        str(source),
        "-t",
        f"{coverage_end - coverage_start:.6f}",
        "-map",
        "0:v:0",
    ]
    if has_audio:
        args.extend(["-map", "0:a:0"])
    args.extend(["-c", "copy", "-sn", "-dn", "-y", str(tmp)])
    return args


def _reencode_cfr_args(
    source: Path, tmp: Path, start: float, end: float, fps: float, has_audio: bool
) -> tuple[list[str], int, int]:
    start_frame = int(round(start * fps))
    end_frame = int(round(end * fps))
    if end_frame <= start_frame:
        raise SegError("INPUT_RANGE", "裁切区间不足一帧", details={"start_frame": start_frame, "end_frame": end_frame})
    args = [
        "-i",
        str(source),
        "-map",
        "0:v:0",
        "-vf",
        f"trim=start_frame={start_frame}:end_frame={end_frame},setpts=PTS-STARTPTS",
    ]
    if has_audio:
        args.extend(
            [
                "-map",
                "0:a:0",
                "-af",
                f"atrim=start={start:.6f}:end={end:.6f},asetpts=PTS-STARTPTS",
                "-c:a",
                "aac",
                "-b:a",
                "128k",
            ]
        )
    else:
        args.append("-an")
    args.extend(["-sn", "-dn", "-c:v", "libx264", "-crf", "23", "-preset", "medium", "-pix_fmt", "yuv420p"])
    args.extend(["-y", str(tmp)])
    return args, start_frame, end_frame


def _reencode_vfr_args(source: Path, tmp: Path, start: float, end: float, has_audio: bool) -> list[str]:
    args = ["-ss", f"{start:.6f}", "-i", str(source), "-t", f"{end - start:.6f}", "-map", "0:v:0"]
    if has_audio:
        args.extend(["-map", "0:a:0", "-c:a", "aac", "-b:a", "128k"])
    else:
        args.append("-an")
    args.extend(
        [
            "-sn",
            "-dn",
            "-c:v",
            "libx264",
            "-crf",
            "23",
            "-preset",
            "medium",
            "-pix_fmt",
            "yuv420p",
            "-y",
            str(tmp),
        ]
    )
    return args


def _run_cut(
    source: Path,
    tmp: Path,
    plan: dict[str, Any],
    *,
    start: float,
    end: float,
    has_audio: bool,
) -> tuple[int | None, int | None]:
    mode = plan["mode"]
    fps = plan["fps"]
    if mode == "stream_copy":
        args = _stream_copy_args(source, tmp, float(plan["coverage_start"]), float(plan["coverage_end"]), has_audio)
        start_frame, end_frame = None, None
    elif not plan["vfr"] and fps is not None:
        args, start_frame, end_frame = _reencode_cfr_args(source, tmp, start, end, float(fps), has_audio)
    else:
        args = _reencode_vfr_args(source, tmp, start, end, has_audio)
        start_frame, end_frame = None, None
    cp = run_ffmpeg(args)
    if cp.returncode != 0 or not tmp.exists():
        raise SegError(
            "CUT_FAILED",
            "裁切失败",
            hint="检查区间、容器封装或源编码是否支持流拷贝；必要时改用 --mode reencode",
            details={"stderr": cp.stderr.strip()[-1000:]},
        )
    return start_frame, end_frame


def _probe_output(tmp: Path) -> dict[str, Any]:
    try:
        out_probe = build_probe(tmp)
    except SegError as exc:
        raise SegError(
            "CUT_FAILED",
            "裁切输出无法通过探测校验",
            hint="确认源文件可解码并检查 FFmpeg 日志",
            details={"cause": exc.message, "details": exc.details},
        ) from exc
    if out_probe.get("media_type") != "video" or not out_probe.get("duration"):
        raise SegError("CUT_FAILED", "裁切输出时长无效或缺少视频流", hint="尝试改用 --mode reencode")
    return out_probe


def _parse_source_and_range(args: argparse.Namespace) -> tuple[Path, float, float, float]:
    source = Path(args.source)
    probe = build_probe(source)
    if probe["media_type"] != "video":
        raise SegError("INPUT_INVALID", "media.extract-range 仅支持视频文件")
    duration = probe.get("duration")
    if duration is None or duration <= 0:
        raise SegError("INPUT_RANGE", "源视频时长不可用")
    duration_f = float(duration)
    start, end = parse_range(args.range)
    if end > duration_f + 0.001:
        raise SegError(
            "INPUT_RANGE",
            f"请求区间超出视频时长：{args.range}",
            hint=f"确保 0 <= start < end <= {duration_f:.3f}",
            details={"start": start, "end": end, "duration": duration_f},
        )
    end = min(end, duration_f)
    if end <= start:
        raise SegError("INPUT_RANGE", "请求区间为空", details={"start": start, "end": end})
    return source, start, end, duration_f


def _plan_cut(
    source: Path, probe: dict[str, Any], mode: str, start: float, end: float, duration_f: float
) -> dict[str, Any]:
    fps_raw = probe.get("fps")
    fps = float(fps_raw) if isinstance(fps_raw, (int | float)) and float(fps_raw) > 0 else None
    vfr = bool(probe.get("vfr"))
    plan: dict[str, Any] = {
        "mode": mode,
        "fps": fps,
        "vfr": vfr,
        "has_audio": bool(probe.get("has_audio")),
        "requested_start_frame": None,
        "requested_end_frame": None,
        "keyframe_before": None,
        "coverage_start": start,
        "coverage_end": end,
        "warnings": [],
    }
    if mode == "stream_copy":
        keyframes = find_keyframes(source)
        kf_before = round_time(_nearest_keyframe_before(keyframes, start))
        kf_after = _nearest_keyframe_after(keyframes, end, duration_f)
        plan["keyframe_before"] = kf_before
        plan["coverage_start"] = kf_before
        plan["coverage_end"] = kf_after
    if not vfr and fps is not None:
        plan["requested_start_frame"] = int(round(start * fps))
        plan["requested_end_frame"] = int(round(end * fps))
    elif mode != "stream_copy":
        plan["warnings"].append("VFR 素材按时间口径裁切与校验，不提供帧号")
    return plan


def _finalize_actual(
    plan: dict[str, Any],
    out_probe: dict[str, Any],
    start_frame: int | None,
    end_frame: int | None,
    *,
    start: float,
    end: float,
    duration_f: float,
    max_frame_drift: int,
) -> dict[str, Any]:
    mode = plan["mode"]
    fps = plan["fps"]
    vfr = plan["vfr"]
    out_duration = float(out_probe["duration"])
    actual: dict[str, Any] = {
        "start": 0.0,
        "end": 0.0,
        "start_frame": None,
        "end_frame": None,
        "drift_frames": None,
    }
    if mode == "stream_copy":
        kf_before = float(plan["keyframe_before"])
        actual_end = round_time(min(duration_f, kf_before + out_duration))
        if actual_end < end - 0.001:
            actual_end = round_time(float(plan["coverage_end"]))
        actual["start"] = round_time(kf_before)
        actual["end"] = actual_end
        if fps is not None and not vfr:
            actual["start_frame"] = int(round(kf_before * fps))
            actual["end_frame"] = int(round(actual_end * fps))
            requested = plan["requested_start_frame"]
            if requested is not None:
                actual["drift_frames"] = actual["start_frame"] - requested
        return actual
    if not vfr and fps is not None and start_frame is not None and end_frame is not None:
        actual["start_frame"] = start_frame
        actual["end_frame"] = end_frame
        requested = plan["requested_start_frame"]
        actual["drift_frames"] = (start_frame - requested) if requested is not None else None
        actual["start"] = round_time(start_frame / fps)
        actual["end"] = round_time(end_frame / fps)
        drift = actual["drift_frames"]
        if drift is not None and abs(int(drift)) > max_frame_drift:
            plan["warnings"].append(f"起始帧漂移 {drift} 超过容差 {max_frame_drift}")
        return actual
    actual["start"] = round_time(start)
    actual["end"] = round_time(min(duration_f, start + out_duration))
    return actual


def cut_one(
    source: Path,
    start: float,
    end: float,
    out: Path,
    *,
    mode: str,
    manifest_path: Path | None,
    force: bool,
    max_frame_drift: int,
    probe: dict[str, Any],
    duration_f: float,
) -> tuple[dict[str, Any], dict[str, Any], list[str]]:
    """按 media.extract-range 同口径裁切单个区间，返回 (entry, out_probe, warnings)。"""
    ensure_output_absent(out, force)
    if manifest_path is not None:
        ensure_output_absent(manifest_path, force)
    plan = _plan_cut(source, probe, mode, start, end, duration_f)
    tmp = temp_output_path(out)
    try:
        start_frame, end_frame = _run_cut(
            source,
            tmp,
            plan,
            start=start,
            end=end,
            has_audio=bool(plan["has_audio"]),
        )
        out_probe = _probe_output(tmp)
        actual = _finalize_actual(
            plan,
            out_probe,
            start_frame,
            end_frame,
            start=start,
            end=end,
            duration_f=duration_f,
            max_frame_drift=max_frame_drift,
        )
        warnings = list(plan["warnings"])
        replace_temp(tmp, out)
    finally:
        cleanup_temp(tmp)
    entry: dict[str, Any] = {
        "source": abs_path(source),
        "output": abs_path(out),
        "requested_range": [round_time(start), round_time(end)],
        "actual_range": [actual["start"], actual["end"]],
        "requested_start_frame": plan["requested_start_frame"],
        "requested_end_frame": plan["requested_end_frame"],
        "actual_start_frame": actual["start_frame"],
        "actual_end_frame": actual["end_frame"],
        "mode": mode,
        "keyframe_before": plan["keyframe_before"],
        "drift_frames": actual["drift_frames"],
        "warnings": warnings,
    }
    if manifest_path is not None:
        write_json(
            manifest_path,
            {"kind": "cut_manifest", "version": 1, "entries": [entry]},
            force=force,
        )
    return entry, out_probe, warnings


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("extract-range", help="按时间范围裁切视频")
    parser.add_argument("source", help="源视频路径")
    parser.add_argument("--range", required=True, help="请求区间 start:end（秒）")
    parser.add_argument("--out", required=True, help="输出 mp4/mkv 路径")
    parser.add_argument("--mode", choices=["stream_copy", "reencode"], default=EXTRACT_MODE, help="裁切模式")
    parser.add_argument("--manifest", help="可选 cut_manifest.json 输出路径")
    parser.add_argument("--force", action="store_true", help="覆盖已有输出")
    parser.add_argument("--config", default=None, help="配置覆盖 JSON 路径")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    config = getattr(args, "config_data", None)
    if config is None:
        config = load_config(args.config)
    max_frame_drift = int(config_value(config, "cut.max_frame_drift", MAX_FRAME_DRIFT))
    if max_frame_drift < 0:
        raise SegError("CONFIG_INVALID", "cut.max_frame_drift 不能为负数")
    source, start, end, duration_f = _parse_source_and_range(args)
    out = Path(args.out)
    manifest_path: Path | None = Path(args.manifest) if args.manifest else None
    probe = build_probe(source)
    entry, out_probe, warnings = cut_one(
        source,
        start,
        end,
        out,
        mode=args.mode,
        manifest_path=manifest_path,
        force=args.force,
        max_frame_drift=max_frame_drift,
        probe=probe,
        duration_f=duration_f,
    )
    summary = {
        "mode": args.mode,
        "requested_range": entry["requested_range"],
        "actual_range": entry["actual_range"],
        "requested_start_frame": entry["requested_start_frame"],
        "requested_end_frame": entry["requested_end_frame"],
        "actual_start_frame": entry["actual_start_frame"],
        "actual_end_frame": entry["actual_end_frame"],
        "keyframe_before": entry["keyframe_before"],
        "drift_frames": entry["drift_frames"],
        "width": out_probe.get("display_width") or out_probe.get("width"),
        "height": out_probe.get("display_height") or out_probe.get("height"),
        "orientation": out_probe.get("orientation"),
        "manifest": abs_path(manifest_path) if manifest_path is not None else None,
    }
    return success_envelope(out=abs_path(out), summary=summary, warnings=warnings)
