#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ct-base 共享骨架统一导入面（§16.25）。

叶子技能注入本文件后可用单一入口引用 S1–S4：

    from ct_base_shim import CheckResult, TaskGraph, DerivationBase, SkillStateMachine

本 shim 只做重导出，不复制实现；真源始终是同目录的 check_result.py /
task_graph.py / derivation_base.py / skill_state.py（由 ct-base 单一真源注入）。
零依赖、零联网。
"""
from __future__ import annotations

from check_result import (  # noqa: F401
    CheckResult, Issue, SEVERITY_TO_GATE, VALID_GATES, VALID_SEVERITY,
)
from derivation_base import (  # noqa: F401
    DerivationBase, DerivationError, MISSING,
)
from skill_state import (  # noqa: F401
    ALL_STATES, ALLOWED_TRANSITIONS, LICENSE_DENIED, PreflightCheck,
    PreflightError, PreflightGate, PreflightResult, SkillStateMachine,
    StateError, TERMINAL_STATES,
)
from task_graph import (  # noqa: F401
    NODE_STATUS, Node, TaskGraph, from_spec,
)

__all__ = [
    "CheckResult", "Issue", "SEVERITY_TO_GATE", "VALID_GATES", "VALID_SEVERITY",
    "TaskGraph", "Node", "from_spec", "NODE_STATUS",
    "DerivationBase", "DerivationError", "MISSING",
    "SkillStateMachine", "PreflightGate", "PreflightCheck", "PreflightResult",
    "StateError", "PreflightError", "ALLOWED_TRANSITIONS", "ALL_STATES",
    "TERMINAL_STATES", "LICENSE_DENIED",
]
