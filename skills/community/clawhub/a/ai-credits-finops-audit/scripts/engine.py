#!/usr/bin/env python3
"""企业 AI 平台多席位 Credits 成本核算、预算超限预警与到期资产归集核查器。"""

import argparse
import calendar
import json
import re
import sys
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

SKILL_ID = "15_ai_credits_finops_audit"
TITLE = __doc__.rstrip("。")
ZERO = Decimal(0)
WARN = Decimal("80")
LIMIT = Decimal("100")
RETENTION = Decimal("180")
CONTROLS = {
    "sandbox": "运行时沙箱",
    "least_privilege": "最小权限角色及敏感路径隔离",
    "egress_allowlist": "默认拒绝出站，仅放行白名单",
    "audit_search": "全量留痕及时间、用户、行为检索",
    "human_confirmation": "高风险操作人工二次确认",
    "export_guide": "用量及成本导出说明",
    "written_commitment": "服务期数据安全书面承诺",
    "free_handover": "免费归集下载移交支持",
}
ASSETS = {"inventory": "成果清单核对", "lossless": "无损导出验证", "archived": "归集与移交"}
LEVELS = ["OK", "WARN", "CRITICAL"]


def build_demo_data():
    seats = []
    for key, dept, credits, tier in [
        ("S1", "D1", "52", "basic"), ("S2", "D1", "80", "basic"),
        ("S3", "D2", "0", "basic"), ("S4", "D2", "110", "advanced"),
    ]:
        seats.append({
            "id": key, "department": dept, "quota": "100", "allowed_tiers": ["basic"],
            "usage": [{"day": "2026-05-10", "tier": tier, "credits": credits,
                       "tokens": int(credits) * 1200}] if credits != "0" else [],
            "assets": {"inventory": True, "lossless": key != "S4", "archived": key == "S1"},
        })
    return {
        "start": "2026-05-01", "as_of": "2026-05-12", "contract_end": "2026-05-31",
        "unit_price": "0.25", "budget": "75", "expected_seats": 4,
        "policy": {"idle_below": "5", "daily_spike_above": "90", "notice_days": 30},
        "controls": {**dict.fromkeys(CONTROLS, True), "retention_days": 179},
        "seats": seats,
    }


def fields(obj, required, path):
    if not isinstance(obj, dict):
        raise ValueError(f"{path} 必须为对象")
    for key in required:
        if key not in obj:
            raise ValueError(f"{path} 缺少 {key}")
    if len(obj) != len(required):
        raise ValueError(f"{path} 有未知字段")
    return obj


def flags(obj, names, path):
    fields(obj, names, path)
    for key in names:
        if type(obj[key]) is not bool:
            raise ValueError(f"{path}.{key} 必须为布尔值")
    return obj


def number(value, path, *, positive=False, integer=False):
    if isinstance(value, Decimal):
        if not value.is_finite() or not -8 <= value.as_tuple().exponent <= 14:
            raise ValueError(f"{path} 数值超出精度范围")
        value = format(value, "f")
    if type(value) not in (str, int) or not re.fullmatch(r"[0-9]{1,15}(?:\.[0-9]{1,8})?", str(value)):
        raise ValueError(f"{path} 应为非负十进制数（整数最多15位，小数最多8位）")
    result = Decimal(value)
    if positive and not result:
        raise ValueError(f"{path} 必须大于零")
    if integer and result != result.to_integral_value(rounding=ROUND_HALF_UP):
        raise ValueError(f"{path} 必须为整数")
    return result


def tag(value, path):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", value):
        raise ValueError(f"{path} 需要脱敏代号")
    return value


def day(value, path):
    try:
        parsed = date.fromisoformat(value)
        if parsed.isoformat() == value:
            return parsed
    except (ValueError, TypeError):
        pass
    raise ValueError(f"{path} 应为有效日期 YYYY-MM-DD")


def money(value):
    return format(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), "f")


def ratio(used, limit):
    scaled = used * LIMIT
    level = "CRITICAL" if used >= limit else "WARN" if scaled >= limit * WARN else "OK"
    return money(scaled / limit), level


def forecast(as_of, elapsed, cost, budget):
    if not cost:
        return None
    if cost >= budget:
        return as_of.isoformat()
    # 按未舍入的日均成本推算，余数不足一日也计入耗尽日。
    days, remainder = divmod((budget - cost) * elapsed, cost)
    days += int(bool(remainder))
    if days > (date.max - as_of).days:
        return None
    return (as_of + timedelta(days=int(days))).isoformat()


