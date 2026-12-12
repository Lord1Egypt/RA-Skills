"""任务编排层 - 串联全流水线，幂等/断点续算/降级。"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from config import Settings, get_settings
from tracing import new_trace_id, get_trace_id
import audit_logger
import metrics
import task_store

from path_guard import check as path_check
from audio_preprocess import run as audio_run
from asr_pipeline import run as asr_run
from diarization_pipeline import run as diar_run
from structure_pipeline import run as structure_run
from summary_pipeline import run as summary_run
from exporter import run as export_run, MeetingMinutes
from exporter import MetaBuilder


@dataclass
class MeetingMinutesResponse:
    status: str = "success"
    task_id: str = ""
    data: Optional[MeetingMinutes] = None
    meta: Dict[str, Any] = field(default_factory=dict)
    error_code: str = ""
    error_message: str = ""
    warnings: List[str] = field(default_factory=list)


async def run(
    file_path: str,
    output_format: str = "markdown",
    output_dir: Optional[str] = None,
    style: str = "concise",
    disable_mask: bool = False,
    enable_diarization: bool = True,
    speaker_hints: Optional[Dict[str, str]] = None,
    speaker_count_hint: int = 0,
    content_hint: Optional[str] = None,
    settings: Optional[Settings] = None,
    trace_id: Optional[str] = None,
) -> MeetingMinutesResponse:
    settings = settings or get_settings()
    tid = trace_id or new_trace_id()
    task_id = uuid.uuid4().hex[:12]
    response = MeetingMinutesResponse(task_id=task_id)
    t_start = time.time()

    try:
        pc = path_check(file_path, settings.path_whitelist)
        if not pc.ok:
            response.status = "error"
            response.error_code = pc.error_code
            response.error_message = pc.error_message
            return response
        file_path = pc.resolved_path
    except Exception as exc:
        response.status = "error"
        response.error_code = "ERR_FILE_NOT_FOUND"
        response.error_message = str(exc)
        return response

    try:
        file_hash = task_store.compute_file_hash(file_path)
        params_fp = task_store.compute_params_fingerprint({"fmt": output_format, "style": style})
        existing = task_store.find_completed(file_hash, params_fp)
        if existing:
            response.status = "success"
            response.meta["cached"] = True
            response.meta["result_path"] = existing.get("result_path", "")
            return response
        task_store.create_task(task_id, file_hash, params_fp)
    except Exception:
        pass

    all_warnings: List[str] = []

    try:
        t0 = time.time()
        task_store.update_stage(task_id, "audio_preprocess", 0.1)
        chunks = audio_run(
            file_path,
            target_sr=settings.target_sample_rate,
            max_chunk_seconds=settings.chunk_seconds,
            overlap_seconds=settings.chunk_overlap,
            max_duration_minutes=settings.max_audio_minutes,
        )
        audio_duration_ms = chunks[-1].end_ms if chunks else 0
        metrics.record_stage_duration("audio_preprocess", (time.time() - t0) * 1000)
        task_store.update_stage(task_id, "audio_preprocess", 0.2, "done")
    except Exception as exc:
        response.status = "error"
        response.error_code = "ERR_NO_AUDIO_TRACK"
        response.error_message = str(exc)
        return response

    try:
        t0 = time.time()
        task_store.update_stage(task_id, "asr", 0.3)
        segments = asr_run(chunks, confidence_threshold=settings.confidence_threshold)
        metrics.record_stage_duration("asr", (time.time() - t0) * 1000)
        task_store.update_stage(task_id, "asr", 0.4, "done")
    except Exception as exc:
        all_warnings.append(f"ASR 模型加载失败，降级为空逐字稿：{exc}")
        segments = []

    try:
        t0 = time.time()
        task_store.update_stage(task_id, "diarization", 0.5)
        waveform = chunks[0].waveform if chunks else None
        diar_result = diar_run(
            waveform, settings.target_sample_rate, segments,
            enable=enable_diarization,
            speaker_hints=speaker_hints,
            speaker_count_hint=speaker_count_hint,
        )
        all_warnings.extend(diar_result.warnings)
        segments = diar_result.segments
        speakers = diar_result.speakers
        metrics.record_stage_duration("diarization", (time.time() - t0) * 1000)
        task_store.update_stage(task_id, "diarization", 0.6, "done")
    except Exception as exc:
        all_warnings.append(f"说话人分离失败：{exc}")
        speakers = []

    try:
        t0 = time.time()
        task_store.update_stage(task_id, "structure", 0.7)
        struct_result = structure_run(segments)
        all_warnings.extend(struct_result.warnings)
        metrics.record_stage_duration("structure", (time.time() - t0) * 1000)
        task_store.update_stage(task_id, "structure", 0.8, "done")
    except Exception as exc:
        all_warnings.append(f"内容结构化失败：{exc}")
        struct_result = None

    try:
        t0 = time.time()
        task_store.update_stage(task_id, "summary", 0.85)
        transcript_text = " ".join(s.text for s in segments)
        summary_result = summary_run(
            struct_result.topics if struct_result else [],
            struct_result.decisions if struct_result else [],
            struct_result.action_items if struct_result else [],
            transcript_excerpt=transcript_text,
            audio_duration_ms=audio_duration_ms,
            style=style,
        )
        all_warnings.extend(summary_result.warnings)
        metrics.record_stage_duration("summary", (time.time() - t0) * 1000)
        task_store.update_stage(task_id, "summary", 0.9, "done")
    except Exception as exc:
        all_warnings.append(f"摘要生成失败：{exc}")
        summary_result = None

    minutes = MeetingMinutes(
        meta=MetaBuilder.build(
            audio_duration_ms=audio_duration_ms,
            processing_time_ms=(time.time() - t_start) * 1000,
            trace_id=tid,
            speakers=speakers,
            topics=struct_result.topics if struct_result else [],
            action_items=struct_result.action_items if struct_result else [],
        ),
        summary=summary_result.summary if summary_result else "",
        topics=struct_result.topics if struct_result else [],
        decisions=struct_result.decisions if struct_result else [],
        action_items=struct_result.action_items if struct_result else [],
        transcript=segments,
        speakers=speakers,
        warnings=all_warnings,
    )

    try:
        export_result = export_run(minutes, output_format, output_dir, disable_mask)
        if export_result.warnings:
            all_warnings.extend(export_result.warnings)
        if export_result.path:
            task_store.mark_success(task_id, export_result.path)
    except Exception as exc:
        all_warnings.append(f"导出失败：{exc}")

    response.status = "success"
    response.data = minutes
    response.meta = minutes.meta
    response.warnings = all_warnings

    try:
        audit_logger.log(
            caller="orchestrator",
            file_hash=file_hash,
            stage="complete",
            duration_ms=(time.time() - t_start) * 1000,
            status="success",
        )
    except Exception:
        pass

    return response