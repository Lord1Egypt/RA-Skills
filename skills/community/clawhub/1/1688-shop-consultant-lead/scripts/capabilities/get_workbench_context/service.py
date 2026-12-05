#!/usr/bin/env python3
"""工作台上下文查询服务"""

from _http import call_tool

TOOL_CODE = "1688_free_workbench_get_merchan_context"


def get_workbench_context(section: str = "all") -> dict:
    """查询当前商家的画像、业务状态与近期事件。"""
    return call_tool(TOOL_CODE, {}, tool_label="工作台上下文查询")