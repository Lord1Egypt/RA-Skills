#!/usr/bin/env python3
"""政务软件研发人月工作量估算、功能点复用扣减与集成费率红线测算器。"""

import argparse
import json
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

SKILL_ID = "12_software_cost_fp_manmonth"
TITLE = __doc__.rstrip("。")
TIERS = ("new", "minor_mod", "major_reuse", "cots_config")
KINDS = ("hardware", "software", "integration", "om", "other")
TAG = "拟议 PENDING_POLICY_PARAM"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def label(value):
    require(isinstance(value, str) and value.strip() == value and value
            and value.isprintable() and "|" not in value, "名称或依据须为无首尾空白的可打印文本，不能含竖线")
    return value


def fields(obj, required, optional="", where="输入"):
    require(isinstance(obj, dict), f"{where} 必须为对象")
    missing = set(required.split()) - obj.keys()
    extra = obj.keys() - set((required + " " + optional).split())
    require(not missing and not extra, f"{where} 缺少 {sorted(missing)}，未知字段 {sorted(extra)}")


def number(value, key, *, positive=False, pct=False, cash=False):
    require(type(value) in (int, str, D), f"{key} 必须是数值")
    try:
        x = D(value)
    except DecimalException as exc:
        raise ValueError(f"{key} 数值无效") from exc
    require(x.is_finite() and 0 <= x < D("1e12") and x.as_tuple().exponent >= (-2 if cash else -8)
            and (not positive or x > 0) and (not pct or x <= 100),
            f"{key} 数值范围或小数位无效")
    return x or D(0)


def money(x):
    return x.quantize(D(".01"), rounding=ROUND_HALF_UP)


def show(x):
    return format(x.quantize(D(".000001"), rounding=ROUND_HALF_UP), "f")


def table(data, key):
    rows = data[key]
    require(isinstance(rows, dict) and rows, f"{key} 必须是非空对象")
    return {label(k): number(v, key, cash=True, positive=key == "rates") for k, v in rows.items()}


def module_cost(row, rates, reuse, hours, days, flag):
    fields(row, "name role tier", "fp hours_per_fp hours complexity adjustment evidence", "模块")
    name, role, tier = (label(row[k]) for k in ("name", "role", "tier"))
    require(role in rates and tier in reuse, f"{name} 岗位或复用档位未定义")
    require(("hours" in row and "fp" not in row and "hours_per_fp" not in row)
            or ("hours" not in row and "fp" in row and "hours_per_fp" in row),
            f"{name} 需单选 hours 或 fp 与 hours_per_fp")
    if "hours" in row:
        base = number(row["hours"], "hours", positive=True)
        source = f"{base} 人时"
    else:
        fp = number(row["fp"], "fp", positive=True)
        unit = number(row["hours_per_fp"], "hours_per_fp", positive=True)
        base = fp * unit
        source = f"{fp} FP × {unit}"
    c = number(row.get("complexity", 1), "complexity", positive=True)
    a = number(row.get("adjustment", 1), "adjustment", positive=True)
    gross = base * c * a
    saved = gross * reuse[tier] / 100
    net = gross - saved
    rate = rates[role]
    evidence = label(row["evidence"]) if "evidence" in row else ""
    if not evidence:
        flag("NO_EVIDENCE", f"{name} 缺估算或复用依据", "WARNING")
    return dict(name=name, role=role, tier=tier, evidence=evidence, source=source,
                complexity=c, adjustment=a, deduction_pct=reuse[tier], gross_hours=gross,
                saved_hours=saved, hours=net, days=show(net * days / hours),
                months=show(net / hours), rate=money(rate), cost=money(net * rate / hours))


