"""cut.verify：校验裁切产物与 cut_manifest.json（或显式单条裁切参数）。"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from ..config import config_value
from ..contracts import abs_path, ensure_output_absent, load_json, parse_range, round_time, success_envelope, write_json
from ..defaults import MAX_FRAME_DRIFT
from ..errors import SegError
from ..ffmpeg import find_keyframes, parse_fraction, probe_raw

_RANGE_TOL = 0.001
_VALID_MODES = {"stream_copy", "reencode"}
_IMAGE_CODECS = {"png", "mjpeg", "jpeg", "webp", "bmp", "tiff", "gif", "pnm", "qoi"}
_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff", ".gif"}


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _pair(value: Any) -> tuple[float, float] | None:
    if not isinstance(value, (list, tuple)) or len(value) != 2 or not all(_is_number(v) for v in value):
        return None
    return float(value[0]), float(value[1])


def _probe_media(path: Path) -> dict[str, Any]:
    raw = probe_raw(path)
    fmt_raw = raw.get("format")
    fmt: dict[str, Any] = fmt_raw if isinstance(fmt_raw, dict) else {}
    streams_raw = raw.get("streams")
    streams: list[Any] = streams_raw if isinstance(streams_raw, list) else []
    duration_raw = fmt.get("duration")
    try:
        duration = float(duration_raw) if duration_raw is not None else 0.0
    except (TypeError, ValueError):
        duration = 0.0
    video_stream: dict[str, Any] | None = None
    for stream in streams:
        if not isinstance(stream, dict) or stream.get("codec_type") != "video":
            continue
        disposition_raw = stream.get("disposition")
        disposition: dict[str, Any] = disposition_raw if isinstance(disposition_raw, dict) else {}
        if disposition.get("attached_pic") == 1:
            continue
        video_stream = stream
        break
    is_image = False
    fps: float | None = None
    vfr = False
    video_duration: float | None = None
    if video_stream is not None:
        codec = str(video_stream.get("codec_name") or "").lower()
        is_image = path.suffix.lower() in _IMAGE_EXTS or codec in _IMAGE_CODECS
        avg_fps = parse_fraction(video_stream.get("avg_frame_rate"))
        r_fps = parse_fraction(video_stream.get("r_frame_rate"))
        fps = avg_fps or r_fps
        if avg_fps is not None and r_fps is not None and r_fps > 0:
            vfr = abs(avg_fps - r_fps) / r_fps > 0.005
        raw_video_duration = video_stream.get("duration")
        try:
            parsed_duration = float(raw_video_duration) if raw_video_duration is not None else 0.0
        except (TypeError, ValueError):
            parsed_duration = 0.0
        if parsed_duration > 0:
            video_duration = parsed_duration
    return {
        "duration": duration,
        "video_duration": video_duration,
        "fps": fps,
        "vfr": vfr,
        "has_video": video_stream is not None and not is_image,
    }


def _file_problem(path: Path, label: str) -> str | None:
    if not path.exists() or not path.is_file():
        return f"{label} 不存在：{path}"
    try:
        if path.stat().st_size <= 0:
            return f"{label} 是空文件：{path}"
    except OSError as exc:
        return f"{label} 无法访问：{exc}"
    return None


def _display_path(raw: Any) -> str | None:
    if not isinstance(raw, str) or not raw:
        return None
    return abs_path(Path(raw))


def _entry_shell(
    source: Any,
    output: Any,
    requested_range: Any,
    mode: Any,
    actual_range: Any,
    drift_frames: Any,
) -> dict[str, Any]:
    return {
        "source": _display_path(source),
        "output": _display_path(output),
        "pass": False,
        "reasons": [],
        "requested_range": [round_time(float(requested_range[0])), round_time(float(requested_range[1]))]
        if _pair(requested_range) is not None
        else None,
        "actual_range": [round_time(float(actual_range[0])), round_time(float(actual_range[1]))]
        if _pair(actual_range) is not None
        else None,
        "mode": mode if isinstance(mode, str) else None,
        "drift_frames": drift_frames if isinstance(drift_frames, int) and not isinstance(drift_frames, bool) else None,
    }


def _validate_basics(
    entry: dict[str, Any],
    result: dict[str, Any],
) -> tuple[Path | None, Path | None, tuple[float, float] | None, str | None]:
    reasons: list[str] = result["reasons"]
    source_raw = entry.get("source")
    output_raw = entry.get("output")
    mode = entry.get("mode")
    req = _pair(entry.get("requested_range"))
    if req is None or req[0] < -_RANGE_TOL or req[1] <= req[0] + _RANGE_TOL:
        reasons.append("requested_range 缺失或非法（需 0 <= start < end）")
        req = None
    if mode not in _VALID_MODES:
        reasons.append(f"mode 非法：{mode}")
        mode = None
    source_path = Path(source_raw) if isinstance(source_raw, str) and source_raw else None
    output_path = Path(output_raw) if isinstance(output_raw, str) and output_raw else None
    if source_path is None:
        reasons.append("缺少 source")
    else:
        problem = _file_problem(source_path, "source")
        if problem:
            reasons.append(problem)
    if output_path is None:
        reasons.append("缺少 output")
    else:
        problem = _file_problem(output_path, "output")
        if problem:
            reasons.append(problem)
    return source_path, output_path, req, mode


def _check_actual_consistency(
    entry_actual: tuple[float, float] | None,
    measured_start: float,
    measured_end: float,
    reasons: list[str],
) -> tuple[float, float]:
    if entry_actual is None:
        return measured_start, measured_end
    if (
        abs(entry_actual[0] - measured_start) > _RANGE_TOL + 1e-9
        or abs(entry_actual[1] - measured_end) > _RANGE_TOL + 1e-9
    ):
        reasons.append(
            f"实测输出范围 [{round_time(measured_start)}, {round_time(measured_end)}] "
            f"与清单 actual_range [{round_time(entry_actual[0])}, {round_time(entry_actual[1])}] 不一致（容差 0.001s）"
        )
    return measured_start, measured_end


def _verify_stream_copy(
    entry: dict[str, Any],
    result: dict[str, Any],
    req: tuple[float, float],
    source_duration: float,
    output_duration: float,
    fps: float | None,
    vfr: bool,
) -> None:
    reasons: list[str] = result["reasons"]
    keyframe_raw = entry.get("keyframe_before")
    keyframe_before = (
        float(keyframe_raw) if isinstance(keyframe_raw, (int, float)) and not isinstance(keyframe_raw, bool) else None
    )
    if keyframe_before is None:
        reasons.append("stream_copy 缺少 keyframe_before")
    entry_actual = _pair(entry.get("actual_range"))
    anchor = keyframe_before
    if anchor is None:
        anchor = entry_actual[0] if entry_actual is not None else req[0]
    measured_start = max(0.0, anchor)
    measured_end = min(source_duration, measured_start + output_duration)
    start, end = _check_actual_consistency(entry_actual, measured_start, measured_end, reasons)
    if keyframe_before is not None:
        actual_start = entry_actual[0] if entry_actual is not None else measured_start
        if abs(actual_start - keyframe_before) > _RANGE_TOL + 1e-9:
            reasons.append(
                f"actual_start={round_time(actual_start)} 与 keyframe_before={round_time(keyframe_before)} 不一致"
            )
    if start > req[0] + _RANGE_TOL:
        reasons.append(f"stream_copy actual_start={round_time(start)} 晚于 requested_start={round_time(req[0])}")
    if end < req[1] - _RANGE_TOL:
        reasons.append(f"stream_copy actual_end={round_time(end)} 早于 requested_end={round_time(req[1])}")
    if end > source_duration + _RANGE_TOL:
        reasons.append(f"actual_end={round_time(end)} 超出源时长 {round_time(source_duration)}")
    result["actual_range"] = [round_time(start), round_time(end)]
    if fps is not None and not vfr:
        result["drift_frames"] = int(round(start * fps)) - int(round(req[0] * fps))


def _verify_reencode_cfr(
    req: tuple[float, float],
    start: float,
    end: float,
    fps: float,
    max_drift: int,
    result: dict[str, Any],
) -> None:
    reasons: list[str] = result["reasons"]
    req_start_frame = int(round(req[0] * fps))
    req_end_frame = int(round(req[1] * fps))
    actual_start_frame = int(round(start * fps))
    actual_end_frame = int(round(end * fps))
    drift_start = actual_start_frame - req_start_frame
    drift_end = actual_end_frame - req_end_frame
    result["drift_frames"] = drift_start
    if abs(drift_start) > max_drift:
        reasons.append(
            f"reencode 起始帧漂移 {drift_start} 超过容差 {max_drift} 帧"
            f"（requested={req_start_frame}, actual={actual_start_frame}）"
        )
    if abs(drift_end) > max_drift:
        reasons.append(
            f"reencode 结束帧漂移 {drift_end} 超过容差 {max_drift} 帧"
            f"（requested={req_end_frame}, actual={actual_end_frame}）"
        )


def _verify_reencode(
    entry: dict[str, Any],
    result: dict[str, Any],
    req: tuple[float, float],
    source_duration: float,
    output_duration: float,
    video_duration: float,
    fps: float | None,
    vfr: bool,
    max_drift: int,
) -> None:
    reasons: list[str] = result["reasons"]
    entry_actual = _pair(entry.get("actual_range"))
    frame_duration = video_duration if not vfr and fps is not None else output_duration
    if entry_actual is not None:
        measured_start = entry_actual[0]
        measured_end = measured_start + frame_duration
    elif not vfr and fps is not None:
        start_frame = int(round(req[0] * fps))
        frame_count = int(round(frame_duration * fps))
        measured_start = start_frame / fps
        measured_end = (start_frame + frame_count) / fps
    else:
        measured_start = req[0]
        measured_end = measured_start + output_duration
    start, end = _check_actual_consistency(entry_actual, measured_start, measured_end, reasons)
    if end > source_duration + _RANGE_TOL:
        reasons.append(f"actual_end={round_time(end)} 超出源时长 {round_time(source_duration)}")
    result["actual_range"] = [round_time(start), round_time(end)]
    if vfr:
        if fps is None:
            raise SegError(
                "INPUT_INVALID",
                "VFR 源素材缺少 fps，无法换算帧漂移时间容差",
                hint="确认源视频可探测且 avg_frame_rate 合法",
            )
        tolerance = max_drift / fps
        if abs(start - req[0]) > tolerance + 1e-9:
            reasons.append(f"reencode VFR 起始漂移 {abs(start - req[0]):.3f}s 超过容差 {tolerance:.3f}s")
        if abs(end - req[1]) > tolerance + 1e-9:
            reasons.append(f"reencode VFR 结束漂移 {abs(end - req[1]):.3f}s 超过容差 {tolerance:.3f}s")
        return
    if fps is None:
        reasons.append("源视频缺少 fps，无法换算帧漂移")
        return
    _verify_reencode_cfr(req, start, end, fps, max_drift, result)


def verify_entry(entry: Any, max_drift: int) -> dict[str, Any]:
    if not isinstance(entry, dict):
        return {
            "source": None,
            "output": None,
            "pass": False,
            "reasons": ["清单条目不是对象"],
            "requested_range": None,
            "actual_range": None,
            "mode": None,
            "drift_frames": None,
        }
    result = _entry_shell(
        entry.get("source"),
        entry.get("output"),
        entry.get("requested_range"),
        entry.get("mode"),
        entry.get("actual_range"),
        entry.get("drift_frames"),
    )
    source_path, output_path, req, mode = _validate_basics(entry, result)
    if source_path is None or output_path is None or req is None or mode is None:
        result["pass"] = False
        return result
    if result["reasons"]:
        result["pass"] = False
        return result
    try:
        source_probe = _probe_media(source_path)
    except SegError as exc:
        result["reasons"].append(f"source 无法探测：{exc.message}")
        return result
    try:
        output_probe = _probe_media(output_path)
    except SegError as exc:
        result["reasons"].append(f"output 无法探测：{exc.message}")
        return result
    if not source_probe["has_video"] or source_probe["duration"] <= 0:
        result["reasons"].append("source 缺少可读视频流或时长无效")
    if not output_probe["has_video"] or output_probe["duration"] <= 0:
        result["reasons"].append("output 缺少可读视频流或时长无效")
    if result["reasons"]:
        result["pass"] = False
        return result
    source_duration = float(source_probe["duration"])
    output_duration = float(output_probe["duration"])
    video_duration_raw = output_probe.get("video_duration")
    video_duration = (
        float(video_duration_raw)
        if isinstance(video_duration_raw, (int, float)) and not isinstance(video_duration_raw, bool)
        else output_duration
    )
    if req[1] > source_duration + _RANGE_TOL:
        result["reasons"].append(
            f"requested_range [{round_time(req[0])}, {round_time(req[1])}] 超出源时长 {round_time(source_duration)}"
        )
    fps_raw = source_probe["fps"]
    fps = float(fps_raw) if isinstance(fps_raw, (int, float)) else None
    vfr = bool(source_probe["vfr"])
    if mode == "stream_copy":
        _verify_stream_copy(entry, result, req, source_duration, output_duration, fps, vfr)
    else:
        _verify_reencode(entry, result, req, source_duration, output_duration, video_duration, fps, vfr, max_drift)
    result["pass"] = not result["reasons"]
    return result


def _load_manifest(path_value: str) -> list[Any]:
    payload = load_json(path_value)
    if not isinstance(payload, dict) or payload.get("kind") != "cut_manifest" or payload.get("version") != 1:
        raise SegError(
            "INPUT_INVALID",
            f"不是合法的 cut_manifest.json：{Path(path_value).name}",
            hint="传入 kind=cut_manifest、version=1 的清单或使用 --source/--out/--range/--mode 显式校验",
            details={"path": abs_path(path_value)},
        )
    entries = payload.get("entries")
    if not isinstance(entries, list):
        raise SegError(
            "INPUT_INVALID",
            "cut_manifest.json 缺少 entries 数组",
            details={"path": abs_path(path_value)},
        )
    return entries


def _nearest_keyframe_before(keyframes: list[float], start: float) -> float:
    candidates = [value for value in keyframes if value <= start + 1e-4]
    return max(candidates) if candidates else 0.0


def _explicit_entry(args: argparse.Namespace) -> dict[str, Any]:
    start, end = parse_range(args.range_text)
    source = Path(args.source)
    entry: dict[str, Any] = {
        "source": abs_path(source),
        "output": abs_path(Path(args.out)),
        "requested_range": [start, end],
        "actual_range": None,
        "mode": args.mode,
        "keyframe_before": None,
        "drift_frames": None,
    }
    if args.mode == "stream_copy" and source.exists() and source.is_file():
        keyframes = find_keyframes(source)
        entry["keyframe_before"] = round_time(_nearest_keyframe_before(keyframes, start))
    return entry


def _resolve_max_drift(args: argparse.Namespace) -> int:
    cli_value = args.max_frame_drift
    if cli_value is not None:
        if cli_value < 0:
            raise SegError("USAGE_INVALID", "--max-frame-drift 不能为负数", details={"value": cli_value})
        return int(cli_value)
    config = getattr(args, "config_data", None)
    config_map = config if isinstance(config, dict) else {}
    value = int(config_value(config_map, "cut.max_frame_drift", MAX_FRAME_DRIFT))
    if value < 0:
        raise SegError("CONFIG_INVALID", "cut.max_frame_drift 不能为负数", details={"value": value})
    return value


def _resolve_inputs(args: argparse.Namespace) -> tuple[list[Any], Path | None, str | None]:
    if args.manifest is not None:
        if args.source is not None or args.range_text is not None:
            raise SegError(
                "USAGE_INVALID",
                "--manifest 不能与 --source/--range 同时使用",
                hint="使用 --manifest 校验清单，或使用 --source/--out/--range/--mode 校验单个裁切产物",
            )
        manifest_entries = _load_manifest(args.manifest)
        cli_mode: str | None = None
        if args.mode is not None:
            cli_mode = str(args.mode)
            for entry in manifest_entries:
                if isinstance(entry, dict) and cli_mode is not None and entry.get("mode") != cli_mode:
                    raise SegError(
                        "INPUT_INVALID",
                        "--mode 与清单条目 mode 不一致",
                        hint="移除 --mode 或确保清单条目 mode 与之一致",
                        details={"cli_mode": cli_mode, "entry_mode": entry.get("mode")},
                    )
        report_alias = args.report
        report_out = args.out
        if report_alias is not None and report_out is not None and abs_path(report_alias) != abs_path(report_out):
            raise SegError(
                "USAGE_INVALID",
                "同时提供了不同的 --out 与 --report 报告路径",
                hint="只保留一个校验报告输出路径",
            )
        report_path = report_alias or report_out
        return manifest_entries, Path(report_path) if report_path else None, cli_mode
    missing: list[str] = []
    if args.source is None:
        missing.append("--source")
    if args.out is None:
        missing.append("--out")
    if args.range_text is None:
        missing.append("--range")
    if args.mode is None:
        missing.append("--mode")
    if missing:
        raise SegError(
            "USAGE_INVALID",
            f"缺少显式校验参数：{', '.join(missing)}",
            hint="提供 --source/--out/--range/--mode，或改用 --manifest <cut_manifest.json>",
            details={"missing": missing},
        )
    report_path = args.report
    return [_explicit_entry(args)], Path(report_path) if report_path else None, None


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("verify", help="校验裁切产物（清单或显式裁切参数）")
    parser.add_argument("--manifest", default=None, help="cut_manifest.json 路径")
    parser.add_argument("--source", default=None, help="显式模式：源视频路径")
    parser.add_argument(
        "--out", dest="out", default=None, help="显式模式：待校验裁切文件；清单模式：verify JSON 报告路径"
    )
    parser.add_argument("--range", dest="range_text", default=None, help="显式模式：请求区间 start:end")
    parser.add_argument("--mode", choices=["stream_copy", "reencode"], default=None, help="显式模式：裁切模式")
    parser.add_argument("--report", default=None, help="显式模式：verify JSON 报告路径（清单模式 --out/--report 等价）")
    parser.add_argument(
        "--max-frame-drift", dest="max_frame_drift", type=int, default=None, help="重编码帧漂移容差（默认 1）"
    )
    parser.add_argument("--config", default=None, help="配置覆盖 JSON 路径")
    parser.add_argument("--force", action="store_true", help="覆盖已有 verify JSON 报告")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    max_drift = _resolve_max_drift(args)
    entries, report_path, _cli_mode = _resolve_inputs(args)
    if report_path is not None:
        ensure_output_absent(report_path, bool(args.force))
    if not entries:
        result: dict[str, Any] = {
            "kind": "verify",
            "version": 1,
            "ok": False,
            "entries": [],
            "warnings": ["清单不含任何条目"],
        }
        raise SegError(
            "VERIFY_FAILED",
            "裁切校验失败：清单为空",
            hint="确认 cut_manifest.json 至少包含一条裁切记录",
            details=result,
        )
    verified = [verify_entry(entry, max_drift) for entry in entries]
    failed = sum(1 for entry in verified if not entry["pass"])
    warnings: list[str] = []
    for item in verified:
        for reason in item["reasons"]:
            if reason not in warnings:
                warnings.append(reason)
    result = {
        "kind": "verify",
        "version": 1,
        "ok": failed == 0,
        "entries": verified,
        "warnings": warnings,
    }
    if failed:
        raise SegError(
            "VERIFY_FAILED",
            f"裁切校验失败：{failed}/{len(verified)} 条未通过",
            hint="查看 details.entries 中每条 reasons，修正清单或重新裁切后再校验",
            details=result,
        )
    summary = {"entry_count": len(verified), "passed": len(verified), "failed": 0}
    if report_path is not None:
        out = write_json(report_path, result, force=bool(args.force))
        return success_envelope(out=out, summary=summary, warnings=warnings)
    return success_envelope(summary=summary, warnings=warnings, data=result)
