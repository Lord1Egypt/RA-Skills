"""media.audio-assemble：按 Agent 给定的时间表把多段配音/音频铺成一条 WAV 音轨。

只做纯机械执行（解码、按给定倍率 atempo 变速、按 start 落位、补静音、重叠/超出校验）；
不做 TTS、不做语义对位、不决定句子落点或倍率。
"""

from __future__ import annotations

import argparse
import math
import tempfile
import wave
from pathlib import Path
from typing import Any

from ..contracts import (
    abs_path,
    check_input_file,
    cleanup_temp,
    ensure_output_absent,
    load_json,
    replace_temp,
    round_time,
    success_envelope,
    temp_output_path,
)
from ..defaults import (
    AUDIO_ASSEMBLE_CHANNELS,
    AUDIO_ASSEMBLE_SAMPLE_RATE,
    AUDIO_ASSEMBLE_TEMPO,
    AUDIO_ASSEMBLE_TEMPO_MAX,
    AUDIO_ASSEMBLE_TEMPO_MIN,
)
from ..errors import SegError
from ..ffmpeg import run_ffmpeg_bytes
from .probe import build_probe, probe_summary

_ALLOWED_KEYS = frozenset({"audio", "start", "tempo"})
_SEQUENTIAL_KEYS = frozenset({"audio", "tempo"})
_COPY_CHUNK_BYTES = 1 << 20
_BYTES_PER_SAMPLE = 2  # s16le
_BYTES_PER_FRAME = AUDIO_ASSEMBLE_CHANNELS * _BYTES_PER_SAMPLE


def _invalid(message: str, hint: str, details: dict[str, Any]) -> SegError:
    return SegError("INPUT_INVALID", message, hint=hint, details=details)


def _parse_entry(entry: Any, index: int, base_dir: Path, sequential: bool = False) -> dict[str, Any]:
    allowed = _SEQUENTIAL_KEYS if sequential else _ALLOWED_KEYS
    hint = (
        '--sequential 每项只允许 {"audio": "路径", "tempo"?: 0.5-2.0}'
        if sequential
        else '每项只允许 {"audio": "路径", "start": 秒, "tempo"?: 0.5-2.0}'
    )
    if not isinstance(entry, dict):
        raise _invalid(f"items 第 {index} 项必须是对象", hint, {"index": index})
    unknown = sorted(set(entry) - allowed)
    if unknown:
        raise _invalid(
            f"items 第 {index} 项含未知字段：{', '.join(unknown)}", hint, {"index": index, "unknown": unknown}
        )
    raw_audio = entry.get("audio")
    if not isinstance(raw_audio, str) or not raw_audio.strip():
        raise _invalid(f"items 第 {index} 项 audio 必须是非空字符串", hint, {"index": index})
    if sequential:
        start = 0.0
    else:
        raw_start = entry.get("start")
        if isinstance(raw_start, bool) or not isinstance(raw_start, (int, float)):
            raise _invalid(f"items 第 {index} 项 start 必须是 >= 0 的有限数字：{raw_start!r}", hint, {"index": index})
        start = float(raw_start)
        if not math.isfinite(start) or start < 0:
            raise _invalid(f"items 第 {index} 项 start 必须是 >= 0 的有限数字：{raw_start!r}", hint, {"index": index})
    raw_tempo = entry.get("tempo", AUDIO_ASSEMBLE_TEMPO)
    if isinstance(raw_tempo, bool) or not isinstance(raw_tempo, (int, float)):
        raise _invalid(f"items 第 {index} 项 tempo 不是数字：{raw_tempo!r}", hint, {"index": index, "tempo": raw_tempo})
    tempo = float(raw_tempo)
    low = AUDIO_ASSEMBLE_TEMPO_MIN
    high = AUDIO_ASSEMBLE_TEMPO_MAX
    if not math.isfinite(tempo) or not low <= tempo <= high:
        raise _invalid(
            f"items 第 {index} 项 tempo 须在 {low:g}–{high:g} 之间：{raw_tempo!r}",
            hint,
            {"index": index, "tempo": raw_tempo},
        )
    audio_path = Path(raw_audio).expanduser()
    if not audio_path.is_absolute():
        audio_path = base_dir / audio_path
    return {
        "index": index,
        "audio": check_input_file(audio_path),
        "start": start,
        "tempo": tempo,
    }


def load_items(items_value: str | Path, *, sequential: bool = False) -> list[dict[str, Any]]:
    """读取并校验 items JSON：非空数组，逐项校验字段与音频文件存在性（相对路径按 items 目录解析）。"""
    items_path = Path(items_value)
    raw = load_json(items_path)
    if not isinstance(raw, list) or not raw:
        hint = (
            '每项形如 {"audio": "voice_01.mp3", "tempo"?: 1.0}'
            if sequential
            else '每项形如 {"audio": "voice_01.mp3", "start": 0.0, "tempo"?: 1.0}'
        )
        raise _invalid("items JSON 必须是非空数组", hint, {"path": abs_path(items_path)})
    base_dir = items_path.resolve().parent
    return [_parse_entry(entry, index, base_dir, sequential) for index, entry in enumerate(raw)]