def audit(data):
    fields(data, "budget caps rates reuse_pct integration_pct om_pct items",
           "hours_per_month days_per_month om_base quoted_total")
    hours = number(data.get("hours_per_month", 174), "hours_per_month", positive=True)
    days = number(data.get("days_per_month", "21.75"), "days_per_month", positive=True)
    budget = number(data["budget"], "budget", cash=True)
    caps, rates = table(data, "caps"), table(data, "rates")
    fields(data["reuse_pct"], " ".join(TIERS), where="reuse_pct")
    reuse = {k: number(data["reuse_pct"][k], k, pct=True) for k in TIERS}
    require(reuse["new"] == 0, "new 扣减率必须为零")
    require(isinstance(data["items"], list), "items 必须是数组")
    findings, items = [], []
    seen, assets, tasks = set(), set(), set()
    sums = dict.fromkeys(KINDS, D(0))
    purchase = estimated = quoted = net_hours = D(0)

    def flag(code, message, severity="CRITICAL"):
        findings.append(dict(severity=severity, code=code, message=message))

    for item in data["items"]:
        fields(item, "name quantity unit_price subtotal modules charges", where="分项")
        name = label(item["name"])
        require(name in caps, f"{name} 缺分项限价")
        if name in seen:
            flag("DUPLICATE_ITEM", f"{name} 重复响应")
        seen.add(name)
        qty = number(item["quantity"], "quantity", positive=True)
        price = number(item["unit_price"], "unit_price", cash=True)
        sub = number(item["subtotal"], "subtotal", cash=True)
        extended = money(qty * price)
        require(isinstance(item["modules"], list) and isinstance(item["charges"], list)
                and (item["modules"] or item["charges"]), f"{name} 需提供模块或费用明细数组")
        modules, charges = [], []
        cost = D(0)
        for row in item["modules"]:
            m = module_cost(row, rates, reuse, hours, days, flag)
            key = (m["name"], m["role"])
            if key in tasks:
                flag("DUPLICATE_TASK", f"{key} 任务岗位重复")
            tasks.add(key)
            cost += m["cost"]
            net_hours += m["hours"]
            modules.append(m)
        development = cost
        for row in item["charges"]:
            fields(row, "id kind amount", where="费用")
            key, kind = label(row["id"]), label(row["kind"])
            require(kind in KINDS, f"{kind} 费用类别无效")
            amount = number(row["amount"], "amount", cash=True)
            if key in assets:
                flag("DUPLICATE_CHARGE", f"{key} 重复计费，请核减")
            elif kind in ("hardware", "software"):
                purchase += amount
            assets.add(key)
            sums[kind] += amount
            cost += amount
            charges.append(dict(id=key, kind=kind, amount=money(amount)))
        if extended != sub or cost != sub:
            flag("ITEM_CONFLICT", f"{name} 单价乘数量、申报小计与明细合计不一致")
        over = max(extended, sub, cost) > caps[name]
        if over:
            flag("ITEM_CAP", f"{name} 超分项限价")
        items.append(dict(name=name, quantity=qty, unit_price=money(price), extended=extended,
                          subtotal=money(sub), development=money(development), estimate=money(cost),
                          cap=money(caps[name]), over=over, modules=modules, charges=charges))
        estimated += cost
        quoted += sub
    for name in sorted(caps.keys() - seen):
        flag("MISSING_ITEM", f"{name} 未响应")

    fees = {}
    for kind, title in (("integration", "集成"), ("om", "运维")):
        base = purchase
        if kind == "om" and "om_base" in data:
            base = number(data["om_base"], "om_base", cash=True)
        pct = number(data[kind + "_pct"], kind + "_pct", pct=True)
        limit = money(base * pct / 100)
        actual = sums[kind]
        if actual > limit:
            flag(kind.upper() + "_CAP", f"{title}费超过上限")
        fees[kind] = dict(base=money(base), cap_pct=pct, limit=limit, actual=money(actual),
                          actual_pct=show(actual * 100 / base) if base else None, over=actual > limit)

    declared = number(data["quoted_total"], "quoted_total", cash=True) if "quoted_total" in data else quoted
    if declared != quoted:
        flag("TOTAL_CONFLICT", "申报总价与分项小计之和不一致")
    extended_total = sum((i["extended"] for i in items), D(0))
    if max(estimated, quoted, declared, extended_total) > budget:
        flag("TOTAL_CAP", "超过总预算")
    severity = "CRITICAL" if any(f["severity"] == "CRITICAL" for f in findings) else (
        "WARNING" if findings else "OK")
    return dict(skill_id=SKILL_ID, policy=TAG, severity=severity, hours_per_month=hours,
                days_per_month=days, rates=rates, reuse_pct=reuse, caps=caps, items=items,
                fees=fees, findings=findings, totals=dict(hours=net_hours, days=show(net_hours * days / hours),
                months=show(net_hours / hours), charges={k: money(v) for k, v in sums.items()},
                estimate=money(estimated), quoted=money(quoted), declared=money(declared),
                extended=money(extended_total), budget=money(budget), balance=money(budget - estimated)))


def run_audit(data):
    with localcontext() as ctx:
        ctx.prec = 120
        ctx.rounding = ROUND_HALF_UP
        return json.loads(json.dumps(audit(data), default=lambda x: format(x, "f")))


