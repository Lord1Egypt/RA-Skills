#!/usr/bin/env python3
"""0元试用资格查询服务"""

from _http import call_tool

# 源舟平台注册编码（id=3221，2026-11-10 发布预发，deployStatus=PRE_SUCCESS）。
# 后端 = chocolates OrdCartService#checkTpTrialEligibility(Long userId)。
# userId 由网关按调用身份注入（paramExpression 为 userId 变量占位），请求体必须为空，
# 模型不得自行传 merchantId/userId。
TOOL_CODE = "1688_free_workbench_get_trial_eligibility"


def get_trial_eligibility() -> dict:
    """查询当前商家的 0 元试用资格与不满足原因。"""
    return call_tool(TOOL_CODE, {}, tool_label="试用资格查询", timeout=20)
