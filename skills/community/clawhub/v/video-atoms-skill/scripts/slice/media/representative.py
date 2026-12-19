"""media.representative-frame：按清晰度/曝光/稳定度确定性选取代表帧。"""

from __future__ import annotations

import argparse
import math
import shutil
from pathlib import Path
from typing import Any

from ..contracts import (
    abs_path,
    ensure_out_dir,
    parse_range,
    replace_temp,
    round_score,
    round_time,
    success_envelope,
    temp_output_path,
    write_json,
)
from ..defaults import (
    REPRESENTATIVE_INTERVAL,
    REPRESENTATIVE_MIN_GAP,
    REPRESENTATIVE_TOP,
    REPRESENTATIVE_WIDTH,
)
from ..errors import SegError
from ..ffmpeg import run_ffmpeg
from .common import decode_image_or_die, frame_diff, frame_metrics, image_to_gray, temporary_frame_dir
from .probe import build_probe


def _score_candidate(sharpness: float, luma: float, diff: float) -> dict[str, float]:
    sharp_norm = min(1.0, math.log1p(max(0.0, sharpness)) / math.log1p(200.0))
    exposure = max(0.0, 1.0 - abs(luma - 128.0) / 128.0)
    stability = max(0.0, 1.0 - diff * 4.0)
    score = 0.5 * sharp_norm + 0.3 * exposure + 0.2 * stability
    return {
        "score": round_score(score),
        "sharpness": round_time(sharpness),
        "exposure": round_score(exposure),
        "stability": round_score(stability),
    }


def _extract_candidates(source: Path, start: float, end: float, width: int, tmp_dir: Path) -> list[dict[str, Any]]:
    cp = run_ffmpeg(
        [
            "-ss",
            f"{start:.3f}",
            "-i",
            str(source),
            "-t",
            f"{end - start:.3f}",
            "-vf",
            f"fps={1.0 / REPRESENTATIVE_INTERVAL:.6f},scale={width}:-2",
            "-q:v",
            "2",
            "-start_number",
            "0",
            "-y",
            str(tmp_dir / "cand_%04d.jpg"),
        ]
    )
    files = sorted(tmp_dir.glob("cand_*.jpg"))
    if cp.returncode != 0 or not files:
        raise SegError(
            "INPUT_INVALID",
            "代表帧候选提取失败",
            hint="确认区间内有可解码画面",
            details={"stderr": cp.stderr.strip()[-800:]},
        )
    candidates: list[dict[str, Any]] = []
    prev_gray = None
    for index, frame_file in enumerate(files):
        t = round_time(start + index * REPRESENTATIVE_INTERVAL)
        if t >= end - 1e-9 and len(files) > 1:
            continue
        img = decode_image_or_die(frame_file)
        metrics = frame_metrics(img)
        gray = image_to_gray(img)
        diff = 0.0 if prev_gray is None else frame_diff(prev_gray, gray)
        prev_gray = gray
        scored = _score_candidate(metrics["sharpness"], metrics["luma"], diff)
        candidates.append(
            {
                "t": t,
                "file": frame_file,
                "score": scored["score"],
                "sharpness": scored["sharpness"],
                "exposure": scored["exposure"],
            }
        )
    return candidates


def _select_candidates(
    candidates: list[dict[str, Any]], top: int, min_gap: float
) -> tuple[list[dict[str, Any]], list[str]]:
    warnings: list[str] = []
    ranked = sorted(candidates, key=lambda item: (-float(item["score"]), float(item["t"])))
    selected: list[dict[str, Any]] = []
    for item in ranked:
        if all(abs(float(item["t"]) - float(chosen["t"])) >= min_gap - 1e-9 for chosen in selected):
            selected.append(item)
        if len(selected) >= top:
            break
    if len(selected) < top:
        warnings.append(f"满足最小间隔的候选不足，仅选出 {len(selected)} 个代表帧（请求 {top} 个）")
    selected.sort(key=lambda item: (-float(item["score"]), float(item["t"])))
    return selected, warnings


