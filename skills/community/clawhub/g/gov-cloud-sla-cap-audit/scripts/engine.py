#!/usr/bin/env python3
"""政务云 80%容量5日扩容/内存1:1不复用监控 + 宕机SLA与绩效验收冲突对账审计器。

来源蓝图：BP-37540-01、BP-37540-02（标讯 37540 L1/L2 全量原子需求）。
仅依赖 Python 标准库，所有比率与时限换算均采用 Decimal 精确计算。
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import sys
from decimal import Decimal, InvalidOperation, ROUND_CEILING, ROUND_HALF_UP
from pathlib import Path
from typing import Any

SKILL_ID = "04_gov_cloud_sla_cap_audit"
SKILL_VERSION = "1.0.0"

EXPANSION_TRIGGER_PCT = Decimal("80")
WATCH_TRIGGER_PCT = Decimal("70")
CRITICAL_TRIGGER_PCT = Decimal("95")
TARGET_POST_EXPANSION_PCT = Decimal("70")
EXPANSION_DEADLINE_CALENDAR_DAYS = 5
SHORT_TERM_BURST_MAX_PCT = Decimal("20")
MAJOR_EVENT_SCALE_SLA_MINUTES = 60
MIN_CPU_GHZ = Decimal("2.4")
MINUTES_PER_YEAR = Decimal("525600")  # 365 * 24 * 60
MINUTES_PER_QUARTER = Decimal("131400")  # 365 * 24 * 60 / 4
MINUTES_PER_MONTH = Decimal("43800")  # 365 * 24 * 60 / 12

STORAGE_IOPS_BANDS: dict[str, tuple[int, int]] = {
    "storage_normal": (1000, 3000),
    "storage_high_iops": (3000, 20000),
}

HOST_SECURITY_SUBCAPABILITIES: list[str] = [
    "主机防护",
    "主机杀毒",
    "主机安全加固",
    "主机漏洞扫描",
    "主机日志分析",
]

FIVE_IN_ONE_EXPANSION_ITEMS: list[str] = [
    "vCPU计算资源",
    "内存资源（保持1:1物理独占不复用）",
    "互联网链路带宽",
    "基础软件支撑服务",
    "主机安全服务台数（防护/杀毒/加固/漏扫/日志分析）",
]


def _dec(value: Any, field: str) -> Decimal:
    if isinstance(value, bool) or value is None:
        raise ValueError(f"字段 {field} 必须为数值，当前为 {value!r}")
    try:
        d = Decimal(str(value).strip())
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"字段 {field} 无法解析为精确数值：{value!r}") from exc
    if not d.is_finite():
        raise ValueError(f"字段 {field} 不能为 NaN 或 Infinity")
    return d


def _round2(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _round4(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def _ceil_int(value: Decimal) -> int:
    return int(value.to_integral_value(rounding=ROUND_CEILING))


def _parse_date(raw: str | None) -> dt.date:
    if not raw:
        return dt.date.today()
    try:
        return dt.date.fromisoformat(raw)
    except ValueError as exc:
        raise ValueError(f"as_of 日期格式应为 YYYY-MM-DD，当前为 {raw!r}") from exc


def _availability_downtime_budget(pct: Decimal) -> dict[str, str]:
    """按 365 天口径精确换算可用率对应的最大允许不可用分钟数。"""
    unavail_ratio = (Decimal("100") - pct) / Decimal("100")
    if unavail_ratio < 0:
        raise ValueError(f"可用率不能超过 100%：{pct}")
    return {
        "year_minutes": str(_round2(MINUTES_PER_YEAR * unavail_ratio)),
        "quarter_minutes": str(_round2(MINUTES_PER_QUARTER * unavail_ratio)),
        "month_minutes": str(_round2(MINUTES_PER_MONTH * unavail_ratio)),
    }


def _severity_rank(level: str) -> int:
    return {"OK": 0, "WATCH": 1, "HIGH": 2, "CRITICAL": 3}.get(level, 0)


def _max_severity(a: str, b: str) -> str:
    return a if _severity_rank(a) >= _severity_rank(b) else b


def build_demo_data() -> dict[str, Any]:
    """返回基于标讯 37540（脱敏）真实量化指标构造的演练数据集。"""
    return {
        "project_tag": "GOV-CLOUD-DEMO-37540",
        "as_of": "2026-12-23",
        "major_event_mode": True,
        "major_event_name": "重点展览高峰重保期（拟议演练）",
        "major_event_scale_sla_minutes": 45,
        "major_event_notify_buyer_immediately": True,
        "major_event_public_ops_banned": True,
        "target_post_expansion_pct": "70",
        "pools": [
            {
                "pool_id": "POOL-VCPU-01",
                "name": "x86平台云主机vCPU",
                "type": "vcpu",
                "unit": "vCPU",
                "total": 1020,
                "allocated": 836,
                "min_ghz": "2.4",
                "requested_burst": 180,
                "major_event_peak_needed": 980,
            },
            {
                "pool_id": "POOL-RAM-01",
                "name": "x86平台云主机内存",
                "type": "ram",
                "unit": "GB",
                "total": 3088,
                "allocated": 2560,
                "physical_backed": 2560,
                "virtual_allocated": 2560,
                "overcommit_ratio": "1.0",
                "cross_tenant_reuse_enabled": False,
                "requested_burst": 500,
                "major_event_peak_needed": 2950,
            },
            {
                "pool_id": "POOL-RAM-BAD-02",
                "name": "测试租户内存池（超分反例）",
                "type": "ram",
                "unit": "GB",
                "total": 512,
                "allocated": 320,
                "physical_backed": 256,
                "virtual_allocated": 320,
                "overcommit_ratio": "1.25",
                "cross_tenant_reuse_enabled": True,
                "requested_burst": 0,
            },
            {
                "pool_id": "POOL-STO-NORM-01",
                "name": "普通性能存储（289.5TB）",
                "type": "storage_normal",
                "unit": "GB",
                "total": 296448,
                "allocated": 237158.4,
                "iops_min": 1000,
                "iops_max": 3000,
                "requested_burst": 40000,
            },
            {
                "pool_id": "POOL-STO-FAST-01",
                "name": "高性能存储（IOPS 3000-20000）",
                "type": "storage_high_iops",
                "unit": "GB",
                "total": 7600,
                "allocated": 6992,
                "iops_min": 3000,
                "iops_max": 20000,
                "requested_burst": 1800,
            },
            {
                "pool_id": "POOL-BW-01",
                "name": "多运营商互联网链路带宽",
                "type": "bandwidth",
                "unit": "Mbps",
                "total": 1000,
                "allocated": 720,
                "requested_burst": 180,
                "major_event_peak_needed": 1150,
            },
            {
                "pool_id": "POOL-SEC-01",
                "name": "云主机安全服务台数",
                "type": "host_security_agents",
                "unit": "台",
                "total": 87,
                "allocated": 78,
                "requested_burst": 15,
                "major_event_peak_needed": 95,
                "security_subcapabilities": [
                    "主机防护",
                    "主机杀毒",
                    "主机安全加固",
                    "主机漏洞扫描",
                    "主机日志分析",
                ],
            },
        ],
        "technical_sla_clauses": [
            {
                "metric_key": "availability_pct",
                "label": "云服务可用性",
                "direction": "higher_is_better",
                "unit": "%",
                "value": "99.99",
                "clause_ref": "五-(一)-1.2.10.3",
                "scope": "云主机服务全年持续可用性",
            },
            {
                "metric_key": "downtime_response_min",
                "label": "宕机故障响应时间",
                "direction": "lower_is_better",
                "unit": "分钟",
                "value": "15",
                "clause_ref": "五-(七)-7.2.1",
                "scope": "宕机故障首次响应",
            },
            {
                "metric_key": "downtime_onsite_min",
                "label": "宕机故障到达现场时间",
                "direction": "lower_is_better",
                "unit": "分钟",
                "value": "30",
                "clause_ref": "五-(七)-7.2.1",
                "scope": "宕机0.5小时内到达运维现场定位排除",
            },
            {
                "metric_key": "downtime_recovery_min",
                "label": "宕机/重大故障恢复时间",
                "direction": "lower_is_better",
                "unit": "分钟",
                "value": "60",
                "clause_ref": "五-(七)-7.2.1",
                "scope": "宕机故障1小时内恢复正常并提交宕机报告",
            },
            {
                "metric_key": "non_downtime_onsite_min",
                "label": "非宕机故障到场时间",
                "direction": "lower_is_better",
                "unit": "分钟",
                "value": "60",
                "clause_ref": "五-(七)-7.2.1",
                "scope": "非宕机故障1小时内到达政务云机房现场",
            },
        ],
        "performance_kpi_clauses": [
            {
                "metric_key": "availability_pct",
                "label": "云服务可用性",
                "direction": "higher_is_better",
                "unit": "%",
                "value": "99.9",
                "clause_ref": "八-1(1)",
                "scope": "项目绩效验收可用性底线",
            },
            {
                "metric_key": "fault_response_rate_pct",
                "label": "故障响应率",
                "direction": "higher_is_better",
                "unit": "%",
                "value": "100",
                "clause_ref": "八-1(2)",
                "scope": "全年工单故障响应率",
            },
            {
                "metric_key": "major_security_incidents",
                "label": "全年重大责任安全事件",
                "direction": "lower_is_better",
                "unit": "次",
                "value": "0",
                "clause_ref": "八-1(3)",
                "scope": "全年零重大责任安全事件",
            },
            {
                "metric_key": "downtime_response_min",
                "label": "故障响应时间",
                "direction": "lower_is_better",
                "unit": "分钟",
                "value": "15",
                "clause_ref": "八-1(4)",
                "scope": "所有故障响应时间",
            },
            {
                "metric_key": "fault_location_fix_min",
                "label": "故障定位排除时间",
                "direction": "lower_is_better",
                "unit": "分钟",
                "value": "30",
                "clause_ref": "八-1(5)",
                "scope": "完成故障定位及排除（严于仅“到场”）",
            },
            {
                "metric_key": "emergency_response_min",
                "label": "一般应急响应时间",
                "direction": "lower_is_better",
                "unit": "分钟",
                "value": "5",
                "clause_ref": "八-1(6)",
                "scope": "应急响应时间",
            },
            {
                "metric_key": "major_event_emergency_response_min",
                "label": "重大事件应急响应时间",
                "direction": "lower_is_better",
                "unit": "分钟",
                "value": "1",
                "clause_ref": "八-1(6)",
                "scope": "重大事件应急响应时间",
            },
            {
                "metric_key": "downtime_recovery_min",
                "label": "应急恢复时间（示例对照口径）",
                "direction": "lower_is_better",
                "unit": "分钟",
                "value": "120",
                "clause_ref": "拟议合同KPI对照项",
                "scope": "合同绩效模板常见2小时应急恢复口径",
            },
        ],
    }


def audit_capacity(data: dict[str, Any]) -> dict[str, Any]:
    """执行资源池容量、内存1:1不复用、5日扩容、20%突发弹性与重保1h联动审计。"""
    as_of = _parse_date(data.get("as_of"))
    deadline_date = as_of + dt.timedelta(days=EXPANSION_DEADLINE_CALENDAR_DAYS)
    target_post_pct = _dec(
        data.get("target_post_expansion_pct", TARGET_POST_EXPANSION_PCT),
        "target_post_expansion_pct",
    )
    if target_post_pct <= 0 or target_post_pct >= 100:
        raise ValueError("target_post_expansion_pct 必须在 (0, 100) 区间内")

    pools = data.get("pools")
    if not isinstance(pools, list) or not pools:
        raise ValueError("pools 必须为非空数组")

    results: list[dict[str, Any]] = []
    expansion_tickets: list[dict[str, Any]] = []
    ram_violations: list[dict[str, Any]] = []
    spec_findings: list[dict[str, Any]] = []
    overall_severity = "OK"

    has_host_sec_pool = False

    for idx, p in enumerate(pools, start=1):
        pool_id = str(p.get("pool_id") or f"POOL-{idx:02d}")
        pool_name = str(p.get("name") or pool_id)
        pool_type = str(p.get("type") or "custom").strip().lower()
        unit = str(p.get("unit") or "单位")
        total = _dec(p.get("total"), f"{pool_id}.total")
        allocated = _dec(p.get("allocated"), f"{pool_id}.allocated")

        if total <= 0:
            raise ValueError(f"{pool_id}.total 必须大于 0，当前为 {total}")
        if allocated < 0:
            raise ValueError(f"{pool_id}.allocated 不能为负数，当前为 {allocated}")

        if pool_type == "host_security_agents":
            has_host_sec_pool = True

        utilization_exact = (allocated / total) * Decimal("100")
        utilization_pct = _round2(utilization_exact)
        remaining = _round2(total - allocated)
        headroom_to_80_raw = total * (EXPANSION_TRIGGER_PCT / Decimal("100")) - allocated
        headroom_to_80 = _round2(max(Decimal("0"), headroom_to_80_raw))
        burst_20pct_cap = _round2(total * (SHORT_TERM_BURST_MAX_PCT / Decimal("100")))
        total_with_20pct_burst = _round2(total + burst_20pct_cap)

        flags: list[str] = []
        severity = "OK"

        # 80% 扩容警戒（按从严兜底口径 >= 80% 即触发）
        expansion_triggered = utilization_exact >= EXPANSION_TRIGGER_PCT
        ticket_info: dict[str, Any] | None = None
        if expansion_triggered:
            if utilization_exact >= CRITICAL_TRIGGER_PCT:
                severity = _max_severity(severity, "CRITICAL")
                flags.append("CRITICAL_CAPACITY_GE_95")
            else:
                severity = _max_severity(severity, "HIGH")
                flags.append("EXPANSION_ALERT_5_CALENDAR_DAYS")

            suggested_total = _ceil_int(allocated / (target_post_pct / Decimal("100")))
            # 至少需保证扩容后低于 80%（即使 target_post_pct 与整数取整刚好相等）
            if suggested_total <= total:
                suggested_total = _ceil_int(total) + max(1, _ceil_int(total * Decimal("0.20")))
            additional_needed = _round2(Decimal(suggested_total) - total)
            ticket_info = {
                "ticket_id": f"CAP-EXP-{pool_id}-{as_of.strftime('%Y%m%d')}",
                "pool_id": pool_id,
                "pool_name": pool_name,
                "trigger_clause": "五-(五)-5.2.1（从严口径 ≥80% 触发）",
                "utilization_pct": str(utilization_pct),
                "created_date": as_of.isoformat(),
                "deadline_date": deadline_date.isoformat(),
                "deadline_type": "5个自然日（非工作日）",
                "current_total": str(_round2(total)),
                "current_allocated": str(_round2(allocated)),
                "suggested_target_total": str(suggested_total),
                "additional_needed": str(additional_needed),
                "target_post_utilization_pct": str(_round2((allocated / Decimal(suggested_total)) * Decimal("100"))),
                "ram_1to1_note": "同步采购等量物理内存条，严禁超分" if pool_type == "ram" else "",
            }
            expansion_tickets.append(ticket_info)
        elif utilization_exact >= WATCH_TRIGGER_PCT:
            severity = _max_severity(severity, "WATCH")
            flags.append("WATCH_APPROACHING_80")

        # 20% 短期突发弹性检查
        burst_check: dict[str, Any] = {
            "max_20pct_burst": str(burst_20pct_cap),
            "total_with_20pct_burst": str(total_with_20pct_burst),
            "requested_burst": None,
            "within_20pct_limit": True,
        }
        if p.get("requested_burst") is not None:
            req_burst = _dec(p.get("requested_burst"), f"{pool_id}.requested_burst")
            if req_burst < 0:
                raise ValueError(f"{pool_id}.requested_burst 不能为负数")
            within = req_burst <= total * (SHORT_TERM_BURST_MAX_PCT / Decimal("100"))
            burst_check["requested_burst"] = str(_round2(req_burst))
            burst_check["within_20pct_limit"] = within
            if not within:
                flags.append("BURST_EXCEEDS_20PCT_LIMIT")
                severity = _max_severity(severity, "HIGH")
                spec_findings.append(
                    {
                        "pool_id": pool_id,
                        "code": "BURST_EXCEEDS_20PCT_LIMIT",
                        "severity": "HIGH",
                        "detail": (
                            f"{pool_name} 申请短期突发扩容 {req_burst}{unit}，超过原总量 20% 上限"
                            f"（{burst_20pct_cap}{unit}），须走正式扩容变更审批。"
                        ),
                    }
                )

        # 内存 1:1 物理独占不复用红线（五-(五)-5.2.4）
        ram_check: dict[str, Any] | None = None
        if pool_type == "ram":
            phys_raw = p.get("physical_backed", total)
            virt_raw = p.get("virtual_allocated", allocated)
            phys = _dec(phys_raw, f"{pool_id}.physical_backed")
            virt = _dec(virt_raw, f"{pool_id}.virtual_allocated")
            cfg_ratio = _dec(p.get("overcommit_ratio", "1.0"), f"{pool_id}.overcommit_ratio")
            reuse_flag = bool(p.get("cross_tenant_reuse_enabled", False))
            actual_ratio = _round4(virt / phys) if phys > 0 else Decimal("9999.0000")

            violations: list[str] = []
            if phys <= 0:
                violations.append("物理承载内存为 0，无法满足 1:1 独占分配")
            if virt > phys:
                violations.append(f"虚拟已分配 {virt}{unit} 大于物理实配 {phys}{unit}")
            if allocated > total:
                violations.append(f"账面已分配 {allocated}{unit} 大于总量 {total}{unit}")
            if cfg_ratio > Decimal("1"):
                violations.append(f"平台配置超分比 {cfg_ratio} > 1.0")
            if reuse_flag:
                violations.append("已开启跨租户内存复用")

            ram_compliant = len(violations) == 0
            ram_check = {
                "rule": "1:1物理内存独占不复用（五-(五)-5.2.4）",
                "physical_backed": str(_round2(phys)),
                "virtual_allocated": str(_round2(virt)),
                "actual_overcommit_ratio": str(actual_ratio),
                "configured_overcommit_ratio": str(cfg_ratio),
                "cross_tenant_reuse_enabled": reuse_flag,
                "compliant": ram_compliant,
                "violations": violations,
            }
            if not ram_compliant:
                flags.append("RAM_OVERCOMMIT_FORBIDDEN")
                severity = _max_severity(severity, "CRITICAL")
                ram_violations.append(
                    {
                        "pool_id": pool_id,
                        "pool_name": pool_name,
                        "severity": "CRITICAL",
                        "violations": violations,
                        "remediation": "立即关闭内存超分与跨租户复用，补足物理内存至 ≥ 虚拟已分配量（1:1）。",
                    }
                )

        # 计算/存储/安全附加规格核查
        if pool_type == "vcpu" and p.get("min_ghz") is not None:
            min_ghz = _dec(p.get("min_ghz"), f"{pool_id}.min_ghz")
            if min_ghz < MIN_CPU_GHZ:
                flags.append("CPU_GHZ_BELOW_2_4")
                severity = _max_severity(severity, "HIGH")
                spec_findings.append(
                    {
                        "pool_id": pool_id,
                        "code": "CPU_GHZ_BELOW_2_4",
                        "severity": "HIGH",
                        "detail": f"{pool_name} 主频 {min_ghz}GHz 低于基线要求 {MIN_CPU_GHZ}GHz。",
                    }
                )

        if pool_type in STORAGE_IOPS_BANDS and (p.get("iops_min") is not None or p.get("iops_max") is not None):
            req_min, req_max = STORAGE_IOPS_BANDS[pool_type]
            got_min = _dec(p.get("iops_min", req_min), f"{pool_id}.iops_min")
            got_max = _dec(p.get("iops_max", req_max), f"{pool_id}.iops_max")
            if got_min < req_min or got_max < req_min:
                flags.append("STORAGE_IOPS_BELOW_BAND")
                severity = _max_severity(severity, "HIGH")
                spec_findings.append(
                    {
                        "pool_id": pool_id,
                        "code": "STORAGE_IOPS_BELOW_BAND",
                        "severity": "HIGH",
                        "detail": f"{pool_name} IOPS 区间 [{got_min}, {got_max}] 低于要求区间 [{req_min}, {req_max}]。",
                    }
                )

        if pool_type == "host_security_agents" and p.get("security_subcapabilities") is not None:
            provided = set(str(x).strip() for x in p.get("security_subcapabilities", []))
            missing = [cap for cap in HOST_SECURITY_SUBCAPABILITIES if cap not in provided]
            if missing:
                flags.append("HOST_SEC_MISSING_CAPABILITY")
                severity = _max_severity(severity, "HIGH")
                spec_findings.append(
                    {
                        "pool_id": pool_id,
                        "code": "HOST_SEC_MISSING_CAPABILITY",
                        "severity": "HIGH",
                        "detail": f"{pool_name} 缺少主机安全联动子项：{'、'.join(missing)}。",
                    }
                )

        overall_severity = _max_severity(overall_severity, severity)
        results.append(
            {
                "pool_id": pool_id,
                "name": pool_name,
                "type": pool_type,
                "unit": unit,
                "total": str(_round2(total)),
                "allocated": str(_round2(allocated)),
                "remaining": str(remaining),
                "utilization_pct": str(utilization_pct),
                "headroom_to_80pct": str(headroom_to_80),
                "expansion_triggered": expansion_triggered,
                "severity": severity,
                "flags": flags,
                "burst_check": burst_check,
                "ram_no_overcommit_check": ram_check,
                "expansion_ticket": ticket_info,
            }
        )

    # 重保 1 小时主动扩容计划（五-(七)-7.2.3 & 五-(十二)-12.4）
    major_event_plan = _build_major_event_plan(data, pools, has_host_sec_pool)
    if major_event_plan["sla_violations"]:
        overall_severity = _max_severity(overall_severity, "HIGH")

    return {
        "as_of": as_of.isoformat(),
        "overall_severity": overall_severity,
        "summary": {
            "pool_count": len(results),
            "expansion_alert_count": len(expansion_tickets),
            "ram_violation_count": len(ram_violations),
            "spec_finding_count": len(spec_findings),
            "major_event_sla_violation_count": len(major_event_plan["sla_violations"]),
        },
        "pools": results,
        "expansion_tickets": expansion_tickets,
        "ram_violations": ram_violations,
        "spec_findings": spec_findings,
        "major_event_plan": major_event_plan,
    }


def _build_major_event_plan(
    data: dict[str, Any],
    pools: list[dict[str, Any]],
    has_host_sec_pool: bool,
) -> dict[str, Any]:
    active = bool(data.get("major_event_mode", False))
    event_name = str(data.get("major_event_name") or "未指定重点保障窗口")
    sla_minutes = int(_dec(data.get("major_event_scale_sla_minutes", 60), "major_event_scale_sla_minutes"))
    notify_immediately = bool(data.get("major_event_notify_buyer_immediately", True))
    public_ops_banned = bool(data.get("major_event_public_ops_banned", False))

    violations: list[str] = []
    scale_actions: list[dict[str, Any]] = []

    if sla_minutes > MAJOR_EVENT_SCALE_SLA_MINUTES:
        violations.append(f"重保自动上调时限 {sla_minutes} 分钟超过 60 分钟（1 小时）红线")
    if active and not notify_immediately:
        violations.append("重保主动扩容未开启第一时间通知采购人机制（违反 7.2.3）")
    if active and not has_host_sec_pool:
        violations.append("重保扩容台账缺少主机安全服务台数池，无法校验五合一同步联动扩容（12.4）")
    if active and not public_ops_banned:
        violations.append("重保期未标记封停互联网远程运维（建议联动核查 BP-37540-09）")

    for idx, p in enumerate(pools, start=1):
        pool_id = str(p.get("pool_id") or f"POOL-{idx:02d}")
        pool_name = str(p.get("name") or pool_id)
        pool_type = str(p.get("type") or "custom").strip().lower()
        unit = str(p.get("unit") or "单位")
        total = _dec(p.get("total"), f"{pool_id}.total")
        burst_cap = total * (SHORT_TERM_BURST_MAX_PCT / Decimal("100"))
        if p.get("major_event_peak_needed") is not None:
            peak = _dec(p.get("major_event_peak_needed"), f"{pool_id}.major_event_peak_needed")
            delta = max(Decimal("0"), peak - total)
            recommended_total = total + delta if delta > 0 else total
            if delta > 0:
                mode = "1小时主动突发扩容（≤20%）" if delta <= burst_cap else "超出20%突发上限，须提前预置正式扩容池"
            else:
                mode = "现有总量可覆盖峰值（预留1h自动阈值触发）"
            scale_actions.append(
                {
                    "pool_id": pool_id,
                    "pool_name": pool_name,
                    "pool_type": pool_type,
                    "unit": unit,
                    "current_total": str(_round2(total)),
                    "peak_needed": str(_round2(peak)),
                    "scale_delta": str(_round2(delta)),
                    "recommended_total": str(_round2(recommended_total)),
                    "mode": mode,
                    "within_20pct_burst": delta <= burst_cap,
                }
            )

    return {
        "major_event_mode": active,
        "event_name": event_name,
        "scale_up_sla_minutes": sla_minutes,
        "notify_buyer_immediately": notify_immediately,
        "public_ops_banned": public_ops_banned,
        "five_in_one_checklist": FIVE_IN_ONE_EXPANSION_ITEMS,
        "host_security_subcapabilities": HOST_SECURITY_SUBCAPABILITIES,
        "scale_actions": scale_actions,
        "sla_violations": violations,
        "steps_1h": [
            "T+00m：监控超过预设重保预警阈值，触发自动预检与采购人即时通知",
            "T+10m：确认 vCPU、1:1物理内存、互联网带宽三类主资源可用余量",
            "T+25m：完成基础软件支撑授权与主机安全台数（防护/杀毒/加固/漏扫/日志分析）联动上调",
            "T+45m：执行业务连通性、负载均衡健康检查与内存超分比为 1.0 复核",
            "T+60m：完成 1 小时内扩容闭环留痕，归档操作日志与通知凭证",
        ],
    }


def reconcile_sla_kpi(data: dict[str, Any]) -> dict[str, Any]:
    """比对技术 SLA 条款与绩效考核 KPI 条款，输出全部冲突项与从严兜底承诺表。"""
    tech_list = data.get("technical_sla_clauses") or []
    kpi_list = data.get("performance_kpi_clauses") or []
    if not isinstance(tech_list, list) or not isinstance(kpi_list, list):
        raise ValueError("technical_sla_clauses 和 performance_kpi_clauses 必须为数组")

    tech_map: dict[str, dict[str, Any]] = {}
    kpi_map: dict[str, dict[str, Any]] = {}

    for item in tech_list:
        key = str(item.get("metric_key") or "").strip()
        if not key:
            raise ValueError("technical_sla_clauses 存在缺少 metric_key 的条目")
        tech_map[key] = item

    for item in kpi_list:
        key = str(item.get("metric_key") or "").strip()
        if not key:
            raise ValueError("performance_kpi_clauses 存在缺少 metric_key 的条目")
        kpi_map[key] = item

    all_keys = list(dict.fromkeys(list(tech_map.keys()) + list(kpi_map.keys())))
    unified_table: list[dict[str, Any]] = []
    conflicts: list[dict[str, Any]] = []

    for key in all_keys:
        t = tech_map.get(key)
        k = kpi_map.get(key)
        ref_item = t or k
        assert ref_item is not None
        direction = str(ref_item.get("direction") or "").strip()
        if direction not in {"higher_is_better", "lower_is_better"}:
            raise ValueError(f"指标 {key} 的 direction 必须为 higher_is_better 或 lower_is_better，当前为 {direction!r}")
        if t and k and str(t.get("direction")) != str(k.get("direction")):
            raise ValueError(f"指标 {key} 在技术SLA与绩效KPI中的 direction 不一致")

        unit = str(ref_item.get("unit") or "")
        label = str((t or {}).get("label") or (k or {}).get("label") or key)
        t_val = _dec(t["value"], f"tech.{key}.value") if t is not None else None
        k_val = _dec(k["value"], f"kpi.{key}.value") if k is not None else None
        t_scope = str(t.get("scope") or "").strip() if t else ""
        k_scope = str(k.get("scope") or "").strip() if k else ""

        if t_val is not None and k_val is not None:
            if t_val == k_val:
                if t_scope and k_scope and t_scope != k_scope:
                    status = "SCOPE_MISMATCH"
                else:
                    status = "ALIGNED"
                strict_val = t_val
                winning_source = "一致（保留更严表述）"
                winning_ref = f"{t.get('clause_ref')} / {k.get('clause_ref')}"
            else:
                status = "VALUE_CONFLICT"
                if direction == "higher_is_better":
                    if t_val > k_val:
                        strict_val, winning_source, winning_ref = t_val, "技术SLA（更严）", str(t.get("clause_ref"))
                    else:
                        strict_val, winning_source, winning_ref = k_val, "绩效KPI（更严）", str(k.get("clause_ref"))
                else:
                    if t_val < k_val:
                        strict_val, winning_source, winning_ref = t_val, "技术SLA（更严）", str(t.get("clause_ref"))
                    else:
                        strict_val, winning_source, winning_ref = k_val, "绩效KPI（更严）", str(k.get("clause_ref"))
        elif t_val is not None:
            status = "TECH_ONLY"
            strict_val = t_val
            winning_source = "仅技术SLA（纳入兜底）"
            winning_ref = str(t.get("clause_ref"))
        else:
            assert k_val is not None
            status = "KPI_ONLY"
            strict_val = k_val
            winning_source = "仅绩效KPI（纳入兜底）"
            winning_ref = str(k.get("clause_ref"))

        extra_note = ""
        downtime_comparison: dict[str, Any] | None = None
        if key == "availability_pct":
            strict_budget = _availability_downtime_budget(strict_val)
            downtime_comparison = {"strict_budget": strict_budget}
            if t_val is not None:
                downtime_comparison["tech_budget"] = _availability_downtime_budget(t_val)
            if k_val is not None:
                downtime_comparison["kpi_budget"] = _availability_downtime_budget(k_val)
            extra_note = f"全年最大允许停机 {strict_budget['year_minutes']} 分钟（月均 {strict_budget['month_minutes']} 分钟）"
            if t_val is not None and k_val is not None and t_val != k_val:
                lo_min = Decimal(downtime_comparison["tech_budget"]["year_minutes"])
                hi_min = Decimal(downtime_comparison["kpi_budget"]["year_minutes"])
                if lo_min > hi_min:
                    lo_min, hi_min = hi_min, lo_min
                ratio_gap = _round2(hi_min / lo_min) if lo_min > 0 else Decimal("0")
                extra_note += f"；两口径年停机容忍度相差 {ratio_gap} 倍"
        elif status == "VALUE_CONFLICT":
            assert t_val is not None and k_val is not None
            diff = abs(t_val - k_val)
            extra_note = f"双口径差值 {diff}{unit}；若误按宽松口径投标/履约，将直接违约"
        elif status == "TECH_ONLY":
            extra_note = "绩效KPI未单列，但技术条款具合同约束力，必须纳入承诺底线"
        elif status == "KPI_ONLY":
            extra_note = "技术条款未单列，但绩效验收具一票考核效力，必须纳入承诺底线"
        elif status == "SCOPE_MISMATCH":
            extra_note = "数值相同但履约动作边界不同，应合并按更严格动作口径验收"

        op_symbol = "≥" if direction == "higher_is_better" else "≤"
        entry = {
            "metric_key": key,
            "label": label,
            "direction": direction,
            "unit": unit,
            "tech_value": str(t_val) if t_val is not None else None,
            "tech_ref": t.get("clause_ref") if t else None,
            "tech_scope": t_scope or None,
            "kpi_value": str(k_val) if k_val is not None else None,
            "kpi_ref": k.get("clause_ref") if k else None,
            "kpi_scope": k_scope or None,
            "status": status,
            "strict_floor_value": str(strict_val),
            "strict_floor_text": f"{op_symbol} {strict_val}{unit}",
            "winning_source": winning_source,
            "winning_ref": winning_ref,
            "downtime_budget": downtime_comparison,
            "risk_note": extra_note,
        }
        unified_table.append(entry)
        if status != "ALIGNED":
            conflicts.append(entry)

    # 跨条目语义口径冲突提示：downtime_onsite_min（仅到场定位）vs fault_location_fix_min（定位排除完成）
    semantic_advisories: list[dict[str, str]] = []
    if "downtime_onsite_min" in tech_map and "fault_location_fix_min" in kpi_map:
        onsite_v = _dec(tech_map["downtime_onsite_min"]["value"], "downtime_onsite_min")
        fix_v = _dec(kpi_map["fault_location_fix_min"]["value"], "fault_location_fix_min")
        semantic_advisories.append(
            {
                "code": "ONSITE_VS_FIX_ACTION_GAP",
                "title": "“到场定位”与“定位排除完成”动作边界差异",
                "detail": (
                    f"技术条款要求 {onsite_v} 分钟到达现场定位排除，绩效条款收紧为 {fix_v} 分钟内完成定位排除；"
                    "须按远程自动告警前置定位 + 现场 30 分钟内闭环排障兜底。"
                ),
            }
        )

    if "downtime_recovery_min" in tech_map and "emergency_response_min" in kpi_map:
        rec_v = _dec(tech_map["downtime_recovery_min"]["value"], "downtime_recovery_min")
        em_v = _dec(kpi_map["emergency_response_min"]["value"], "emergency_response_min")
        semantic_advisories.append(
            {
                "code": "LAYERED_RESPONSE_AND_RECOVERY",
                "title": "秒级/分钟级应急响应与恢复窗口衔接",
                "detail": (
                    f"应急响应（一般 ≤{em_v} 分钟）与最终恢复（≤{rec_v} 分钟）属于串联SLA，"
                    "不可用 15 分钟普通响应代替应急响应时限。"
                ),
            }
        )

    value_conflicts = sum(1 for c in conflicts if c["status"] == "VALUE_CONFLICT")
    single_side = sum(1 for c in conflicts if c["status"] in {"TECH_ONLY", "KPI_ONLY"})

    return {
        "summary": {
            "total_metrics": len(unified_table),
            "aligned_count": len(unified_table) - len(conflicts),
            "value_conflict_count": value_conflicts,
            "single_side_count": single_side,
            "scope_mismatch_count": sum(1 for c in conflicts if c["status"] == "SCOPE_MISMATCH"),
            "semantic_advisory_count": len(semantic_advisories),
        },
        "conflicts": conflicts,
        "semantic_advisories": semantic_advisories,
        "unified_strict_floor_table": unified_table,
    }


def run_audit(data: dict[str, Any], as_of_override: str | None = None) -> dict[str, Any]:
    payload = dict(data)
    if as_of_override:
        payload["as_of"] = as_of_override
    capacity = audit_capacity(payload)
    sla_reconciliation = reconcile_sla_kpi(payload)
    return {
        "skill_id": SKILL_ID,
        "version": SKILL_VERSION,
        "project_tag": str(payload.get("project_tag") or "UNSPECIFIED"),
        "generated_note": "确定性纯标准库引擎输出（从严兜底口径；演练/拟议参数已明确标注）。",
        "capacity_audit": capacity,
        "sla_kpi_reconciliation": sla_reconciliation,
    }


def render_markdown(report: dict[str, Any]) -> str:
    cap = report["capacity_audit"]
    sla = report["sla_kpi_reconciliation"]
    lines: list[str] = [
        f"# 政务云容量扩容 / 内存1:1不复用 / SLA与KPI冲突对账报告",
        "",
        f"- **项目代号**：`{report['project_tag']}`",
        f"- **基准日期**：`{cap['as_of']}`",
        f"- **综合风险等级**：**{cap['overall_severity']}**",
        f"- **摘要**：资源池 {cap['summary']['pool_count']} 个｜触发5日扩容 {cap['summary']['expansion_alert_count']} 项｜"
        f"内存超分红线违规 {cap['summary']['ram_violation_count']} 项｜"
        f"SLA/KPI 数值冲突 {sla['summary']['value_conflict_count']} 项｜单边条款 {sla['summary']['single_side_count']} 项",
        "",
        "## 一、资源池容量与 1:1 物理内存不复用审计",
        "",
        "| 资源池 | 类型 | 已分配 / 总量 | 利用率 | 距80%余量 | 20%突发上限 | 状态 | 触发标识 |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |",
    ]
    for p in cap["pools"]:
        flags = ", ".join(p["flags"]) if p["flags"] else "无"
        lines.append(
            f"| {p['name']} (`{p['pool_id']}`) | `{p['type']}` | "
            f"{p['allocated']} / {p['total']} {p['unit']} | **{p['utilization_pct']}%** | "
            f"{p['headroom_to_80pct']} {p['unit']} | {p['burst_check']['max_20pct_burst']} {p['unit']} | "
            f"`{p['severity']}` | {flags} |"
        )

    if cap["ram_violations"]:
        lines.extend(["", "### 红线警报：内存 1:1 物理独占不复用违规（严禁超分）", ""])
        for v in cap["ram_violations"]:
            lines.append(f"- **{v['pool_name']} (`{v['pool_id']}`)**：{'；'.join(v['violations'])}。处置：{v['remediation']}")

    if cap["expansion_tickets"]:
        lines.extend(
            [
                "",
                "### 5 个自然日扩容工单清单（≥80% 警戒线触发）",
                "",
                "| 工单号 | 资源池 | 当前利用率 | 截止日期（5自然日） | 建议目标总量 | 需增补量 | 备注 |",
                "| :--- | :--- | :---: | :---: | :---: | :---: | :--- |",
            ]
        )
        for t in cap["expansion_tickets"]:
            note = t["ram_1to1_note"] or f"扩容后目标利用率约 {t['target_post_utilization_pct']}%"
            lines.append(
                f"| `{t['ticket_id']}` | {t['pool_name']} | {t['utilization_pct']}% | "
                f"**{t['deadline_date']}** | {t['suggested_target_total']} | +{t['additional_needed']} | {note} |"
            )

    if cap["spec_findings"]:
        lines.extend(["", "### 规格与突发上限提示", ""])
        for f in cap["spec_findings"]:
            lines.append(f"- `[{f['severity']}]` **{f['pool_id']}**：{f['detail']}")

    me = cap["major_event_plan"]
    lines.extend(
        [
            "",
            "## 二、重点保障期（重保）1 小时主动扩容方案",
            "",
            f"- **重保模式**：{'已启用' if me['major_event_mode'] else '未启用'}（{me['event_name']}）",
            f"- **自动上调 SLA**：{me['scale_up_sla_minutes']} 分钟（红线 ≤ 60 分钟）",
            f"- **即时通知采购人**：{'是' if me['notify_buyer_immediately'] else '否'}｜**重保期禁公网运维**：{'已标记' if me['public_ops_banned'] else '未标记'}",
            f"- **五合一联动扩容项**：{'；'.join(me['five_in_one_checklist'])}",
            "",
        ]
    )
    if me["sla_violations"]:
        lines.append("**重保配置风险**：")
        for msg in me["sla_violations"]:
            lines.append(f"- {msg}")
        lines.append("")
    if me["scale_actions"]:
        lines.extend(
            [
                "| 资源池 | 当前总量 | 预测峰值 | 建议扩容差额 | 执行策略 |",
                "| :--- | :---: | :---: | :---: | :--- |",
            ]
        )
        for a in me["scale_actions"]:
            lines.append(
                f"| {a['pool_name']} | {a['current_total']} {a['unit']} | {a['peak_needed']} {a['unit']} | "
                f"+{a['scale_delta']} {a['unit']} | {a['mode']} |"
            )
        lines.append("")
    lines.append("**1 小时闭环执行节奏**：")
    for step in me["steps_1h"]:
        lines.append(f"- {step}")

    lines.extend(
        [
            "",
            "## 三、技术 SLA 与绩效 KPI 冲突对账（从严兜底统一承诺表）",
            "",
            "| 指标 | 技术SLA口径 | 绩效KPI口径 | 对账状态 | 从严兜底承诺 | 采纳依据 | 风险说明 |",
            "| :--- | :---: | :---: | :---: | :---: | :--- | :--- |",
        ]
    )
    for row in sla["unified_strict_floor_table"]:
        t_txt = f"{row['tech_value']}{row['unit']} (`{row['tech_ref']}`)" if row["tech_value"] is not None else "未单列"
        k_txt = f"{row['kpi_value']}{row['unit']} (`{row['kpi_ref']}`)" if row["kpi_value"] is not None else "未单列"
        lines.append(
            f"| {row['label']} | {t_txt} | {k_txt} | `{row['status']}` | "
            f"**{row['strict_floor_text']}** | {row['winning_source']} | {row['risk_note'] or '口径一致'} |"
        )

    if sla["semantic_advisories"]:
        lines.extend(["", "### 跨条款动作边界提示", ""])
        for adv in sla["semantic_advisories"]:
            lines.append(f"- **{adv['title']}** (`{adv['code']}`)：{adv['detail']}")

    lines.append("")
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="政务云 80%容量5日扩容 / 内存1:1不复用 / SLA与KPI冲突对账审计器"
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true", help="使用标讯 37540 脱敏演练数据运行")
    group.add_argument("--input", type=str, help="输入 JSON 文件路径")
    parser.add_argument("--format", choices=["json", "md"], default="md", help="输出格式（json 或 md）")
    parser.add_argument("--as-of", type=str, default=None, help="覆盖容量工单基准日期（YYYY-MM-DD）")
    parser.add_argument("--strict-exit", action="store_true", help="存在 CRITICAL 或数值冲突时返回退出码 2")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = Path(args.input).read_text(encoding="utf-8")
            data = json.loads(raw)
        report = run_audit(data, as_of_override=args.as_of)
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    if args.format == "json":
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(render_markdown(report))

    if args.strict_exit:
        has_critical = report["capacity_audit"]["overall_severity"] == "CRITICAL"
        has_conflict = report["sla_kpi_reconciliation"]["summary"]["value_conflict_count"] > 0
        if has_critical or has_conflict:
            return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
