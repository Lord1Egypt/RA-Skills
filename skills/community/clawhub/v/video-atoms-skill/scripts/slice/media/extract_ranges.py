"""media.extract-ranges：按 intervals.json 批量裁切并产出合并 cut_manifest。"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from ..config import config_value, load_config
from ..contracts import (
    abs_path,
    check_input_file,
    ensure_out_dir,
    ensure_output_absent,
    load_json,
    round_time,
    success_envelope,
    write_json,
)
from ..defaults import EXTRACT_MODE, EXTRACT_RANGES_PREFIX, MAX_FRAME_DRIFT
from ..errors import SegError
from ..intervals.validate import _check_header, _check_items
from .extract_range import cut_one
from .probe import build_probe


def _load_intervals(path: Path) -> list[dict[str, Any]]:
    payload = load_json(path)
    errors, items, file_range, _ = _check_header(payload)
    errors.extend(_check_items(items, file_range))
    if not errors and not items:
        errors.append("intervals 不能为空")
    if errors:
        raise SegError(
            "INPUT_INVALID",
            "intervals.json 校验失败",
            hint="按 intervals.json 契约修正：kind=intervals、version=1、intervals 为非空升序区间数组",
            details={"path": abs_path(path), "errors": errors},
        )
    return [item for item in items if isinstance(item, dict)]


def _validate_prefix(prefix: str) -> None:
    if not prefix or prefix.strip() != prefix or any(sep in prefix for sep in ("/", "\\")):
        raise SegError(
            "USAGE_INVALID",
            f"输出前缀无效：{prefix!r}",
            hint="--prefix 须为非空且不含路径分隔符（/ 或 \\）的字符串",
            details={"prefix": prefix},
        )


def extract_ranges(
    source_value: str | Path,
    intervals_value: str | Path,
    out_dir_value: str | Path,
    *,
    prefix: str = EXTRACT_RANGES_PREFIX,
    mode: str = EXTRACT_MODE,
    manifest: str | Path | None = None,
    force: bool = False,
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    _validate_prefix(prefix)
    source = check_input_file(source_value)
    intervals_path = check_input_file(intervals_value)
    cfg = config if config is not None else load_config(None)
    max_frame_drift = int(config_value(cfg, "cut.max_frame_drift", MAX_FRAME_DRIFT))
    if max_frame_drift < 0:
        raise SegError("CONFIG_INVALID", "cut.max_frame_drift 不能为负数")
    probe = build_probe(source)
    if probe["media_type"] != "video":
        raise SegError("INPUT_INVALID", "media.extract-ranges 仅支持视频文件")
    duration = probe.get("duration")
    if duration is None or duration <= 0:
        raise SegError("INPUT_RANGE", "源视频时长不可用")
    duration_f = float(duration)
    items = _load_intervals(intervals_path)
    out_dir = Path(out_dir_value)
    manifest_path = Path(manifest) if manifest is not None else out_dir / "cut_manifest.json"
    ensure_out_dir(out_dir, force)
    targets = [out_dir / f"{prefix}_{index:03d}.mp4" for index in range(len(items))]
    for target in targets:
        ensure_output_absent(target, force)
    ensure_output_absent(manifest_path, force)
    preexisting = {target for target in targets if target.exists()}
    created: list[Path] = []
    entries: list[dict[str, Any]] = []
    warnings: list[str] = []
    total_duration = 0.0
    try:
        for index, item in enumerate(items):
            start = float(item["start"])
            end = float(item["end"])
            if end > duration_f + 0.001:
                raise SegError(
                    "INPUT_RANGE",
                    f"第 {index} 条区间超出视频时长：{start:g}:{end:g}",
                    hint=f"确保所有区间满足 0 <= start < end <= {duration_f:.3f}",
                    details={"index": index, "start": start, "end": end, "duration": duration_f},
                )
            end = min(end, duration_f)
            target = targets[index]
            entry, out_probe, seg_warnings = cut_one(
                source,
                start,
                end,
                target,
                mode=mode,
                manifest_path=None,
                force=force,
                max_frame_drift=max_frame_drift,
                probe=probe,
                duration_f=duration_f,
            )
            if target not in preexisting:
                created.append(target)
            entries.append(entry)
            warnings.extend(f"{prefix}_{index:03d}: {warning}" for warning in seg_warnings)
            total_duration += float(out_probe.get("duration") or 0.0)
        write_json(
            manifest_path,
            {"kind": "cut_manifest", "version": 1, "entries": entries},
            force=force,
        )
    except BaseException:
        for path in created:
            try:
                path.unlink()
            except OSError:
                pass
        raise
    outputs = [
        {
            "index": index,
            "output": entry["output"],
            "requested_range": entry["requested_range"],
            "actual_range": entry["actual_range"],
            "mode": entry["mode"],
            "drift_frames": entry["drift_frames"],
            "warnings": entry["warnings"],
        }
        for index, entry in enumerate(entries)
    ]
    return success_envelope(
        out_dir=abs_path(out_dir),
        summary={
            "interval_count": len(entries),
            "mode": mode,
            "prefix": prefix,
            "outputs": outputs,
            "durations": round_time(total_duration),
            "manifest": abs_path(manifest_path),
        },
        warnings=warnings,
    )


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("extract-ranges", help="按 intervals.json 批量裁切视频并产出合并清单")
    parser.add_argument("source", help="源视频路径")
    parser.add_argument("--intervals", required=True, help="intervals.json 路径")
    parser.add_argument("--out-dir", required=True, help="片段输出目录")
    parser.add_argument("--prefix", default=EXTRACT_RANGES_PREFIX, help="输出文件名前缀（默认 seg）")
    parser.add_argument("--mode", choices=["stream_copy", "reencode"], default=EXTRACT_MODE, help="裁切模式")
    parser.add_argument(
        "--manifest", default=None, help="合并 cut_manifest.json 路径（默认 <out-dir>/cut_manifest.json）"
    )
    parser.add_argument("--force", action="store_true", help="覆盖已有输出与输出目录")
    parser.add_argument("--config", default=None, help="配置覆盖 JSON 路径")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    config = getattr(args, "config_data", None)
    if config is None:
        config = load_config(args.config)
    return extract_ranges(
        args.source,
        args.intervals,
        args.out_dir,
        prefix=args.prefix,
        mode=args.mode,
        manifest=args.manifest,
        force=args.force,
        config=config,
    )
