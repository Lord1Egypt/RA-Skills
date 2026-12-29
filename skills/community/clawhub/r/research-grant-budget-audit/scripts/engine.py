#!/usr/bin/env python3
"""科研经费预算与执行辅助预审。"""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "高校/科研纵向课题经费间接费上限、设备费占比、劳务费合规与预算执行进度审计器"
TAG = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供科研管理辅助预审，不构成最终审计结论。请核对资助协议、人员资格及原始凭证。"
ZERO, HALF, FULL = D("0"), D("50"), D("100")
DEFAULT_TIERS = [{"up_to": 5000000, "rate_pct": 30},
                 {"up_to": 10000000, "rate_pct": 25},
                 {"up_to": None, "rate_pct": 20}]
KINDS = ("equipment", "labor", "stipend", "materials", "travel", "services",
         "other", "entertainment", "penalty", "unallowable")
ROLES = ("student", "assistant", "employee", "external")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required or '无'}，可选 {optional or '无'}")


def rows(items, key, minimum=0):
    if not isinstance(items, list) or not minimum <= len(items) <= 10000:
        raise ValueError(f"{key} 须含 {minimum} 至 10000 条记录")
    return items


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch("[A-Z][A-Z0-9_]{0,31}", value):
        raise ValueError("标识须为大写字母开头的匿名代码")
    return value


def day(value):
    if not isinstance(value, str) or not re.fullmatch("[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def number(value, key, pct=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", value):
        raise ValueError(f"{key} 格式无效")
    n = D(value)
    limit, places = (FULL, 6) if pct else (D("1000000000000000"), 2)
    if not n.is_finite() or not ZERO <= n <= limit or n.as_tuple().exponent < -places:
        raise ValueError(f"{key} 须在 0 至 {limit}，最多 {places} 位小数")
    return n or ZERO


def fixed(n):
    return format(n, "f")


def rounded(n):
    return n.quantize(D("0.01"), rounding=ROUND_HALF_UP)


def ratio(a, b):
    return rounded(a * FULL / b) if b else None


def choices(policy, key, default, allowed):
    values = rows(policy.get(key, default), key)
    if any(v not in allowed for v in values) or len(set(values)) != len(values):
        raise ValueError(f"{key} 枚举无效或重复")
    return values


def policy_for(p):
    fields(p, "", "equipment_pct variance_pct prohibited labor_roles stipend_roles tiers mtdc_rate_pct mtdc_base")
    rules = dict(status=TAG, equipment_pct=number(p.get("equipment_pct", 40), "equipment_pct", True),
                 variance_pct=number(p.get("variance_pct", 10), "variance_pct", True),
                 prohibited=choices(p, "prohibited", ["entertainment", "penalty"], KINDS),
                 labor_roles=choices(p, "labor_roles", ["assistant", "student", "external"], ROLES),
                 stipend_roles=choices(p, "stipend_roles", ["student"], ROLES),
                 midpoint_pct=HALF, minimum_burn_pct=HALF, effort_pct=FULL, overrun_pct=FULL)
    if "mtdc_rate_pct" in p or "mtdc_base" in p:
        if "tiers" in p or not {"mtdc_rate_pct", "mtdc_base"} <= p.keys():
            raise ValueError("MTDC 基数与费率须成对提供且与 tiers 互斥")
        rules.update(mode="MTDC", mtdc_base=number(p["mtdc_base"], "mtdc_base"),
                     mtdc_rate_pct=number(p["mtdc_rate_pct"], "mtdc_rate_pct", True))
    else:
        tiers = rows(p.get("tiers", DEFAULT_TIERS), "tiers", 1)
        rules.update(mode="tiered", tiers=[])
        previous = ZERO
        for i, tier in enumerate(tiers):
            fields(tier, "up_to rate_pct")
            upper = tier["up_to"]
            if (upper is None) != (i == len(tiers) - 1):
                raise ValueError("仅末档上界须为 null")
            if upper is not None:
                upper = number(upper, "up_to")
                if upper <= previous:
                    raise ValueError("分档上界须严格递增且为正")
                previous = upper
            rules["tiers"].append(dict(up_to=upper, rate_pct=number(tier["rate_pct"], "rate_pct", True)))
    return rules


def ceiling(base, rules):
    if rules["mode"] == "MTDC":
        if rules["mtdc_base"] > base:
            raise ValueError("MTDC 基数超过扣除设备购置后的直接费")
        base = rules["mtdc_base"]
        tiers = [dict(up_to=None, rate_pct=rules["mtdc_rate_pct"])]
    else:
        tiers = rules["tiers"]
    lower = total = ZERO
    bands = []
    for tier in tiers:
        upper = min(base, tier["up_to"] or base)
        portion = upper - lower
        fee = portion * tier["rate_pct"] / FULL
        bands.append(dict(base=portion, rate_pct=tier["rate_pct"], exact_fee=fee))
        total += fee
        if upper == base:
            break
        lower = upper
    return bands, rounded(total)