def _decode_item(item: dict[str, Any], raw_path: Path) -> int:
    audio_path: Path = item["audio"]
    probe = build_probe(audio_path)
    if not probe.get("has_audio"):
        raise SegError(
            "NO_AUDIO",
            f"音频输入没有音轨：{audio_path.name}",
            hint="换一个带音轨的音频或视频文件作为 items.audio",
            details={"audio": abs_path(audio_path), "index": item["index"], "media_type": probe.get("media_type")},
        )
    args = ["-i", str(audio_path.resolve()), "-map", "0:a:0", "-vn", "-sn", "-dn"]
    if item["tempo"] != 1.0:
        args += ["-af", f"atempo={item['tempo']:g}"]
    args += [
        "-ac",
        str(AUDIO_ASSEMBLE_CHANNELS),
        "-ar",
        str(AUDIO_ASSEMBLE_SAMPLE_RATE),
        "-c:a",
        "pcm_s16le",
        "-f",
        "s16le",
        "-y",
        str(raw_path.resolve()),
    ]
    cp = run_ffmpeg_bytes(args)
    if cp.returncode != 0 or not raw_path.exists():
        stderr = cp.stderr.decode("utf-8", errors="replace").strip()
        raise SegError(
            "MEDIA_FAILED",
            f"音频解码失败：{audio_path.name}",
            hint="确认音频输入可被 FFmpeg 解码，必要时先用标准格式重导后再试",
            details={"audio": abs_path(audio_path), "index": item["index"], "stderr": stderr[-800:]},
        )
    frames = raw_path.stat().st_size // _BYTES_PER_FRAME
    if frames <= 0:
        raise _invalid(
            f"音频解码结果为空：{audio_path.name}",
            "确认音频不是损坏或零时长文件",
            {"audio": abs_path(audio_path), "index": item["index"]},
        )
    return frames


def _check_overlaps(placements: list[dict[str, Any]], sample_rate: int) -> None:
    for prev, cur in zip(placements, placements[1:], strict=False):
        if cur["start_frame"] < prev["end_frame"]:
            start_seconds = round_time(cur["start_frame"] / sample_rate)
            prev_end = round_time(prev["end_frame"] / sample_rate)
            raise _invalid(
                f"音频片段重叠：第 {cur['index']} 项 start={start_seconds}s 早于第 {prev['index']} 项结束 {prev_end}s",
                "调整各段 start，或先用 tempo 缩短音频后再铺轨",
                {
                    "index": cur["index"],
                    "start": start_seconds,
                    "previous_index": prev["index"],
                    "previous_end": prev_end,
                },
            )


def _make_placements(
    items: list[dict[str, Any]], frames_by_index: dict[int, int], sequential: bool
) -> list[dict[str, Any]]:
    sample_rate = AUDIO_ASSEMBLE_SAMPLE_RATE
    placements: list[dict[str, Any]] = []
    cursor = 0
    for item in items:
        start_frame = cursor if sequential else round(item["start"] * sample_rate)
        end_frame = start_frame + frames_by_index[item["index"]]
        placements.append(
            {**item, "start_frame": start_frame, "end_frame": end_frame, "frames": frames_by_index[item["index"]]}
        )
        cursor = end_frame
    if not sequential:
        placements.sort(key=lambda placement: (placement["start_frame"], placement["index"]))
        _check_overlaps(placements, sample_rate)
    return placements


def _place(
    items: list[dict[str, Any]],
    frames_by_index: dict[int, int],
    duration: float | None,
    sequential: bool = False,
) -> tuple[list[dict[str, Any]], int]:
    sample_rate = AUDIO_ASSEMBLE_SAMPLE_RATE
    placements = _make_placements(items, frames_by_index, sequential)
    last_end = max(placement["end_frame"] for placement in placements)
    if duration is None:
        return placements, last_end
    target_frames = round(duration * sample_rate)
    if last_end > target_frames:
        over = next(placement for placement in placements if placement["end_frame"] > target_frames)
        end_seconds = round_time(over["end_frame"] / sample_rate)
        raise _invalid(
            f"音频片段超出 --duration {round_time(duration)}s：第 {over['index']} 项结束于 {end_seconds}s",
            "调小 start 或 tempo、加大 --duration，或去掉超出片段",
            {"index": over["index"], "end": end_seconds, "duration": round_time(duration)},
        )
    return placements, target_frames


def _write_silence(wav_file: wave.Wave_write, frames: int) -> None:
    chunk_frames = _COPY_CHUNK_BYTES // _BYTES_PER_FRAME
    zeros = b"\x00" * (chunk_frames * _BYTES_PER_FRAME)
    remaining = frames
    while remaining > 0:
        take = min(remaining, chunk_frames)
        wav_file.writeframesraw(zeros[: take * _BYTES_PER_FRAME])
        remaining -= take


