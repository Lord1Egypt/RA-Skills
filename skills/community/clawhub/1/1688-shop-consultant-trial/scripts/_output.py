#!/usr/bin/env python3
"""
统一输出工具

所有 cmd.py 通过此模块输出 JSON，保证格式一致。

两条硬约束：
1. data 只允许一层：历史调用点习惯再包 {"data": ...}，这里统一拍平，
   否则文档与 SKILL.md 写的 data.xxx 实际是 data.data.xxx，模型静默取不到。
2. 业务失败必须以非零退出码结束，避免「命令正常返回 = 成功」被误读。
"""

import json
import sys

from _errors import SkillError, AuthError


def make_output(success: bool, markdown: str, data: dict) -> dict:
    if isinstance(data, dict) and set(data) == {"data"}:
        data = data["data"]
    return {"success": success, "markdown": markdown, "data": data}


def print_output(success: bool, markdown: str, data: dict):
    """打印标准 JSON 输出；success=False 时以退出码 1 结束"""
    print(json.dumps(make_output(success, markdown, data), ensure_ascii=False, indent=2))
    if not success:
        sys.exit(1)


def print_error(e: Exception, default_data: dict = None):
    """将异常转为标准错误输出并打印"""
    if isinstance(e, AuthError):
        msg = f"❌ {e.message}\n\n请运行: `cli.py configure YOUR_AK`"
    elif isinstance(e, SkillError):
        msg = f"❌ {e.message}"
    elif isinstance(e, ValueError):
        msg = f"❌ 参数错误：{e}"
    else:
        msg = f"❌ 操作失败：{e}"
    print_output(False, msg, default_data or {})