def _copy_selected(selected: list[dict[str, Any]], out_dir: Path) -> list[dict[str, Any]]:
    output_items: list[dict[str, Any]] = []
    for index, chosen in enumerate(selected):
        dest = out_dir / f"rep_{index:02d}.jpg"
        tmp = temp_output_path(dest)
        try:
            shutil.copyfile(chosen["file"], tmp)
            replace_temp(tmp, dest)
        finally:
            if tmp.exists():
                tmp.unlink()
        output_items.append(
            {
                "t": chosen["t"],
                "path": abs_path(dest),
                "score": chosen["score"],
                "sharpness": chosen["sharpness"],
                "exposure": chosen["exposure"],
            }
        )
    return output_items


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("representative-frame", help="确定性选取代表帧")
    parser.add_argument("source", help="视频文件路径")
    parser.add_argument("--out-dir", required=True, help="代表帧与 representative.json 输出目录")
    parser.add_argument("--range", help="时间窗口 start:end（秒）")
    parser.add_argument("--top", type=int, default=REPRESENTATIVE_TOP, help="输出代表帧数量")
    parser.add_argument("--min-gap", type=float, default=REPRESENTATIVE_MIN_GAP, help="代表帧最小时间间隔（秒）")
    parser.add_argument("--width", type=int, default=REPRESENTATIVE_WIDTH, help="输出帧宽")
    parser.add_argument("--force", action="store_true", help="覆盖已有输出")
    parser.add_argument("--config", default=None, help="配置覆盖 JSON 路径")
    parser.set_defaults(handler=run)


def _resolve_range(probe: dict[str, Any], args: argparse.Namespace) -> tuple[float, float, float]:
    duration = probe.get("duration")
    if duration is None or duration <= 0:
        raise SegError("INPUT_RANGE", "源视频时长不可用")
    duration_f = float(duration)
    if not args.range:
        return 0.0, duration_f, duration_f
    start, end = parse_range(args.range)
    if end > duration_f + 0.001:
        raise SegError(
            "INPUT_RANGE",
            f"--range 超出视频时长：{args.range}",
            hint=f"确保 0 <= start < end <= {duration_f:.3f}",
        )
    return start, min(end, duration_f), duration_f


def run(args: argparse.Namespace) -> dict[str, Any]:
    if args.top < 1:
        raise SegError("USAGE_INVALID", "--top 必须大于等于 1")
    if args.min_gap < 0:
        raise SegError("USAGE_INVALID", "--min-gap 不能为负数")
    if args.width < 2:
        raise SegError("USAGE_INVALID", "--width 必须大于等于 2")
    source = Path(args.source)
    probe = build_probe(source)
    if probe["media_type"] != "video":
        raise SegError("INPUT_INVALID", "media.representative-frame 仅支持视频文件")
    start, end, _duration = _resolve_range(probe, args)
    out_dir = Path(args.out_dir)
    ensure_out_dir(out_dir, args.force)
    with temporary_frame_dir() as tmp_name:
        candidates = _extract_candidates(source, start, end, args.width, Path(tmp_name))
        if not candidates:
            raise SegError("INPUT_RANGE", "指定区间内没有可评分的候选帧")
        selected, warnings = _select_candidates(candidates, args.top, args.min_gap)
        output_items = _copy_selected(selected, out_dir)
    payload: dict[str, Any] = {
        "kind": "representative",
        "version": 1,
        "source": abs_path(source),
        "range": [round_time(start), round_time(end)],
        "candidate_count": len(candidates),
        "selected": output_items,
        "warnings": warnings,
    }
    write_json(out_dir / "representative.json", payload, force=True)
    return success_envelope(
        out_dir=abs_path(out_dir),
        summary={
            "candidate_count": len(candidates),
            "selected_count": len(output_items),
            "range": payload["range"],
        },
        warnings=warnings,
    )
