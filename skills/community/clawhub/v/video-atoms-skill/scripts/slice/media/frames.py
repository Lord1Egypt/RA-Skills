"""media.frames：按时间点或固定间隔抽取视频帧与 frames.json。"""

from __future__ import annotations

import argparse
import math
from pathlib import Path
from typing import Any

from PIL import Image

from ..contracts import (
    abs_path,
    ensure_out_dir,
    parse_positive_float,
    parse_range,
    replace_temp,
    round_time,
    success_envelope,
    temp_output_path,
    write_json,
)
from ..defaults import FRAMES_FORMAT, FRAMES_INTERVAL, FRAMES_MAX_FRAMES, FRAMES_WIDTH
from ..errors import SegError
from ..ffmpeg import run_ffmpeg
from .probe import build_probe


def _parse_times(text: str) -> list[float]:
    parts = [item.strip() for item in text.split(",")]
    if not parts or any(not item for item in parts):
        raise SegError("USAGE_INVALID", f"--times 时间列表无效：{text}", hint="使用逗号分隔秒数，例如 0,1.0,2.5")
    values: list[float] = []
    for item in parts:
        try:
            value = float(item)
        except ValueError as exc:
            raise SegError("USAGE_INVALID", f"--times 时间必须是数字：{item}", details={"value": item}) from exc
        if not math.isfinite(value) or value < 0:
            raise SegError("INPUT_RANGE", f"抽帧时间不能为负：{item}", details={"value": item})
        values.append(round_time(value))
    return values


def _subsample(times: list[float], max_frames: int) -> tuple[list[float], bool]:
    if len(times) <= max_frames:
        return times, False
    if max_frames == 1:
        return [times[0]], True
    last = len(times) - 1
    indices = [round(i * last / (max_frames - 1)) for i in range(max_frames)]
    seen: set[int] = set()
    selected: list[float] = []
    for idx in indices:
        if idx not in seen:
            seen.add(idx)
            selected.append(times[idx])
    return selected, True


def _interval_times(start: float, end: float, interval: float) -> list[float]:
    times: list[float] = []
    index = 0
    while True:
        t = start + index * interval
        if t >= end - 1e-9:
            break
        times.append(round_time(t))
        index += 1
        if index > 1_000_000:
            break
    if not times and start < end:
        times.append(round_time(start))
    return times


def _extract_frame_file(
    source: Path,
    time_seconds: float,
    width: int,
    dest: Path,
) -> tuple[int, int]:
    tmp = temp_output_path(dest)
    try:
        cp = run_ffmpeg(
            [
                "-ss",
                f"{time_seconds:.3f}",
                "-i",
                str(source),
                "-frames:v",
                "1",
                "-vf",
                f"scale={width}:-2",
                "-q:v",
                "2",
                "-y",
                str(tmp),
            ]
        )
        if cp.returncode != 0 or not tmp.exists():
            raise SegError(
                "INPUT_INVALID",
                f"无法在 {time_seconds:.3f}s 抽取帧",
                hint="确认时间点在视频时长内且源视频可解码",
                details={"source": abs_path(source), "t": time_seconds, "stderr": cp.stderr.strip()[-800:]},
            )
        replace_temp(tmp, dest)
    finally:
        if tmp.exists():
            tmp.unlink()
    try:
        with Image.open(dest) as img:
            return int(img.width), int(img.height)
    except OSError as exc:
        raise SegError("INPUT_INVALID", f"抽帧输出无法读取：{dest.name}", details={"error": str(exc)}) from exc


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("frames", help="按时间点或间隔抽取视频帧")
    parser.add_argument("source", help="视频文件路径")
    parser.add_argument("--out-dir", required=True, help="帧与 frames.json 输出目录")
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--times", help="逗号分隔时间点（秒）")
    selection.add_argument("--interval", help="固定间隔秒数")
    parser.add_argument("--range", help="时间窗口 start:end（秒）")
    parser.add_argument("--max-frames", type=int, default=FRAMES_MAX_FRAMES, help="最大帧数")
    parser.add_argument("--width", type=int, default=FRAMES_WIDTH, help="输出帧宽")
    parser.add_argument("--format", choices=["jpg", "png"], default=FRAMES_FORMAT, help="帧图片格式")
    parser.add_argument("--force", action="store_true", help="覆盖已有输出")
    parser.add_argument("--config", default=None, help="配置覆盖 JSON 路径")
    parser.set_defaults(handler=run)


