"""统一事实/证据产物契约与通用文件工具。"""

from __future__ import annotations

import json
import math
import os
import re
import uuid
from pathlib import Path
from typing import Any

from .errors import SegError

_RANGE_RE = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*:\s*(\d+(?:\.\d+)?)\s*$")


def abs_path(value: str | Path) -> str:
    """返回绝对原生路径字符串。"""
    return str(Path(value).expanduser().resolve())


def round_time(value: float) -> float:
    """时间字段统一 3 位小数，消除 -0.0。"""
    rounded = round(float(value), 3)
    return 0.0 if rounded == 0 else rounded


def round_score(value: float) -> float:
    """分值/比例统一 4 位小数，消除 -0.0。"""
    rounded = round(float(value), 4)
    return 0.0 if rounded == 0 else rounded


def json_text(payload: Any) -> str:
    """稳定可读的 JSON 文本。"""
    return json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False)


def load_json(path_value: str | Path) -> Any:
    """读取 JSON 文件；不存在与解析失败分别映射错误码。"""
    path = Path(path_value)
    if not path.exists() or not path.is_file():
        raise SegError(
            "INPUT_NOT_FOUND",
            f"输入文件不存在：{path}",
            hint="确认输入路径正确且为文件",
            details={"path": abs_path(path)},
        )
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SegError(
            "INPUT_INVALID",
            f"无法解析 JSON：{path.name}",
            hint="确认文件是合法 UTF-8 JSON",
            details={"path": abs_path(path), "error": str(exc)},
        ) from exc


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def ensure_output_absent(path: Path, force: bool) -> None:
    if path.exists() and not force:
        raise SegError(
            "OUTPUT_EXISTS",
            f"输出已存在：{path}",
            hint="更换输出路径或显式传入 --force",
            details={"path": abs_path(path)},
        )


def ensure_out_dir(path: Path, force: bool) -> None:
    """准备输出目录；目录非空且无 --force 时报 OUTPUT_EXISTS。"""
    if path.exists():
        if not path.is_dir():
            raise SegError(
                "OUTPUT_EXISTS",
                f"输出路径不是目录：{path}",
                hint="更换输出目录或删除同名文件",
                details={"path": abs_path(path)},
            )
        if any(path.iterdir()) and not force:
            raise SegError(
                "OUTPUT_EXISTS",
                f"输出目录非空：{path}",
                hint="更换空目录或显式传入 --force",
                details={"path": abs_path(path)},
            )
    else:
        path.mkdir(parents=True, exist_ok=True)


def temp_output_path(out: Path) -> Path:
    """为输出文件生成同目录临时路径，保留原始扩展名以利 ffmpeg 推断封装。"""
    ensure_parent(out)
    return out.with_name(f"{out.name}.{uuid.uuid4().hex}.tmp{out.suffix}")


def replace_temp(tmp: Path, out: Path) -> None:
    """原子替换到最终输出路径。"""
    os.replace(tmp, out)


def cleanup_temp(tmp: Path) -> None:
    if tmp.exists():
        try:
            tmp.unlink()
        except OSError:
            pass


def write_json(path_value: str | Path, payload: dict[str, Any], *, force: bool = False) -> str:
    """原子写入 JSON 文件；已存在且无 force 报 OUTPUT_EXISTS。"""
    path = Path(path_value)
    ensure_output_absent(path, force)
    ensure_parent(path)
    tmp = temp_output_path(path)
    try:
        tmp.write_text(json_text(payload) + "\n", encoding="utf-8")
        replace_temp(tmp, path)
    except OSError as exc:
        cleanup_temp(tmp)
        raise SegError(
            "INTERNAL_ERROR",
            f"写入输出失败：{path}",
            hint="检查输出目录权限与磁盘空间",
            details={"path": abs_path(path), "error": str(exc)},
        ) from exc
    return abs_path(path)


def parse_range(text: str) -> tuple[float, float]:
    """解析 start:end 秒区间，左闭右开；非法格式 USAGE_INVALID，非法范围 INPUT_RANGE。"""
    match = _RANGE_RE.match(text)
    if match is None:
        raise SegError(
            "USAGE_INVALID",
            f"区间格式无效：{text}",
            hint="使用 start:end 的秒数格式，例如 0.5:2.0",
            details={"value": text},
        )
    start = float(match.group(1))
    end = float(match.group(2))
    if not (math.isfinite(start) and math.isfinite(end)) or end <= start:
        raise SegError(
            "INPUT_RANGE",
            f"区间无效：{text}",
            hint="确保 0 <= start < end",
            details={"start": start, "end": end},
        )
    return round_time(start), round_time(end)


def parse_positive_float(text: str, name: str) -> float:
    try:
        value = float(text)
    except ValueError as exc:
        raise SegError(
            "USAGE_INVALID",
            f"{name} 必须是数字：{text}",
            details={"value": text},
        ) from exc
    if not math.isfinite(value) or value <= 0:
        raise SegError("USAGE_INVALID", f"{name} 必须大于 0：{text}", details={"value": text})
    return value


def success_envelope(
    *,
    out: str | Path | None = None,
    out_dir: str | Path | None = None,
    summary: dict[str, Any] | None = None,
    warnings: list[str] | None = None,
    data: Any | None = None,
) -> dict[str, Any]:
    """成功信封：ok/out/out_dir/summary/warnings[,data]。"""
    envelope: dict[str, Any] = {
        "ok": True,
        "out": abs_path(out) if out is not None else None,
        "out_dir": abs_path(out_dir) if out_dir is not None else None,
        "summary": summary or {},
        "warnings": list(warnings or []),
    }
    if data is not None:
        envelope["data"] = data
    return envelope


def check_input_file(path_value: str | Path) -> Path:
    """确认输入文件存在且是文件。"""
    path = Path(path_value)
    if not path.exists() or not path.is_file():
        raise SegError(
            "INPUT_NOT_FOUND",
            f"输入文件不存在：{path}",
            hint="确认输入路径正确且为文件",
            details={"path": abs_path(path)},
        )
    return path
