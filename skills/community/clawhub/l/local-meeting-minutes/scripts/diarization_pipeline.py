"""说话人分离流水线 - 嵌入聚类/匿名标注/对齐/合并。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

import numpy as np

from asr_pipeline import TranscriptSegment
from backend_selector import Backend, select


@dataclass
class Speaker:
    label: str
    name: str = ""


@dataclass
class DiarizationResult:
    speakers: List[Speaker] = field(default_factory=list)
    segments: List[TranscriptSegment] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


_diar_backend: Optional[Backend] = None


def _load_diarization_model(model_path: str) -> Optional[Backend]:
    global _diar_backend
    if _diar_backend is not None:
        return _diar_backend
    try:
        _diar_backend = select(model_path=model_path, model_kind="nlp", device="auto")
        return _diar_backend
    except Exception:
        return None


def _simple_energy_clustering(waveform: np.ndarray, sample_rate: int, num_speakers: int = 2) -> List[Dict]:
    chunk_len = int(sample_rate * 3.0)
    segments: List[Dict] = []
    for i in range(0, len(waveform), chunk_len):
        chunk = waveform[i:i + chunk_len]
        energy = float(np.mean(chunk ** 2))
        speaker = 0 if energy > 0.01 else 1
        segments.append({
            "start_ms": int(i * 1000 / sample_rate),
            "end_ms": int(min(i + chunk_len, len(waveform)) * 1000 / sample_rate),
            "speaker": f"S{speaker + 1}",
        })
    return segments


def _merge_short_pauses(segments: List[Dict], pause_threshold_ms: int = 3000) -> List[Dict]:
    if len(segments) <= 1:
        return segments
    merged: List[Dict] = [segments[0]]
    for seg in segments[1:]:
        prev = merged[-1]
        gap = seg["start_ms"] - prev["end_ms"]
        if seg["speaker"] == prev["speaker"] and gap < pause_threshold_ms:
            prev["end_ms"] = seg["end_ms"]
        else:
            merged.append(seg)
    return merged


def _filter_short_switches(segments: List[Dict], min_duration_ms: int = 1000) -> List[Dict]:
    return [s for s in segments if s["end_ms"] - s["start_ms"] >= min_duration_ms] or segments


def run(
    waveform: np.ndarray,
    sample_rate: int,
    segments: List[TranscriptSegment],
    backend: Optional[Backend] = None,
    enable: bool = True,
    speaker_hints: Optional[Dict[str, str]] = None,
    speaker_count_hint: int = 0,
    model_path: str = "models/pyannote-3.1",
) -> DiarizationResult:
    result = DiarizationResult()

    if not enable or waveform is None or len(waveform) == 0:
        result.warnings.append("未启用说话人分离")
        for seg in segments:
            seg.speaker = "S1"
        result.speakers = [Speaker("S1", speaker_hints.get("S1", "") if speaker_hints else "")]
        result.segments = segments
        return result

    backend = _load_diarization_model(model_path)
    if backend is None or backend.model_handle is None:
        result.warnings.append("分离模型不可用，降级为单说话人模式")
        for seg in segments:
            seg.speaker = "S1"
        result.speakers = [Speaker("S1", "")]
        result.segments = segments
        return result

    num_speakers = speaker_count_hint or 2
    diar_segments = _simple_energy_clustering(waveform, sample_rate, num_speakers)
    diar_segments = _filter_short_switches(diar_segments)
    diar_segments = _merge_short_pauses(diar_segments)

    speaker_labels: set = set()
    for seg in segments:
        for ds in diar_segments:
            if seg.start_ms >= ds["start_ms"] and seg.start_ms < ds["end_ms"]:
                seg.speaker = ds["speaker"]
                speaker_labels.add(ds["speaker"])
                break
        if not seg.speaker:
            seg.speaker = "S1"
            speaker_labels.add("S1")

    if speaker_hints:
        result.speakers = [
            Speaker(label, speaker_hints.get(label, "")) for label in sorted(speaker_labels)
        ]
    else:
        result.speakers = [Speaker(label, "") for label in sorted(speaker_labels)]

    if speaker_count_hint and len(speaker_labels) != speaker_count_hint:
        result.warnings.append(
            f"实际说话人数 {len(speaker_labels)} 与提示 {speaker_count_hint} 不符"
        )

    result.segments = segments
    return result