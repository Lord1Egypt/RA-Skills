# -*- coding: utf-8 -*-
"""WorkBuddy 官方通道的计费规则归属层。

职责边界
--------
WorkBuddy 平台自带的计费方案——限时免费（hy3 / hy4flash-free / step-5-preview）、
已下架模型标记（GLM-5 / hy3 等）、GLM-5.2 夜猫子折扣——**只属于 WorkBuddy 官方通道**
（gateway / tier / router），集中在本模块判定，不再作为 skill 全局计费规则。

时段规则（deepseek 峰谷双档 / glm-5.3 促销）例外：它们是官方 API 文档定义的标准计费，
不属于 WorkBuddy 平台活动，仍由 ca_core 全通道生效，不在本模块门控范围。

外部通道（custom-local / openrouter-free / claude-code / codex / qwenwork）一律
走 skill 模型列表（pricing.json 的 models 段）里依据 API 文档定义的标准价，
可直接复用同名模型的配置，但不继承平台活动价、下架标记与折扣倍率。

本模块只承载规则与判定，不含采集时序（采集仍在 ca_sources.collect_traces）。
"""
import os
import sys
from pathlib import Path

_HERE = Path(os.path.dirname(os.path.abspath(__file__)))
_SCRIPTS = _HERE.parent / "scripts"
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

from ca_core import (  # 规则数据仍在 pricing.json（经 ca_core 加载），判定归属在本模块
    DELISTED_MODELS,
    GLM52_RATE,
    TIMED_FREE,
    WORKBUDDY_RULE_CHANNELS,
    normalize_model,
)

__all__ = [
    "WORKBUDDY_RULE_CHANNELS",
    "platform_rules_apply",
    "is_workbuddy_timed_free",
    "is_workbuddy_delisted",
    "workbuddy_glm52_multiplier",
]


def platform_rules_apply(channel):
    """该通道是否适用 WorkBuddy 平台计费规则。

    channel 为空按 gateway 处理（与 ca_core.price_of 的 parse_channel 默认一致），
    保证既有「不传 channel」调用点语义不变。
    """
    return (channel or "gateway") in WORKBUDDY_RULE_CHANNELS


def is_workbuddy_timed_free(model, as_of_date, channel=None):
    """模型在该日期是否处于 WorkBuddy 限时免费期（截止日含当天）。外部通道恒 False。"""
    if not as_of_date or not platform_rules_apply(channel):
        return False
    deadline = TIMED_FREE.get(normalize_model(model))
    return bool(deadline) and as_of_date <= deadline


def is_workbuddy_delisted(model, channel=None):
    """模型是否为 WorkBuddy 官方已下架模型。外部通道恒 False。"""
    if not platform_rules_apply(channel):
        return False
    return normalize_model(model) in DELISTED_MODELS


def workbuddy_glm52_multiplier(model, channel=None):
    """GLM-5.2 夜猫子计划折扣系数；非家族模型或外部通道返回 1.0。"""
    if not platform_rules_apply(channel):
        return 1.0
    return GLM52_RATE.get(normalize_model(model), 1.0)
