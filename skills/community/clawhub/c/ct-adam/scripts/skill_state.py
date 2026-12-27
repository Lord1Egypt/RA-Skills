#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""S4 运行时状态与 preflight 关闸 helpers — 可运行骨架。

设计来源（仅借鉴模式，不照抄代码）：
  * Phoenix PluginBase：状态 + 原因(reason) + 异常自动映射到失败态 + 事件通知；
  * Phoenix ServiceManager.loadServices：按 日志→配置→认证→许可→数据服务 分层加载，
    任一层失败即关闸，后续层不再加载（避免半成品）。

零依赖、零联网。可选与 S1 CheckResult 集成（同目录存在 check_result.py 时自动启用）。

状态集合（对齐方案 §0.1 S4）：
    uninitialized -> ready -> running -> succeeded
                                    -> failed / skipped / license_denied
任何非终态都可迁移到 failed（异常自动映射）；终态不可再迁移。

示例：
    from skill_state import SkillStateMachine, PreflightGate, PreflightCheck

    sm = SkillStateMachine(skill="ct-pipeline")
    sm.ready(reason="preflight ok")
    sm.start()
    sm.succeed()
    assert sm.state == "succeeded"

    gate = PreflightGate([
        PreflightCheck("log",   lambda: True, critical=True),
        PreflightCheck("config",lambda: True, critical=True),
        PreflightCheck("license",lambda: False, critical=True),  # 关闸
        PreflightCheck("data",  lambda: True, critical=True),    # 不会执行
    ])
    result = gate.run()
    assert not result.passed and result.stopped_at == "license"
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

# ---- 可选集成 S1 CheckResult（零依赖：缺失则降级为轻量对象）----
try:
    from check_result import CheckResult  # type: ignore
    _HAS_CHECKRESULT = True
except Exception:  # pragma: no cover - 仅在未放入同目录时触发
    CheckResult = None  # type: ignore
    _HAS_CHECKRESULT = False


# ---- 状态定义 ----
UNINITIALIZED = "uninitialized"
READY = "ready"
RUNNING = "running"
SUCCEEDED = "succeeded"
FAILED = "failed"
SKIPPED = "skipped"
LICENSE_DENIED = "license_denied"

ALL_STATES = (UNINITIALIZED, READY, RUNNING, SUCCEEDED, FAILED, SKIPPED, LICENSE_DENIED)
TERMINAL_STATES = (SUCCEEDED, FAILED, SKIPPED, LICENSE_DENIED)

# 合法迁移表：key=源状态, value=允许的目标状态集合
ALLOWED_TRANSITIONS: Dict[str, set] = {
    UNINITIALIZED: {READY, FAILED, SKIPPED, LICENSE_DENIED},
    READY: {RUNNING, SKIPPED, FAILED, LICENSE_DENIED},
    RUNNING: {SUCCEEDED, FAILED, SKIPPED, LICENSE_DENIED},
    SUCCEEDED: set(),
    FAILED: set(),
    SKIPPED: set(),
    LICENSE_DENIED: set(),
}


class StateError(RuntimeError):
    """非法状态迁移。"""


class PreflightError(RuntimeError):
    """关闸检查失败（critical 层）。"""


@dataclass
class StateEvent:
    """状态变更事件（可解释、可审计）。"""
    from_state: str
    to_state: str
    reason: str
    exception_type: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "from": self.from_state,
            "to": self.to_state,
            "reason": self.reason,
            "exception_type": self.exception_type,
        }


class SkillStateMachine:
    """技能运行时状态机。

    关键纪律（借鉴 PluginBase）：
      * 每次状态变更必须带 reason —— 可解释，杜绝"莫名其妙失败"；
      * 异常自动映射到 failed（fail() / run_guarded()）；
      * 终态不可再迁移，防止复活。
    """

    def __init__(self, skill: str = "skill", state: str = UNINITIALIZED):
        if state not in ALL_STATES:
            raise ValueError(f"invalid initial state: {state!r}")
        self.skill = skill
        self.state = state
        self.reason: str = ""
        self.history: List[StateEvent] = []

    # ---- 通用迁移 ----
    def transition(self, target: str, reason: str = "",
                   exception: Optional[BaseException] = None) -> None:
        if target not in ALL_STATES:
            raise ValueError(f"invalid target state: {target!r}")
        if self.is_terminal:
            raise StateError(f"{self.skill}: terminal state {self.state!r} cannot transition to {target!r}")
        if target not in ALLOWED_TRANSITIONS[self.state]:
            raise StateError(f"{self.skill}: illegal transition {self.state!r} -> {target!r}")
        evt = StateEvent(
            from_state=self.state, to_state=target, reason=reason or "(no reason given)",
            exception_type=type(exception).__name__ if exception else None,
        )
        self.history.append(evt)
        self.state = target
        self.reason = reason

    # ---- 语义化快捷方法 ----
    def ready(self, reason: str = "preflight passed") -> None:
        self.transition(READY, reason)

    def start(self, reason: str = "execution started") -> None:
        self.transition(RUNNING, reason)

    def succeed(self, reason: str = "execution completed") -> None:
        self.transition(SUCCEEDED, reason)

    def skip(self, reason: str = "skipped by gate") -> None:
        self.transition(SKIPPED, reason)

    def deny_license(self, reason: str = "license denied") -> None:
        self.transition(LICENSE_DENIED, reason)

    def fail(self, reason: str, exception: Optional[BaseException] = None) -> None:
        """异常自动映射到失败态（Phoenix PluginBase 的异常→失败态模式）。"""
        target = LICENSE_DENIED if isinstance(exception, LicenseError) else FAILED
        self.transition(target, reason, exception)

    # ---- 受保护执行 ----
    def run_guarded(self, func: Callable[[], Any], reason: str = "guarded execution") -> Any:
        """在 running 态执行 func；异常自动 fail 并原样抛出。"""
        self.start(reason)
        try:
            result = func()
        except LicenseError as e:
            self.fail(f"license error: {e}", e)
            raise
        except Exception as e:
            self.fail(f"execution error: {e}", e)
            raise
        self.succeed(reason)
        return result

    # ---- 属性 ----
    @property
    def is_terminal(self) -> bool:
        return self.state in TERMINAL_STATES

    @property
    def is_healthy(self) -> bool:
        return self.state in (READY, RUNNING, SUCCEEDED)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "skill": self.skill,
            "state": self.state,
            "reason": self.reason,
            "is_terminal": self.is_terminal,
            "history": [e.to_dict() for e in self.history],
        }


