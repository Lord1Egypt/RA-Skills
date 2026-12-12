"""Size-bounded JSON protocol for the local named-pipe transport."""

from __future__ import annotations

import json
from typing import Any

MAX_MESSAGE_BYTES = 2 * 1024 * 1024


class ProtocolError(ValueError):
    """Raised when a pipe message is malformed or exceeds the limit."""


def encode_message(message: dict[str, Any]) -> bytes:
    if not isinstance(message, dict):
        raise ProtocolError("消息必须是 JSON 对象")
    try:
        payload = json.dumps(message, ensure_ascii=False, separators=(",", ":")).encode(
            "utf-8"
        )
    except (TypeError, ValueError) as exc:
        raise ProtocolError("消息包含无法序列化的值") from exc
    if len(payload) > MAX_MESSAGE_BYTES:
        raise ProtocolError("消息超过 2 MiB 限制")
    return payload


def decode_message(payload: bytes) -> dict[str, Any]:
    if len(payload) > MAX_MESSAGE_BYTES:
        raise ProtocolError("消息超过 2 MiB 限制")
    try:
        message = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ProtocolError("消息不是有效的 UTF-8 JSON") from exc
    if not isinstance(message, dict):
        raise ProtocolError("消息必须是 JSON 对象")
    return message


def send_message(connection: Any, message: dict[str, Any]) -> None:
    connection.send_bytes(encode_message(message))


def receive_message(connection: Any) -> dict[str, Any]:
    try:
        payload = connection.recv_bytes(MAX_MESSAGE_BYTES)
    except OSError as exc:
        raise ProtocolError("消息超过 2 MiB 限制或连接已损坏") from exc
    return decode_message(payload)
