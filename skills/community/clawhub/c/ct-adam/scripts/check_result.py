#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""S1 统一结果契约（CheckResult）— 可运行骨架。

设计来源：Phoenix ExecutionResult/ValidationResult 三态模型（仅借鉴模式，不照抄代码）。
契约对齐：ct-base/references/gate_semantics.md 的 PASS/REVIEW/BLOCK/STALE。
依赖：仅 Python 标准库。零联网、零保密数据外传。

使用：
    r = CheckResult.ok()
    r.add_issue(severity="Error", rule_id="DC.003", message="Subject 缺失",
                row_identifiers=["Subject=001", "Day=1"])
    gate = r.to_gate()   # -> "BLOCK"
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional

VALID_GATES = ("PASS", "REVIEW", "BLOCK", "STALE")
VALID_SEVERITY = ("Error", "Warning", "Info")
GATE_RESULT_SCHEMA = "ct-gate-result/1.0"

# 严重度 → Gate 映射（可被调用方覆盖，规则单一真源在 gate_semantics.md）
SEVERITY_TO_GATE = {"Error": "BLOCK", "Warning": "REVIEW", "Info": "PASS"}


@dataclass
class Issue:
    rule_id: str
    severity: str                       # Error / Warning / Info
    message: str                        # 面向用户的可读消息（不含内部实现名）
    row_identifiers: List[str] = field(default_factory=list)  # 行定位：["Subject=001","Day=1"]
    source_anchor: Optional[str] = None  # 溯源锚点：数据集/变量名/页码
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if self.severity not in VALID_SEVERITY:
            raise ValueError(f"severity must be one of {VALID_SEVERITY}, got {self.severity!r}")


@dataclass
class CheckResult:
    """统一结果对象：status 与 issues 互斥；warnings 不阻断。"""
    status: str = "PASS"                # PASS / FAIL / VALIDATION_FAILED
    issues: List[Issue] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    artifacts: List[str] = field(default_factory=list)
    error_message: Optional[str] = None
    exception_type: Optional[str] = None
    skill: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    # ---- 构造 ----
    @classmethod
    def ok(cls, **kw) -> "CheckResult":
        return cls(status="PASS", **kw)

    @classmethod
    def fail(cls, message: str, exception: Optional[BaseException] = None, **kw) -> "CheckResult":
        return cls(status="FAIL", error_message=message,
                   exception_type=type(exception).__name__ if exception else None, **kw)

    @classmethod
    def from_issues(cls, issues: List[Issue], **kw) -> "CheckResult":
        return cls(status="VALIDATION_FAILED" if issues else "PASS", issues=issues, **kw)

    @classmethod
    def aggregate(cls, results: List["CheckResult"], skill: str = "pipeline") -> "CheckResult":
        """聚合多个子检查结果：任一 FAIL → FAIL；否则有 issue → VALIDATION_FAILED。

        不提前返回：先收集全部子结果的问题清单，保证证据完整（对齐 Phoenix
        校验套件"一次性报告所有问题"的行为），最后再判定总体状态。
        """
        issues: List[Issue] = []
        warnings: List[str] = []
        artifacts: List[str] = []
        error_message: Optional[str] = None
        any_fail = False
        for r in results:
            issues.extend(r.issues)
            warnings.extend(r.warnings)
            artifacts.extend(r.artifacts)
            if r.status == "FAIL":
                any_fail = True
                if error_message is None:
                    error_message = r.error_message
        return cls(status="FAIL" if any_fail else ("VALIDATION_FAILED" if issues else "PASS"),
                   issues=issues, warnings=warnings, artifacts=artifacts,
                   error_message=error_message, skill=skill)

    # ---- 操作 ----
    def add_issue(self, **kw) -> None:
        issue = kw["issue"] if "issue" in kw else Issue(**kw)
        self.issues.append(issue)
        self.status = "VALIDATION_FAILED"

    def add_warning(self, message: str) -> None:
        if message and message not in self.warnings:
            self.warnings.append(message)

    # ---- 判定 ----
    @property
    def has_blocking_issue(self) -> bool:
        return any(i.severity == "Error" for i in self.issues)

    def to_gate(self, severity_map: Optional[Dict[str, str]] = None) -> str:
        """映射到 ct-base gate_semantics 的 Gate 语义。

        按每条 issue 的严重度映射取最严 Gate；Info 保持 PASS，Warning 为 REVIEW，
        Error 为 BLOCK。自定义 severity_map 可覆盖默认映射。warnings 不阻断。
        """
        mapping = severity_map or SEVERITY_TO_GATE
        rank = {"PASS": 0, "REVIEW": 1, "STALE": 2, "BLOCK": 3}
        if self.status == "FAIL":
            return "BLOCK"
        gates: List[str] = [mapping.get(i.severity, "REVIEW") for i in self.issues]
        if self.status == "STALE":
            gates.append("STALE")
        if not gates:
            return "PASS"
        return max(gates, key=lambda g: rank.get(g, 1))

    # ---- 序列化 ----
    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["gate"] = self.to_gate()
        return d

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "CheckResult":
        d.pop("gate", None)
        return cls(**{k: ([Issue(**i) for i in v] if k == "issues" else v)
                      for k, v in d.items()})

    # ---- 流水线 Gate 交接（S1.1 gate_result.json）----
    def to_gate_result(
        self,
        gate: str,
        producer: Optional[str] = None,
        study_id: Optional[str] = None,
        stage: Optional[str] = None,
        lineage_digest: Optional[str] = None,
        include_row_identifiers: bool = False,
    ) -> Dict[str, Any]:
        """导出统一 Gate 交接对象（契约见 check_result_contract.md §S1.1）。

        只含元数据（严重度计数 / 规则 ID / 产物路径 / 摘要指纹），
        默认不写 row_identifiers 以免受试者级行定位外泄；零受试者值。
        """
        import datetime as _dt
        if gate not in ("gate1", "gate2"):
            raise ValueError(f"gate must be 'gate1' or 'gate2', got {gate!r}")
        counts = {"Error": 0, "Warning": 0, "Info": 0}
        issues_out: List[Dict[str, Any]] = []
        for i in self.issues:
            counts[i.severity] = counts.get(i.severity, 0) + 1
            item: Dict[str, Any] = {
                "rule_id": i.rule_id,
                "severity": i.severity,
                "source_anchor": i.source_anchor,
            }
            if include_row_identifiers and i.row_identifiers:
                item["row_identifiers"] = list(i.row_identifiers)
            issues_out.append(item)
        return {
            "schema": "ct-gate-result/1.0",
            "contract_version": "1.0",
            "producer": producer or self.skill,
            "gate": gate,
            "status": self.to_gate(),
            "issued_at": _dt.datetime.now().astimezone().isoformat(timespec="seconds"),
            "subject": {"study_id": study_id, "stage": stage},
            "counts": counts,
            "artifacts": list(self.artifacts),
            "lineage_digest": lineage_digest,
            "issues": issues_out,
        }

    def write_gate_result(self, path: str, **kw) -> Dict[str, Any]:
        """生成并写出 gate_result.json（UTF-8、纯标准库），返回导出的 dict。"""
        import json
        obj = self.to_gate_result(**kw)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(obj, f, ensure_ascii=False, indent=2)
            f.write("\n")
        return obj


__all__ = ["CheckResult", "Issue", "VALID_GATES", "SEVERITY_TO_GATE", "GATE_RESULT_SCHEMA"]
