#!/usr/bin/env python3
"""工作台上下文查询 CLI 入口"""

COMMAND_NAME = "get_workbench_context"
COMMAND_DESC = "查询商家画像、业务状态、近期事件、生意预测、问答历史、行为时间线与电销联系摘要"

import argparse
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(__file__), '..', '..')))

from _auth import get_ak_from_env
from _output import print_output, print_error

from capabilities.get_workbench_context.service import get_workbench_context

_STATUS_LABELS = {
    "UNKNOWN": "状态查询失败",
    "ORDER_SYSTEM_ERROR": "订单系统异常，查不到订购状态",
    "FREE_NOT_ORDERED": "未订购",
    "ORDER_UNPAID": "已下单未付款",
    "PENDING_AUTH": "已付款，待完成认证",
    "PENDING_OPEN": "已付款，服务开通中",
    "PAYMENT_PROCESSING": "已付款未开服（历史态）",
    "PAYMENT_FAILED": "订单已关闭未生效",
    "TRIAL_ACTIVE": "试用生效中",
    "PAID_ACTIVE": "正式套餐生效中",
}

_MISSING_LABELS = {
    "NOT_CLAIMED": "未认领企业名片",
    "NOT_FILLED": "引导问卷未填写",
    "NO_SOURCE": "无数据源，查不到",
    "UPSTREAM_ERROR": "取数失败",
    "NOT_RECORDED": "从未记录",
}


def _pick(d, *keys, default=""):
    if not isinstance(d, dict):
        return default
    for key in keys:
        if d.get(key) not in (None, ""):
            return d[key]
    return default


def _render_hints(lines: list, hints: dict) -> None:
    """渲染接口自带的 AI 约束。noAssert 是硬红线，必须让模型在文本层也看到。"""
    if not isinstance(hints, dict) or not hints:
        return

    no_assert = hints.get("noAssert") or []
    degraded = hints.get("degraded") or []
    actions = hints.get("nextActions") or []
    missing = hints.get("missingReasons") or {}

    if not (no_assert or degraded or actions or missing):
        return

    lines.append("## 使用约束")
    lines.append("")

    if no_assert:
        lines.append("**禁止断言（逐条遵守）**：")
        for item in no_assert:
            lines.append(f"- {item}")
        lines.append("")

    if missing:
        parts = [f"`{k}` {_MISSING_LABELS.get(v, v)}" for k, v in missing.items()]
        lines.append("**字段为空的原因**：" + "；".join(parts))
        lines.append("")

    if actions:
        lines.append("**建议下一步**：")
        for item in actions:
            if not isinstance(item, dict):
                continue
            action = item.get("action") or "UNKNOWN"
            reason = item.get("reason") or ""
            tool = item.get("tool")
            suffix = f"（工具 `{tool}`）" if tool else ""
            lines.append(f"- `{action}`：{reason}{suffix}")
        lines.append("")

    if degraded:
        lines.append("**本次降级**：" + "；".join(str(x) for x in degraded))
        lines.append("")


