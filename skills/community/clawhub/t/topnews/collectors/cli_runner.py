# -*- coding: utf-8 -*-
"""CLI 子进程封装：westock CLI 的异步调用与
Markdown 表格解析与数据日期提取。

说明：
- westock CLI 输出为结构化 Markdown 表格（官方未提供 JSON 输出），
  本模块以轻量解析器读取，仅供 topnews 程序内部消费。
- 子进程调用通过 run_in_executor 包装同步 subprocess，
  避免 Windows 非主线程事件循环的 Proactor 兼容性问题。
"""
from __future__ import annotations

import asyncio
import logging
import os
import re
import shutil
import subprocess
from functools import partial
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

CLI_TIMEOUT = 40.0  # 单条 CLI 命令超时（秒）

# 已知安装位置兜底（PATH 找不到时使用）
_FALLBACK_PATHS = {
    "westock": [
        os.path.expanduser("~/.local/bin/westock"),
        os.path.expanduser("~/.local/bin/westock.exe"),
    ],
}


def resolve_cli(name: str) -> Optional[str]:
    """解析 CLI 可执行文件：先查 PATH，再查已知安装位置。"""
    found = shutil.which(name)
    if found:
        return found
    for candidate in _FALLBACK_PATHS.get(name, []):
        if os.path.isfile(candidate):
            return candidate
    return None


def _run_sync(args: List[str], timeout: float) -> subprocess.CompletedProcess:
    return subprocess.run(
        args,
        capture_output=True,
        timeout=timeout,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


async def run_cli(args: List[str], timeout: float = CLI_TIMEOUT) -> str:
    """异步执行外部 CLI 命令，返回 stdout 文本；失败抛异常。"""
    loop = asyncio.get_running_loop()
    try:
        proc = await loop.run_in_executor(None, partial(_run_sync, args, timeout))
    except subprocess.TimeoutExpired:
        raise TimeoutError(f"CLI 超时（{timeout:.0f}s）: {' '.join(args[:3])} ...")
    text = (proc.stdout or "").strip()
    if proc.returncode != 0:
        err = (proc.stderr or "").strip()
        raise RuntimeError(f"CLI 退出码 {proc.returncode}: {err[:200] or text[:200]}")
    return text


# ---------- Markdown 表格解析 ----------

_MD_ROW = re.compile(r"^\s*\|(.+)\|\s*$")
_MD_SEP = re.compile(r"^\s*\|[\s:|-]+\|\s*$")


def parse_md_tables(text: str) -> List[Dict[str, str]]:
    """把 CLI 输出中的 Markdown 表格解析为 {列名: 单元格} 列表（多表合并）。"""
    rows: List[Dict[str, str]] = []
    header: Optional[List[str]] = None
    for line in text.splitlines():
        if not _MD_ROW.match(line):
            if header is not None:
                header = None  # 表格结束
            continue
        if _MD_SEP.match(line):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if header is None:
            header = cells
            continue
        if len(cells) == len(header):
            rows.append(dict(zip(header, cells)))
    return rows


_DATE_RE = re.compile(r"数据日期\s*`?(\d{4}-\d{2}-\d{2})`?")


def extract_data_date(text: str) -> str:
    """提取 westock 输出中的「数据日期 `YYYY-MM-DD`」。"""
    m = _DATE_RE.search(text)
    return m.group(1) if m else ""


def to_float(value: Any) -> Optional[float]:
    """宽容的数值解析：去逗号/百分号/占位符。"""
    if value is None:
        return None
    value = str(value).strip().replace(",", "").replace("%", "")
    if value in ("", "-", "--", "null", "NaN", "None"):
        return None
    try:
        return float(value)
    except ValueError:
        return None