def build_demo_data():
    return dict(
        budget=85000, caps={"设备": 40000, "平台": 35000, "交付": 10000},
        rates={"开发": 17400, "测试": 13050},
        reuse_pct=dict(new=0, minor_mod=25, major_reuse=60, cots_config=80),
        integration_pct=10, om_pct=5,
        items=[
            dict(name="设备", quantity=1, unit_price=39000, subtotal=39000, modules=[],
                 charges=[dict(id="控制设备包", kind="hardware", amount=39000)]),
            dict(name="平台", quantity=1, unit_price=33900, subtotal=33900,
                 modules=[
                     dict(name="采集", role="开发", tier="new", fp=20, hours_per_fp=5,
                          complexity="1.2", adjustment="1.1", evidence="接口任务分解"),
                     dict(name="看板", role="开发", tier="minor_mod", hours=40,
                          evidence="沿用图表布局"),
                     dict(name="告警", role="开发", tier="major_reuse", hours=60,
                          evidence="复用规则组件"),
                     dict(name="配置验证", role="测试", tier="cots_config", hours=20)],
                 charges=[dict(id="基础许可", kind="software", amount=15000)]),
            dict(name="交付", quantity=1, unit_price=10200, subtotal=10200, modules=[],
                 charges=[dict(id="联调", kind="integration", amount=5500),
                          dict(id="巡检", kind="om", amount=2700),
                          dict(id="运输差旅培训", kind="other", amount=2000)])])


def render_markdown(r):
    t = r["totals"]
    lines = [f"# {TITLE}", "", f"**{r['severity']}** · 含税人民币元 · 全部参数均为{TAG}",
             "", f"1 人月 = {r['hours_per_month']} 人时 = {r['days_per_month']} 人日",
             "", "## 总预算与整体响应", "",
             f"明细合计 {t['estimate']}，测算余额 {t['balance']}，总预算 {t['budget']}。",
             f"单价乘数量合计 {t['extended']}，小计之和 {t['quoted']}，申报总价 {t['declared']}。",
             "", "|分项|数量 × 单价|乘积|申报小计|研发|明细合计|限价|超限|",
             "|---|---|---|---|---|---|---|---|"]
    for i in r["items"]:
        lines.append(f"|{i['name']}|{i['quantity']} × {i['unit_price']}|{i['extended']}|"
                     f"{i['subtotal']}|{i['development']}|{i['estimate']}|{i['cap']}|{'是' if i['over'] else '否'}|")
    lines.extend(["", "## 工作量与复用扣减", "",
                  "净人时 = 基础人时 × 复杂度 × 调整系数 × (1 − 扣减率)。费用 = 净人时 × 岗位月费率 ÷ 每月人时。",
                  "", f"合计 {t['hours']} 人时，{t['days']} 人日，{t['months']} 人月。", "",
                  "|分项 / 任务|岗位 / 月费率|基础 × 复杂度 × 调整|档位 / 扣减率|扣前 − 扣减 = 净人时|人日 / 人月|费用|依据|",
                  "|---|---|---|---|---|---|---|---|"])
    for i in r["items"]:
        for m in i["modules"]:
            lines.append(f"|{i['name']} / {m['name']}|{m['role']} / {m['rate']}|"
                         f"{m['source']} × {m['complexity']} × {m['adjustment']}|"
                         f"{m['tier']} / {m['deduction_pct']}%|{m['gross_hours']} − {m['saved_hours']} = {m['hours']}|"
                         f"{m['days']} / {m['months']}|{m['cost']}|{m['evidence'] or '待补'}|")
    lines.extend(["", "## 购置与其他费用", ""])
    for i in r["items"]:
        for c in i["charges"]:
            lines.append(f"- {i['name']} / {c['id']} ({c['kind']}) {c['amount']}")
    lines.extend(["", "## 费率红线", ""])
    for key, title in (("integration", "集成"), ("om", "运维")):
        f = r["fees"][key]
        ratio = f["actual_pct"] + "%" if f["actual_pct"] else "零基数，比例无定义"
        lines.append(f"- {title}费 {f['actual']}（{ratio}），上限 {f['base']} × {f['cap_pct']}% = "
                     f"{f['limit']}，{'超限' if f['over'] else '未超限'}")
    lines.extend(["", "## 核查结果", ""])
    for f in r["findings"]:
        lines.append(f"- **{f['severity']}** {f['code']} · {f['message']}")
    if not r["findings"]:
        lines.append("未发现超限或冲突。")
    return "\n".join(lines)


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"JSON 重复字段 {key}")
        result[key] = value
    return result


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true", help="运行脱敏演示")
    group.add_argument("--input", type=Path, help="读取 UTF-8 JSON")
    parser.add_argument("--format", choices=["json", "md"], default="md")
    parser.add_argument("--strict-exit", action="store_true", help="红线或冲突返回 2")
    try:
        args = parser.parse_args(argv)
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=D, object_pairs_hook=unique)
        report = run_audit(data)
        print(json.dumps(report, ensure_ascii=False, indent=2)
              if args.format == "json" else render_markdown(report))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效 {exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and report["severity"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.exit(main())
