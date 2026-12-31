"""Конфигурация окружения навыка.

Единственное место, где читается переменная окружения MEETING_NOTES_ASR_URL.
Значение используется только как адрес ASR-сервиса: оно проверяется на
схему http/https и не может содержать логин, пароль или другой секрет.
"""
from __future__ import annotations

import os
from urllib.parse import urlparse

# Сетевой вызов включается только явным opt-in: адрес должен быть задан
# оператором через --asr-url или переменную окружения MEETING_NOTES_ASR_URL.
# Без этого навык не ходит в сеть вообще.
DEFAULT_ASR_URL = os.environ.get("MEETING_NOTES_ASR_URL", "").rstrip("/")


class AsrUrlError(ValueError):
    """Адрес ASR не прошёл проверку."""


def validate_asr_url(url: str) -> str:
    """Проверяет адрес ASR и возвращает его без слеша на конце."""
    url = (url or "").strip().rstrip("/")
    if not url:
        raise AsrUrlError("адрес ASR не задан")
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise AsrUrlError(f"недопустимая схема адреса ASR: {parsed.scheme!r} (нужна http или https)")
    if not parsed.netloc:
        raise AsrUrlError("в адресе ASR нет хоста")
    if parsed.username or parsed.password:
        raise AsrUrlError("адрес ASR не должен содержать логин или пароль")
    return url
