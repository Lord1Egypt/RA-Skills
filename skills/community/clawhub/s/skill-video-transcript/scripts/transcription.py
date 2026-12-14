from __future__ import annotations

from pathlib import Path
from typing import Any

from common import ToolError, ensure_dir, format_timestamp, log, require, write_json, write_text


def _resolve_model(reference: str, config_dir: str | Path | None) -> str:
    candidate = Path(reference).expanduser()
    if candidate.is_absolute() or candidate.exists():
        return str(candidate)
    if config_dir and any(separator in reference for separator in ("/", "\\", ".")):
        resolved = (Path(config_dir) / candidate).resolve()
        if resolved.exists():
            return str(resolved)
    return reference


def transcribe_media(
    media_path: str | Path,
    output_dir: str | Path,
    config: dict[str, Any],
    language_override: str | None = None,
) -> tuple[Path, Path]:
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise ToolError(
            "faster-whisper is not installed. Run: python -m pip install -r scripts/requirements.txt"
        ) from exc

    media = Path(media_path).expanduser().resolve()
    if not media.is_file():
        raise ToolError(f"Media file not found: {media}")
    destination = ensure_dir(output_dir)
    asr = config["asr"]
    model_reference = _resolve_model(
        str(require(asr, "model", "asr")),
        config.get("_config_dir"),
    )
    language_value = language_override or str(require(asr, "language", "asr"))
    language = None if language_value.lower() == "auto" else language_value
    initial_prompt = asr.get("initial_prompt") or None
    model_kwargs = {
        "device": require(asr, "device", "asr"),
        "compute_type": require(asr, "compute_type", "asr"),
    }
    if "cpu_threads" in asr:
        model_kwargs["cpu_threads"] = int(asr["cpu_threads"])
    if "num_workers" in asr:
        model_kwargs["num_workers"] = int(asr["num_workers"])

    log(f"Loading ASR model: {model_reference}")
    model = WhisperModel(model_reference, **model_kwargs)
    log("Transcribing the complete media stream.")
    segment_iterator, info = model.transcribe(
        str(media),
        language=language,
        task="transcribe",
        beam_size=int(require(asr, "beam_size", "asr")),
        vad_filter=bool(require(asr, "vad_filter", "asr")),
        word_timestamps=bool(require(asr, "word_timestamps", "asr")),
        condition_on_previous_text=bool(
            require(asr, "condition_on_previous_text", "asr")
        ),
        initial_prompt=initial_prompt,
    )

    rows: list[dict[str, Any]] = []
    for segment in segment_iterator:
        words = []
        if segment.words:
            for word in segment.words:
                if word.start is None or word.end is None:
                    continue
                words.append(
                    {
                        "start": round(float(word.start), 3),
                        "end": round(float(word.end), 3),
                        "word": word.word,
                        "probability": round(float(word.probability), 5)
                        if word.probability is not None
                        else None,
                    }
                )
        text = str(segment.text or "").strip()
        rows.append(
            {
                "id": len(rows) + 1,
                "start": round(float(segment.start), 3),
                "end": round(float(segment.end), 3),
                "text": text,
                "avg_logprob": round(float(segment.avg_logprob), 5)
                if segment.avg_logprob is not None
                else None,
                "no_speech_prob": round(float(segment.no_speech_prob), 5)
                if segment.no_speech_prob is not None
                else None,
                "words": words,
            }
        )
        if len(rows) % 20 == 0:
            log(f"Transcribed {len(rows)} segments.")

    if not rows:
        raise ToolError("ASR returned no speech segments; do not invent a transcript.")
    detected_language = getattr(info, "language", None) or language
    language_probability = getattr(info, "language_probability", None)
    result = {
        "media_path": str(media),
        "model": model_reference,
        "task": "transcribe",
        "language": detected_language,
        "language_probability": round(float(language_probability), 5)
        if language_probability is not None
        else None,
        "duration_seconds": round(float(getattr(info, "duration", 0.0) or 0.0), 3),
        "duration_after_vad_seconds": round(
            float(getattr(info, "duration_after_vad", 0.0) or 0.0), 3
        ),
        "segment_count": len(rows),
        "segments": rows,
    }
    json_path = destination / config["paths"]["transcript_json"]
    text_path = destination / config["paths"]["transcript_text"]
    write_json(json_path, result)
    text_lines = [
        f"language: {detected_language}",
        f"duration_seconds: {result['duration_seconds']}",
        f"segments: {result['segment_count']}",
        "",
    ]
    for row in rows:
        text_lines.append(
            f"[{format_timestamp(row['start'])}-{format_timestamp(row['end'])}] {row['text']}"
        )
    write_text(text_path, "\n".join(text_lines))
    log(f"detected language: {detected_language}")
    log(f"transcript: {json_path}")
    log(f"transcript text: {text_path}")
    return json_path, text_path
