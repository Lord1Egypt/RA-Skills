#!/usr/bin/env python3
"""单期专业服务团队利用率、价值实现与毛利核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "咨询/律所/专业服务团队账单利用率（Utilization）、回款实现率与板凳成本毛利审计器"
NOTICE = "本报告仅为内部测算辅助工具，不构成最终审计意见。"
TAG = "拟议 / PENDING_POLICY_PARAM"
ZERO, HUNDRED = D("0"), D("100")
MAX_VALUE = D("1000000000000000000")
DEFAULTS = dict(critical_pct="70", target_pct="75", write_off_pct="15")


class ValueConflict(ValueError):
    """单项数值有效，但违反跨字段约束。"""


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def records(rows, key):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 10000:
        raise ValueError(f"{key} 须为 1 至 10000 条记录")
    return rows


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff-]{1,64}", value):
        raise ValueError("标识格式无效")
    return value


def number(value, key, limit=MAX_VALUE):
    limit = min(limit, MAX_VALUE)
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    if not re.fullmatch(r"-?[0-9]{1,19}(?:\.[0-9]{1,6})?", str(value)):
        raise ValueError(f"{key} 仅支持普通十进制，最多六位小数")
    n = D(value)
    if not ZERO <= n <= limit:
        raise ValueError(f"{key} 超出范围 0 至 {limit}")
    return n or ZERO


def token(raw):
    if "e" in raw or "E" in raw or raw in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("禁止指数或非有限数值")
    return number(raw, "JSON 数值")


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decode(raw):
    return json.loads(raw, parse_int=token, parse_float=token, parse_constant=token,
                      object_pairs_hook=unique)


def display(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def ratio(a, b, scale=HUNDRED):
    if not b:
        return None
    return display((a * scale / b).quantize(D("0.0001"), rounding=ROUND_HALF_UP))


def capacity(available, billable, internal, bench_cost):
    productive = billable + internal
    return dict(available_hrs=display(available), billable_hrs=display(billable),
                internal_hrs=display(internal), productive_hrs=display(productive),
                bench_hrs=display(available - productive), bench_cost=display(bench_cost),
                utilization_pct=ratio(billable, available),
                productive_pct=ratio(productive, available))


def engagement(row, people, assigned, policy, alerts):
    fields(row, "id type work billed collected")
    key = identifier(row["id"])
    kind = row["type"]
    if kind not in ("fixed", "hourly"):
        raise ValueError("type 限 fixed 或 hourly")
    roles = dict(partner=ZERO, associate=ZERO)
    standard = agreed = cost = ZERO
    seen = set()
    for line in records(row["work"], "work"):
        fields(line, "consultant_id hrs agreed_rate")
        cid = identifier(line["consultant_id"])
        if cid not in people or cid in seen:
            raise ValueError(f"{key} 人员 {cid} 未登记或重复")
        seen.add(cid)
        person = people[cid]
        hours = number(line["hrs"], "hrs")
        rate = number(line["agreed_rate"], "agreed_rate")
        if not hours or not rate:
            raise ValueError("项目工时及约定时薪须为正")
        if rate > person["rack_rate"]:
            raise ValueConflict(f"{key} 人员 {cid} 的 agreed_rate 超过 rack_rate")
        assigned[cid] += hours
        roles[person["role"]] += hours
        standard += hours * person["rack_rate"]
        agreed += hours * rate
        cost += hours * person["hourly_cost"]
    billed = number(row["billed"], "billed")
    collected = number(row["collected"], "collected")
    if billed > agreed:
        raise ValueConflict(f"{key} 的 billed 超过约定价值")
    if collected > billed:
        raise ValueConflict(f"{key} 的 collected 超过 billed")
    loss = agreed - billed
    if kind == "fixed" and loss * HUNDRED > agreed * policy["write_off_pct"]:
        alerts.append(dict(level="CRITICAL", code="FIXED_WRITE_OFF", project_id=key))
    partner, associate = roles["partner"], roles["associate"]
    return dict(id=key, type=kind, partner_hrs=display(partner), associate_hrs=display(associate),
                partner_to_associate=ratio(partner, associate, D(1)),
                standard=display(standard), discount=display(standard - agreed),
                agreed=display(agreed), write_off=display(loss), write_off_pct=ratio(loss, agreed),
                billed=display(billed), collected=display(collected), outstanding=display(billed - collected),
                billing_pct=ratio(billed, standard), collection_pct=ratio(collected, billed),
                direct_cost=display(cost), gross_profit=display(billed - cost),
                gross_margin_pct=ratio(billed - cost, billed), ehr=ratio(billed, partner + associate, D(1)))


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 100
        ctx.rounding = ROUND_HALF_UP
        fields(data, "consultants projects", "policy")
        custom = data.get("policy", {})
        fields(custom, "", " ".join(DEFAULTS))
        policy = {k: number(custom.get(k, v), k, HUNDRED) for k, v in DEFAULTS.items()}
        if policy["critical_pct"] >= policy["target_pct"]:
            raise ValueConflict("严重线须低于目标线")
        people = {}
        for row in records(data["consultants"], "consultants"):
            keys = "available_hrs internal_hrs hourly_cost rack_rate"
            fields(row, "id role " + keys)
            cid = identifier(row["id"])
            if cid in people or row["role"] not in ("partner", "associate"):
                raise ValueError("人员重复或角色无效")
            person = {k: number(row[k], k) for k in keys.split()}
            if not person["available_hrs"] or not person["rack_rate"]:
                raise ValueError("可用工时及标准时薪须为正")
            people[cid] = dict(person, role=row["role"])
        assigned = dict.fromkeys(people, ZERO)
        projects = {}
        alerts = []
        for row in records(data["projects"], "projects"):
            result = engagement(row, people, assigned, policy, alerts)
            if result["id"] in projects:
                raise ValueError("项目重复")
            projects[result["id"]] = result

        consultants = []
        available = billable = internal = bench_cost = ZERO
        for cid, person in people.items():
            a, b, i = person["available_hrs"], assigned[cid], person["internal_hrs"]
            if b + i > a:
                raise ValueConflict(f"{cid} 工时超过可用上限")
            cost = (a - b - i) * person["hourly_cost"]
            consultants.append(dict(id=cid, role=person["role"], **capacity(a, b, i, cost)))
            available += a
            billable += b
            internal += i
            bench_cost += cost
        if billable * HUNDRED < available * policy["target_pct"]:
            severe = billable * HUNDRED < available * policy["critical_pct"]
            alerts.append(dict(level="CRITICAL" if severe else "WARN",
                               code="LOW_UTILIZATION", project_id=None))
        return dict(policy=dict(status=TAG, **{k: display(v) for k, v in policy.items()}),
                    disclaimer=NOTICE, practice=capacity(available, billable, internal, bench_cost),
                    consultants=consultants, projects=list(projects.values()), alerts=alerts)


def build_demo_data():
    return dict(consultants=[
        dict(id="P", role="partner", available_hrs=160, internal_hrs=32, hourly_cost=180, rack_rate=500),
        dict(id="A", role="associate", available_hrs=160, internal_hrs=16, hourly_cost=80, rack_rate=250)],
        projects=[
            dict(id="F", type="fixed", billed=25600, collected=23000, work=[
                dict(consultant_id="P", hrs=40, agreed_rate=400),
                dict(consultant_id="A", hrs=80, agreed_rate=200)]),
            dict(id="H", type="hourly", billed=36000, collected=36000, work=[
                dict(consultant_id="P", hrs=40, agreed_rate=500),
                dict(consultant_id="A", hrs=64, agreed_rate=250)])])


def markdown_id(value):
    # 标识不允许反引号，单个反引号即可保护下划线不被解析为强调。
    return f"`{value}`" if "_" in value else value


def render_markdown(report):
    p = report["policy"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"阈值均为{TAG}。团队严重线 {p['critical_pct']}%，"
             f"目标线 {p['target_pct']}%，固定费减记上限 {p['write_off_pct']}%。",
             "金额沿用输入币种。— 表示分母为零。", "", "## 风险提示", ""]
    for alert in report["alerts"]:
        msg = (f"项目 {markdown_id(alert['project_id'])} 固定费减记率超限" if alert["project_id"]
               else "团队计费利用率低于目标")
        lines.append(f"- **{alert['level']}** {msg}")
    if not report["alerts"]:
        lines.append("无预警。")

    def table(title, headings, keys, rows):
        columns = keys.split()
        lines.extend(["", "## " + title, "", "|" + headings + "|",
                      "|" + "---|" * len(columns)])
        for row in rows:
            cells = [markdown_id(row[k]) if k == "id" else row[k] or "—" for k in columns]
            lines.append("|" + "|".join(cells) + "|")

    table("团队与个人", "人员|可用|计费|内部|生产|板凳工时|板凳成本|计费利用率%|生产利用率%",
          "id available_hrs billable_hrs internal_hrs productive_hrs bench_hrs bench_cost utilization_pct productive_pct",
          [dict(id="【团队合计】", **report["practice"]), *report["consultants"]])
    table("项目价值与回款", "项目|类型|标准|折扣|约定|减记|减记率%|开票|回款|未收|开票实现率%|回款实现率%",
          "id type standard discount agreed write_off write_off_pct billed collected outstanding billing_pct collection_pct",
          report["projects"])
    table("项目毛利与杠杆", "项目|合伙人工时|助理工时|合伙人/助理|直接成本|毛利|毛利率%|有效时薪",
          "id partner_hrs associate_hrs partner_to_associate direct_cost gross_profit gross_margin_pct ehr",
          report["projects"])
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险或数值冲突返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else decode(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except ValueConflict as exc:
        print(f"[ERROR] 数值冲突，{exc}", file=sys.stderr)
        return 2 if args.strict_exit else 1
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
