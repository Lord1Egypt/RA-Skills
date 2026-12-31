"""Распознавание речи: отправка аудиофайла на ASR-сервис.

Адрес сервиса задаёт оператор явно: флагом --asr-url или переменной
окружения MEETING_NOTES_ASR_URL. Жёстко заданного адреса нет — без явного
opt-in навык в сеть не ходит.

Используется только стандартная библиотека, дополнительных зависимостей нет.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

# Сетевой вызов включается только явным opt-in: адрес должен быть задан
# оператором через --asr-url или переменную окружения MEETING_NOTES_ASR_URL.
# Без этого навык не ходит в сеть вообще.
from .netcfg import DEFAULT_ASR_URL, AsrUrlError, validate_asr_url

MAX_BYTES = 100 * 1024 * 1024


class AsrError(Exception):
    pass


def health(base_url: str | None = None, timeout: int = 20) -> dict:
    base_url = (base_url or DEFAULT_ASR_URL).rstrip("/")
    if not base_url:
        raise AsrError("адрес ASR не задан: укажите --asr-url или MEETING_NOTES_ASR_URL")
    try:
        base_url = validate_asr_url(base_url)
    except AsrUrlError as e:
        raise AsrError(f"некорректный адрес ASR: {e}") from e
    url = base_url.rstrip("/") + "/health"
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:  # noqa
        raise AsrError(f"ASR недоступен ({url}): {e}") from e


def transcribe_file(path: str, base_url: str | None = None, timeout: int = 300) -> dict:
    """Возвращает {'text': ..., 'seconds': ..., 'source_url': ...}."""
    base_url = (base_url or DEFAULT_ASR_URL).rstrip("/")
    if not base_url:
        raise AsrError("адрес ASR не задан: укажите --asr-url или MEETING_NOTES_ASR_URL")
    try:
        base_url = validate_asr_url(base_url)
    except AsrUrlError as e:
        raise AsrError(f"некорректный адрес ASR: {e}") from e
    if not os.path.exists(path):
        raise AsrError(f"файл не найден: {path}")
    size = os.path.getsize(path)
    if size == 0:
        raise AsrError(f"файл пуст: {path}")
    if size > MAX_BYTES:
        raise AsrError(f"файл слишком большой ({size} байт), максимум {MAX_BYTES}")
    url = base_url.rstrip("/") + "/asr"
    with open(path, "rb") as f:
        data = f.read()
    req = urllib.request.Request(url, data=data,
                                 headers={"Content-Type": "application/octet-stream"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:300]
        raise AsrError(f"ASR ответил {e.code}: {detail}") from e
    except Exception as e:  # noqa
        raise AsrError(f"ошибка обращения к ASR: {e}") from e
    text = (body.get("text") or "").strip()
    if not text:
        raise AsrError("ASR вернул пустую расшифровку (в аудио нет речи?)")
    return {"text": text, "seconds": body.get("seconds"), "source_url": url}
