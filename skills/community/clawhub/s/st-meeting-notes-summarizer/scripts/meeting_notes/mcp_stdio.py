"""MCP-сервер конспекта встреч (stdio), без внешних зависимостей.

Реализован протокол MCP (JSON-RPC 2.0) вручную: initialize, tools/list,
tools/call. Работает на чистом Python 3.9+ без установки пакетов.

Запуск:  python3 -m meeting_notes.mcp_stdio
"""
from __future__ import annotations

import json
import os
import sys

from . import asr as asr_mod
from .core import extract
from .render import render_markdown

PROTOCOL_VERSION = "2024-11-05"

TOOLS = [
    {
        "name": "extract_meeting",
        "description": ("Разбирает русский транскрипт встречи на решения, задачи "
                        "(ответственный + срок), риски и открытые вопросы. "
                        "Неизвестные поля остаются пустыми — ничего не додумывается."),
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Транскрипт встречи на русском"},
                "source": {"type": "string", "description": "Метка источника (файл, встреча)"},
            },
            "required": ["text"],
        },
    },
    {
        "name": "meeting_notes_markdown",
        "description": "Возвращает готовый конспект встречи в Markdown.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string"},
                "source": {"type": "string"},
            },
            "required": ["text"],
        },
    },
    {
        "name": "transcribe_audio",
        "description": ("Распознаёт русскую речь в аудиофайле (ogg/mp3/m4a/wav) через "
                        "ASR-сервис и возвращает текст."),
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Путь к аудиофайлу"},
                "asr_url": {"type": "string", "description": "Адрес ASR-сервиса"},
            },
            "required": ["path"],
        },
    },
    {
        "name": "meeting_notes_from_audio",
        "description": "Полный конвейер: аудиофайл -> расшифровка -> Markdown + JSON конспекта.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string"},
                "asr_url": {"type": "string"},
            },
            "required": ["path"],
        },
    },
]


def _result(payload: dict) -> dict:
    return {
        "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False, indent=2)}],
        "isError": False,
    }


def _call_tool(name: str, args: dict) -> dict:
    if name == "extract_meeting":
        data = extract(args.get("text", ""), source=args.get("source", "text"))
        return _result(data)
    if name == "meeting_notes_markdown":
        data = extract(args.get("text", ""), source=args.get("source", "text"))
        return _result({"markdown": render_markdown(data, transcript=args.get("text", ""))})
    if name == "transcribe_audio":
        r = asr_mod.transcribe_file(args["path"], base_url=args.get("asr_url", asr_mod.DEFAULT_ASR_URL))
        return _result(r)
    if name == "meeting_notes_from_audio":
        r = asr_mod.transcribe_file(args["path"], base_url=args.get("asr_url", asr_mod.DEFAULT_ASR_URL))
        data = extract(r["text"], source=f"audio:{args['path']}")
        return _result({"markdown": render_markdown(data, transcript=r["text"]), "data": data,
                        "transcript": r["text"]})
    raise ValueError("неизвестный инструмент: " + name)


def handle(msg: dict) -> dict | None:
    method = msg.get("method")
    mid = msg.get("id")
    if method == "initialize":
        result = {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "meeting-notes-spru", "version": "0.1.6"},
        }
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        params = msg.get("params") or {}
        try:
            result = _call_tool(params.get("name", ""), params.get("arguments") or {})
        except Exception as e:  # noqa
            result = {"content": [{"type": "text", "text": "Ошибка: " + str(e)}], "isError": True}
    elif method == "ping":
        result = {}
    elif method and method.startswith("notifications/"):
        return None
    else:
        if mid is None:
            return None
        return {"jsonrpc": "2.0", "id": mid,
                "error": {"code": -32601, "message": "method not found: " + str(method)}}
    if mid is None:
        return None
    return {"jsonrpc": "2.0", "id": mid, "result": result}


def main() -> int:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        resp = handle(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
