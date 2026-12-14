from __future__ import annotations

import json
import os
import re
import tempfile
import time
from pathlib import Path
from typing import Any


class ToolError(RuntimeError):
    """A user-facing failure that should stop the current operation."""


def load_config(path: str | os.PathLike[str]) -> tuple[dict[str, Any], Path]:
    config_path = Path(path).expanduser().resolve()
    if not config_path.is_file():
        raise ToolError(f"Config file not found: {config_path}")
    try:
        with config_path.open("r", encoding="utf-8") as handle:
            config = json.load(handle)
    except json.JSONDecodeError as exc:
        raise ToolError(f"Invalid JSON in {config_path}: {exc}") from exc

    required = ("output_root", "paths", "browser", "asr", "frames", "report")
    missing = [key for key in required if key not in config]
    if missing:
        raise ToolError(f"Config is missing required keys: {', '.join(missing)}")

    output_root = Path(config["output_root"]).expanduser()
    if not output_root.is_absolute():
        output_root = (config_path.parent / output_root).resolve()
    config["output_root"] = str(output_root)
    config["_config_dir"] = str(config_path.parent)
    return config, config_path.parent


def require(mapping: dict[str, Any], key: str, context: str) -> Any:
    if key not in mapping:
        raise ToolError(f"Missing '{key}' in config section '{context}'")
    return mapping[key]


def ensure_dir(path: str | os.PathLike[str]) -> Path:
    result = Path(path)
    result.mkdir(parents=True, exist_ok=True)
    return result


def write_json(path: str | os.PathLike[str], data: Any) -> Path:
    destination = Path(path)
    ensure_dir(destination.parent)
    temporary = destination.with_name(destination.name + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    os.replace(temporary, destination)
    return destination


def read_json(path: str | os.PathLike[str]) -> Any:
    with Path(path).open("r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def write_text(path: str | os.PathLike[str], text: str) -> Path:
    destination = Path(path)
    ensure_dir(destination.parent)
    temporary = destination.with_name(destination.name + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
        if not text.endswith("\n"):
            handle.write("\n")
    os.replace(temporary, destination)
    return destination


def safe_component(value: str, fallback: str, max_length: int = 72) -> str:
    value = re.sub(r"[\x00-\x1f<>:\"/\\|?*]+", " ", value)
    value = re.sub(r"\s+", " ", value).strip(" .")
    if not value:
        value = fallback
    if len(value) > max_length:
        value = value[:max_length].rstrip(" .")
    return value or fallback


def format_timestamp(seconds: float, always_hours: bool = False) -> str:
    total = max(0, int(round(float(seconds))))
    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours or always_hours:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def create_temp_profile() -> Path:
    return Path(tempfile.mkdtemp(prefix="video-public-browser-"))


def log(message: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {message}", flush=True)
