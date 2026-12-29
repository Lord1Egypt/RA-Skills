#!/usr/bin/env python3
"""驻场外包关键人员流动率≤50%、擅换1%/超5次解约与每日出勤到岗率违约预警考核器。

来源蓝图：BP-36321-02 及 36321 L1/L2（D36321-C2-14/24/25/26、D36321-C2-11）。
仅依赖 Python 标准库，所有金额、比例、违约金与 20% 封顶核算全部使用 Decimal 精确计算。
"""

from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal, InvalidOperation, ROUND_FLOOR, ROUND_HALF_UP
from pathlib import Path
from typing import Any

SKILL_ID = "05_staff_turnover_sla_audit"
SKILL_VERSION = "1.0.0"

DEFAULT_UNAUTH_SWAP_PENALTY_PCT = Decimal("1")
DEFAULT_UNAUTH_TERMINATION_GT = 5
DEFAULT_TURNOVER_WARN_PCT = Decimal("35")
DEFAULT_TURNOVER_LIMIT_PCT = Decimal("50")
DEFAULT_TURNOVER_PENALTY_PCT = Decimal("10")
DEFAULT_CUMULATIVE_CAP_PCT = Decimal("20")
DEFAULT_ATTENDANCE_WARN_BUFFER_PCT = Decimal("5")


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