def read_usage(seat, path, start, as_of):
    tiers = seat["allowed_tiers"]
    if not isinstance(tiers, list) or not isinstance(seat["usage"], list):
        raise ValueError(f"{path}.allowed_tiers 和 usage 必须为数组")
    allowed = {tag(t, path + ".allowed_tiers") for t in tiers}
    unauthorized = set()
    daily = defaultdict(Decimal)
    tokens = 0
    for index, row in enumerate(seat["usage"]):
        prefix = f"{path}.usage[{index}]"
        fields(row, ("day", "tier", "credits", "tokens"), prefix)
        when = day(row["day"], prefix + ".day")
        if not start <= when <= as_of:
            raise ValueError(f"{prefix}.day 超出统计期")
        tier = tag(row["tier"], prefix + ".tier")
        if tier not in allowed:
            unauthorized.add(tier)
        daily[when] += number(row["credits"], prefix + ".credits")
        tokens += int(number(row["tokens"], prefix + ".tokens", integer=True))
    return sum(daily.values(), ZERO), tokens, max(daily.values(), default=ZERO), sorted(unauthorized)


def run_audit(data):
    with localcontext() as ctx:
        ctx.prec = 96
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, ("start", "as_of", "contract_end", "unit_price", "budget",
                  "expected_seats", "policy", "controls", "seats"), "输入")
    start, current, end = (day(data[k], k) for k in ("start", "as_of", "contract_end"))
    if start > current:
        raise ValueError("start 不得晚于 as_of")
    elapsed = Decimal((current - start).days + 1)
    left = Decimal((end - current).days)
    year, month = end.year + end.month // 12, end.month % 12 + 1
    deadline = date(year, month, min(end.day, calendar.monthrange(year, month)[1]))
    price = number(data["unit_price"], "unit_price", positive=True)
    budget = number(data["budget"], "budget", positive=True)
    expected = int(number(data["expected_seats"], "expected_seats", positive=True, integer=True))
    policy = fields(data["policy"], ("idle_below", "daily_spike_above", "notice_days"), "policy")
    idle = number(policy["idle_below"], "idle_below")
    spike = number(policy["daily_spike_above"], "daily_spike_above", positive=True)
    notice = number(policy["notice_days"], "notice_days", integer=True)
    if not isinstance(data["seats"], list) or not data["seats"]:
        raise ValueError("seats 必须为非空数组")
    findings = []

    def record(level, code, scope, detail):
        if level != "OK":
            findings.append(dict(severity=level, code=code, scope=scope, detail=detail))

    controls = fields(data["controls"], [*CONTROLS, "retention_days"], "controls")
    checks = flags({k: controls[k] for k in CONTROLS}, CONTROLS, "controls")
    retention = number(controls["retention_days"], "retention_days", integer=True)
    for key, label in CONTROLS.items():
        if not checks[key]:
            record("CRITICAL", key.upper(), "platform", label + "未满足")
    if retention < RETENTION:
        record("CRITICAL", "RETENTION", "platform", "日志留存不足180天")
    if expected != len(data["seats"]):
        record("CRITICAL", "COUNT_CONFLICT", "platform", "席位清单数量与应交数量不一致")

    seats, departments, seen = [], {}, set()
    ready = completed = 0
    for i, seat in enumerate(data["seats"]):
        path = f"seats[{i}]"
        fields(seat, ("id", "department", "quota", "allowed_tiers", "usage", "assets"), path)
        sid = tag(seat["id"], path + ".id")
        if sid in seen:
            raise ValueError(f"{path}.id 重复，无法唯一分摊成本")
        seen.add(sid)
        dept = tag(seat["department"], path + ".department")
        quota = number(seat["quota"], path + ".quota", positive=True)
        used, tokens, peak, unauthorized = read_usage(seat, path, start, current)
        pct, level = ratio(used, quota)
        first = len(findings)
        record(level, "QUOTA", sid, f"配额使用率 {pct}%")
        if used < idle:
            record("WARN", "IDLE", sid, "周期用量低于拟议闲置阈值")
        if peak > spike:
            record("WARN", "SPIKE", sid, "单日用量超过拟议峰值阈值")
        if unauthorized:
            record("CRITICAL", "UNAUTHORIZED_TIER", sid, "未授权模型 " + ", ".join(unauthorized))
        assets = flags(seat["assets"], ASSETS, path + ".assets")
        can_export = assets["inventory"] and assets["lossless"]
        ready += int(can_export)
        completed += int(all(assets.values()))
        if assets["archived"] and not can_export:
            record("CRITICAL", "ASSET_CONFLICT", sid, "已移交声明缺少清单或无损验证")
        if left <= notice and not all(assets.values()):
            missing = "、".join(label for k, label in ASSETS.items() if not assets[k])
            record("CRITICAL" if current > deadline else "WARN", "ARCHIVE_PENDING", sid,
                   ("已逾期，尚需完成" if current > deadline else "尚需完成") + missing)
        severity = max(["OK", *(f["severity"] for f in findings[first:])], key=LEVELS.index)
        seats.append(dict(id=sid, department=dept, credits=used, tokens=tokens, cost=money(used * price),
                          quota=quota, quota_pct=pct, quota_level=level, daily_peak=peak,
                          unauthorized_tiers=unauthorized, assets=assets, severity=severity))
        group = departments.setdefault(dept, dict(department=dept, count=0, credits=ZERO, tokens=0))
        group["count"] += 1
        group["credits"] += used
        group["tokens"] += tokens

    for group in departments.values():
        group["cost"] = money(group["credits"] * price)
    credits = sum((s["credits"] for s in seats), ZERO)
    cost = credits * price
    pct, level = ratio(cost, budget)
    record(level, "BUDGET", "platform", f"预算使用率 {pct}%")
    summary = dict(credits=credits, tokens=sum(s["tokens"] for s in seats), unit_price=price,
                   cost=money(cost), budget=budget, remaining=money(budget - cost), budget_pct=pct,
                   budget_level=level, daily_cost=money(cost / elapsed),
                   exhaustion_date=forecast(current, elapsed, cost, budget))
    archive = dict(contract_end=end.isoformat(), days_left=int(left), deadline=deadline.isoformat(),
                   active=left <= notice, expected=expected, listed=len(seats), ready=ready,
                   completed=completed, complete=completed == expected == len(seats))
    overall = max(["OK", *(f["severity"] for f in findings)], key=LEVELS.index)
    return dict(skill_id=SKILL_ID, start=start.isoformat(), as_of=current.isoformat(),
                severity=overall, summary=summary, departments=list(departments.values()), seats=seats,
                controls={**checks, "retention_days": int(retention)}, archive=archive, findings=findings,
                policy=dict(status="PENDING_POLICY_PARAM", idle_below=idle,
                            daily_spike_above=spike, notice_days=int(notice)))