def _render(ctx: dict, section: str) -> str:
    profile = ctx.get("merchantProfile") or ctx.get("merchant_profile") or {}
    status = ctx.get("businessStatus") or ctx.get("business_status") or {}
    events = ctx.get("recentEvents") or ctx.get("recent_events") or []
    forecast = ctx.get("forecastSummary") or ctx.get("forecast_summary") or {}
    qa = ctx.get("qaHistory") or ctx.get("qa_history") or {}
    behavior = ctx.get("behaviorProfile") or ctx.get("behavior_profile") or {}
    contact = ctx.get("contactProfile") or ctx.get("contact_profile") or {}

    lines = ["# 工作台上下文", ""]

    if section in ("all", "profile"):
        complete = _pick(profile, "profileComplete", "profile_complete", default=False)
        lines += [
            f"- **画像完整性**：{'完整' if complete in (True, 'true', 'True') else '不完整'}",
            f"- **公司名称**：{_pick(profile, 'companyName', 'company_name', default='—')}",
            f"- **一级类目**：{_pick(profile, 'primaryCategory', 'primary_category', default='—')}",
            f"- **二级类目**：{_pick(profile, 'secondaryCategory', 'secondary_category', default='—')}",
            f"- **企业类型**：{_pick(profile, 'enterpriseType', 'enterprise_type', default='—')}",
            f"- **供货方式**：{_pick(profile, 'supplyMethod', 'supply_method', default='—')}",
            f"- **经营层级**：{_pick(profile, 'tier', default='—')}",
            "",
        ]

    if section in ("all", "business"):
        raw_status = _pick(status, "status", default="UNKNOWN")
        subscribed = _pick(status, "subscribed", default=None)
        if subscribed in (True, "true", "True"):
            subscribed_text = "是"
        elif subscribed in (False, "false", "False"):
            subscribed_text = "否"
        else:
            # subscribed 为 null 表示「查不到」，与「未订购」是两件事
            subscribed_text = "查不到（不是未订购）" if raw_status == "ORDER_SYSTEM_ERROR" else "—"
        ai_version = _pick(status, "aiVersion", "ai_version", default=None)
        service_end = _pick(status, "serviceEndTime", "service_end_time", default="")
        order_no = _pick(status, "orderNo", "order_no", default="")
        order_status = _pick(status, "orderStatus", "order_status", default="")
        lines += [
            f"- **套餐状态**：{_STATUS_LABELS.get(raw_status, raw_status)}（`{raw_status}`）",
            f"- **是否已订购**：{subscribed_text}",
            f"- **套餐类型**：{_pick(status, 'planType', 'plan_type', default='—')}",
            f"- **是否 AI 版**：{'是' if ai_version in (True, 'true', 'True') else '—'}",
            f"- **上次到期时间**：{_pick(status, 'lastExpireTime', 'last_expire_time', default='—')}",
            f"- **上次套餐类型**：{_pick(status, 'lastPlanType', 'last_plan_type', default='—')}",
        ]
        if service_end:
            lines.append(f"- **当前服务到期时间**：{service_end}")
        if order_no:
            lines.append(f"- **关联订单号**：{order_no}")
        if order_status:
            lines.append(f"- **关联订单业务态**：{order_status}")
        lines.append("")

    if section in ("all", "events"):
        if events:
            lines.append(f"**近期事件**（{len(events)} 条）：")
            lines.append("")
            for event in events:
                name = _pick(event, "eventName", "event_name", default="未知事件")
                detail = _pick(event, "detail", default="")
                lines.append(f"- {name}" + (f"：{detail}" if detail else ""))
        else:
            lines.append("**近期事件**：无已记录事件。")
        lines.append("")

    if section in ("all", "forecast"):
        if forecast.get("completed") in (True, "true", "True"):
            lines += [
                "**生意预测摘要**（最近一次已完成预测）：",
                "",
                f"- **计划上架商品数**：{_pick(forecast, 'planOfferCount', 'plan_offer_count', default='—')}",
                f"- **商品利润率**：{_pick(forecast, 'profitRate', 'profit_rate', default='—')}",
                f"- **预测数据日期**：{_pick(forecast, 'dataDate', 'data_date', default='—')}",
                "",
            ]
        elif forecast.get("hasSavedInputs") in (True, "true", "True"):
            lines += [
                "**生意预测摘要**（仅商家保存的输入，预测未完成，禁止当结论说）：",
                "",
                f"- **计划上架商品数（输入）**：{_pick(forecast, 'planOfferCount', 'plan_offer_count', default='—')}",
                f"- **商品利润率（输入）**：{_pick(forecast, 'profitRate', 'profit_rate', default='—')}",
                "",
            ]
        else:
            lines += ["**生意预测摘要**：无预测记录。", ""]

    if section in ("all", "qa"):
        pairs = qa.get("pairs") or []
        if pairs:
            lines.append(f"**已问/已解决问题**（{len(pairs)} 条，顾问会话原文截断，新会话在前）：")
            lines.append("")
            for p in pairs:
                a = _pick(p, "answer", default="")
                lines.append(f"- 问：{_pick(p, 'question', default='')}")
                lines.append(f"  答：{a if a else '（尚无最终回答，未解决）'}")
            lines.append("")
        else:
            lines += ["**已问/已解决问题**：无顾问会话记录。", ""]

    if section in ("all", "behavior"):
        behavior_events = behavior.get("events") or []
        if behavior_events:
            since = _pick(behavior, "dataSince", "data_since", default="")
            lines.append(f"**用户行为时间线**（{len(behavior_events)} 条，新→旧" + (f"，采集起点 {since}" if since else "") + "）：")
            lines.append("")
            for e in behavior_events:
                name = _pick(e, "behaviorName", "behavior_name",
                             default=_pick(e, "behaviorCode", "behavior_code", default="未知行为"))
                lines.append(f"- {_pick(e, 'time', default='')} {name}")
            lines.append("")
        else:
            lines += ["**用户行为时间线**：无行为记录（行为中心上线起增量采集，空窗不代表不活跃）。", ""]

    if section in ("all", "contact"):
        calls = contact.get("phoneCalls") or contact.get("phone_calls") or []
        if calls:
            lines.append(f"**主动联系·电销**（最近3个月 {len(calls)} 通有效通话，新→旧）：")
            lines.append("")
            for c in calls:
                lines.append(f"- {_pick(c, 'callTime', 'call_time', default='')} "
                             f"[{_pick(c, 'recordType', 'record_type', default='')}] "
                             f"{_pick(c, 'summary', default='')}")
            lines.append("")
        else:
            lines += ["**主动联系·电销**：无有效通话记录（未接通/助手接听已过滤）。", ""]

    _render_hints(lines, ctx.get("hints") or {})

    return "\n".join(lines).strip()


def main():
    ak_id, _ = get_ak_from_env()
    if not ak_id:
        print_output(False,
                     "❌ AK 未配置，无法查询工作台上下文。\n\n运行: `cli.py configure YOUR_AK`",
                     {"data": {}})
        return

    parser = argparse.ArgumentParser(description="查询商家工作台上下文")
    parser.add_argument("--section", default="all",
                        choices=["all", "profile", "business", "events",
                                 "forecast", "qa", "behavior", "contact"],
                        help="只返回指定部分（默认 all）")
    args = parser.parse_args()

    try:
        context = get_workbench_context(args.section)
        # 业务体直接作为 data 输出：文档写的 data.merchantProfile 必须能取到，不要多套一层 {"data": ...}
        print_output(True, _render(context, args.section), context)
    except Exception as e:
        print_error(e, {"data": {}})


if __name__ == "__main__":
    main()