def audit_efforts(items, grant, start, end, alert):
    events, people, seen = {}, {}, set()
    for item in rows(items, "efforts"):
        fields(item, "person grant start end pct", "role")
        person, project = identifier(item["person"]), identifier(item["grant"])
        key = person, project
        if key in seen:
            raise ValueError("人员与课题组合重复")
        seen.add(key)
        a, b = day(item["start"]), day(item["end"])
        pct = number(item["pct"], "pct", True)
        if a >= b or not pct:
            raise ValueError("投入区间或比例无效")
        if project == grant:
            if a < start or b > end or item.get("role") not in ROLES:
                raise ValueError("本课题投入越界或角色无效")
            people[person] = item["role"]
        elif "role" in item:
            raise ValueError("外部课题不填 role")
        changes = events.setdefault(person, {})
        for when, delta in ((a, pct), (b, -pct)):
            changes[when] = changes.get(when, ZERO) + delta
    peaks = {}
    for person, changes in events.items():
        if person not in people:
            raise ValueError("外部投入须关联本课题人员")
        current = peak = ZERO
        for when in sorted(changes):
            current += changes[when]
            if current > peak:
                peak, peak_day = current, when
        peaks[person] = rounded(peak)
        if peak > FULL:
            alert("EFFORT", f"{person} 于 {peak_day} 并行投入峰值 {fixed(peaks[person])}%（舍入前超过 100%）")
    return people, peaks


def audit_lines(items, people, rules, alert):
    seen, details = set(), []
    original = direct = equipment = spent = reserved = ZERO
    for item in rows(items, "lines", 1):
        fields(item, "id kind original budget spent encumbered", "person")
        code, kind = identifier(item["id"]), item["kind"]
        if code in seen or kind not in KINDS:
            raise ValueError("明细 ID 重复或科目无效")
        seen.add(code)
        old, new, paid, held = (number(item[k], k) for k in ("original", "budget", "spent", "encumbered"))
        original += old
        direct += new
        spent += paid
        reserved += held
        if kind == "equipment":
            equipment += new
        if kind in ("labor", "stipend"):
            person = identifier(item.get("person"))
            if person not in people:
                raise ValueError("劳务或助学金缺少本课题人员记录")
            if (new or paid or held) and people[person] not in rules[kind + "_roles"]:
                alert("INELIGIBLE", f"{code} 的 {person} 角色不符合 {kind} 资格")
        elif "person" in item:
            raise ValueError("非人员科目不填 person")
        if (new or paid or held) and (kind == "unallowable" or kind in rules["prohibited"]):
            alert("PROHIBITED", f"{code} 涉及禁列科目 {kind}")
        change = abs(new - old)
        if change * FULL > old * rules["variance_pct"]:
            alert("REALLOCATION", f"{code} 调剂额 {fixed(change)} 超限")
        details.append(dict(id=code, kind=kind, original=old, budget=new, spent=paid,
                            encumbered=held, variance_pct=ratio(change, old)))
    if original != direct:
        alert("TOTAL_CONFLICT", f"调剂前后直接费不平衡，原额 {fixed(original)}")
    if not direct:
        raise ValueError("现行直接费须为正")
    if equipment * FULL > direct * rules["equipment_pct"]:
        alert("EQUIPMENT", "设备购置预算占直接费比例超限")
    return details, direct, equipment, spent, reserved