class LicenseError(PreflightError):
    """许可层失败，专用异常以便状态机映射到 license_denied。"""


# ---- 分层 preflight 关闸 ----
@dataclass
class PreflightCheck:
    """单层检查项。

    critical=True：失败即关闸，后续层不执行（借鉴 ServiceManager.loadServices）。
    critical=False：失败记录为 warning，不阻断（借鉴 ValidationResult warnings）。
    """
    name: str
    check: Callable[[], bool]
    critical: bool = True
    message: str = ""

    def execute(self) -> "CheckOutcome":
        try:
            ok = bool(self.check())
            return CheckOutcome(name=self.name, ok=ok,
                                message="" if ok else (self.message or f"{self.name} returned false"),
                                critical=self.critical)
        except LicenseError as e:
            return CheckOutcome(name=self.name, ok=False, message=str(e),
                                critical=self.critical, exception_type="LicenseError")
        except Exception as e:
            return CheckOutcome(name=self.name, ok=False, message=f"{self.name} raised {type(e).__name__}: {e}",
                                critical=self.critical, exception_type=type(e).__name__)


@dataclass
class CheckOutcome:
    name: str
    ok: bool
    message: str = ""
    critical: bool = True
    exception_type: Optional[str] = None


@dataclass
class PreflightResult:
    passed: bool
    outcomes: List[CheckOutcome] = field(default_factory=list)
    stopped_at: Optional[str] = None          # 首个 critical 失败层
    warnings: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "passed": self.passed,
            "stopped_at": self.stopped_at,
            "warnings": self.warnings,
            "outcomes": [o.__dict__ for o in self.outcomes],
        }


class PreflightGate:
    """分层关闸执行器。

    默认层顺序即 Phoenix ServiceManager.loadServices 的顺序：
    log -> config -> auth -> license -> data
    任一层 critical 失败，立即停止后续层（避免半成品/越权执行）。
    """

    DEFAULT_LAYERS = ("log", "config", "auth", "license", "data")

    def __init__(self, checks: List[PreflightCheck], strict_order: bool = True):
        self.checks = checks
        self.strict_order = strict_order

    def run(self) -> PreflightResult:
        result = PreflightResult(passed=True)
        for chk in self.checks:
            outcome = chk.execute()
            result.outcomes.append(outcome)
            if outcome.ok:
                continue
            if chk.critical:
                result.passed = False
                result.stopped_at = chk.name
                break
            result.warnings.append(outcome.message)
        return result

    def run_or_raise(self, state_machine: Optional[SkillStateMachine] = None) -> PreflightResult:
        """关闸失败时：更新状态机并抛 PreflightError（默认行为）。"""
        result = self.run()
        if not result.passed:
            if state_machine is not None:
                why = f"preflight blocked at {result.stopped_at}"
                if result.stopped_at == "license":
                    state_machine.fail(why, LicenseError(why))
                else:
                    state_machine.fail(why, PreflightError(why))
            raise PreflightError(f"preflight blocked at layer {result.stopped_at!r}")
        return result

    def to_check_result(self):
        """可选导出为 S1 CheckResult（同目录存在时）。"""
        if not _HAS_CHECKRESULT:
            return self.run().to_dict()
        r = CheckResult.ok()
        for o in self.run().outcomes:
            if not o.ok:
                r.add_issue(rule_id=f"PREFLIGHT.{o.name}",
                            severity="Error" if o.critical else "Warning",
                            message=o.message or f"{o.name} failed")
        return r


__all__ = [
    "SkillStateMachine", "StateEvent", "StateError",
    "PreflightCheck", "PreflightGate", "PreflightResult", "CheckOutcome",
    "PreflightError", "LicenseError", "ALLOWED_TRANSITIONS",
    "UNINITIALIZED", "READY", "RUNNING", "SUCCEEDED", "FAILED", "SKIPPED",
    "LICENSE_DENIED", "ALL_STATES", "TERMINAL_STATES",
]
