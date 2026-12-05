#!/usr/bin/env python3
"""工作台上下文查询服务"""

from _http import call_tool

# 源舟平台上的真实工具编码（2026-11-06 由 323593 创建，site=CopilotAutomation）：
# 带产品前缀，且 merchan 少一个 t。写成 get_workbench_context 在平台上查不到，
# 网关会统一回 BACKEND_ERROR，看起来像后端故障。
TOOL_CODE = "1688_free_workbench_get_merchan_context"


def get_workbench_context(section: str = "all") -> dict:
    """查询当前商家的画像、业务状态与近期事件。"""
    return call_tool(TOOL_CODE, {}, tool_label="工作台上下文查询")