def calculate(data):
    with localcontext() as ctx:
        ctx.prec, ctx.rounding = 60, ROUND_HALF_UP
        fields(data, "grant start end as_of indirect_budget indirect_charged lines efforts", "policy")
        grant = identifier(data["grant"])
        start, end, at = (day(data[k]) for k in ("start", "end", "as_of"))
        if not start <= at <= end or start == end:
            raise ValueError("项目起止或审计日期无效")
        rules = policy_for(data.get("policy", {}))
        budget = number(data["indirect_budget"], "indirect_budget")
        charged = number(data["indirect_charged"], "indirect_charged")
        alerts = []

        def alert(code, message, level="CRITICAL"):
            alerts.append(dict(level=level, code=code, message=message))

        people, peaks = audit_efforts(data["efforts"], grant, start, end, alert)
        details, direct, equipment, spent, held = audit_lines(data["lines"], people, rules, alert)
        base = direct - equipment
        bands, cap = ceiling(base, rules)
        if budget > cap:
            alert("INDIRECT_BUDGET", "间接费预算超过资助上限")
        if charged > cap:
            alert("INDIRECT_CHARGED", "已列支间接费超过资助上限")
        total, used = direct + budget, spent + charged + held
        elapsed, duration = D((at - start).days), D((end - start).days)
        if elapsed * FULL >= duration * HALF and used * FULL < total * HALF:
            alert("UNDERSPEND", "已达或超过中期，含承诺执行率低于 50%", "WARN")
        if used > total or (elapsed and used * duration > total * elapsed):
            alert("OVERRUN", "已占用或按当前速度预计结题占用超过总预算")
        return dict(grant=grant, start=data["start"], end=data["end"], as_of=data["as_of"],
                    policy=rules, disclaimer=NOTICE, lines=details, effort_peaks_pct=peaks,
                    direct=direct, equipment=equipment, equipment_pct=ratio(equipment, direct),
                    direct_minus_equip=base, bands=bands, indirect_cap=cap,
                    indirect_budget=budget, indirect_charged=charged, total_budget=total,
                    spent=spent + charged, encumbered=held, used=used,
                    elapsed_pct=ratio(elapsed, duration), burn_pct=ratio(used, total),
                    projected_pct=ratio(used * duration, total * elapsed), alerts=alerts)


def build_demo_data():
    return dict(grant="A", start="2026-01-01", end="2027-01-01", as_of="2026-07-03",
                indirect_budget=2400001, indirect_charged=100000,
                lines=[dict(id="E", kind="equipment", original=2000000, budget=2000000,
                            spent=500000, encumbered=300000),
                       dict(id="M", kind="materials", original=8000000, budget=8000000,
                            spent=1000000, encumbered=200000),
                       dict(id="S", kind="stipend", person="P", original=500000, budget=500000,
                            spent=100000, encumbered=0)],
                efforts=[dict(person="P", grant="A", role="student", start="2026-01-01",
                              end="2027-01-01", pct=65),
                         dict(person="P", grant="B", start="2026-03-01", end="2026-10-01", pct=40)])


def render_markdown(r):
    p = r["policy"]
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"课题 {r['grant']}（{r['start']} 至 {r['end']}），截至 {r['as_of']}。",
             f"全部政策参数均为{TAG}。设备上限 {fixed(p['equipment_pct'])}%，"
             f"调剂上限 {fixed(p['variance_pct'])}%。", "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")

    def pct(value):
        return "不适用" if value is None else fixed(value) + "%"

    lines += ["", f"## 间接费用（{p['mode']}）", "",
              f"直接费 {r['direct']}，设备购置 {r['equipment']}（{pct(r['equipment_pct'])}），"
              f"扣除后 {r['direct_minus_equip']}。", "",
              "|计费基数|费率|未舍入费用|", "|---:|---:|---:|"]
    for b in r["bands"]:
        lines.append(f"|{b['base']}|{pct(b['rate_pct'])}|{fixed(b['exact_fee'])}|")
    lines += ["", f"上限 {r['indirect_cap']}，预算 {r['indirect_budget']}，已列支 {r['indirect_charged']}。",
              "", "## 直接费与人员", "", "|明细|科目|原预算|现预算|支出|承诺|调剂幅度|",
              "|---|---|---:|---:|---:|---:|---:|"]
    for row in r["lines"]:
        lines.append(f"|{row['id']}|{row['kind']}|{row['original']}|{row['budget']}|"
                     f"{row['spent']}|{row['encumbered']}|{pct(row['variance_pct'])}|")
    lines.extend(f"\n{person} 并行投入峰值 {pct(value)}。" for person, value in r["effort_peaks_pct"].items())
    lines += ["", "## 执行与结题", "",
              f"总预算 {r['total_budget']}，支出 {r['spent']}，未付承诺 {r['encumbered']}，占用 {r['used']}。",
              f"时间进度 {pct(r['elapsed_pct'])}，执行率 {pct(r['burn_pct'])}，"
              f"预计结题占用率 {pct(r['projected_pct'])}。"]
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def reject_constant(token):
    raise ValueError("非法数值")


def decimal_token(token):
    if "e" in token.lower():
        raise ValueError("请使用普通十进制记法")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if str(args.input) == "-" else args.input.read_bytes()
            data = json.loads(raw.decode("utf-8-sig"), parse_float=decimal_token, parse_int=D,
                              parse_constant=reject_constant, object_pairs_hook=unique_object)
        report = calculate(data)
        print(json.dumps(report, default=fixed, ensure_ascii=False, indent=2)
              if args.format == "json" else render_markdown(report))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