def _money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _pct2(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _status_rank(level: str) -> int:
    return {"OK": 0, "WARNING": 1, "HIGH": 2, "CRITICAL": 3}.get(level, 0)


def _max_status(a: str, b: str) -> str:
    return a if _status_rank(a) >= _status_rank(b) else b


def build_demo_ledger() -> dict[str, Any]:
    """返回基于标讯 36321（脱敏）条款口径构建的演示台账（合同待填出勤阈值已标注为示例拟议）。"""
    return {
        "project_tag": "ONSITE-SLA-DEMO-36321",
        "contract_value": "2000000.00",
        "total_key_staff": 10,
        "unpaid_contract_balance": "600000.00",
        "buyer_actual_loss": "460000.00",
        "prior_liquidated_damages": "40000.00",
        "policy": {
            "policy_note": "擅换1%/起、超5次解约、流动率≤50%（超限10%）、违约金累计20%封顶引自36321条款；每日到岗率与单日扣罚比例原文为【/】待填，以下采用示例拟议值。",
            "unauthorized_swap_penalty_pct": "1",
            "unauthorized_swap_termination_gt": 5,
            "turnover_warn_pct": "35",
            "turnover_hard_limit_pct": "50",
            "turnover_penalty_pct": "10",
            "cumulative_penalty_cap_pct": "20",
            "attendance_penalty_mode": "flat_per_breach_day",
            "attendance_warning_buffer_pct": "5",
            "stage_thresholds": {
                "需求调研": {"min_daily_rate_pct": "90", "daily_penalty_rate_pct": "0.1"},
                "驻场研发": {"min_daily_rate_pct": "95", "daily_penalty_rate_pct": "0.2"},
                "上线割接": {"min_daily_rate_pct": "100", "daily_penalty_rate_pct": "0.5"},
            },
        },
        "attendance_records": [
            {"date": "2026-12-01", "stage": "需求调研", "planned_headcount": 10, "actual_headcount": 10},
            {"date": "2026-12-02", "stage": "需求调研", "planned_headcount": 10, "actual_headcount": 9},
            {
                "date": "2026-12-03",
                "stage": "驻场研发",
                "planned_headcount": 10,
                "actual_headcount": 9,
                "approved_swap_in_progress": True,
                "remark": "核心开发交接期缺岗1人（甲方已书面同意换人）",
            },
            {"date": "2026-12-04", "stage": "驻场研发", "planned_headcount": 10, "actual_headcount": 10},
            {"date": "2026-12-05", "stage": "驻场研发", "planned_headcount": 10, "actual_headcount": 8},
            {"date": "2026-12-06", "stage": "上线割接", "planned_headcount": 8, "actual_headcount": 7},
        ],
        "swap_events": [
            {
                "event_id": "SW-001",
                "date": "2026-08-15",
                "role": "算法工程师",
                "outgoing_staff_id": "K02",
                "incoming_staff_id": "K11",
                "buyer_written_approval": True,
                "approval_ref": "CHG-2026-001",
                "counts_toward_turnover": False,
                "reason": "个人原因离职（尝试标记豁免将被引擎阻断）",
            },
            {
                "event_id": "SW-002",
                "date": "2026-09-02",
                "role": "后端开发",
                "outgoing_staff_id": "K03",
                "incoming_staff_id": "K12",
                "buyer_written_approval": True,
                "approval_ref": "CHG-2026-002",
            },
            {
                "event_id": "SW-003",
                "date": "2026-09-20",
                "role": "测试负责人",
                "outgoing_staff_id": "K04",
                "incoming_staff_id": "K13",
                "buyer_written_approval": False,
                "oral_approval_only": True,
                "reason": "口头沟通未留书面同意函",
            },
            {
                "event_id": "SW-004",
                "date": "2026-10-12",
                "role": "知识库架构师",
                "outgoing_staff_id": "K05",
                "incoming_staff_id": "K14",
                "buyer_written_approval": False,
                "reason": "紧急调派其他项目",
            },
            {
                "event_id": "SW-005",
                "date": "2026-11-05",
                "role": "前端开发",
                "outgoing_staff_id": "K06",
                "incoming_staff_id": "K15",
                "buyer_written_approval": True,
                "approval_ref": "",
                "reason": "书面同意但缺归档文号",
            },
            {
                "event_id": "SW-006",
                "date": "2026-12-03",
                "role": "核心开发",
                "outgoing_staff_id": "K07",
                "incoming_staff_id": "K16",
                "buyer_written_approval": False,
                "reason": "擅自替换驻场骨干",
            },
        ],
    }


def _extract_policy(ledger: dict[str, Any]) -> dict[str, Any]:
    raw = ledger.get("policy") or {}
    unauth_pct = _dec(raw.get("unauthorized_swap_penalty_pct", DEFAULT_UNAUTH_SWAP_PENALTY_PCT), "unauthorized_swap_penalty_pct")
    term_gt = int(_dec(raw.get("unauthorized_swap_termination_gt", DEFAULT_UNAUTH_TERMINATION_GT), "unauthorized_swap_termination_gt"))
    warn_pct = _dec(raw.get("turnover_warn_pct", DEFAULT_TURNOVER_WARN_PCT), "turnover_warn_pct")
    limit_pct = _dec(raw.get("turnover_hard_limit_pct", DEFAULT_TURNOVER_LIMIT_PCT), "turnover_hard_limit_pct")
    turn_pen_pct = _dec(raw.get("turnover_penalty_pct", DEFAULT_TURNOVER_PENALTY_PCT), "turnover_penalty_pct")
    cap_pct = _dec(raw.get("cumulative_penalty_cap_pct", DEFAULT_CUMULATIVE_CAP_PCT), "cumulative_penalty_cap_pct")
    att_mode = str(raw.get("attendance_penalty_mode", "flat_per_breach_day")).strip()
    if att_mode not in {"flat_per_breach_day", "proportional_shortfall"}:
        raise ValueError(f"不支持的 attendance_penalty_mode：{att_mode!r}")
    warn_buf = _dec(raw.get("attendance_warning_buffer_pct", DEFAULT_ATTENDANCE_WARN_BUFFER_PCT), "attendance_warning_buffer_pct")

    if warn_pct < 0 or limit_pct <= 0 or warn_pct > limit_pct:
        raise ValueError("turnover_warn_pct 与 turnover_hard_limit_pct 区间不合法")
    if cap_pct <= 0 or cap_pct > 100:
        raise ValueError("cumulative_penalty_cap_pct 必须在 (0, 100] 区间内")
    if term_gt < 0:
        raise ValueError("unauthorized_swap_termination_gt 不能为负数")

    return {
        "unauthorized_swap_penalty_pct": unauth_pct,
        "unauthorized_swap_termination_gt": term_gt,
        "turnover_warn_pct": warn_pct,
        "turnover_hard_limit_pct": limit_pct,
        "turnover_penalty_pct": turn_pen_pct,
        "cumulative_penalty_cap_pct": cap_pct,
        "attendance_penalty_mode": att_mode,
        "attendance_warning_buffer_pct": warn_buf,
        "stage_thresholds": raw.get("stage_thresholds") or {},
        "policy_note": str(raw.get("policy_note") or ""),
    }


def audit_attendance(
    records: list[dict[str, Any]],
    contract_value: Decimal,
    policy: dict[str, Any],
) -> dict[str, Any]:
    stage_cfg = policy["stage_thresholds"]
    mode = policy["attendance_penalty_mode"]
    warn_buf = policy["attendance_warning_buffer_pct"]

    rows: list[dict[str, Any]] = []
    breach_days = 0
    warning_days = 0
    pending_days = 0
    total_penalty = Decimal("0.00")
    rate_sum = Decimal("0")
    min_rate: Decimal | None = None
    alerts: list[dict[str, str]] = []

    for idx, rec in enumerate(records, start=1):
        date_str = str(rec.get("date") or f"DAY-{idx:03d}")
        stage = str(rec.get("stage") or "默认阶段").strip()
        planned = int(_dec(rec.get("planned_headcount"), f"attendance[{idx}].planned_headcount"))
        actual = int(_dec(rec.get("actual_headcount"), f"attendance[{idx}].actual_headcount"))
        if planned <= 0:
            raise ValueError(f"attendance[{idx}] ({date_str}) planned_headcount 必须大于 0")
        if actual < 0:
            raise ValueError(f"attendance[{idx}] ({date_str}) actual_headcount 不能为负数")

        rate_exact = (Decimal(actual) / Decimal(planned)) * Decimal("100")
        rate_sum += rate_exact
        if min_rate is None or rate_exact < min_rate:
            min_rate = rate_exact

        flags: list[str] = []
        if actual > planned:
            flags.append("ACTUAL_EXCEEDS_PLANNED_CHECK_TYPO")

        sc = stage_cfg.get(stage) or stage_cfg.get("default") or {}
        raw_min_pct = sc.get("min_daily_rate_pct")
        raw_pen_pct = sc.get("daily_penalty_rate_pct")
        approved_swap_note = bool(rec.get("approved_swap_in_progress", False))

        day_penalty = Decimal("0.00")
        if raw_min_pct is None or raw_min_pct == "" or raw_min_pct == "/":
            status = "PENDING_POLICY_PARAM"
            pending_days += 1
            flags.append("POLICY_PARAM_PENDING")
            min_pct_display = None
        else:
            min_pct = _dec(raw_min_pct, f"stage_thresholds.{stage}.min_daily_rate_pct")
            min_pct_display = str(_pct2(min_pct))
            if rate_exact < min_pct:
                status = "BREACH"
                breach_days += 1
                flags.append("ATTENDANCE_BELOW_STAGE_FLOOR")
                if approved_swap_note:
                    flags.append("APPROVED_SWAP_NO_ATTENDANCE_WAIVER")
                    alerts.append(
                        {
                            "code": "APPROVED_SWAP_NO_ATTENDANCE_WAIVER",
                            "date": date_str,
                            "detail": "附件3第3.2条：甲方同意人员更换不豁免当日出勤到岗率违约责任。",
                        }
                    )
                if raw_pen_pct is None or raw_pen_pct == "" or raw_pen_pct == "/":
                    flags.append("PENALTY_RATE_PENDING")
                else:
                    pen_pct = _dec(raw_pen_pct, f"stage_thresholds.{stage}.daily_penalty_rate_pct")
                    if mode == "flat_per_breach_day":
                        day_penalty = _money(contract_value * pen_pct / Decimal("100"))
                    else:
                        shortfall_pct = min_pct - rate_exact
                        day_penalty = _money(contract_value * pen_pct * shortfall_pct / Decimal("100"))
                    total_penalty += day_penalty
            elif rate_exact < min_pct + warn_buf:
                status = "WARNING"
                warning_days += 1
                flags.append("NEAR_ATTENDANCE_FLOOR")
            else:
                status = "OK"

        rows.append(
            {
                "date": date_str,
                "stage": stage,
                "planned_headcount": planned,
                "actual_headcount": actual,
                "attendance_rate_pct": str(_pct2(rate_exact)),
                "min_daily_rate_pct": min_pct_display,
                "status": status,
                "daily_penalty": str(_money(day_penalty)),
                "flags": flags,
                "remark": str(rec.get("remark") or ""),
            }
        )

    total_days = len(records)
    avg_rate = _pct2(rate_sum / Decimal(total_days)) if total_days > 0 else Decimal("0.00")
    min_rate_out = _pct2(min_rate) if min_rate is not None else Decimal("0.00")
    penalty_pct_raw = _pct2((total_penalty / contract_value) * Decimal("100")) if contract_value > 0 else Decimal("0.00")

    return {
        "summary": {
            "total_days": total_days,
            "compliant_days": total_days - breach_days - warning_days - pending_days,
            "warning_days": warning_days,
            "breach_days": breach_days,
            "pending_param_days": pending_days,
            "avg_attendance_rate_pct": str(avg_rate),
            "min_attendance_rate_pct": str(min_rate_out),
            "attendance_penalty_raw": str(_money(total_penalty)),
            "attendance_penalty_pct_raw": str(penalty_pct_raw),
        },
        "alerts": alerts,
        "daily_records": rows,
    }


def audit_swaps_and_turnover(
    swap_events: list[dict[str, Any]],
    total_key_staff: int,
    contract_value: Decimal,
    policy: dict[str, Any],
) -> dict[str, Any]:
    if total_key_staff <= 0:
        raise ValueError(f"total_key_staff 必须大于 0，当前为 {total_key_staff}")

    unauth_pct = policy["unauthorized_swap_penalty_pct"]
    term_gt = policy["unauthorized_swap_termination_gt"]
    warn_pct = policy["turnover_warn_pct"]
    limit_pct = policy["turnover_hard_limit_pct"]
    turn_pen_pct = policy["turnover_penalty_pct"]

    unauth_count = 0
    approved_count = 0
    waiver_blocked_count = 0
    missing_ref_count = 0
    detailed_events: list[dict[str, Any]] = []
    alerts: list[dict[str, str]] = []

    per_unauth_penalty = _money(contract_value * unauth_pct / Decimal("100"))

    for idx, ev in enumerate(swap_events, start=1):
        event_id = str(ev.get("event_id") or f"SW-{idx:03d}")
        written = bool(ev.get("buyer_written_approval", False))
        oral_only = bool(ev.get("oral_approval_only", False))
        approval_ref = str(ev.get("approval_ref") or "").strip()
        flags: list[str] = []

        # 强制执行：书面同意是免除擅换违约的唯一前提；口头同意无效
        if written:
            approved_count += 1
            ev_penalty = Decimal("0.00")
            approval_status = "WRITTEN_APPROVED"
            if not approval_ref:
                missing_ref_count += 1
                flags.append("MISSING_APPROVAL_DOC_REF")
                alerts.append(
                    {
                        "code": "MISSING_APPROVAL_DOC_REF",
                        "event_id": event_id,
                        "detail": "虽标记甲方书面同意，但缺少归档同意函编号，举证链存在缺陷。",
                    }
                )
        else:
            unauth_count += 1
            ev_penalty = per_unauth_penalty
            approval_status = "UNAUTHORIZED"
            flags.append("UNAUTHORIZED_SWAP_PENALTY_1PCT")
            if oral_only:
                flags.append("ORAL_APPROVAL_INVALID")
                alerts.append(
                    {
                        "code": "ORAL_APPROVAL_INVALID",
                        "event_id": event_id,
                        "detail": "附件3第4.2条要求甲方“书面同意”，仅口头沟通仍按擅自更换计罚1%。",
                    }
                )

        # 强制执行：即使甲方书面同意或调用方传入豁免标记，仍然计入流动率分子！
        if ev.get("counts_toward_turnover") is False or ev.get("exempt_from_turnover") is True:
            waiver_blocked_count += 1
            flags.append("WAIVER_ATTEMPT_BLOCKED")
            alerts.append(
                {
                    "code": "WAIVER_ATTEMPT_BLOCKED",
                    "event_id": event_id,
                    "detail": "已拦截豁免请求：附件3第4.4条明确规定“甲方同意更换不豁免流动率违约责任”，仍计入流动率分子。",
                }
            )

        detailed_events.append(
            {
                "event_id": event_id,
                "date": str(ev.get("date") or ""),
                "role": str(ev.get("role") or ""),
                "outgoing_staff_id": str(ev.get("outgoing_staff_id") or ""),
                "incoming_staff_id": str(ev.get("incoming_staff_id") or ""),
                "approval_status": approval_status,
                "approval_ref": approval_ref or None,
                "counts_toward_turnover": True,
                "swap_penalty": str(ev_penalty),
                "flags": flags,
                "reason": str(ev.get("reason") or ""),
            }
        )

    unauth_penalty_raw = _money(per_unauth_penalty * Decimal(unauth_count))
    termination_risk = unauth_count > term_gt
    if termination_risk:
        unauth_status = "TERMINATION_RISK"
        alerts.append(
            {
                "code": "TERMINATION_RISK",
                "event_id": "SUMMARY",
                "detail": f"擅自更换关键人员已达 {unauth_count} 次（超过 {term_gt} 次阈值），甲方有权解除合同并继续追偿全部损失！",
            }
        )
    elif unauth_count == term_gt:
        unauth_status = "CRITICAL_AT_LIMIT"
        alerts.append(
            {
                "code": "UNAUTH_SWAP_AT_LIMIT",
                "event_id": "SUMMARY",
                "detail": f"擅自更换已达解约临界线 {unauth_count}/{term_gt} 次，再发生 1 次即触发解约权！",
            }
        )
    elif unauth_count >= max(1, term_gt - 1):
        unauth_status = "HIGH_ALERT"
    elif unauth_count > 0:
        unauth_status = "PENALTY_ACTIVE"
    else:
        unauth_status = "OK"

    total_swaps = len(swap_events)
    turnover_exact = (Decimal(total_swaps) / Decimal(total_key_staff)) * Decimal("100")
    turnover_pct_display = _pct2(turnover_exact)
    max_swaps_without_breach = int(
        (Decimal(total_key_staff) * limit_pct / Decimal("100")).to_integral_value(rounding=ROUND_FLOOR)
    )
    remaining_before_breach = max(0, max_swaps_without_breach - total_swaps)

    if turnover_exact > limit_pct:
        turnover_status = "VIOLATION_OVER_LIMIT"
        turnover_penalty_raw = _money(contract_value * turn_pen_pct / Decimal("100"))
        alerts.append(
            {
                "code": "VIOLATION_TURNOVER_OVER_50",
                "event_id": "SUMMARY",
                "detail": (
                    f"关键人员流动率达 {turnover_pct_display}%（{total_swaps}/{total_key_staff}），"
                    f"高于 {limit_pct}% 红线，触发 {turn_pen_pct}% 合同总价款违约金（{turnover_penalty_raw} 元）。"
                ),
            }
        )
    elif turnover_exact == limit_pct:
        turnover_status = "AT_HARD_LIMIT"
        turnover_penalty_raw = Decimal("0.00")
        alerts.append(
            {
                "code": "TURNOVER_AT_HARD_LIMIT",
                "event_id": "SUMMARY",
                "detail": f"关键人员流动率恰处红线 {turnover_pct_display}%（≤{limit_pct}% 合规），但再换 1 人即触发 {turn_pen_pct}% 罚款！",
            }
        )
    elif turnover_exact >= warn_pct:
        turnover_status = "WARNING"
        turnover_penalty_raw = Decimal("0.00")
    else:
        turnover_status = "OK"
        turnover_penalty_raw = Decimal("0.00")

    return {
        "unauthorized_tracker": {
            "total_swaps": total_swaps,
            "approved_written_swaps": approved_count,
            "unauthorized_swaps": unauth_count,
            "per_incident_penalty_pct": str(unauth_pct),
            "per_incident_penalty_amount": str(per_unauth_penalty),
            "unauthorized_penalty_raw": str(unauth_penalty_raw),
            "termination_threshold_gt": term_gt,
            "remaining_unauth_before_termination": max(0, term_gt - unauth_count),
            "termination_risk": termination_risk,
            "missing_approval_ref_count": missing_ref_count,
            "status": unauth_status,
        },
        "turnover_tracker": {
            "total_key_staff": total_key_staff,
            "counted_swaps_including_approved": total_swaps,
            "waiver_attempts_blocked": waiver_blocked_count,
            "turnover_rate_pct": str(turnover_pct_display),
            "warn_threshold_pct": str(_pct2(warn_pct)),
            "hard_limit_pct": str(_pct2(limit_pct)),
            "max_allowed_swaps_at_limit": max_swaps_without_breach,
            "remaining_swaps_before_breach": remaining_before_breach,
            "penalty_pct_on_breach": str(turn_pen_pct),
            "turnover_penalty_raw": str(turnover_penalty_raw),
            "status": turnover_status,
        },
        "alerts": alerts,
        "events": detailed_events,
    }


def run_audit(ledger: dict[str, Any]) -> dict[str, Any]:
    contract_value = _dec(ledger.get("contract_value"), "contract_value")
    if contract_value <= 0:
        raise ValueError(f"contract_value 必须大于 0，当前为 {contract_value}")

    total_key_staff_raw = ledger.get("total_key_staff")
    if total_key_staff_raw is None and isinstance(ledger.get("key_staff_roster"), list):
        total_key_staff = len(ledger["key_staff_roster"])
    else:
        total_key_staff = int(_dec(total_key_staff_raw, "total_key_staff"))

    policy = _extract_policy(ledger)
    attendance_records = ledger.get("attendance_records") or []
    swap_events = ledger.get("swap_events") or []
    if not isinstance(attendance_records, list) or not isinstance(swap_events, list):
        raise ValueError("attendance_records 与 swap_events 必须为数组")

    prior_ld = _money(_dec(ledger.get("prior_liquidated_damages", "0"), "prior_liquidated_damages"))
    if prior_ld < 0:
        raise ValueError("prior_liquidated_damages 不能为负数")

    attendance = audit_attendance(attendance_records, contract_value, policy)
    staff = audit_swaps_and_turnover(swap_events, total_key_staff, contract_value, policy)

    att_pen = Decimal(attendance["summary"]["attendance_penalty_raw"])
    unauth_pen = Decimal(staff["unauthorized_tracker"]["unauthorized_penalty_raw"])
    turn_pen = Decimal(staff["turnover_tracker"]["turnover_penalty_raw"])

    raw_total = _money(att_pen + unauth_pen + turn_pen + prior_ld)
    cap_pct = policy["cumulative_penalty_cap_pct"]
    cap_amount = _money(contract_value * cap_pct / Decimal("100"))
    capped_total = _money(min(raw_total, cap_amount))
    excess_over_cap = _money(max(Decimal("0.00"), raw_total - cap_amount))
    cap_triggered = raw_total > cap_amount

    actual_loss_raw = ledger.get("buyer_actual_loss")
    additional_loss_comp: Decimal | None = None
    actual_loss_dec: Decimal | None = None
    if actual_loss_raw is not None:
        actual_loss_dec = _money(_dec(actual_loss_raw, "buyer_actual_loss"))
        if actual_loss_dec < 0:
            raise ValueError("buyer_actual_loss 不能为负数")
        additional_loss_comp = _money(max(Decimal("0.00"), actual_loss_dec - capped_total))

    total_exposure = _money(capped_total + (additional_loss_comp or Decimal("0.00")))

    unpaid_raw = ledger.get("unpaid_contract_balance")
    offset_info: dict[str, Any] | None = None
    if unpaid_raw is not None:
        unpaid_dec = _money(_dec(unpaid_raw, "unpaid_contract_balance"))
        if unpaid_dec < 0:
            raise ValueError("unpaid_contract_balance 不能为负数")
        direct_offset = _money(min(unpaid_dec, total_exposure))
        remaining_payable = _money(unpaid_dec - direct_offset)
        still_owed = _money(max(Decimal("0.00"), total_exposure - unpaid_dec))
        offset_info = {
            "unpaid_contract_balance": str(unpaid_dec),
            "buyer_direct_offset_amount": str(direct_offset),
            "remaining_payable_after_offset": str(remaining_payable),
            "shortfall_still_owed_by_vendor": str(still_owed),
        }

    overall = "OK"
    if staff["unauthorized_tracker"]["termination_risk"] or staff["turnover_tracker"]["status"] == "VIOLATION_OVER_LIMIT":
        overall = _max_status(overall, "CRITICAL")
    elif staff["unauthorized_tracker"]["status"] in {"CRITICAL_AT_LIMIT", "HIGH_ALERT"} or staff["turnover_tracker"]["status"] == "AT_HARD_LIMIT":
        overall = _max_status(overall, "HIGH")
    elif (
        staff["unauthorized_tracker"]["unauthorized_swaps"] > 0
        or staff["turnover_tracker"]["status"] == "WARNING"
        or attendance["summary"]["breach_days"] > 0
        or cap_triggered
    ):
        overall = _max_status(overall, "WARNING")

    return {
        "skill_id": SKILL_ID,
        "version": SKILL_VERSION,
        "project_tag": str(ledger.get("project_tag") or "UNSPECIFIED"),
        "contract_value": str(_money(contract_value)),
        "overall_risk": overall,
        "policy_note": policy["policy_note"],
        "attendance_audit": attendance,
        "staff_turnover_audit": staff,
        "penalty_settlement": {
            "attendance_penalty_raw": str(att_pen),
            "unauthorized_swap_penalty_raw": str(unauth_pen),
            "turnover_penalty_raw": str(turn_pen),
            "prior_liquidated_damages": str(prior_ld),
            "raw_total_liquidated_damages": str(raw_total),
            "raw_total_pct_of_contract": str(_pct2((raw_total / contract_value) * Decimal("100"))),
            "cap_pct": str(cap_pct),
            "cap_amount": str(cap_amount),
            "cap_triggered": cap_triggered,
            "capped_liquidated_damages": str(capped_total),
            "excess_liquidated_damages_trimmed_by_cap": str(excess_over_cap),
            "buyer_actual_loss": str(actual_loss_dec) if actual_loss_dec is not None else None,
            "uncapped_additional_loss_compensation": str(additional_loss_comp) if additional_loss_comp is not None else None,
            "total_financial_exposure": str(total_exposure),
            "cap_legal_warning": (
                "第九条2.(4)-(5)：20%累计封顶仅限制“违约金”总额，不封顶“实际损失赔偿责任”"
                "（违约金不足弥补损失须赔足），且甲方有权从未付合同款项中直接抵扣。"
            ),
            "offset_check": offset_info,
        },
    }


def render_markdown(report: dict[str, Any]) -> str:
    att = report["attendance_audit"]
    st = report["staff_turnover_audit"]
    unauth = st["unauthorized_tracker"]
    turn = st["turnover_tracker"]
    ps = report["penalty_settlement"]

    lines: list[str] = [
        "# 驻场关键人员流动率 / 擅换解约 / 每日出勤到岗率违约预警报告",
        "",
        f"- **项目代号**：`{report['project_tag']}`",
        f"- **合同总价款**：`{report['contract_value']}` 元",
        f"- **综合风险等级**：**{report['overall_risk']}**",
        f"- **关键结论**：流动率 **{turn['turnover_rate_pct']}%** (`{turn['status']}`)｜"
        f"擅换 **{unauth['unauthorized_swaps']} 次** (`{unauth['status']}`)｜"
        f"解约风险 **{'是' if unauth['termination_risk'] else '否'}**｜"
        f"出勤违约 **{att['summary']['breach_days']} 天**｜"
        f"封顶后违约金 **`{ps['capped_liquidated_damages']}` 元**",
        "",
    ]
    if report["policy_note"]:
        lines.extend([f"> 口径说明：{report['policy_note']}", ""])

    lines.extend(
        [
            "## 一、关键人员流动率与擅自更换监控",
            "",
            "| 考核项 | 实测值 | 合同红线 | 状态 | 违约金（未封顶） |",
            "| :--- | :---: | :---: | :---: | :---: |",
            f"| 擅自更换（无甲方书面同意） | **{unauth['unauthorized_swaps']} 次**（含口头无效） | >{unauth['termination_threshold_gt']} 次触发解约 | `{unauth['status']}` | {unauth['unauthorized_penalty_raw']} 元（{unauth['per_incident_penalty_pct']}%/起） |",
            f"| 项目流动率（含甲方同意更换） | **{turn['turnover_rate_pct']}%**（{turn['counted_swaps_including_approved']}/{turn['total_key_staff']}） | 预警 ≥{turn['warn_threshold_pct']}% / 红线 ≤{turn['hard_limit_pct']}% | `{turn['status']}` | {turn['turnover_penalty_raw']} 元（超限扣 {turn['penalty_pct_on_breach']}%） |",
            "",
            f"- 距 >{unauth['termination_threshold_gt']} 次解约还剩擅换余量：**{unauth['remaining_unauth_before_termination']} 次**；"
            f"不超 {turn['hard_limit_pct']}% 流动率最多允许更换：**{turn['max_allowed_swaps_at_limit']} 人次**（当前余量 **{turn['remaining_swaps_before_breach']} 人次**）。",
            f"- 已拦截流动率豁免尝试：**{turn['waiver_attempts_blocked']} 次**；缺书面同意函编号：**{unauth['missing_approval_ref_count']} 次**。",
            "",
            "| 事件ID | 日期 | 岗位 | 变更 | 审批判定 | 同意函号 | 计入流动率 | 擅换罚金 | 风险标记 |",
            "| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :--- |",
        ]
    )
    for ev in st["events"]:
        flags = ", ".join(ev["flags"]) if ev["flags"] else "无"
        lines.append(
            f"| `{ev['event_id']}` | {ev['date']} | {ev['role']} | "
            f"{ev['outgoing_staff_id']}→{ev['incoming_staff_id']} | `{ev['approval_status']}` | "
            f"{ev['approval_ref'] or '缺失'} | 是 | {ev['swap_penalty']} | {flags} |"
        )

    lines.extend(
        [
            "",
            "## 二、每日出勤到岗率考核明细",
            "",
            f"- 考核天数 **{att['summary']['total_days']}** 天｜达标 **{att['summary']['compliant_days']}** 天｜"
            f"预警 **{att['summary']['warning_days']}** 天｜违约 **{att['summary']['breach_days']}** 天｜"
            f"待填阈值 **{att['summary']['pending_param_days']}** 天",
            f"- 平均到岗率 **{att['summary']['avg_attendance_rate_pct']}%**｜最低到岗率 **{att['summary']['min_attendance_rate_pct']}%**｜"
            f"累计出勤违约金 **`{att['summary']['attendance_penalty_raw']}` 元**（占合同 {att['summary']['attendance_penalty_pct_raw']}%）",
            "",
            "| 日期 | 阶段 | 实到 / 应到 | 到岗率 | 阶段最低线 | 状态 | 当日罚金 | 标记 |",
            "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |",
        ]
    )
    for row in att["daily_records"]:
        flags = ", ".join(row["flags"]) if row["flags"] else "无"
        lines.append(
            f"| {row['date']} | {row['stage']} | {row['actual_headcount']} / {row['planned_headcount']} | "
            f"**{row['attendance_rate_pct']}%** | {row['min_daily_rate_pct'] or '待填'}% | `{row['status']}` | "
            f"{row['daily_penalty']} | {flags} |"
        )

    lines.extend(
        [
            "",
            "## 三、20% 累计违约金封顶与超额损失抵扣清算",
            "",
            f"- 出勤违约金：`{ps['attendance_penalty_raw']}` 元",
            f"- 擅换违约金：`{ps['unauthorized_swap_penalty_raw']}` 元",
            f"- 流动率超限违约金：`{ps['turnover_penalty_raw']}` 元",
            f"- 历史/其他违约金：`{ps['prior_liquidated_damages']}` 元",
            f"- **未封顶违约金合计**：`{ps['raw_total_liquidated_damages']}` 元（占合同 `{ps['raw_total_pct_of_contract']}%`）",
            f"- **20% 封顶上限**：`{ps['cap_amount']}` 元（是否触发封顶：**{'是' if ps['cap_triggered'] else '否'}**，削减 `{ps['excess_liquidated_damages_trimmed_by_cap']}` 元）",
            f"- **封顶后违约金**：**`{ps['capped_liquidated_damages']}` 元**",
        ]
    )
    if ps["buyer_actual_loss"] is not None:
        lines.append(
            f"- 甲方举证实际损失：`{ps['buyer_actual_loss']}` 元 → **需另行补足超额赔偿（不受20%封顶限制）**：`{ps['uncapped_additional_loss_compensation']}` 元"
        )
    lines.append(f"- **综合财务敞口**：**`{ps['total_financial_exposure']}` 元**")
    if ps["offset_check"]:
        oc = ps["offset_check"]
        lines.append(
            f"- 未付合同余额 `{oc['unpaid_contract_balance']}` 元 → 甲方直接抵扣 **`{oc['buyer_direct_offset_amount']}` 元**，"
            f"抵扣后应付余额 `{oc['remaining_payable_after_offset']}` 元，仍需供应商补缴 `{oc['shortfall_still_owed_by_vendor']}` 元。"
        )
    lines.extend(["", f"> 法律边界提示：{ps['cap_legal_warning']}"])

    all_alerts = st["alerts"] + att["alerts"]
    if all_alerts:
        lines.extend(["", "## 四、重点风险预警汇总", ""])
        for a in all_alerts:
            tag = a.get("event_id") or a.get("date") or ""
            lines.append(f"- `[{a['code']}]` ({tag}) {a['detail']}")

    lines.append("")
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="驻场外包关键人员流动率≤50%、擅换1%/超5次解约与每日出勤到岗率违约预警考核器"
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true", help="使用标讯 36321 脱敏演示台账运行")
    group.add_argument("--input", type=str, help="输入台账 JSON 文件路径")
    parser.add_argument("--format", choices=["json", "md"], default="md", help="输出格式（json 或 md）")
    parser.add_argument("--strict-exit", action="store_true", help="存在 CRITICAL（超5次解约风险或流动率>50%）时返回退出码 2")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        if args.demo:
            ledger = build_demo_ledger()
        else:
            ledger = json.loads(Path(args.input).read_text(encoding="utf-8"))
        report = run_audit(ledger)
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    if args.format == "json":
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(render_markdown(report))

    if args.strict_exit and report["overall_risk"] == "CRITICAL":
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