def render_markdown(report):
    s, a, p = report["summary"], report["archive"], report["policy"]
    lines = [
        f"# {TITLE}", "",
        f"统计期 {report['start']} 至 {report['as_of']} ｜ 综合等级 **{report['severity']}**", "",
        "## 成本与预算", "",
        f"- {s['credits']} Credits × 单价 {s['unit_price']}，成本 {s['cost']}，共 {s['tokens']} Tokens",
        f"- 预算 {s['budget']}，余额 {s['remaining']}，使用率 {s['budget_pct']}% ({s['budget_level']})",
        f"- 日均成本 {s['daily_cost']}，预计耗尽日 {s['exhaustion_date'] or '无法推算'}（已耗尽按统计截止日列示）",
        f"- 拟议参数 PENDING_POLICY_PARAM：周期闲置线 < {p['idle_below']} Credits，"
        f"单日峰值线 > {p['daily_spike_above']} Credits，提前 {p['notice_days']} 天核查归集",
        "", "## 部门分摊", "", "|部门|席位数|Credits|Tokens|成本|", "|---|---:|---:|---:|---:|",
    ]
    for g in report["departments"]:
        lines.append(f"|{g['department']}|{g['count']}|{g['credits']}|{g['tokens']}|{g['cost']}|")
    lines.extend(["", "## 席位用量与资产清单", "",
                  "|席位|部门|Credits / 配额|使用率|单日峰值|Tokens|成本|清单|无损验证|已移交|等级|",
                  "|---|---|---:|---:|---:|---:|---:|---|---|---|---|"])
    for row in report["seats"]:
        marks = "|".join("是" if row["assets"][k] else "否" for k in ASSETS)
        lines.append(f"|{row['id']}|{row['department']}|{row['credits']} / {row['quota']}|"
                     f"{row['quota_pct']}%|{row['daily_peak']}|{row['tokens']}|{row['cost']}|"
                     f"{marks}|{row['severity']}|")
    lines.extend(["", "## 到期归集", "",
                  f"- 合同到期日 {a['contract_end']}，免费移交截止日 {a['deadline']}，"
                  f"核查窗口{'已开启' if a['active'] else '未开启'}",
                  f"- 应交 {a['expected']} 席，列入 {a['listed']} 席，就绪 {a['ready']} 席，"
                  f"完成 {a['completed']} 席", "", "## 安全与交付基线（按申报核查）", "",
                  f"- 日志留存 {report['controls']['retention_days']} 天，要求至少 180 天"])
    for key, label in CONTROLS.items():
        lines.append(f"- [{'x' if report['controls'][key] else ' '}] {label}")
    lines.extend(["", "## 异常明细", ""])
    for f in report["findings"]:
        lines.append(f"- **{f['severity']}** {f['scope']} · {f['code']} · {f['detail']}")
    if not report["findings"]:
        lines.append("未发现异常。")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 对象存在重复字段")
    return obj


def reject_constant(value):
    raise ValueError("JSON 禁止非有限数值")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true", help="运行脱敏演练")
    group.add_argument("--input", type=Path, help="读取 UTF-8 JSON")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="红线或冲突返回 2")
    try:
        args = parser.parse_args(argv)
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=Decimal,
            object_pairs_hook=unique_object, parse_constant=reject_constant)
        report = run_audit(data)
    except (OSError, ValueError, DecimalException, OverflowError, RecursionError) as exc:
        print(f"[ERROR] 输入错误：{exc}", file=sys.stderr)
        return 1
    if args.format == "json":
        print(json.dumps(report, ensure_ascii=False, indent=2, default=lambda d: format(d, "f")))
    else:
        print(render_markdown(report))
    return 2 if args.strict_exit and report["severity"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