def _select_times(duration_f: float, args: argparse.Namespace) -> tuple[list[float], list[float], int, bool]:
    if args.range:
        range_start, range_end = parse_range(args.range)
        if range_end > duration_f + 0.001:
            raise SegError(
                "INPUT_RANGE",
                f"--range 超出视频时长：{args.range}",
                hint=f"确保 0 <= start < end <= {duration_f:.3f}",
                details={"start": range_start, "end": range_end, "duration": duration_f},
            )
        range_end = min(range_end, duration_f)
    else:
        range_start, range_end = 0.0, duration_f

    if args.times is not None:
        times = sorted(set(_parse_times(args.times)))
        if not times:
            raise SegError("USAGE_INVALID", "--times 不能为空")
        for t in times:
            if t < range_start - 1e-9 or t >= range_end - 1e-9:
                raise SegError(
                    "INPUT_RANGE",
                    f"抽帧时间不在有效区间内：{t}",
                    hint=f"时间需满足 {range_start:.3f} <= t < {range_end:.3f}",
                    details={"t": t, "range": [round_time(range_start), round_time(range_end)]},
                )
        output_range = [round_time(range_start), round_time(range_end)] if args.range else [min(times), max(times)]
    else:
        interval = FRAMES_INTERVAL if args.interval is None else parse_positive_float(args.interval, "--interval")
        times = _interval_times(range_start, range_end, interval)
        output_range = [round_time(range_start), round_time(range_end)]
        if not times:
            raise SegError("INPUT_RANGE", "指定区间内没有可抽帧的时间点")
    requested_count = len(times)
    times, truncated = _subsample(times, args.max_frames)
    return times, output_range, requested_count, truncated


def run(args: argparse.Namespace) -> dict[str, Any]:
    if args.max_frames < 1:
        raise SegError("USAGE_INVALID", "--max-frames 必须大于等于 1")
    if args.width < 2:
        raise SegError("USAGE_INVALID", "--width 必须大于等于 2")
    source = Path(args.source)
    probe = build_probe(source)
    if probe["media_type"] != "video":
        raise SegError(
            "INPUT_INVALID",
            "media.frames 仅支持视频文件",
            hint="传入视频或代理文件",
            details={"media_type": probe["media_type"]},
        )
    duration = probe.get("duration")
    if duration is None or duration <= 0:
        raise SegError("INPUT_RANGE", "源视频时长不可用")
    times, output_range, requested_count, truncated = _select_times(float(duration), args)
    warnings: list[str] = []
    if truncated:
        warnings.append(f"请求抽帧 {requested_count} 个超过上限 {args.max_frames}，已均匀抽样至 {len(times)} 个")

    out_dir = Path(args.out_dir)
    ensure_out_dir(out_dir, args.force)
    frames: list[dict[str, Any]] = []
    for index, t in enumerate(times):
        dest = out_dir / f"f_{index:03d}.{args.format}"
        width, height = _extract_frame_file(source, t, args.width, dest)
        frames.append({"t": round_time(t), "path": abs_path(dest), "width": width, "height": height})

    payload: dict[str, Any] = {
        "kind": "frames",
        "version": 1,
        "source": abs_path(source),
        "range": output_range,
        "frames": frames,
        "warnings": warnings,
    }
    write_json(out_dir / "frames.json", payload, force=True)
    return success_envelope(
        out_dir=abs_path(out_dir),
        summary={
            "count": len(frames),
            "requested_count": requested_count,
            "truncated": truncated,
            "format": args.format,
            "width": args.width,
        },
        warnings=warnings,
    )