def _copy_frames(wav_file: wave.Wave_write, raw_path: Path, frames: int) -> None:
    remaining_bytes = frames * _BYTES_PER_FRAME
    with raw_path.open("rb") as handle:
        while remaining_bytes > 0:
            chunk = handle.read(min(_COPY_CHUNK_BYTES, remaining_bytes))
            if not chunk:
                raise SegError("MEDIA_FAILED", "音频解码临时数据不完整", details={"path": str(raw_path)})
            wav_file.writeframesraw(chunk)
            remaining_bytes -= len(chunk)


def _write_wav(tmp: Path, placements: list[dict[str, Any]], total_frames: int) -> None:
    with wave.open(str(tmp), "wb") as wav_file:
        wav_file.setnchannels(AUDIO_ASSEMBLE_CHANNELS)
        wav_file.setsampwidth(_BYTES_PER_SAMPLE)
        wav_file.setframerate(AUDIO_ASSEMBLE_SAMPLE_RATE)
        position = 0
        for placement in placements:
            gap = placement["start_frame"] - position
            if gap > 0:
                _write_silence(wav_file, gap)
            _copy_frames(wav_file, placement["raw_path"], placement["frames"])
            position = placement["end_frame"]
        if total_frames > position:
            _write_silence(wav_file, total_frames - position)


def _validate_duration(duration: float | None) -> None:
    if duration is not None and (not math.isfinite(duration) or duration <= 0):
        raise SegError("USAGE_INVALID", f"--duration 必须是大于 0 的有限数字：{duration}", details={"value": duration})


def assemble_audio(
    items_value: str | Path,
    out_value: str | Path,
    *,
    duration: float | None = None,
    sequential: bool = False,
    force: bool = False,
) -> dict[str, Any]:
    _validate_duration(duration)
    out = Path(out_value)
    if out.suffix.lower() != ".wav":
        raise SegError(
            "USAGE_INVALID",
            f"输出必须是 .wav 文件：{out.name}",
            hint="audio-assemble 输出 PCM 16-bit 48kHz 立体声 WAV，请使用 .wav 扩展名",
            details={"out": abs_path(out)},
        )
    items = load_items(items_value, sequential=sequential)
    ensure_output_absent(out, force)
    tmp = temp_output_path(out)
    sample_rate = AUDIO_ASSEMBLE_SAMPLE_RATE
    try:
        with tempfile.TemporaryDirectory(prefix="video-atoms-skill-") as tmp_dir:
            frames_by_index: dict[int, int] = {}
            for item in items:
                raw_path = Path(tmp_dir) / f"item_{item['index']}.s16le"
                frames = _decode_item(item, raw_path)
                item["raw_path"] = raw_path
                frames_by_index[item["index"]] = frames
            placements, total_frames = _place(items, frames_by_index, duration, sequential)
            _write_wav(tmp, placements, total_frames)
        replace_temp(tmp, out)
    finally:
        cleanup_temp(tmp)
    out_probe = build_probe(out)
    placements_summary = [
        {
            "index": placement["index"],
            "audio": abs_path(placement["audio"]),
            "start": round_time(placement["start_frame"] / sample_rate),
            "end": round_time(placement["end_frame"] / sample_rate),
            "tempo": placement["tempo"],
        }
        for placement in placements
    ]
    return success_envelope(
        out=abs_path(out),
        summary={
            "item_count": len(items),
            "sample_rate": sample_rate,
            "channels": AUDIO_ASSEMBLE_CHANNELS,
            "total_duration": round_time(total_frames / sample_rate),
            "last_end": round_time(max(placement["end_frame"] for placement in placements) / sample_rate),
            "requested_duration": round_time(duration) if duration is not None else None,
            "sequential": bool(sequential),
            "placements": placements_summary,
            "probe": probe_summary(out_probe),
        },
        warnings=[],
    )


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("audio-assemble", help="按时间表或给定顺序把多段配音/音频铺成一条 WAV 音轨")
    parser.add_argument(
        "--items", required=True, help="items JSON 路径：[{audio,start,tempo?}]，相对路径按该 JSON 所在目录解析"
    )
    parser.add_argument("--out", required=True, help="输出 WAV 路径（PCM 16-bit 48kHz 立体声）")
    parser.add_argument("--duration", type=float, default=None, help="可选输出总时长（秒），不足补静音，超出报错")
    parser.add_argument(
        "--sequential",
        action="store_true",
        help="顺序模式：items 每项只允许 audio/tempo（禁止 start），按数组顺序从 0 首尾相接",
    )
    parser.add_argument("--force", action="store_true", help="覆盖已有输出")
    parser.add_argument("--config", default=None, help="配置覆盖 JSON 路径")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    return assemble_audio(args.items, args.out, duration=args.duration, sequential=args.sequential, force=args.force)
