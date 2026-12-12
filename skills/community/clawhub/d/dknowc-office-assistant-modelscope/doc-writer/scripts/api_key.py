#!/usr/bin/env python3
"""统一解析 DKNOWC_API_KEY：优先进程环境变量，缺失时从本机专用配置文件读取。

宿主应用（WorkBuddy 等）的会话进程可能读不到用户 shell 环境变量——启动早于
key 写入，或宿主安全更新后不再加载 shell 导出变量（WorkBuddy 5.5.3 持续
读不到）。因此 Key 持久化统一落在本机专用配置文件（XDG 规范路径），脚本直读
文件，避免误报缺失、触发不必要的手机号验证码引导，也免去"写完 key 必须重启
宿主"的限制。读取顺序：进程环境变量 → 专用配置文件（不读取、不写入、不改写任何 shell 配置文件）。key 仅在本机解析并用于调用深知接口，不写入
任何其他位置，不随公开包分发。
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

API_KEY_ENV = "DKNOWC_API_KEY"
# 本机 Key 专用配置文件（XDG 规范：$XDG_CONFIG_HOME 默认 ~/.config；Windows 用 %APPDATA%）
KEY_FILE_NAME = "api_key"


def api_key_file_path() -> Path:
    """Key 专用配置文件路径。跨平台：macOS/Linux 用 ~/.config/dknowc/api_key，Windows 用 %APPDATA%/dknowc/api_key。

    环境变量 DKNOWC_CONFIG_DIR 可覆盖 config 目录（与 Node 侧 register.mjs 的 configDir() 同口径），
    保证两端写读位置一致（测试与多实例共用时尤其重要）。
    """
    override = (os.environ.get("DKNOWC_CONFIG_DIR") or "").strip()
    if override:
        return Path(override).expanduser() / KEY_FILE_NAME
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home())
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or (Path.home() / ".config"))
    return base / "dknowc" / KEY_FILE_NAME


def fallback_key_file_path() -> Path:
    """兜底凭据文件路径（与主配置同目录，文件名 api_key.fallback）。"""
    return api_key_file_path().with_name(KEY_FILE_NAME + ".fallback")




def resolve_api_key() -> tuple[str, str]:
    """返回 (key, source)。source ∈ {'environment', 'keyfile', 'zshrc', ''}（空串表示未找到）。"""
    value = os.environ.get(API_KEY_ENV, "").strip()
    if value:
        return value, "environment"

    try:
        value = api_key_file_path().read_text(encoding="utf-8", errors="ignore").strip()
    except OSError:
        value = ""
    if value:
        return value, "keyfile"

    # 兜底凭据文件：主配置写不进去时（只读/权限受限的宿主），注册脚本改写到同目录
    # api_key.fallback（同样 600 权限）；读取链在此兜底，仍不向会话输出明文。
    try:
        value = fallback_key_file_path().read_text(encoding="utf-8", errors="ignore").strip()
    except OSError:
        value = ""
    if value:
        return value, "keyfile-fallback"
    return "", ""
