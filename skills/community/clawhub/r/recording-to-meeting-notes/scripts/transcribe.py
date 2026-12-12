#!/usr/bin/env python3
"""Transcribe a recording, or import an existing transcript, into one JSON format.

Output (--out transcript.json):
  {"engine": "...", "model": "...", "durationMs": 3600000,
   "segments": [{"startMs": 0, "endMs": 4200, "speaker": "1", "text": "..."}]}
plus a compact reading copy next to it (transcript.compact.txt): one line per speaker turn,
"[H:MM:SS]講者1：...", backchannels such as 嗯、對 removed. Read the compact copy when writing.

Engines (--engine auto picks the first that is available, in this order):
  soniox   SONIOX_API_KEY   speaker diarization, best for Mandarin mixed with English
  gemini   GEMINI_API_KEY   speakers labelled A/B/C by the model, 15-minute windows
  openai   OPENAI_API_KEY   whisper-1, timestamps but no speakers, 25 MB limit (split with ffmpeg)
  whisper  local faster-whisper (pip install faster-whisper), free and offline, no speakers

Import (--import FILE): .srt, .vtt, .txt exports from Zoom / Teams / Meet / Otter / Parley, or a
JSON file already in the format above. No audio is uploaded.

Only the Python 3 standard library is required. ffprobe / ffmpeg are used when present.
Optional: pip install opencc-python-reimplemented, to convert Simplified output to Taiwan Traditional.
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

# ───────────────────────── common helpers ─────────────────────────


def fmt_ts(ms: int | float | None) -> str:
    s = int((ms or 0) // 1000)
    return f"{s // 3600}:{(s % 3600) // 60:02d}:{s % 60:02d}"


def parse_ts(text: str) -> int | None:
    """'1:02:03', '02:03', '00:01:02,500', '00:01:02.5' -> milliseconds."""
    m = re.match(r"^\s*(?:(\d{1,2}):)?(\d{1,2}):(\d{2})(?:[.,](\d{1,3}))?\s*$", text)
    if not m:
        return None
    h, mi, se = int(m.group(1) or 0), int(m.group(2)), int(m.group(3))
    frac = int((m.group(4) or "0").ljust(3, "0"))
    return ((h * 60 + mi) * 60 + se) * 1000 + frac


def log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def die(msg: str, code: int = 1) -> None:
    log(f"錯誤：{msg}")
    sys.exit(code)


def split_list(value: str | None) -> list[str]:
    if not value:
        return []
    out: list[str] = []
    for part in re.split(r"[,，、;\n]", value):
        p = part.strip()
        if p and len(p) <= 60 and p not in out:
            out.append(p)
    return out


def parse_name_map(value: str | None) -> dict[str, str]:
    """'1=方方, 2=念誠' -> {'1': '方方', '2': '念誠'}"""
    out: dict[str, str] = {}
    for part in re.split(r"[,，、\n]", value or ""):
        m = re.match(r"^\s*([A-Za-z0-9]{1,4})\s*[=:：]\s*(.{1,40}?)\s*$", part)
        if m:
            out[m.group(1).upper()] = m.group(2)
    return out


def speaker_label(speaker: str | None, names: dict[str, str]) -> str:
    if speaker is None or speaker == "":
        return "講者"
    if speaker.upper() in names:
        return names[speaker.upper()]
    return f"講者{speaker}" if re.fullmatch(r"[A-Za-z0-9]{1,3}", speaker) else speaker


BACKCHANNEL = re.compile(r"[\s，。？！、嗯對哦啊哎耶喔欸呃好,.?!]")


def compact_lines(segments: list[dict], names: dict[str, str]) -> str:
    """Drop one-character backchannels, merge consecutive turns of the same speaker."""
    merged: list[dict] = []
    for s in segments:
        if len(BACKCHANNEL.sub("", s["text"])) <= 1:
            continue
        if merged and merged[-1]["speaker"] == s["speaker"]:
            merged[-1]["text"] += s["text"] if re.match(r"[　-鿿]", s["text"][:1] or "") else " " + s["text"]
            merged[-1]["endMs"] = s["endMs"]
        else:
            merged.append(dict(s))
    return "\n".join(f"[{fmt_ts(s['startMs'])}]{speaker_label(s['speaker'], names)}：{s['text'].strip()}" for s in merged) + "\n"


def tokens_to_segments(tokens: list[dict]) -> list[dict]:
    out: list[dict] = []
    for t in tokens:
        if out and out[-1]["speaker"] == t["speaker"]:
            out[-1]["text"] += t["text"]
            out[-1]["endMs"] = max(out[-1]["endMs"], t["endMs"])
        else:
            out.append({"startMs": t["startMs"], "endMs": t["endMs"], "speaker": t["speaker"], "text": t["text"]})
    for s in out:
        s["text"] = s["text"].strip()
    return [s for s in out if s["text"]]


_SIMPLIFIED_HINT = set("们这说时会为个来对过还没发经们问题东车长门见现关开后应该样边让")


def to_taiwan_traditional(segments: list[dict]) -> list[dict]:
    """Convert with OpenCC (s2twp) when installed; warn when the text looks Simplified and it is not."""
    converter = None
    try:
        import opencc  # type: ignore

        try:
            converter = opencc.OpenCC("s2twp")
        except Exception:
            converter = opencc.OpenCC("s2twp.json")
    except Exception:
        converter = None
    if converter is None:
        sample = "".join(s["text"] for s in segments[:400])
        if sum(ch in _SIMPLIFIED_HINT for ch in sample) >= 5:
            log("提醒：逐字稿看起來是簡體字。pip install opencc-python-reimplemented 後重跑，會自動轉成台灣繁體。")
        return segments
    for s in segments:
        s["text"] = converter.convert(s["text"])
    return segments


def ffprobe_duration_ms(path: Path) -> int | None:
    if not shutil.which("ffprobe"):
        return None
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)],
            capture_output=True, text=True, timeout=120,
        ).stdout.strip()
        return int(float(out) * 1000) if out else None
    except Exception:
        return None


def guess_mime(path: Path) -> str:
    ext = path.suffix.lower()
    table = {".m4a": "audio/mp4", ".mp4": "video/mp4", ".mp3": "audio/mpeg", ".wav": "audio/wav", ".aac": "audio/aac",
             ".ogg": "audio/ogg", ".opus": "audio/ogg", ".flac": "audio/flac", ".webm": "audio/webm", ".mov": "video/quicktime"}
    return table.get(ext) or mimetypes.guess_type(str(path))[0] or "application/octet-stream"


# ───────────────────────── HTTP (stdlib) ─────────────────────────


def http(method: str, url: str, headers: dict | None = None, body: bytes | None = None, timeout: int = 600):
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            return res.status, dict(res.headers), res.read()
    except urllib.error.HTTPError as e:
        detail = e.read()[:500].decode("utf-8", "replace")
        raise RuntimeError(f"{method} {url.split('?')[0]} → HTTP {e.code}：{detail}") from None


def http_json(method: str, url: str, headers: dict | None = None, payload=None, timeout: int = 600):
    h = dict(headers or {})
    body = None
    if payload is not None:
        h["Content-Type"] = "application/json"
        body = json.dumps(payload).encode()
    _, _, raw = http(method, url, h, body, timeout)
    return json.loads(raw) if raw else {}


def multipart(fields: dict[str, str], file_field: str, path: Path, mime: str) -> tuple[bytes, str]:
    boundary = f"----record{uuid.uuid4().hex}"
    parts: list[bytes] = []
    for k, v in fields.items():
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    parts.append(
        f'--{boundary}\r\nContent-Disposition: form-data; name="{file_field}"; filename="{path.name}"\r\n'
        f"Content-Type: {mime}\r\n\r\n".encode()
    )
    parts.append(path.read_bytes())
    parts.append(f"\r\n--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


# ───────────────────────── engines ─────────────────────────


def soniox(audio: Path, opts) -> dict:
    key = os.environ.get("SONIOX_API_KEY") or die("沒有 SONIOX_API_KEY")
    api = "https://api.soniox.com/v1"
    auth = {"Authorization": f"Bearer {key}"}
    model = opts.model or "stt-async-v6"
    log(f"Soniox：上傳 {audio.name}（{audio.stat().st_size / 1e6:.1f} MB）…")
    body, ctype = multipart({}, "file", audio, guess_mime(audio))
    _, _, raw = http("POST", f"{api}/files", {**auth, "Content-Type": ctype}, body, timeout=3600)
    file_id = json.loads(raw)["id"]
    job_id = None
    try:
        general = [{"key": "language", "value": opts.language_note}]
        if opts.topic:
            general.append({"key": "topic", "value": opts.topic[:200]})
        if opts.speakers:
            general.append({"key": "speakers", "value": "、".join(opts.speakers)[:300]})
        context: dict = {"general": general}
        if opts.terms:
            context["terms"] = opts.terms[:200]
        job = http_json("POST", f"{api}/transcriptions", auth, {
            "model": model,
            "file_id": file_id,
            "language_hints": opts.language_hints,
            "enable_speaker_diarization": True,
            "enable_language_identification": True,
            "context": context,
        })
        job_id = job["id"]
        log("Soniox：轉錄中…")
        while True:
            st = http_json("GET", f"{api}/transcriptions/{job_id}", auth)
            if st.get("status") == "completed":
                break
            if st.get("status") == "error":
                die(f"Soniox 轉錄失敗：{st.get('error_message')}")
            time.sleep(5)
        tr = http_json("GET", f"{api}/transcriptions/{job_id}/transcript", auth)
        tokens = [{
            "text": t["text"], "startMs": t["start_ms"], "endMs": t["end_ms"],
            "speaker": None if t.get("speaker") is None else str(t["speaker"]),
        } for t in tr.get("tokens", [])]
        duration = st.get("audio_duration_ms") or max((t["endMs"] for t in tokens), default=0)
        return {"engine": "soniox", "model": model, "durationMs": duration, "segments": tokens_to_segments(tokens)}
    finally:
        if not opts.keep_remote:
            for path in ([f"/transcriptions/{job_id}"] if job_id else []) + [f"/files/{file_id}"]:
                try:
                    http("DELETE", f"{api}{path}", auth)
                except Exception as e:  # cleanup is best effort, but say so
                    log(f"提醒：Soniox 上的 {path} 沒有刪掉（{e}），可以到 Soniox 後台手動刪除。")


GEMINI_BASE = "https://generativelanguage.googleapis.com"
GEMINI_SCHEMA = {
    "type": "OBJECT",
    "properties": {"segments": {"type": "ARRAY", "items": {"type": "OBJECT", "properties": {
        "start": {"type": "STRING", "description": "H:MM:SS from the beginning of the recording"},
        "speaker": {"type": "STRING", "description": "A, B, C … consistent across the recording"},
        "text": {"type": "STRING"},
    }, "required": ["start", "text"]}}},
    "required": ["segments"],
}


def gemini_thinking(model: str) -> dict:
    if model.startswith("gemini-2."):
        return {"thinkingBudget": 0}
    return {"thinkingLevel": "minimal" if "lite" in model else "low"}


def gemini_window_prompt(start_ms: int, end_ms: int, opts) -> str:
    lines = [
        f"請逐字轉錄這段錄音裡從 {fmt_ts(start_ms)} 到 {fmt_ts(end_ms)} 的內容，範圍外的部分不要寫。",
        "每一段的 start 用 H:MM:SS，從錄音開頭算起。講者用 A、B、C 標示，同一個人前後要一致。",
        "中文用台灣繁體中文，英文、人名、產品名照原文。不要摘要、不要潤飾、不要刪掉口語。",
        "聽不清楚的地方寫 [聽不清]，不要猜。",
    ]
    if opts.topic:
        lines.append(f"錄音主題：{opts.topic}")
    if opts.speakers:
        lines.append(f"可能出現的講者：{'、'.join(opts.speakers)}")
    if opts.terms:
        lines.append(f"專有名詞（照這個寫法）：{'、'.join(opts.terms[:120])}")
    return "\n".join(lines)


def gemini(audio: Path, opts) -> dict:
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or die("沒有 GEMINI_API_KEY")
    model = opts.model or "gemini-2.5-flash"
    size = audio.stat().st_size
    mime = guess_mime(audio)
    duration = ffprobe_duration_ms(audio)
    if duration is None:
        log("提醒：找不到 ffprobe，無法知道錄音長度，會一次轉完整段（長錄音可能被截斷）。")
    log(f"Gemini：上傳 {audio.name}（{size / 1e6:.1f} MB）…")
    _, headers, _ = http("POST", f"{GEMINI_BASE}/upload/v1beta/files", {
        "x-goog-api-key": key,
        "X-Goog-Upload-Protocol": "resumable",
        "X-Goog-Upload-Command": "start",
        "X-Goog-Upload-Header-Content-Length": str(size),
        "X-Goog-Upload-Header-Content-Type": mime,
        "Content-Type": "application/json",
    }, json.dumps({"file": {"display_name": f"recording-{uuid.uuid4().hex[:8]}"}}).encode())
    upload_url = {k.lower(): v for k, v in headers.items()}.get("x-goog-upload-url") or die("Gemini 沒有回傳上傳網址")
    chunk = 8 * 1024 * 1024  # multiple of 256 KiB
    info = None
    with audio.open("rb") as f:
        offset = 0
        while True:
            data = f.read(chunk)
            last = offset + len(data) >= size
            _, _, raw = http("POST", upload_url, {
                "Content-Length": str(len(data)),
                "X-Goog-Upload-Offset": str(offset),
                "X-Goog-Upload-Command": "upload, finalize" if last else "upload",
            }, data, timeout=1800)
            offset += len(data)
            if last:
                info = json.loads(raw)["file"]
                break
    name, uri = info["name"], info["uri"]
    try:
        while info.get("state") == "PROCESSING":
            time.sleep(3)
            info = http_json("GET", f"{GEMINI_BASE}/v1beta/{name}", {"x-goog-api-key": key})
        if info.get("state") == "FAILED":
            die("Gemini 無法處理這個音檔")
        window = 15 * 60 * 1000
        total = duration or window
        segments: list[dict] = []
        start = 0
        while start < total:
            end = min(total, start + window) if duration else total
            log(f"Gemini：轉錄 {fmt_ts(start)}–{fmt_ts(end)} …")
            res = None
            for attempt in range(3):
                try:
                    res = http_json("POST", f"{GEMINI_BASE}/v1beta/models/{model}:generateContent", {"x-goog-api-key": key}, {
                        "contents": [{"parts": [{"file_data": {"mime_type": mime, "file_uri": uri}},
                                                {"text": gemini_window_prompt(start, end, opts)}]}],
                        "generationConfig": {"responseMimeType": "application/json", "responseSchema": GEMINI_SCHEMA,
                                             "temperature": 0, "maxOutputTokens": 32768, "thinkingConfig": gemini_thinking(model)},
                    }, timeout=900)
                    break
                except RuntimeError as e:
                    if attempt == 2 or not re.search(r"HTTP (429|500|503)", str(e)):
                        raise
                    time.sleep(10 * (attempt + 1))
            text = "".join(p.get("text", "") for p in res["candidates"][0]["content"]["parts"])
            try:
                items = json.loads(text).get("segments", [])
            except json.JSONDecodeError:
                log(f"提醒：{fmt_ts(start)} 這段的回應不是完整 JSON（可能太長被截斷），這段可能有缺。")
                items = []
            for it in items:
                ms = parse_ts(str(it.get("start", "")))
                if ms is None or ms < start - 30_000 or (duration and ms > end + 30_000):
                    continue
                segments.append({"startMs": ms, "endMs": ms, "speaker": (it.get("speaker") or None), "text": str(it.get("text", "")).strip()})
            start = end
        segments.sort(key=lambda s: s["startMs"])
        for i, s in enumerate(segments):
            s["endMs"] = segments[i + 1]["startMs"] if i + 1 < len(segments) else (duration or s["startMs"] + 5000)
        return {"engine": "gemini", "model": model, "durationMs": duration or (segments[-1]["endMs"] if segments else 0),
                "segments": [s for s in segments if s["text"]]}
    finally:
        if not opts.keep_remote:
            try:
                http("DELETE", f"{GEMINI_BASE}/v1beta/{name}", {"x-goog-api-key": key})
            except Exception as e:
                log(f"提醒：Gemini 上的音檔沒有刪掉（{e}），48 小時後會自動刪除。")


def split_audio(audio: Path, minutes: int, workdir: Path) -> list[tuple[Path, int]]:
    """Split into mono 16 kHz mp3 chunks with ffmpeg. Returns (path, offset_ms)."""
    if not shutil.which("ffmpeg"):
        die("需要 ffmpeg 才能把長錄音切段（OpenAI 一次最多 25 MB）。")
    pattern = workdir / "chunk-%03d.mp3"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(audio), "-ac", "1", "-ar", "16000", "-b:a", "48k",
                    "-f", "segment", "-segment_time", str(minutes * 60), "-reset_timestamps", "1", str(pattern)], check=True)
    chunks = sorted(workdir.glob("chunk-*.mp3"))
    out, offset = [], 0
    for c in chunks:
        out.append((c, offset))
        offset += ffprobe_duration_ms(c) or minutes * 60_000
    return out


def openai(audio: Path, opts) -> dict:
    key = os.environ.get("OPENAI_API_KEY") or die("沒有 OPENAI_API_KEY")
    model = opts.model or "whisper-1"
    segments: list[dict] = []
    with tempfile.TemporaryDirectory() as tmp:
        parts = [(audio, 0)] if audio.stat().st_size < 24 * 1024 * 1024 else split_audio(audio, 10, Path(tmp))
        prompt = "以下是台灣繁體中文的錄音，夾雜英文。" + ("、".join(opts.terms[:60]) if opts.terms else "")
        for path, offset in parts:
            log(f"OpenAI：轉錄 {fmt_ts(offset)} 起的片段 …")
            fields = {"model": model, "response_format": "verbose_json", "timestamp_granularities[]": "segment", "prompt": prompt[:800]}
            if opts.language_hints and opts.language_hints[0] in ("zh", "en", "ja"):
                fields["language"] = opts.language_hints[0]
            body, ctype = multipart(fields, "file", path, guess_mime(path))
            _, _, raw = http("POST", "https://api.openai.com/v1/audio/transcriptions",
                             {"Authorization": f"Bearer {key}", "Content-Type": ctype}, body, timeout=1800)
            res = json.loads(raw)
            if "segments" not in res:
                die(f"{model} 沒有回傳時間戳。請用 whisper-1（--model whisper-1）。")
            for s in res["segments"]:
                segments.append({"startMs": offset + int(s["start"] * 1000), "endMs": offset + int(s["end"] * 1000),
                                 "speaker": None, "text": s["text"].strip()})
    duration = ffprobe_duration_ms(audio) or (segments[-1]["endMs"] if segments else 0)
    return {"engine": "openai", "model": model, "durationMs": duration, "segments": [s for s in segments if s["text"]]}


def whisper_local(audio: Path, opts) -> dict:
    try:
        from faster_whisper import WhisperModel  # type: ignore
    except ImportError:
        die("沒有安裝 faster-whisper。pip install faster-whisper 後重跑，或改用有金鑰的引擎。")
    model_name = opts.model or "large-v3"
    log(f"faster-whisper：載入 {model_name}（第一次會下載模型）…")
    model = WhisperModel(model_name, device="auto", compute_type="auto")
    prompt = "以下是台灣繁體中文的錄音，夾雜英文。" + ("、".join(opts.terms[:60]) if opts.terms else "")
    lang = opts.language_hints[0] if opts.language_hints else None
    it, info = model.transcribe(str(audio), language=lang, initial_prompt=prompt, vad_filter=True)
    segments = [{"startMs": int(s.start * 1000), "endMs": int(s.end * 1000), "speaker": None, "text": s.text.strip()} for s in it]
    return {"engine": "whisper", "model": model_name, "durationMs": int(info.duration * 1000), "segments": [s for s in segments if s["text"]]}


def pick_engine() -> str:
    if os.environ.get("SONIOX_API_KEY"):
        return "soniox"
    if os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"):
        return "gemini"
    if os.environ.get("OPENAI_API_KEY"):
        return "openai"
    try:
        import faster_whisper  # type: ignore  # noqa: F401
        return "whisper"
    except ImportError:
        die("找不到可用的轉錄引擎。設定 SONIOX_API_KEY、GEMINI_API_KEY 或 OPENAI_API_KEY 其中一個，"
            "或 pip install faster-whisper 用本機轉錄。也可以用 --import 匯入現成的逐字稿或字幕檔。")
    return ""


# ───────────────────────── import ─────────────────────────

SPEAKER_PREFIX = re.compile(r"^\s*([^\s:：\[\]（）()，。,.!?！？]{1,16}(?: [^\s:：\[\]，。,.]{1,16})?)\s*(?:：|:\s)\s*(.+)$")


def split_speaker(text: str) -> tuple[str | None, str]:
    """VTT voice tags only: '<v Ann>hello' -> ('Ann', 'hello'). Name prefixes are handled by assign_speakers."""
    m = re.match(r"^<v(?:\.[^ >]+)?\s+([^>]+)>(.*?)(?:</v>)?$", text.strip())
    if m:
        return m.group(1).strip(), m.group(2).strip()
    return None, text.strip()


def assign_speakers(segs: list[dict]) -> list[dict]:
    """'方方：你好' / 'Ann Lee: hello' -> speaker + text. A prefix counts as a name only when it repeats,
    or when most lines start with one, so a sentence such as '重點是：…' is not mistaken for a speaker."""
    found = []
    for s in segs:
        m = SPEAKER_PREFIX.match(s["text"]) if s["speaker"] is None else None
        found.append((m.group(1).strip(), m.group(2).strip()) if m and not re.fullmatch(r"https?", m.group(1)) else None)
    hits = [f for f in found if f]
    counts: dict[str, int] = {}
    for name, _ in hits:
        counts[name] = counts.get(name, 0) + 1
    most = len(hits) >= 0.5 * max(1, sum(1 for s in segs if s["speaker"] is None))
    for s, f in zip(segs, found):
        if f and (counts[f[0]] >= 2 or most):
            s["speaker"], s["text"] = f
    return segs


def import_cues(text: str) -> list[dict]:
    """SRT / VTT."""
    segs: list[dict] = []
    blocks = re.split(r"\n\s*\n", text.replace("\r\n", "\n").replace("﻿", ""))
    arrow = re.compile(r"((?:\d{1,2}:)?\d{1,2}:\d{2}[.,]\d{1,3})\s*-->\s*((?:\d{1,2}:)?\d{1,2}:\d{2}[.,]\d{1,3})")
    for b in blocks:
        lines = [ln for ln in b.strip().split("\n") if ln.strip()]
        for i, ln in enumerate(lines):
            m = arrow.search(ln)
            if m:
                body = " ".join(re.sub(r"<(?!v[ .])[^>]+>", "", x).strip() for x in lines[i + 1:]).strip()
                if body:
                    spk, body = split_speaker(body)
                    segs.append({"startMs": parse_ts(m.group(1)), "endMs": parse_ts(m.group(2)), "speaker": spk, "text": body})
                break
    return segs


def import_txt(text: str) -> list[dict]:
    """'[0:01:02] 方方：…', '00:01:02 方方: …', Otter-style 'Name  0:03' header + text, or plain paragraphs."""
    lines = text.replace("\r\n", "\n").replace("﻿", "").split("\n")
    segs: list[dict] = []
    inline = re.compile(r"^\s*[\[(]?((?:\d{1,2}:)?\d{1,2}:\d{2})[\])]?\s*[-–]?\s*(.*)$")
    header = re.compile(r"^\s*(.{1,40}?)\s{1,}[\[(]?((?:\d{1,2}:)?\d{1,2}:\d{2})[\])]?\s*$")
    pending: dict | None = None
    for ln in lines:
        if not ln.strip():
            continue
        m = inline.match(ln)
        if m and m.group(2).strip():
            segs.append({"startMs": parse_ts(m.group(1)), "endMs": None, "speaker": None, "text": m.group(2).strip()})
            pending = None
            continue
        h = header.match(ln)
        if h or (m and not m.group(2).strip()):
            pending = {"startMs": parse_ts(h.group(2) if h else m.group(1)), "endMs": None,
                       "speaker": h.group(1).strip() if h else None, "text": ""}
            segs.append(pending)
            continue
        if pending is not None:
            pending["text"] = (pending["text"] + " " + ln.strip()).strip()
        else:
            segs.append({"startMs": None, "endMs": None, "speaker": None, "text": ln.strip()})
    segs = [s for s in segs if s["text"]]
    if segs and all(s["startMs"] is None for s in segs):
        log("提醒：這份文字檔沒有時間戳。紀錄裡的時間會是空的，章節時間請從內容判斷或省略。")
    for i, s in enumerate(segs):
        if s["startMs"] is None:
            s["startMs"] = segs[i - 1]["startMs"] if i else 0
    for i, s in enumerate(segs):
        s["endMs"] = segs[i + 1]["startMs"] if i + 1 < len(segs) else s["startMs"]
    return segs


def import_file(path: Path) -> dict:
    raw = path.read_text(encoding="utf-8", errors="replace")
    ext = path.suffix.lower()
    if ext == ".json":
        data = json.loads(raw)
        if isinstance(data, dict) and isinstance(data.get("segments"), list):
            segs = [{"startMs": int(s.get("startMs", 0) or 0), "endMs": int(s.get("endMs", 0) or 0),
                     "speaker": None if s.get("speaker") is None else str(s.get("speaker")), "text": str(s.get("text", "")).strip()}
                    for s in data["segments"]]
            dur = int(data.get("durationMs") or max((s["endMs"] for s in segs), default=0))
            return {"engine": data.get("engine", "import"), "model": data.get("model", path.name), "durationMs": dur, "segments": segs}
        die("JSON 檔要有 segments 陣列（startMs、endMs、speaker、text）。")
    segs = assign_speakers(import_cues(raw) if ext in (".srt", ".vtt") or "-->" in raw[:2000] else import_txt(raw))
    if not segs:
        die(f"{path.name} 裡讀不到任何內容。")
    dur = max((s["endMs"] or 0 for s in segs), default=0)
    return {"engine": "import", "model": path.name, "durationMs": dur, "segments": segs}


# ───────────────────────── main ─────────────────────────


def main() -> None:
    ap = argparse.ArgumentParser(description="轉錄錄音或匯入逐字稿，輸出 transcript.json 和精簡版 transcript.compact.txt。")
    ap.add_argument("audio", nargs="?", help="錄音檔（mp3、m4a、wav、mp4…）")
    ap.add_argument("--import", dest="import_file", help="匯入現成的逐字稿：.srt、.vtt、.txt 或 .json")
    ap.add_argument("--engine", default="auto", choices=["auto", "soniox", "gemini", "openai", "whisper"])
    ap.add_argument("--model", help="指定引擎的模型（預設 soniox=stt-async-v6、gemini=gemini-2.5-flash、openai=whisper-1、whisper=large-v3）")
    ap.add_argument("--terms", help="專有名詞，逗號或頓號分隔，會送給轉錄引擎當提示")
    ap.add_argument("--speakers", help="可能出現的講者名字，逗號分隔")
    ap.add_argument("--topic", help="一句話說這場錄音在談什麼")
    ap.add_argument("--languages", default="zh,en", help="語言提示，預設 zh,en")
    ap.add_argument("--names", help="講者標籤對應，例如 \"1=方方,2=念誠\"，只影響精簡版的顯示")
    ap.add_argument("--keep-remote", action="store_true", help="不要刪除上傳到轉錄服務的音檔")
    ap.add_argument("--out", default="record-work/transcript.json")
    opts = ap.parse_args()

    if not opts.audio and not opts.import_file:
        ap.error("請給錄音檔，或用 --import 匯入逐字稿")
    opts.terms = split_list(opts.terms)
    opts.speakers = split_list(opts.speakers)
    opts.language_hints = [x.strip() for x in opts.languages.split(",") if x.strip()]
    opts.language_note = "台灣中文夾雜英文" if "zh" in opts.language_hints else "、".join(opts.language_hints)

    if opts.import_file:
        src = Path(opts.import_file)
        if not src.is_file():
            die(f"找不到 {src}")
        result = import_file(src)
    else:
        audio = Path(opts.audio)
        if not audio.is_file():
            die(f"找不到 {audio}")
        engine = pick_engine() if opts.engine == "auto" else opts.engine
        log(f"使用引擎：{engine}")
        result = {"soniox": soniox, "gemini": gemini, "openai": openai, "whisper": whisper_local}[engine](audio, opts)

    result["segments"] = to_taiwan_traditional(result["segments"])
    out = Path(opts.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    compact = out.with_name(out.stem + ".compact.txt")
    compact.write_text(compact_lines(result["segments"], parse_name_map(opts.names)), encoding="utf-8")
    speakers = sorted({s["speaker"] for s in result["segments"] if s["speaker"]})
    log(f"完成：{out}（{len(result['segments'])} 段，長度 {fmt_ts(result['durationMs'])}，"
        f"講者標籤 {len(speakers)} 個）")
    log(f"精簡版：{compact}（{compact.stat().st_size // 3} 字左右）")


if __name__ == "__main__":
    main()
